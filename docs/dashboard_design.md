# Dashboard Design & UI/UX Specification (5 Halaman)

Spesifikasi siap-bangun untuk Power BI Desktop. Koordinat dihasilkan dari satu definisi grid (`python/build_dashboard_spec.py`), dan setiap measure/kolom yang dirujuk divalidasi terhadap pustaka DAX (127 measure) dan skema `dwh`. Gambar: **mockup beresolusi penuh** (1920x1080, terisi data nyata dari database, konteks Tahun 2025) di `docs/mockups/`, serta wireframe ukuran di `docs/wireframes/`. Mockup dihasilkan oleh `python/render_dashboard_mockups.py` dari layout yang sama, sehingga posisi/visual identik dengan tabel koordinat.

> **Status:** file `.pbix` tidak dapat dibuat di lingkungan ini (membutuhkan Power BI Desktop). Seluruh bahan untuk membangunnya tersedia: koneksi (`power_query_m.md`), model (`model_setup.md`), 127 measure (`measures_all.dax`), tema (`theme.json`), dan spesifikasi ini.

## 1. Canvas & grid

| Parameter | Nilai |
|---|---|
| Ukuran canvas | **1920 x 1080 px** (16:9). Page view > Page size > Custom; *Fit to page* |
| Margin luar | 24 px (kiri/kanan/bawah) |
| Grid | **12 kolom**, lebar kolom 134 px, gutter 24 px (kelipatan 8) |
| Header | y 0-88: judul dinamis (kiri) + 5 tombol navigasi 168x40 (kanan) |
| Strip slicer | y 104-152 (tinggi 48): slicer horizontal + tombol *Reset filter* |
| Baris A (KPI) | y 168, tinggi 128: 6 KPI card, masing-masing 2 kolom = **292 x 128 px** |
| Baris B | y 320, tinggi 336: grafik tren utama |
| Baris C | y 680, tinggi 376 (berakhir y 1056): rincian & tabel |
| Maks. visual per halaman | 14 (6 KPI card + maks. 8 visual analitik); target Performance Analyzer < 1,5 detik per visual |

Lebar visual berdasarkan kolom: 2 kol = 292 px, 3 = 450, 4 = 608, 5 = 766, 6 = 924, 7 = 1.082 px.

## 2. Desain visual

| Elemen | Spesifikasi |
|---|---|
| Palet (tema tambang) | Charcoal `#263238` (header), Steel `#546E7A`, **Amber `#F9A825`** (aksen/alat kuning), Copper `#BF6B2C`, Hijau `#2E7D32` / Merah `#C62828` (status), Latar `#ECEFF1`, Kartu `#FFFFFF`, Garis `#CFD8DC` |
| Tipografi | Segoe UI. Judul halaman 20 pt semibold; judul visual 12 pt semibold; nilai KPI 32 pt semibold; label 11-12 pt; minimum 10 pt |
| Kartu | Putih, border 1 px `#CFD8DC`, radius 8 px, tanpa bayangan; padding 12 px |
| KPI card | Label 12 pt abu-abu (atas), nilai 32 pt, baris delta 12 pt dengan simbol ▲/▼ + warna (status tidak hanya bergantung warna) |
| Pemilihan grafik | Tren waktu = line/combo; perbandingan kategori = bar horizontal terurut; porsi = donut/treemap (maks. 6 kategori); peringkat = tabel; stok = waterfall/line; hindari pie > 5 irisan |
| Aksesibilitas | Alt text di setiap visual, urutan tab = urutan baca, kontras teks >= 4,5:1, status memakai ikon + warna |

## 3. Interaktivitas

| Fitur | Pengaturan |
|---|---|
| **Slicer sinkron** | `dim_date` (tahun/bulan) dan `dim_mining_area` disinkronkan ke seluruh halaman (View > Sync slicers). Slicer lain hanya pada halaman yang menampilkannya |
| **Navigasi** | 5 tombol *Page navigation* (halaman aktif berwarna amber); tombol *Reset filter* = bookmark Reset |
| **Cross-filtering** | Default cross-highlight; *Edit interactions*: KPI card & gauge tidak menyaring visual lain (None) |
| **Drill-down** | Hierarki Date (Tahun > Kuartal > Bulan > Tanggal) pada grafik tren; Lokasi (Area > Pit); Alat (Tipe > Model > Kode) |
| **Drill-through** | Halaman tersembunyi: *Pit Detail* (field `dim_pit[pit_name]`; produksi/shift/SR/alat), *Customer Detail* (`dim_customer[customer_name]`; tren harga, tujuan), *Equipment Detail* (`dim_equipment[equipment_code]`; jam alat, WO, BBM). Tombol *Back* di pojok kiri atas |
| **Report tooltip** | Halaman tooltip 320x240: *Production Tooltip* (Aktual/Target/MoM/YoY) untuk grafik produksi; *Cost Tooltip* (budget, variance, share) untuk grafik biaya |
| **Bookmark** | (1) *Reset filter*; (2) *Daily/Monthly* untuk tren halaman 2 (toggle dua visual); (3) *Chart/Table* pada halaman 4 |
| **Dynamic title** | `[Executive Page Title]`, `[Report Period Label]`, `[Area Selection Label]` pada Title > fx |
| **Conditional formatting** | Format by *Field value* memakai measure warna: `[Production Achievement Color]`, `[Cost Variance Color]`, `[Availability Color]`, `[LTIFR Color]`; data bar pada tabel ranking; ikon ▲▼ pada delta |

## Halaman 1 - Executive Summary

**Audiens:** Direksi & manajemen senior  |  **Pertanyaan yang dijawab:** Apakah produksi mencapai target?; Apakah kenaikan produksi sejalan dengan revenue?; Berapa biaya per ton?  |  Lihat analisisnya di `docs/business_insights.md`.

![Mockup halaman 1](mockups/page1_executive_summary.png)

*Peta ukuran (wireframe):* ![Wireframe halaman 1](wireframes/page1.png)

**Slicer (strip y 104):** `dim_date[year]`, `dim_date[month_name]`, `dim_mining_area[area_name]` + tombol Reset.

| # | Visual | Tipe | Field / measure | X | Y | W | H |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | Total Production | KPI card | `Total Coal Production (ton)`, `Coal Production YoY %` | 24 | 168 | 292 | 128 |
| 2 | Total Sales | KPI card | `Total Sales Volume (ton)`, `Sales Achievement %` | 340 | 168 | 292 | 128 |
| 3 | Total Revenue | KPI card | `Total Revenue (USD)`, `Revenue YoY %` | 656 | 168 | 292 | 128 |
| 4 | Total Operational Cost | KPI card | `Total Operational Cost (USD)`, `Operational Cost YoY %` | 972 | 168 | 292 | 128 |
| 5 | Gross Profit | KPI card | `Gross Profit (USD)`, `Gross Margin %` | 1288 | 168 | 292 | 128 |
| 6 | Cost per Ton | KPI card | `Cost per Ton (USD/ton)`, `Cost per Ton YoY %` | 1604 | 168 | 292 | 128 |
| 7 | Production Trend (Actual vs Target) | Line and clustered column chart | `dim_date[year_month]`, `Total Coal Production (ton)`, `Production Target (ton)` | 24 | 320 | 924 | 336 |
| 8 | Revenue Trend & ASP | Line and clustered column chart | `dim_date[year_month]`, `Total Revenue (USD)`, `Average Selling Price (USD/ton)` | 972 | 320 | 924 | 336 |
| 9 | Cost vs Revenue | Clustered column + line | `dim_date[year_month]`, `Total Revenue (USD)`, `Total Operational Cost (USD)`, `Gross Margin %` | 24 | 680 | 766 | 376 |
| 10 | Executive KPI Overview per Area | Table (conditional formatting) | `dim_mining_area[area_name]`, `Total Coal Production (ton)`, `Production Achievement %`, `Production Achievement Color`, `Sales Achievement %`, `Gross Margin %`, `Cost per Ton (USD/ton)`, `LTIFR`, `LTIFR Color` | 814 | 680 | 608 | 376 |
| 11 | Achievement Gauges | Gauge x2 | `Production Achievement %`, `Sales Achievement %` | 1446 | 680 | 450 | 376 |

## Halaman 2 - Mining & Production Performance

**Audiens:** Mine manager, perencana tambang  |  **Pertanyaan yang dijawab:** Area/pit mana yang paling produktif?; Seberapa akurat rencana stripping ratio?; Bagaimana efek musim hujan?  |  Lihat analisisnya di `docs/business_insights.md`.

![Mockup halaman 2](mockups/page2_mining_production.png)

*Peta ukuran (wireframe):* ![Wireframe halaman 2](wireframes/page2.png)

**Slicer (strip y 104):** `dim_date[year]`, `dim_date[month_name]`, `dim_mining_area[area_name]`, `dim_pit[pit_name]`, `dim_shift[shift_name]`, `dim_coal_type[coal_type]` + tombol Reset.

| # | Visual | Tipe | Field / measure | X | Y | W | H |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | Coal Production | KPI card | `Total Coal Production (ton)`, `Production Achievement %` | 24 | 168 | 292 | 128 |
| 2 | Overburden Removal | KPI card | `Total Overburden (BCM)`, `Overburden Achievement %` | 340 | 168 | 292 | 128 |
| 3 | Stripping Ratio | KPI card | `Stripping Ratio (BCM/ton)` | 656 | 168 | 292 | 128 |
| 4 | Mining Productivity | KPI card | `Mining Productivity (ton/hr)` | 972 | 168 | 292 | 128 |
| 5 | Avg Daily Production | KPI card | `Average Daily Production (ton)` | 1288 | 168 | 292 | 128 |
| 6 | Equipment Utilization | KPI card | `Utilization of Availability %` | 1604 | 168 | 292 | 128 |
| 7 | Daily / Monthly Production Trend (bookmark toggle) | Line chart | `dim_date[date]`, `Total Coal Production (ton)`, `Cumulative Production (ton)` | 24 | 320 | 1082 | 336 |
| 8 | Production Target vs Actual (bulanan) | Clustered column + line | `dim_date[year_month]`, `Total Coal Production (ton)`, `Production Target (ton)`, `Production Variance (ton)` | 1130 | 320 | 766 | 336 |
| 9 | Production by Mining Area | Bar chart | `dim_mining_area[area_name]`, `Total Coal Production (ton)`, `Area Production Rank` | 24 | 680 | 450 | 376 |
| 10 | Production by Pit | Bar chart (warna = Stripping Ratio) | `dim_pit[pit_name]`, `Total Coal Production (ton)`, `Mining Productivity (ton/hr)`, `Pit Productivity Rank` | 498 | 680 | 450 | 376 |
| 11 | Production by Shift | Donut chart | `dim_shift[shift_name]`, `Total Coal Production (ton)` | 972 | 680 | 292 | 376 |
| 12 | Stripping Ratio Actual vs Plan | Bar + marker | `dim_pit[pit_name]`, `Stripping Ratio (BCM/ton)`, `dim_pit[strip_ratio_plan]` | 1288 | 680 | 292 | 376 |
| 13 | Equipment Utilization by Type | Clustered bar | `dim_equipment[equipment_type]`, `Physical Availability %`, `Utilization of Availability %` | 1604 | 680 | 292 | 376 |

## Halaman 3 - Sales & Commercial Performance

**Audiens:** Commercial manager, direksi  |  **Pertanyaan yang dijawab:** Apakah revenue ditentukan volume atau harga?; Siapa pelanggan terbesar dan seberapa terkonsentrasi?; Berapa selisih harga DMO vs ekspor?  |  Lihat analisisnya di `docs/business_insights.md`.

![Mockup halaman 3](mockups/page3_sales_commercial.png)

*Peta ukuran (wireframe):* ![Wireframe halaman 3](wireframes/page3.png)

**Slicer (strip y 104):** `dim_date[year]`, `dim_date[month_name]`, `dim_customer[market]`, `dim_coal_type[coal_type]`, `dim_destination[region]` + tombol Reset.

| # | Visual | Tipe | Field / measure | X | Y | W | H |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | Sales Volume | KPI card | `Total Sales Volume (ton)`, `Sales Achievement %` | 24 | 168 | 292 | 128 |
| 2 | Total Revenue | KPI card | `Total Revenue (USD)`, `Revenue Achievement %` | 340 | 168 | 292 | 128 |
| 3 | Average Selling Price | KPI card | `Average Selling Price (USD/ton)`, `Target ASP (USD/ton)` | 656 | 168 | 292 | 128 |
| 4 | Shipments | KPI card | `Shipment Count`, `Average Shipment Size (ton)` | 972 | 168 | 292 | 128 |
| 5 | Export Revenue Share | KPI card | `Export Revenue Share %`, `DMO Volume Share %` | 1288 | 168 | 292 | 128 |
| 6 | Revenue Variance vs Target | KPI card | `Revenue Variance vs Target (USD)`, `Revenue Volume Effect (USD)`, `Revenue Price Effect (USD)` | 1604 | 168 | 292 | 128 |
| 7 | Revenue Trend & ASP | Line and clustered column chart | `dim_date[year_month]`, `Total Revenue (USD)`, `Average Selling Price (USD/ton)` | 24 | 320 | 924 | 336 |
| 8 | Sales Target vs Actual | Clustered column + line | `dim_date[year_month]`, `Total Sales Volume (ton)`, `Sales Target (ton)`, `Sales Achievement %` | 972 | 320 | 924 | 336 |
| 9 | Sales by Customer (Top 10) | Bar chart | `dim_customer[customer_name]`, `Total Revenue (USD)`, `Customer Contribution %` | 24 | 680 | 608 | 376 |
| 10 | Sales by Coal Type | Stacked column | `dim_date[year_month]`, `dim_coal_type[coal_type]`, `Total Sales Volume (ton)` | 656 | 680 | 292 | 376 |
| 11 | Sales by Destination | Filled map / bar per negara | `dim_destination[country]`, `Total Sales Volume (ton)` | 972 | 680 | 450 | 376 |
| 12 | Sales Performance Ranking | Table | `Customer Revenue Rank`, `dim_customer[customer_name]`, `Total Sales Volume (ton)`, `Total Revenue (USD)`, `Average Selling Price (USD/ton)` | 1446 | 680 | 450 | 376 |

## Halaman 4 - Operational Cost & Financial Performance

**Audiens:** CFO, controller, COO  |  **Pertanyaan yang dijawab:** Faktor apa yang menaikkan biaya?; Berapa biaya per ton?; Apakah biaya sesuai budget?  |  Lihat analisisnya di `docs/business_insights.md`.

![Mockup halaman 4](mockups/page4_cost_financial.png)

*Peta ukuran (wireframe):* ![Wireframe halaman 4](wireframes/page4.png)

**Slicer (strip y 104):** `dim_date[year]`, `dim_date[month_name]`, `dim_mining_area[area_name]`, `dim_cost_category[cost_category]` + tombol Reset.

| # | Visual | Tipe | Field / measure | X | Y | W | H |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | Total Operational Cost | KPI card | `Total Operational Cost (USD)`, `Operational Cost YoY %` | 24 | 168 | 292 | 128 |
| 2 | Cost per Ton | KPI card | `Cost per Ton (USD/ton)`, `Cost per Ton YoY %` | 340 | 168 | 292 | 128 |
| 3 | Fuel Cost | KPI card | `Fuel Cost (USD)`, `Cost Share %` | 656 | 168 | 292 | 128 |
| 4 | Maintenance Cost | KPI card | `Maintenance Cost (USD)` | 972 | 168 | 292 | 128 |
| 5 | Labor Cost | KPI card | `Labor Cost (USD)` | 1288 | 168 | 292 | 128 |
| 6 | Hauling Cost | KPI card | `Hauling Cost (USD)` | 1604 | 168 | 292 | 128 |
| 7 | Monthly Cost Trend by Category | Stacked column + line | `dim_date[year_month]`, `dim_cost_category[cost_category]`, `Total Operational Cost (USD)`, `Cost per Ton (USD/ton)` | 24 | 320 | 1082 | 336 |
| 8 | Revenue vs Cost & Margin | Clustered column + line | `dim_date[year_month]`, `Total Revenue (USD)`, `Total Operational Cost (USD)`, `Gross Margin %` | 1130 | 320 | 766 | 336 |
| 9 | Cost Breakdown | Treemap | `dim_cost_category[cost_category]`, `Total Operational Cost (USD)`, `Cost Share %` | 24 | 680 | 450 | 376 |
| 10 | Budget vs Actual by Category | Clustered bar (warna = Cost Variance Color) | `dim_cost_category[cost_category]`, `Total Operational Cost (USD)`, `Budget Cost (USD)`, `Cost Variance %`, `Cost Variance Color` | 498 | 680 | 766 | 376 |
| 11 | Profitability | 4 KPI card (2x2) | `Gross Profit (USD)`, `Gross Margin %`, `Profit per Ton Sold (USD/ton)`, `Break-even ASP (USD/ton)` | 1288 | 680 | 608 | 376 |

## Halaman 5 - Equipment, Inventory & HSE Performance

**Audiens:** Maintenance, logistik, HSE manager  |  **Pertanyaan yang dijawab:** Bagaimana efektivitas alat berat?; Apakah stok stockpile optimal?; Bagaimana tren keselamatan kerja?  |  Lihat analisisnya di `docs/business_insights.md`.

![Mockup halaman 5](mockups/page5_equipment_inventory_hse.png)

*Peta ukuran (wireframe):* ![Wireframe halaman 5](wireframes/page5.png)

**Slicer (strip y 104):** `dim_date[year]`, `dim_date[month_name]`, `dim_mining_area[area_name]`, `dim_equipment[equipment_type]`, `dim_stockpile[stockpile_name]` + tombol Reset.

| # | Visual | Tipe | Field / measure | X | Y | W | H |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | Physical Availability | KPI card | `Physical Availability %`, `Availability Gap vs Target (pp)`, `Availability Color` | 24 | 168 | 292 | 128 |
| 2 | Fuel Consumption | KPI card | `Total Fuel (L)`, `Fuel Burn Rate (L/op hr)` | 340 | 168 | 292 | 128 |
| 3 | Closing Stock | KPI card | `Closing Stock (ton)`, `Stock Level Status` | 656 | 168 | 292 | 128 |
| 4 | Off-Spec Samples | KPI card | `Off-Spec Sample %` | 972 | 168 | 292 | 128 |
| 5 | LTIFR | KPI card | `LTIFR`, `LTIFR Target`, `LTIFR Color` | 1288 | 168 | 292 | 128 |
| 6 | Days Since Last LTI | KPI card | `Days Since Last LTI` | 1604 | 168 | 292 | 128 |
| 7 | Equipment Hours by Type | Stacked bar | `dim_equipment[equipment_type]`, `Operating Hours`, `Standby Hours`, `Breakdown Hours`, `PM Hours` | 24 | 320 | 608 | 336 |
| 8 | Inventory Movement | Waterfall / line stok per stockpile | `dim_date[year_month]`, `Opening Stock (ton)`, `Stock In (ton)`, `Stock Out (ton)`, `Closing Stock (ton)` | 656 | 320 | 608 | 336 |
| 9 | LTIFR Trend vs Target | Line chart | `dim_date[year_month]`, `LTIFR`, `LTIFR Target` | 1288 | 320 | 608 | 336 |
| 10 | Equipment Needing Attention | Table (Top 10 terburuk) | `Equipment Availability Rank (worst = 1)`, `dim_equipment[equipment_code]`, `Physical Availability %`, `MTBF (hrs)`, `Maintenance Cost per Operating Hour (USD/hr)` | 24 | 680 | 608 | 376 |
| 11 | Coal Quality by Type | Table / clustered column | `dim_coal_type[coal_type]`, `Average GCV (kcal/kg GAR)`, `Average Total Moisture (%)`, `Average Ash (%)`, `Average Sulphur (%)`, `Off-Spec Sample %` | 656 | 680 | 608 | 376 |
| 12 | Incidents by Type | Stacked column | `dim_date[year_month]`, `dim_incident_type[incident_type]`, `Total Incidents`, `Near Miss Count`, `LTI Count` | 1288 | 680 | 608 | 376 |

## 4. Halaman pendukung (tersembunyi)

Tiga halaman drill-through (1920x1080) dan dua tooltip (320x240). Contoh pada gambar: **Pit Foxtrot** (pit dengan estimasi laba negatif, lihat `business_insights.md`), pelanggan terbesar **Huadong Power Fuel Co.** dan excavator dengan availability terendah **EX-018**.

### Pit Detail (drill-through)

Filter drill-through: `dim_pit[pit_name]` (contoh nilai: Pit Foxtrot). Tombol *Kembali* di pojok kanan atas.

![Pit Detail (drill-through)](mockups/drill_pit_detail.png)

| # | Visual | Tipe | Field / measure | X | Y | W | H |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | Coal Production | KPI card | `Total Coal Production (ton)` | 24 | 168 | 292 | 128 |
| 2 | Overburden Removal | KPI card | `Total Overburden (BCM)` | 340 | 168 | 292 | 128 |
| 3 | Stripping Ratio | KPI card | `Stripping Ratio (BCM/ton)`, `dim_pit[strip_ratio_plan]` | 656 | 168 | 292 | 128 |
| 4 | Mining Productivity | KPI card | `Mining Productivity (ton/hr)` | 972 | 168 | 292 | 128 |
| 5 | Avg Daily Production | KPI card | `Average Daily Production (ton)` | 1288 | 168 | 292 | 128 |
| 6 | Equipment Utilization | KPI card | `Utilization of Availability %` | 1604 | 168 | 292 | 128 |
| 7 | Monthly Production & Stripping Ratio | Clustered column + line | `dim_date[year_month]`, `Total Coal Production (ton)`, `Stripping Ratio (BCM/ton)` | 24 | 320 | 1082 | 336 |
| 8 | Production by Shift | Bar chart | `dim_shift[shift_name]`, `Total Coal Production (ton)` | 1130 | 320 | 766 | 336 |
| 9 | Equipment Assigned to Pit | Table | `dim_equipment[equipment_code]`, `dim_equipment[equipment_type]`, `Physical Availability %`, `Utilization of Availability %`, `MTBF (hrs)` | 24 | 680 | 924 | 376 |
| 10 | Equipment Hours by Type | Stacked bar | `dim_equipment[equipment_type]`, `Operating Hours`, `Standby Hours`, `Breakdown Hours`, `PM Hours` | 972 | 680 | 924 | 376 |

### Customer Detail (drill-through)

Filter drill-through: `dim_customer[customer_name]` (contoh nilai: Huadong Power Fuel Co.). Tombol *Kembali* di pojok kanan atas.

![Customer Detail (drill-through)](mockups/drill_customer_detail.png)

| # | Visual | Tipe | Field / measure | X | Y | W | H |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | Total Revenue | KPI card | `Total Revenue (USD)` | 24 | 168 | 292 | 128 |
| 2 | Sales Volume | KPI card | `Total Sales Volume (ton)` | 340 | 168 | 292 | 128 |
| 3 | Average Selling Price | KPI card | `Average Selling Price (USD/ton)` | 656 | 168 | 292 | 128 |
| 4 | Shipments | KPI card | `Shipment Count` | 972 | 168 | 292 | 128 |
| 5 | Avg Shipment Size | KPI card | `Average Shipment Size (ton)` | 1288 | 168 | 292 | 128 |
| 6 | Customer Contribution | KPI card | `Customer Contribution %` | 1604 | 168 | 292 | 128 |
| 7 | Monthly Volume & ASP | Line and clustered column chart | `dim_date[year_month]`, `Total Sales Volume (ton)`, `Average Selling Price (USD/ton)` | 24 | 320 | 1082 | 336 |
| 8 | Sales by Coal Type | Donut chart | `dim_coal_type[coal_type]`, `Total Sales Volume (ton)` | 1130 | 320 | 766 | 336 |
| 9 | Sales by Destination | Bar chart | `dim_destination[destination_name]`, `Total Sales Volume (ton)` | 24 | 680 | 924 | 376 |
| 10 | Recent Shipments | Table | `fact_sales[shipment_no]`, `fact_sales[transaction_date]`, `dim_coal_type[coal_type]`, `fact_sales[volume_ton]`, `fact_sales[price_per_ton_usd]`, `fact_sales[revenue_usd]` | 972 | 680 | 924 | 376 |

### Equipment Detail (drill-through)

Filter drill-through: `dim_equipment[equipment_code]` (contoh nilai: EX-018). Tombol *Kembali* di pojok kanan atas.

![Equipment Detail (drill-through)](mockups/drill_equipment_detail.png)

| # | Visual | Tipe | Field / measure | X | Y | W | H |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | Physical Availability | KPI card | `Physical Availability %` | 24 | 168 | 292 | 128 |
| 2 | Utilization of Availability | KPI card | `Utilization of Availability %` | 340 | 168 | 292 | 128 |
| 3 | Operating Hours | KPI card | `Operating Hours` | 656 | 168 | 292 | 128 |
| 4 | Breakdown Hours | KPI card | `Breakdown Hours` | 972 | 168 | 292 | 128 |
| 5 | MTBF | KPI card | `MTBF (hrs)` | 1288 | 168 | 292 | 128 |
| 6 | MTTR | KPI card | `MTTR (hrs)` | 1604 | 168 | 292 | 128 |
| 7 | Monthly Equipment Hours | Stacked column | `dim_date[year_month]`, `Operating Hours`, `Standby Hours`, `Breakdown Hours`, `PM Hours` | 24 | 320 | 1082 | 336 |
| 8 | Monthly Maintenance Cost | Clustered column | `dim_date[year_month]`, `Maintenance WO Cost (USD)` | 1130 | 320 | 766 | 336 |
| 9 | Work Orders | Table | `fact_maintenance[wo_number]`, `fact_maintenance[transaction_date]`, `fact_maintenance[wo_type]`, `fact_maintenance[downtime_hrs]`, `fact_maintenance[maintenance_cost_usd]` | 24 | 680 | 1082 | 376 |
| 10 | Fuel Consumption | Column + line | `dim_date[year_month]`, `Total Fuel (L)`, `Fuel Burn Rate (L/op hr)` | 1130 | 680 | 766 | 376 |

### Report tooltip (320 x 240 px)

| Tooltip | Dipakai pada | Measure |
|---|---|---|
| Production Tooltip | Grafik produksi (halaman 1 & 2) | `Total Coal Production (ton)`, `Production Target (ton)`, `Production Variance (ton)`, `Coal Production MoM %`, `Coal Production YoY %` |
| Cost Tooltip | Grafik biaya (halaman 4) | `Total Operational Cost (USD)`, `Budget Cost (USD)`, `Cost Variance %`, `Cost Share %` |

![Production Tooltip](mockups/tooltip_production.png) ![Cost Tooltip](mockups/tooltip_cost.png)

## 5. Uji penerimaan (acceptance test) setelah dashboard dibangun

Set slicer **Tahun = 2025**, semua area. Nilai berikut harus tampil (sumber: contoh hasil terverifikasi di `dax_measures.md`):

| Halaman | Visual | Nilai yang diharapkan |
|---|---|---|
| 1 | KPI Total Production | `[Total Coal Production (ton)]` = **13,234,151 ton** |
| 1 | KPI Total Revenue | `[Total Revenue (USD)]` = **$807,288,439** |
| 1 | KPI Gross Margin | `[Gross Margin %]` = **34.9%** |
| 1 | KPI Cost per Ton | `[Cost per Ton (USD/ton)]` = **$39.70/ton** |
| 1 | Gauge Production Achievement | `[Production Achievement %]` = **99.1%** |
| 3 | KPI Average Selling Price | `[Average Selling Price (USD/ton)]` = **$60.89** |
| 2 | KPI Stripping Ratio | `[Stripping Ratio (BCM/ton)]` = **6.51** |
| 4 | KPI Fuel Cost | `[Fuel Cost (USD)]` = **$30,033,787** |
| 5 | KPI Physical Availability | `[Physical Availability %]` = **90.9%** |
| 5 | KPI LTIFR | `[LTIFR]` = **0.32** |

Jika angka berbeda: periksa (1) relationship non-aktif sesuai `model_setup.md`, (2) *Mark as date table*, (3) slicer tersembunyi/sinkron, (4) data ter-refresh.
