"""extract.py - E: baca CSV sumber (semua kolom sebagai TEXT) + validasi struktur & tipe data."""
import pandas as pd
from config import RAW_DIR, TABLES
from schema_meta import ORDER, META


class ExtractError(Exception):
    pass


def col_types(table):
    return {c.split("|")[0]: c.split("|")[1].rstrip("?") for c in META[table]["cols"]}


def extract_all(cutoff=None):
    """Baca seluruh tabel. cutoff (int YYYYMMDD) membatasi tabel fakta -> simulasi data yang baru tiba bertahap."""
    out, problems = {}, []
    for t in ORDER:
        f = RAW_DIR / f"{t}.csv"
        if not f.exists():
            problems.append(f"{t}: file tidak ditemukan"); continue
        # keep_default_na=False: teks 'N/A' adalah nilai sah (bukan NULL); hanya string kosong dianggap NULL
        df = pd.read_csv(f, dtype=str, keep_default_na=False, na_values=[""])
        if list(df.columns) != TABLES[t]["cols"]:
            problems.append(f"{t}: kolom tidak sesuai skema"); continue
        if df.empty:
            problems.append(f"{t}: kosong"); continue
        for c, typ in col_types(t).items():                     # validasi tipe numerik
            if typ.split("(")[0] in ("INTEGER", "BIGINT", "SMALLINT", "NUMERIC"):
                bad = pd.to_numeric(df[c], errors="coerce").isna() & df[c].notna()
                if bad.any():
                    problems.append(f"{t}.{c}: {int(bad.sum())} nilai non-numerik")
        if cutoff and t.startswith("fact_"):
            df = df[pd.to_numeric(df["date_key"]) <= cutoff]
        out[t] = df.reset_index(drop=True)
    if problems:
        raise ExtractError("; ".join(problems))
    return out
