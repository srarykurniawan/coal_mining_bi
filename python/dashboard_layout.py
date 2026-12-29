"""dashboard_layout.py - satu sumber layout dashboard (grid, halaman, visual) untuk spesifikasi, wireframe, dan mockup.

Satu definisi layout (PAGES) -> koordinat piksel (grid 12 kolom), tabel spesifikasi, wireframe PNG, dan theme.json.
Validasi otomatis: setiap measure yang dipakai ada di pustaka DAX; setiap kolom dimensi ada di skema dwh; tiap baris grid berjumlah 12 kolom.
"""
import re
from config import ROOT, DOCS_DIR, TABLES
import dax_library as L

MEAS = {m[1] for m in L.MEASURES}

# ---------------------------------------------------------------- grid
W_CANVAS, H_CANVAS, MARGIN, GUTTER, COLS = 1920, 1080, 24, 24, 12
COL_W = (W_CANVAS - 2 * MARGIN - (COLS - 1) * GUTTER) // COLS          # 134 px
HEADER_H, SLICER_Y, SLICER_H = 88, 104, 48
ROW_Y = {"A": (168, 128), "B": (320, 336), "C": (680, 376)}            # (y, tinggi)  -> berakhir 1056 (margin bawah 24)


def x_of(c): return MARGIN + c * (COL_W + GUTTER)
def w_of(s): return s * COL_W + (s - 1) * GUTTER


COLOR = dict(char="#263238", steel="#546E7A", amber="#F9A825", copper="#BF6B2C", green="#2E7D32", red="#C62828",
             bg="#ECEFF1", card="#FFFFFF", line="#CFD8DC")
K = "KPI card"

# (judul, tipe visual, field/measure, kolom_span)
PAGES = [
    dict(no=1, name="Executive Summary", audience="Direksi & manajemen senior",
         slicers=["dim_date[year]", "dim_date[month_name]", "dim_mining_area[area_name]"],
         q=["Apakah produksi mencapai target?", "Apakah kenaikan produksi sejalan dengan revenue?", "Berapa biaya per ton?"],
         rows={"A": [("Total Production", K, ["Total Coal Production (ton)", "Coal Production YoY %"], 2),
                     ("Total Sales", K, ["Total Sales Volume (ton)", "Sales Achievement %"], 2),
                     ("Total Revenue", K, ["Total Revenue (USD)", "Revenue YoY %"], 2),
                     ("Total Operational Cost", K, ["Total Operational Cost (USD)", "Operational Cost YoY %"], 2),
                     ("Gross Profit", K, ["Gross Profit (USD)", "Gross Margin %"], 2),
                     ("Cost per Ton", K, ["Cost per Ton (USD/ton)", "Cost per Ton YoY %"], 2)],
               "B": [("Production Trend (Actual vs Target)", "Line and clustered column chart", ["dim_date[year_month]", "Total Coal Production (ton)", "Production Target (ton)"], 6),
                     ("Revenue Trend & ASP", "Line and clustered column chart", ["dim_date[year_month]", "Total Revenue (USD)", "Average Selling Price (USD/ton)"], 6)],
               "C": [("Cost vs Revenue", "Clustered column + line", ["dim_date[year_month]", "Total Revenue (USD)", "Total Operational Cost (USD)", "Gross Margin %"], 5),
                     ("Executive KPI Overview per Area", "Table (conditional formatting)", ["dim_mining_area[area_name]", "Total Coal Production (ton)", "Production Achievement %", "Production Achievement Color", "Sales Achievement %", "Gross Margin %", "Cost per Ton (USD/ton)", "LTIFR", "LTIFR Color"], 4),
                     ("Achievement Gauges", "Gauge x2", ["Production Achievement %", "Sales Achievement %"], 3)]}),
    dict(no=2, name="Mining & Production Performance", audience="Mine manager, perencana tambang",
         slicers=["dim_date[year]", "dim_date[month_name]", "dim_mining_area[area_name]", "dim_pit[pit_name]", "dim_shift[shift_name]", "dim_coal_type[coal_type]"],
         q=["Area/pit mana yang paling produktif?", "Seberapa akurat rencana stripping ratio?", "Bagaimana efek musim hujan?"],
         rows={"A": [("Coal Production", K, ["Total Coal Production (ton)", "Production Achievement %"], 2),
                     ("Overburden Removal", K, ["Total Overburden (BCM)", "Overburden Achievement %"], 2),
                     ("Stripping Ratio", K, ["Stripping Ratio (BCM/ton)"], 2),
                     ("Mining Productivity", K, ["Mining Productivity (ton/hr)"], 2),
                     ("Avg Daily Production", K, ["Average Daily Production (ton)"], 2),
                     ("Equipment Utilization", K, ["Utilization of Availability %"], 2)],
               "B": [("Daily / Monthly Production Trend (bookmark toggle)", "Line chart", ["dim_date[date]", "Total Coal Production (ton)", "Cumulative Production (ton)"], 7),
                     ("Production Target vs Actual (bulanan)", "Clustered column + line", ["dim_date[year_month]", "Total Coal Production (ton)", "Production Target (ton)", "Production Variance (ton)"], 5)],
               "C": [("Production by Mining Area", "Bar chart", ["dim_mining_area[area_name]", "Total Coal Production (ton)", "Area Production Rank"], 3),
                     ("Production by Pit", "Bar chart (warna = Stripping Ratio)", ["dim_pit[pit_name]", "Total Coal Production (ton)", "Mining Productivity (ton/hr)", "Pit Productivity Rank"], 3),
                     ("Production by Shift", "Donut chart", ["dim_shift[shift_name]", "Total Coal Production (ton)"], 2),
                     ("Stripping Ratio Actual vs Plan", "Bar + marker", ["dim_pit[pit_name]", "Stripping Ratio (BCM/ton)", "dim_pit[strip_ratio_plan]"], 2),
                     ("Equipment Utilization by Type", "Clustered bar", ["dim_equipment[equipment_type]", "Physical Availability %", "Utilization of Availability %"], 2)]}),
    dict(no=3, name="Sales & Commercial Performance", audience="Commercial manager, direksi",
         slicers=["dim_date[year]", "dim_date[month_name]", "dim_customer[market]", "dim_coal_type[coal_type]", "dim_destination[region]"],
         q=["Apakah revenue ditentukan volume atau harga?", "Siapa pelanggan terbesar dan seberapa terkonsentrasi?", "Berapa selisih harga DMO vs ekspor?"],
         rows={"A": [("Sales Volume", K, ["Total Sales Volume (ton)", "Sales Achievement %"], 2),
                     ("Total Revenue", K, ["Total Revenue (USD)", "Revenue Achievement %"], 2),
                     ("Average Selling Price", K, ["Average Selling Price (USD/ton)", "Target ASP (USD/ton)"], 2),
                     ("Shipments", K, ["Shipment Count", "Average Shipment Size (ton)"], 2),
                     ("Export Revenue Share", K, ["Export Revenue Share %", "DMO Volume Share %"], 2),
                     ("Revenue Variance vs Target", K, ["Revenue Variance vs Target (USD)", "Revenue Volume Effect (USD)", "Revenue Price Effect (USD)"], 2)],
               "B": [("Revenue Trend & ASP", "Line and clustered column chart", ["dim_date[year_month]", "Total Revenue (USD)", "Average Selling Price (USD/ton)"], 6),
                     ("Sales Target vs Actual", "Clustered column + line", ["dim_date[year_month]", "Total Sales Volume (ton)", "Sales Target (ton)", "Sales Achievement %"], 6)],
               "C": [("Sales by Customer (Top 10)", "Bar chart", ["dim_customer[customer_name]", "Total Revenue (USD)", "Customer Contribution %"], 4),
                     ("Sales by Coal Type", "Stacked column", ["dim_date[year_month]", "dim_coal_type[coal_type]", "Total Sales Volume (ton)"], 2),
                     ("Sales by Destination", "Filled map / bar per negara", ["dim_destination[country]", "Total Sales Volume (ton)"], 3),
                     ("Sales Performance Ranking", "Table", ["Customer Revenue Rank", "dim_customer[customer_name]", "Total Sales Volume (ton)", "Total Revenue (USD)", "Average Selling Price (USD/ton)"], 3)]}),
    dict(no=4, name="Operational Cost & Financial Performance", audience="CFO, controller, COO",
         slicers=["dim_date[year]", "dim_date[month_name]", "dim_mining_area[area_name]", "dim_cost_category[cost_category]"],
         q=["Faktor apa yang menaikkan biaya?", "Berapa biaya per ton?", "Apakah biaya sesuai budget?"],
         rows={"A": [("Total Operational Cost", K, ["Total Operational Cost (USD)", "Operational Cost YoY %"], 2),
                     ("Cost per Ton", K, ["Cost per Ton (USD/ton)", "Cost per Ton YoY %"], 2),
                     ("Fuel Cost", K, ["Fuel Cost (USD)", "Cost Share %"], 2),
                     ("Maintenance Cost", K, ["Maintenance Cost (USD)"], 2),
                     ("Labor Cost", K, ["Labor Cost (USD)"], 2),
                     ("Hauling Cost", K, ["Hauling Cost (USD)"], 2)],
               "B": [("Monthly Cost Trend by Category", "Stacked column + line", ["dim_date[year_month]", "dim_cost_category[cost_category]", "Total Operational Cost (USD)", "Cost per Ton (USD/ton)"], 7),
                     ("Revenue vs Cost & Margin", "Clustered column + line", ["dim_date[year_month]", "Total Revenue (USD)", "Total Operational Cost (USD)", "Gross Margin %"], 5)],
               "C": [("Cost Breakdown", "Treemap", ["dim_cost_category[cost_category]", "Total Operational Cost (USD)", "Cost Share %"], 3),
                     ("Budget vs Actual by Category", "Clustered bar (warna = Cost Variance Color)", ["dim_cost_category[cost_category]", "Total Operational Cost (USD)", "Budget Cost (USD)", "Cost Variance %", "Cost Variance Color"], 5),
                     ("Profitability", "4 KPI card (2x2)", ["Gross Profit (USD)", "Gross Margin %", "Profit per Ton Sold (USD/ton)", "Break-even ASP (USD/ton)"], 4)]}),
    dict(no=5, name="Equipment, Inventory & HSE Performance", audience="Maintenance, logistik, HSE manager",
         slicers=["dim_date[year]", "dim_date[month_name]", "dim_mining_area[area_name]", "dim_equipment[equipment_type]", "dim_stockpile[stockpile_name]"],
         q=["Bagaimana efektivitas alat berat?", "Apakah stok stockpile optimal?", "Bagaimana tren keselamatan kerja?"],
         rows={"A": [("Physical Availability", K, ["Physical Availability %", "Availability Gap vs Target (pp)", "Availability Color"], 2),
                     ("Fuel Consumption", K, ["Total Fuel (L)", "Fuel Burn Rate (L/op hr)"], 2),
                     ("Closing Stock", K, ["Closing Stock (ton)", "Stock Level Status"], 2),
                     ("Off-Spec Samples", K, ["Off-Spec Sample %"], 2),
                     ("LTIFR", K, ["LTIFR", "LTIFR Target", "LTIFR Color"], 2),
                     ("Days Since Last LTI", K, ["Days Since Last LTI"], 2)],
               "B": [("Equipment Hours by Type", "Stacked bar", ["dim_equipment[equipment_type]", "Operating Hours", "Standby Hours", "Breakdown Hours", "PM Hours"], 4),
                     ("Inventory Movement", "Waterfall / line stok per stockpile", ["dim_date[year_month]", "Opening Stock (ton)", "Stock In (ton)", "Stock Out (ton)", "Closing Stock (ton)"], 4),
                     ("LTIFR Trend vs Target", "Line chart", ["dim_date[year_month]", "LTIFR", "LTIFR Target"], 4)],
               "C": [("Equipment Needing Attention", "Table (Top 10 terburuk)", ["Equipment Availability Rank (worst = 1)", "dim_equipment[equipment_code]", "Physical Availability %", "MTBF (hrs)", "Maintenance Cost per Operating Hour (USD/hr)"], 4),
                     ("Coal Quality by Type", "Table / clustered column", ["dim_coal_type[coal_type]", "Average GCV (kcal/kg GAR)", "Average Total Moisture (%)", "Average Ash (%)", "Average Sulphur (%)", "Off-Spec Sample %"], 4),
                     ("Incidents by Type", "Stacked column", ["dim_date[year_month]", "dim_incident_type[incident_type]", "Total Incidents", "Near Miss Count", "LTI Count"], 4)]}),
]

# ---------------------------------------------------------------- validasi
errors = []
FIELD_RE = re.compile(r"^((?:dim|fact)_\w+)\[(\w+)\]$")
for p in PAGES:
    for s in p["slicers"]:
        m = FIELD_RE.match(s)
        if not m or m[2] not in TABLES[m[1]]["cols"]:
            errors.append(f"slicer {s} tidak valid")
    for r, items in p["rows"].items():
        if sum(i[3] for i in items) != COLS:
            errors.append(f"hal {p['no']} baris {r}: total kolom {sum(i[3] for i in items)} != 12")
        for t, v, fields, sp in items:
            for f in fields:
                m = FIELD_RE.match(f)
                if m:
                    if m[1] not in TABLES or m[2] not in TABLES[m[1]]["cols"]:
                        errors.append(f"{t}: kolom {f} tidak ada")
                elif f not in MEAS:
                    errors.append(f"{t}: measure '{f}' tidak ada di pustaka DAX")
assert not errors, errors


def layout(page):
    out = []
    for r, items in page["rows"].items():
        y, h = ROW_Y[r]; c = 0
        for t, v, fields, sp in items:
            out.append(dict(row=r, title=t, vtype=v, fields=fields, x=x_of(c), y=y, w=w_of(sp), h=h)); c += sp
    return out

# ---------------------------------------------------------------- halaman pendukung (drill-through)
SUPPORT = [
    dict(key="pit", name="Pit Detail (drill-through)", drill=("dim_pit[pit_name]", "Pit Foxtrot"), slicers=[],
         rows={"A": [("Coal Production", K, ["Total Coal Production (ton)"], 2), ("Overburden Removal", K, ["Total Overburden (BCM)"], 2),
                     ("Stripping Ratio", K, ["Stripping Ratio (BCM/ton)", "dim_pit[strip_ratio_plan]"], 2), ("Mining Productivity", K, ["Mining Productivity (ton/hr)"], 2),
                     ("Avg Daily Production", K, ["Average Daily Production (ton)"], 2), ("Equipment Utilization", K, ["Utilization of Availability %"], 2)],
               "B": [("Monthly Production & Stripping Ratio", "Clustered column + line", ["dim_date[year_month]", "Total Coal Production (ton)", "Stripping Ratio (BCM/ton)"], 7),
                     ("Production by Shift", "Bar chart", ["dim_shift[shift_name]", "Total Coal Production (ton)"], 5)],
               "C": [("Equipment Assigned to Pit", "Table", ["dim_equipment[equipment_code]", "dim_equipment[equipment_type]", "Physical Availability %", "Utilization of Availability %", "MTBF (hrs)"], 6),
                     ("Equipment Hours by Type", "Stacked bar", ["dim_equipment[equipment_type]", "Operating Hours", "Standby Hours", "Breakdown Hours", "PM Hours"], 6)]}),
    dict(key="customer", name="Customer Detail (drill-through)", drill=("dim_customer[customer_name]", "Huadong Power Fuel Co."), slicers=[],
         rows={"A": [("Total Revenue", K, ["Total Revenue (USD)"], 2), ("Sales Volume", K, ["Total Sales Volume (ton)"], 2), ("Average Selling Price", K, ["Average Selling Price (USD/ton)"], 2),
                     ("Shipments", K, ["Shipment Count"], 2), ("Avg Shipment Size", K, ["Average Shipment Size (ton)"], 2), ("Customer Contribution", K, ["Customer Contribution %"], 2)],
               "B": [("Monthly Volume & ASP", "Line and clustered column chart", ["dim_date[year_month]", "Total Sales Volume (ton)", "Average Selling Price (USD/ton)"], 7),
                     ("Sales by Coal Type", "Donut chart", ["dim_coal_type[coal_type]", "Total Sales Volume (ton)"], 5)],
               "C": [("Sales by Destination", "Bar chart", ["dim_destination[destination_name]", "Total Sales Volume (ton)"], 6),
                     ("Recent Shipments", "Table", ["fact_sales[shipment_no]", "fact_sales[transaction_date]", "dim_coal_type[coal_type]", "fact_sales[volume_ton]", "fact_sales[price_per_ton_usd]", "fact_sales[revenue_usd]"], 6)]}),
    dict(key="equipment", name="Equipment Detail (drill-through)", drill=("dim_equipment[equipment_code]", "EX-018"), slicers=[],
         rows={"A": [("Physical Availability", K, ["Physical Availability %"], 2), ("Utilization of Availability", K, ["Utilization of Availability %"], 2),
                     ("Operating Hours", K, ["Operating Hours"], 2), ("Breakdown Hours", K, ["Breakdown Hours"], 2), ("MTBF", K, ["MTBF (hrs)"], 2), ("MTTR", K, ["MTTR (hrs)"], 2)],
               "B": [("Monthly Equipment Hours", "Stacked column", ["dim_date[year_month]", "Operating Hours", "Standby Hours", "Breakdown Hours", "PM Hours"], 7),
                     ("Monthly Maintenance Cost", "Clustered column", ["dim_date[year_month]", "Maintenance WO Cost (USD)"], 5)],
               "C": [("Work Orders", "Table", ["fact_maintenance[wo_number]", "fact_maintenance[transaction_date]", "fact_maintenance[wo_type]", "fact_maintenance[downtime_hrs]", "fact_maintenance[maintenance_cost_usd]"], 7),
                     ("Fuel Consumption", "Column + line", ["dim_date[year_month]", "Total Fuel (L)", "Fuel Burn Rate (L/op hr)"], 5)]}),
]
TOOLTIPS = [dict(key="tt_prod", name="Production Tooltip", fields=["Total Coal Production (ton)", "Production Target (ton)", "Production Variance (ton)", "Coal Production MoM %", "Coal Production YoY %"]),
            dict(key="tt_cost", name="Cost Tooltip", fields=["Total Operational Cost (USD)", "Budget Cost (USD)", "Cost Variance %", "Cost Share %"])]
for sp in SUPPORT:
    m = FIELD_RE.match(sp["drill"][0]); assert m[2] in TABLES[m[1]]["cols"]
    for r, items in sp["rows"].items():
        assert sum(i[3] for i in items) == COLS, sp["key"]
        for t, v, fields, spn in items:
            for f in fields:
                mm = FIELD_RE.match(f)
                if mm: assert mm[1] in TABLES and mm[2] in TABLES[mm[1]]["cols"], f
                else: assert f in MEAS, f
for tp in TOOLTIPS:
    for f in tp["fields"]: assert f in MEAS, f
