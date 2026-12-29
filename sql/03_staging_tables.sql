-- Proyek: End-to-End Coal Mining BI | Database: PostgreSQL 14+ | File ini DIHASILKAN oleh python/build_ddl_docs.py
-- Tahap 3 | 03: tabel staging. Semua kolom TEXT agar data kotor (tanggal campur, NULL, dsb.) selalu bisa dimuat;
-- pembersihan & casting tipe dilakukan pada langkah transform ETL (Tahap 4).

CREATE TABLE staging.stg_dim_date (
    date_key                TEXT,
    date                    TEXT,
    year                    TEXT,
    quarter                 TEXT,
    month_no                TEXT,
    month_name              TEXT,
    year_month              TEXT,
    week_of_year            TEXT,
    day_of_week_no          TEXT,
    day_name                TEXT,
    is_weekend              TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_mining_area (
    area_key                TEXT,
    area_name               TEXT,
    province                TEXT,
    mine_method             TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_coal_type (
    coal_type_key           TEXT,
    coal_type               TEXT,
    gcv_gar_spec            TEXT,
    tm_max_pct              TEXT,
    ash_max_pct             TEXT,
    sulphur_max_pct         TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_pit (
    pit_key                 TEXT,
    pit_name                TEXT,
    area_key                TEXT,
    coal_type_key           TEXT,
    strip_ratio_plan        TEXT,
    haul_distance_km        TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_shift (
    shift_key               TEXT,
    shift_name              TEXT,
    start_time              TEXT,
    end_time                TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_equipment (
    equipment_key           TEXT,
    equipment_code          TEXT,
    equipment_type          TEXT,
    brand                   TEXT,
    model                   TEXT,
    capacity                TEXT,
    capacity_unit           TEXT,
    home_pit_key            TEXT,
    year_purchased          TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_employee (
    employee_key            TEXT,
    employee_id             TEXT,
    employee_name           TEXT,
    department              TEXT,
    position                TEXT,
    grade                   TEXT,
    area_key                TEXT,
    hire_date               TEXT,
    status                  TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_customer (
    customer_key            TEXT,
    customer_name           TEXT,
    country                 TEXT,
    customer_type           TEXT,
    market                  TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_destination (
    destination_key         TEXT,
    destination_name        TEXT,
    country                 TEXT,
    region                  TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_stockpile (
    stockpile_key           TEXT,
    stockpile_name          TEXT,
    area_key                TEXT,
    capacity_ton            TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_cost_category (
    cost_category_key       TEXT,
    cost_category           TEXT,
    cost_group              TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_dim_incident_type (
    incident_type_key       TEXT,
    incident_type           TEXT,
    severity_level          TEXT,
    is_recordable           TEXT,
    is_lost_time            TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_production (
    production_id           TEXT,
    date_key                TEXT,
    pit_key                 TEXT,
    shift_key               TEXT,
    coal_ton                TEXT,
    overburden_bcm          TEXT,
    working_hours           TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_hauling (
    hauling_id              TEXT,
    date_key                TEXT,
    equipment_key           TEXT,
    pit_key                 TEXT,
    shift_key               TEXT,
    trips                   TEXT,
    distance_km             TEXT,
    volume_ton              TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_sales (
    sales_id                TEXT,
    shipment_no             TEXT,
    invoice_no              TEXT,
    date_key                TEXT,
    transaction_date        TEXT,
    customer_key            TEXT,
    coal_type_key           TEXT,
    destination_key         TEXT,
    stockpile_key           TEXT,
    area_key                TEXT,
    incoterm                TEXT,
    volume_ton              TEXT,
    price_per_ton_usd       TEXT,
    revenue_usd             TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_inventory (
    inventory_id            TEXT,
    date_key                TEXT,
    stockpile_key           TEXT,
    coal_type_key           TEXT,
    opening_ton             TEXT,
    in_ton                  TEXT,
    out_ton                 TEXT,
    closing_ton             TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_cost (
    cost_id                 TEXT,
    date_key                TEXT,
    area_key                TEXT,
    cost_category_key       TEXT,
    actual_cost_usd         TEXT,
    budget_cost_usd         TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_equipment_usage (
    usage_id                TEXT,
    date_key                TEXT,
    equipment_key           TEXT,
    shift_key               TEXT,
    scheduled_hrs           TEXT,
    operating_hrs           TEXT,
    standby_hrs             TEXT,
    breakdown_hrs           TEXT,
    pm_hrs                  TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_maintenance (
    wo_id                   TEXT,
    wo_number               TEXT,
    date_key                TEXT,
    transaction_date        TEXT,
    equipment_key           TEXT,
    wo_type                 TEXT,
    downtime_hrs            TEXT,
    maintenance_cost_usd    TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_fuel (
    fuel_id                 TEXT,
    date_key                TEXT,
    equipment_key           TEXT,
    fuel_liter              TEXT,
    fuel_cost_usd           TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_coal_quality (
    sample_id               TEXT,
    date_key                TEXT,
    stockpile_key           TEXT,
    coal_type_key           TEXT,
    gcv_gar_kcal            TEXT,
    total_moisture_pct      TEXT,
    ash_pct                 TEXT,
    sulphur_pct             TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_hse (
    incident_id             TEXT,
    date_key                TEXT,
    transaction_date        TEXT,
    area_key                TEXT,
    incident_type_key       TEXT,
    employee_key            TEXT,
    lost_days               TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_hse_exposure (
    exposure_id             TEXT,
    date_key                TEXT,
    area_key                TEXT,
    employee_manhours       TEXT,
    contractor_manhours     TEXT,
    manhours_worked         TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_employee_perf (
    perf_id                 TEXT,
    date_key                TEXT,
    employee_key            TEXT,
    attendance_pct          TEXT,
    productivity_score      TEXT,
    overtime_hrs            TEXT,
    worked_hours            TEXT,
    labor_cost_usd          TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_target (
    target_id               TEXT,
    date_key                TEXT,
    area_key                TEXT,
    target_coal_ton         TEXT,
    target_overburden_bcm   TEXT,
    target_sales_ton        TEXT,
    target_revenue_usd      TEXT,
    target_availability_pct TEXT,
    target_utilization_pct  TEXT,
    target_ltifr            TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
CREATE TABLE staging.stg_fact_weather (
    weather_id              TEXT,
    date_key                TEXT,
    area_key                TEXT,
    rainfall_mm             TEXT,
    _batch_id               INTEGER,
    _source_file            TEXT,
    _loaded_at              TIMESTAMP DEFAULT now()
);
