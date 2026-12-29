"""dax_library.py - Pustaka DAX measure (sumber tunggal) + cara menghitung NILAI REFERENSI dari PostgreSQL.

Setiap measure: (kategori, nama, dax, format_pbi, format_py, tujuan, penggunaan_visual, ref [, konteks])
  ref = string SQL skalar  ATAU  fungsi (v, q) -> nilai ; v[nama measure] = nilai measure lain, q(sql) = skalar SQL.
Konteks default contoh hasil = Tahun 2025, seluruh area/pit/pelanggan.
Tabel : dim_* / fact_* (schema dwh)  |  Tabel kalender: dim_date (kolom [date] ditandai Date Table).
"""

FY = "Tahun 2025 (semua area)"
OKT = "Oktober 2026 (konteks bulan terpilih)"
D = "JOIN dwh.dim_date d USING (date_key)"


def fy(tbl, expr, joins="", where=""):
    return f"SELECT {expr} FROM dwh.{tbl} {joins} {D} WHERE d.year = 2025 {where}"


def mon(tbl, expr, ym, joins=""):
    return f"SELECT {expr} FROM dwh.{tbl} {joins} {D} WHERE d.year_month = '{ym}'"


def ytd(tbl, expr, year, m, joins=""):
    return f"SELECT {expr} FROM dwh.{tbl} {joins} {D} WHERE d.year = {year} AND d.month_no <= {m}"


CAT_PROD, CAT_ACH, CAT_SALES, CAT_REV = "Total Production", "Production Achievement & Target vs Actual", "Sales Performance", "Revenue Analysis"
CAT_COST, CAT_PROFIT, CAT_INV, CAT_EQ = "Cost Analysis", "Profitability Analysis", "Inventory Analysis", "Equipment Productivity"
CAT_FUEL, CAT_MAINT, CAT_EMP, CAT_HSE = "Fuel Consumption", "Maintenance Performance", "Employee Productivity", "HSE Performance"
CAT_QUAL, CAT_TIME, CAT_RANK, CAT_VAR = "Coal Quality Analysis", "Time Intelligence (YTD, MoM, YoY, Running Total)", "Ranking", "Variance Analysis"
CAT_FMT = "Dashboard Formatting (Dynamic Titles & Conditional Colors)"
CATEGORIES = [CAT_PROD, CAT_ACH, CAT_SALES, CAT_REV, CAT_COST, CAT_PROFIT, CAT_INV, CAT_EQ, CAT_FUEL, CAT_MAINT,
              CAT_EMP, CAT_HSE, CAT_QUAL, CAT_TIME, CAT_RANK, CAT_VAR, CAT_FMT]

COST = lambda cat: fy("fact_cost", "sum(actual_cost_usd)", "JOIN dwh.dim_cost_category k USING (cost_category_key)", f"AND k.cost_category = '{cat}'")
G_PIT = "IF(ISFILTERED(dim_pit) || ISFILTERED(dim_shift), BLANK(), {})"
G_SALES = "IF(ISFILTERED(dim_customer) || ISFILTERED(dim_coal_type) || ISFILTERED(dim_destination) || ISFILTERED(dim_stockpile), BLANK(), {})"

MEASURES = [
    # ================================================================ TOTAL PRODUCTION
    (CAT_PROD, "Total Coal Production (ton)", "SUM(fact_production[coal_ton])", "#,0", "{:,.0f} ton",
     "Total batubara terangkut ke stockpile. Measure dasar seluruh analisis produksi.",
     "KPI card halaman 1 & 2; sumbu Y grafik tren produksi harian/bulanan.", fy("fact_production", "sum(coal_ton)")),
    (CAT_PROD, "Total Overburden (BCM)", "SUM(fact_production[overburden_bcm])", "#,0", "{:,.0f} BCM",
     "Total volume overburden yang dikupas; dasar stripping ratio.", "KPI card halaman 2; kolom pada tabel pit.", fy("fact_production", "sum(overburden_bcm)")),
    (CAT_PROD, "Stripping Ratio (BCM/ton)", "DIVIDE([Total Overburden (BCM)], [Total Coal Production (ton)])", "0.00", "{:.2f}",
     "BCM overburden yang harus dikupas untuk 1 ton batubara. Indikator beban kerja/biaya penambangan.",
     "Bar chart per pit; line chart tren bulanan; conditional formatting terhadap rencana (dim_pit[strip_ratio_plan]).",
     lambda v, q: v["Total Overburden (BCM)"] / v["Total Coal Production (ton)"]),
    (CAT_PROD, "Mining Hours", "SUM(fact_production[working_hours])", "#,0", "{:,.0f} jam",
     "Jam operasi excavator + dump truck pada kegiatan produksi.", "Pembagi produktivitas penambangan.", fy("fact_production", "sum(working_hours)")),
    (CAT_PROD, "Mining Productivity (ton/hr)", "DIVIDE([Total Coal Production (ton)], [Mining Hours])", "#,0.0", "{:,.1f} ton/jam",
     "Ton batubara per jam operasi alat. Membandingkan efisiensi antar pit/shift.", "Bar chart per pit dan shift (halaman 2).",
     lambda v, q: v["Total Coal Production (ton)"] / v["Mining Hours"]),
    (CAT_PROD, "Average Daily Production (ton)", "DIVIDE([Total Coal Production (ton)], DISTINCTCOUNT(fact_production[date_key]))", "#,0", "{:,.0f} ton/hari",
     "Rata-rata produksi per hari kalender pada periode terpilih.", "KPI card pendamping; garis acuan pada tren harian.",
     fy("fact_production", "sum(coal_ton) / count(distinct date_key)")),

    # ================================================================ ACHIEVEMENT & TARGET VS ACTUAL
    (CAT_ACH, "Production Target (ton)", "IF(ISFILTERED(dim_pit) || ISFILTERED(dim_shift), BLANK(), SUM(fact_target[target_coal_ton]))", "#,0", "{:,.0f} ton",
     "Target produksi bulanan per area. Dikosongkan bila pit/shift difilter karena target hanya tersedia per area-bulan.",
     "Garis target pada tren bulanan; pembanding KPI produksi.", fy("fact_target", "sum(target_coal_ton)")),
    (CAT_ACH, "Production Achievement %", "DIVIDE([Total Coal Production (ton)], [Production Target (ton)])", "0.0%", "{:.1%}",
     "Persentase pencapaian produksi terhadap target.", "KPI card dengan conditional formatting (hijau >= 100%, kuning 95-100%, merah < 95%); gauge.",
     lambda v, q: v["Total Coal Production (ton)"] / v["Production Target (ton)"]),
    (CAT_ACH, "Production Variance (ton)", "IF(ISBLANK([Production Target (ton)]), BLANK(), [Total Coal Production (ton)] - [Production Target (ton)])", "#,0;-#,0", "{:+,.0f} ton",
     "Selisih produksi aktual terhadap target (positif = melampaui target).", "Waterfall/bar variance per bulan atau area.",
     lambda v, q: v["Total Coal Production (ton)"] - v["Production Target (ton)"]),
    (CAT_ACH, "Overburden Target (BCM)", "IF(ISFILTERED(dim_pit) || ISFILTERED(dim_shift), BLANK(), SUM(fact_target[target_overburden_bcm]))", "#,0", "{:,.0f} BCM",
     "Target pengupasan overburden bulanan per area.", "Pembanding overburden aktual (halaman 2).", fy("fact_target", "sum(target_overburden_bcm)")),
    (CAT_ACH, "Overburden Achievement %", "DIVIDE([Total Overburden (BCM)], [Overburden Target (BCM)])", "0.0%", "{:.1%}",
     "Pencapaian pengupasan overburden terhadap target.", "KPI card halaman 2.", lambda v, q: v["Total Overburden (BCM)"] / v["Overburden Target (BCM)"]),
    (CAT_ACH, "Sales Target (ton)", G_SALES.format("SUM(fact_target[target_sales_ton])"), "#,0", "{:,.0f} ton",
     "Target volume penjualan bulanan per area. Dikosongkan bila difilter per pelanggan/jenis/tujuan/stockpile (target hanya per area-bulan).",
     "Pembanding volume penjualan (halaman 3).", fy("fact_target", "sum(target_sales_ton)")),
    (CAT_ACH, "Sales Achievement %", "DIVIDE([Total Sales Volume (ton)], [Sales Target (ton)])", "0.0%", "{:.1%}",
     "Pencapaian volume penjualan terhadap target.", "KPI card halaman 1 & 3.", lambda v, q: v["Total Sales Volume (ton)"] / v["Sales Target (ton)"]),
    (CAT_ACH, "Revenue Target (USD)", G_SALES.format("SUM(fact_target[target_revenue_usd])"), "$#,0", "${:,.0f}",
     "Target pendapatan bulanan per area.", "Pembanding revenue (halaman 3).", fy("fact_target", "sum(target_revenue_usd)")),
    (CAT_ACH, "Revenue Achievement %", "DIVIDE([Total Revenue (USD)], [Revenue Target (USD)])", "0.0%", "{:.1%}",
     "Pencapaian pendapatan terhadap target.", "KPI card halaman 1 & 3.", lambda v, q: v["Total Revenue (USD)"] / v["Revenue Target (USD)"]),
    (CAT_ACH, "Target ASP (USD/ton)", "DIVIDE([Revenue Target (USD)], [Sales Target (ton)])", "$#,0.00", "${:,.2f}",
     "Harga jual yang tersirat dari target revenue dan volume. Dipakai memisahkan efek harga vs volume.", "Pembanding ASP; input analisis variance.",
     lambda v, q: v["Revenue Target (USD)"] / v["Sales Target (ton)"]),

    # ================================================================ SALES
    (CAT_SALES, "Total Sales Volume (ton)", "SUM(fact_sales[volume_ton])", "#,0", "{:,.0f} ton",
     "Total volume batubara terjual (shipment).", "KPI card halaman 1 & 3; tren volume bulanan.", fy("fact_sales", "sum(volume_ton)")),
    (CAT_SALES, "Shipment Count", "DISTINCTCOUNT(fact_sales[shipment_no])", "#,0", "{:,.0f} shipment",
     "Jumlah pengiriman unik (kebal terhadap baris ganda).", "KPI card; pembagi ukuran rata-rata shipment.", fy("fact_sales", "count(distinct shipment_no)")),
    (CAT_SALES, "Average Shipment Size (ton)", "DIVIDE([Total Sales Volume (ton)], [Shipment Count])", "#,0", "{:,.0f} ton",
     "Rata-rata tonase per pengiriman; indikator efisiensi logistik pengapalan.", "Kolom pada tabel pelanggan/tujuan.",
     lambda v, q: v["Total Sales Volume (ton)"] / v["Shipment Count"]),
    (CAT_SALES, "DMO Volume Share %", 'DIVIDE(CALCULATE([Total Sales Volume (ton)], dim_customer[market] = "Domestic (DMO)"), [Total Sales Volume (ton)])', "0.0%", "{:.1%}",
     "Porsi volume penjualan domestik (kewajiban DMO) terhadap total.", "Donut chart Domestic vs Export (halaman 3).",
     fy("fact_sales", "sum(volume_ton) FILTER (WHERE c.market = 'Domestic (DMO)') / sum(volume_ton)", "JOIN dwh.dim_customer c USING (customer_key)")),

    # ================================================================ REVENUE
    (CAT_REV, "Total Revenue (USD)", "SUM(fact_sales[revenue_usd])", "$#,0", "${:,.0f}",
     "Total pendapatan penjualan batubara (USD).", "KPI card halaman 1 & 3; tren bulanan.", fy("fact_sales", "sum(revenue_usd)")),
    (CAT_REV, "Average Selling Price (USD/ton)", "DIVIDE([Total Revenue (USD)], [Total Sales Volume (ton)])", "$#,0.00", "${:,.2f}",
     "ASP = revenue / volume (rata-rata tertimbang volume; BUKAN rata-rata kolom harga).", "KPI card; tren ASP; kolom tabel per jenis batubara.",
     lambda v, q: v["Total Revenue (USD)"] / v["Total Sales Volume (ton)"]),
    (CAT_REV, "Export Revenue Share %", 'DIVIDE(CALCULATE([Total Revenue (USD)], dim_customer[market] = "Export"), [Total Revenue (USD)])', "0.0%", "{:.1%}",
     "Porsi pendapatan dari pasar ekspor.", "Donut chart / card halaman 3.",
     fy("fact_sales", "sum(revenue_usd) FILTER (WHERE c.market = 'Export') / sum(revenue_usd)", "JOIN dwh.dim_customer c USING (customer_key)")),
    (CAT_REV, "Customer Contribution %", "DIVIDE([Total Revenue (USD)], CALCULATE([Total Revenue (USD)], ALLSELECTED(dim_customer)))", "0.0%", "{:.1%}",
     "Kontribusi revenue tiap pelanggan terhadap total pelanggan yang sedang dipilih (ALLSELECTED menghormati slicer).",
     "Kolom % pada tabel/bar chart pelanggan (halaman 3).",
     "SELECT max(r) / sum(r) FROM (SELECT sum(revenue_usd) r FROM dwh.fact_sales JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY customer_key) t",
     "Tahun 2025, pelanggan terbesar"),

    # ================================================================ COST
    (CAT_COST, "Total Operational Cost (USD)", "SUM(fact_cost[actual_cost_usd])", "$#,0", "${:,.0f}",
     "Total biaya operasional aktual seluruh kategori.", "KPI card halaman 1 & 4.", fy("fact_cost", "sum(actual_cost_usd)")),
    (CAT_COST, "Budget Cost (USD)", "SUM(fact_cost[budget_cost_usd])", "$#,0", "${:,.0f}",
     "Total anggaran biaya.", "Pembanding Actual vs Budget (halaman 4).", fy("fact_cost", "sum(budget_cost_usd)")),
    (CAT_COST, "Budget Variance (USD)", "[Total Operational Cost (USD)] - [Budget Cost (USD)]", "$#,0;-$#,0", "{:+,.0f} USD",
     "Aktual dikurangi budget. Positif = boros (overrun), negatif = hemat.", "Bar variance per kategori; conditional formatting merah bila positif.",
     lambda v, q: v["Total Operational Cost (USD)"] - v["Budget Cost (USD)"]),
    (CAT_COST, "Budget Utilization %", "DIVIDE([Total Operational Cost (USD)], [Budget Cost (USD)])", "0.0%", "{:.1%}",
     "Persentase biaya aktual terhadap budget (> 100% = melampaui anggaran).", "Gauge / KPI card halaman 4.",
     lambda v, q: v["Total Operational Cost (USD)"] / v["Budget Cost (USD)"]),
    (CAT_COST, "Cost per Ton (USD/ton)", "IF(ISFILTERED(dim_pit) || ISFILTERED(dim_shift), BLANK(), DIVIDE([Total Operational Cost (USD)], [Total Coal Production (ton)]))", "$#,0.00", "${:,.2f}/ton",
     "Biaya operasional per ton batubara diproduksi. Dikosongkan bila pit/shift difilter (biaya hanya per area-bulan-kategori).",
     "KPI card halaman 1 & 4; tren bulanan; dipecah per kategori biaya.",
     lambda v, q: v["Total Operational Cost (USD)"] / v["Total Coal Production (ton)"]),
    (CAT_COST, "Fuel Cost (USD)", 'CALCULATE([Total Operational Cost (USD)], dim_cost_category[cost_category] = "Fuel")', "$#,0", "${:,.0f}",
     "Biaya BBM (kategori Fuel).", "KPI card halaman 4.", COST("Fuel")),
    (CAT_COST, "Maintenance Cost (USD)", 'CALCULATE([Total Operational Cost (USD)], dim_cost_category[cost_category] = "Maintenance")', "$#,0", "${:,.0f}",
     "Biaya perawatan alat (kategori Maintenance).", "KPI card halaman 4.", COST("Maintenance")),
    (CAT_COST, "Labor Cost (USD)", 'CALCULATE([Total Operational Cost (USD)], dim_cost_category[cost_category] = "Labor")', "$#,0", "${:,.0f}",
     "Biaya tenaga kerja (kategori Labor).", "KPI card halaman 4.", COST("Labor")),
    (CAT_COST, "Hauling Cost (USD)", 'CALCULATE([Total Operational Cost (USD)], dim_cost_category[cost_category] = "Hauling & Logistics")', "$#,0", "${:,.0f}",
     "Biaya hauling dan logistik (angkut truk + tongkang/pelabuhan).", "KPI card halaman 4.", COST("Hauling & Logistics")),
    (CAT_COST, "Cost Share %", "DIVIDE([Total Operational Cost (USD)], CALCULATE([Total Operational Cost (USD)], ALLSELECTED(dim_cost_category)))", "0.0%", "{:.1%}",
     "Porsi tiap kategori terhadap total biaya terpilih.", "Donut/treemap cost breakdown (halaman 4). Contoh: porsi Fuel.",
     lambda v, q: v["Fuel Cost (USD)"] / v["Total Operational Cost (USD)"], "Tahun 2025, kategori Fuel"),

    # ================================================================ PROFITABILITY
    (CAT_PROFIT, "Gross Profit (USD)",
     "IF(ISFILTERED(dim_customer) || ISFILTERED(dim_coal_type) || ISFILTERED(dim_destination) || ISFILTERED(dim_stockpile), BLANK(),\n    [Total Revenue (USD)] - CALCULATE([Total Operational Cost (USD)], REMOVEFILTERS(dim_cost_category)))",
     "$#,0;-$#,0", "${:,.0f}",
     "Revenue dikurangi seluruh biaya operasional. REMOVEFILTERS(dim_cost_category) agar slicer kategori tidak merusak laba; dikosongkan bila difilter per pelanggan/jenis (biaya tidak punya dimensi itu).",
     "KPI card halaman 1 & 4; tren laba bulanan.", lambda v, q: v["Total Revenue (USD)"] - v["Total Operational Cost (USD)"]),
    (CAT_PROFIT, "Gross Margin %", "DIVIDE([Gross Profit (USD)], [Total Revenue (USD)])", "0.0%", "{:.1%}",
     "Gross profit sebagai persentase revenue.", "KPI card; line chart margin bulanan (halaman 4).", lambda v, q: v["Gross Profit (USD)"] / v["Total Revenue (USD)"]),
    (CAT_PROFIT, "Profit per Ton Sold (USD/ton)", "DIVIDE([Gross Profit (USD)], [Total Sales Volume (ton)])", "$#,0.00", "${:,.2f}/ton",
     "Laba kotor per ton terjual.", "Kolom tabel area/periode.", lambda v, q: v["Gross Profit (USD)"] / v["Total Sales Volume (ton)"]),
    (CAT_PROFIT, "Break-even ASP (USD/ton)", "DIVIDE(CALCULATE([Total Operational Cost (USD)], REMOVEFILTERS(dim_cost_category)), [Total Sales Volume (ton)])", "$#,0.00", "${:,.2f}/ton",
     "Harga jual minimum agar tidak rugi (total biaya / volume terjual). Dibandingkan dengan ASP untuk melihat bantalan margin.",
     "Garis acuan pada tren ASP (halaman 3/4).", lambda v, q: v["Total Operational Cost (USD)"] / v["Total Sales Volume (ton)"]),

    # ================================================================ INVENTORY
    (CAT_INV, "Closing Stock (ton)",
     "VAR _lastDay = MAX(fact_inventory[date_key])\nRETURN CALCULATE(SUM(fact_inventory[closing_ton]), fact_inventory[date_key] = _lastDay)", "#,0", "{:,.0f} ton",
     "Stok akhir pada HARI TERAKHIR periode terpilih (semi-aditif: stok tidak boleh dijumlahkan antar hari).",
     "KPI card halaman 5; bar per stockpile/jenis batubara.", "SELECT sum(closing_ton) FROM dwh.fact_inventory WHERE date_key = 20251231", "31 Des 2025 (akhir periode)"),
    (CAT_INV, "Opening Stock (ton)",
     "VAR _firstDay = MIN(fact_inventory[date_key])\nRETURN CALCULATE(SUM(fact_inventory[opening_ton]), fact_inventory[date_key] = _firstDay)", "#,0", "{:,.0f} ton",
     "Stok awal pada HARI PERTAMA periode terpilih.", "Titik awal waterfall pergerakan stok.", "SELECT sum(opening_ton) FROM dwh.fact_inventory WHERE date_key = 20250101", "1 Jan 2025 (awal periode)"),
    (CAT_INV, "Stock In (ton)", "SUM(fact_inventory[in_ton])", "#,0", "{:,.0f} ton", "Penerimaan stok dari produksi sepanjang periode.", "Waterfall pergerakan stok.", fy("fact_inventory", "sum(in_ton)")),
    (CAT_INV, "Stock Out (ton)", "SUM(fact_inventory[out_ton])", "#,0", "{:,.0f} ton", "Pengeluaran stok untuk penjualan sepanjang periode.", "Waterfall pergerakan stok.", fy("fact_inventory", "sum(out_ton)")),
    (CAT_INV, "Net Stock Movement (ton)", "[Stock In (ton)] - [Stock Out (ton)]", "#,0;-#,0", "{:+,.0f} ton",
     "Perubahan bersih stok (= Closing - Opening). Positif = stok menumpuk.", "Bar per bulan; deteksi penumpukan stockpile.", lambda v, q: v["Stock In (ton)"] - v["Stock Out (ton)"]),
    (CAT_INV, "Stockpile Utilization %", "DIVIDE([Closing Stock (ton)], SUM(dim_stockpile[capacity_ton]))", "0.0%", "{:.1%}",
     "Stok akhir terhadap kapasitas stockpile yang dipilih (tanpa slicer = kapasitas seluruh stockpile).", "Gauge per stockpile (halaman 5).",
     "SELECT (SELECT sum(closing_ton) FROM dwh.fact_inventory WHERE date_key = 20251231) / (SELECT sum(capacity_ton) FROM dwh.dim_stockpile)", "31 Des 2025 (akhir periode)"),
    (CAT_INV, "Days of Inventory (days)", "DIVIDE([Closing Stock (ton)], DIVIDE([Stock Out (ton)], DISTINCTCOUNT(fact_inventory[date_key])))", "#,0.0", "{:,.1f} hari",
     "Stok akhir dibagi rata-rata pengeluaran harian = berapa hari stok cukup untuk dikirim.", "KPI card halaman 5; pembanding level optimal.",
     "SELECT (SELECT sum(closing_ton) FROM dwh.fact_inventory WHERE date_key = 20251231) / ((SELECT sum(out_ton) FROM dwh.fact_inventory i JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025) / 365.0)", "31 Des 2025 (akhir periode)"),
    (CAT_INV, "Stock Level Status", 'VAR _u = [Stockpile Utilization %]\nRETURN SWITCH(TRUE(), ISBLANK(_u), BLANK(), _u < 0.25, "Low", _u > 0.40, "High", "Optimal")', "@", "{}",
     "Label level stok: Low < 25%, Optimal 25-40%, High > 40% dari kapasitas (ambang dari distribusi historis: sekitar persentil 10 dan 90; dapat disesuaikan manajemen).",
     "Conditional formatting kartu stockpile (merah/hijau/kuning).",
     lambda v, q: ("Low" if v["Stockpile Utilization %"] < 0.25 else "High" if v["Stockpile Utilization %"] > 0.40 else "Optimal"), "31 Des 2025 (akhir periode)"),

    # ================================================================ EQUIPMENT
    (CAT_EQ, "Scheduled Hours", "SUM(fact_equipment_usage[scheduled_hrs])", "#,0", "{:,.0f} jam", "Jam terjadwal alat (8 jam x shift).", "Dasar availability/utilization.", fy("fact_equipment_usage", "sum(scheduled_hrs)")),
    (CAT_EQ, "Operating Hours", "SUM(fact_equipment_usage[operating_hrs])", "#,0", "{:,.0f} jam", "Jam alat benar-benar beroperasi.", "Pembilang utilization; pembagi produktivitas/BBM.", fy("fact_equipment_usage", "sum(operating_hrs)")),
    (CAT_EQ, "Standby Hours", "SUM(fact_equipment_usage[standby_hrs])", "#,0", "{:,.0f} jam", "Jam standby (hujan, antri, menunggu).", "Stacked bar pemakaian jam alat.", fy("fact_equipment_usage", "sum(standby_hrs)")),
    (CAT_EQ, "Breakdown Hours", "SUM(fact_equipment_usage[breakdown_hrs])", "#,0", "{:,.0f} jam", "Jam rusak (corrective downtime).", "Stacked bar; Pareto alat bermasalah.", fy("fact_equipment_usage", "sum(breakdown_hrs)")),
    (CAT_EQ, "PM Hours", "SUM(fact_equipment_usage[pm_hrs])", "#,0", "{:,.0f} jam", "Jam preventive maintenance terjadwal.", "Stacked bar pemakaian jam alat.", fy("fact_equipment_usage", "sum(pm_hrs)")),
    (CAT_EQ, "Available Hours", "[Scheduled Hours] - [Breakdown Hours] - [PM Hours]", "#,0", "{:,.0f} jam",
     "Jam alat tersedia untuk bekerja (terjadwal dikurangi downtime).", "Pembagi Utilization of Availability.", lambda v, q: v["Scheduled Hours"] - v["Breakdown Hours"] - v["PM Hours"]),
    (CAT_EQ, "Physical Availability %", "DIVIDE([Available Hours], [Scheduled Hours])", "0.0%", "{:.1%}",
     "PA: persentase waktu alat siap dipakai (tidak rusak/PM).", "KPI card halaman 5; bar per tipe alat; conditional formatting vs target.",
     lambda v, q: v["Available Hours"] / v["Scheduled Hours"]),
    (CAT_EQ, "Utilization of Availability %", "DIVIDE([Operating Hours], [Available Hours])", "0.0%", "{:.1%}",
     "UA: dari waktu tersedia, berapa persen alat benar-benar bekerja.", "KPI card halaman 2 & 5.", lambda v, q: v["Operating Hours"] / v["Available Hours"]),
    (CAT_EQ, "Effective Utilization %", "DIVIDE([Operating Hours], [Scheduled Hours])", "0.0%", "{:.1%}",
     "EU: jam operasi terhadap seluruh jam terjadwal (= PA x UA).", "Ringkasan efisiensi alat.", lambda v, q: v["Operating Hours"] / v["Scheduled Hours"]),
    (CAT_EQ, "Availability Target %", "IF(ISFILTERED(dim_pit) || ISFILTERED(dim_equipment), BLANK(), AVERAGE(fact_target[target_availability_pct]) / 100)", "0.0%", "{:.1%}",
     "Target physical availability (dikosongkan bila difilter per pit/alat karena target per area).", "Garis target pada grafik availability.", "SELECT avg(target_availability_pct) / 100 FROM dwh.fact_target JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025"),
    (CAT_EQ, "Availability Gap vs Target (pp)", "IF(ISBLANK([Availability Target %]), BLANK(), ([Physical Availability %] - [Availability Target %]) * 100)", "0.0;-0.0", "{:+.1f} pp",
     "Selisih PA terhadap target dalam poin persentase.", "Conditional formatting kartu availability.", lambda v, q: (v["Physical Availability %"] - v["Availability Target %"]) * 100),
    (CAT_EQ, "Total Trips", "SUM(fact_hauling[trips])", "#,0", "{:,.0f} trip", "Jumlah ritase dump truck.", "Dasar payload dan produktivitas truk.", fy("fact_hauling", "sum(trips)")),
    (CAT_EQ, "Hauling Volume (ton)", "SUM(fact_hauling[volume_ton])", "#,0", "{:,.0f} ton", "Volume batubara terangkut oleh truk (rekonsiliasi = produksi).", "Tabel hauling per truck.", fy("fact_hauling", "sum(volume_ton)")),
    (CAT_EQ, "Average Payload per Trip (ton)", "DIVIDE([Hauling Volume (ton)], [Total Trips])", "#,0.0", "{:,.1f} ton",
     "Rata-rata muatan per trip; indikator pemanfaatan kapasitas truk.", "Tabel/bar per model truk.", lambda v, q: v["Hauling Volume (ton)"] / v["Total Trips"]),
    (CAT_EQ, "Truck Productivity (ton/op hr)", 'DIVIDE([Hauling Volume (ton)], CALCULATE([Operating Hours], dim_equipment[equipment_type] = "Dump Truck"))', "#,0.0", "{:,.1f} ton/jam",
     "Ton terangkut per jam operasi dump truck.", "Bar per pit/model truk (halaman 2/5).",
     lambda v, q: v["Hauling Volume (ton)"] / q(fy("fact_equipment_usage", "sum(operating_hrs)", "JOIN dwh.dim_equipment e USING (equipment_key)", "AND e.equipment_type = 'Dump Truck'"))),
    (CAT_EQ, "Excavator Productivity (BCM/op hr)",
     'IF(ISFILTERED(dim_equipment[equipment_code]), BLANK(),\n    DIVIDE([Total Overburden (BCM)], CALCULATE([Operating Hours], dim_equipment[equipment_type] = "Excavator")))', "#,0.0", "{:,.1f} BCM/jam",
     "BCM overburden per jam operasi excavator (dikosongkan bila difilter per unit karena overburden tercatat per pit-shift).", "Bar per pit (halaman 2).",
     lambda v, q: v["Total Overburden (BCM)"] / q(fy("fact_equipment_usage", "sum(operating_hrs)", "JOIN dwh.dim_equipment e USING (equipment_key)", "AND e.equipment_type = 'Excavator'"))),

    # ================================================================ FUEL
    (CAT_FUEL, "Total Fuel (L)", "SUM(fact_fuel[fuel_liter])", "#,0", "{:,.0f} L", "Total konsumsi BBM (liter).", "KPI card halaman 5; tren bulanan.", fy("fact_fuel", "sum(fuel_liter)")),
    (CAT_FUEL, "Equipment Fuel Spend (USD)", "SUM(fact_fuel[fuel_cost_usd])", "$#,0", "${:,.0f}",
     "Biaya BBM per unit alat (menu drill-down alat). Total area-bulan sama dengan [Fuel Cost (USD)].", "Tabel alat dengan BBM terboros.", fy("fact_fuel", "sum(fuel_cost_usd)")),
    (CAT_FUEL, "Average Fuel Price (USD/L)", "DIVIDE([Equipment Fuel Spend (USD)], [Total Fuel (L)])", "$#,0.000", "${:,.3f}/L", "Harga BBM rata-rata tertimbang volume.", "Tren harga BBM (faktor penjelas kenaikan biaya).", lambda v, q: v["Equipment Fuel Spend (USD)"] / v["Total Fuel (L)"]),
    (CAT_FUEL, "Fuel Burn Rate (L/op hr)", "DIVIDE([Total Fuel (L)], [Operating Hours])", "#,0.0", "{:,.1f} L/jam", "Liter BBM per jam operasi (termasuk BBM saat standby).", "Bar per tipe alat; deteksi alat boros.", lambda v, q: v["Total Fuel (L)"] / v["Operating Hours"]),
    (CAT_FUEL, "Fuel per BCM (L/BCM)", "IF(ISFILTERED(dim_equipment), BLANK(), DIVIDE([Total Fuel (L)], [Total Overburden (BCM)]))", "#,0.000", "{:,.3f} L/BCM",
     "Intensitas BBM terhadap pekerjaan pengupasan (dikosongkan bila difilter per alat).", "Tren efisiensi BBM bulanan.", lambda v, q: v["Total Fuel (L)"] / v["Total Overburden (BCM)"]),

    # ================================================================ MAINTENANCE
    (CAT_MAINT, "Maintenance WO Cost (USD)", "SUM(fact_maintenance[maintenance_cost_usd])", "$#,0", "${:,.0f}",
     "Biaya work order per alat (drill-down). Total area-bulan sama dengan [Maintenance Cost (USD)].", "Tabel alat dengan biaya terbesar.", fy("fact_maintenance", "sum(maintenance_cost_usd)")),
    (CAT_MAINT, "Work Order Count", "COUNTROWS(fact_maintenance)", "#,0", "{:,.0f} WO", "Jumlah work order maintenance.", "KPI card halaman 5.", fy("fact_maintenance", "count(*)")),
    (CAT_MAINT, "Corrective WO Count", 'CALCULATE([Work Order Count], fact_maintenance[wo_type] = "Corrective")', "#,0", "{:,.0f} WO", "Jumlah kerusakan (WO korektif).", "Dasar MTBF/MTTR.", fy("fact_maintenance", "count(*)", "", "AND wo_type = 'Corrective'")),
    (CAT_MAINT, "Planned Maintenance Ratio %", "DIVIDE([PM Hours], [PM Hours] + [Breakdown Hours])", "0.0%", "{:.1%}",
     "Porsi downtime terencana (PM) dibanding total downtime. Makin tinggi = perawatan makin proaktif.", "KPI card halaman 5.", lambda v, q: v["PM Hours"] / (v["PM Hours"] + v["Breakdown Hours"])),
    (CAT_MAINT, "MTBF (hrs)", "DIVIDE([Operating Hours], [Corrective WO Count])", "#,0.0", "{:,.1f} jam", "Mean Time Between Failures: jam operasi per kerusakan.", "Bar per tipe/model alat.", lambda v, q: v["Operating Hours"] / v["Corrective WO Count"]),
    (CAT_MAINT, "MTTR (hrs)", 'DIVIDE(CALCULATE(SUM(fact_maintenance[downtime_hrs]), fact_maintenance[wo_type] = "Corrective"), [Corrective WO Count])', "#,0.00", "{:,.2f} jam",
     "Mean Time To Repair: rata-rata jam perbaikan per kerusakan.", "Bar per tipe alat.", fy("fact_maintenance", "sum(downtime_hrs) / count(*)", "", "AND wo_type = 'Corrective'")),
    (CAT_MAINT, "Maintenance Cost per Operating Hour (USD/hr)", "DIVIDE([Maintenance WO Cost (USD)], [Operating Hours])", "$#,0.00", "${:,.2f}/jam", "Biaya perawatan per jam operasi (membantu keputusan replace vs repair).", "Tabel per model/umur alat.", lambda v, q: v["Maintenance WO Cost (USD)"] / v["Operating Hours"]),

    # ================================================================ EMPLOYEE
    (CAT_EMP, "Active Employees", "DISTINCTCOUNT(fact_employee_perf[employee_key])", "#,0", "{:,.0f} orang", "Jumlah karyawan unik yang tercatat pada periode.", "KPI card.", fy("fact_employee_perf", "count(distinct employee_key)")),
    (CAT_EMP, "Employee Worked Hours", "SUM(fact_employee_perf[worked_hours])", "#,0", "{:,.0f} jam", "Total jam kerja karyawan (termasuk lembur).", "Pembagi produktivitas tenaga kerja.", fy("fact_employee_perf", "sum(worked_hours)")),
    (CAT_EMP, "Employee Labor Cost (USD)", "SUM(fact_employee_perf[labor_cost_usd])", "$#,0", "${:,.0f}", "Biaya tenaga kerja per karyawan/departemen. Total area-bulan sama dengan [Labor Cost (USD)].", "Tabel departemen.", fy("fact_employee_perf", "sum(labor_cost_usd)")),
    (CAT_EMP, "Average Attendance %", "AVERAGE(fact_employee_perf[attendance_pct]) / 100", "0.0%", "{:.1%}", "Rata-rata tingkat kehadiran.", "KPI card/ tren.", fy("fact_employee_perf", "avg(attendance_pct) / 100")),
    (CAT_EMP, "Average Productivity Score", "AVERAGE(fact_employee_perf[productivity_score])", "0.0", "{:.1f}", "Rata-rata skor produktivitas (nilai kosong diabaikan, tidak dihitung sebagai nol).", "Bar per departemen.", fy("fact_employee_perf", "avg(productivity_score)")),
    (CAT_EMP, "Overtime Hours", "SUM(fact_employee_perf[overtime_hrs])", "#,0", "{:,.0f} jam", "Total jam lembur.", "Tren lembur.", fy("fact_employee_perf", "sum(overtime_hrs)")),
    (CAT_EMP, "Overtime Ratio %", "DIVIDE([Overtime Hours], [Employee Worked Hours])", "0.0%", "{:.1%}", "Lembur terhadap total jam kerja; indikator kelelahan/kekurangan SDM.", "Bar per departemen.", lambda v, q: v["Overtime Hours"] / v["Employee Worked Hours"]),
    (CAT_EMP, "Coal per Employee Hour (ton/manhour)", "IF(ISFILTERED(dim_employee), BLANK(), DIVIDE([Total Coal Production (ton)], [Employee Worked Hours]))", "#,0.000", "{:,.3f} ton/jam",
     "Produksi per jam kerja karyawan (dikosongkan bila difilter per karyawan/departemen).", "Tren produktivitas tenaga kerja.", lambda v, q: v["Total Coal Production (ton)"] / v["Employee Worked Hours"]),

    # ================================================================ HSE
    (CAT_HSE, "Total Incidents", "COUNTROWS(fact_hse)", "#,0", "{:,.0f} insiden", "Jumlah seluruh kejadian HSE.", "KPI card halaman 5.", fy("fact_hse", "count(*)")),
    (CAT_HSE, "LTI Count", "CALCULATE([Total Incidents], dim_incident_type[is_lost_time] = 1)", "#,0", "{:,.0f} LTI", "Jumlah Lost Time Injury.", "KPI card; pembilang LTIFR.", fy("fact_hse", "count(*)", "JOIN dwh.dim_incident_type t USING (incident_type_key)", "AND t.is_lost_time = 1")),
    (CAT_HSE, "Recordable Incidents", "CALCULATE([Total Incidents], dim_incident_type[is_recordable] = 1)", "#,0", "{:,.0f} insiden", "Jumlah insiden recordable (MTI + LTI).", "Pembilang TRIFR.", fy("fact_hse", "count(*)", "JOIN dwh.dim_incident_type t USING (incident_type_key)", "AND t.is_recordable = 1")),
    (CAT_HSE, "Near Miss Count", 'CALCULATE([Total Incidents], dim_incident_type[incident_type] = "Near Miss")', "#,0", "{:,.0f} kejadian", "Jumlah near miss (indikator budaya pelaporan).", "Rasio near miss : LTI sebagai leading indicator.", fy("fact_hse", "count(*)", "JOIN dwh.dim_incident_type t USING (incident_type_key)", "AND t.incident_type = 'Near Miss'")),
    (CAT_HSE, "Lost Days", "SUM(fact_hse[lost_days])", "#,0", "{:,.0f} hari", "Total hari kerja hilang akibat LTI.", "Tabel tingkat keparahan.", fy("fact_hse", "sum(lost_days)")),
    (CAT_HSE, "Manhours Worked", "SUM(fact_hse_exposure[manhours_worked])", "#,0", "{:,.0f} jam", "Total jam kerja (karyawan + kontraktor): penyebut frekuensi kecelakaan.", "Pembagi LTIFR/TRIFR.", fy("fact_hse_exposure", "sum(manhours_worked)")),
    (CAT_HSE, "LTIFR", "DIVIDE([LTI Count] * 1000000, [Manhours Worked])", "0.00", "{:.2f}",
     "Lost Time Injury Frequency Rate = LTI per 1 juta jam kerja.", "KPI card halaman 1 & 5; tren bulanan/tahunan dengan garis target.", lambda v, q: v["LTI Count"] * 1e6 / v["Manhours Worked"]),
    (CAT_HSE, "TRIFR", "DIVIDE([Recordable Incidents] * 1000000, [Manhours Worked])", "0.00", "{:.2f}", "Total Recordable Injury Frequency Rate per 1 juta jam kerja.", "Pendamping LTIFR.", lambda v, q: v["Recordable Incidents"] * 1e6 / v["Manhours Worked"]),
    (CAT_HSE, "LTIFR Target", "AVERAGE(fact_target[target_ltifr])", "0.00", "{:.2f}", "Target LTIFR perusahaan.", "Garis target tren LTIFR.", "SELECT avg(target_ltifr) FROM dwh.fact_target"),
    (CAT_HSE, "Days Since Last LTI",
     "VAR _end = MAX(dim_date[date])\nVAR _last = CALCULATE(MAX(fact_hse[transaction_date]), dim_incident_type[is_lost_time] = 1, FILTER(ALL(dim_date[date]), dim_date[date] <= _end))\nRETURN IF(ISBLANK(_last), BLANK(), DATEDIFF(_last, _end, DAY))",
     "#,0", "{:,.0f} hari", "Hari sejak LTI terakhir sampai akhir periode terpilih (papan 'safe days').", "KPI card besar halaman 5.",
     "SELECT date '2025-12-31' - max(transaction_date) FROM dwh.fact_hse h JOIN dwh.dim_incident_type t USING (incident_type_key) WHERE t.is_lost_time = 1 AND transaction_date <= date '2025-12-31'", "Akhir 2025 (31 Des 2025)"),

    # ================================================================ QUALITY
    (CAT_QUAL, "Quality Sample Count", "COUNTROWS(fact_coal_quality)", "#,0", "{:,.0f} sampel", "Jumlah sampel kualitas.", "Pembagi persentase off-spec.", fy("fact_coal_quality", "count(*)")),
    (CAT_QUAL, "Average GCV (kcal/kg GAR)", "AVERAGE(fact_coal_quality[gcv_gar_kcal])", "#,0", "{:,.0f} kcal/kg", "Rata-rata nilai kalori sampel.", "Tren kalori per jenis batubara.", fy("fact_coal_quality", "avg(gcv_gar_kcal)")),
    (CAT_QUAL, "Average Total Moisture (%)", "AVERAGE(fact_coal_quality[total_moisture_pct])", "0.0", "{:.1f}%", "Rata-rata total moisture.", "Tren moisture (naik saat musim hujan).", fy("fact_coal_quality", "avg(total_moisture_pct)")),
    (CAT_QUAL, "Average Ash (%)", "AVERAGE(fact_coal_quality[ash_pct])", "0.00", "{:.2f}%", "Rata-rata kadar ash (sampel kosong diabaikan).", "Tabel kualitas per jenis.", fy("fact_coal_quality", "avg(ash_pct)")),
    (CAT_QUAL, "Average Sulphur (%)", "AVERAGE(fact_coal_quality[sulphur_pct])", "0.00", "{:.2f}%", "Rata-rata kadar sulphur (sampel kosong diabaikan).", "Tabel kualitas per jenis.", fy("fact_coal_quality", "avg(sulphur_pct)")),
    (CAT_QUAL, "Off-Spec Sample %",
     "VAR _off = COUNTROWS(FILTER(fact_coal_quality,\n    fact_coal_quality[total_moisture_pct] > RELATED(dim_coal_type[tm_max_pct])\n    || fact_coal_quality[ash_pct] > RELATED(dim_coal_type[ash_max_pct])\n    || fact_coal_quality[sulphur_pct] > RELATED(dim_coal_type[sulphur_max_pct])))\nRETURN DIVIDE(_off, [Quality Sample Count])",
     "0.0%", "{:.1%}", "Persentase sampel yang melampaui batas spesifikasi (moisture/ash/sulphur) jenis batubaranya; risiko klaim/penalti pembeli.",
     "KPI card + conditional formatting halaman 5.",
     fy("fact_coal_quality", "count(*) FILTER (WHERE total_moisture_pct > t.tm_max_pct OR ash_pct > t.ash_max_pct OR sulphur_pct > t.sulphur_max_pct)::numeric / count(*)", "JOIN dwh.dim_coal_type t USING (coal_type_key)")),

    # ================================================================ TIME INTELLIGENCE
    (CAT_TIME, "Coal Production YTD (ton)", "TOTALYTD([Total Coal Production (ton)], dim_date[date])", "#,0", "{:,.0f} ton",
     "Produksi akumulasi dari 1 Januari sampai akhir periode terpilih.", "KPI card 'YTD'; area chart akumulasi.", ytd("fact_production", "sum(coal_ton)", 2026, 10), OKT),
    (CAT_TIME, "Coal Production PM (ton)", "CALCULATE([Total Coal Production (ton)], DATEADD(dim_date[date], -1, MONTH))", "#,0", "{:,.0f} ton",
     "Produksi pada periode yang sama bulan sebelumnya (prior month).", "Pembanding pada KPI card.", mon("fact_production", "sum(coal_ton)", "2026-09"), OKT),
    (CAT_TIME, "Coal Production MoM %", "DIVIDE([Total Coal Production (ton)] - [Coal Production PM (ton)], [Coal Production PM (ton)])", "+0.0%;-0.0%", "{:+.1%}",
     "Pertumbuhan produksi dibanding bulan lalu.", "Indikator panah naik/turun pada KPI card.",
     lambda v, q: q(mon("fact_production", "sum(coal_ton)", "2026-10")) / q(mon("fact_production", "sum(coal_ton)", "2026-09")) - 1, OKT),
    (CAT_TIME, "Coal Production PY (ton)", "CALCULATE([Total Coal Production (ton)], SAMEPERIODLASTYEAR(dim_date[date]))", "#,0", "{:,.0f} ton",
     "Produksi pada periode yang sama tahun lalu.", "Garis pembanding tahun lalu pada tren bulanan.", mon("fact_production", "sum(coal_ton)", "2025-10"), OKT),
    (CAT_TIME, "Coal Production YoY %", "DIVIDE([Total Coal Production (ton)] - [Coal Production PY (ton)], [Coal Production PY (ton)])", "+0.0%;-0.0%", "{:+.1%}",
     "Pertumbuhan produksi dibanding periode sama tahun lalu.", "KPI card halaman 1.",
     lambda v, q: q(mon("fact_production", "sum(coal_ton)", "2026-10")) / q(mon("fact_production", "sum(coal_ton)", "2025-10")) - 1, OKT),
    (CAT_TIME, "Revenue YTD (USD)", "TOTALYTD([Total Revenue (USD)], dim_date[date])", "$#,0", "${:,.0f}", "Pendapatan akumulasi tahun berjalan.", "KPI card halaman 1.", ytd("fact_sales", "sum(revenue_usd)", 2026, 10), OKT),
    (CAT_TIME, "Revenue MoM %", "VAR _pm = CALCULATE([Total Revenue (USD)], DATEADD(dim_date[date], -1, MONTH))\nRETURN DIVIDE([Total Revenue (USD)] - _pm, _pm)", "+0.0%;-0.0%", "{:+.1%}",
     "Pertumbuhan revenue dibanding bulan lalu.", "KPI card halaman 1/3.",
     lambda v, q: q(mon("fact_sales", "sum(revenue_usd)", "2026-10")) / q(mon("fact_sales", "sum(revenue_usd)", "2026-09")) - 1, OKT),
    (CAT_TIME, "Revenue YoY %", "VAR _py = CALCULATE([Total Revenue (USD)], SAMEPERIODLASTYEAR(dim_date[date]))\nRETURN DIVIDE([Total Revenue (USD)] - _py, _py)", "+0.0%;-0.0%", "{:+.1%}",
     "Pertumbuhan revenue dibanding periode sama tahun lalu.", "KPI card halaman 1/3.",
     lambda v, q: q(mon("fact_sales", "sum(revenue_usd)", "2026-10")) / q(mon("fact_sales", "sum(revenue_usd)", "2025-10")) - 1, OKT),
    (CAT_TIME, "Operational Cost YTD (USD)", "TOTALYTD([Total Operational Cost (USD)], dim_date[date])", "$#,0", "${:,.0f}", "Biaya akumulasi tahun berjalan.", "KPI card halaman 4.", ytd("fact_cost", "sum(actual_cost_usd)", 2026, 10), OKT),
    (CAT_TIME, "Operational Cost MoM %", "VAR _pm = CALCULATE([Total Operational Cost (USD)], DATEADD(dim_date[date], -1, MONTH))\nRETURN DIVIDE([Total Operational Cost (USD)] - _pm, _pm)", "+0.0%;-0.0%", "{:+.1%}",
     "Perubahan biaya dibanding bulan lalu.", "KPI card halaman 4.",
     lambda v, q: q(mon("fact_cost", "sum(actual_cost_usd)", "2026-10")) / q(mon("fact_cost", "sum(actual_cost_usd)", "2026-09")) - 1, OKT),
    (CAT_TIME, "Operational Cost YoY %", "VAR _py = CALCULATE([Total Operational Cost (USD)], SAMEPERIODLASTYEAR(dim_date[date]))\nRETURN DIVIDE([Total Operational Cost (USD)] - _py, _py)", "+0.0%;-0.0%", "{:+.1%}",
     "Perubahan biaya dibanding periode sama tahun lalu (efek inflasi 3%/tahun + volume).", "KPI card halaman 4.",
     lambda v, q: q(mon("fact_cost", "sum(actual_cost_usd)", "2026-10")) / q(mon("fact_cost", "sum(actual_cost_usd)", "2025-10")) - 1, OKT),
    (CAT_TIME, "Cost per Ton YoY %", "VAR _py = CALCULATE([Cost per Ton (USD/ton)], SAMEPERIODLASTYEAR(dim_date[date]))\nRETURN DIVIDE([Cost per Ton (USD/ton)] - _py, _py)", "+0.0%;-0.0%", "{:+.1%}",
     "Perubahan biaya per ton dibanding periode sama tahun lalu (indikator inflasi biaya per unit).", "Delta pada KPI card Cost per Ton (halaman 1 & 4).",
     lambda v, q: (q("SELECT sum(actual_cost_usd) FROM dwh.fact_cost JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025") / q("SELECT sum(coal_ton) FROM dwh.fact_production JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025"))
                   / (q("SELECT sum(actual_cost_usd) FROM dwh.fact_cost JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2024") / q("SELECT sum(coal_ton) FROM dwh.fact_production JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2024")) - 1,
     "Tahun 2025 vs 2024"),
    (CAT_TIME, "Cumulative Production (ton)", "CALCULATE([Total Coal Production (ton)], FILTER(ALLSELECTED(dim_date[date]), dim_date[date] <= MAX(dim_date[date])))", "#,0", "{:,.0f} ton",
     "Running total produksi dari awal periode terpilih sampai tanggal berjalan.", "Line chart kumulatif vs target (kurva-S).",
     fy("fact_production", "sum(coal_ton)"), "Tahun 2025, nilai pada 31 Des 2025 (sama dengan total tahun)"),
    (CAT_TIME, "Cumulative Revenue (USD)", "CALCULATE([Total Revenue (USD)], FILTER(ALLSELECTED(dim_date[date]), dim_date[date] <= MAX(dim_date[date])))", "$#,0", "${:,.0f}",
     "Running total pendapatan dari awal periode terpilih.", "Line chart kumulatif.", fy("fact_sales", "sum(revenue_usd)"), "Tahun 2025, nilai pada 31 Des 2025 (sama dengan total tahun)"),

    # ================================================================ RANKING
    (CAT_RANK, "Area Production Rank", "RANKX(ALLSELECTED(dim_mining_area[area_name]), [Total Coal Production (ton)], , DESC, DENSE)", "0", "{}",
     "Peringkat area berdasarkan produksi (1 = tertinggi).", "Kolom peringkat pada tabel area (halaman 2).",
     lambda v, q: q(fy("fact_production", "a.area_name", "JOIN dwh.dim_pit p USING (pit_key) JOIN dwh.dim_mining_area a USING (area_key)", "GROUP BY a.area_name ORDER BY sum(coal_ton) DESC LIMIT 1")) + " = peringkat 1"),
    (CAT_RANK, "Pit Productivity Rank", "RANKX(ALLSELECTED(dim_pit[pit_name]), [Mining Productivity (ton/hr)], , DESC, DENSE)", "0", "{}",
     "Peringkat pit berdasarkan produktivitas penambangan (ton/jam).", "Bar chart terurut pit (halaman 2).",
     lambda v, q: q(fy("fact_production", "p.pit_name", "JOIN dwh.dim_pit p USING (pit_key)", "GROUP BY p.pit_name ORDER BY sum(coal_ton)/sum(working_hours) DESC LIMIT 1")) + " = peringkat 1"),
    (CAT_RANK, "Customer Revenue Rank", "RANKX(ALLSELECTED(dim_customer[customer_name]), [Total Revenue (USD)], , DESC, DENSE)", "0", "{}",
     "Peringkat pelanggan berdasarkan revenue.", "Tabel Sales Performance Ranking (halaman 3).",
     lambda v, q: q(fy("fact_sales", "c.customer_name", "JOIN dwh.dim_customer c USING (customer_key)", "GROUP BY c.customer_name ORDER BY sum(revenue_usd) DESC LIMIT 1")) + " = peringkat 1"),
    (CAT_RANK, "Equipment Availability Rank (worst = 1)", "RANKX(ALLSELECTED(dim_equipment[equipment_code]), [Physical Availability %], , ASC, DENSE)", "0", "{}",
     "Peringkat alat dari availability TERENDAH (1 = paling bermasalah).", "Tabel 'alat perlu perhatian' (halaman 5).",
     lambda v, q: q(fy("fact_equipment_usage", "e.equipment_code", "JOIN dwh.dim_equipment e USING (equipment_key)", "GROUP BY e.equipment_code ORDER BY 1 - sum(breakdown_hrs + pm_hrs) / sum(scheduled_hrs) ASC LIMIT 1")) + " = peringkat 1 (terburuk)"),

    # ================================================================ VARIANCE
    (CAT_VAR, "Revenue Variance vs Target (USD)", "IF(ISBLANK([Revenue Target (USD)]), BLANK(), [Total Revenue (USD)] - [Revenue Target (USD)])", "$#,0;-$#,0", "{:+,.0f} USD",
     "Selisih revenue aktual terhadap target.", "Waterfall variance (halaman 3).", lambda v, q: v["Total Revenue (USD)"] - v["Revenue Target (USD)"]),
    (CAT_VAR, "Revenue Volume Effect (USD)", "IF(ISBLANK([Sales Target (ton)]), BLANK(), ([Total Sales Volume (ton)] - [Sales Target (ton)]) * [Target ASP (USD/ton)])", "$#,0;-$#,0", "{:+,.0f} USD",
     "Bagian variance revenue yang disebabkan selisih VOLUME (pada harga target).", "Waterfall: pecah variance menjadi volume vs harga.",
     lambda v, q: (v["Total Sales Volume (ton)"] - v["Sales Target (ton)"]) * v["Target ASP (USD/ton)"]),
    (CAT_VAR, "Revenue Price Effect (USD)", "IF(ISBLANK([Target ASP (USD/ton)]), BLANK(), ([Average Selling Price (USD/ton)] - [Target ASP (USD/ton)]) * [Total Sales Volume (ton)])", "$#,0;-$#,0", "{:+,.0f} USD",
     "Bagian variance revenue yang disebabkan selisih HARGA (pada volume aktual). Volume Effect + Price Effect = Revenue Variance.", "Waterfall variance.",
     lambda v, q: (v["Average Selling Price (USD/ton)"] - v["Target ASP (USD/ton)"]) * v["Total Sales Volume (ton)"]),
    (CAT_VAR, "Cost Variance %", "DIVIDE([Budget Variance (USD)], [Budget Cost (USD)])", "+0.0%;-0.0%", "{:+.1%}",
     "Penyimpangan biaya terhadap budget dalam persen (positif = overrun).", "Conditional formatting tabel kategori biaya.", lambda v, q: v["Budget Variance (USD)"] / v["Budget Cost (USD)"]),

    # ================================================================ DASHBOARD FORMATTING
    (CAT_FMT, "Report Period Label", 'VAR _from = MIN(dim_date[date])\nVAR _to = MAX(dim_date[date])\nRETURN FORMAT(_from, "d MMM yyyy") & " - " & FORMAT(_to, "d MMM yyyy")', "@", "{}",
     "Teks periode yang sedang dipilih (untuk subjudul dinamis). Pada contoh: seluruh tahun 2025.", "Subjudul setiap halaman (Title > fx).",
     lambda v, q: "1 Jan 2025 - 31 Dec 2025", FY),
    (CAT_FMT, "Area Selection Label", 'SELECTEDVALUE(dim_mining_area[area_name], "Semua Area")', "@", "{}",
     "Nama area bila tepat satu dipilih; selain itu 'Semua Area'.", "Bagian judul dinamis.", lambda v, q: "Semua Area", FY),
    (CAT_FMT, "Executive Page Title", '"Executive Summary | " & [Area Selection Label] & " | " & [Report Period Label]', "@", "{}",
     "Judul halaman 1 yang berubah mengikuti slicer area dan periode.", "Judul visual teks halaman 1 (Title > fx).",
     lambda v, q: "Executive Summary | Semua Area | 1 Jan 2025 - 31 Dec 2025", FY),
    (CAT_FMT, "Production Achievement Color", 'SWITCH(TRUE(), ISBLANK([Production Achievement %]), "#9E9E9E", [Production Achievement %] >= 1, "#2E7D32", [Production Achievement %] >= 0.95, "#F9A825", "#C62828")', "@", "{}",
     "Kode warna hex: hijau >= 100%, kuning 95-100%, merah < 95%, abu-abu bila tidak ada target.", "Conditional formatting > Format by: Field value pada KPI card pencapaian.",
     lambda v, q: ("#9E9E9E" if v["Production Achievement %"] is None else "#2E7D32" if v["Production Achievement %"] >= 1 else "#F9A825" if v["Production Achievement %"] >= 0.95 else "#C62828")),
    (CAT_FMT, "Cost Variance Color", 'SWITCH(TRUE(), ISBLANK([Cost Variance %]), "#9E9E9E", [Cost Variance %] > 0.02, "#C62828", [Cost Variance %] > 0, "#F9A825", "#2E7D32")', "@", "{}",
     "Warna variance biaya: merah bila overrun > 2%, kuning 0-2%, hijau bila hemat.", "Conditional formatting kartu/tabel Budget vs Actual (halaman 4).",
     lambda v, q: ("#C62828" if v["Cost Variance %"] > 0.02 else "#F9A825" if v["Cost Variance %"] > 0 else "#2E7D32")),
    (CAT_FMT, "Availability Color", 'SWITCH(TRUE(), ISBLANK([Availability Gap vs Target (pp)]), "#9E9E9E", [Availability Gap vs Target (pp)] >= 0, "#2E7D32", [Availability Gap vs Target (pp)] >= -3, "#F9A825", "#C62828")', "@", "{}",
     "Warna availability vs target: hijau >= target, kuning s/d 3 pp di bawah, merah selebihnya.", "Conditional formatting KPI availability (halaman 5).",
     lambda v, q: ("#2E7D32" if v["Availability Gap vs Target (pp)"] >= 0 else "#F9A825" if v["Availability Gap vs Target (pp)"] >= -3 else "#C62828")),
    (CAT_FMT, "LTIFR Color", 'SWITCH(TRUE(), ISBLANK([LTIFR]), "#9E9E9E", [LTIFR] <= [LTIFR Target], "#2E7D32", [LTIFR] <= [LTIFR Target] * 1.5, "#F9A825", "#C62828")', "@", "{}",
     "Warna LTIFR: hijau <= target, kuning s/d 150% target, merah selebihnya.", "Conditional formatting KPI LTIFR (halaman 5).",
     lambda v, q: ("#2E7D32" if v["LTIFR"] <= v["LTIFR Target"] else "#F9A825" if v["LTIFR"] <= v["LTIFR Target"] * 1.5 else "#C62828")),
]
