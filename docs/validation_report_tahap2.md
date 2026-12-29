# Laporan Validasi Tahap 2 - Dataset Mentah

Periode data: 2023-01-01 s/d 2026-11-30  |  Total baris: 901,368  |  Tabel: 26

## A. Struktur  (27/27 lulus)

| Status | Uji | Detail |
|---|---|---|
| PASS | Semua 26 file tabel tersedia | 26 file |
| PASS | Kolom & baris dim_date | 1,461 baris |
| PASS | Kolom & baris dim_mining_area | 3 baris |
| PASS | Kolom & baris dim_pit | 8 baris |
| PASS | Kolom & baris dim_shift | 3 baris |
| PASS | Kolom & baris dim_equipment | 92 baris |
| PASS | Kolom & baris dim_employee | 1,201 baris |
| PASS | Kolom & baris dim_customer | 16 baris |
| PASS | Kolom & baris dim_coal_type | 3 baris |
| PASS | Kolom & baris dim_destination | 15 baris |
| PASS | Kolom & baris dim_stockpile | 3 baris |
| PASS | Kolom & baris dim_cost_category | 8 baris |
| PASS | Kolom & baris dim_incident_type | 5 baris |
| PASS | Kolom & baris fact_production | 34,320 baris |
| PASS | Kolom & baris fact_hauling | 202,382 baris |
| PASS | Kolom & baris fact_sales | 1,996 baris |
| PASS | Kolom & baris fact_inventory | 8,580 baris |
| PASS | Kolom & baris fact_cost | 1,128 baris |
| PASS | Kolom & baris fact_equipment_usage | 394,680 baris |
| PASS | Kolom & baris fact_maintenance | 61,516 baris |
| PASS | Kolom & baris fact_fuel | 131,560 baris |
| PASS | Kolom & baris fact_coal_quality | 4,290 baris |
| PASS | Kolom & baris fact_hse | 1,949 baris |
| PASS | Kolom & baris fact_hse_exposure | 141 baris |
| PASS | Kolom & baris fact_employee_perf | 51,577 baris |
| PASS | Kolom & baris fact_target | 141 baris |
| PASS | Kolom & baris fact_weather | 4,290 baris |

## B. Anomali Tersisip  (17/17 lulus)

| Status | Uji | Detail |
|---|---|---|
| PASS | Terdeteksi fact_sales.* [duplicate_rows] | log=7, terdeteksi=7 |
| PASS | Terdeteksi fact_sales.transaction_date [non_iso_date_format] | log=59, terdeteksi=59 |
| PASS | Terdeteksi fact_maintenance.* [duplicate_rows] | log=183, terdeteksi=183 |
| PASS | Terdeteksi fact_maintenance.transaction_date [non_iso_date_format] | log=1234, terdeteksi=1234 |
| PASS | Terdeteksi fact_hse.* [duplicate_rows] | log=19, terdeteksi=19 |
| PASS | Terdeteksi fact_hse.transaction_date [non_iso_date_format] | log=57, terdeteksi=57 |
| PASS | Terdeteksi fact_coal_quality.sulphur_pct [null_values] | log=64, terdeteksi=64 |
| PASS | Terdeteksi fact_coal_quality.ash_pct [null_values] | log=42, terdeteksi=42 |
| PASS | Terdeteksi fact_employee_perf.productivity_score [null_values] | log=1031, terdeteksi=1031 |
| PASS | Terdeteksi dim_employee.position [null_values] | log=36, terdeteksi=36 |
| PASS | Terdeteksi dim_customer.country [null_values] | log=2, terdeteksi=2 |
| PASS | Terdeteksi dim_equipment.brand [null_values] | log=3, terdeteksi=3 |
| PASS | Terdeteksi dim_customer.customer_type [category_variants] | log=4, terdeteksi=4 |
| PASS | Terdeteksi dim_employee.department [category_variants] | log=24, terdeteksi=24 |
| PASS | Tanggal campur format di fact_sales bisa diparse & cocok dengan date_key | 0 gagal parse |
| PASS | Tanggal campur format di fact_maintenance bisa diparse & cocok dengan date_key | 0 gagal parse |
| PASS | Tanggal campur format di fact_hse bisa diparse & cocok dengan date_key | 0 gagal parse |

## C. Integritas  (89/89 lulus)

| Status | Uji | Detail |
|---|---|---|
| PASS | PK unik & tidak NULL: dim_date.date_key |  |
| PASS | PK unik & tidak NULL: dim_mining_area.area_key |  |
| PASS | PK unik & tidak NULL: dim_pit.pit_key |  |
| PASS | FK dim_pit.area_key -> dim_mining_area | 0 orphan |
| PASS | FK dim_pit.coal_type_key -> dim_coal_type | 0 orphan |
| PASS | PK unik & tidak NULL: dim_shift.shift_key |  |
| PASS | PK unik & tidak NULL: dim_equipment.equipment_key |  |
| PASS | FK dim_equipment.home_pit_key -> dim_pit | 0 orphan |
| PASS | PK unik & tidak NULL: dim_employee.employee_key |  |
| PASS | FK dim_employee.area_key -> dim_mining_area | 0 orphan |
| PASS | PK unik & tidak NULL: dim_customer.customer_key |  |
| PASS | PK unik & tidak NULL: dim_coal_type.coal_type_key |  |
| PASS | PK unik & tidak NULL: dim_destination.destination_key |  |
| PASS | PK unik & tidak NULL: dim_stockpile.stockpile_key |  |
| PASS | FK dim_stockpile.area_key -> dim_mining_area | 0 orphan |
| PASS | PK unik & tidak NULL: dim_cost_category.cost_category_key |  |
| PASS | PK unik & tidak NULL: dim_incident_type.incident_type_key |  |
| PASS | PK unik & tidak NULL: fact_production.production_id |  |
| PASS | FK fact_production.date_key -> dim_date | 0 orphan |
| PASS | FK fact_production.pit_key -> dim_pit | 0 orphan |
| PASS | FK fact_production.shift_key -> dim_shift | 0 orphan |
| PASS | PK unik & tidak NULL: fact_hauling.hauling_id |  |
| PASS | FK fact_hauling.date_key -> dim_date | 0 orphan |
| PASS | FK fact_hauling.equipment_key -> dim_equipment | 0 orphan |
| PASS | FK fact_hauling.pit_key -> dim_pit | 0 orphan |
| PASS | FK fact_hauling.shift_key -> dim_shift | 0 orphan |
| PASS | PK unik & tidak NULL: fact_sales.sales_id |  |
| PASS | FK fact_sales.date_key -> dim_date | 0 orphan |
| PASS | FK fact_sales.customer_key -> dim_customer | 0 orphan |
| PASS | FK fact_sales.coal_type_key -> dim_coal_type | 0 orphan |
| PASS | FK fact_sales.destination_key -> dim_destination | 0 orphan |
| PASS | FK fact_sales.stockpile_key -> dim_stockpile | 0 orphan |
| PASS | FK fact_sales.area_key -> dim_mining_area | 0 orphan |
| PASS | PK unik & tidak NULL: fact_inventory.inventory_id |  |
| PASS | FK fact_inventory.date_key -> dim_date | 0 orphan |
| PASS | FK fact_inventory.stockpile_key -> dim_stockpile | 0 orphan |
| PASS | FK fact_inventory.coal_type_key -> dim_coal_type | 0 orphan |
| PASS | PK unik & tidak NULL: fact_cost.cost_id |  |
| PASS | FK fact_cost.date_key -> dim_date | 0 orphan |
| PASS | FK fact_cost.area_key -> dim_mining_area | 0 orphan |
| PASS | FK fact_cost.cost_category_key -> dim_cost_category | 0 orphan |
| PASS | PK unik & tidak NULL: fact_equipment_usage.usage_id |  |
| PASS | FK fact_equipment_usage.date_key -> dim_date | 0 orphan |
| PASS | FK fact_equipment_usage.equipment_key -> dim_equipment | 0 orphan |
| PASS | FK fact_equipment_usage.shift_key -> dim_shift | 0 orphan |
| PASS | PK unik & tidak NULL: fact_maintenance.wo_id |  |
| PASS | FK fact_maintenance.date_key -> dim_date | 0 orphan |
| PASS | FK fact_maintenance.equipment_key -> dim_equipment | 0 orphan |
| PASS | PK unik & tidak NULL: fact_fuel.fuel_id |  |
| PASS | FK fact_fuel.date_key -> dim_date | 0 orphan |
| PASS | FK fact_fuel.equipment_key -> dim_equipment | 0 orphan |
| PASS | PK unik & tidak NULL: fact_coal_quality.sample_id |  |
| PASS | FK fact_coal_quality.date_key -> dim_date | 0 orphan |
| PASS | FK fact_coal_quality.stockpile_key -> dim_stockpile | 0 orphan |
| PASS | FK fact_coal_quality.coal_type_key -> dim_coal_type | 0 orphan |
| PASS | PK unik & tidak NULL: fact_hse.incident_id |  |
| PASS | FK fact_hse.date_key -> dim_date | 0 orphan |
| PASS | FK fact_hse.area_key -> dim_mining_area | 0 orphan |
| PASS | FK fact_hse.incident_type_key -> dim_incident_type | 0 orphan |
| PASS | FK fact_hse.employee_key -> dim_employee | 0 orphan |
| PASS | PK unik & tidak NULL: fact_hse_exposure.exposure_id |  |
| PASS | FK fact_hse_exposure.date_key -> dim_date | 0 orphan |
| PASS | FK fact_hse_exposure.area_key -> dim_mining_area | 0 orphan |
| PASS | PK unik & tidak NULL: fact_employee_perf.perf_id |  |
| PASS | FK fact_employee_perf.date_key -> dim_date | 0 orphan |
| PASS | FK fact_employee_perf.employee_key -> dim_employee | 0 orphan |
| PASS | PK unik & tidak NULL: fact_target.target_id |  |
| PASS | FK fact_target.date_key -> dim_date | 0 orphan |
| PASS | FK fact_target.area_key -> dim_mining_area | 0 orphan |
| PASS | PK unik & tidak NULL: fact_weather.weather_id |  |
| PASS | FK fact_weather.date_key -> dim_date | 0 orphan |
| PASS | FK fact_weather.area_key -> dim_mining_area | 0 orphan |
| PASS | Rentang tanggal fact_production | 20230101 s/d 20261130 |
| PASS | Rentang tanggal fact_hauling | 20230101 s/d 20261130 |
| PASS | Rentang tanggal fact_sales | 20230102 s/d 20261130 |
| PASS | Rentang tanggal fact_inventory | 20230101 s/d 20261130 |
| PASS | Rentang tanggal fact_cost | 20230101 s/d 20261101 |
| PASS | Rentang tanggal fact_equipment_usage | 20230101 s/d 20261130 |
| PASS | Rentang tanggal fact_maintenance | 20230101 s/d 20261130 |
| PASS | Rentang tanggal fact_fuel | 20230101 s/d 20261130 |
| PASS | Rentang tanggal fact_coal_quality | 20230101 s/d 20261130 |
| PASS | Rentang tanggal fact_hse | 20230101 s/d 20261130 |
| PASS | Rentang tanggal fact_hse_exposure | 20230101 s/d 20261101 |
| PASS | Rentang tanggal fact_employee_perf | 20230101 s/d 20261101 |
| PASS | Rentang tanggal fact_target | 20230101 s/d 20261101 |
| PASS | Rentang tanggal fact_weather | 20230101 s/d 20261130 |
| PASS | Granularitas usage = alat x hari x 3 shift |  |
| PASS | Granularitas produksi = pit x hari x 3 shift |  |
| PASS | Granularitas inventory = kombinasi stockpile-coal x hari |  |

## D. Rekonsiliasi  (25/25 lulus)

| Status | Uji | Detail |
|---|---|---|
| PASS | Produksi batubara = total volume hauling (pit x shift x hari) | selisih maks 0.000 ton |
| PASS | Usage: operasi+standby+breakdown+PM = jam terjadwal |  |
| PASS | Usage: tidak ada jam negatif |  |
| PASS | Downtime work order = breakdown + PM pada usage (per alat) | selisih maks 0.000 jam |
| PASS | Jumlah WO korektif = jumlah shift breakdown |  |
| PASS | Konsumsi BBM (L/jam) wajar per tipe alat | {'Dozer': 34.4, 'Dump Truck': 37.4, 'Excavator': 109.1, 'Grader': 17.3} |
| PASS | Harga BBM implisit 0,70-1,25 USD/L |  |
| PASS | Revenue = volume x harga (toleransi 0,01) |  |
| PASS | Harga DMO tidak melebihi cap per tipe batubara |  |
| PASS | Area penjualan = area stockpile asal |  |
| PASS | Inventory: opening + in - out = closing |  |
| PASS | Inventory: opening hari ini = closing kemarin |  |
| PASS | Inventory in_ton = produksi per stockpile-coal | selisih maks 0.000 |
| PASS | Inventory out_ton = volume penjualan (shipment) |  |
| PASS | Stok tidak pernah negatif |  |
| PASS | Stok total per stockpile <= kapasitas | maks utilisasi 77% |
| PASS | Neraca massa: produksi - penjualan = perubahan stok | selisih 0.00 ton |
| PASS | Biaya Fuel = jumlah fact_fuel (bulan x area) |  |
| PASS | Biaya Maintenance = jumlah fact_maintenance |  |
| PASS | Biaya Labor = jumlah fact_employee_perf |  |
| PASS | Royalty & Levy = 9% x revenue |  |
| PASS | Budget cost > 0 dan 3 area x 8 kategori x bulan lengkap |  |
| PASS | HSE: lost_days > 0 hanya pada Lost Time Injury |  |
| PASS | Manhours karyawan = jumlah jam kerja employee_perf |  |
| PASS | Manhours total = karyawan + kontraktor |  |

## E. Kewajaran Bisnis  (11/11 lulus)

| Status | Uji | Detail |
|---|---|---|
| PASS | Produksi tahunan 8-15 Mt (2023-2025) | {2023: 12.95, 2024: 13.09, 2025: 13.23, 2026: 12.28} |
| PASS | Stripping ratio keseluruhan 4,5-9 BCM/ton | 6.54 |
| PASS | Gross margin keseluruhan 15-55% | 39.1% |
| PASS | Musim hujan (Des-Mar) produksi lebih rendah dari musim kering | -16.8% |
| PASS | Korelasi curah hujan vs produksi harian negatif (< -0,10) | r = -0.90 |
| PASS | Physical availability 85-95% | 91.1% |
| PASS | Utilization of availability 60-85% | 72.4% |
| PASS | Production achievement per area-bulan 80-115% | min 88.2%, maks 109.8%, bulan < 100%: 48% |
| PASS | LTIFR tahunan 0-1,5 | {2023: 0.82, 2024: 0.67, 2025: 0.32, 2026: 0.44} |
| PASS | GCV rata-rata sampel dekat spesifikasi tipe (+-3%) |  |
| PASS | ASP urut logis: Low < Medium < High | {1: 46.1, 2: 65.5, 3: 90.2} |

**HASIL AKHIR: SEMUA UJI LULUS** (169/169)