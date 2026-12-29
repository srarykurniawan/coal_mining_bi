# Laporan Uji DDL Tahap 3 (PostgreSQL 16)

Diuji pada PostgreSQL 16.16 dengan `sql/00_run_all.sql`, lalu uji muat data nyata (skrip uji sekali pakai; fungsinya kini dilakukan `python/run_etl.py`).

## Objek database yang terbentuk
| Objek | Jumlah |
|---|---:|
| Tabel `dwh` (12 dim + 14 fact) | 26 |
| Tabel `staging` (`stg_*`) | 26 |
| Tabel `etl` (`load_log`, `dq_issue`) | 2 |
| Foreign key | 46 |
| CHECK constraint | 59 |
| Indeks (di luar PK/UNIQUE) | 39 |

## Hasil uji dengan data nyata
| Uji | Hasil |
|---|---|
| Muat 26 CSV mentah ke `staging` (TEXT) | 901.368 baris = jumlah baris CSV |
| Muat data bersih (dedup, tanggal ISO, Unknown) ke `dwh` | 901.159 baris, tanpa pelanggaran constraint |
| SUM revenue & coal_ton di DB vs pandas | identik (3.355.428.312 USD; 51.547.574 ton) |
| Join fakta -> pit -> area -> date | berjalan benar |
| Constraint menolak data buruk | 6/6 ditolak: revenue != volume x harga, FK yatim, grain ganda, stok negatif, jam usage tak seimbang, lost_days non-LTI |

## Catatan untuk ETL Tahap 4
1. **Baca CSV dengan `keep_default_na=False, na_values=[""]`.** Teks `N/A` (status kontraktor) dan nilai sah lain akan salah terbaca sebagai NULL oleh pandas bila memakai default.
2. `gcv_gar_kcal` tersimpan sebagai `4213.0` di CSV, harus di-cast ke integer sebelum dimuat ke kolom `INTEGER`.
3. Urutan muat: ikuti `ORDER` di `schema_meta.py` (dimensi dulu, lalu fakta).
4. NULL kategori diisi `'Unknown'`; NULL ukuran numerik (ash, sulphur, productivity_score) dibiarkan NULL.
