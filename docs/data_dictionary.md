# Data Dictionary - Coal Mining BI

Dihasilkan otomatis dari `python/schema_meta.py` (sumber yang sama dengan DDL SQL). Database: **PostgreSQL**. Mata uang seluruh nilai uang: **USD**. Periode data: 2023-01-01 s/d 2026-11-30.

## 1. Arsitektur schema

| Schema | Fungsi |
|---|---|
| `staging` | Salinan mentah CSV (`stg_<tabel>`), seluruh kolom TEXT + `_batch_id`, `_source_file`, `_loaded_at` |
| `dwh` | Star schema: 12 tabel dimensi `dim_*` dan 14 tabel fakta `fact_*` dengan PK, FK, UNIQUE (grain), CHECK |
| `etl` | `load_log` (jejak eksekusi) dan `dq_issue` (masalah kualitas data + tindakan) |

## 2. Konvensi

- **Surrogate key** berakhiran `_key` (dimensi) atau `_id` (baris fakta); *natural key* diberi UNIQUE (mis. `equipment_code`, `employee_id`, `shipment_no`).
- **`date_key`** = integer `YYYYMMDD` yang mereferensi `dim_date`. Fakta bulanan (`fact_cost`, `fact_target`, `fact_hse_exposure`, `fact_employee_perf`) memakai tanggal **1** setiap bulan.
- **Unknown member**: `dim_employee.employee_key = 0` (kontraktor/non-karyawan). Kategori teks kosong diisi `'Unknown'`; ukuran numerik kosong dibiarkan **NULL** (tidak diimputasi).
- **Perilaku agregasi** pada kolom ukuran: `ADD` = aditif (boleh SUM di semua dimensi); `SEMI` = semi-aditif (stok: jangan SUM lintas waktu, pakai saldo akhir periode); `NON` = non-aditif (rasio/harga/kualitas: hitung ulang dari komponen atau AVERAGE terbobot).
- Tipe: `NUMERIC(p,s)` dipilih sesuai presisi data; `INTEGER` untuk key; `BIGINT` untuk key tabel fakta besar.

## 3. Ringkasan tabel

| Tabel | Jenis | Grain | Baris (setelah dedup) |
|---|---|---|---:|
| `dim_date` | Dimensi | 1 baris = 1 anggota dimensi | 1,461 |
| `dim_mining_area` | Dimensi | 1 baris = 1 anggota dimensi | 3 |
| `dim_coal_type` | Dimensi | 1 baris = 1 anggota dimensi | 3 |
| `dim_pit` | Dimensi | 1 baris = 1 anggota dimensi | 8 |
| `dim_shift` | Dimensi | 1 baris = 1 anggota dimensi | 3 |
| `dim_equipment` | Dimensi | 1 baris = 1 anggota dimensi | 92 |
| `dim_employee` | Dimensi | 1 baris = 1 anggota dimensi | 1,201 |
| `dim_customer` | Dimensi | 1 baris = 1 anggota dimensi | 16 |
| `dim_destination` | Dimensi | 1 baris = 1 anggota dimensi | 15 |
| `dim_stockpile` | Dimensi | 1 baris = 1 anggota dimensi | 3 |
| `dim_cost_category` | Dimensi | 1 baris = 1 anggota dimensi | 8 |
| `dim_incident_type` | Dimensi | 1 baris = 1 anggota dimensi | 5 |
| `fact_production` | Fakta | 1 baris = 1 tanggal x 1 pit x 1 shift | 34,320 |
| `fact_hauling` | Fakta | 1 baris = 1 tanggal x 1 dump truck x 1 shift (hanya shift dengan trip > 0) | 202,382 |
| `fact_sales` | Fakta | 1 baris = 1 shipment / invoice | 1,989 |
| `fact_inventory` | Fakta | 1 baris = 1 tanggal x 1 stockpile x 1 jenis batubara | 8,580 |
| `fact_cost` | Fakta | 1 baris = 1 bulan (date_key = tanggal 1) x 1 area x 1 kategori biaya | 1,128 |
| `fact_equipment_usage` | Fakta | 1 baris = 1 tanggal x 1 alat x 1 shift | 394,680 |
| `fact_maintenance` | Fakta | 1 baris = 1 work order | 61,333 |
| `fact_fuel` | Fakta | 1 baris = 1 tanggal x 1 alat | 131,560 |
| `fact_coal_quality` | Fakta | 1 baris = 1 sampel (tanggal x stockpile x jenis batubara) | 4,290 |
| `fact_hse` | Fakta | 1 baris = 1 insiden | 1,930 |
| `fact_hse_exposure` | Fakta | 1 baris = 1 bulan (date_key = tanggal 1) x 1 area | 141 |
| `fact_employee_perf` | Fakta | 1 baris = 1 bulan (date_key = tanggal 1) x 1 karyawan | 51,577 |
| `fact_target` | Fakta | 1 baris = 1 bulan (date_key = tanggal 1) x 1 area | 141 |
| `fact_weather` | Fakta | 1 baris = 1 tanggal x 1 area | 4,290 |

## 4. Detail tabel

### 4.1 `dim_date`

Dimensi kalender harian (2023-01-01 s/d 2026-12-31). Ditandai sebagai Date Table di Power BI.

- **Primary key:** `date_key`
- **Unique:** (date)

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `date_key` | INTEGER | N | PK | Surrogate key tanggal format YYYYMMDD (mis. 20260315) |  |
| 2 | `date` | DATE | N | UK | Tanggal kalender |  |
| 3 | `year` | SMALLINT | N |  | Tahun |  |
| 4 | `quarter` | SMALLINT | N |  | Kuartal (1-4) |  |
| 5 | `month_no` | SMALLINT | N |  | Nomor bulan (1-12); dipakai sebagai kolom sort untuk month_name |  |
| 6 | `month_name` | VARCHAR(12) | N |  | Nama bulan (English) |  |
| 7 | `year_month` | CHAR(7) | N |  | Periode format YYYY-MM |  |
| 8 | `week_of_year` | SMALLINT | N |  | Nomor minggu ISO |  |
| 9 | `day_of_week_no` | SMALLINT | N |  | Hari dalam minggu, 1=Senin s/d 7=Minggu |  |
| 10 | `day_name` | VARCHAR(12) | N |  | Nama hari (English) |  |
| 11 | `is_weekend` | SMALLINT | N |  | 1 jika Sabtu/Minggu, selain itu 0 |  |

### 4.2 `dim_mining_area`

Area/blok tambang (level hierarki tertinggi lokasi operasi).

- **Primary key:** `area_key`
- **Unique:** (area_name)

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `area_key` | INTEGER | N | PK | Surrogate key area tambang |  |
| 2 | `area_name` | VARCHAR(50) | N | UK | Nama area (Area Utara / Tengah / Selatan) |  |
| 3 | `province` | VARCHAR(50) | N |  | Provinsi lokasi area |  |
| 4 | `mine_method` | VARCHAR(30) | N |  | Metode penambangan (Open Pit) |  |

### 4.3 `dim_coal_type`

Jenis/kelas batubara berdasarkan nilai kalori (GAR) beserta batas spesifikasi kualitas.

- **Primary key:** `coal_type_key`
- **Unique:** (coal_type)

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `coal_type_key` | INTEGER | N | PK | Surrogate key jenis batubara |  |
| 2 | `coal_type` | VARCHAR(30) | N | UK | Nama jenis (Low CV GAR 4200 / Medium CV GAR 5000 / High CV GAR 5800) |  |
| 3 | `gcv_gar_spec` | INTEGER | N |  | Spesifikasi nilai kalori GAR (kcal/kg) |  |
| 4 | `tm_max_pct` | NUMERIC(5,2) | N |  | Batas maksimum total moisture (%) |  |
| 5 | `ash_max_pct` | NUMERIC(5,2) | N |  | Batas maksimum ash (%) |  |
| 6 | `sulphur_max_pct` | NUMERIC(4,2) | N |  | Batas maksimum sulphur (%) |  |

### 4.4 `dim_pit`

Pit (lokasi penambangan) di dalam area; membawa jenis batubara utama dan rencana stripping ratio.

- **Primary key:** `pit_key`
- **Unique:** (pit_name)
- **Foreign key:** `area_key` -> `dim_mining_area`, `coal_type_key` -> `dim_coal_type`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `pit_key` | INTEGER | N | PK | Surrogate key pit |  |
| 2 | `pit_name` | VARCHAR(50) | N | UK | Nama pit |  |
| 3 | `area_key` | INTEGER | N | FK | Area tempat pit berada |  |
| 4 | `coal_type_key` | INTEGER | N | FK | Jenis batubara yang dihasilkan pit |  |
| 5 | `strip_ratio_plan` | NUMERIC(5,2) | N |  | Rencana stripping ratio (BCM overburden per ton batubara) | NON |
| 6 | `haul_distance_km` | NUMERIC(5,1) | N |  | Jarak angkut satu arah pit ke stockpile (km) | NON |

### 4.5 `dim_shift`

Shift kerja (3 shift x 8 jam).

- **Primary key:** `shift_key`
- **Unique:** (shift_name)

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `shift_key` | INTEGER | N | PK | Surrogate key shift |  |
| 2 | `shift_name` | VARCHAR(30) | N | UK | Nama shift |  |
| 3 | `start_time` | TIME | N |  | Jam mulai shift |  |
| 4 | `end_time` | TIME | N |  | Jam selesai shift |  |

### 4.6 `dim_equipment`

Master alat berat (excavator, dump truck, dozer, grader) dengan pit penempatan (home pit).

- **Primary key:** `equipment_key`
- **Unique:** (equipment_code)
- **Foreign key:** `home_pit_key` -> `dim_pit`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `equipment_key` | INTEGER | N | PK | Surrogate key alat |  |
| 2 | `equipment_code` | VARCHAR(10) | N | UK | Kode unit (EX-001, DT-001, DZ-001, GR-001); natural key |  |
| 3 | `equipment_type` | VARCHAR(20) | N |  | Tipe alat: Excavator / Dump Truck / Dozer / Grader |  |
| 4 | `brand` | VARCHAR(30) | N |  | Merek; 'Unknown' jika kosong di sumber |  |
| 5 | `model` | VARCHAR(30) | N |  | Model alat |  |
| 6 | `capacity` | NUMERIC(6,1) | N |  | Kapasitas (bucket m3, payload ton, atau lebar blade m) sesuai capacity_unit |  |
| 7 | `capacity_unit` | VARCHAR(10) | N |  | Satuan kapasitas (m3 / ton / m) |  |
| 8 | `home_pit_key` | INTEGER | N | FK | Pit penempatan utama alat |  |
| 9 | `year_purchased` | SMALLINT | N |  | Tahun pembelian (dasar umur alat) |  |

### 4.7 `dim_employee`

Master karyawan. employee_key = 0 adalah anggota 'Kontraktor / Non-Karyawan' (unknown member untuk insiden HSE).

- **Primary key:** `employee_key`
- **Unique:** (employee_id)
- **Foreign key:** `area_key` -> `dim_mining_area`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `employee_key` | INTEGER | N | PK | Surrogate key karyawan (0 = kontraktor / non-karyawan) |  |
| 2 | `employee_id` | VARCHAR(12) | N | UK | Nomor induk karyawan (natural key) |  |
| 3 | `employee_name` | VARCHAR(100) | N |  | Nama karyawan (fiktif) |  |
| 4 | `department` | VARCHAR(50) | N |  | Departemen |  |
| 5 | `position` | VARCHAR(60) | N |  | Jabatan; 'Unknown' jika kosong di sumber |  |
| 6 | `grade` | VARCHAR(20) | N |  | Level: Operator / Technician / Staff / Supervisor / Manager |  |
| 7 | `area_key` | INTEGER | N | FK | Area penempatan karyawan |  |
| 8 | `hire_date` | DATE | N |  | Tanggal mulai bekerja |  |
| 9 | `status` | VARCHAR(15) | N |  | Status kepegawaian |  |

### 4.8 `dim_customer`

Pelanggan batubara, domestik (DMO) maupun ekspor.

- **Primary key:** `customer_key`
- **Unique:** (customer_name)

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `customer_key` | INTEGER | N | PK | Surrogate key pelanggan |  |
| 2 | `customer_name` | VARCHAR(100) | N | UK | Nama pelanggan (fiktif) |  |
| 3 | `country` | VARCHAR(50) | N |  | Negara pelanggan; 'Unknown' jika kosong di sumber |  |
| 4 | `customer_type` | VARCHAR(20) | N |  | Tipe: Utility / Trader / Industry |  |
| 5 | `market` | VARCHAR(20) | N |  | Pasar: Export / Domestic (DMO) |  |

### 4.9 `dim_destination`

Tujuan pengiriman (pelabuhan/PLTU) beserta negara dan region.

- **Primary key:** `destination_key`
- **Unique:** (destination_name)

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `destination_key` | INTEGER | N | PK | Surrogate key tujuan |  |
| 2 | `destination_name` | VARCHAR(60) | N | UK | Nama pelabuhan / PLTU tujuan |  |
| 3 | `country` | VARCHAR(50) | N |  | Negara tujuan |  |
| 4 | `region` | VARCHAR(30) | N |  | Region: Domestic / East Asia / South Asia / Southeast Asia |  |

### 4.10 `dim_stockpile`

Stockpile ROM per area beserta kapasitas total.

- **Primary key:** `stockpile_key`
- **Unique:** (stockpile_name)
- **Foreign key:** `area_key` -> `dim_mining_area`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `stockpile_key` | INTEGER | N | PK | Surrogate key stockpile |  |
| 2 | `stockpile_name` | VARCHAR(60) | N | UK | Nama stockpile |  |
| 3 | `area_key` | INTEGER | N | FK | Area pemilik stockpile |  |
| 4 | `capacity_ton` | INTEGER | N |  | Kapasitas total stockpile (ton) |  |

### 4.11 `dim_cost_category`

Kategori biaya operasional (8 kategori) dan sifat biayanya.

- **Primary key:** `cost_category_key`
- **Unique:** (cost_category)

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `cost_category_key` | INTEGER | N | PK | Surrogate key kategori biaya |  |
| 2 | `cost_category` | VARCHAR(40) | N | UK | Nama kategori (Fuel, Maintenance, Labor, Hauling & Logistics, Explosive & Drilling, Overburden Removal, Royalty & Levy, General & Overhead) |  |
| 3 | `cost_group` | VARCHAR(20) | N |  | Sifat biaya: Variable / Fixed / Statutory |  |

### 4.12 `dim_incident_type`

Klasifikasi insiden HSE beserta tingkat keparahan.

- **Primary key:** `incident_type_key`
- **Unique:** (incident_type)

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `incident_type_key` | INTEGER | N | PK | Surrogate key tipe insiden |  |
| 2 | `incident_type` | VARCHAR(40) | N | UK | Nama tipe: Near Miss / First Aid Case / Property Damage / Medical Treatment Injury / Lost Time Injury |  |
| 3 | `severity_level` | SMALLINT | N |  | Tingkat keparahan 1 (ringan) s/d 5 (berat) |  |
| 4 | `is_recordable` | SMALLINT | N |  | 1 = termasuk recordable injury (MTI dan LTI) |  |
| 5 | `is_lost_time` | SMALLINT | N |  | 1 = Lost Time Injury (dasar LTIFR) |  |

### 4.13 `fact_production`

Produksi batubara dan pengupasan overburden per pit per shift per hari.

- **Grain:** 1 baris = 1 tanggal x 1 pit x 1 shift
- **Primary key:** `production_id`
- **Unique:** (date_key, pit_key, shift_key)
- **Foreign key:** `date_key` -> `dim_date`, `pit_key` -> `dim_pit`, `shift_key` -> `dim_shift`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `production_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Tanggal produksi -> dim_date |  |
| 3 | `pit_key` | INTEGER | N | FK | Pit -> dim_pit |  |
| 4 | `shift_key` | INTEGER | N | FK | Shift -> dim_shift |  |
| 5 | `coal_ton` | NUMERIC(12,1) | N |  | Batubara terangkut ke stockpile (ton); = total volume hauling | ADD |
| 6 | `overburden_bcm` | NUMERIC(12,1) | N |  | Overburden yang dikupas (BCM = bank cubic meter) | ADD |
| 7 | `working_hours` | NUMERIC(8,2) | N |  | Jam operasi excavator + dump truck pada pit-shift tsb | ADD |

### 4.14 `fact_hauling`

Aktivitas hauling batubara per dump truck per shift (pit ke stockpile).

- **Grain:** 1 baris = 1 tanggal x 1 dump truck x 1 shift (hanya shift dengan trip > 0)
- **Primary key:** `hauling_id`
- **Unique:** (date_key, equipment_key, shift_key)
- **Foreign key:** `date_key` -> `dim_date`, `equipment_key` -> `dim_equipment`, `pit_key` -> `dim_pit`, `shift_key` -> `dim_shift`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `hauling_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Tanggal -> dim_date |  |
| 3 | `equipment_key` | INTEGER | N | FK | Dump truck -> dim_equipment |  |
| 4 | `pit_key` | INTEGER | N | FK | Pit asal angkut -> dim_pit |  |
| 5 | `shift_key` | INTEGER | N | FK | Shift -> dim_shift |  |
| 6 | `trips` | INTEGER | N |  | Jumlah trip (ritase) | ADD |
| 7 | `distance_km` | NUMERIC(10,1) | N |  | Total jarak tempuh pulang-pergi (km) | ADD |
| 8 | `volume_ton` | NUMERIC(12,1) | N |  | Volume batubara terangkut (ton) | ADD |

### 4.15 `fact_sales`

Penjualan batubara per pengiriman (shipment).

- **Grain:** 1 baris = 1 shipment / invoice
- **Primary key:** `sales_id`
- **Unique:** (shipment_no); (invoice_no)
- **Foreign key:** `date_key` -> `dim_date`, `customer_key` -> `dim_customer`, `coal_type_key` -> `dim_coal_type`, `destination_key` -> `dim_destination`, `stockpile_key` -> `dim_stockpile`, `area_key` -> `dim_mining_area`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `sales_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `shipment_no` | VARCHAR(20) | N | UK | Nomor shipment (natural key) |  |
| 3 | `invoice_no` | VARCHAR(25) | N | UK | Nomor invoice (natural key) |  |
| 4 | `date_key` | INTEGER | N | FK | Tanggal pengiriman -> dim_date |  |
| 5 | `transaction_date` | DATE | N |  | Tanggal transaksi (sudah distandarkan ISO oleh ETL) |  |
| 6 | `customer_key` | INTEGER | N | FK | Pelanggan -> dim_customer |  |
| 7 | `coal_type_key` | INTEGER | N | FK | Jenis batubara -> dim_coal_type |  |
| 8 | `destination_key` | INTEGER | N | FK | Tujuan -> dim_destination |  |
| 9 | `stockpile_key` | INTEGER | N | FK | Stockpile asal muat -> dim_stockpile |  |
| 10 | `area_key` | INTEGER | N | FK | Area asal (denormalisasi dari stockpile) -> dim_mining_area |  |
| 11 | `incoterm` | VARCHAR(5) | N |  | Incoterm: FOB / CIF |  |
| 12 | `volume_ton` | NUMERIC(12,1) | N |  | Volume penjualan (ton) | ADD |
| 13 | `price_per_ton_usd` | NUMERIC(10,2) | N |  | Harga jual (USD/ton); jangan dijumlahkan, hitung ASP = revenue / volume | NON |
| 14 | `revenue_usd` | NUMERIC(16,2) | N |  | Pendapatan = volume x harga (USD) | ADD |

### 4.16 `fact_inventory`

Saldo harian stockpile per jenis batubara (opening, masuk, keluar, closing).

- **Grain:** 1 baris = 1 tanggal x 1 stockpile x 1 jenis batubara
- **Primary key:** `inventory_id`
- **Unique:** (date_key, stockpile_key, coal_type_key)
- **Foreign key:** `date_key` -> `dim_date`, `stockpile_key` -> `dim_stockpile`, `coal_type_key` -> `dim_coal_type`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `inventory_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Tanggal -> dim_date |  |
| 3 | `stockpile_key` | INTEGER | N | FK | Stockpile -> dim_stockpile |  |
| 4 | `coal_type_key` | INTEGER | N | FK | Jenis batubara -> dim_coal_type |  |
| 5 | `opening_ton` | NUMERIC(12,1) | N |  | Stok awal hari (ton) | SEMI |
| 6 | `in_ton` | NUMERIC(12,1) | N |  | Penerimaan dari produksi (ton) | ADD |
| 7 | `out_ton` | NUMERIC(12,1) | N |  | Pengeluaran untuk penjualan (ton) | ADD |
| 8 | `closing_ton` | NUMERIC(12,1) | N |  | Stok akhir hari (ton); semi-aditif: tidak boleh dijumlah lintas waktu | SEMI |

### 4.17 `fact_cost`

Biaya operasional bulanan (aktual vs budget) per area per kategori biaya.

- **Grain:** 1 baris = 1 bulan (date_key = tanggal 1) x 1 area x 1 kategori biaya
- **Primary key:** `cost_id`
- **Unique:** (date_key, area_key, cost_category_key)
- **Foreign key:** `date_key` -> `dim_date`, `area_key` -> `dim_mining_area`, `cost_category_key` -> `dim_cost_category`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `cost_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Awal bulan (tanggal 1) -> dim_date |  |
| 3 | `area_key` | INTEGER | N | FK | Area -> dim_mining_area |  |
| 4 | `cost_category_key` | INTEGER | N | FK | Kategori biaya -> dim_cost_category |  |
| 5 | `actual_cost_usd` | NUMERIC(16,2) | N |  | Biaya aktual (USD) | ADD |
| 6 | `budget_cost_usd` | NUMERIC(16,2) | N |  | Biaya anggaran (USD) | ADD |

### 4.18 `fact_equipment_usage`

Pemakaian alat berat per alat per shift: jam operasi, standby, breakdown, dan preventive maintenance.

- **Grain:** 1 baris = 1 tanggal x 1 alat x 1 shift
- **Primary key:** `usage_id`
- **Unique:** (date_key, equipment_key, shift_key)
- **Foreign key:** `date_key` -> `dim_date`, `equipment_key` -> `dim_equipment`, `shift_key` -> `dim_shift`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `usage_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Tanggal -> dim_date |  |
| 3 | `equipment_key` | INTEGER | N | FK | Alat -> dim_equipment |  |
| 4 | `shift_key` | INTEGER | N | FK | Shift -> dim_shift |  |
| 5 | `scheduled_hrs` | NUMERIC(5,2) | N |  | Jam terjadwal (8 per shift) | ADD |
| 6 | `operating_hrs` | NUMERIC(5,2) | N |  | Jam alat benar-benar beroperasi | ADD |
| 7 | `standby_hrs` | NUMERIC(5,2) | N |  | Jam standby (hujan, antri, menunggu) | ADD |
| 8 | `breakdown_hrs` | NUMERIC(5,2) | N |  | Jam rusak / corrective downtime | ADD |
| 9 | `pm_hrs` | NUMERIC(5,2) | N |  | Jam preventive maintenance terjadwal | ADD |

### 4.19 `fact_maintenance`

Work order maintenance (corrective dan preventive) beserta downtime dan biaya.

- **Grain:** 1 baris = 1 work order
- **Primary key:** `wo_id`
- **Unique:** (wo_number)
- **Foreign key:** `date_key` -> `dim_date`, `equipment_key` -> `dim_equipment`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `wo_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `wo_number` | VARCHAR(20) | N | UK | Nomor work order (natural key) |  |
| 3 | `date_key` | INTEGER | N | FK | Tanggal WO -> dim_date |  |
| 4 | `transaction_date` | DATE | N |  | Tanggal transaksi (sudah distandarkan ISO oleh ETL) |  |
| 5 | `equipment_key` | INTEGER | N | FK | Alat -> dim_equipment |  |
| 6 | `wo_type` | VARCHAR(15) | N |  | Corrective / Preventive |  |
| 7 | `downtime_hrs` | NUMERIC(5,2) | N |  | Jam downtime akibat WO | ADD |
| 8 | `maintenance_cost_usd` | NUMERIC(12,2) | N |  | Biaya WO (USD) | ADD |

### 4.20 `fact_fuel`

Konsumsi bahan bakar harian per alat.

- **Grain:** 1 baris = 1 tanggal x 1 alat
- **Primary key:** `fuel_id`
- **Unique:** (date_key, equipment_key)
- **Foreign key:** `date_key` -> `dim_date`, `equipment_key` -> `dim_equipment`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `fuel_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Tanggal -> dim_date |  |
| 3 | `equipment_key` | INTEGER | N | FK | Alat -> dim_equipment |  |
| 4 | `fuel_liter` | NUMERIC(10,1) | N |  | Konsumsi BBM (liter) | ADD |
| 5 | `fuel_cost_usd` | NUMERIC(12,2) | N |  | Biaya BBM (USD) | ADD |

### 4.21 `fact_coal_quality`

Hasil sampling kualitas batubara di stockpile (setiap 2 hari per stockpile-jenis).

- **Grain:** 1 baris = 1 sampel (tanggal x stockpile x jenis batubara)
- **Primary key:** `sample_id`
- **Unique:** (date_key, stockpile_key, coal_type_key)
- **Foreign key:** `date_key` -> `dim_date`, `stockpile_key` -> `dim_stockpile`, `coal_type_key` -> `dim_coal_type`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `sample_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Tanggal sampling -> dim_date |  |
| 3 | `stockpile_key` | INTEGER | N | FK | Stockpile -> dim_stockpile |  |
| 4 | `coal_type_key` | INTEGER | N | FK | Jenis batubara -> dim_coal_type |  |
| 5 | `gcv_gar_kcal` | INTEGER | N |  | Nilai kalori GAR (kcal/kg) | NON |
| 6 | `total_moisture_pct` | NUMERIC(5,2) | N |  | Total moisture (%) | NON |
| 7 | `ash_pct` | NUMERIC(5,2) | Y |  | Kadar ash (%); NULL jika tidak terukur (tidak diimputasi) | NON |
| 8 | `sulphur_pct` | NUMERIC(4,2) | Y |  | Kadar sulphur (%); NULL jika tidak terukur (tidak diimputasi) | NON |

### 4.22 `fact_hse`

Kejadian insiden HSE (near miss s/d lost time injury).

- **Grain:** 1 baris = 1 insiden
- **Primary key:** `incident_id`
- **Foreign key:** `date_key` -> `dim_date`, `area_key` -> `dim_mining_area`, `incident_type_key` -> `dim_incident_type`, `employee_key` -> `dim_employee`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `incident_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Tanggal insiden -> dim_date |  |
| 3 | `transaction_date` | DATE | N |  | Tanggal transaksi (sudah distandarkan ISO oleh ETL) |  |
| 4 | `area_key` | INTEGER | N | FK | Area kejadian -> dim_mining_area |  |
| 5 | `incident_type_key` | INTEGER | N | FK | Tipe insiden -> dim_incident_type |  |
| 6 | `employee_key` | INTEGER | N | FK | Karyawan terlibat -> dim_employee (0 = kontraktor) |  |
| 7 | `lost_days` | NUMERIC(5,1) | N |  | Hari kerja hilang (hanya LTI yang > 0) | ADD |

### 4.23 `fact_hse_exposure`

Jam kerja (exposure) bulanan per area; penyebut perhitungan LTIFR.

- **Grain:** 1 baris = 1 bulan (date_key = tanggal 1) x 1 area
- **Primary key:** `exposure_id`
- **Unique:** (date_key, area_key)
- **Foreign key:** `date_key` -> `dim_date`, `area_key` -> `dim_mining_area`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `exposure_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Awal bulan -> dim_date |  |
| 3 | `area_key` | INTEGER | N | FK | Area -> dim_mining_area |  |
| 4 | `employee_manhours` | NUMERIC(12,1) | N |  | Jam kerja karyawan (dari fact_employee_perf) | ADD |
| 5 | `contractor_manhours` | NUMERIC(12,1) | N |  | Jam kerja kontraktor | ADD |
| 6 | `manhours_worked` | NUMERIC(12,1) | N |  | Total jam kerja (karyawan + kontraktor) | ADD |

### 4.24 `fact_employee_perf`

Kinerja dan biaya tenaga kerja bulanan per karyawan.

- **Grain:** 1 baris = 1 bulan (date_key = tanggal 1) x 1 karyawan
- **Primary key:** `perf_id`
- **Unique:** (date_key, employee_key)
- **Foreign key:** `date_key` -> `dim_date`, `employee_key` -> `dim_employee`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `perf_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Awal bulan -> dim_date |  |
| 3 | `employee_key` | INTEGER | N | FK | Karyawan -> dim_employee |  |
| 4 | `attendance_pct` | NUMERIC(5,1) | N |  | Persentase kehadiran | NON |
| 5 | `productivity_score` | NUMERIC(5,1) | Y |  | Skor produktivitas 0-100; NULL jika tidak dinilai | NON |
| 6 | `overtime_hrs` | NUMERIC(6,1) | N |  | Jam lembur | ADD |
| 7 | `worked_hours` | NUMERIC(7,1) | N |  | Total jam kerja termasuk lembur | ADD |
| 8 | `labor_cost_usd` | NUMERIC(12,2) | N |  | Biaya tenaga kerja (gaji + lembur, USD) | ADD |

### 4.25 `fact_target`

Target operasional bulanan per area (produksi, overburden, penjualan, revenue, availability, utilization, LTIFR).

- **Grain:** 1 baris = 1 bulan (date_key = tanggal 1) x 1 area
- **Primary key:** `target_id`
- **Unique:** (date_key, area_key)
- **Foreign key:** `date_key` -> `dim_date`, `area_key` -> `dim_mining_area`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `target_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Awal bulan -> dim_date |  |
| 3 | `area_key` | INTEGER | N | FK | Area -> dim_mining_area |  |
| 4 | `target_coal_ton` | NUMERIC(14,1) | N |  | Target produksi batubara (ton) | ADD |
| 5 | `target_overburden_bcm` | NUMERIC(14,1) | N |  | Target overburden (BCM) | ADD |
| 6 | `target_sales_ton` | NUMERIC(14,1) | N |  | Target volume penjualan (ton) | ADD |
| 7 | `target_revenue_usd` | NUMERIC(16,2) | N |  | Target revenue (USD) | ADD |
| 8 | `target_availability_pct` | NUMERIC(5,1) | N |  | Target physical availability (%) | NON |
| 9 | `target_utilization_pct` | NUMERIC(5,1) | N |  | Target utilization (%) | NON |
| 10 | `target_ltifr` | NUMERIC(4,2) | N |  | Target LTIFR (per juta jam kerja) | NON |

### 4.26 `fact_weather`

Curah hujan harian per area (faktor penjelas variasi produksi).

- **Grain:** 1 baris = 1 tanggal x 1 area
- **Primary key:** `weather_id`
- **Unique:** (date_key, area_key)
- **Foreign key:** `date_key` -> `dim_date`, `area_key` -> `dim_mining_area`

| # | Kolom | Tipe | Null | Key | Deskripsi | Agregasi |
|--:|---|---|:-:|:-:|---|:-:|
| 1 | `weather_id` | BIGINT | N | PK | Surrogate key baris fakta |  |
| 2 | `date_key` | INTEGER | N | FK | Tanggal -> dim_date |  |
| 3 | `area_key` | INTEGER | N | FK | Area -> dim_mining_area |  |
| 4 | `rainfall_mm` | NUMERIC(6,1) | N |  | Curah hujan harian (mm); jangan dijumlahkan lintas area | ADD |

## 5. Relationship model (database vs Power BI)

Semua FK berikut ada secara fisik di PostgreSQL. Kolom **Power BI** menyatakan apakah relationship dibuat *aktif* di model. Semua relationship: kardinalitas **Many-to-One** (fakta/anak -> dimensi/induk), arah filter **Single** (dimensi menyaring fakta). Tiga relationship dibuat non-aktif agar tidak ada dua jalur filter antara tabel yang sama (ambiguitas).

| Dari (Many) | Kolom | Ke (One) | Kolom | Cardinality | Filter | Power BI | Catatan |
|---|---|---|---|:-:|:-:|:-:|---|
| `dim_pit` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Aktif |  |
| `dim_pit` | `coal_type_key` | `dim_coal_type` | `coal_type_key` | M:1 | Single | Aktif |  |
| `dim_equipment` | `home_pit_key` | `dim_pit` | `pit_key` | M:1 | Single | Aktif |  |
| `dim_employee` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Aktif |  |
| `dim_stockpile` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Aktif |  |
| `fact_production` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_production` | `pit_key` | `dim_pit` | `pit_key` | M:1 | Single | Aktif |  |
| `fact_production` | `shift_key` | `dim_shift` | `shift_key` | M:1 | Single | Aktif |  |
| `fact_hauling` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_hauling` | `equipment_key` | `dim_equipment` | `equipment_key` | M:1 | Single | Aktif |  |
| `fact_hauling` | `pit_key` | `dim_pit` | `pit_key` | M:1 | Single | Non-aktif | Pit sudah menyaring hauling lewat dim_equipment.home_pit_key (1 jalur filter saja). Aktifkan dengan USERELATIONSHIP bila perlu. |
| `fact_hauling` | `shift_key` | `dim_shift` | `shift_key` | M:1 | Single | Aktif |  |
| `fact_sales` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_sales` | `customer_key` | `dim_customer` | `customer_key` | M:1 | Single | Aktif |  |
| `fact_sales` | `coal_type_key` | `dim_coal_type` | `coal_type_key` | M:1 | Single | Aktif |  |
| `fact_sales` | `destination_key` | `dim_destination` | `destination_key` | M:1 | Single | Aktif |  |
| `fact_sales` | `stockpile_key` | `dim_stockpile` | `stockpile_key` | M:1 | Single | Aktif |  |
| `fact_sales` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Non-aktif | Area sudah menyaring penjualan lewat dim_stockpile -> dim_mining_area. Kolom area_key dipakai sebagai atribut/denormalisasi. |
| `fact_inventory` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_inventory` | `stockpile_key` | `dim_stockpile` | `stockpile_key` | M:1 | Single | Aktif |  |
| `fact_inventory` | `coal_type_key` | `dim_coal_type` | `coal_type_key` | M:1 | Single | Aktif |  |
| `fact_cost` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_cost` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Aktif |  |
| `fact_cost` | `cost_category_key` | `dim_cost_category` | `cost_category_key` | M:1 | Single | Aktif |  |
| `fact_equipment_usage` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_equipment_usage` | `equipment_key` | `dim_equipment` | `equipment_key` | M:1 | Single | Aktif |  |
| `fact_equipment_usage` | `shift_key` | `dim_shift` | `shift_key` | M:1 | Single | Aktif |  |
| `fact_maintenance` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_maintenance` | `equipment_key` | `dim_equipment` | `equipment_key` | M:1 | Single | Aktif |  |
| `fact_fuel` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_fuel` | `equipment_key` | `dim_equipment` | `equipment_key` | M:1 | Single | Aktif |  |
| `fact_coal_quality` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_coal_quality` | `stockpile_key` | `dim_stockpile` | `stockpile_key` | M:1 | Single | Aktif |  |
| `fact_coal_quality` | `coal_type_key` | `dim_coal_type` | `coal_type_key` | M:1 | Single | Aktif |  |
| `fact_hse` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_hse` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Aktif |  |
| `fact_hse` | `incident_type_key` | `dim_incident_type` | `incident_type_key` | M:1 | Single | Aktif |  |
| `fact_hse` | `employee_key` | `dim_employee` | `employee_key` | M:1 | Single | Non-aktif | Area harus menyaring insiden langsung via fact_hse.area_key (kontraktor, key 0, tidak punya area sendiri). Jalur karyawan dipakai lewat USERELATIONSHIP. |
| `fact_hse_exposure` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_hse_exposure` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Aktif |  |
| `fact_employee_perf` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_employee_perf` | `employee_key` | `dim_employee` | `employee_key` | M:1 | Single | Aktif |  |
| `fact_target` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_target` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Aktif |  |
| `fact_weather` | `date_key` | `dim_date` | `date_key` | M:1 | Single | Aktif |  |
| `fact_weather` | `area_key` | `dim_mining_area` | `area_key` | M:1 | Single | Aktif |  |

Total relationship: 46 (aktif 43, non-aktif 3).
