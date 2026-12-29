"""validate_dwh.py - menjalankan sql/05_dwh_validation.sql (setiap blok '-- name:' = 1 query yang harus mengembalikan 0 pelanggaran)."""
import re
from config import ROOT


def load_checks():
    txt = (ROOT / "sql" / "05_dwh_validation.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name:\s*", txt, flags=re.M)[1:]
    return [(p.split("\n", 1)[0].strip(), p.split("\n", 1)[1].strip().rstrip(";")) for p in parts]


def run_checks(cur):
    res = []
    for name, sql in load_checks():
        cur.execute(sql)
        v = cur.fetchone()[0]
        res.append((name, int(v) == 0, int(v)))
    return res
