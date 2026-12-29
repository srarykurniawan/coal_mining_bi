# Panduan Implementasi & Dokumentasi Final

Proyek **End-to-End Coal Mining Business Intelligence Dashboard** (data sintetis, PostgreSQL + Python + Power BI). Panduan ini ditujukan agar seluruh proyek dapat dibangun ulang dari nol.

## 0. Prasyarat & setup

| Komponen | Versi uji |
|---|---|
| Python | 3.12 (paket: `requirements.txt` = pandas, numpy, psycopg2-binary, matplotlib) |
| PostgreSQL | 16 (kompatibel 14+) |
| Graphviz | opsional, untuk regenerasi ERD (`dot`) |
| Power BI Desktop | terbaru (untuk membangun `.pbix`) |

```bash
pip install -r requirements.txt
createdb coal_mining_bi
export PGHOST=localhost PGPORT=5432 PGUSER=postgres PGPASSWORD=*** PGDATABASE=coal_mining_bi
```

**Alternatif tanpa instalasi manual:** `cp .env.example .env && docker compose up -d --build` menjalankan PostgreSQL + seluruh pipeline otomatis. Lihat `docs/docker_guide.md`.

## 1. Struktur folder

```
coal_mining_bi/
├── .dockerignore
├── .env
├── .env.example
├── .gitattributes
├── .github/
│   └── workflows/
│       └── ci.yml
├── .gitignore
├── Dockerfile
├── Makefile
├── README.md
├── data/
│   ├── processed/   (1 file)
│   ├── raw/   (28 file)
│   └── staging/   (1 file)
├── docker/
│   ├── entrypoint.sh
│   └── pgadmin/
│       └── servers.json
├── docker-compose.yml
├── docs/
│   ├── architecture.md
│   ├── business_insights.md
│   ├── charts/   (5 file)
│   ├── dashboard_design.md
│   ├── data_dictionary.md
│   ├── dax_validation_report_tahap5.md
│   ├── ddl_test_report_tahap3.md
│   ├── docker_guide.md
│   ├── erd.dot
│   ├── erd.mmd
│   ├── erd.png
│   ├── erd.svg
│   ├── etl_test_report_tahap4.md
│   ├── implementation_guide.md
│   ├── mockups/   (10 file)
│   ├── validation_report_tahap2.md
│   └── wireframes/   (5 file)
├── powerbi/
│   ├── dax_measures.md
│   ├── measures.csv
│   ├── measures_all.dax
│   ├── model_setup.md
│   ├── power_query_m.md
│   └── theme.json
├── python/
│   ├── analysis_insights.py
│   ├── build_dashboard_spec.py
│   ├── build_ddl_docs.py
│   ├── build_powerbi_docs.py
│   ├── config.py
│   ├── dashboard_layout.py
│   ├── dax_library.py
│   ├── etl/
│   │   ├── __init__.py
│   │   ├── db.py
│   │   ├── extract.py
│   │   ├── load.py
│   │   ├── transform.py
│   │   └── validate_dwh.py
│   ├── generate_data.py
│   ├── mockup_data.py
│   ├── mockup_lib.py
│   ├── render_dashboard_mockups.py
│   ├── run_etl.py
│   ├── schema_meta.py
│   └── validate.py
├── requirements.txt
└── sql/
    ├── 00_run_all.sql
    ├── 01_schemas_etl.sql
    ├── 02_dwh_tables.sql
    ├── 03_staging_tables.sql
    ├── 04_indexes.sql
    ├── 05_dwh_validation.sql
    ├── 06_analysis_queries.sql
    └── 99_drop_all.sql
```

## 2. Tahapan pengerjaan

### Tahap 1 - Arsitektur & model dimensional
- **Tujuan:** menetapkan alur data, star schema, grain, relationship. **Hasil:** `docs/architecture.md`.
- **Validasi:** konsistensi diuji otomatis oleh tahap berikutnya (skema dipakai generator, DDL, ETL).
- **Berlanjut ke:** Tahap 2 (skema tabel dipakai generator).

### Tahap 2 - Dataset sintetis
- **Langkah:** `cd python && python generate_data.py && python validate.py`
- **Script:** `config.py` (skema + parameter), `generate_data.py` (rantai sebab-akibat + injeksi anomali), `validate.py`.
- **Output:** 26 CSV di `data/raw` + `_anomaly_log.csv`. **Validasi:** `docs/validation_report_tahap2.md` = **169/169 uji lulus** (struktur, anomali, integritas, rekonsiliasi, kewajaran bisnis); hasil identik pada seed yang sama.
- **Berlanjut ke:** Tahap 3 (skema) dan Tahap 4 (CSV = sumber ETL).

### Tahap 3 - Database (DDL), Data Dictionary, ERD
- **Langkah:** `cd sql && psql -d coal_mining_bi -f 00_run_all.sql`; regenerasi dokumen: `python build_ddl_docs.py`.
- **Script:** `schema_meta.py` -> `01_schemas_etl.sql`, `02_dwh_tables.sql`, `03_staging_tables.sql`, `04_indexes.sql`.
- **Output:** schema `staging`, `dwh`, `etl` (26+26+2 tabel, 46 FK, 59 CHECK, 39 indeks), `docs/data_dictionary.md`, `docs/erd.png`.
- **Validasi:** DDL dijalankan di PostgreSQL; data nyata dimuat; 6/6 data buruk ditolak constraint (`docs/ddl_test_report_tahap3.md`).
- **Berlanjut ke:** Tahap 4 (tabel tujuan).

### Tahap 4 - ETL
- **Langkah:** `python run_etl.py --mode full` (awal) lalu `--mode incremental` (data baru).
- **Script:** `etl/extract.py` (validasi skema/tipe), `transform.py` (dedup, tanggal ISO, kategori baku, NULL), `load.py` (staging, full, incremental), `validate_dwh.py` + `sql/05_dwh_validation.sql`.
- **Output:** 901.159 baris di `dwh` (~22 detik), jejak di `etl.load_log` dan `etl.dq_issue`.
- **Validasi:** 18 uji SQL + 26 uji jumlah baris sebelum COMMIT; incremental = full; idempoten; rollback saat data rusak (`docs/etl_test_report_tahap4.md`).
- **Berlanjut ke:** Tahap 5 (Power BI membaca schema `dwh`).

### Tahap 5 - Model Power BI & DAX
- **Langkah:** ikuti `powerbi/power_query_m.md` (koneksi), `powerbi/model_setup.md` (relationship, date table, hierarki), tempel `powerbi/measures_all.dax` di DAX query view.
- **Script:** `dax_library.py` (127 measure) -> `build_powerbi_docs.py`.
- **Output:** `dax_measures.md` (8 butir per measure, dependensi 5 level), `measures_all.dax`, `measures.csv`.
- **Validasi:** lint statis 0 temuan; 14/14 uji identitas; contoh hasil dari SQL independen (`docs/dax_validation_report_tahap5.md`).
- **Berlanjut ke:** Tahap 6 (measure dipakai visual).

### Tahap 6 - Dashboard 5 halaman & UI/UX
- **Langkah:** impor `powerbi/theme.json` (View > Themes > Browse), bangun halaman sesuai `docs/dashboard_design.md` (koordinat piksel tiap visual), lalu jalankan uji penerimaan (bagian 5 dokumen tersebut).
- **Script:** `build_dashboard_spec.py` (spesifikasi + tema) dan `render_dashboard_mockups.py` (mockup).
- **Output:** spesifikasi 59 visual pada 5 halaman + 30 visual pada 3 halaman drill-through + 2 tooltip; **10 mockup beresolusi penuh bertenaga data nyata** (`docs/mockups/`), 5 wireframe ukuran, `theme.json`.
- **Validasi:** setiap measure/kolom yang dirujuk divalidasi terhadap pustaka DAX dan skema; grid 12 kolom; mockup memeriksa bahwa 89 visual spesifikasi semuanya tergambar, field KPI sama dengan spesifikasi, dan nilai utama cocok dengan pustaka DAX.
- **Berlanjut ke:** Tahap 7.

### Tahap 7 - Insight bisnis & rekomendasi
- **Langkah:** `python analysis_insights.py`. **Output:** `docs/business_insights.md`, `sql/06_analysis_queries.sql` (28 query), 5 grafik.
- **Validasi:** seluruh angka dihitung dari database (bukan ditulis manual); pernyataan sensitif diberi batasan eksplisit.

## 3. Pemeriksaan deliverable (13 butir brief)

| # | Deliverable | Lokasi | Status |
|--:|---|---|---|
| 1 | Dataset sintetis | `data/raw/*.csv`, `python/generate_data.py` | Selesai |
| 2 | Data Dictionary | `docs/data_dictionary.md` | Selesai |
| 3 | ERD | `docs/erd.png`, `.svg`, `.mmd` | Selesai |
| 4 | Dimensional data model | `docs/architecture.md`, `powerbi/model_setup.md` | Selesai |
| 5 | Database SQL | `sql/01-04` | Selesai, teruji di PostgreSQL 16 |
| 6 | ETL Python | `python/run_etl.py`, `python/etl/` | Selesai, teruji (full, incremental, rollback) |
| 7 | SQL transformasi & analisis | `sql/05_dwh_validation.sql`, `06_analysis_queries.sql` | Selesai |
| 8 | Power BI data model | `powerbi/model_setup.md`, `power_query_m.md` | Spesifikasi siap; **dibangun di Power BI Desktop** |
| 9 | DAX Measures Library | `powerbi/dax_measures.md`, `measures_all.dax` | Selesai (127 measure, lint 0 temuan); **belum dijalankan di engine DAX** |
| 10 | 5 halaman dashboard | `docs/dashboard_design.md` + wireframe + `theme.json` | Spesifikasi siap; **file `.pbix` belum dibuat** |
| 11 | Layout & UI/UX | `docs/dashboard_design.md` | Selesai |
| 12 | Dokumentasi implementasi | dokumen ini + `README.md` + `docs/docker_guide.md` | Selesai |
| 13 | Business insights & rekomendasi | `docs/business_insights.md` | Selesai |

## 4. Batasan yang perlu diketahui

- **`.pbix` tidak dibuat**: membutuhkan Power BI Desktop. DAX tervalidasi secara statis dan terhadap SQL independen, belum oleh engine DAX; gunakan *uji penerimaan* di `dashboard_design.md` setelah membangun.
- `theme.json` dibuat mengikuti skema tema Power BI tetapi belum diimpor ke aplikasinya; bila ada properti yang ditolak, hapus properti tersebut dan impor ulang.
- Data **sintetis**: pola (cuaca, harga, kerusakan alat) dihasilkan oleh aturan generator; insight mendemonstrasikan metode, bukan fakta perusahaan nyata.
- Laba per pit adalah alokasi estimasi; biaya tercatat per area-bulan.

## 5. Pemecahan masalah

| Gejala | Penyebab & solusi |
|---|---|
| `psycopg2.OperationalError` | Environment `PGHOST/PGPORT/PGUSER/PGPASSWORD/PGDATABASE` belum diatur |
| ETL gagal "validasi GAGAL" | Baca pesan di `etl.load_log.message`; dwh otomatis di-rollback. Periksa CSV sumber yang berubah |
| Status kontraktor jadi NULL | Baca CSV tanpa `keep_default_na=False` ('N/A' terbaca NULL). Gunakan `extract.py` |
| Angka Power BI berbeda dari contoh hasil | Periksa relationship non-aktif, *Mark as date table*, slicer sinkron, konteks (tahun 2025 / Okt 2026) |
| Measure target kosong | Disengaja: pit/shift/pelanggan difilter (target hanya per area-bulan) |
| Insight berubah setelah data diganti | Normal: jalankan ulang `analysis_insights.py` (semua angka dihitung ulang) |
