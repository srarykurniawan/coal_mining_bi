# Arsitektur & Keputusan Desain

## 1. Alur data end-to-end

```mermaid
flowchart LR
  G[generate_data.py<br/>data sintetis] --> R[(data/raw CSV<br/>26 tabel + anomali terkontrol)]
  R --> E[Extract<br/>validasi skema & tipe]
  E --> S[(staging.stg_*<br/>TEXT apa adanya)]
  E --> T[Transform<br/>dedup, tanggal ISO, kategori baku, NULL]
  T --> V{Validasi<br/>18 uji SQL + jumlah baris}
  V -- lulus --> D[(dwh: 12 dim + 14 fact<br/>star schema)]
  V -- gagal --> X[ROLLBACK + etl.load_log FAILED]
  D --> P[Power BI<br/>model + 127 DAX measure]
  P --> H[5 halaman dashboard<br/>+ insight]
  T -.catatan.-> Q[(etl.dq_issue)]
```

## 2. Keputusan desain dan alasannya

| Keputusan | Alasan |
|---|---|
| **Star schema**, 12 dimensi + 14 fakta, Power BI relationship Many-to-One, filter Single | Model sederhana, cepat, dan DAX mudah diprediksi. Tidak ada many-to-many atau bidirectional |
| **Grain eksplisit** per fakta dan dipaksa oleh `UNIQUE` di database | Mencegah baris ganda yang diam-diam menggandakan angka |
| **Rantai sebab-akibat** pada data sintetis: cuaca -> jam operasi -> trips -> produksi -> stok -> shipment -> revenue; usage -> work order & BBM -> biaya | Insight bermakna dan semua angka dapat direkonsiliasi (18 uji SQL), bukan angka acak |
| **Target dan biaya per area-bulan**, bukan per pit/hari | Meniru praktik nyata; measure target memakai guard `ISFILTERED` agar tidak menyesatkan |
| **`date_key` integer `YYYYMMDD`**; fakta bulanan memakai tanggal 1 | Join cepat, satu sumbu waktu (`dim_date`) untuk seluruh model |
| **Unknown member** `employee_key = 0` (kontraktor) | Insiden kontraktor tidak hilang dari LTIFR |
| **3 relationship non-aktif** (`fact_hauling.pit_key`, `fact_sales.area_key`, `fact_hse.employee_key`) | Menghindari dua jalur filter yang ambigu di Power BI |
| **Staging TEXT, dwh bertipe kuat + CHECK** | Data kotor selalu bisa masuk staging; dwh menolak data tidak konsisten |
| **Validasi sebelum COMMIT** dalam satu transaksi | DWH tidak pernah berisi data setengah-benar |
| **Incremental idempoten** (watermark per bulan + `ON CONFLICT DO NOTHING`) | Aman dijalankan ulang dan menangani data terlambat |
| **Semua uang dalam USD** | Standar ekspor batubara; menghindari efek kurs pada analisis |
| **NULL numerik tidak diimputasi** | Rata-rata tidak bias; DAX `AVERAGE` mengabaikan kosong |
| **Satu sumber metadata** (`config.py`, `schema_meta.py`, `dax_library.py`) | DDL, kamus data, ERD, ETL, dokumen DAX, dan spesifikasi dashboard dihasilkan dari sumber yang sama sehingga tidak bisa saling bertentangan |

## 3. Skala data

| Item | Nilai |
|---|---|
| Periode | 2023-01-01 s/d 2026-11-30 (dim_date sampai 2026-12-31) |
| Total baris | 901.368 mentah, 901.159 setelah dedup |
| Produksi | ±12-13 Mt/tahun, 3 area, 8 pit, 92 unit alat, 1.200 karyawan |
| Pelanggan / tujuan | 16 pelanggan (4 domestik DMO), 15 tujuan |
