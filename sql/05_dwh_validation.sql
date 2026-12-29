-- Proyek: End-to-End Coal Mining BI | Tahap 4 | 05: validasi pasca-load Data Warehouse
-- Format: setiap blok "-- name:" berisi 1 query yang mengembalikan JUMLAH PELANGGARAN (0 = lulus).
-- Dijalankan otomatis oleh python/etl/validate_dwh.py (sebelum COMMIT), atau manual: psql -f 05_dwh_validation.sql

-- name: Produksi batubara = total volume hauling (pit x shift x hari)
SELECT count(*) FROM dwh.fact_production p
FULL JOIN (SELECT date_key, pit_key, shift_key, sum(volume_ton) v FROM dwh.fact_hauling GROUP BY 1,2,3) h
  USING (date_key, pit_key, shift_key)
WHERE abs(coalesce(p.coal_ton,0) - coalesce(h.v,0)) > 0.2;

-- name: Inventory - opening hari ini = closing kemarin
SELECT count(*) FROM (
  SELECT opening_ton - lag(closing_ton) OVER (PARTITION BY stockpile_key, coal_type_key ORDER BY date_key) AS d
  FROM dwh.fact_inventory) x WHERE abs(d) > 0.11;

-- name: Inventory - in_ton = produksi per stockpile-jenis batubara
SELECT count(*) FROM dwh.fact_inventory i
LEFT JOIN (SELECT p.date_key, pt.area_key AS stockpile_key, pt.coal_type_key, sum(p.coal_ton) c
           FROM dwh.fact_production p JOIN dwh.dim_pit pt USING (pit_key) GROUP BY 1,2,3) pr
  USING (date_key, stockpile_key, coal_type_key)
WHERE abs(i.in_ton - coalesce(pr.c,0)) > 0.6;

-- name: Inventory - out_ton = volume penjualan (shipment)
SELECT count(*) FROM dwh.fact_inventory i
LEFT JOIN (SELECT date_key, stockpile_key, coal_type_key, sum(volume_ton) v FROM dwh.fact_sales GROUP BY 1,2,3) s
  USING (date_key, stockpile_key, coal_type_key)
WHERE abs(i.out_ton - coalesce(s.v,0)) > 0.2;

-- name: Neraca massa - produksi - penjualan = perubahan stok
SELECT CASE WHEN abs(
   (SELECT sum(coal_ton) FROM dwh.fact_production) - (SELECT sum(volume_ton) FROM dwh.fact_sales)
 - ((SELECT sum(closing_ton) FROM (SELECT DISTINCT ON (stockpile_key, coal_type_key) closing_ton FROM dwh.fact_inventory ORDER BY stockpile_key, coal_type_key, date_key DESC) l)
  - (SELECT sum(opening_ton) FROM (SELECT DISTINCT ON (stockpile_key, coal_type_key) opening_ton FROM dwh.fact_inventory ORDER BY stockpile_key, coal_type_key, date_key ASC) f))
 ) < 5 THEN 0 ELSE 1 END;

-- name: Stok total per stockpile tidak melebihi kapasitas
SELECT count(*) FROM (SELECT date_key, stockpile_key, sum(closing_ton) s FROM dwh.fact_inventory GROUP BY 1,2) t
JOIN dwh.dim_stockpile k USING (stockpile_key) WHERE t.s > k.capacity_ton;

-- name: Downtime work order = breakdown + PM pada usage (per alat)
SELECT count(*) FROM (SELECT equipment_key, sum(breakdown_hrs + pm_hrs) d FROM dwh.fact_equipment_usage GROUP BY 1) u
FULL JOIN (SELECT equipment_key, sum(downtime_hrs) d FROM dwh.fact_maintenance GROUP BY 1) w USING (equipment_key)
WHERE abs(coalesce(u.d,0) - coalesce(w.d,0)) > 0.01;

-- name: Biaya Fuel (fact_cost) = jumlah fact_fuel per bulan x area
WITH f AS (SELECT (x.date_key/100)*100+1 AS date_key, p.area_key, sum(x.fuel_cost_usd) v
           FROM dwh.fact_fuel x JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_pit p ON p.pit_key = e.home_pit_key GROUP BY 1,2)
SELECT count(*) FROM dwh.fact_cost c JOIN dwh.dim_cost_category k USING (cost_category_key)
LEFT JOIN f USING (date_key, area_key)
WHERE k.cost_category = 'Fuel' AND abs(c.actual_cost_usd - coalesce(f.v,0)) > 0.02;

-- name: Biaya Maintenance (fact_cost) = jumlah fact_maintenance per bulan x area
WITH f AS (SELECT (x.date_key/100)*100+1 AS date_key, p.area_key, sum(x.maintenance_cost_usd) v
           FROM dwh.fact_maintenance x JOIN dwh.dim_equipment e USING (equipment_key) JOIN dwh.dim_pit p ON p.pit_key = e.home_pit_key GROUP BY 1,2)
SELECT count(*) FROM dwh.fact_cost c JOIN dwh.dim_cost_category k USING (cost_category_key)
LEFT JOIN f USING (date_key, area_key)
WHERE k.cost_category = 'Maintenance' AND abs(c.actual_cost_usd - coalesce(f.v,0)) > 0.02;

-- name: Biaya Labor (fact_cost) = jumlah fact_employee_perf per bulan x area
WITH f AS (SELECT x.date_key, e.area_key, sum(x.labor_cost_usd) v
           FROM dwh.fact_employee_perf x JOIN dwh.dim_employee e USING (employee_key) GROUP BY 1,2)
SELECT count(*) FROM dwh.fact_cost c JOIN dwh.dim_cost_category k USING (cost_category_key)
LEFT JOIN f USING (date_key, area_key)
WHERE k.cost_category = 'Labor' AND abs(c.actual_cost_usd - coalesce(f.v,0)) > 0.02;

-- name: Royalty & Levy = 9% x revenue per bulan x area
WITH f AS (SELECT (date_key/100)*100+1 AS date_key, area_key, sum(revenue_usd) v FROM dwh.fact_sales GROUP BY 1,2)
SELECT count(*) FROM dwh.fact_cost c JOIN dwh.dim_cost_category k USING (cost_category_key)
LEFT JOIN f USING (date_key, area_key)
WHERE k.cost_category = 'Royalty & Levy' AND abs(c.actual_cost_usd - 0.09 * coalesce(f.v,0)) > 0.02;

-- name: Manhours karyawan (exposure) = jumlah jam kerja employee_perf
WITH f AS (SELECT x.date_key, e.area_key, sum(x.worked_hours) v
           FROM dwh.fact_employee_perf x JOIN dwh.dim_employee e USING (employee_key) GROUP BY 1,2)
SELECT count(*) FROM dwh.fact_hse_exposure x LEFT JOIN f USING (date_key, area_key)
WHERE abs(x.employee_manhours - coalesce(f.v,0)) > 0.6;

-- name: transaction_date konsisten dengan date_key (fact_sales, fact_maintenance, fact_hse)
SELECT (SELECT count(*) FROM dwh.fact_sales s JOIN dwh.dim_date d USING (date_key) WHERE s.transaction_date <> d.date)
     + (SELECT count(*) FROM dwh.fact_maintenance s JOIN dwh.dim_date d USING (date_key) WHERE s.transaction_date <> d.date)
     + (SELECT count(*) FROM dwh.fact_hse s JOIN dwh.dim_date d USING (date_key) WHERE s.transaction_date <> d.date);

-- name: Tidak ada nilai kategori non-baku di dimensi (customer_type, department)
SELECT (SELECT count(*) FROM dwh.dim_customer WHERE customer_type NOT IN ('Utility','Trader','Industry'))
     + (SELECT count(*) FROM dwh.dim_employee WHERE department NOT IN ('Production','Maintenance','Logistics & Hauling','Engineering & Geology','HSE','Finance & Admin','Procurement','HR & General Affairs','Commercial','Contractor'));

-- name: Tidak ada nilai kosong pada kolom kategori wajib (unknown member terisi)
SELECT (SELECT count(*) FROM dwh.dim_customer WHERE country IS NULL OR country = '')
     + (SELECT count(*) FROM dwh.dim_employee WHERE position IS NULL OR position = '')
     + (SELECT count(*) FROM dwh.dim_equipment WHERE brand IS NULL OR brand = '');

-- name: Kewajaran - stripping ratio keseluruhan 4,5-9
SELECT CASE WHEN (SELECT sum(overburden_bcm)/sum(coal_ton) FROM dwh.fact_production) BETWEEN 4.5 AND 9 THEN 0 ELSE 1 END;

-- name: Kewajaran - gross margin keseluruhan 15-55%
SELECT CASE WHEN (SELECT (sum(revenue_usd) - (SELECT sum(actual_cost_usd) FROM dwh.fact_cost)) / sum(revenue_usd) FROM dwh.fact_sales) BETWEEN 0.15 AND 0.55 THEN 0 ELSE 1 END;

-- name: Kewajaran - physical availability 85-95%
SELECT CASE WHEN (SELECT 1 - sum(breakdown_hrs + pm_hrs) / sum(scheduled_hrs) FROM dwh.fact_equipment_usage) BETWEEN 0.85 AND 0.95 THEN 0 ELSE 1 END;
