"""build_ddl_docs.py - Menghasilkan artefak Tahap 3 dari schema_meta.py + config.TABLES:
   sql/00_run_all.sql, 01_schemas_etl.sql, 02_dwh_tables.sql, 03_staging_tables.sql, 04_indexes.sql, 99_drop_all.sql
   docs/data_dictionary.md, docs/erd.dot|png|svg|mmd

Skrip memverifikasi lebih dulu bahwa metadata identik dengan skema yang dipakai generator data (config.TABLES).
Jalankan:  python build_ddl_docs.py
"""
import subprocess
import pandas as pd
from config import *
from schema_meta import META, ORDER, INACTIVE

SQL_DIR = ROOT / "sql"
SQL_DIR.mkdir(exist_ok=True)
DOCS_DIR.mkdir(exist_ok=True)


# ------------------------------------------------------------------ verifikasi konsistensi metadata <-> config
def parse(tbl):
    out = []
    for c in META[tbl]["cols"]:
        name, typ, desc, agg = c.split("|")
        out.append(dict(name=name, null=typ.endswith("?"), type=typ.rstrip("?"), desc=desc, agg=agg))
    return out


assert set(META) == set(TABLES) == set(ORDER), "Daftar tabel metadata tidak sama dengan config.TABLES"
for t in TABLES:
    assert [c["name"] for c in parse(t)] == TABLES[t]["cols"], f"Kolom {t} tidak sama dengan config.TABLES"
    for u in META[t].get("uniq", []):
        assert all(c in TABLES[t]["cols"] for c in u)

PK = {t: TABLES[t]["pk"] for t in TABLES}
FK = {t: TABLES[t]["fks"] for t in TABLES}
HDR = "-- Proyek: End-to-End Coal Mining BI | Database: PostgreSQL 14+ | File ini DIHASILKAN oleh python/build_ddl_docs.py\n"

# ------------------------------------------------------------------ 01 schemas + etl audit
sql01 = HDR + """-- Tahap 3 | 01: schema dan tabel audit ETL
CREATE SCHEMA IF NOT EXISTS staging;   -- data mentah apa adanya (semua TEXT) + metadata load
CREATE SCHEMA IF NOT EXISTS dwh;       -- data warehouse terstruktur: dim_* dan fact_* (star schema)
CREATE SCHEMA IF NOT EXISTS etl;       -- audit & monitoring proses ETL

COMMENT ON SCHEMA staging IS 'Landing area: salinan mentah CSV, semua kolom TEXT, tanpa constraint.';
COMMENT ON SCHEMA dwh     IS 'Data warehouse: star schema (dimension + fact) dengan PK/FK/CHECK lengkap.';
COMMENT ON SCHEMA etl     IS 'Log eksekusi ETL dan catatan masalah kualitas data.';

CREATE TABLE IF NOT EXISTS etl.load_log (
    load_id        BIGSERIAL    PRIMARY KEY,
    batch_id       INTEGER      NOT NULL,
    table_name     VARCHAR(60)  NOT NULL,
    load_type      VARCHAR(12)  NOT NULL CHECK (load_type IN ('FULL','INCREMENTAL')),
    started_at     TIMESTAMP    NOT NULL DEFAULT now(),
    finished_at    TIMESTAMP,
    rows_read      BIGINT,
    rows_loaded    BIGINT,
    rows_rejected  BIGINT,
    status         VARCHAR(10)  NOT NULL DEFAULT 'RUNNING' CHECK (status IN ('RUNNING','SUCCESS','FAILED')),
    message        TEXT
);
COMMENT ON TABLE etl.load_log IS 'Satu baris per tabel per eksekusi ETL (jumlah baris dibaca/dimuat/ditolak, status).';

CREATE TABLE IF NOT EXISTS etl.dq_issue (
    issue_id     BIGSERIAL    PRIMARY KEY,
    batch_id     INTEGER      NOT NULL,
    table_name   VARCHAR(60)  NOT NULL,
    column_name  VARCHAR(60),
    issue_type   VARCHAR(40)  NOT NULL,   -- duplicate_rows, null_values, non_iso_date_format, category_variants, ...
    row_count    BIGINT       NOT NULL,
    action_taken VARCHAR(120) NOT NULL,   -- mis. 'dedup', 'standardized to ISO', 'filled Unknown', 'kept NULL'
    logged_at    TIMESTAMP    NOT NULL DEFAULT now()
);
COMMENT ON TABLE etl.dq_issue IS 'Catatan masalah kualitas data yang ditemukan dan tindakan perbaikannya.';
"""
(SQL_DIR / "01_schemas_etl.sql").write_text(sql01, encoding="utf-8")


# ------------------------------------------------------------------ 02 dwh tables
def esc(s):
    return s.replace("'", "''")


def create_table(t):
    m, cols = META[t], parse(t)
    lines = []
    for c in cols:
        d = m.get("defaults", {}).get(c["name"])
        lines.append(f"    {c['name']:<24}{c['type']:<15}{'' if c['null'] else 'NOT NULL'}{(' DEFAULT ' + d) if d else ''}".rstrip())
    lines.append(f"    CONSTRAINT pk_{t} PRIMARY KEY ({PK[t]})")
    for u in m.get("uniq", []):
        name = f"uq_{t}_{u[0]}" if len(u) == 1 else f"uq_{t}_grain"
        lines.append(f"    CONSTRAINT {name} UNIQUE ({', '.join(u)})")
    for i, ck in enumerate(m.get("checks", []), 1):
        lines.append(f"    CONSTRAINT ck_{t}_{i} CHECK ({ck})")
    for col, dim in FK[t].items():
        lines.append(f"    CONSTRAINT fk_{t}_{col} FOREIGN KEY ({col}) REFERENCES dwh.{dim} ({PK[dim]})")
    body = ",\n".join(lines)
    return f"CREATE TABLE dwh.{t} (\n{body}\n);\n"


def comments(t):
    m = META[t]
    txt = m["desc"] + (f" Grain: {m['grain']}." if "grain" in m else "")
    out = [f"COMMENT ON TABLE dwh.{t} IS '{esc(txt)}';"]
    for c in parse(t):
        out.append(f"COMMENT ON COLUMN dwh.{t}.{c['name']} IS '{esc(c['desc'])}';")
    return "\n".join(out) + "\n"


sql02 = HDR + "-- Tahap 3 | 02: tabel Data Warehouse (12 dimensi, 14 fakta). Urutan = urutan ketergantungan FK.\n\n"
sql02 += "-- ===================== DIMENSI =====================\n\n"
for t in [x for x in ORDER if x.startswith("dim_")]:
    sql02 += f"-- {t}: {META[t]['desc']}\n" + create_table(t) + comments(t) + "\n"
sql02 += "-- ===================== FAKTA =====================\n\n"
for t in [x for x in ORDER if x.startswith("fact_")]:
    sql02 += f"-- {t}: {META[t]['desc']}\n-- Grain: {META[t]['grain']}\n" + create_table(t) + comments(t) + "\n"
(SQL_DIR / "02_dwh_tables.sql").write_text(sql02, encoding="utf-8")

# ------------------------------------------------------------------ 03 staging
sql03 = HDR + ("-- Tahap 3 | 03: tabel staging. Semua kolom TEXT agar data kotor (tanggal campur, NULL, dsb.) selalu bisa dimuat;\n"
               "-- pembersihan & casting tipe dilakukan pada langkah transform ETL (Tahap 4).\n\n")
for t in ORDER:
    cols = ",\n".join(f"    {c:<24}TEXT" for c in TABLES[t]["cols"])
    sql03 += (f"CREATE TABLE staging.stg_{t} (\n{cols},\n    _batch_id               INTEGER,\n"
              f"    _source_file            TEXT,\n    _loaded_at              TIMESTAMP DEFAULT now()\n);\n")
(SQL_DIR / "03_staging_tables.sql").write_text(sql03, encoding="utf-8")

# ------------------------------------------------------------------ 04 indexes
sql04 = HDR + ("-- Tahap 3 | 04: indeks pada kolom FK. Kolom pertama dari constraint UNIQUE (grain) sudah ter-index otomatis\n"
               "-- sehingga tidak dibuat ulang. Indeks mempercepat join, drill-through, dan DirectQuery/import incremental.\n\n")
n_idx = 0
for t in ORDER:
    lead = {u[0] for u in META[t].get("uniq", [])}
    for col in FK[t]:
        if col in lead:
            continue
        sql04 += f"CREATE INDEX idx_{t}_{col} ON dwh.{t} ({col});\n"
        n_idx += 1
sql04 += ("\n-- Indeks tambahan untuk pola query analitik yang sering dipakai\n"
          "CREATE INDEX idx_fact_sales_customer_date ON dwh.fact_sales (customer_key, date_key);\n"
          "CREATE INDEX idx_fact_hse_date_type ON dwh.fact_hse (date_key, incident_type_key);\n"
          "CREATE INDEX idx_fact_maintenance_equip_date ON dwh.fact_maintenance (equipment_key, date_key);\n"
          "CREATE INDEX idx_fact_hauling_pit_date ON dwh.fact_hauling (pit_key, date_key);\n"
          "ANALYZE;\n")
(SQL_DIR / "04_indexes.sql").write_text(sql04, encoding="utf-8")

(SQL_DIR / "99_drop_all.sql").write_text(
    HDR + "-- HATI-HATI: menghapus seluruh data proyek.\nDROP SCHEMA IF EXISTS staging CASCADE;\nDROP SCHEMA IF EXISTS dwh CASCADE;\nDROP SCHEMA IF EXISTS etl CASCADE;\n",
    encoding="utf-8")
(SQL_DIR / "00_run_all.sql").write_text(
    HDR + "-- Jalankan dari folder sql/ :  psql -d coal_mining_bi -f 00_run_all.sql\n"
          "\\set ON_ERROR_STOP on\n\\i 01_schemas_etl.sql\n\\i 02_dwh_tables.sql\n\\i 03_staging_tables.sql\n\\i 04_indexes.sql\n",
    encoding="utf-8")

# ------------------------------------------------------------------ Data Dictionary
counts = {}
for t in TABLES:
    f = RAW_DIR / f"{t}.csv"
    if f.exists():
        counts[t] = len(pd.read_csv(f).drop_duplicates())
rels = []                                    # (from_table, col, to_table, pk)
for t in ORDER:
    for col, dim in FK[t].items():
        rels.append((t, col, dim, PK[dim]))

md = ["# Data Dictionary - Coal Mining BI", "",
      "Dihasilkan otomatis dari `python/schema_meta.py` (sumber yang sama dengan DDL SQL). Database: **PostgreSQL**. "
      "Mata uang seluruh nilai uang: **USD**. Periode data: 2023-01-01 s/d 2026-11-30.", "",
      "## 1. Arsitektur schema", "",
      "| Schema | Fungsi |", "|---|---|",
      "| `staging` | Salinan mentah CSV (`stg_<tabel>`), seluruh kolom TEXT + `_batch_id`, `_source_file`, `_loaded_at` |",
      "| `dwh` | Star schema: 12 tabel dimensi `dim_*` dan 14 tabel fakta `fact_*` dengan PK, FK, UNIQUE (grain), CHECK |",
      "| `etl` | `load_log` (jejak eksekusi) dan `dq_issue` (masalah kualitas data + tindakan) |", "",
      "## 2. Konvensi", "",
      "- **Surrogate key** berakhiran `_key` (dimensi) atau `_id` (baris fakta); *natural key* diberi UNIQUE (mis. `equipment_code`, `employee_id`, `shipment_no`).",
      "- **`date_key`** = integer `YYYYMMDD` yang mereferensi `dim_date`. Fakta bulanan (`fact_cost`, `fact_target`, `fact_hse_exposure`, `fact_employee_perf`) memakai tanggal **1** setiap bulan.",
      "- **Unknown member**: `dim_employee.employee_key = 0` (kontraktor/non-karyawan). Kategori teks kosong diisi `'Unknown'`; ukuran numerik kosong dibiarkan **NULL** (tidak diimputasi).",
      "- **Perilaku agregasi** pada kolom ukuran: `ADD` = aditif (boleh SUM di semua dimensi); `SEMI` = semi-aditif (stok: jangan SUM lintas waktu, pakai saldo akhir periode); `NON` = non-aditif (rasio/harga/kualitas: hitung ulang dari komponen atau AVERAGE terbobot).",
      "- Tipe: `NUMERIC(p,s)` dipilih sesuai presisi data; `INTEGER` untuk key; `BIGINT` untuk key tabel fakta besar.", "",
      "## 3. Ringkasan tabel", "",
      "| Tabel | Jenis | Grain | Baris (setelah dedup) |", "|---|---|---|---:|"]
for t in ORDER:
    kind = "Dimensi" if t.startswith("dim_") else "Fakta"
    md.append(f"| `{t}` | {kind} | {META[t].get('grain', '1 baris = 1 anggota dimensi')} | {counts.get(t, 0):,} |")
md += ["", "## 4. Detail tabel", ""]
for i, t in enumerate(ORDER, 1):
    m = META[t]
    md += [f"### 4.{i} `{t}`", "", m["desc"], ""]
    if "grain" in m:
        md += [f"- **Grain:** {m['grain']}"]
    md += [f"- **Primary key:** `{PK[t]}`"]
    if m.get("uniq"):
        md += ["- **Unique:** " + "; ".join("(" + ", ".join(u) + ")" for u in m["uniq"])]
    if FK[t]:
        md += ["- **Foreign key:** " + ", ".join(f"`{c}` -> `{d}`" for c, d in FK[t].items())]
    md += ["", "| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |", "|--:|---|---|:-:|:-:|---|:-:|"]
    for n, c in enumerate(parse(t), 1):
        key = "PK" if c["name"] == PK[t] else ("FK" if c["name"] in FK[t] else
                                               ("UK" if any(len(u) == 1 and u[0] == c["name"] for u in m.get("uniq", [])) else ""))
        md.append(f"| {n} | `{c['name']}` | {c['type']} | {'Y' if c['null'] else 'N'} | {key} | {c['desc']} | {c['agg']} |")
    md.append("")
md += ["## 5. Relationship model (database vs Power BI)", "",
       "Semua FK berikut ada secara fisik di PostgreSQL. Kolom **Power BI** menyatakan apakah relationship dibuat *aktif* di model. "
       "Semua relationship: kardinalitas **Many-to-One** (fakta/anak -> dimensi/induk), arah filter **Single** (dimensi menyaring fakta). "
       "Tiga relationship dibuat non-aktif agar tidak ada dua jalur filter antara tabel yang sama (ambiguitas).", "",
       "| Dari (Many) | Kolom | Ke (One) | Kolom | Cardinality | Filter | Power BI | Catatan |", "|---|---|---|---|:-:|:-:|:-:|---|"]
for (a, col, b, pk) in rels:
    inactive = INACTIVE.get((a, col))
    md.append(f"| `{a}` | `{col}` | `{b}` | `{pk}` | M:1 | Single | {'Non-aktif' if inactive else 'Aktif'} | {inactive or ''} |")
md += ["", f"Total relationship: {len(rels)} (aktif {len(rels) - len(INACTIVE)}, non-aktif {len(INACTIVE)}).", ""]
(DOCS_DIR / "data_dictionary.md").write_text("\n".join(md), encoding="utf-8")

# ------------------------------------------------------------------ ERD (Graphviz + Mermaid)
dot = ['digraph ERD {', '  graph [rankdir=LR, splines=true, nodesep=0.35, ranksep=1.6, fontname="Helvetica", bgcolor="white", pad=0.3];',
       '  node [shape=plain, fontname="Helvetica", fontsize=10];', '  edge [color="#6b7280", arrowsize=0.7, penwidth=1.0];']
for t in ORDER:
    is_dim = t.startswith("dim_")
    head, body = ("#1d4ed8", "#eff6ff") if is_dim else ("#c2410c", "#fff7ed")
    rows = [f'<TR><TD COLSPAN="2" BGCOLOR="{head}"><FONT COLOR="white"><B>{t}</B></FONT></TD></TR>']
    for c in parse(t):
        n = c["name"]
        tag = "PK" if n == PK[t] else ("FK" if n in FK[t] else "")
        label = f"<B>{n}</B>" if tag else n
        rows.append(f'<TR><TD ALIGN="LEFT" BGCOLOR="{body}" PORT="{n}">{label}</TD>'
                    f'<TD ALIGN="RIGHT" BGCOLOR="{body}"><FONT COLOR="#6b7280">{tag or "&#160;"}</FONT></TD></TR>')
    dot.append(f'  {t} [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3">{"".join(rows)}</TABLE>>];')
for (a, col, b, pk) in rels:
    style = ' style=dashed color="#dc2626"' if (a, col) in INACTIVE else ""
    dot.append(f'  {a}:{col}:e -> {b}:{pk}:w [arrowhead=none arrowtail=crow dir=both{style}];')
dot.append("}")
(DOCS_DIR / "erd.dot").write_text("\n".join(dot), encoding="utf-8")
for fmt, extra in (("png", ["-Gdpi=110"]), ("svg", [])):
    subprocess.run(["dot", f"-T{fmt}", *extra, str(DOCS_DIR / "erd.dot"), "-o", str(DOCS_DIR / f"erd.{fmt}")], check=True)

mm = ["erDiagram"]
for (a, col, b, pk) in rels:
    mm.append(f'    {b} ||--o{{ {a} : "{col}"')
for t in ORDER:
    mm.append(f"    {t} {{")
    for c in parse(t):
        if c["name"] == PK[t]:
            mm.append(f"        {c['type'].split('(')[0].lower()} {c['name']} PK")
        elif c["name"] in FK[t]:
            mm.append(f"        {c['type'].split('(')[0].lower()} {c['name']} FK")
    mm.append("    }")
(DOCS_DIR / "erd.mmd").write_text("\n".join(mm), encoding="utf-8")

print(f"OK: 6 file SQL, data_dictionary.md ({len(rels)} relationship, {n_idx}+4 indeks), erd.dot/png/svg/mmd")
