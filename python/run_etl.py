"""run_etl.py - orkestrasi ETL: Extract -> Staging -> Transform -> Load dwh -> Validasi (sebelum COMMIT).

Pemakaian:
  python run_etl.py --mode full
  python run_etl.py --mode incremental
  python run_etl.py --mode full --cutoff 20261031     # simulasi: hanya data s/d 31 Okt 2026 yang tersedia
Koneksi: PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD. Seluruh muat dwh dalam SATU transaksi: gagal validasi = ROLLBACK.
"""
import argparse, sys, time
import pandas as pd
from config import ROOT
from schema_meta import ORDER
from etl import db, extract, transform, load, validate_dwh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["full", "incremental"], default="full")
    ap.add_argument("--cutoff", type=int, default=None)
    a = ap.parse_args()
    t0 = time.time()
    logc = db.connect(autocommit=True); lc = logc.cursor()           # koneksi log terpisah: log tetap tersimpan walau ROLLBACK
    lc.execute("SELECT coalesce(max(batch_id),0)+1 FROM etl.load_log"); batch = lc.fetchone()[0]
    load_ids = {}
    for t in ORDER:
        lc.execute("INSERT INTO etl.load_log (batch_id, table_name, load_type) VALUES (%s,%s,%s) RETURNING load_id",
                   (batch, t, a.mode.upper())); load_ids[t] = lc.fetchone()[0]
    status, msg, inserted, rejected, raw, clean = "FAILED", "", {}, {}, {}, {}
    try:
        print(f"[batch {batch}] mode={a.mode} cutoff={a.cutoff}")
        raw = extract.extract_all(a.cutoff);                       print(f"  E  extract   : {sum(map(len, raw.values())):>9,} baris, 26 tabel ({time.time()-t0:.1f}s)")
        clean, issues, rejects = transform.transform_all(raw);     print(f"  T  transform : {sum(map(len, clean.values())):>9,} baris bersih, {len(issues)} catatan DQ ({time.time()-t0:.1f}s)")
        rejected = {t: len(r) for t, r in rejects.items()}
        if rejects:
            (ROOT / "data" / "processed" / "rejects").mkdir(parents=True, exist_ok=True)
            for t, r in rejects.items():
                r.to_csv(ROOT / "data" / "processed" / "rejects" / f"{t}_rejected.csv", index=False)
        conn = db.connect(); cur = conn.cursor()
        load.load_staging(cur, raw, batch);                        print(f"  L  staging   : dimuat ({time.time()-t0:.1f}s)")
        inserted = load.full_load(cur, clean) if a.mode == "full" else load.incremental_load(cur, clean)
        print(f"  L  dwh       : {sum(inserted.values()):>9,} baris {'dimuat' if a.mode == 'full' else 'diproses (insert/upsert)'} ({time.time()-t0:.1f}s)")
        # validasi sebelum COMMIT
        fails = []
        for t in ORDER:
            cur.execute(f"SELECT count(*) FROM dwh.{t}"); n = cur.fetchone()[0]
            if n != len(clean[t]):
                fails.append(f"jumlah baris {t}: dwh={n} vs sumber={len(clean[t])}")
        for name, ok, v in validate_dwh.run_checks(cur):
            if not ok:
                fails.append(f"{name} ({v} pelanggaran)")
        print(f"  V  validasi  : {len(validate_dwh.load_checks())} uji SQL + 26 uji jumlah baris -> {'LULUS' if not fails else 'GAGAL'}")
        if fails:
            conn.rollback(); msg = " | ".join(fails); print("  ROLLBACK:", msg)
        else:
            conn.commit(); status = "SUCCESS"
        for i in issues:                                             # catat DQ
            lc.execute("INSERT INTO etl.dq_issue (batch_id, table_name, column_name, issue_type, row_count, action_taken) "
                       "VALUES (%s,%s,%s,%s,%s,%s)", (batch, i["table_name"], i["column_name"], i["issue_type"], i["row_count"], i["action_taken"]))
    except Exception as e:                                           # noqa
        msg = f"{type(e).__name__}: {e}"; print("  ERROR:", msg)
    finally:
        for t in ORDER:
            lc.execute("UPDATE etl.load_log SET finished_at=now(), rows_read=%s, rows_loaded=%s, rows_rejected=%s, status=%s, message=%s WHERE load_id=%s",
                       (len(raw[t]) if t in raw else None, inserted.get(t), rejected.get(t, 0), status, msg or None, load_ids[t]))
    print(f"  => {status} dalam {time.time()-t0:.1f}s")
    sys.exit(0 if status == "SUCCESS" else 1)


if __name__ == "__main__":
    main()
