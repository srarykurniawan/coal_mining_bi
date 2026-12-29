# DAX Measures Library - Coal Mining BI

**127 measure** dalam **17 kategori**, seluruhnya divalidasi otomatis (lint kolom/tabel/measure, tanpa dependensi melingkar). Contoh hasil dihitung langsung dari database PostgreSQL `dwh` dengan SQL independen, sehingga angka yang sama harus muncul di Power BI pada konteks yang disebutkan.

## Konvensi

- Semua measure disimpan di tabel kosong `_Measures`; nama menyertakan satuan: `(ton)`, `(USD)`, `%`.
- Tabel kalender: `dim_date` (kolom `[date]` ditandai **Mark as date table**). Fungsi time intelligence memakai `dim_date[date]`.
- `DIVIDE()` dipakai untuk semua rasio (tidak pernah `/`). Rasio dihitung dari komponen, tidak pernah merata-ratakan rasio.
- **Guard `ISFILTERED`**: target dan biaya hanya tersedia pada grain area-bulan. Measure yang membandingkannya dengan data berdimensi lebih halus (pit, shift, pelanggan) mengembalikan BLANK pada konteks itu, bukan angka menyesatkan.
- **Semi-aditif**: stok (`Closing/Opening Stock`) diambil pada hari terakhir/pertama periode, tidak dijumlah antar hari.
- Relationship non-aktif (lihat `model_setup.md`) diaktifkan lewat `USERELATIONSHIP` bila diperlukan; tidak ada measure di sini yang membutuhkannya.
- Untuk time intelligence lintas banyak measure, alternatif praktik terbaik: *calculation group* (Tabular Editor). Di sini ditulis eksplisit agar langsung bisa dipakai tanpa alat tambahan.

## Hierarki dependensi

Level 0 = measure dasar (langsung dari kolom); level N = bergantung pada measure level N-1.

| Level | Jumlah | Contoh |
|--:|--:|---|
| 0 | 46 | `Total Coal Production (ton)`, `Total Overburden (BCM)`, `Mining Hours` |
| 1 | 59 | `Stripping Ratio (BCM/ton)`, `Mining Productivity (ton/hr)`, `Average Daily Production (ton)` |
| 2 | 17 | `Gross Margin %`, `Profit per Ton Sold (USD/ton)`, `Stock Level Status` |
| 3 | 4 | `Availability Gap vs Target (pp)`, `Equipment Availability Rank (worst = 1)`, `Cost Variance Color` |
| 4 | 1 | `Availability Color` |

Contoh rantai: `Gross Margin %` -> `Gross Profit (USD)` -> (`Total Revenue (USD)` <- `fact_sales[revenue_usd]`, `Total Operational Cost (USD)` <- `fact_cost[actual_cost_usd]`).

## Daftar isi

1. Total Production (6 measure)
2. Production Achievement & Target vs Actual (10 measure)
3. Sales Performance (4 measure)
4. Revenue Analysis (4 measure)
5. Cost Analysis (10 measure)
6. Profitability Analysis (4 measure)
7. Inventory Analysis (8 measure)
8. Equipment Productivity (16 measure)
9. Fuel Consumption (5 measure)
10. Maintenance Performance (7 measure)
11. Employee Productivity (8 measure)
12. HSE Performance (10 measure)
13. Coal Quality Analysis (6 measure)
14. Time Intelligence (YTD, MoM, YoY, Running Total) (14 measure)
15. Ranking (4 measure)
16. Variance Analysis (4 measure)
17. Dashboard Formatting (Dynamic Titles & Conditional Colors) (7 measure)

---
## Total Production

### Total Coal Production (ton)

```dax
Total Coal Production (ton) =
    SUM(fact_production[coal_ton])
```

- **Fungsi & tujuan:** Total batubara terangkut ke stockpile. Measure dasar seluruh analisis produksi.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_production[coal_ton]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Stripping Ratio (BCM/ton)]`, `[Mining Productivity (ton/hr)]`, `[Average Daily Production (ton)]`, `[Production Achievement %]`, `[Production Variance (ton)]`, `[Cost per Ton (USD/ton)]` dst.. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **13,234,151 ton**
- **Penggunaan di dashboard:** KPI card halaman 1 & 2; sumbu Y grafik tren produksi harian/bulanan.
- **Format:** `#,0`

### Total Overburden (BCM)

```dax
Total Overburden (BCM) =
    SUM(fact_production[overburden_bcm])
```

- **Fungsi & tujuan:** Total volume overburden yang dikupas; dasar stripping ratio.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_production[overburden_bcm]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Stripping Ratio (BCM/ton)]`, `[Overburden Achievement %]`, `[Excavator Productivity (BCM/op hr)]`, `[Fuel per BCM (L/BCM)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **86,119,998 BCM**
- **Penggunaan di dashboard:** KPI card halaman 2; kolom pada tabel pit.
- **Format:** `#,0`

### Stripping Ratio (BCM/ton)

```dax
Stripping Ratio (BCM/ton) =
    DIVIDE([Total Overburden (BCM)], [Total Coal Production (ton)])
```

- **Fungsi & tujuan:** BCM overburden yang harus dikupas untuk 1 ton batubara. Indikator beban kerja/biaya penambangan.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Overburden (BCM)]`, `[Total Coal Production (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **6.51**
- **Penggunaan di dashboard:** Bar chart per pit; line chart tren bulanan; conditional formatting terhadap rencana (dim_pit[strip_ratio_plan]).
- **Format:** `0.00`

### Mining Hours

```dax
Mining Hours =
    SUM(fact_production[working_hours])
```

- **Fungsi & tujuan:** Jam operasi excavator + dump truck pada kegiatan produksi.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_production[working_hours]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Mining Productivity (ton/hr)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **442,336 jam**
- **Penggunaan di dashboard:** Pembagi produktivitas penambangan.
- **Format:** `#,0`

### Mining Productivity (ton/hr)

```dax
Mining Productivity (ton/hr) =
    DIVIDE([Total Coal Production (ton)], [Mining Hours])
```

- **Fungsi & tujuan:** Ton batubara per jam operasi alat. Membandingkan efisiensi antar pit/shift.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`, `[Mining Hours]`; dipakai oleh `[Pit Productivity Rank]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **29.9 ton/jam**
- **Penggunaan di dashboard:** Bar chart per pit dan shift (halaman 2).
- **Format:** `#,0.0`

### Average Daily Production (ton)

```dax
Average Daily Production (ton) =
    DIVIDE([Total Coal Production (ton)], DISTINCTCOUNT(fact_production[date_key]))
```

- **Fungsi & tujuan:** Rata-rata produksi per hari kalender pada periode terpilih.
- **Penjelasan fungsi DAX:** `DISTINCTCOUNT` menghitung nilai unik pada kolom (kebal terhadap baris ganda); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** `fact_production[date_key]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **36,258 ton/hari**
- **Penggunaan di dashboard:** KPI card pendamping; garis acuan pada tren harian.
- **Format:** `#,0`

---
## Production Achievement & Target vs Actual

### Production Target (ton)

```dax
Production Target (ton) =
    IF(ISFILTERED(dim_pit) || ISFILTERED(dim_shift), BLANK(), SUM(fact_target[target_coal_ton]))
```

- **Fungsi & tujuan:** Target produksi bulanan per area. Dikosongkan bila pit/shift difilter karena target hanya tersedia per area-bulan.
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship); `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_target[target_coal_ton]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Production Achievement %]`, `[Production Variance (ton)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **13,352,728 ton**
- **Penggunaan di dashboard:** Garis target pada tren bulanan; pembanding KPI produksi.
- **Format:** `#,0`

### Production Achievement %

```dax
Production Achievement % =
    DIVIDE([Total Coal Production (ton)], [Production Target (ton)])
```

- **Fungsi & tujuan:** Persentase pencapaian produksi terhadap target.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`, `[Production Target (ton)]`; dipakai oleh `[Production Achievement Color]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **99.1%**
- **Penggunaan di dashboard:** KPI card dengan conditional formatting (hijau >= 100%, kuning 95-100%, merah < 95%); gauge.
- **Format:** `0.0%`

### Production Variance (ton)

```dax
Production Variance (ton) =
    IF(ISBLANK([Production Target (ton)]), BLANK(), [Total Coal Production (ton)] - [Production Target (ton)])
```

- **Fungsi & tujuan:** Selisih produksi aktual terhadap target (positif = melampaui target).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISBLANK` TRUE bila nilai kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Production Target (ton)]`, `[Total Coal Production (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **-118,577 ton**
- **Penggunaan di dashboard:** Waterfall/bar variance per bulan atau area.
- **Format:** `#,0;-#,0`

### Overburden Target (BCM)

```dax
Overburden Target (BCM) =
    IF(ISFILTERED(dim_pit) || ISFILTERED(dim_shift), BLANK(), SUM(fact_target[target_overburden_bcm]))
```

- **Fungsi & tujuan:** Target pengupasan overburden bulanan per area.
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship); `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_target[target_overburden_bcm]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Overburden Achievement %]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **87,175,926 BCM**
- **Penggunaan di dashboard:** Pembanding overburden aktual (halaman 2).
- **Format:** `#,0`

### Overburden Achievement %

```dax
Overburden Achievement % =
    DIVIDE([Total Overburden (BCM)], [Overburden Target (BCM)])
```

- **Fungsi & tujuan:** Pencapaian pengupasan overburden terhadap target.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Overburden (BCM)]`, `[Overburden Target (BCM)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **98.8%**
- **Penggunaan di dashboard:** KPI card halaman 2.
- **Format:** `0.0%`

### Sales Target (ton)

```dax
Sales Target (ton) =
    IF(ISFILTERED(dim_customer) || ISFILTERED(dim_coal_type) || ISFILTERED(dim_destination) || ISFILTERED(dim_stockpile), BLANK(), SUM(fact_target[target_sales_ton]))
```

- **Fungsi & tujuan:** Target volume penjualan bulanan per area. Dikosongkan bila difilter per pelanggan/jenis/tujuan/stockpile (target hanya per area-bulan).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship); `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_target[target_sales_ton]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Sales Achievement %]`, `[Target ASP (USD/ton)]`, `[Revenue Volume Effect (USD)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **13,286,844 ton**
- **Penggunaan di dashboard:** Pembanding volume penjualan (halaman 3).
- **Format:** `#,0`

### Sales Achievement %

```dax
Sales Achievement % =
    DIVIDE([Total Sales Volume (ton)], [Sales Target (ton)])
```

- **Fungsi & tujuan:** Pencapaian volume penjualan terhadap target.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Sales Volume (ton)]`, `[Sales Target (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **99.8%**
- **Penggunaan di dashboard:** KPI card halaman 1 & 3.
- **Format:** `0.0%`

### Revenue Target (USD)

```dax
Revenue Target (USD) =
    IF(ISFILTERED(dim_customer) || ISFILTERED(dim_coal_type) || ISFILTERED(dim_destination) || ISFILTERED(dim_stockpile), BLANK(), SUM(fact_target[target_revenue_usd]))
```

- **Fungsi & tujuan:** Target pendapatan bulanan per area.
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship); `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_target[target_revenue_usd]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Revenue Achievement %]`, `[Target ASP (USD/ton)]`, `[Revenue Variance vs Target (USD)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **$827,182,057**
- **Penggunaan di dashboard:** Pembanding revenue (halaman 3).
- **Format:** `$#,0`

### Revenue Achievement %

```dax
Revenue Achievement % =
    DIVIDE([Total Revenue (USD)], [Revenue Target (USD)])
```

- **Fungsi & tujuan:** Pencapaian pendapatan terhadap target.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`, `[Revenue Target (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **97.6%**
- **Penggunaan di dashboard:** KPI card halaman 1 & 3.
- **Format:** `0.0%`

### Target ASP (USD/ton)

```dax
Target ASP (USD/ton) =
    DIVIDE([Revenue Target (USD)], [Sales Target (ton)])
```

- **Fungsi & tujuan:** Harga jual yang tersirat dari target revenue dan volume. Dipakai memisahkan efek harga vs volume.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Revenue Target (USD)]`, `[Sales Target (ton)]`; dipakai oleh `[Revenue Volume Effect (USD)]`, `[Revenue Price Effect (USD)]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$62.26**
- **Penggunaan di dashboard:** Pembanding ASP; input analisis variance.
- **Format:** `$#,0.00`

---
## Sales Performance

### Total Sales Volume (ton)

```dax
Total Sales Volume (ton) =
    SUM(fact_sales[volume_ton])
```

- **Fungsi & tujuan:** Total volume batubara terjual (shipment).
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_sales[volume_ton]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Sales Achievement %]`, `[Average Shipment Size (ton)]`, `[DMO Volume Share %]`, `[Average Selling Price (USD/ton)]`, `[Profit per Ton Sold (USD/ton)]`, `[Break-even ASP (USD/ton)]` dst.. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **13,257,800 ton**
- **Penggunaan di dashboard:** KPI card halaman 1 & 3; tren volume bulanan.
- **Format:** `#,0`

### Shipment Count

```dax
Shipment Count =
    DISTINCTCOUNT(fact_sales[shipment_no])
```

- **Fungsi & tujuan:** Jumlah pengiriman unik (kebal terhadap baris ganda).
- **Penjelasan fungsi DAX:** `DISTINCTCOUNT` menghitung nilai unik pada kolom (kebal terhadap baris ganda)
- **Tabel & kolom:** `fact_sales[shipment_no]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Average Shipment Size (ton)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **497 shipment**
- **Penggunaan di dashboard:** KPI card; pembagi ukuran rata-rata shipment.
- **Format:** `#,0`

### Average Shipment Size (ton)

```dax
Average Shipment Size (ton) =
    DIVIDE([Total Sales Volume (ton)], [Shipment Count])
```

- **Fungsi & tujuan:** Rata-rata tonase per pengiriman; indikator efisiensi logistik pengapalan.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Sales Volume (ton)]`, `[Shipment Count]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **26,676 ton**
- **Penggunaan di dashboard:** Kolom pada tabel pelanggan/tujuan.
- **Format:** `#,0`

### DMO Volume Share %

```dax
DMO Volume Share % =
    DIVIDE(CALCULATE([Total Sales Volume (ton)], dim_customer[market] = "Domestic (DMO)"), [Total Sales Volume (ton)])
```

- **Fungsi & tujuan:** Porsi volume penjualan domestik (kewajiban DMO) terhadap total.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** `dim_customer[market]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Sales Volume (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **21.0%**
- **Penggunaan di dashboard:** Donut chart Domestic vs Export (halaman 3).
- **Format:** `0.0%`

---
## Revenue Analysis

### Total Revenue (USD)

```dax
Total Revenue (USD) =
    SUM(fact_sales[revenue_usd])
```

- **Fungsi & tujuan:** Total pendapatan penjualan batubara (USD).
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_sales[revenue_usd]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Revenue Achievement %]`, `[Average Selling Price (USD/ton)]`, `[Export Revenue Share %]`, `[Customer Contribution %]`, `[Gross Profit (USD)]`, `[Gross Margin %]` dst.. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **$807,288,439**
- **Penggunaan di dashboard:** KPI card halaman 1 & 3; tren bulanan.
- **Format:** `$#,0`

### Average Selling Price (USD/ton)

```dax
Average Selling Price (USD/ton) =
    DIVIDE([Total Revenue (USD)], [Total Sales Volume (ton)])
```

- **Fungsi & tujuan:** ASP = revenue / volume (rata-rata tertimbang volume; BUKAN rata-rata kolom harga).
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`, `[Total Sales Volume (ton)]`; dipakai oleh `[Revenue Price Effect (USD)]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$60.89**
- **Penggunaan di dashboard:** KPI card; tren ASP; kolom tabel per jenis batubara.
- **Format:** `$#,0.00`

### Export Revenue Share %

```dax
Export Revenue Share % =
    DIVIDE(CALCULATE([Total Revenue (USD)], dim_customer[market] = "Export"), [Total Revenue (USD)])
```

- **Fungsi & tujuan:** Porsi pendapatan dari pasar ekspor.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** `dim_customer[market]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **82.9%**
- **Penggunaan di dashboard:** Donut chart / card halaman 3.
- **Format:** `0.0%`

### Customer Contribution %

```dax
Customer Contribution % =
    DIVIDE([Total Revenue (USD)], CALCULATE([Total Revenue (USD)], ALLSELECTED(dim_customer)))
```

- **Fungsi & tujuan:** Kontribusi revenue tiap pelanggan terhadap total pelanggan yang sedang dipilih (ALLSELECTED menghormati slicer).
- **Penjelasan fungsi DAX:** `ALLSELECTED` menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'; `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025, pelanggan terbesar): **14.6%**
- **Penggunaan di dashboard:** Kolom % pada tabel/bar chart pelanggan (halaman 3).
- **Format:** `0.0%`

---
## Cost Analysis

### Total Operational Cost (USD)

```dax
Total Operational Cost (USD) =
    SUM(fact_cost[actual_cost_usd])
```

- **Fungsi & tujuan:** Total biaya operasional aktual seluruh kategori.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_cost[actual_cost_usd]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Budget Variance (USD)]`, `[Budget Utilization %]`, `[Cost per Ton (USD/ton)]`, `[Fuel Cost (USD)]`, `[Maintenance Cost (USD)]`, `[Labor Cost (USD)]` dst.. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **$525,420,571**
- **Penggunaan di dashboard:** KPI card halaman 1 & 4.
- **Format:** `$#,0`

### Budget Cost (USD)

```dax
Budget Cost (USD) =
    SUM(fact_cost[budget_cost_usd])
```

- **Fungsi & tujuan:** Total anggaran biaya.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_cost[budget_cost_usd]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Budget Variance (USD)]`, `[Budget Utilization %]`, `[Cost Variance %]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **$523,126,635**
- **Penggunaan di dashboard:** Pembanding Actual vs Budget (halaman 4).
- **Format:** `$#,0`

### Budget Variance (USD)

```dax
Budget Variance (USD) =
    [Total Operational Cost (USD)] - [Budget Cost (USD)]
```

- **Fungsi & tujuan:** Aktual dikurangi budget. Positif = boros (overrun), negatif = hemat.
- **Penjelasan fungsi DAX:** referensi measure saja (tanpa fungsi tambahan).
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`, `[Budget Cost (USD)]`; dipakai oleh `[Cost Variance %]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **+2,293,936 USD**
- **Penggunaan di dashboard:** Bar variance per kategori; conditional formatting merah bila positif.
- **Format:** `$#,0;-$#,0`

### Budget Utilization %

```dax
Budget Utilization % =
    DIVIDE([Total Operational Cost (USD)], [Budget Cost (USD)])
```

- **Fungsi & tujuan:** Persentase biaya aktual terhadap budget (> 100% = melampaui anggaran).
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`, `[Budget Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **100.4%**
- **Penggunaan di dashboard:** Gauge / KPI card halaman 4.
- **Format:** `0.0%`

### Cost per Ton (USD/ton)

```dax
Cost per Ton (USD/ton) =
    IF(ISFILTERED(dim_pit) || ISFILTERED(dim_shift), BLANK(), DIVIDE([Total Operational Cost (USD)], [Total Coal Production (ton)]))
```

- **Fungsi & tujuan:** Biaya operasional per ton batubara diproduksi. Dikosongkan bila pit/shift difilter (biaya hanya per area-bulan-kategori).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship)
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`, `[Total Coal Production (ton)]`; dipakai oleh `[Cost per Ton YoY %]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$39.70/ton**
- **Penggunaan di dashboard:** KPI card halaman 1 & 4; tren bulanan; dipecah per kategori biaya.
- **Format:** `$#,0.00`

### Fuel Cost (USD)

```dax
Fuel Cost (USD) =
    CALCULATE([Total Operational Cost (USD)], dim_cost_category[cost_category] = "Fuel")
```

- **Fungsi & tujuan:** Biaya BBM (kategori Fuel).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX)
- **Tabel & kolom:** `dim_cost_category[cost_category]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$30,033,787**
- **Penggunaan di dashboard:** KPI card halaman 4.
- **Format:** `$#,0`

### Maintenance Cost (USD)

```dax
Maintenance Cost (USD) =
    CALCULATE([Total Operational Cost (USD)], dim_cost_category[cost_category] = "Maintenance")
```

- **Fungsi & tujuan:** Biaya perawatan alat (kategori Maintenance).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX)
- **Tabel & kolom:** `dim_cost_category[cost_category]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$19,988,628**
- **Penggunaan di dashboard:** KPI card halaman 4.
- **Format:** `$#,0`

### Labor Cost (USD)

```dax
Labor Cost (USD) =
    CALCULATE([Total Operational Cost (USD)], dim_cost_category[cost_category] = "Labor")
```

- **Fungsi & tujuan:** Biaya tenaga kerja (kategori Labor).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX)
- **Tabel & kolom:** `dim_cost_category[cost_category]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$29,919,458**
- **Penggunaan di dashboard:** KPI card halaman 4.
- **Format:** `$#,0`

### Hauling Cost (USD)

```dax
Hauling Cost (USD) =
    CALCULATE([Total Operational Cost (USD)], dim_cost_category[cost_category] = "Hauling & Logistics")
```

- **Fungsi & tujuan:** Biaya hauling dan logistik (angkut truk + tongkang/pelabuhan).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX)
- **Tabel & kolom:** `dim_cost_category[cost_category]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$150,743,615**
- **Penggunaan di dashboard:** KPI card halaman 4.
- **Format:** `$#,0`

### Cost Share %

```dax
Cost Share % =
    DIVIDE([Total Operational Cost (USD)], CALCULATE([Total Operational Cost (USD)], ALLSELECTED(dim_cost_category)))
```

- **Fungsi & tujuan:** Porsi tiap kategori terhadap total biaya terpilih.
- **Penjelasan fungsi DAX:** `ALLSELECTED` menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'; `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025, kategori Fuel): **5.7%**
- **Penggunaan di dashboard:** Donut/treemap cost breakdown (halaman 4). Contoh: porsi Fuel.
- **Format:** `0.0%`

---
## Profitability Analysis

### Gross Profit (USD)

```dax
Gross Profit (USD) =
    IF(ISFILTERED(dim_customer) || ISFILTERED(dim_coal_type) || ISFILTERED(dim_destination) || ISFILTERED(dim_stockpile), BLANK(),
        [Total Revenue (USD)] - CALCULATE([Total Operational Cost (USD)], REMOVEFILTERS(dim_cost_category)))
```

- **Fungsi & tujuan:** Revenue dikurangi seluruh biaya operasional. REMOVEFILTERS(dim_cost_category) agar slicer kategori tidak merusak laba; dikosongkan bila difilter per pelanggan/jenis (biaya tidak punya dimensi itu).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship); `REMOVEFILTERS` menghapus filter pada tabel/kolom (pengganti ALL di dalam CALCULATE)
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`, `[Total Operational Cost (USD)]`; dipakai oleh `[Gross Margin %]`, `[Profit per Ton Sold (USD/ton)]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$281,867,868**
- **Penggunaan di dashboard:** KPI card halaman 1 & 4; tren laba bulanan.
- **Format:** `$#,0;-$#,0`

### Gross Margin %

```dax
Gross Margin % =
    DIVIDE([Gross Profit (USD)], [Total Revenue (USD)])
```

- **Fungsi & tujuan:** Gross profit sebagai persentase revenue.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Gross Profit (USD)]`, `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **34.9%**
- **Penggunaan di dashboard:** KPI card; line chart margin bulanan (halaman 4).
- **Format:** `0.0%`

### Profit per Ton Sold (USD/ton)

```dax
Profit per Ton Sold (USD/ton) =
    DIVIDE([Gross Profit (USD)], [Total Sales Volume (ton)])
```

- **Fungsi & tujuan:** Laba kotor per ton terjual.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Gross Profit (USD)]`, `[Total Sales Volume (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **$21.26/ton**
- **Penggunaan di dashboard:** Kolom tabel area/periode.
- **Format:** `$#,0.00`

### Break-even ASP (USD/ton)

```dax
Break-even ASP (USD/ton) =
    DIVIDE(CALCULATE([Total Operational Cost (USD)], REMOVEFILTERS(dim_cost_category)), [Total Sales Volume (ton)])
```

- **Fungsi & tujuan:** Harga jual minimum agar tidak rugi (total biaya / volume terjual). Dibandingkan dengan ASP untuk melihat bantalan margin.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `REMOVEFILTERS` menghapus filter pada tabel/kolom (pengganti ALL di dalam CALCULATE)
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`, `[Total Sales Volume (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$39.63/ton**
- **Penggunaan di dashboard:** Garis acuan pada tren ASP (halaman 3/4).
- **Format:** `$#,0.00`

---
## Inventory Analysis

### Closing Stock (ton)

```dax
Closing Stock (ton) =
    VAR _lastDay = MAX(fact_inventory[date_key])
    RETURN CALCULATE(SUM(fact_inventory[closing_ton]), fact_inventory[date_key] = _lastDay)
```

- **Fungsi & tujuan:** Stok akhir pada HARI TERAKHIR periode terpilih (semi-aditif: stok tidak boleh dijumlahkan antar hari).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `MAX` nilai terbesar; `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_inventory[closing_ton]`, `fact_inventory[date_key]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Stockpile Utilization %]`, `[Days of Inventory (days)]`. Level dependensi: 0.
- **Contoh hasil** (31 Des 2025 (akhir periode)): **347,327 ton**
- **Penggunaan di dashboard:** KPI card halaman 5; bar per stockpile/jenis batubara.
- **Format:** `#,0`

### Opening Stock (ton)

```dax
Opening Stock (ton) =
    VAR _firstDay = MIN(fact_inventory[date_key])
    RETURN CALCULATE(SUM(fact_inventory[opening_ton]), fact_inventory[date_key] = _firstDay)
```

- **Fungsi & tujuan:** Stok awal pada HARI PERTAMA periode terpilih.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `MIN` nilai terkecil; `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_inventory[date_key]`, `fact_inventory[opening_ton]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (1 Jan 2025 (awal periode)): **370,976 ton**
- **Penggunaan di dashboard:** Titik awal waterfall pergerakan stok.
- **Format:** `#,0`

### Stock In (ton)

```dax
Stock In (ton) =
    SUM(fact_inventory[in_ton])
```

- **Fungsi & tujuan:** Penerimaan stok dari produksi sepanjang periode.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_inventory[in_ton]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Net Stock Movement (ton)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **13,234,151 ton**
- **Penggunaan di dashboard:** Waterfall pergerakan stok.
- **Format:** `#,0`

### Stock Out (ton)

```dax
Stock Out (ton) =
    SUM(fact_inventory[out_ton])
```

- **Fungsi & tujuan:** Pengeluaran stok untuk penjualan sepanjang periode.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_inventory[out_ton]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Net Stock Movement (ton)]`, `[Days of Inventory (days)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **13,257,800 ton**
- **Penggunaan di dashboard:** Waterfall pergerakan stok.
- **Format:** `#,0`

### Net Stock Movement (ton)

```dax
Net Stock Movement (ton) =
    [Stock In (ton)] - [Stock Out (ton)]
```

- **Fungsi & tujuan:** Perubahan bersih stok (= Closing - Opening). Positif = stok menumpuk.
- **Penjelasan fungsi DAX:** referensi measure saja (tanpa fungsi tambahan).
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Stock In (ton)]`, `[Stock Out (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **-23,649 ton**
- **Penggunaan di dashboard:** Bar per bulan; deteksi penumpukan stockpile.
- **Format:** `#,0;-#,0`

### Stockpile Utilization %

```dax
Stockpile Utilization % =
    DIVIDE([Closing Stock (ton)], SUM(dim_stockpile[capacity_ton]))
```

- **Fungsi & tujuan:** Stok akhir terhadap kapasitas stockpile yang dipilih (tanpa slicer = kapasitas seluruh stockpile).
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `dim_stockpile[capacity_ton]`
- **Hubungan dengan measure lain:** bergantung pada `[Closing Stock (ton)]`; dipakai oleh `[Stock Level Status]`. Level dependensi: 1.
- **Contoh hasil** (31 Des 2025 (akhir periode)): **41.8%**
- **Penggunaan di dashboard:** Gauge per stockpile (halaman 5).
- **Format:** `0.0%`

### Days of Inventory (days)

```dax
Days of Inventory (days) =
    DIVIDE([Closing Stock (ton)], DIVIDE([Stock Out (ton)], DISTINCTCOUNT(fact_inventory[date_key])))
```

- **Fungsi & tujuan:** Stok akhir dibagi rata-rata pengeluaran harian = berapa hari stok cukup untuk dikirim.
- **Penjelasan fungsi DAX:** `DISTINCTCOUNT` menghitung nilai unik pada kolom (kebal terhadap baris ganda); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** `fact_inventory[date_key]`
- **Hubungan dengan measure lain:** bergantung pada `[Closing Stock (ton)]`, `[Stock Out (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (31 Des 2025 (akhir periode)): **9.6 hari**
- **Penggunaan di dashboard:** KPI card halaman 5; pembanding level optimal.
- **Format:** `#,0.0`

### Stock Level Status

```dax
Stock Level Status =
    VAR _u = [Stockpile Utilization %]
    RETURN SWITCH(TRUE(), ISBLANK(_u), BLANK(), _u < 0.25, "Low", _u > 0.40, "High", "Optimal")
```

- **Fungsi & tujuan:** Label level stok: Low < 25%, Optimal 25-40%, High > 40% dari kapasitas (ambang dari distribusi historis: sekitar persentil 10 dan 90; dapat disesuaikan manajemen).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `ISBLANK` TRUE bila nilai kosong; `SWITCH` percabangan banyak kondisi (SWITCH(TRUE(), ...) = IF bertingkat); `TRUE` nilai logika benar (dipakai pada pola SWITCH(TRUE(), ...))
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Stockpile Utilization %]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (31 Des 2025 (akhir periode)): **High**
- **Penggunaan di dashboard:** Conditional formatting kartu stockpile (merah/hijau/kuning).
- **Format:** `@`

---
## Equipment Productivity

### Scheduled Hours

```dax
Scheduled Hours =
    SUM(fact_equipment_usage[scheduled_hrs])
```

- **Fungsi & tujuan:** Jam terjadwal alat (8 jam x shift).
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_equipment_usage[scheduled_hrs]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Available Hours]`, `[Physical Availability %]`, `[Effective Utilization %]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **805,920 jam**
- **Penggunaan di dashboard:** Dasar availability/utilization.
- **Format:** `#,0`

### Operating Hours

```dax
Operating Hours =
    SUM(fact_equipment_usage[operating_hrs])
```

- **Fungsi & tujuan:** Jam alat benar-benar beroperasi.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_equipment_usage[operating_hrs]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Utilization of Availability %]`, `[Effective Utilization %]`, `[Truck Productivity (ton/op hr)]`, `[Excavator Productivity (BCM/op hr)]`, `[Fuel Burn Rate (L/op hr)]`, `[MTBF (hrs)]` dst.. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **530,892 jam**
- **Penggunaan di dashboard:** Pembilang utilization; pembagi produktivitas/BBM.
- **Format:** `#,0`

### Standby Hours

```dax
Standby Hours =
    SUM(fact_equipment_usage[standby_hrs])
```

- **Fungsi & tujuan:** Jam standby (hujan, antri, menunggu).
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_equipment_usage[standby_hrs]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **201,875 jam**
- **Penggunaan di dashboard:** Stacked bar pemakaian jam alat.
- **Format:** `#,0`

### Breakdown Hours

```dax
Breakdown Hours =
    SUM(fact_equipment_usage[breakdown_hrs])
```

- **Fungsi & tujuan:** Jam rusak (corrective downtime).
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_equipment_usage[breakdown_hrs]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Available Hours]`, `[Planned Maintenance Ratio %]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **66,530 jam**
- **Penggunaan di dashboard:** Stacked bar; Pareto alat bermasalah.
- **Format:** `#,0`

### PM Hours

```dax
PM Hours =
    SUM(fact_equipment_usage[pm_hrs])
```

- **Fungsi & tujuan:** Jam preventive maintenance terjadwal.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_equipment_usage[pm_hrs]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Available Hours]`, `[Planned Maintenance Ratio %]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **6,624 jam**
- **Penggunaan di dashboard:** Stacked bar pemakaian jam alat.
- **Format:** `#,0`

### Available Hours

```dax
Available Hours =
    [Scheduled Hours] - [Breakdown Hours] - [PM Hours]
```

- **Fungsi & tujuan:** Jam alat tersedia untuk bekerja (terjadwal dikurangi downtime).
- **Penjelasan fungsi DAX:** referensi measure saja (tanpa fungsi tambahan).
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Scheduled Hours]`, `[Breakdown Hours]`, `[PM Hours]`; dipakai oleh `[Physical Availability %]`, `[Utilization of Availability %]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **732,766 jam**
- **Penggunaan di dashboard:** Pembagi Utilization of Availability.
- **Format:** `#,0`

### Physical Availability %

```dax
Physical Availability % =
    DIVIDE([Available Hours], [Scheduled Hours])
```

- **Fungsi & tujuan:** PA: persentase waktu alat siap dipakai (tidak rusak/PM).
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Available Hours]`, `[Scheduled Hours]`; dipakai oleh `[Availability Gap vs Target (pp)]`, `[Equipment Availability Rank (worst = 1)]`. Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **90.9%**
- **Penggunaan di dashboard:** KPI card halaman 5; bar per tipe alat; conditional formatting vs target.
- **Format:** `0.0%`

### Utilization of Availability %

```dax
Utilization of Availability % =
    DIVIDE([Operating Hours], [Available Hours])
```

- **Fungsi & tujuan:** UA: dari waktu tersedia, berapa persen alat benar-benar bekerja.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Operating Hours]`, `[Available Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **72.5%**
- **Penggunaan di dashboard:** KPI card halaman 2 & 5.
- **Format:** `0.0%`

### Effective Utilization %

```dax
Effective Utilization % =
    DIVIDE([Operating Hours], [Scheduled Hours])
```

- **Fungsi & tujuan:** EU: jam operasi terhadap seluruh jam terjadwal (= PA x UA).
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Operating Hours]`, `[Scheduled Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **65.9%**
- **Penggunaan di dashboard:** Ringkasan efisiensi alat.
- **Format:** `0.0%`

### Availability Target %

```dax
Availability Target % =
    IF(ISFILTERED(dim_pit) || ISFILTERED(dim_equipment), BLANK(), AVERAGE(fact_target[target_availability_pct]) / 100)
```

- **Fungsi & tujuan:** Target physical availability (dikosongkan bila difilter per pit/alat karena target per area).
- **Penjelasan fungsi DAX:** `AVERAGE` rata-rata kolom; sel kosong diabaikan (bukan dihitung nol); `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship)
- **Tabel & kolom:** `fact_target[target_availability_pct]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Availability Gap vs Target (pp)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **90.0%**
- **Penggunaan di dashboard:** Garis target pada grafik availability.
- **Format:** `0.0%`

### Availability Gap vs Target (pp)

```dax
Availability Gap vs Target (pp) =
    IF(ISBLANK([Availability Target %]), BLANK(), ([Physical Availability %] - [Availability Target %]) * 100)
```

- **Fungsi & tujuan:** Selisih PA terhadap target dalam poin persentase.
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISBLANK` TRUE bila nilai kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Availability Target %]`, `[Physical Availability %]`; dipakai oleh `[Availability Color]`. Level dependensi: 3.
- **Contoh hasil** (Tahun 2025 (semua area)): **+0.9 pp**
- **Penggunaan di dashboard:** Conditional formatting kartu availability.
- **Format:** `0.0;-0.0`

### Total Trips

```dax
Total Trips =
    SUM(fact_hauling[trips])
```

- **Fungsi & tujuan:** Jumlah ritase dump truck.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_hauling[trips]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Average Payload per Trip (ton)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **273,169 trip**
- **Penggunaan di dashboard:** Dasar payload dan produktivitas truk.
- **Format:** `#,0`

### Hauling Volume (ton)

```dax
Hauling Volume (ton) =
    SUM(fact_hauling[volume_ton])
```

- **Fungsi & tujuan:** Volume batubara terangkut oleh truk (rekonsiliasi = produksi).
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_hauling[volume_ton]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Average Payload per Trip (ton)]`, `[Truck Productivity (ton/op hr)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **13,234,151 ton**
- **Penggunaan di dashboard:** Tabel hauling per truck.
- **Format:** `#,0`

### Average Payload per Trip (ton)

```dax
Average Payload per Trip (ton) =
    DIVIDE([Hauling Volume (ton)], [Total Trips])
```

- **Fungsi & tujuan:** Rata-rata muatan per trip; indikator pemanfaatan kapasitas truk.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Hauling Volume (ton)]`, `[Total Trips]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **48.4 ton**
- **Penggunaan di dashboard:** Tabel/bar per model truk.
- **Format:** `#,0.0`

### Truck Productivity (ton/op hr)

```dax
Truck Productivity (ton/op hr) =
    DIVIDE([Hauling Volume (ton)], CALCULATE([Operating Hours], dim_equipment[equipment_type] = "Dump Truck"))
```

- **Fungsi & tujuan:** Ton terangkut per jam operasi dump truck.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** `dim_equipment[equipment_type]`
- **Hubungan dengan measure lain:** bergantung pada `[Hauling Volume (ton)]`, `[Operating Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **44.6 ton/jam**
- **Penggunaan di dashboard:** Bar per pit/model truk (halaman 2/5).
- **Format:** `#,0.0`

### Excavator Productivity (BCM/op hr)

```dax
Excavator Productivity (BCM/op hr) =
    IF(ISFILTERED(dim_equipment[equipment_code]), BLANK(),
        DIVIDE([Total Overburden (BCM)], CALCULATE([Operating Hours], dim_equipment[equipment_type] = "Excavator")))
```

- **Fungsi & tujuan:** BCM overburden per jam operasi excavator (dikosongkan bila difilter per unit karena overburden tercatat per pit-shift).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship)
- **Tabel & kolom:** `dim_equipment[equipment_code]`, `dim_equipment[equipment_type]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Overburden (BCM)]`, `[Operating Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **590.3 BCM/jam**
- **Penggunaan di dashboard:** Bar per pit (halaman 2).
- **Format:** `#,0.0`

---
## Fuel Consumption

### Total Fuel (L)

```dax
Total Fuel (L) =
    SUM(fact_fuel[fuel_liter])
```

- **Fungsi & tujuan:** Total konsumsi BBM (liter).
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_fuel[fuel_liter]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Average Fuel Price (USD/L)]`, `[Fuel Burn Rate (L/op hr)]`, `[Fuel per BCM (L/BCM)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **34,564,903 L**
- **Penggunaan di dashboard:** KPI card halaman 5; tren bulanan.
- **Format:** `#,0`

### Equipment Fuel Spend (USD)

```dax
Equipment Fuel Spend (USD) =
    SUM(fact_fuel[fuel_cost_usd])
```

- **Fungsi & tujuan:** Biaya BBM per unit alat (menu drill-down alat). Total area-bulan sama dengan [Fuel Cost (USD)].
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_fuel[fuel_cost_usd]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Average Fuel Price (USD/L)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **$30,033,787**
- **Penggunaan di dashboard:** Tabel alat dengan BBM terboros.
- **Format:** `$#,0`

### Average Fuel Price (USD/L)

```dax
Average Fuel Price (USD/L) =
    DIVIDE([Equipment Fuel Spend (USD)], [Total Fuel (L)])
```

- **Fungsi & tujuan:** Harga BBM rata-rata tertimbang volume.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Equipment Fuel Spend (USD)]`, `[Total Fuel (L)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$0.869/L**
- **Penggunaan di dashboard:** Tren harga BBM (faktor penjelas kenaikan biaya).
- **Format:** `$#,0.000`

### Fuel Burn Rate (L/op hr)

```dax
Fuel Burn Rate (L/op hr) =
    DIVIDE([Total Fuel (L)], [Operating Hours])
```

- **Fungsi & tujuan:** Liter BBM per jam operasi (termasuk BBM saat standby).
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Fuel (L)]`, `[Operating Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **65.1 L/jam**
- **Penggunaan di dashboard:** Bar per tipe alat; deteksi alat boros.
- **Format:** `#,0.0`

### Fuel per BCM (L/BCM)

```dax
Fuel per BCM (L/BCM) =
    IF(ISFILTERED(dim_equipment), BLANK(), DIVIDE([Total Fuel (L)], [Total Overburden (BCM)]))
```

- **Fungsi & tujuan:** Intensitas BBM terhadap pekerjaan pengupasan (dikosongkan bila difilter per alat).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship)
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Fuel (L)]`, `[Total Overburden (BCM)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **0.401 L/BCM**
- **Penggunaan di dashboard:** Tren efisiensi BBM bulanan.
- **Format:** `#,0.000`

---
## Maintenance Performance

### Maintenance WO Cost (USD)

```dax
Maintenance WO Cost (USD) =
    SUM(fact_maintenance[maintenance_cost_usd])
```

- **Fungsi & tujuan:** Biaya work order per alat (drill-down). Total area-bulan sama dengan [Maintenance Cost (USD)].
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_maintenance[maintenance_cost_usd]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Maintenance Cost per Operating Hour (USD/hr)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **$19,988,628**
- **Penggunaan di dashboard:** Tabel alat dengan biaya terbesar.
- **Format:** `$#,0`

### Work Order Count

```dax
Work Order Count =
    COUNTROWS(fact_maintenance)
```

- **Fungsi & tujuan:** Jumlah work order maintenance.
- **Penjelasan fungsi DAX:** `COUNTROWS` menghitung jumlah baris tabel pada filter context
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Corrective WO Count]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **15,927 WO**
- **Penggunaan di dashboard:** KPI card halaman 5.
- **Format:** `#,0`

### Corrective WO Count

```dax
Corrective WO Count =
    CALCULATE([Work Order Count], fact_maintenance[wo_type] = "Corrective")
```

- **Fungsi & tujuan:** Jumlah kerusakan (WO korektif).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX)
- **Tabel & kolom:** `fact_maintenance[wo_type]`
- **Hubungan dengan measure lain:** bergantung pada `[Work Order Count]`; dipakai oleh `[MTBF (hrs)]`, `[MTTR (hrs)]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **14,823 WO**
- **Penggunaan di dashboard:** Dasar MTBF/MTTR.
- **Format:** `#,0`

### Planned Maintenance Ratio %

```dax
Planned Maintenance Ratio % =
    DIVIDE([PM Hours], [PM Hours] + [Breakdown Hours])
```

- **Fungsi & tujuan:** Porsi downtime terencana (PM) dibanding total downtime. Makin tinggi = perawatan makin proaktif.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[PM Hours]`, `[Breakdown Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **9.1%**
- **Penggunaan di dashboard:** KPI card halaman 5.
- **Format:** `0.0%`

### MTBF (hrs)

```dax
MTBF (hrs) =
    DIVIDE([Operating Hours], [Corrective WO Count])
```

- **Fungsi & tujuan:** Mean Time Between Failures: jam operasi per kerusakan.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Operating Hours]`, `[Corrective WO Count]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **35.8 jam**
- **Penggunaan di dashboard:** Bar per tipe/model alat.
- **Format:** `#,0.0`

### MTTR (hrs)

```dax
MTTR (hrs) =
    DIVIDE(CALCULATE(SUM(fact_maintenance[downtime_hrs]), fact_maintenance[wo_type] = "Corrective"), [Corrective WO Count])
```

- **Fungsi & tujuan:** Mean Time To Repair: rata-rata jam perbaikan per kerusakan.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_maintenance[downtime_hrs]`, `fact_maintenance[wo_type]`
- **Hubungan dengan measure lain:** bergantung pada `[Corrective WO Count]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **4.49 jam**
- **Penggunaan di dashboard:** Bar per tipe alat.
- **Format:** `#,0.00`

### Maintenance Cost per Operating Hour (USD/hr)

```dax
Maintenance Cost per Operating Hour (USD/hr) =
    DIVIDE([Maintenance WO Cost (USD)], [Operating Hours])
```

- **Fungsi & tujuan:** Biaya perawatan per jam operasi (membantu keputusan replace vs repair).
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Maintenance WO Cost (USD)]`, `[Operating Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **$37.65/jam**
- **Penggunaan di dashboard:** Tabel per model/umur alat.
- **Format:** `$#,0.00`

---
## Employee Productivity

### Active Employees

```dax
Active Employees =
    DISTINCTCOUNT(fact_employee_perf[employee_key])
```

- **Fungsi & tujuan:** Jumlah karyawan unik yang tercatat pada periode.
- **Penjelasan fungsi DAX:** `DISTINCTCOUNT` menghitung nilai unik pada kolom (kebal terhadap baris ganda)
- **Tabel & kolom:** `fact_employee_perf[employee_key]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **1,149 orang**
- **Penggunaan di dashboard:** KPI card.
- **Format:** `#,0`

### Employee Worked Hours

```dax
Employee Worked Hours =
    SUM(fact_employee_perf[worked_hours])
```

- **Fungsi & tujuan:** Total jam kerja karyawan (termasuk lembur).
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_employee_perf[worked_hours]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Overtime Ratio %]`, `[Coal per Employee Hour (ton/manhour)]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **2,927,763 jam**
- **Penggunaan di dashboard:** Pembagi produktivitas tenaga kerja.
- **Format:** `#,0`

### Employee Labor Cost (USD)

```dax
Employee Labor Cost (USD) =
    SUM(fact_employee_perf[labor_cost_usd])
```

- **Fungsi & tujuan:** Biaya tenaga kerja per karyawan/departemen. Total area-bulan sama dengan [Labor Cost (USD)].
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_employee_perf[labor_cost_usd]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **$29,919,458**
- **Penggunaan di dashboard:** Tabel departemen.
- **Format:** `$#,0`

### Average Attendance %

```dax
Average Attendance % =
    AVERAGE(fact_employee_perf[attendance_pct]) / 100
```

- **Fungsi & tujuan:** Rata-rata tingkat kehadiran.
- **Penjelasan fungsi DAX:** `AVERAGE` rata-rata kolom; sel kosong diabaikan (bukan dihitung nol)
- **Tabel & kolom:** `fact_employee_perf[attendance_pct]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **95.9%**
- **Penggunaan di dashboard:** KPI card/ tren.
- **Format:** `0.0%`

### Average Productivity Score

```dax
Average Productivity Score =
    AVERAGE(fact_employee_perf[productivity_score])
```

- **Fungsi & tujuan:** Rata-rata skor produktivitas (nilai kosong diabaikan, tidak dihitung sebagai nol).
- **Penjelasan fungsi DAX:** `AVERAGE` rata-rata kolom; sel kosong diabaikan (bukan dihitung nol)
- **Tabel & kolom:** `fact_employee_perf[productivity_score]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **78.0**
- **Penggunaan di dashboard:** Bar per departemen.
- **Format:** `0.0`

### Overtime Hours

```dax
Overtime Hours =
    SUM(fact_employee_perf[overtime_hrs])
```

- **Fungsi & tujuan:** Total jam lembur.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_employee_perf[overtime_hrs]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Overtime Ratio %]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **241,246 jam**
- **Penggunaan di dashboard:** Tren lembur.
- **Format:** `#,0`

### Overtime Ratio %

```dax
Overtime Ratio % =
    DIVIDE([Overtime Hours], [Employee Worked Hours])
```

- **Fungsi & tujuan:** Lembur terhadap total jam kerja; indikator kelelahan/kekurangan SDM.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Overtime Hours]`, `[Employee Worked Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **8.2%**
- **Penggunaan di dashboard:** Bar per departemen.
- **Format:** `0.0%`

### Coal per Employee Hour (ton/manhour)

```dax
Coal per Employee Hour (ton/manhour) =
    IF(ISFILTERED(dim_employee), BLANK(), DIVIDE([Total Coal Production (ton)], [Employee Worked Hours]))
```

- **Fungsi & tujuan:** Produksi per jam kerja karyawan (dikosongkan bila difilter per karyawan/departemen).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `IF` percabangan kondisional; `ISFILTERED` TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship)
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`, `[Employee Worked Hours]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **4.520 ton/jam**
- **Penggunaan di dashboard:** Tren produktivitas tenaga kerja.
- **Format:** `#,0.000`

---
## HSE Performance

### Total Incidents

```dax
Total Incidents =
    COUNTROWS(fact_hse)
```

- **Fungsi & tujuan:** Jumlah seluruh kejadian HSE.
- **Penjelasan fungsi DAX:** `COUNTROWS` menghitung jumlah baris tabel pada filter context
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[LTI Count]`, `[Recordable Incidents]`, `[Near Miss Count]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **489 insiden**
- **Penggunaan di dashboard:** KPI card halaman 5.
- **Format:** `#,0`

### LTI Count

```dax
LTI Count =
    CALCULATE([Total Incidents], dim_incident_type[is_lost_time] = 1)
```

- **Fungsi & tujuan:** Jumlah Lost Time Injury.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX)
- **Tabel & kolom:** `dim_incident_type[is_lost_time]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Incidents]`; dipakai oleh `[LTIFR]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **3 LTI**
- **Penggunaan di dashboard:** KPI card; pembilang LTIFR.
- **Format:** `#,0`

### Recordable Incidents

```dax
Recordable Incidents =
    CALCULATE([Total Incidents], dim_incident_type[is_recordable] = 1)
```

- **Fungsi & tujuan:** Jumlah insiden recordable (MTI + LTI).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX)
- **Tabel & kolom:** `dim_incident_type[is_recordable]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Incidents]`; dipakai oleh `[TRIFR]`. Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **35 insiden**
- **Penggunaan di dashboard:** Pembilang TRIFR.
- **Format:** `#,0`

### Near Miss Count

```dax
Near Miss Count =
    CALCULATE([Total Incidents], dim_incident_type[incident_type] = "Near Miss")
```

- **Fungsi & tujuan:** Jumlah near miss (indikator budaya pelaporan).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX)
- **Tabel & kolom:** `dim_incident_type[incident_type]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Incidents]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **305 kejadian**
- **Penggunaan di dashboard:** Rasio near miss : LTI sebagai leading indicator.
- **Format:** `#,0`

### Lost Days

```dax
Lost Days =
    SUM(fact_hse[lost_days])
```

- **Fungsi & tujuan:** Total hari kerja hilang akibat LTI.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_hse[lost_days]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **44 hari**
- **Penggunaan di dashboard:** Tabel tingkat keparahan.
- **Format:** `#,0`

### Manhours Worked

```dax
Manhours Worked =
    SUM(fact_hse_exposure[manhours_worked])
```

- **Fungsi & tujuan:** Total jam kerja (karyawan + kontraktor): penyebut frekuensi kecelakaan.
- **Penjelasan fungsi DAX:** `SUM` menjumlahkan seluruh nilai kolom pada filter context saat ini
- **Tabel & kolom:** `fact_hse_exposure[manhours_worked]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[LTIFR]`, `[TRIFR]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **9,433,296 jam**
- **Penggunaan di dashboard:** Pembagi LTIFR/TRIFR.
- **Format:** `#,0`

### LTIFR

```dax
LTIFR =
    DIVIDE([LTI Count] * 1000000, [Manhours Worked])
```

- **Fungsi & tujuan:** Lost Time Injury Frequency Rate = LTI per 1 juta jam kerja.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[LTI Count]`, `[Manhours Worked]`; dipakai oleh `[LTIFR Color]`. Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **0.32**
- **Penggunaan di dashboard:** KPI card halaman 1 & 5; tren bulanan/tahunan dengan garis target.
- **Format:** `0.00`

### TRIFR

```dax
TRIFR =
    DIVIDE([Recordable Incidents] * 1000000, [Manhours Worked])
```

- **Fungsi & tujuan:** Total Recordable Injury Frequency Rate per 1 juta jam kerja.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Recordable Incidents]`, `[Manhours Worked]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **3.71**
- **Penggunaan di dashboard:** Pendamping LTIFR.
- **Format:** `0.00`

### LTIFR Target

```dax
LTIFR Target =
    AVERAGE(fact_target[target_ltifr])
```

- **Fungsi & tujuan:** Target LTIFR perusahaan.
- **Penjelasan fungsi DAX:** `AVERAGE` rata-rata kolom; sel kosong diabaikan (bukan dihitung nol)
- **Tabel & kolom:** `fact_target[target_ltifr]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[LTIFR Color]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **0.50**
- **Penggunaan di dashboard:** Garis target tren LTIFR.
- **Format:** `0.00`

### Days Since Last LTI

```dax
Days Since Last LTI =
    VAR _end = MAX(dim_date[date])
    VAR _last = CALCULATE(MAX(fact_hse[transaction_date]), dim_incident_type[is_lost_time] = 1, FILTER(ALL(dim_date[date]), dim_date[date] <= _end))
    RETURN IF(ISBLANK(_last), BLANK(), DATEDIFF(_last, _end, DAY))
```

- **Fungsi & tujuan:** Hari sejak LTI terakhir sampai akhir periode terpilih (papan 'safe days').
- **Penjelasan fungsi DAX:** `ALL` menghapus seluruh filter pada tabel/kolom; `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DATEDIFF` selisih dua tanggal dalam satuan tertentu (DAY); `FILTER` menyaring baris tabel berdasarkan kondisi (iterator); `IF` percabangan kondisional; `ISBLANK` TRUE bila nilai kosong; `MAX` nilai terbesar
- **Tabel & kolom:** `dim_date[date]`, `dim_incident_type[is_lost_time]`, `fact_hse[transaction_date]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Akhir 2025 (31 Des 2025)): **59 hari**
- **Penggunaan di dashboard:** KPI card besar halaman 5.
- **Format:** `#,0`

---
## Coal Quality Analysis

### Quality Sample Count

```dax
Quality Sample Count =
    COUNTROWS(fact_coal_quality)
```

- **Fungsi & tujuan:** Jumlah sampel kualitas.
- **Penjelasan fungsi DAX:** `COUNTROWS` menghitung jumlah baris tabel pada filter context
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Off-Spec Sample %]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **1,096 sampel**
- **Penggunaan di dashboard:** Pembagi persentase off-spec.
- **Format:** `#,0`

### Average GCV (kcal/kg GAR)

```dax
Average GCV (kcal/kg GAR) =
    AVERAGE(fact_coal_quality[gcv_gar_kcal])
```

- **Fungsi & tujuan:** Rata-rata nilai kalori sampel.
- **Penjelasan fungsi DAX:** `AVERAGE` rata-rata kolom; sel kosong diabaikan (bukan dihitung nol)
- **Tabel & kolom:** `fact_coal_quality[gcv_gar_kcal]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **5,137 kcal/kg**
- **Penggunaan di dashboard:** Tren kalori per jenis batubara.
- **Format:** `#,0`

### Average Total Moisture (%)

```dax
Average Total Moisture (%) =
    AVERAGE(fact_coal_quality[total_moisture_pct])
```

- **Fungsi & tujuan:** Rata-rata total moisture.
- **Penjelasan fungsi DAX:** `AVERAGE` rata-rata kolom; sel kosong diabaikan (bukan dihitung nol)
- **Tabel & kolom:** `fact_coal_quality[total_moisture_pct]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **28.7%**
- **Penggunaan di dashboard:** Tren moisture (naik saat musim hujan).
- **Format:** `0.0`

### Average Ash (%)

```dax
Average Ash (%) =
    AVERAGE(fact_coal_quality[ash_pct])
```

- **Fungsi & tujuan:** Rata-rata kadar ash (sampel kosong diabaikan).
- **Penjelasan fungsi DAX:** `AVERAGE` rata-rata kolom; sel kosong diabaikan (bukan dihitung nol)
- **Tabel & kolom:** `fact_coal_quality[ash_pct]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **5.84%**
- **Penggunaan di dashboard:** Tabel kualitas per jenis.
- **Format:** `0.00`

### Average Sulphur (%)

```dax
Average Sulphur (%) =
    AVERAGE(fact_coal_quality[sulphur_pct])
```

- **Fungsi & tujuan:** Rata-rata kadar sulphur (sampel kosong diabaikan).
- **Penjelasan fungsi DAX:** `AVERAGE` rata-rata kolom; sel kosong diabaikan (bukan dihitung nol)
- **Tabel & kolom:** `fact_coal_quality[sulphur_pct]`
- **Hubungan dengan measure lain:** measure dasar (level 0); tidak dipakai measure lain (measure akhir). Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **0.50%**
- **Penggunaan di dashboard:** Tabel kualitas per jenis.
- **Format:** `0.00`

### Off-Spec Sample %

```dax
Off-Spec Sample % =
    VAR _off = COUNTROWS(FILTER(fact_coal_quality,
        fact_coal_quality[total_moisture_pct] > RELATED(dim_coal_type[tm_max_pct])
        || fact_coal_quality[ash_pct] > RELATED(dim_coal_type[ash_max_pct])
        || fact_coal_quality[sulphur_pct] > RELATED(dim_coal_type[sulphur_max_pct])))
    RETURN DIVIDE(_off, [Quality Sample Count])
```

- **Fungsi & tujuan:** Persentase sampel yang melampaui batas spesifikasi (moisture/ash/sulphur) jenis batubaranya; risiko klaim/penalti pembeli.
- **Penjelasan fungsi DAX:** `COUNTROWS` menghitung jumlah baris tabel pada filter context; `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `FILTER` menyaring baris tabel berdasarkan kondisi (iterator); `RELATED` mengambil nilai kolom dari sisi 'one' relationship (dimensi) pada baris fakta
- **Tabel & kolom:** `dim_coal_type[ash_max_pct]`, `dim_coal_type[sulphur_max_pct]`, `dim_coal_type[tm_max_pct]`, `fact_coal_quality[ash_pct]`, `fact_coal_quality[sulphur_pct]`, `fact_coal_quality[total_moisture_pct]`
- **Hubungan dengan measure lain:** bergantung pada `[Quality Sample Count]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **7.0%**
- **Penggunaan di dashboard:** KPI card + conditional formatting halaman 5.
- **Format:** `0.0%`

---
## Time Intelligence (YTD, MoM, YoY, Running Total)

### Coal Production YTD (ton)

```dax
Coal Production YTD (ton) =
    TOTALYTD([Total Coal Production (ton)], dim_date[date])
```

- **Fungsi & tujuan:** Produksi akumulasi dari 1 Januari sampai akhir periode terpilih.
- **Penjelasan fungsi DAX:** `TOTALYTD` nilai akumulasi dari awal tahun sampai tanggal terakhir pada konteks
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **11,237,244 ton**
- **Penggunaan di dashboard:** KPI card 'YTD'; area chart akumulasi.
- **Format:** `#,0`

### Coal Production PM (ton)

```dax
Coal Production PM (ton) =
    CALCULATE([Total Coal Production (ton)], DATEADD(dim_date[date], -1, MONTH))
```

- **Fungsi & tujuan:** Produksi pada periode yang sama bulan sebelumnya (prior month).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DATEADD` menggeser himpunan tanggal sejauh N interval (mis. -1 MONTH)
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`; dipakai oleh `[Coal Production MoM %]`. Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **1,189,301 ton**
- **Penggunaan di dashboard:** Pembanding pada KPI card.
- **Format:** `#,0`

### Coal Production MoM %

```dax
Coal Production MoM % =
    DIVIDE([Total Coal Production (ton)] - [Coal Production PM (ton)], [Coal Production PM (ton)])
```

- **Fungsi & tujuan:** Pertumbuhan produksi dibanding bulan lalu.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`, `[Coal Production PM (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **-5.1%**
- **Penggunaan di dashboard:** Indikator panah naik/turun pada KPI card.
- **Format:** `+0.0%;-0.0%`

### Coal Production PY (ton)

```dax
Coal Production PY (ton) =
    CALCULATE([Total Coal Production (ton)], SAMEPERIODLASTYEAR(dim_date[date]))
```

- **Fungsi & tujuan:** Produksi pada periode yang sama tahun lalu.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `SAMEPERIODLASTYEAR` himpunan tanggal yang sama setahun sebelumnya
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`; dipakai oleh `[Coal Production YoY %]`. Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **1,119,926 ton**
- **Penggunaan di dashboard:** Garis pembanding tahun lalu pada tren bulanan.
- **Format:** `#,0`

### Coal Production YoY %

```dax
Coal Production YoY % =
    DIVIDE([Total Coal Production (ton)] - [Coal Production PY (ton)], [Coal Production PY (ton)])
```

- **Fungsi & tujuan:** Pertumbuhan produksi dibanding periode sama tahun lalu.
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`, `[Coal Production PY (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **+0.7%**
- **Penggunaan di dashboard:** KPI card halaman 1.
- **Format:** `+0.0%;-0.0%`

### Revenue YTD (USD)

```dax
Revenue YTD (USD) =
    TOTALYTD([Total Revenue (USD)], dim_date[date])
```

- **Fungsi & tujuan:** Pendapatan akumulasi tahun berjalan.
- **Penjelasan fungsi DAX:** `TOTALYTD` nilai akumulasi dari awal tahun sampai tanggal terakhir pada konteks
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **$734,593,341**
- **Penggunaan di dashboard:** KPI card halaman 1.
- **Format:** `$#,0`

### Revenue MoM %

```dax
Revenue MoM % =
    VAR _pm = CALCULATE([Total Revenue (USD)], DATEADD(dim_date[date], -1, MONTH))
    RETURN DIVIDE([Total Revenue (USD)] - _pm, _pm)
```

- **Fungsi & tujuan:** Pertumbuhan revenue dibanding bulan lalu.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DATEADD` menggeser himpunan tanggal sejauh N interval (mis. -1 MONTH); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **+6.1%**
- **Penggunaan di dashboard:** KPI card halaman 1/3.
- **Format:** `+0.0%;-0.0%`

### Revenue YoY %

```dax
Revenue YoY % =
    VAR _py = CALCULATE([Total Revenue (USD)], SAMEPERIODLASTYEAR(dim_date[date]))
    RETURN DIVIDE([Total Revenue (USD)] - _py, _py)
```

- **Fungsi & tujuan:** Pertumbuhan revenue dibanding periode sama tahun lalu.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `SAMEPERIODLASTYEAR` himpunan tanggal yang sama setahun sebelumnya
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **+19.4%**
- **Penggunaan di dashboard:** KPI card halaman 1/3.
- **Format:** `+0.0%;-0.0%`

### Operational Cost YTD (USD)

```dax
Operational Cost YTD (USD) =
    TOTALYTD([Total Operational Cost (USD)], dim_date[date])
```

- **Fungsi & tujuan:** Biaya akumulasi tahun berjalan.
- **Penjelasan fungsi DAX:** `TOTALYTD` nilai akumulasi dari awal tahun sampai tanggal terakhir pada konteks
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **$460,339,514**
- **Penggunaan di dashboard:** KPI card halaman 4.
- **Format:** `$#,0`

### Operational Cost MoM %

```dax
Operational Cost MoM % =
    VAR _pm = CALCULATE([Total Operational Cost (USD)], DATEADD(dim_date[date], -1, MONTH))
    RETURN DIVIDE([Total Operational Cost (USD)] - _pm, _pm)
```

- **Fungsi & tujuan:** Perubahan biaya dibanding bulan lalu.
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DATEADD` menggeser himpunan tanggal sejauh N interval (mis. -1 MONTH); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **+1.7%**
- **Penggunaan di dashboard:** KPI card halaman 4.
- **Format:** `+0.0%;-0.0%`

### Operational Cost YoY %

```dax
Operational Cost YoY % =
    VAR _py = CALCULATE([Total Operational Cost (USD)], SAMEPERIODLASTYEAR(dim_date[date]))
    RETURN DIVIDE([Total Operational Cost (USD)] - _py, _py)
```

- **Fungsi & tujuan:** Perubahan biaya dibanding periode sama tahun lalu (efek inflasi 3%/tahun + volume).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `SAMEPERIODLASTYEAR` himpunan tanggal yang sama setahun sebelumnya
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Operational Cost (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Oktober 2026 (konteks bulan terpilih)): **+6.9%**
- **Penggunaan di dashboard:** KPI card halaman 4.
- **Format:** `+0.0%;-0.0%`

### Cost per Ton YoY %

```dax
Cost per Ton YoY % =
    VAR _py = CALCULATE([Cost per Ton (USD/ton)], SAMEPERIODLASTYEAR(dim_date[date]))
    RETURN DIVIDE([Cost per Ton (USD/ton)] - _py, _py)
```

- **Fungsi & tujuan:** Perubahan biaya per ton dibanding periode sama tahun lalu (indikator inflasi biaya per unit).
- **Penjelasan fungsi DAX:** `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong; `SAMEPERIODLASTYEAR` himpunan tanggal yang sama setahun sebelumnya
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Cost per Ton (USD/ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 vs 2024): **+1.6%**
- **Penggunaan di dashboard:** Delta pada KPI card Cost per Ton (halaman 1 & 4).
- **Format:** `+0.0%;-0.0%`

### Cumulative Production (ton)

```dax
Cumulative Production (ton) =
    CALCULATE([Total Coal Production (ton)], FILTER(ALLSELECTED(dim_date[date]), dim_date[date] <= MAX(dim_date[date])))
```

- **Fungsi & tujuan:** Running total produksi dari awal periode terpilih sampai tanggal berjalan.
- **Penjelasan fungsi DAX:** `ALLSELECTED` menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'; `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `FILTER` menyaring baris tabel berdasarkan kondisi (iterator); `MAX` nilai terbesar
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025, nilai pada 31 Des 2025 (sama dengan total tahun)): **13,234,151 ton**
- **Penggunaan di dashboard:** Line chart kumulatif vs target (kurva-S).
- **Format:** `#,0`

### Cumulative Revenue (USD)

```dax
Cumulative Revenue (USD) =
    CALCULATE([Total Revenue (USD)], FILTER(ALLSELECTED(dim_date[date]), dim_date[date] <= MAX(dim_date[date])))
```

- **Fungsi & tujuan:** Running total pendapatan dari awal periode terpilih.
- **Penjelasan fungsi DAX:** `ALLSELECTED` menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'; `CALCULATE` menghitung ekspresi dengan MENGUBAH filter context (inti DAX); `FILTER` menyaring baris tabel berdasarkan kondisi (iterator); `MAX` nilai terbesar
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025, nilai pada 31 Des 2025 (sama dengan total tahun)): **$807,288,439**
- **Penggunaan di dashboard:** Line chart kumulatif.
- **Format:** `$#,0`

---
## Ranking

### Area Production Rank

```dax
Area Production Rank =
    RANKX(ALLSELECTED(dim_mining_area[area_name]), [Total Coal Production (ton)], , DESC, DENSE)
```

- **Fungsi & tujuan:** Peringkat area berdasarkan produksi (1 = tertinggi).
- **Penjelasan fungsi DAX:** `ALLSELECTED` menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'; `RANKX` peringkat nilai ekspresi terhadap himpunan baris (DENSE = tanpa lompatan nomor)
- **Tabel & kolom:** `dim_mining_area[area_name]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Coal Production (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **Area Utara = peringkat 1**
- **Penggunaan di dashboard:** Kolom peringkat pada tabel area (halaman 2).
- **Format:** `0`

### Pit Productivity Rank

```dax
Pit Productivity Rank =
    RANKX(ALLSELECTED(dim_pit[pit_name]), [Mining Productivity (ton/hr)], , DESC, DENSE)
```

- **Fungsi & tujuan:** Peringkat pit berdasarkan produktivitas penambangan (ton/jam).
- **Penjelasan fungsi DAX:** `ALLSELECTED` menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'; `RANKX` peringkat nilai ekspresi terhadap himpunan baris (DENSE = tanpa lompatan nomor)
- **Tabel & kolom:** `dim_pit[pit_name]`
- **Hubungan dengan measure lain:** bergantung pada `[Mining Productivity (ton/hr)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **Pit Alpha = peringkat 1**
- **Penggunaan di dashboard:** Bar chart terurut pit (halaman 2).
- **Format:** `0`

### Customer Revenue Rank

```dax
Customer Revenue Rank =
    RANKX(ALLSELECTED(dim_customer[customer_name]), [Total Revenue (USD)], , DESC, DENSE)
```

- **Fungsi & tujuan:** Peringkat pelanggan berdasarkan revenue.
- **Penjelasan fungsi DAX:** `ALLSELECTED` menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'; `RANKX` peringkat nilai ekspresi terhadap himpunan baris (DENSE = tanpa lompatan nomor)
- **Tabel & kolom:** `dim_customer[customer_name]`
- **Hubungan dengan measure lain:** bergantung pada `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **Huadong Power Fuel Co. = peringkat 1**
- **Penggunaan di dashboard:** Tabel Sales Performance Ranking (halaman 3).
- **Format:** `0`

### Equipment Availability Rank (worst = 1)

```dax
Equipment Availability Rank (worst = 1) =
    RANKX(ALLSELECTED(dim_equipment[equipment_code]), [Physical Availability %], , ASC, DENSE)
```

- **Fungsi & tujuan:** Peringkat alat dari availability TERENDAH (1 = paling bermasalah).
- **Penjelasan fungsi DAX:** `ALLSELECTED` menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'; `RANKX` peringkat nilai ekspresi terhadap himpunan baris (DENSE = tanpa lompatan nomor)
- **Tabel & kolom:** `dim_equipment[equipment_code]`
- **Hubungan dengan measure lain:** bergantung pada `[Physical Availability %]`; tidak dipakai measure lain (measure akhir). Level dependensi: 3.
- **Contoh hasil** (Tahun 2025 (semua area)): **EX-018 = peringkat 1 (terburuk)**
- **Penggunaan di dashboard:** Tabel 'alat perlu perhatian' (halaman 5).
- **Format:** `0`

---
## Variance Analysis

### Revenue Variance vs Target (USD)

```dax
Revenue Variance vs Target (USD) =
    IF(ISBLANK([Revenue Target (USD)]), BLANK(), [Total Revenue (USD)] - [Revenue Target (USD)])
```

- **Fungsi & tujuan:** Selisih revenue aktual terhadap target.
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISBLANK` TRUE bila nilai kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Revenue Target (USD)]`, `[Total Revenue (USD)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **-19,893,618 USD**
- **Penggunaan di dashboard:** Waterfall variance (halaman 3).
- **Format:** `$#,0;-$#,0`

### Revenue Volume Effect (USD)

```dax
Revenue Volume Effect (USD) =
    IF(ISBLANK([Sales Target (ton)]), BLANK(), ([Total Sales Volume (ton)] - [Sales Target (ton)]) * [Target ASP (USD/ton)])
```

- **Fungsi & tujuan:** Bagian variance revenue yang disebabkan selisih VOLUME (pada harga target).
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISBLANK` TRUE bila nilai kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Sales Target (ton)]`, `[Total Sales Volume (ton)]`, `[Target ASP (USD/ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **-1,808,186 USD**
- **Penggunaan di dashboard:** Waterfall: pecah variance menjadi volume vs harga.
- **Format:** `$#,0;-$#,0`

### Revenue Price Effect (USD)

```dax
Revenue Price Effect (USD) =
    IF(ISBLANK([Target ASP (USD/ton)]), BLANK(), ([Average Selling Price (USD/ton)] - [Target ASP (USD/ton)]) * [Total Sales Volume (ton)])
```

- **Fungsi & tujuan:** Bagian variance revenue yang disebabkan selisih HARGA (pada volume aktual). Volume Effect + Price Effect = Revenue Variance.
- **Penjelasan fungsi DAX:** `BLANK` mengembalikan nilai kosong (visual menyembunyikannya); `IF` percabangan kondisional; `ISBLANK` TRUE bila nilai kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Target ASP (USD/ton)]`, `[Average Selling Price (USD/ton)]`, `[Total Sales Volume (ton)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **-18,085,432 USD**
- **Penggunaan di dashboard:** Waterfall variance.
- **Format:** `$#,0;-$#,0`

### Cost Variance %

```dax
Cost Variance % =
    DIVIDE([Budget Variance (USD)], [Budget Cost (USD)])
```

- **Fungsi & tujuan:** Penyimpangan biaya terhadap budget dalam persen (positif = overrun).
- **Penjelasan fungsi DAX:** `DIVIDE` pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Budget Variance (USD)]`, `[Budget Cost (USD)]`; dipakai oleh `[Cost Variance Color]`. Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **+0.4%**
- **Penggunaan di dashboard:** Conditional formatting tabel kategori biaya.
- **Format:** `+0.0%;-0.0%`

---
## Dashboard Formatting (Dynamic Titles & Conditional Colors)

### Report Period Label

```dax
Report Period Label =
    VAR _from = MIN(dim_date[date])
    VAR _to = MAX(dim_date[date])
    RETURN FORMAT(_from, "d MMM yyyy") & " - " & FORMAT(_to, "d MMM yyyy")
```

- **Fungsi & tujuan:** Teks periode yang sedang dipilih (untuk subjudul dinamis). Pada contoh: seluruh tahun 2025.
- **Penjelasan fungsi DAX:** `FORMAT` mengubah nilai menjadi teks dengan format tertentu (mis. tanggal "d MMM yyyy"); `MAX` nilai terbesar; `MIN` nilai terkecil
- **Tabel & kolom:** `dim_date[date]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Executive Page Title]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **1 Jan 2025 - 31 Dec 2025**
- **Penggunaan di dashboard:** Subjudul setiap halaman (Title > fx).
- **Format:** `@`

### Area Selection Label

```dax
Area Selection Label =
    SELECTEDVALUE(dim_mining_area[area_name], "Semua Area")
```

- **Fungsi & tujuan:** Nama area bila tepat satu dipilih; selain itu 'Semua Area'.
- **Penjelasan fungsi DAX:** `SELECTEDVALUE` mengembalikan nilai bila kolom hanya punya satu nilai terpilih, jika tidak mengembalikan nilai alternatif
- **Tabel & kolom:** `dim_mining_area[area_name]`
- **Hubungan dengan measure lain:** measure dasar (level 0); dipakai oleh `[Executive Page Title]`. Level dependensi: 0.
- **Contoh hasil** (Tahun 2025 (semua area)): **Semua Area**
- **Penggunaan di dashboard:** Bagian judul dinamis.
- **Format:** `@`

### Executive Page Title

```dax
Executive Page Title =
    "Executive Summary | " & [Area Selection Label] & " | " & [Report Period Label]
```

- **Fungsi & tujuan:** Judul halaman 1 yang berubah mengikuti slicer area dan periode.
- **Penjelasan fungsi DAX:** referensi measure saja (tanpa fungsi tambahan).
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Area Selection Label]`, `[Report Period Label]`; tidak dipakai measure lain (measure akhir). Level dependensi: 1.
- **Contoh hasil** (Tahun 2025 (semua area)): **Executive Summary | Semua Area | 1 Jan 2025 - 31 Dec 2025**
- **Penggunaan di dashboard:** Judul visual teks halaman 1 (Title > fx).
- **Format:** `@`

### Production Achievement Color

```dax
Production Achievement Color =
    SWITCH(TRUE(), ISBLANK([Production Achievement %]), "#9E9E9E", [Production Achievement %] >= 1, "#2E7D32", [Production Achievement %] >= 0.95, "#F9A825", "#C62828")
```

- **Fungsi & tujuan:** Kode warna hex: hijau >= 100%, kuning 95-100%, merah < 95%, abu-abu bila tidak ada target.
- **Penjelasan fungsi DAX:** `ISBLANK` TRUE bila nilai kosong; `SWITCH` percabangan banyak kondisi (SWITCH(TRUE(), ...) = IF bertingkat); `TRUE` nilai logika benar (dipakai pada pola SWITCH(TRUE(), ...))
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Production Achievement %]`; tidak dipakai measure lain (measure akhir). Level dependensi: 2.
- **Contoh hasil** (Tahun 2025 (semua area)): **#F9A825**
- **Penggunaan di dashboard:** Conditional formatting > Format by: Field value pada KPI card pencapaian.
- **Format:** `@`

### Cost Variance Color

```dax
Cost Variance Color =
    SWITCH(TRUE(), ISBLANK([Cost Variance %]), "#9E9E9E", [Cost Variance %] > 0.02, "#C62828", [Cost Variance %] > 0, "#F9A825", "#2E7D32")
```

- **Fungsi & tujuan:** Warna variance biaya: merah bila overrun > 2%, kuning 0-2%, hijau bila hemat.
- **Penjelasan fungsi DAX:** `ISBLANK` TRUE bila nilai kosong; `SWITCH` percabangan banyak kondisi (SWITCH(TRUE(), ...) = IF bertingkat); `TRUE` nilai logika benar (dipakai pada pola SWITCH(TRUE(), ...))
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Cost Variance %]`; tidak dipakai measure lain (measure akhir). Level dependensi: 3.
- **Contoh hasil** (Tahun 2025 (semua area)): **#F9A825**
- **Penggunaan di dashboard:** Conditional formatting kartu/tabel Budget vs Actual (halaman 4).
- **Format:** `@`

### Availability Color

```dax
Availability Color =
    SWITCH(TRUE(), ISBLANK([Availability Gap vs Target (pp)]), "#9E9E9E", [Availability Gap vs Target (pp)] >= 0, "#2E7D32", [Availability Gap vs Target (pp)] >= -3, "#F9A825", "#C62828")
```

- **Fungsi & tujuan:** Warna availability vs target: hijau >= target, kuning s/d 3 pp di bawah, merah selebihnya.
- **Penjelasan fungsi DAX:** `ISBLANK` TRUE bila nilai kosong; `SWITCH` percabangan banyak kondisi (SWITCH(TRUE(), ...) = IF bertingkat); `TRUE` nilai logika benar (dipakai pada pola SWITCH(TRUE(), ...))
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[Availability Gap vs Target (pp)]`; tidak dipakai measure lain (measure akhir). Level dependensi: 4.
- **Contoh hasil** (Tahun 2025 (semua area)): **#2E7D32**
- **Penggunaan di dashboard:** Conditional formatting KPI availability (halaman 5).
- **Format:** `@`

### LTIFR Color

```dax
LTIFR Color =
    SWITCH(TRUE(), ISBLANK([LTIFR]), "#9E9E9E", [LTIFR] <= [LTIFR Target], "#2E7D32", [LTIFR] <= [LTIFR Target] * 1.5, "#F9A825", "#C62828")
```

- **Fungsi & tujuan:** Warna LTIFR: hijau <= target, kuning s/d 150% target, merah selebihnya.
- **Penjelasan fungsi DAX:** `ISBLANK` TRUE bila nilai kosong; `SWITCH` percabangan banyak kondisi (SWITCH(TRUE(), ...) = IF bertingkat); `TRUE` nilai logika benar (dipakai pada pola SWITCH(TRUE(), ...))
- **Tabel & kolom:** tidak langsung (hanya lewat measure lain)
- **Hubungan dengan measure lain:** bergantung pada `[LTIFR]`, `[LTIFR Target]`; tidak dipakai measure lain (measure akhir). Level dependensi: 3.
- **Contoh hasil** (Tahun 2025 (semua area)): **#2E7D32**
- **Penggunaan di dashboard:** Conditional formatting KPI LTIFR (halaman 5).
- **Format:** `@`
