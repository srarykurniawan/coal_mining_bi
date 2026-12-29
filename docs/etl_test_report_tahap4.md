# Laporan Uji ETL Tahap 4 (PostgreSQL 16)

Perintah: `python run_etl.py --mode full|incremental [--cutoff YYYYMMDD]`

| Uji | Hasil |
|---|---|
| Extract: 26 CSV, validasi kolom & tipe numerik | 901.368 baris dibaca, 0 masalah |
| Transform: dedup, tanggal ISO, kategori baku, NULL | 901.159 baris bersih; 209 duplikat dibuang |
| Full Load (1 transaksi) | 901.159 baris dimuat, 23,5 detik |
| Validasi pra-COMMIT | 18 uji SQL + 26 uji jumlah baris = LULUS |
| Incremental: Full s/d 31 Okt 2026 (882.131 baris) lalu `--mode incremental` | +21.846 baris diproses, max date_key 20261130 |
| Hasil incremental vs Full Load | identik (revenue 3.355.428.312 USD; 1.989 shipment; 394.680 usage) |
| Idempotensi: incremental dijalankan ulang | tidak ada duplikat, semua uji lulus |
| Rollback: 1 nilai hauling dirusak (+500 ton) | validasi GAGAL -> ROLLBACK, dwh tetap utuh (202.382 baris), `etl.load_log` = FAILED + pesan |

## Catatan kualitas data (`etl.dq_issue`)
Seluruh anomali yang disisipkan di Tahap 2 terdeteksi dan ditangani: duplikat (fact_sales 7, fact_maintenance 183, fact_hse 19),
format tanggal campuran (59 / 1.226 / 57 setelah dedup), NULL kategori diisi 'Unknown', NULL ukuran numerik dibiarkan NULL
(ash 42, sulphur 64, productivity_score 1.031), kategori non-baku dipetakan (customer_type 3 + 2 spasi, department 12 + 12 spasi).
Selisih angka terhadap `_anomaly_log.csv` Tahap 2 hanya karena log Tahap 2 menghitung baris duplikat juga; ETL menghitung setelah dedup.
