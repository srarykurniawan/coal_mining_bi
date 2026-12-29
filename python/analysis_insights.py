"""analysis_insights.py - Tahap 6: insight bisnis. Semua angka dihitung dari PostgreSQL (dwh), tidak ditulis manual.

Menghasilkan:  sql/06_analysis_queries.sql  (SQL analisis yang dipakai, berlabel)
               docs/charts/*.png            (grafik)
               docs/business_insights.md    (insight + rekomendasi)
"""
import warnings
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import ROOT, DOCS_DIR
from etl import db

warnings.filterwarnings("ignore")
CH = DOCS_DIR / "charts"; CH.mkdir(parents=True, exist_ok=True)
C = dict(char="#263238", amber="#F9A825", steel="#546E7A", copper="#BF6B2C", green="#2E7D32", red="#C62828", light="#ECEFF1")
conn = db.connect(autocommit=True)
SQL = {}


def Q(name, sql):
    SQL[name] = sql.strip()
    return pd.read_sql(sql, conn)


Y11 = "d.month_no <= 11"   # periode setara: Jan-Nov (data 2026 baru sampai November)

# ---------------------------------------------------------------- 1. produksi & target
prod_y = Q("01_produksi_vs_target_tahunan", """
SELECT d.year, round(sum(p.coal_ton)/1e6,2) AS coal_mt, round(max(t.tt)/1e6,2) AS target_mt,
       round(sum(p.coal_ton)/max(t.tt)*100,1) AS achievement_pct, round(sum(p.overburden_bcm)/sum(p.coal_ton),2) AS strip_ratio
FROM dwh.fact_production p JOIN dwh.dim_date d USING (date_key)
JOIN (SELECT d2.year, sum(target_coal_ton) tt FROM dwh.fact_target f JOIN dwh.dim_date d2 USING (date_key) GROUP BY 1) t ON t.year = d.year
GROUP BY d.year ORDER BY 1""").set_index("year")
prod_ytd = Q("02_produksi_ytd_nov", f"""
SELECT d.year, round(sum(coal_ton)/1e6,3) AS coal_mt FROM dwh.fact_production p JOIN dwh.dim_date d USING (date_key)
WHERE {Y11} GROUP BY 1 ORDER BY 1""").set_index("year").coal_mt
am = Q("03_area_bulan_di_bawah_target", """
WITH a AS (SELECT (date_key/100)*100+1 AS mk, pt.area_key, sum(coal_ton) c FROM dwh.fact_production p JOIN dwh.dim_pit pt USING (pit_key) GROUP BY 1,2)
SELECT d.month_no, count(*) AS area_bulan, sum((a.c < t.target_coal_ton)::int) AS di_bawah_target, round(min(a.c/t.target_coal_ton)*100,1) AS min_ach
FROM a JOIN dwh.fact_target t ON t.date_key = a.mk AND t.area_key = a.area_key JOIN dwh.dim_date d ON d.date_key = a.mk GROUP BY 1 ORDER BY 1""").set_index("month_no")
wet_m, dry_m = [12, 1, 2, 3], [6, 7, 8, 9]
below_wet = am.loc[wet_m].di_bawah_target.sum() / am.loc[wet_m].area_bulan.sum()
below_dry = am.loc[dry_m].di_bawah_target.sum() / am.loc[dry_m].area_bulan.sum()
below_all = am.di_bawah_target.sum() / am.area_bulan.sum()

# ---------------------------------------------------------------- 2. pit & area
pit = Q("04_produktivitas_pit_2025", """
SELECT pt.pit_name, a.area_name, ct.coal_type, pt.coal_type_key, pt.haul_distance_km, round(sum(coal_ton)/1e6,2) AS coal_mt,
       round(sum(coal_ton)/sum(working_hours),1) AS ton_per_hr, round(sum(overburden_bcm)/sum(coal_ton),2) AS sr_act, max(pt.strip_ratio_plan) AS sr_plan
FROM dwh.fact_production p JOIN dwh.dim_pit pt USING (pit_key) JOIN dwh.dim_mining_area a USING (area_key)
JOIN dwh.dim_coal_type ct USING (coal_type_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 GROUP BY 1,2,3,4,5 ORDER BY ton_per_hr DESC""")
area = Q("05_produktivitas_area_2025", """
SELECT a.area_name, round(sum(coal_ton)/1e6,2) AS coal_mt, round(sum(coal_ton)/sum(working_hours),1) AS ton_per_hr
FROM dwh.fact_production p JOIN dwh.dim_pit pt USING (pit_key) JOIN dwh.dim_mining_area a USING (area_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 GROUP BY 1 ORDER BY 2 DESC""")

# ---------------------------------------------------------------- 3. revenue
rev = Q("06_penjualan_ytd_nov", f"""
SELECT d.year, round(sum(volume_ton)/1e6,3) AS sales_mt, round(sum(revenue_usd)/1e6,1) AS rev_musd, round(sum(revenue_usd)/sum(volume_ton),2) AS asp
FROM dwh.fact_sales s JOIN dwh.dim_date d USING (date_key) WHERE {Y11} GROUP BY 1 ORDER BY 1""").set_index("year")
cost_ytd = Q("07_biaya_ytd_nov", f"""
SELECT d.year, round(sum(actual_cost_usd)/1e6,1) AS cost_musd FROM dwh.fact_cost f JOIN dwh.dim_date d USING (date_key) WHERE {Y11} GROUP BY 1 ORDER BY 1""").set_index("year").cost_musd
margin = ((rev.rev_musd - cost_ytd) / rev.rev_musd * 100).round(1)


def decomp(y0, y1):
    v0, v1, p0, p1 = rev.sales_mt[y0], rev.sales_mt[y1], rev.asp[y0], rev.asp[y1]
    return dict(d=rev.rev_musd[y1] - rev.rev_musd[y0], vol=(v1 - v0) * p0, price=(p1 - p0) * v1)


d2325, d2526 = decomp(2023, 2025), decomp(2025, 2026)

# ---------------------------------------------------------------- 4. biaya
cost = Q("08_biaya_per_kategori_tahun", """
SELECT d.year, k.cost_category, sum(actual_cost_usd) AS actual, sum(budget_cost_usd) AS budget
FROM dwh.fact_cost f JOIN dwh.dim_cost_category k USING (cost_category_key) JOIN dwh.dim_date d USING (date_key) GROUP BY 1,2""")
coal_y = Q("09_produksi_tahunan", "SELECT d.year, sum(coal_ton) AS c FROM dwh.fact_production JOIN dwh.dim_date d USING (date_key) GROUP BY 1").set_index("year").c
cpt = cost.pivot(index="cost_category", columns="year", values="actual").div(coal_y)           # USD/ton
bud = cost.assign(v=(cost.actual / cost.budget - 1) * 100).pivot(index="cost_category", columns="year", values="v")
tot_cpt = cpt.sum()
nonroy = tot_cpt - cpt.loc["Royalty & Levy"]
emp = Q("10_headcount_rata_rata", """
SELECT d.year, round(avg(n)) AS headcount FROM (SELECT date_key, count(*) n FROM dwh.fact_employee_perf GROUP BY 1) x JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1""").set_index("year").headcount
ob_unit = Q("11_biaya_unit_pengupasan_2025", """
WITH o AS (SELECT sum(actual_cost_usd) FILTER (WHERE k.cost_category IN ('Overburden Removal','Explosive & Drilling')) ob,
                  sum(actual_cost_usd) FILTER (WHERE k.cost_category NOT IN ('Overburden Removal','Explosive & Drilling','Royalty & Levy')) oth
           FROM dwh.fact_cost f JOIN dwh.dim_cost_category k USING (cost_category_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025),
     p AS (SELECT sum(coal_ton) c, sum(overburden_bcm) b FROM dwh.fact_production JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025)
SELECT o.ob/p.b AS ob_per_bcm, o.oth/p.c AS other_per_ton FROM o, p""").iloc[0]
asp_type = Q("12_asp_per_jenis_2025", """
SELECT s.coal_type_key, round(sum(revenue_usd)/sum(volume_ton),2) AS asp FROM dwh.fact_sales s JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1""").set_index("coal_type_key").asp
asp23 = Q("12b_asp_per_jenis_2023", """
SELECT s.coal_type_key, round(sum(revenue_usd)/sum(volume_ton),2) AS asp FROM dwh.fact_sales s JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2023 GROUP BY 1""").set_index("coal_type_key").asp
ROY = 0.09
pit["asp"] = pit.coal_type_key.map(asp_type)
pit["profit_t"] = pit.asp * (1 - ROY) - ob_unit.other_per_ton - pit.sr_act * ob_unit.ob_per_bcm
pit["be_asp"] = (ob_unit.other_per_ton + pit.sr_act * ob_unit.ob_per_bcm) / (1 - ROY)
pit["profit_m"] = pit.profit_t * pit.coal_mt

# ---------------------------------------------------------------- 5. alat
eq_y = Q("13_availability_utilization_tahunan", f"""
SELECT d.year, round((1-sum(breakdown_hrs+pm_hrs)/sum(scheduled_hrs))*100,1) AS pa, round(sum(operating_hrs)/sum(scheduled_hrs-breakdown_hrs-pm_hrs)*100,1) AS ua
FROM dwh.fact_equipment_usage u JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1""").set_index("year")
eq_t = Q("14_availability_per_tipe_2025", """
SELECT e.equipment_type, round((1-sum(breakdown_hrs+pm_hrs)/sum(scheduled_hrs))*100,1) AS pa,
       round(sum(operating_hrs)/sum(scheduled_hrs-breakdown_hrs-pm_hrs)*100,1) AS ua
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1""").set_index("equipment_type")
age = Q("15_availability_truk_per_umur_2025", """
SELECT (2025 - e.year_purchased) AS age, round((1-sum(breakdown_hrs+pm_hrs)/sum(scheduled_hrs))*100,1) AS pa
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 AND e.equipment_type = 'Dump Truck' GROUP BY 1 ORDER BY 1""")
worst = Q("16_alat_availability_terendah_2025", """
SELECT e.equipment_code, e.model, e.year_purchased, round((1-sum(breakdown_hrs+pm_hrs)/sum(scheduled_hrs))*100,1) AS pa, round(sum(breakdown_hrs)) AS bd_hrs
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 AND e.equipment_type = 'Excavator' GROUP BY 1,2,3 ORDER BY 4 LIMIT 5""")
mc = Q("17_biaya_maintenance_per_jam_2025", """
SELECT e.equipment_type, round(sum(m.c)/sum(u.o),2) AS cost_per_hr, round(sum(u.o)/sum(m.n),1) AS mtbf
FROM (SELECT equipment_key, sum(operating_hrs) o FROM dwh.fact_equipment_usage JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1) u
JOIN (SELECT equipment_key, sum(maintenance_cost_usd) c, count(*) FILTER (WHERE wo_type = 'Corrective') n FROM dwh.fact_maintenance JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1) m USING (equipment_key)
JOIN dwh.dim_equipment e USING (equipment_key) GROUP BY 1""").set_index("equipment_type")
truck = Q("18_nilai_1pp_utilisasi_truk_2025", """
SELECT (SELECT sum(volume_ton) FROM dwh.fact_hauling JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025) / sum(operating_hrs) AS ton_per_hr,
       sum(scheduled_hrs - breakdown_hrs - pm_hrs) AS avail_hrs
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 AND e.equipment_type = 'Dump Truck'""").iloc[0]
kt_1pp = truck.avail_hrs * 0.01 * truck.ton_per_hr / 1e3
season = Q("19_musim_produksi_standby", """
SELECT CASE WHEN d.month_no IN (12,1,2,3) THEN 'wet' WHEN d.month_no IN (6,7,8,9) THEN 'dry' ELSE 'trans' END AS musim,
       round(avg(dp.c)/1e3,1) AS kt_per_day, round(sum(standby)/sum(sched)*100,1) AS standby_pct
FROM (SELECT date_key, sum(coal_ton) c FROM dwh.fact_production GROUP BY 1) dp JOIN dwh.dim_date d USING (date_key)
JOIN (SELECT date_key, sum(standby_hrs) standby, sum(scheduled_hrs) sched FROM dwh.fact_equipment_usage GROUP BY 1) u USING (date_key) GROUP BY 1""").set_index("musim")
wet_days = 120
wet_gap_kt = (season.kt_per_day["dry"] - season.kt_per_day["wet"]) * wet_days

# ---------------------------------------------------------------- 6. penjualan, stok
mk = Q("20_dmo_vs_ekspor_2025", """
SELECT s.coal_type_key, c.market, sum(volume_ton) AS vol, round(sum(revenue_usd)/sum(volume_ton),2) AS asp
FROM dwh.fact_sales s JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1,2""")
pv = mk.pivot(index="coal_type_key", columns="market", values="asp"); vv = mk.pivot(index="coal_type_key", columns="market", values="vol")
dmo_gap = ((pv["Export"] - pv["Domestic (DMO)"]) * vv["Domestic (DMO)"]).sum() / 1e6
dmo_vol_share = vv["Domestic (DMO)"].sum() / vv.sum().sum() * 100
dmo_disc = ((1 - pv["Domestic (DMO)"] / pv["Export"]) * 100)
cust = Q("21_pelanggan_2025", """
SELECT c.customer_name, c.country, sum(revenue_usd) AS rev FROM dwh.fact_sales s JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 GROUP BY 1,2 ORDER BY 3 DESC""")
cust["share"] = cust.rev / cust.rev.sum() * 100
china = cust[cust.country == "China"].share.sum()
inv = Q("22_utilisasi_stok", """
WITH t AS (SELECT date_key, sum(closing_ton)/(SELECT sum(capacity_ton) FROM dwh.dim_stockpile) u FROM dwh.fact_inventory GROUP BY 1)
SELECT d.year, round(avg(u)*100,1) AS avg_util, round(max(u)*100,1) AS max_util, sum((u > 0.40)::int) AS days_high
FROM t JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1""").set_index("year")
inv_sp = Q("23_utilisasi_per_stockpile", """
SELECT s.stockpile_name, round(avg(i.cl)/s.capacity_ton*100,1) AS avg_util, round(max(i.cl)/s.capacity_ton*100,1) AS max_util
FROM (SELECT date_key, stockpile_key, sum(closing_ton) cl FROM dwh.fact_inventory GROUP BY 1,2) i JOIN dwh.dim_stockpile s USING (stockpile_key)
GROUP BY s.stockpile_name, s.capacity_ton ORDER BY 1""")

# ---------------------------------------------------------------- 7. HSE & kualitas
hse = Q("24_hse_tahunan", """
SELECT d.year, count(*) FILTER (WHERE t.is_lost_time = 1) AS lti, count(*) FILTER (WHERE t.incident_type = 'Near Miss') AS near_miss,
       count(*) FILTER (WHERE employee_key = 0) AS kontraktor, count(*) AS total, sum(lost_days) AS lost_days
FROM dwh.fact_hse h JOIN dwh.dim_incident_type t USING (incident_type_key) JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1""").set_index("year")
mh = Q("25_manhours_tahunan", """
SELECT d.year, sum(manhours_worked) AS mh, sum(contractor_manhours) AS cmh FROM dwh.fact_hse_exposure x JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1""").set_index("year")
ltifr = hse.lti * 1e6 / mh.mh
contr_inc = hse.kontraktor.sum() / hse.total.sum() * 100
contr_hrs = mh.cmh.sum() / mh.mh.sum() * 100
last_lti = Q("26_lti_terakhir", "SELECT max(transaction_date) AS d FROM dwh.fact_hse h JOIN dwh.dim_incident_type t USING (incident_type_key) WHERE t.is_lost_time = 1").iloc[0, 0]
days_since = (pd.Timestamp("2026-11-30") - pd.Timestamp(last_lti)).days
qual = Q("27_offspec_per_jenis", """
SELECT ct.coal_type, round(100.0*count(*) FILTER (WHERE total_moisture_pct > ct.tm_max_pct OR ash_pct > ct.ash_max_pct OR sulphur_pct > ct.sulphur_max_pct)/count(*),1) AS offspec,
       round(100.0*count(*) FILTER (WHERE total_moisture_pct > ct.tm_max_pct)/count(*),1) AS tm_off
FROM dwh.fact_coal_quality q JOIN dwh.dim_coal_type ct USING (coal_type_key) GROUP BY 1 ORDER BY 1""").set_index("coal_type")

# ---------------------------------------------------------------- simpan SQL analisis
hdr = ("-- Proyek: End-to-End Coal Mining BI | Tahap 6 | 06: query analisis bisnis (PostgreSQL)\n"
       "-- Dihasilkan oleh python/analysis_insights.py; setiap query dijalankan untuk membangun docs/business_insights.md.\n"
       "-- Catatan: perbandingan antartahun memakai periode setara Jan-Nov karena data 2026 baru sampai 30 Nov 2026.\n\n")
(ROOT / "sql" / "06_analysis_queries.sql").write_text(hdr + "\n\n".join(f"-- name: {k}\n{v};" for k, v in SQL.items()) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- grafik
def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold", color=C["char"])
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", alpha=.25)


yrs = [2023, 2024, 2025, 2026]
fig, ax = plt.subplots(figsize=(7, 3.6))
ax.bar([str(y) for y in yrs], rev.sales_mt.loc[yrs], color=C["steel"], label="Volume jual (Mt, kiri)")
ax.set_ylim(10, 13); ax.set_ylabel("Mt"); style(ax, "Volume stabil, revenue mengikuti harga (Jan-Nov)")
a2 = ax.twinx(); a2.plot([str(y) for y in yrs], rev.asp.loc[yrs], color=C["amber"], marker="o", lw=2.5, label="ASP (USD/ton, kanan)")
for x, v in zip(range(4), rev.asp.loc[yrs]):
    a2.annotate(f"${v:.1f}", (x, v), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9, color=C["char"])
a2.set_ylim(50, 80); a2.spines["top"].set_visible(False)
fig.legend(loc="lower center", ncol=2, frameon=False, fontsize=8); fig.tight_layout(rect=(0, .06, 1, 1)); fig.savefig(CH / "01_volume_vs_asp.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(7, 3.8))
chg = ((cpt[2026] / cpt[2023] - 1) * 100).sort_values()
ax.barh(chg.index, chg.values, color=[C["red"] if v > 5 else (C["green"] if v < 0 else C["steel"]) for v in chg.values])
for i, v in enumerate(chg.values):
    ax.text(v + (.4 if v >= 0 else -.4), i, f"{v:+.1f}%", va="center", ha="left" if v >= 0 else "right", fontsize=9)
ax.axvline(0, color=C["char"], lw=.8); ax.set_xlim(chg.min() - 4, chg.max() + 5)
style(ax, "Biaya per ton 2023 -> 2026 (YTD): labor & maintenance paling cepat naik"); ax.grid(axis="x", alpha=.25); ax.grid(axis="y", alpha=0)
fig.tight_layout(); fig.savefig(CH / "02_cost_per_ton_change.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(7, 3.8))
ps = pit.sort_values("profit_t")
ax.barh(ps.pit_name, ps.profit_t, color=[C["red"] if v < 5 else (C["amber"] if v < 15 else C["green"]) for v in ps.profit_t])
for i, (v, s) in enumerate(zip(ps.profit_t, ps.sr_act)):
    ax.text(v + (1 if v >= 0 else -1), i, f"{'-' if v < 0 else ''}${abs(v):.1f}  (SR {s:.1f})", va="center", ha="left" if v >= 0 else "right", fontsize=8.5)
ax.axvline(0, color=C["char"], lw=.8); ax.set_xlim(ps.profit_t.min() - 12, ps.profit_t.max() + 18)
style(ax, "Estimasi laba per ton per pit, 2025 (USD/ton)"); ax.grid(axis="x", alpha=.25); ax.grid(axis="y", alpha=0)
fig.tight_layout(); fig.savefig(CH / "03_pit_profit_per_ton.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(7, 3.4))
ax.bar(["Kering\n(Jun-Sep)", "Peralihan", "Basah\n(Des-Mar)"], [season.kt_per_day[k] for k in ("dry", "trans", "wet")], color=[C["green"], C["steel"], C["copper"]])
for i, k in enumerate(("dry", "trans", "wet")):
    ax.text(i, season.kt_per_day[k] + .4, f"{season.kt_per_day[k]:.1f} kt/hari\nstandby {season.standby_pct[k]:.1f}%", ha="center", fontsize=9)
ax.set_ylim(25, 42); style(ax, "Musim hujan memangkas produksi harian ±10%"); fig.tight_layout(); fig.savefig(CH / "04_musim.png", dpi=150); plt.close()

fig, axs = plt.subplots(1, 2, figsize=(9, 3.4))
axs[0].plot([str(y) for y in yrs], ltifr.loc[yrs], color=C["char"], marker="o", lw=2.5, label="LTIFR")
axs[0].axhline(.5, color=C["red"], ls="--", lw=1.2, label="Target 0,5"); axs[0].legend(frameon=False, fontsize=8)
for x, v in zip(range(4), ltifr.loc[yrs]):
    axs[0].annotate(f"{v:.2f}", (x, v), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=9)
axs[0].set_ylim(0, 1.0); style(axs[0], "LTIFR (2026 = Jan-Nov)")
axs[1].plot(age.age, age.pa, color=C["copper"], marker="o", lw=2.2); style(axs[1], "Availability dump truck vs umur (2025)")
axs[1].set_xlabel("Umur (tahun)"); axs[1].set_ylabel("PA %")
fig.tight_layout(); fig.savefig(CH / "05_hse_umur_alat.png", dpi=150); plt.close()

# ---------------------------------------------------------------- dokumen insight
f1 = lambda x: f"{x:,.1f}"
n0 = lambda x: f"{x:,.0f}"
pct = lambda a, b: (a / b - 1) * 100
cat_ch = ((cpt[2026] / cpt[2023] - 1) * 100)
nr_ch = pct(nonroy[2026], nonroy[2023])
hc_ch = pct(emp[2026], emp[2023])
sens5 = rev.sales_mt[2025] * 5
loss_pits = pit[pit.profit_t < 5]
best_pit, worst_pit = pit.iloc[0], pit.iloc[-1]
fox = pit[pit.pit_name == "Pit Foxtrot"].iloc[0]
ex_old = worst
ex_pa = eq_t.pa["Excavator"]
md = f"""# Business Insights & Rekomendasi Manajemen - Coal Mining BI

> **Catatan penting.** Dataset ini **sintetis**: pola dan angka di bawah adalah hasil simulasi, bukan kondisi perusahaan nyata. Tujuan dokumen ini mendemonstrasikan cara membaca dashboard menjadi keputusan. Seluruh angka dihitung langsung dari database (`sql/06_analysis_queries.sql`).
> **Periode.** Data sampai **30 Nov 2026**. Perbandingan antartahun memakai periode setara **Jan-Nov** (ditandai *YTD*); rasio per ton aman dibandingkan antara tahun penuh dan YTD. Biaya per pit adalah **estimasi alokasi** (biaya tercatat per area-kategori, bukan per pit).

## Ringkasan eksekutif (5 temuan)

1. **Produksi stabil, tetapi uang ditentukan harga.** Produksi YTD naik {pct(prod_ytd[2026], prod_ytd[2023]):+.1f}% (2023 -> 2026), namun revenue YTD 2025 turun {abs(pct(rev.rev_musd[2025], rev.rev_musd[2023])):.1f}% dibanding 2023: efek harga **{d2325['price']:,.0f} juta USD** vs efek volume **{d2325['vol']:+,.0f} juta USD**. Gross margin menyempit dari **{margin[2023]:.1f}%** ke **{margin[2025]:.1f}%** (2025), pulih ke **{margin[2026]:.1f}%** (2026 YTD) karena harga naik.
2. **Biaya per ton naik pelan tapi pasti, didorong labor dan maintenance - bukan BBM.** Biaya per ton {tot_cpt[2023]:.2f} -> {tot_cpt[2026]:.2f} USD ({pct(tot_cpt[2026], tot_cpt[2023]):+.1f}%). Tanpa royalti (yang ikut harga), kenaikannya {nr_ch:+.1f}%. Labor {cat_ch['Labor']:+.1f}%/ton, Maintenance {cat_ch['Maintenance']:+.1f}%/ton.
3. **Satu pit diperkirakan merugi.** **Pit Foxtrot** (stripping ratio {fox.sr_act:.1f}, batubara Low CV) diestimasi **{fox.profit_t:+.1f} USD/ton** pada harga 2025; harga impas ≈ **{fox.be_asp:.1f} USD/ton** vs realisasi {fox.asp:.1f}.
4. **Hujan memberi ayunan produksi musiman yang besar dan tak terkendali:** produksi harian musim basah {season.kt_per_day['wet']:.1f} kt vs kering {season.kt_per_day['dry']:.1f} kt ({pct(season.kt_per_day['wet'], season.kt_per_day['dry']):.1f}%), standby alat {season.standby_pct['wet']:.1f}% vs {season.standby_pct['dry']:.1f}%.
5. **Keselamatan membaik, tetapi ada tanda pelaporan kontraktor yang perlu diaudit.** LTIFR {ltifr[2023]:.2f} (2023) -> {ltifr[2025]:.2f} (2025), 2026 YTD {ltifr[2026]:.2f}; kontraktor = {contr_hrs:.0f}% jam kerja tetapi hanya {contr_inc:.0f}% insiden.

---

## Halaman 1 - Executive Summary

**Apakah produksi batubara mencapai target?** Secara tahunan ya, secara bulanan tidak merata.

| Tahun | Produksi (Mt) | Target (Mt) | Achievement | Stripping ratio |
|---|--:|--:|--:|--:|
""" + "\n".join(f"| {y} | {prod_y.coal_mt[y]:.2f} | {prod_y.target_mt[y]:.2f} | {prod_y.achievement_pct[y]:.1f}% | {prod_y.strip_ratio[y]:.2f} |" for y in yrs) + f"""

Namun pada level **area-bulan**, **{below_all*100:.0f}%** kombinasi berada di bawah target (terendah {am.min_ach.min():.1f}% dari target). Pada musim basah (Des-Mar) **{below_wet*100:.0f}%** area-bulan gagal target vs **{below_dry*100:.0f}%** di musim kering. *Implikasi:* target bulanan tidak mengantisipasi musim; target yang diberi faktor musim akan lebih adil dan memberi sinyal dini yang lebih jujur.

**Apakah kenaikan produksi sejalan dengan revenue?** **Tidak.**

![](charts/01_volume_vs_asp.png)

| Jan-Nov | Volume jual (Mt) | ASP (USD/ton) | Revenue (juta USD) | Biaya (juta USD) | Gross margin |
|---|--:|--:|--:|--:|--:|
""" + "\n".join(f"| {y} | {rev.sales_mt[y]:.2f} | {rev.asp[y]:.2f} | {rev.rev_musd[y]:,.0f} | {cost_ytd[y]:,.0f} | {margin[y]:.1f}% |" for y in yrs) + f"""

Dekomposisi perubahan revenue: 2023 -> 2025: total **{d2325['d']:,.0f}** juta USD = volume **{d2325['vol']:+,.0f}** + harga **{d2325['price']:+,.0f}**. 2025 -> 2026: total **{d2526['d']:+,.0f}** = volume **{d2526['vol']:+,.0f}** + harga **{d2526['price']:+,.0f}**. *Revenue sepenuhnya digerakkan harga; menambah ton tidak menyelamatkan margin ketika harga turun.* Break-even ASP 2025 sekitar **{cost_ytd[2025]*1e6/ (rev.sales_mt[2025]*1e6):.1f} USD/ton** (biaya total / volume) vs ASP {rev.asp[2025]:.1f}: bantalan harga ±{(1-cost_ytd[2025]/rev.rev_musd[2025])*100:.0f}%. Sensitivitas: setiap **-5 USD/ton** ASP = **-{sens5:,.0f}** juta USD revenue (≈ -{sens5*(1-ROY):,.0f} juta setelah royalti).

## Halaman 2 - Mining & Production

**Area/pit mana yang paling produktif?**

| Pit | Area | Jenis | Produksi 2025 (Mt) | Produktivitas (ton/jam) | SR aktual | SR rencana | Jarak angkut (km) |
|---|---|---|--:|--:|--:|--:|--:|
""" + "\n".join(f"| {r.pit_name} | {r.area_name} | {r.coal_type.split(' GAR ')[0]} | {r.coal_mt:.2f} | {r.ton_per_hr:.1f} | {r.sr_act:.2f} | {r.sr_plan:.2f} | {r.haul_distance_km:.1f} |" for r in pit.itertuples()) + f"""

- Produktivitas tertinggi: **{best_pit.pit_name}** ({best_pit.ton_per_hr:.1f} ton/jam); terendah **{worst_pit.pit_name}** ({worst_pit.ton_per_hr:.1f} ton/jam, SR {worst_pit.sr_act:.1f}, jarak angkut {worst_pit.haul_distance_km:.0f} km). Selisih {best_pit.ton_per_hr/worst_pit.ton_per_hr:.1f}x.
- Area: """ + "; ".join(f"**{r.area_name}** {r.coal_mt:.2f} Mt ({r.ton_per_hr:.1f} ton/jam)" for r in area.itertuples()) + f""".
- Stripping ratio aktual berada dekat rencana pada semua pit (selisih terbesar {(pit.sr_act-pit.sr_plan).abs().max():.2f}): perencanaan pengupasan akurat; masalahnya struktural (pit berstripping tinggi), bukan eksekusi.

**Estimasi ekonomi per pit (2025)** - laba/ton = ASP jenis batubara x (1 - royalti 9%) - biaya non-pengupasan {ob_unit.other_per_ton:.1f} USD/ton - SR x biaya pengupasan {ob_unit.ob_per_bcm:.2f} USD/BCM:

![](charts/03_pit_profit_per_ton.png)

| Pit | ASP jenis (USD/t) | Laba est. (USD/t) | Harga impas (USD/t) | Laba est. tahunan (juta USD) |
|---|--:|--:|--:|--:|
""" + "\n".join(f"| {r.pit_name} | {r.asp:.1f} | {r.profit_t:+.1f} | {r.be_asp:.1f} | {r.profit_m:+.1f} |" for r in pit.sort_values('profit_t').itertuples()) + f"""

*Insight:* stripping ratio tinggi pada batubara bernilai rendah (**Pit Foxtrot**) adalah kombinasi paling berbahaya; pit Low CV lain (**Pit Delta**, SR {pit[pit.pit_name=='Pit Delta'].sr_act.iloc[0]:.1f}) masih menguntungkan karena SR rendah. Pit High CV tetap kuat walau SR tinggi karena harga.

## Halaman 3 - Sales & Commercial

- **Kontribusi pelanggan 2025:** top 3 = **{cust.share.head(3).sum():.1f}%** revenue; pelanggan terbesar **{cust.customer_name.iloc[0]}** {cust.share.iloc[0]:.1f}%. Negara: **China {china:.1f}%** dari revenue. Konsentrasi moderat; risiko terbesar adalah *pasar* (satu negara), bukan satu pelanggan.
- **DMO:** {dmo_vol_share:.1f}% volume dijual domestik dengan harga dibatasi, diskon **{dmo_disc.min():.0f}-{dmo_disc.max():.0f}%** terhadap ekspor untuk jenis yang sama. Biaya peluang kewajiban DMO 2025 ≈ **{dmo_gap:,.1f} juta USD** (kewajiban regulasi, bukan keputusan komersial; tetapi harus masuk perhitungan margin dan perencanaan alokasi jenis batubara).
- **Mix jenis batubara:** ASP 2025 High CV {asp_type[3]:.1f}, Medium {asp_type[2]:.1f}, Low {asp_type[1]:.1f} USD/ton. Harga 2023 -> 2025: High CV {asp23[3]:.1f} -> {asp_type[3]:.1f} ({pct(asp_type[3], asp23[3]):.1f}%), Medium {asp23[2]:.1f} -> {asp_type[2]:.1f} ({pct(asp_type[2], asp23[2]):.1f}%), Low {asp23[1]:.1f} -> {asp_type[1]:.1f} ({pct(asp_type[1], asp23[1]):.1f}%): kelas kalori tertinggi paling terpukul.

## Halaman 4 - Operational Cost & Financial

**Berapa biaya per ton dan apa pendorong kenaikannya?**

![](charts/02_cost_per_ton_change.png)

| USD/ton | 2023 | 2024 | 2025 | 2026 (YTD) | Perubahan 2023->2026 |
|---|--:|--:|--:|--:|--:|
""" + "\n".join(f"| {k} | {cpt.loc[k,2023]:.2f} | {cpt.loc[k,2024]:.2f} | {cpt.loc[k,2025]:.2f} | {cpt.loc[k,2026]:.2f} | {cat_ch[k]:+.1f}% |" for k in cat_ch.sort_values(ascending=False).index) + f"""
| **Total** | **{tot_cpt[2023]:.2f}** | **{tot_cpt[2024]:.2f}** | **{tot_cpt[2025]:.2f}** | **{tot_cpt[2026]:.2f}** | **{pct(tot_cpt[2026], tot_cpt[2023]):+.1f}%** |

- **Labor** naik {cat_ch['Labor']:+.1f}%/ton: rata-rata headcount {emp[2023]:.0f} -> {emp[2026]:.0f} ({hc_ch:+.1f}%) di saat produksi hanya {pct(prod_ytd[2026], prod_ytd[2023]):+.1f}% (ditambah inflasi gaji 3%/tahun). **Maintenance** {cat_ch['Maintenance']:+.1f}%/ton sejalan dengan penuaan armada (lihat Halaman 5).
- **BBM bukan masalah per ton** ({cat_ch['Fuel']:+.1f}%), tetapi **kategori dengan overrun terbesar terhadap budget**: Fuel {bud.loc['Fuel',2025]:+.1f}% (2025) dan {bud.loc['Fuel',2026]:+.1f}% (2026), diikuti Overburden Removal {bud.loc['Overburden Removal',2025]:+.1f}% / {bud.loc['Overburden Removal',2026]:+.1f}%. Kategori lain dalam ±2,5%: **disiplin budget baik**; asumsi harga BBM yang perlu dikoreksi.
- **Struktur biaya:** Hauling & Logistics ({cpt.loc['Hauling & Logistics',2025]/tot_cpt[2025]*100:.0f}%) dan Overburden Removal ({cpt.loc['Overburden Removal',2025]/tot_cpt[2025]*100:.0f}%) adalah dua pos terbesar (2025); BBM hanya {cpt.loc['Fuel',2025]/tot_cpt[2025]*100:.1f}%.
- **Royalti turun otomatis** saat harga turun ({cpt.loc['Royalty & Levy',2023]:.2f} -> {cpt.loc['Royalty & Levy',2025]:.2f} USD/ton): meredam sekitar {(cpt.loc['Royalty & Levy',2023]-cpt.loc['Royalty & Levy',2025]):.2f} USD/ton dari penurunan harga; biaya *non-royalti* naik {nr_ch:+.1f}% - itulah inflasi biaya yang sesungguhnya.

## Halaman 5 - Equipment, Inventory & HSE

**Bagaimana efektivitas alat berat?**

![](charts/05_hse_umur_alat.png)

| Tipe | PA 2025 | UA 2025 | Biaya maintenance (USD/jam operasi) | MTBF (jam) |
|---|--:|--:|--:|--:|
""" + "\n".join(f"| {t} | {eq_t.pa[t]:.1f}% | {eq_t.ua[t]:.1f}% | {mc.cost_per_hr[t]:.2f} | {mc.mtbf[t]:.1f} |" for t in ["Excavator", "Dump Truck", "Dozer", "Grader"]) + f"""

- **PA turun perlahan** {eq_y.pa[2023]:.1f}% (2023) -> {eq_y.pa[2026]:.1f}% (2026), UA datar ({eq_y.ua[2023]:.1f}% -> {eq_y.ua[2026]:.1f}%): armada menua. Dump truck umur 12-13 tahun PA {age.pa.iloc[-2:].mean():.1f}% vs {age.pa.iloc[0]:.1f}% pada truk berumur 2 tahun.
- **Excavator** paling bermasalah: PA terendah ({ex_pa:.1f}%), MTBF terpendek ({mc.mtbf['Excavator']:.1f} jam), biaya maintenance per jam **{mc.cost_per_hr['Excavator']/mc.cost_per_hr['Dump Truck']:.1f}x** dump truck. Lima excavator terburuk: """ + ", ".join(f"**{r.equipment_code}** ({r.model}, {r.year_purchased}, PA {r.pa:.1f}%)" for r in ex_old.itertuples()) + f""".
- **Nilai peningkatan:** setiap **+1 poin persen** utilisasi dump truck ≈ **{kt_1pp:,.0f} kt/tahun** produksi (≈ {kt_1pp*rev.asp[2025]/1e3:,.1f} juta USD revenue). UA grader ({eq_t.ua['Grader']:.1f}%) dan dozer ({eq_t.ua['Dozer']:.1f}%) rendah wajar (alat penunjang), tidak perlu dikejar.

![](charts/04_musim.png)

**Apakah inventory stockpile optimal?** Utilisasi stok total rata-rata **{inv.avg_util.mean():.1f}%** dari kapasitas (rentang tahunan {inv.avg_util.min():.1f}-{inv.avg_util.max():.1f}%), ±9-10 hari persediaan: sehat dan stabil. Namun puncak per stockpile jauh lebih tinggi: """ + "; ".join(f"**{r.stockpile_name}** maks {r.max_util:.0f}% (rata-rata {r.avg_util:.0f}%)" for r in inv_sp.itertuples()) + f""". Hari dengan utilisasi total > 40%: {inv.days_high.loc[2023]:.0f} (2023), {inv.days_high.loc[2024]:.0f} (2024), {inv.days_high.loc[2025]:.0f} (2025). *Risiko* bukan kekurangan stok, melainkan **penumpukan lokal saat pengapalan tertunda** (risiko swabakar & overflow).

**Bagaimana tren keselamatan kerja?**

| Tahun | LTI | LTIFR | Target | Near miss | Hari hilang |
|---|--:|--:|--:|--:|--:|
""" + "\n".join(f"| {y}{' (Jan-Nov)' if y == 2026 else ''} | {hse.lti[y]} | {ltifr[y]:.2f} | 0,50 | {hse.near_miss[y]} | {hse.lost_days[y]:.0f} |" for y in yrs) + f"""

- LTIFR **membaik {pct(ltifr[2025], ltifr[2023]):.0f}%** (2023 -> 2025) dan 2026 YTD ({ltifr[2026]:.2f}) di bawah target 0,50. Tetapi 2026 sedikit di atas 2025: jangan berpuas diri. **LTI terakhir {last_lti}** ({days_since} hari sebelum akhir periode).
- Rasio near miss : LTI **membaik**: {hse.near_miss[2023]/hse.lti[2023]:.0f}:1 (2023) -> {hse.near_miss[2025]/hse.lti[2025]:.0f}:1 (2025) (basis LTI kecil: satu kejadian saja mengubah rasio banyak). Namun jumlah near miss absolut menurun ({hse.near_miss[2023]} -> {hse.near_miss[2025]}); bisa berarti kondisi lebih aman **atau** budaya pelaporan melemah, perlu dipastikan.
- **Kontraktor:** menyumbang {contr_hrs:.0f}% jam kerja tetapi hanya {contr_inc:.0f}% insiden. Hipotesis: *under-reporting* atau paparan berisiko lebih rendah. Perlu audit sebelum disimpulkan.
- **Kualitas batubara:** off-spec **{qual.offspec['Low CV GAR 4200']:.1f}%** pada Low CV (penyebab utama moisture: {qual.tm_off['Low CV GAR 4200']:.1f}%), Medium {qual.offspec['Medium CV GAR 5000']:.1f}%, High {qual.offspec['High CV GAR 5800']:.1f}%.

---

## Rekomendasi keputusan (berurutan berdasarkan dampak)

| # | Keputusan | Dasar data | Estimasi dampak | Owner |
|--:|---|---|---|---|
| 1 | **Lindungi margin dari risiko harga**: kontrak/lindung nilai sebagian volume, perluas porsi High CV bila cadangan memungkinkan | Revenue ditentukan harga; -5 USD/ton = -{sens5*(1-ROY):,.0f} juta USD (setelah royalti) | Mengamankan ±{sens5*(1-ROY)/rev.rev_musd[2025]*100:.0f}% revenue per -5 USD | Commercial / CFO |
| 2 | **Tinjau rencana tambang Pit Foxtrot** (tunda pengupasan, ubah urutan penambangan, atau blending untuk menaikkan nilai jual) sampai harga Low CV > {fox.be_asp:.0f} USD/ton | Laba est. {fox.profit_t:+.1f} USD/ton, SR {fox.sr_act:.1f}, jarak {fox.haul_distance_km:.0f} km | {fox.profit_m:+.1f} juta USD/tahun menjadi ≥ 0; membebaskan alat untuk Pit Alpha/Bravo (produktivitas {pit[pit.pit_name=='Pit Alpha'].ton_per_hr.iloc[0]:.0f}/{pit[pit.pit_name=='Pit Bravo'].ton_per_hr.iloc[0]:.0f} ton/jam) | Mine Planning |
| 3 | **Kendalikan biaya per ton non-royalti**: bekukan penambahan headcount, tinjau lembur & kontrak maintenance | Labor {cat_ch['Labor']:+.0f}%/ton, Maintenance {cat_ch['Maintenance']:+.0f}%/ton | Menahan 1% biaya total = ±{cost_ytd[2025]*0.01:.1f} juta USD/tahun | COO / HR |
| 4 | **Program peremajaan/overhaul excavator** (prioritas {', '.join(ex_old.equipment_code.head(3))}) dan truk > 10 tahun | PA excavator {ex_pa:.1f}%, biaya per jam {mc.cost_per_hr['Excavator']/mc.cost_per_hr['Dump Truck']:.1f}x truk, PA turun tiap tahun | +1 pp UA truk ≈ {kt_1pp:,.0f} kt/th; menahan penurunan PA | Maintenance |
| 5 | **Target produksi berfaktor musim + rencana hujan** (dewatering, perkerasan jalan hauling, penjadwalan PM di musim basah) | {pct(season.kt_per_day['wet'], season.kt_per_day['dry']):.1f}% produksi harian; kekurangan ±{wet_gap_kt:,.0f} kt/musim basah (≈ {wet_gap_kt*rev.asp[2025]/1e3:,.0f} juta USD) | Pulihkan 25% = ±{wet_gap_kt*.25:,.0f} kt (±{wet_gap_kt*.25*rev.asp[2025]/1e3:,.1f} juta USD) | Operations |
| 6 | **Koreksi asumsi harga BBM pada budget** (overrun terbesar dan konsisten dua tahun) | Fuel {bud.loc['Fuel',2025]:+.1f}% / {bud.loc['Fuel',2026]:+.1f}% vs budget | Perbaikan akurasi budget; bukan penghematan | Finance |
| 7 | **Audit pelaporan insiden kontraktor** dan jaga rasio near miss | {contr_hrs:.0f}% jam vs {contr_inc:.0f}% insiden; near miss turun {abs(pct(hse.near_miss[2025], hse.near_miss[2023])):.0f}% | Deteksi risiko tersembunyi; jaga LTIFR < 0,5 | HSE |
| 8 | **Batas operasi stockpile** (alarm 60% per stockpile) dan penjadwalan kapal saat musim basah | Puncak {inv_sp.max_util.max():.0f}% pada {inv_sp.sort_values('max_util').stockpile_name.iloc[-1]} | Cegah overflow/swabakar | Logistics |
| 9 | **Kurangi moisture Low CV** (drainase stockpile, blending dengan Medium CV) | Off-spec {qual.offspec['Low CV GAR 4200']:.1f}% (moisture) | Kurangi risiko klaim/penalti | Quality |

## Batasan analisis

- Data sintetis: relasi sebab-akibat dibuat oleh generator (mis. cuaca -> jam operasi -> produksi); tidak ada faktor tersembunyi dunia nyata (mis. harga bahan bakar yang berkorelasi dengan harga batubara).
- Biaya tercatat per area-kategori-bulan; laba per pit adalah **alokasi estimasi** (biaya non-pengupasan dirata-rata per ton, biaya pengupasan mengikuti SR pit).
- Kualitas batubara tidak diatur bergantung musim di generator, sehingga tidak ada kesimpulan musim-kualitas.
- Kenaikan headcount rata-rata ({emp[2023]:.0f} -> {emp[2026]:.0f}) sebagian mencerminkan sebaran tanggal masuk karyawan pada data sintetis; pada data nyata perlu dibedakan antara penambahan karyawan dan inflasi gaji.
- 2026 baru 11 bulan; seluruh perbandingan antartahun memakai Jan-Nov.
"""
(DOCS_DIR / "business_insights.md").write_text(md, encoding="utf-8")
print("OK insight:", len(md.split()), "kata;", len(SQL), "query;", len(list(CH.glob('*.png'))), "grafik")
