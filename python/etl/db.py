"""db.py - koneksi PostgreSQL & helper COPY. Konfigurasi: PGHOST/PGPORT/PGDATABASE/PGUSER/PGPASSWORD atau POSTGRES_* (dari .env)."""
import os
from io import StringIO
import psycopg2


def _env(*names, default=None):
    for n in names:
        v = os.getenv(n)
        if v not in (None, ""):
            return v
    return default


def connect(autocommit=False):
    """Koneksi dari PG* (prioritas) atau POSTGRES_* (dari .env). Host default: localhost."""
    c = psycopg2.connect(host=_env("PGHOST", default="localhost"), port=_env("PGPORT", "POSTGRES_PORT", default="5432"),
                         dbname=_env("PGDATABASE", "POSTGRES_DB", default="coal_mining_bi"), user=_env("PGUSER", "POSTGRES_USER", default="postgres"),
                         password=_env("PGPASSWORD", "POSTGRES_PASSWORD"))
    c.autocommit = autocommit
    return c


def copy_df(cur, df, target, cols):
    """COPY DataFrame -> tabel (NaN/NA -> NULL). Mengembalikan jumlah baris."""
    buf = StringIO()
    df[cols].to_csv(buf, index=False, header=False, na_rep="")
    buf.seek(0)
    cur.copy_expert(f"COPY {target} ({', '.join(cols)}) FROM STDIN WITH (FORMAT csv)", buf)
    return len(df)
