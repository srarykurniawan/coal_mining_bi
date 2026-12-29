"""mockup_data.py - seluruh data nyata (dari dwh) yang dipakai mockup. Konteks default: Tahun 2025, semua area."""
import numpy as np
import pandas as pd
from mockup_lib import Q

Y = "JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025"
D = {}


def month_series(df, col, key="m"):
    return df.set_index(key)[col].reindex(range(1, 13)).fillna(0).to_numpy()


# ------------------------------------------------------------------ produksi
D["prod_m"] = Q(f"SELECT d.month_no m, sum(coal_ton) coal, sum(overburden_bcm) ob, sum(working_hours) hrs FROM dwh.fact_production {Y} GROUP BY 1 ORDER BY 1")
D["tgt_m"] = Q(f"SELECT d.month_no m, sum(target_coal_ton) t, sum(target_sales_ton) ts, sum(target_revenue_usd) tr, sum(target_overburden_bcm) tob FROM dwh.fact_target {Y} GROUP BY 1 ORDER BY 1")
D["prod_d"] = Q(f"SELECT d.date dt, sum(coal_ton) coal FROM dwh.fact_production {Y} GROUP BY 1 ORDER BY 1")
D["area"] = Q(f"""
WITH p AS (SELECT pt.area_key, sum(coal_ton) coal, sum(working_hours) hrs FROM dwh.fact_production f JOIN dwh.dim_pit pt USING (pit_key) {Y.replace('WHERE', 'JOIN dwh.dim_date d USING (date_key) WHERE', 1) if False else ''} JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1),
     t AS (SELECT area_key, sum(target_coal_ton) tc, sum(target_sales_ton) ts FROM dwh.fact_target JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1),
     s AS (SELECT area_key, sum(volume_ton) vol, sum(revenue_usd) rev FROM dwh.fact_sales JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1),
     c AS (SELECT area_key, sum(actual_cost_usd) cost FROM dwh.fact_cost JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1),
     l AS (SELECT h.area_key, count(*) FILTER (WHERE it.is_lost_time = 1) lti FROM dwh.fact_hse h JOIN dwh.dim_incident_type it USING (incident_type_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1),
     m AS (SELECT area_key, sum(manhours_worked) mh FROM dwh.fact_hse_exposure JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1)
SELECT a.area_key, a.area_name, p.coal, p.hrs, t.tc, t.ts, s.vol, s.rev, c.cost, l.lti, m.mh
FROM dwh.dim_mining_area a JOIN p USING (area_key) JOIN t USING (area_key) JOIN s USING (area_key) JOIN c USING (area_key) JOIN l USING (area_key) JOIN m USING (area_key) ORDER BY a.area_key""")
D["pit"] = Q(f"""SELECT pt.pit_name, a.area_name, pt.strip_ratio_plan sr_plan, sum(coal_ton) coal, sum(overburden_bcm) ob, sum(working_hours) hrs
FROM dwh.fact_production f JOIN dwh.dim_pit pt USING (pit_key) JOIN dwh.dim_mining_area a USING (area_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1,2,3 ORDER BY 1""")
D["shift"] = Q(f"SELECT s.shift_name, sum(coal_ton) coal FROM dwh.fact_production f JOIN dwh.dim_shift s USING (shift_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1 ORDER BY 1")

# ------------------------------------------------------------------ penjualan
D["sales_m"] = Q(f"SELECT d.month_no m, sum(volume_ton) vol, sum(revenue_usd) rev FROM dwh.fact_sales {Y} GROUP BY 1 ORDER BY 1")
D["sales_ct_m"] = Q(f"SELECT d.month_no m, ct.coal_type, sum(volume_ton) vol FROM dwh.fact_sales f JOIN dwh.dim_coal_type ct USING (coal_type_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1,2 ORDER BY 1,2")
D["cust"] = Q(f"SELECT c.customer_name, c.country, c.market, sum(volume_ton) vol, sum(revenue_usd) rev FROM dwh.fact_sales f JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1,2,3 ORDER BY rev DESC")
D["country"] = Q(f"SELECT dd.country, sum(volume_ton) vol FROM dwh.fact_sales f JOIN dwh.dim_destination dd USING (destination_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1 ORDER BY 2 DESC")
D["ship"] = Q(f"SELECT count(distinct shipment_no) n FROM dwh.fact_sales {Y}").n[0]
D["mkt"] = Q(f"SELECT c.market, sum(volume_ton) vol, sum(revenue_usd) rev FROM dwh.fact_sales f JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1").set_index("market")

# ------------------------------------------------------------------ biaya
D["cost_cat_m"] = Q(f"SELECT d.month_no m, k.cost_category cname, sum(actual_cost_usd) v FROM dwh.fact_cost f JOIN dwh.dim_cost_category k USING (cost_category_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1,2 ORDER BY 1,2")
D["cost_ba"] = Q(f"SELECT k.cost_category cname, k.cost_category_key ck, sum(actual_cost_usd) actual, sum(budget_cost_usd) budget FROM dwh.fact_cost f JOIN dwh.dim_cost_category k USING (cost_category_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1,2 ORDER BY actual DESC")
D["py"] = Q("""SELECT (SELECT sum(coal_ton) FROM dwh.fact_production JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2024) coal,
 (SELECT sum(revenue_usd) FROM dwh.fact_sales JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2024) rev,
 (SELECT sum(actual_cost_usd) FROM dwh.fact_cost JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2024) cost""").iloc[0]

# ------------------------------------------------------------------ alat, BBM, stok, kualitas, HSE
D["eq_type"] = Q(f"""SELECT e.equipment_type t, sum(scheduled_hrs) sched, sum(operating_hrs) op, sum(standby_hrs) sb, sum(breakdown_hrs) bd, sum(pm_hrs) pm
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1 ORDER BY 1""")
D["fuel"] = Q(f"SELECT sum(fuel_liter) liters FROM dwh.fact_fuel {Y}").liters[0]
D["inv"] = Q("""SELECT (SELECT sum(opening_ton) FROM dwh.fact_inventory WHERE date_key = 20250101) opening, (SELECT sum(closing_ton) FROM dwh.fact_inventory WHERE date_key = 20251231) closing,
 (SELECT sum(in_ton) FROM dwh.fact_inventory JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025) tin, (SELECT sum(out_ton) FROM dwh.fact_inventory JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025) tout,
 (SELECT sum(capacity_ton) FROM dwh.dim_stockpile) cap""").iloc[0]
D["quality"] = Q(f"""SELECT ct.coal_type, avg(gcv_gar_kcal) gcv, avg(total_moisture_pct) tm, avg(ash_pct) ash, avg(sulphur_pct) s,
 100.0 * count(*) FILTER (WHERE total_moisture_pct > ct.tm_max_pct OR ash_pct > ct.ash_max_pct OR sulphur_pct > ct.sulphur_max_pct) / count(*) offspec, count(*) n
FROM dwh.fact_coal_quality q JOIN dwh.dim_coal_type ct USING (coal_type_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1 ORDER BY ct.coal_type""")
D["offspec_all"] = Q(f"""SELECT 100.0 * count(*) FILTER (WHERE total_moisture_pct > ct.tm_max_pct OR ash_pct > ct.ash_max_pct OR sulphur_pct > ct.sulphur_max_pct) / count(*) v
FROM dwh.fact_coal_quality q JOIN dwh.dim_coal_type ct USING (coal_type_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025""").v[0]
D["hse_m"] = Q(f"SELECT d.month_no m, it.incident_type t, count(*) n FROM dwh.fact_hse h JOIN dwh.dim_incident_type it USING (incident_type_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1,2")
D["mh_m"] = Q(f"SELECT d.month_no m, sum(manhours_worked) mh FROM dwh.fact_hse_exposure {Y} GROUP BY 1 ORDER BY 1")
D["last_lti"] = Q("SELECT max(transaction_date) d FROM dwh.fact_hse h JOIN dwh.dim_incident_type t USING (incident_type_key) WHERE t.is_lost_time = 1 AND transaction_date <= date '2025-12-31'").d[0]
D["worst_eq"] = Q(f"""SELECT e.equipment_code code, e.equipment_type t, e.model, 1 - sum(breakdown_hrs + pm_hrs) / sum(scheduled_hrs) pa,
 sum(operating_hrs) / NULLIF((SELECT count(*) FROM dwh.fact_maintenance m JOIN dwh.dim_date d2 USING (date_key) WHERE d2.year = 2025 AND m.equipment_key = e.equipment_key AND m.wo_type = 'Corrective'), 0) mtbf,
 (SELECT sum(maintenance_cost_usd) FROM dwh.fact_maintenance m JOIN dwh.dim_date d2 USING (date_key) WHERE d2.year = 2025 AND m.equipment_key = e.equipment_key) / sum(operating_hrs) cph
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025
GROUP BY e.equipment_code, e.equipment_type, e.model, e.equipment_key ORDER BY pa LIMIT 10""")

# ------------------------------------------------------------------ halaman drill-through (contoh)
D["top_customer"] = D["cust"].customer_name.iloc[0]
D["worst_exc"] = D["worst_eq"][D["worst_eq"].t == "Excavator"].code.iloc[0] if (D["worst_eq"].t == "Excavator").any() else D["worst_eq"].code.iloc[0]
EXC, CUS, PIT = D["worst_exc"], D["top_customer"], "Pit Foxtrot"
D["pit_m"] = Q(f"SELECT d.month_no m, sum(coal_ton) coal, sum(overburden_bcm) ob FROM dwh.fact_production f JOIN dwh.dim_pit pt USING (pit_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND pt.pit_name = '{PIT}' GROUP BY 1 ORDER BY 1")
D["pit_shift"] = Q(f"SELECT s.shift_name, sum(coal_ton) coal FROM dwh.fact_production f JOIN dwh.dim_pit pt USING (pit_key) JOIN dwh.dim_shift s USING (shift_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND pt.pit_name = '{PIT}' GROUP BY 1 ORDER BY 1")
D["pit_tot"] = Q(f"SELECT sum(coal_ton) coal, sum(overburden_bcm) ob, sum(working_hours) hrs, count(distinct date_key) days FROM dwh.fact_production f JOIN dwh.dim_pit pt USING (pit_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND pt.pit_name = '{PIT}'").iloc[0]
D["pit_eq"] = Q(f"""SELECT e.equipment_code code, e.equipment_type t, 1 - sum(breakdown_hrs + pm_hrs) / sum(scheduled_hrs) pa, sum(operating_hrs) / sum(scheduled_hrs - breakdown_hrs - pm_hrs) ua,
 sum(operating_hrs) / NULLIF((SELECT count(*) FROM dwh.fact_maintenance m JOIN dwh.dim_date d2 USING (date_key) WHERE d2.year = 2025 AND m.equipment_key = e.equipment_key AND m.wo_type = 'Corrective'), 0) mtbf
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_pit pt ON pt.pit_key = e.home_pit_key JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 AND pt.pit_name = '{PIT}' GROUP BY e.equipment_code, e.equipment_type, e.equipment_key ORDER BY e.equipment_type, e.equipment_code""")
D["pit_eqt"] = Q(f"""SELECT e.equipment_type t, sum(operating_hrs) op, sum(standby_hrs) sb, sum(breakdown_hrs) bd, sum(pm_hrs) pm, sum(scheduled_hrs) sched
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_pit pt ON pt.pit_key = e.home_pit_key JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND pt.pit_name = '{PIT}' GROUP BY 1 ORDER BY 1""")
CW = f"c.customer_name = '{CUS}'"
D["cus_m"] = Q(f"SELECT d.month_no m, sum(volume_ton) vol, sum(revenue_usd) rev FROM dwh.fact_sales f JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {CW} GROUP BY 1 ORDER BY 1")
D["cus_ct"] = Q(f"SELECT ct.coal_type, sum(volume_ton) vol FROM dwh.fact_sales f JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_coal_type ct USING (coal_type_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {CW} GROUP BY 1 ORDER BY 1")
D["cus_dest"] = Q(f"SELECT dd.destination_name n, sum(volume_ton) vol FROM dwh.fact_sales f JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_destination dd USING (destination_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {CW} GROUP BY 1 ORDER BY 2 DESC")
D["cus_ship"] = Q(f"SELECT f.shipment_no, f.transaction_date::text dt, ct.coal_type, f.volume_ton, f.price_per_ton_usd, f.revenue_usd FROM dwh.fact_sales f JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_coal_type ct USING (coal_type_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {CW} ORDER BY f.date_key DESC, f.sales_id DESC LIMIT 8")
D["cus_n"] = Q(f"SELECT count(distinct shipment_no) n FROM dwh.fact_sales f JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {CW}").n[0]
EW = f"e.equipment_code = '{EXC}'"
D["eq_m"] = Q(f"SELECT d.month_no m, sum(operating_hrs) op, sum(standby_hrs) sb, sum(breakdown_hrs) bd, sum(pm_hrs) pm, sum(scheduled_hrs) sched FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {EW} GROUP BY 1 ORDER BY 1")
D["eq_cost_m"] = Q(f"SELECT d.month_no m, sum(maintenance_cost_usd) c FROM dwh.fact_maintenance f JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {EW} GROUP BY 1 ORDER BY 1")
D["eq_wo"] = Q(f"SELECT f.wo_number, f.transaction_date::text dt, f.wo_type, f.downtime_hrs, f.maintenance_cost_usd FROM dwh.fact_maintenance f JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {EW} ORDER BY f.date_key DESC, f.wo_id DESC LIMIT 8")
D["eq_mttr"] = Q(f"SELECT sum(downtime_hrs) / count(*) v, count(*) n FROM dwh.fact_maintenance f JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {EW} AND f.wo_type = 'Corrective'").iloc[0]
D["eq_fuel_m"] = Q(f"SELECT d.month_no m, sum(fuel_liter) l FROM dwh.fact_fuel f JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 AND {EW} GROUP BY 1 ORDER BY 1")
# tooltip: bulan contoh (Jul 2025) & kategori contoh (Fuel)
D["tt"] = Q("""SELECT (SELECT sum(coal_ton) FROM dwh.fact_production WHERE date_key BETWEEN 20250701 AND 20250731) a,
 (SELECT sum(target_coal_ton) FROM dwh.fact_target WHERE date_key = 20250701) t,
 (SELECT sum(coal_ton) FROM dwh.fact_production WHERE date_key BETWEEN 20250601 AND 20250630) pm,
 (SELECT sum(coal_ton) FROM dwh.fact_production WHERE date_key BETWEEN 20240701 AND 20240731) py""").iloc[0]
