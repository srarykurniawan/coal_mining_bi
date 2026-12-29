"""load.py - L: muat staging (TEXT) dan dwh (Full Load / Incremental Load)."""
import pandas as pd
from config import TABLES
from schema_meta import ORDER
from etl.db import copy_df


def load_staging(cur, raw, batch_id):
    cur.execute("TRUNCATE " + ", ".join(f"staging.stg_{t}" for t in ORDER))
    for t in ORDER:
        df = raw[t].assign(_batch_id=str(batch_id), _source_file=f"{t}.csv")
        copy_df(cur, df, f"staging.stg_{t}", TABLES[t]["cols"] + ["_batch_id", "_source_file"])


def full_load(cur, clean):
    """Full Load: kosongkan seluruh tabel dwh lalu muat ulang (satu transaksi)."""
    cur.execute("TRUNCATE " + ", ".join(f"dwh.{t}" for t in ORDER))
    return {t: copy_df(cur, clean[t], f"dwh.{t}", TABLES[t]["cols"]) for t in ORDER}


def incremental_load(cur, clean):
    """Incremental Load.
    - Dimensi : UPSERT (baris baru ditambah, baris berubah diperbarui) berdasarkan PK.
    - Fakta   : hanya baris dengan date_key >= awal bulan watermark (max date_key di dwh) dimuat ke tabel temp, lalu
                INSERT ... ON CONFLICT DO NOTHING -> aman dijalankan ulang (idempoten), tumpang-tindih satu bulan
                menangani data terlambat tanpa duplikasi."""
    inserted = {}
    for t in ORDER:
        cols, pk = TABLES[t]["cols"], TABLES[t]["pk"]
        df = clean[t]
        if t.startswith("fact_"):
            cur.execute(f"SELECT coalesce(max(date_key), 0) FROM dwh.{t}")
            wm = cur.fetchone()[0]
            df = df[df.date_key >= (wm // 100) * 100 + 1]
        cur.execute(f"CREATE TEMP TABLE tmp_{t} (LIKE dwh.{t} INCLUDING DEFAULTS) ON COMMIT DROP")
        copy_df(cur, df, f"tmp_{t}", cols)
        collist = ", ".join(cols)
        if t.startswith("dim_"):
            sets = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols if c != pk)
            cur.execute(f"INSERT INTO dwh.{t} ({collist}) SELECT {collist} FROM tmp_{t} "
                        f"ON CONFLICT ({pk}) DO UPDATE SET {sets}")
        else:
            cur.execute(f"INSERT INTO dwh.{t} ({collist}) SELECT {collist} FROM tmp_{t} ON CONFLICT DO NOTHING")
        inserted[t] = cur.rowcount
    return inserted
