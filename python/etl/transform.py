"""transform.py - T: cleaning, standardisasi, penanganan NULL, dedup, casting tipe, cek referensial."""
import re
import numpy as np
import pandas as pd
from config import TABLES, ISO_DATE_RE
from schema_meta import META, ORDER
from etl.extract import col_types

CANON = {  # kamus nilai baku (pencocokan tidak peka huruf besar/kecil & spasi)
    ("dim_customer", "customer_type"): ["Utility", "Trader", "Industry"],
    ("dim_employee", "department"): ["Production", "Maintenance", "Logistics & Hauling", "Engineering & Geology", "HSE",
                                     "Finance & Admin", "Procurement", "HR & General Affairs", "Commercial", "Contractor"]}


def _issue(issues, table, col, typ, n, action):
    if n:
        issues.append(dict(table_name=table, column_name=col, issue_type=typ, row_count=int(n), action_taken=action))


def parse_dates(s):
    """Parse 3 format tanggal yang ditemukan di sumber: YYYY-MM-DD, DD/MM/YYYY, 'D Mon YYYY'."""
    s = s.astype("object")
    iso = s.astype(str).str.match(ISO_DATE_RE)
    sl = s.astype(str).str.match(r"^\d{2}/\d{2}/\d{4}$")
    out = pd.to_datetime(s.where(iso), format="%Y-%m-%d", errors="coerce")
    out = out.fillna(pd.to_datetime(s.where(sl), format="%d/%m/%Y", errors="coerce"))
    return out.fillna(pd.to_datetime(s.where(~iso & ~sl), format="%d %b %Y", errors="coerce"))


def transform_table(name, df, clean_dims, issues):
    spec, types = TABLES[name], col_types(name)
    meta_cols = {c.split("|")[0]: c.split("|")[1].endswith("?") for c in META[name]["cols"]}
    defaults = {k: v.strip("'") for k, v in META[name].get("defaults", {}).items()}
    df = df.copy()
    # 1. trim spasi pada kolom teks
    for c, t in types.items():
        if t.startswith(("VARCHAR", "CHAR", "TEXT")):
            trimmed = df[c].notna() & (df[c] != df[c].str.strip())
            _issue(issues, name, c, "whitespace_trimmed", trimmed.sum(), "leading/trailing spaces removed")
            df[c] = df[c].str.strip()
    # 2. duplikat persis dibuang
    n0 = len(df); df = df.drop_duplicates()
    _issue(issues, name, "*", "duplicate_rows", n0 - len(df), "exact duplicates removed")
    # 3. PK ganda dengan isi berbeda -> pertahankan baris terakhir, catat
    dpk = df.duplicated(spec["pk"], keep="last")
    _issue(issues, name, spec["pk"], "conflicting_pk", dpk.sum(), "kept last row")
    df = df[~dpk]
    # 4. standardisasi tanggal transaksi + konsistensi dengan date_key
    if "transaction_date" in df.columns:
        nonISO = ~df.transaction_date.astype(str).str.match(ISO_DATE_RE)
        _issue(issues, name, "transaction_date", "non_iso_date_format", nonISO.sum(), "standardized to YYYY-MM-DD")
        parsed = parse_dates(df.transaction_date)
        from_key = pd.to_datetime(df.date_key, format="%Y%m%d", errors="coerce")
        mism = parsed.isna() | (parsed != from_key)
        _issue(issues, name, "transaction_date", "date_key_mismatch", mism.sum(), "re-derived from date_key")
        df["transaction_date"] = parsed.where(~mism, from_key).dt.strftime("%Y-%m-%d")
    # 5. standardisasi kategori
    for (t, c), canon in CANON.items():
        if t == name:
            m = {x.lower(): x for x in canon}
            new = df[c].str.lower().map(m)
            changed = (new != df[c]) & new.notna()
            _issue(issues, name, c, "category_variants", changed.sum(), "mapped to canonical value")
            unk = new.isna() & df[c].notna()
            _issue(issues, name, c, "unknown_category", unk.sum(), "kept as is")
            df[c] = new.fillna(df[c])
    # 6. NULL: kategori -> 'Unknown'; ukuran numerik tetap NULL
    for c, nullable in meta_cols.items():
        n = df[c].isna().sum()
        if not n:
            continue
        if c in defaults:
            df[c] = df[c].fillna(defaults[c]); _issue(issues, name, c, "null_values", n, f"filled '{defaults[c]}'")
        elif nullable:
            _issue(issues, name, c, "null_values", n, "kept NULL (not imputed)")
        else:
            _issue(issues, name, c, "null_required", n, "rows rejected")
            df = df[df[c].notna()]
    # 7. casting tipe
    for c, t in types.items():
        base = t.split("(")[0]
        if base in ("INTEGER", "BIGINT", "SMALLINT"):
            df[c] = pd.to_numeric(df[c]).round().astype("Int64")
        elif base == "NUMERIC":
            df[c] = pd.to_numeric(df[c])
        elif base == "DATE" and c not in ("transaction_date",):
            df[c] = pd.to_datetime(df[c], format="%Y-%m-%d").dt.strftime("%Y-%m-%d")
    # 8. integritas referensial terhadap dimensi yang sudah bersih
    rej = []
    for fk, dim in spec["fks"].items():
        ok = df[fk].isin(clean_dims[dim][TABLES[dim]["pk"]])
        _issue(issues, name, fk, "orphan_fk", (~ok).sum(), "rows rejected")
        if (~ok).any():
            rej.append(df[~ok]); df = df[ok]
    rejects = pd.concat(rej) if rej else df.iloc[0:0]
    return df.reset_index(drop=True), rejects


def transform_all(raw):
    clean, issues, rejects = {}, [], {}
    for t in ORDER:                                   # dimensi dulu agar FK bisa dicek
        clean[t], rej = transform_table(t, raw[t], clean, issues)
        if len(rej):
            rejects[t] = rej
    return clean, issues, rejects
