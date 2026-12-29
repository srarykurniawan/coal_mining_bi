-- Proyek: End-to-End Coal Mining BI | Tahap 6 | 06: query analisis bisnis (PostgreSQL)
-- Dihasilkan oleh python/analysis_insights.py; setiap query dijalankan untuk membangun docs/business_insights.md.
-- Catatan: perbandingan antartahun memakai periode setara Jan-Nov karena data 2026 baru sampai 30 Nov 2026.

-- name: 01_produksi_vs_target_tahunan
SELECT d.year, round(sum(p.coal_ton)/1e6,2) AS coal_mt, round(max(t.tt)/1e6,2) AS target_mt,
       round(sum(p.coal_ton)/max(t.tt)*100,1) AS achievement_pct, round(sum(p.overburden_bcm)/sum(p.coal_ton),2) AS strip_ratio
FROM dwh.fact_production p JOIN dwh.dim_date d USING (date_key)
JOIN (SELECT d2.year, sum(target_coal_ton) tt FROM dwh.fact_target f JOIN dwh.dim_date d2 USING (date_key) GROUP BY 1) t ON t.year = d.year
GROUP BY d.year ORDER BY 1;

-- name: 02_produksi_ytd_nov
SELECT d.year, round(sum(coal_ton)/1e6,3) AS coal_mt FROM dwh.fact_production p JOIN dwh.dim_date d USING (date_key)
WHERE d.month_no <= 11 GROUP BY 1 ORDER BY 1;

-- name: 03_area_bulan_di_bawah_target
WITH a AS (SELECT (date_key/100)*100+1 AS mk, pt.area_key, sum(coal_ton) c FROM dwh.fact_production p JOIN dwh.dim_pit pt USING (pit_key) GROUP BY 1,2)
SELECT d.month_no, count(*) AS area_bulan, sum((a.c < t.target_coal_ton)::int) AS di_bawah_target, round(min(a.c/t.target_coal_ton)*100,1) AS min_ach
FROM a JOIN dwh.fact_target t ON t.date_key = a.mk AND t.area_key = a.area_key JOIN dwh.dim_date d ON d.date_key = a.mk GROUP BY 1 ORDER BY 1;

-- name: 04_produktivitas_pit_2025
SELECT pt.pit_name, a.area_name, ct.coal_type, pt.coal_type_key, pt.haul_distance_km, round(sum(coal_ton)/1e6,2) AS coal_mt,
       round(sum(coal_ton)/sum(working_hours),1) AS ton_per_hr, round(sum(overburden_bcm)/sum(coal_ton),2) AS sr_act, max(pt.strip_ratio_plan) AS sr_plan
FROM dwh.fact_production p JOIN dwh.dim_pit pt USING (pit_key) JOIN dwh.dim_mining_area a USING (area_key)
JOIN dwh.dim_coal_type ct USING (coal_type_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 GROUP BY 1,2,3,4,5 ORDER BY ton_per_hr DESC;

-- name: 05_produktivitas_area_2025
SELECT a.area_name, round(sum(coal_ton)/1e6,2) AS coal_mt, round(sum(coal_ton)/sum(working_hours),1) AS ton_per_hr
FROM dwh.fact_production p JOIN dwh.dim_pit pt USING (pit_key) JOIN dwh.dim_mining_area a USING (area_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 GROUP BY 1 ORDER BY 2 DESC;

-- name: 06_penjualan_ytd_nov
SELECT d.year, round(sum(volume_ton)/1e6,3) AS sales_mt, round(sum(revenue_usd)/1e6,1) AS rev_musd, round(sum(revenue_usd)/sum(volume_ton),2) AS asp
FROM dwh.fact_sales s JOIN dwh.dim_date d USING (date_key) WHERE d.month_no <= 11 GROUP BY 1 ORDER BY 1;

-- name: 07_biaya_ytd_nov
SELECT d.year, round(sum(actual_cost_usd)/1e6,1) AS cost_musd FROM dwh.fact_cost f JOIN dwh.dim_date d USING (date_key) WHERE d.month_no <= 11 GROUP BY 1 ORDER BY 1;

-- name: 08_biaya_per_kategori_tahun
SELECT d.year, k.cost_category, sum(actual_cost_usd) AS actual, sum(budget_cost_usd) AS budget
FROM dwh.fact_cost f JOIN dwh.dim_cost_category k USING (cost_category_key) JOIN dwh.dim_date d USING (date_key) GROUP BY 1,2;

-- name: 09_produksi_tahunan
SELECT d.year, sum(coal_ton) AS c FROM dwh.fact_production JOIN dwh.dim_date d USING (date_key) GROUP BY 1;

-- name: 10_headcount_rata_rata
SELECT d.year, round(avg(n)) AS headcount FROM (SELECT date_key, count(*) n FROM dwh.fact_employee_perf GROUP BY 1) x JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1;

-- name: 11_biaya_unit_pengupasan_2025
WITH o AS (SELECT sum(actual_cost_usd) FILTER (WHERE k.cost_category IN ('Overburden Removal','Explosive & Drilling')) ob,
                  sum(actual_cost_usd) FILTER (WHERE k.cost_category NOT IN ('Overburden Removal','Explosive & Drilling','Royalty & Levy')) oth
           FROM dwh.fact_cost f JOIN dwh.dim_cost_category k USING (cost_category_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025),
     p AS (SELECT sum(coal_ton) c, sum(overburden_bcm) b FROM dwh.fact_production JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025)
SELECT o.ob/p.b AS ob_per_bcm, o.oth/p.c AS other_per_ton FROM o, p;

-- name: 12_asp_per_jenis_2025
SELECT s.coal_type_key, round(sum(revenue_usd)/sum(volume_ton),2) AS asp FROM dwh.fact_sales s JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1;

-- name: 12b_asp_per_jenis_2023
SELECT s.coal_type_key, round(sum(revenue_usd)/sum(volume_ton),2) AS asp FROM dwh.fact_sales s JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2023 GROUP BY 1;

-- name: 13_availability_utilization_tahunan
SELECT d.year, round((1-sum(breakdown_hrs+pm_hrs)/sum(scheduled_hrs))*100,1) AS pa, round(sum(operating_hrs)/sum(scheduled_hrs-breakdown_hrs-pm_hrs)*100,1) AS ua
FROM dwh.fact_equipment_usage u JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1;

-- name: 14_availability_per_tipe_2025
SELECT e.equipment_type, round((1-sum(breakdown_hrs+pm_hrs)/sum(scheduled_hrs))*100,1) AS pa,
       round(sum(operating_hrs)/sum(scheduled_hrs-breakdown_hrs-pm_hrs)*100,1) AS ua
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1;

-- name: 15_availability_truk_per_umur_2025
SELECT (2025 - e.year_purchased) AS age, round((1-sum(breakdown_hrs+pm_hrs)/sum(scheduled_hrs))*100,1) AS pa
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 AND e.equipment_type = 'Dump Truck' GROUP BY 1 ORDER BY 1;

-- name: 16_alat_availability_terendah_2025
SELECT e.equipment_code, e.model, e.year_purchased, round((1-sum(breakdown_hrs+pm_hrs)/sum(scheduled_hrs))*100,1) AS pa, round(sum(breakdown_hrs)) AS bd_hrs
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 AND e.equipment_type = 'Excavator' GROUP BY 1,2,3 ORDER BY 4 LIMIT 5;

-- name: 17_biaya_maintenance_per_jam_2025
SELECT e.equipment_type, round(sum(m.c)/sum(u.o),2) AS cost_per_hr, round(sum(u.o)/sum(m.n),1) AS mtbf
FROM (SELECT equipment_key, sum(operating_hrs) o FROM dwh.fact_equipment_usage JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1) u
JOIN (SELECT equipment_key, sum(maintenance_cost_usd) c, count(*) FILTER (WHERE wo_type = 'Corrective') n FROM dwh.fact_maintenance JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1) m USING (equipment_key)
JOIN dwh.dim_equipment e USING (equipment_key) GROUP BY 1;

-- name: 18_nilai_1pp_utilisasi_truk_2025
SELECT (SELECT sum(volume_ton) FROM dwh.fact_hauling JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025) / sum(operating_hrs) AS ton_per_hr,
       sum(scheduled_hrs - breakdown_hrs - pm_hrs) AS avail_hrs
FROM dwh.fact_equipment_usage u JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 AND e.equipment_type = 'Dump Truck';

-- name: 19_musim_produksi_standby
SELECT CASE WHEN d.month_no IN (12,1,2,3) THEN 'wet' WHEN d.month_no IN (6,7,8,9) THEN 'dry' ELSE 'trans' END AS musim,
       round(avg(dp.c)/1e3,1) AS kt_per_day, round(sum(standby)/sum(sched)*100,1) AS standby_pct
FROM (SELECT date_key, sum(coal_ton) c FROM dwh.fact_production GROUP BY 1) dp JOIN dwh.dim_date d USING (date_key)
JOIN (SELECT date_key, sum(standby_hrs) standby, sum(scheduled_hrs) sched FROM dwh.fact_equipment_usage GROUP BY 1) u USING (date_key) GROUP BY 1;

-- name: 20_dmo_vs_ekspor_2025
SELECT s.coal_type_key, c.market, sum(volume_ton) AS vol, round(sum(revenue_usd)/sum(volume_ton),2) AS asp
FROM dwh.fact_sales s JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_date d USING (date_key) WHERE d.year = 2025 GROUP BY 1,2;

-- name: 21_pelanggan_2025
SELECT c.customer_name, c.country, sum(revenue_usd) AS rev FROM dwh.fact_sales s JOIN dwh.dim_customer c USING (customer_key) JOIN dwh.dim_date d USING (date_key)
WHERE d.year = 2025 GROUP BY 1,2 ORDER BY 3 DESC;

-- name: 22_utilisasi_stok
WITH t AS (SELECT date_key, sum(closing_ton)/(SELECT sum(capacity_ton) FROM dwh.dim_stockpile) u FROM dwh.fact_inventory GROUP BY 1)
SELECT d.year, round(avg(u)*100,1) AS avg_util, round(max(u)*100,1) AS max_util, sum((u > 0.40)::int) AS days_high
FROM t JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1;

-- name: 23_utilisasi_per_stockpile
SELECT s.stockpile_name, round(avg(i.cl)/s.capacity_ton*100,1) AS avg_util, round(max(i.cl)/s.capacity_ton*100,1) AS max_util
FROM (SELECT date_key, stockpile_key, sum(closing_ton) cl FROM dwh.fact_inventory GROUP BY 1,2) i JOIN dwh.dim_stockpile s USING (stockpile_key)
GROUP BY s.stockpile_name, s.capacity_ton ORDER BY 1;

-- name: 24_hse_tahunan
SELECT d.year, count(*) FILTER (WHERE t.is_lost_time = 1) AS lti, count(*) FILTER (WHERE t.incident_type = 'Near Miss') AS near_miss,
       count(*) FILTER (WHERE employee_key = 0) AS kontraktor, count(*) AS total, sum(lost_days) AS lost_days
FROM dwh.fact_hse h JOIN dwh.dim_incident_type t USING (incident_type_key) JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1;

-- name: 25_manhours_tahunan
SELECT d.year, sum(manhours_worked) AS mh, sum(contractor_manhours) AS cmh FROM dwh.fact_hse_exposure x JOIN dwh.dim_date d USING (date_key) GROUP BY 1 ORDER BY 1;

-- name: 26_lti_terakhir
SELECT max(transaction_date) AS d FROM dwh.fact_hse h JOIN dwh.dim_incident_type t USING (incident_type_key) WHERE t.is_lost_time = 1;

-- name: 27_offspec_per_jenis
SELECT ct.coal_type, round(100.0*count(*) FILTER (WHERE total_moisture_pct > ct.tm_max_pct OR ash_pct > ct.ash_max_pct OR sulphur_pct > ct.sulphur_max_pct)/count(*),1) AS offspec,
       round(100.0*count(*) FILTER (WHERE total_moisture_pct > ct.tm_max_pct)/count(*),1) AS tm_off
FROM dwh.fact_coal_quality q JOIN dwh.dim_coal_type ct USING (coal_type_key) GROUP BY 1 ORDER BY 1;
