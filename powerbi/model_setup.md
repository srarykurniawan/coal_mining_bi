# Panduan Model Power BI (Star Schema)

## 1. Langkah penyusunan

1. Impor 26 tabel (`power_query_m.md`). Buat tabel kosong **`_Measures`** (Enter Data, 1 kolom lalu sembunyikan kolomnya).
2. **Model view**: buat relationship sesuai tabel di bagian 2 (Many-to-One, arah filter **Single**). Power BI biasanya mendeteksi otomatis dari nama kolom `*_key`; periksa hasilnya.
3. Tandai `dim_date` sebagai **Date table** (kolom `date`).
4. Tempel `measures_all.dax` pada **DAX query view** lalu *Update model*. Atur *Display folder* = kategori (lihat `measures.csv`) dan *format string* tiap measure.
5. Sembunyikan seluruh kolom `*_key`/`*_id` pada tabel fakta dan kolom ukuran mentah (gunakan measure). Set summarization numeric = *Don't summarize*.

## 2. Relationship (46 FK; 43 aktif, 3 non-aktif)

Semua **Many-to-One**, filter **Single** (dimensi menyaring fakta). Tiga relationship non-aktif mencegah jalur filter ganda (ambigu):

| Dari (Many) | Ke (One) | Status | Catatan |
|---|---|:-:|---|
| `dim_pit[area_key]` | `dim_mining_area[area_key]` | Aktif |  |
| `dim_pit[coal_type_key]` | `dim_coal_type[coal_type_key]` | Aktif |  |
| `dim_equipment[home_pit_key]` | `dim_pit[pit_key]` | Aktif |  |
| `dim_employee[area_key]` | `dim_mining_area[area_key]` | Aktif |  |
| `dim_stockpile[area_key]` | `dim_mining_area[area_key]` | Aktif |  |
| `fact_production[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_production[pit_key]` | `dim_pit[pit_key]` | Aktif |  |
| `fact_production[shift_key]` | `dim_shift[shift_key]` | Aktif |  |
| `fact_hauling[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_hauling[equipment_key]` | `dim_equipment[equipment_key]` | Aktif |  |
| `fact_hauling[pit_key]` | `dim_pit[pit_key]` | Non-aktif | Pit sudah menyaring hauling lewat dim_equipment.home_pit_key (1 jalur filter saja). Aktifkan dengan USERELATIONSHIP bila perlu. |
| `fact_hauling[shift_key]` | `dim_shift[shift_key]` | Aktif |  |
| `fact_sales[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_sales[customer_key]` | `dim_customer[customer_key]` | Aktif |  |
| `fact_sales[coal_type_key]` | `dim_coal_type[coal_type_key]` | Aktif |  |
| `fact_sales[destination_key]` | `dim_destination[destination_key]` | Aktif |  |
| `fact_sales[stockpile_key]` | `dim_stockpile[stockpile_key]` | Aktif |  |
| `fact_sales[area_key]` | `dim_mining_area[area_key]` | Non-aktif | Area sudah menyaring penjualan lewat dim_stockpile -> dim_mining_area. Kolom area_key dipakai sebagai atribut/denormalisasi. |
| `fact_inventory[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_inventory[stockpile_key]` | `dim_stockpile[stockpile_key]` | Aktif |  |
| `fact_inventory[coal_type_key]` | `dim_coal_type[coal_type_key]` | Aktif |  |
| `fact_cost[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_cost[area_key]` | `dim_mining_area[area_key]` | Aktif |  |
| `fact_cost[cost_category_key]` | `dim_cost_category[cost_category_key]` | Aktif |  |
| `fact_equipment_usage[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_equipment_usage[equipment_key]` | `dim_equipment[equipment_key]` | Aktif |  |
| `fact_equipment_usage[shift_key]` | `dim_shift[shift_key]` | Aktif |  |
| `fact_maintenance[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_maintenance[equipment_key]` | `dim_equipment[equipment_key]` | Aktif |  |
| `fact_fuel[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_fuel[equipment_key]` | `dim_equipment[equipment_key]` | Aktif |  |
| `fact_coal_quality[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_coal_quality[stockpile_key]` | `dim_stockpile[stockpile_key]` | Aktif |  |
| `fact_coal_quality[coal_type_key]` | `dim_coal_type[coal_type_key]` | Aktif |  |
| `fact_hse[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_hse[area_key]` | `dim_mining_area[area_key]` | Aktif |  |
| `fact_hse[incident_type_key]` | `dim_incident_type[incident_type_key]` | Aktif |  |
| `fact_hse[employee_key]` | `dim_employee[employee_key]` | Non-aktif | Area harus menyaring insiden langsung via fact_hse.area_key (kontraktor, key 0, tidak punya area sendiri). Jalur karyawan dipakai lewat USERELATIONSHIP. |
| `fact_hse_exposure[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_hse_exposure[area_key]` | `dim_mining_area[area_key]` | Aktif |  |
| `fact_employee_perf[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_employee_perf[employee_key]` | `dim_employee[employee_key]` | Aktif |  |
| `fact_target[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_target[area_key]` | `dim_mining_area[area_key]` | Aktif |  |
| `fact_weather[date_key]` | `dim_date[date_key]` | Aktif |  |
| `fact_weather[area_key]` | `dim_mining_area[area_key]` | Aktif |  |

## 3. Pengaturan kolom & hierarki

| Tabel | Pengaturan |
|---|---|
| `dim_date` | **Sort by column**: `month_name` by `month_no`; `day_name` by `day_of_week_no`. Hierarki **Date**: `year` > `quarter` > `month_name` > `date` |
| `dim_mining_area` / `dim_pit` | Hierarki **Lokasi**: `area_name` > `pit_name` (pit berada di tabel `dim_pit`; gunakan `area_name` dari `dim_mining_area` pada slicer) |
| `dim_equipment` | Hierarki **Alat**: `equipment_type` > `model` > `equipment_code` |
| `dim_customer` | Hierarki **Pasar**: `market` > `country` > `customer_name` |
| `dim_destination` | Hierarki: `region` > `country` > `destination_name`; Data category `country` = Country/Region |
| `dim_coal_type` | Urutkan `coal_type` berdasarkan `gcv_gar_spec` (Low > Medium > High) |
| `dim_cost_category` | Urutkan `cost_category` berdasarkan `cost_category_key` |

## 4. Aturan emas model

- Slicer SELALU memakai kolom dari tabel **dimensi**, bukan dari tabel fakta.
- `dim_date` adalah satu-satunya sumbu waktu; fakta bulanan (biaya, target, exposure, kinerja karyawan) memakai tanggal 1 setiap bulan, sehingga visual tren harus pada level **bulan**.
- Target hanya per **area-bulan**; measure target otomatis BLANK jika pit/shift/pelanggan difilter (guard `ISFILTERED`).
- `employee_key = 0` (Kontraktor) sengaja ada di `dim_employee` agar insiden kontraktor tidak hilang.
- Nilai uang seluruhnya **USD**.
