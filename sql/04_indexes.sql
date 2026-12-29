-- Proyek: End-to-End Coal Mining BI | Database: PostgreSQL 14+ | File ini DIHASILKAN oleh python/build_ddl_docs.py
-- Tahap 3 | 04: indeks pada kolom FK. Kolom pertama dari constraint UNIQUE (grain) sudah ter-index otomatis
-- sehingga tidak dibuat ulang. Indeks mempercepat join, drill-through, dan DirectQuery/import incremental.

CREATE INDEX idx_dim_pit_area_key ON dwh.dim_pit (area_key);
CREATE INDEX idx_dim_pit_coal_type_key ON dwh.dim_pit (coal_type_key);
CREATE INDEX idx_dim_equipment_home_pit_key ON dwh.dim_equipment (home_pit_key);
CREATE INDEX idx_dim_employee_area_key ON dwh.dim_employee (area_key);
CREATE INDEX idx_dim_stockpile_area_key ON dwh.dim_stockpile (area_key);
CREATE INDEX idx_fact_production_pit_key ON dwh.fact_production (pit_key);
CREATE INDEX idx_fact_production_shift_key ON dwh.fact_production (shift_key);
CREATE INDEX idx_fact_hauling_equipment_key ON dwh.fact_hauling (equipment_key);
CREATE INDEX idx_fact_hauling_pit_key ON dwh.fact_hauling (pit_key);
CREATE INDEX idx_fact_hauling_shift_key ON dwh.fact_hauling (shift_key);
CREATE INDEX idx_fact_sales_date_key ON dwh.fact_sales (date_key);
CREATE INDEX idx_fact_sales_customer_key ON dwh.fact_sales (customer_key);
CREATE INDEX idx_fact_sales_coal_type_key ON dwh.fact_sales (coal_type_key);
CREATE INDEX idx_fact_sales_destination_key ON dwh.fact_sales (destination_key);
CREATE INDEX idx_fact_sales_stockpile_key ON dwh.fact_sales (stockpile_key);
CREATE INDEX idx_fact_sales_area_key ON dwh.fact_sales (area_key);
CREATE INDEX idx_fact_inventory_stockpile_key ON dwh.fact_inventory (stockpile_key);
CREATE INDEX idx_fact_inventory_coal_type_key ON dwh.fact_inventory (coal_type_key);
CREATE INDEX idx_fact_cost_area_key ON dwh.fact_cost (area_key);
CREATE INDEX idx_fact_cost_cost_category_key ON dwh.fact_cost (cost_category_key);
CREATE INDEX idx_fact_equipment_usage_equipment_key ON dwh.fact_equipment_usage (equipment_key);
CREATE INDEX idx_fact_equipment_usage_shift_key ON dwh.fact_equipment_usage (shift_key);
CREATE INDEX idx_fact_maintenance_date_key ON dwh.fact_maintenance (date_key);
CREATE INDEX idx_fact_maintenance_equipment_key ON dwh.fact_maintenance (equipment_key);
CREATE INDEX idx_fact_fuel_equipment_key ON dwh.fact_fuel (equipment_key);
CREATE INDEX idx_fact_coal_quality_stockpile_key ON dwh.fact_coal_quality (stockpile_key);
CREATE INDEX idx_fact_coal_quality_coal_type_key ON dwh.fact_coal_quality (coal_type_key);
CREATE INDEX idx_fact_hse_date_key ON dwh.fact_hse (date_key);
CREATE INDEX idx_fact_hse_area_key ON dwh.fact_hse (area_key);
CREATE INDEX idx_fact_hse_incident_type_key ON dwh.fact_hse (incident_type_key);
CREATE INDEX idx_fact_hse_employee_key ON dwh.fact_hse (employee_key);
CREATE INDEX idx_fact_hse_exposure_area_key ON dwh.fact_hse_exposure (area_key);
CREATE INDEX idx_fact_employee_perf_employee_key ON dwh.fact_employee_perf (employee_key);
CREATE INDEX idx_fact_target_area_key ON dwh.fact_target (area_key);
CREATE INDEX idx_fact_weather_area_key ON dwh.fact_weather (area_key);

-- Indeks tambahan untuk pola query analitik yang sering dipakai
CREATE INDEX idx_fact_sales_customer_date ON dwh.fact_sales (customer_key, date_key);
CREATE INDEX idx_fact_hse_date_type ON dwh.fact_hse (date_key, incident_type_key);
CREATE INDEX idx_fact_maintenance_equip_date ON dwh.fact_maintenance (equipment_key, date_key);
CREATE INDEX idx_fact_hauling_pit_date ON dwh.fact_hauling (pit_key, date_key);
ANALYZE;
