# Power Query (M) - Koneksi PostgreSQL

1. **Home > Transform data > Manage parameters > New**: buat `ServerName` (Text, mis. `localhost:5432`) dan `DatabaseName` (Text, `coal_mining_bi`).
2. Untuk setiap tabel: **New Source > Blank Query > Advanced Editor**, tempel kode di bawah, beri nama sama dengan nama tabel.
3. Mode **Import** (total ±0,9 juta baris; `fact_equipment_usage` terbesar ±395 ribu baris, muat < 1 menit). Untuk refresh bertahap gunakan *Incremental refresh* pada kolom tanggal (parameter RangeStart/RangeEnd) di fakta harian setelah proyek dipublikasikan.
4. Kredensial: pilih *Database* dan isi user/password PostgreSQL.

```m
// ---- pola yang sama untuk SEMUA tabel (ganti Item) ----
let
    Source = PostgreSQL.Database(ServerName, DatabaseName),
    Tbl    = Source{[Schema = "dwh", Item = "fact_production"]}[Data]
in
    Tbl
```

**Daftar tabel yang diimpor (26):** `dim_date`, `dim_mining_area`, `dim_coal_type`, `dim_pit`, `dim_shift`, `dim_equipment`, `dim_employee`, `dim_customer`, `dim_destination`, `dim_stockpile`, `dim_cost_category`, `dim_incident_type`, `fact_production`, `fact_hauling`, `fact_sales`, `fact_inventory`, `fact_cost`, `fact_equipment_usage`, `fact_maintenance`, `fact_fuel`, `fact_coal_quality`, `fact_hse`, `fact_hse_exposure`, `fact_employee_perf`, `fact_target`, `fact_weather`.

Tipe data sudah benar dari database (DATE, NUMERIC, INTEGER). Tidak ada transformasi di Power Query: seluruh pembersihan sudah dilakukan ETL (Tahap 4), sehingga model Power BI ringan dan konsisten. Jangan memuat skema `staging` dan `etl`.
