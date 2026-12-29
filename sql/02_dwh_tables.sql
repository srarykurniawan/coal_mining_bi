-- Proyek: End-to-End Coal Mining BI | Database: PostgreSQL 14+ | File ini DIHASILKAN oleh python/build_ddl_docs.py
-- Tahap 3 | 02: tabel Data Warehouse (12 dimensi, 14 fakta). Urutan = urutan ketergantungan FK.

-- ===================== DIMENSI =====================

-- dim_date: Dimensi kalender harian (2023-01-01 s/d 2026-12-31). Ditandai sebagai Date Table di Power BI.
CREATE TABLE dwh.dim_date (
    date_key                INTEGER        NOT NULL,
    date                    DATE           NOT NULL,
    year                    SMALLINT       NOT NULL,
    quarter                 SMALLINT       NOT NULL,
    month_no                SMALLINT       NOT NULL,
    month_name              VARCHAR(12)    NOT NULL,
    year_month              CHAR(7)        NOT NULL,
    week_of_year            SMALLINT       NOT NULL,
    day_of_week_no          SMALLINT       NOT NULL,
    day_name                VARCHAR(12)    NOT NULL,
    is_weekend              SMALLINT       NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date_date UNIQUE (date),
    CONSTRAINT ck_dim_date_1 CHECK (month_no BETWEEN 1 AND 12),
    CONSTRAINT ck_dim_date_2 CHECK (quarter BETWEEN 1 AND 4),
    CONSTRAINT ck_dim_date_3 CHECK (is_weekend IN (0,1))
);
COMMENT ON TABLE dwh.dim_date IS 'Dimensi kalender harian (2023-01-01 s/d 2026-12-31). Ditandai sebagai Date Table di Power BI.';
COMMENT ON COLUMN dwh.dim_date.date_key IS 'Surrogate key tanggal format YYYYMMDD (mis. 20260315)';
COMMENT ON COLUMN dwh.dim_date.date IS 'Tanggal kalender';
COMMENT ON COLUMN dwh.dim_date.year IS 'Tahun';
COMMENT ON COLUMN dwh.dim_date.quarter IS 'Kuartal (1-4)';
COMMENT ON COLUMN dwh.dim_date.month_no IS 'Nomor bulan (1-12); dipakai sebagai kolom sort untuk month_name';
COMMENT ON COLUMN dwh.dim_date.month_name IS 'Nama bulan (English)';
COMMENT ON COLUMN dwh.dim_date.year_month IS 'Periode format YYYY-MM';
COMMENT ON COLUMN dwh.dim_date.week_of_year IS 'Nomor minggu ISO';
COMMENT ON COLUMN dwh.dim_date.day_of_week_no IS 'Hari dalam minggu, 1=Senin s/d 7=Minggu';
COMMENT ON COLUMN dwh.dim_date.day_name IS 'Nama hari (English)';
COMMENT ON COLUMN dwh.dim_date.is_weekend IS '1 jika Sabtu/Minggu, selain itu 0';

-- dim_mining_area: Area/blok tambang (level hierarki tertinggi lokasi operasi).
CREATE TABLE dwh.dim_mining_area (
    area_key                INTEGER        NOT NULL,
    area_name               VARCHAR(50)    NOT NULL,
    province                VARCHAR(50)    NOT NULL,
    mine_method             VARCHAR(30)    NOT NULL,
    CONSTRAINT pk_dim_mining_area PRIMARY KEY (area_key),
    CONSTRAINT uq_dim_mining_area_area_name UNIQUE (area_name)
);
COMMENT ON TABLE dwh.dim_mining_area IS 'Area/blok tambang (level hierarki tertinggi lokasi operasi).';
COMMENT ON COLUMN dwh.dim_mining_area.area_key IS 'Surrogate key area tambang';
COMMENT ON COLUMN dwh.dim_mining_area.area_name IS 'Nama area (Area Utara / Tengah / Selatan)';
COMMENT ON COLUMN dwh.dim_mining_area.province IS 'Provinsi lokasi area';
COMMENT ON COLUMN dwh.dim_mining_area.mine_method IS 'Metode penambangan (Open Pit)';

-- dim_coal_type: Jenis/kelas batubara berdasarkan nilai kalori (GAR) beserta batas spesifikasi kualitas.
CREATE TABLE dwh.dim_coal_type (
    coal_type_key           INTEGER        NOT NULL,
    coal_type               VARCHAR(30)    NOT NULL,
    gcv_gar_spec            INTEGER        NOT NULL,
    tm_max_pct              NUMERIC(5,2)   NOT NULL,
    ash_max_pct             NUMERIC(5,2)   NOT NULL,
    sulphur_max_pct         NUMERIC(4,2)   NOT NULL,
    CONSTRAINT pk_dim_coal_type PRIMARY KEY (coal_type_key),
    CONSTRAINT uq_dim_coal_type_coal_type UNIQUE (coal_type)
);
COMMENT ON TABLE dwh.dim_coal_type IS 'Jenis/kelas batubara berdasarkan nilai kalori (GAR) beserta batas spesifikasi kualitas.';
COMMENT ON COLUMN dwh.dim_coal_type.coal_type_key IS 'Surrogate key jenis batubara';
COMMENT ON COLUMN dwh.dim_coal_type.coal_type IS 'Nama jenis (Low CV GAR 4200 / Medium CV GAR 5000 / High CV GAR 5800)';
COMMENT ON COLUMN dwh.dim_coal_type.gcv_gar_spec IS 'Spesifikasi nilai kalori GAR (kcal/kg)';
COMMENT ON COLUMN dwh.dim_coal_type.tm_max_pct IS 'Batas maksimum total moisture (%)';
COMMENT ON COLUMN dwh.dim_coal_type.ash_max_pct IS 'Batas maksimum ash (%)';
COMMENT ON COLUMN dwh.dim_coal_type.sulphur_max_pct IS 'Batas maksimum sulphur (%)';

-- dim_pit: Pit (lokasi penambangan) di dalam area; membawa jenis batubara utama dan rencana stripping ratio.
CREATE TABLE dwh.dim_pit (
    pit_key                 INTEGER        NOT NULL,
    pit_name                VARCHAR(50)    NOT NULL,
    area_key                INTEGER        NOT NULL,
    coal_type_key           INTEGER        NOT NULL,
    strip_ratio_plan        NUMERIC(5,2)   NOT NULL,
    haul_distance_km        NUMERIC(5,1)   NOT NULL,
    CONSTRAINT pk_dim_pit PRIMARY KEY (pit_key),
    CONSTRAINT uq_dim_pit_pit_name UNIQUE (pit_name),
    CONSTRAINT ck_dim_pit_1 CHECK (strip_ratio_plan > 0),
    CONSTRAINT ck_dim_pit_2 CHECK (haul_distance_km > 0),
    CONSTRAINT fk_dim_pit_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key),
    CONSTRAINT fk_dim_pit_coal_type_key FOREIGN KEY (coal_type_key) REFERENCES dwh.dim_coal_type (coal_type_key)
);
COMMENT ON TABLE dwh.dim_pit IS 'Pit (lokasi penambangan) di dalam area; membawa jenis batubara utama dan rencana stripping ratio.';
COMMENT ON COLUMN dwh.dim_pit.pit_key IS 'Surrogate key pit';
COMMENT ON COLUMN dwh.dim_pit.pit_name IS 'Nama pit';
COMMENT ON COLUMN dwh.dim_pit.area_key IS 'Area tempat pit berada';
COMMENT ON COLUMN dwh.dim_pit.coal_type_key IS 'Jenis batubara yang dihasilkan pit';
COMMENT ON COLUMN dwh.dim_pit.strip_ratio_plan IS 'Rencana stripping ratio (BCM overburden per ton batubara)';
COMMENT ON COLUMN dwh.dim_pit.haul_distance_km IS 'Jarak angkut satu arah pit ke stockpile (km)';

-- dim_shift: Shift kerja (3 shift x 8 jam).
CREATE TABLE dwh.dim_shift (
    shift_key               INTEGER        NOT NULL,
    shift_name              VARCHAR(30)    NOT NULL,
    start_time              TIME           NOT NULL,
    end_time                TIME           NOT NULL,
    CONSTRAINT pk_dim_shift PRIMARY KEY (shift_key),
    CONSTRAINT uq_dim_shift_shift_name UNIQUE (shift_name)
);
COMMENT ON TABLE dwh.dim_shift IS 'Shift kerja (3 shift x 8 jam).';
COMMENT ON COLUMN dwh.dim_shift.shift_key IS 'Surrogate key shift';
COMMENT ON COLUMN dwh.dim_shift.shift_name IS 'Nama shift';
COMMENT ON COLUMN dwh.dim_shift.start_time IS 'Jam mulai shift';
COMMENT ON COLUMN dwh.dim_shift.end_time IS 'Jam selesai shift';

-- dim_equipment: Master alat berat (excavator, dump truck, dozer, grader) dengan pit penempatan (home pit).
CREATE TABLE dwh.dim_equipment (
    equipment_key           INTEGER        NOT NULL,
    equipment_code          VARCHAR(10)    NOT NULL,
    equipment_type          VARCHAR(20)    NOT NULL,
    brand                   VARCHAR(30)    NOT NULL DEFAULT 'Unknown',
    model                   VARCHAR(30)    NOT NULL,
    capacity                NUMERIC(6,1)   NOT NULL,
    capacity_unit           VARCHAR(10)    NOT NULL,
    home_pit_key            INTEGER        NOT NULL,
    year_purchased          SMALLINT       NOT NULL,
    CONSTRAINT pk_dim_equipment PRIMARY KEY (equipment_key),
    CONSTRAINT uq_dim_equipment_equipment_code UNIQUE (equipment_code),
    CONSTRAINT ck_dim_equipment_1 CHECK (equipment_type IN ('Excavator','Dump Truck','Dozer','Grader')),
    CONSTRAINT ck_dim_equipment_2 CHECK (capacity > 0),
    CONSTRAINT fk_dim_equipment_home_pit_key FOREIGN KEY (home_pit_key) REFERENCES dwh.dim_pit (pit_key)
);
COMMENT ON TABLE dwh.dim_equipment IS 'Master alat berat (excavator, dump truck, dozer, grader) dengan pit penempatan (home pit).';
COMMENT ON COLUMN dwh.dim_equipment.equipment_key IS 'Surrogate key alat';
COMMENT ON COLUMN dwh.dim_equipment.equipment_code IS 'Kode unit (EX-001, DT-001, DZ-001, GR-001); natural key';
COMMENT ON COLUMN dwh.dim_equipment.equipment_type IS 'Tipe alat: Excavator / Dump Truck / Dozer / Grader';
COMMENT ON COLUMN dwh.dim_equipment.brand IS 'Merek; ''Unknown'' jika kosong di sumber';
COMMENT ON COLUMN dwh.dim_equipment.model IS 'Model alat';
COMMENT ON COLUMN dwh.dim_equipment.capacity IS 'Kapasitas (bucket m3, payload ton, atau lebar blade m) sesuai capacity_unit';
COMMENT ON COLUMN dwh.dim_equipment.capacity_unit IS 'Satuan kapasitas (m3 / ton / m)';
COMMENT ON COLUMN dwh.dim_equipment.home_pit_key IS 'Pit penempatan utama alat';
COMMENT ON COLUMN dwh.dim_equipment.year_purchased IS 'Tahun pembelian (dasar umur alat)';

-- dim_employee: Master karyawan. employee_key = 0 adalah anggota 'Kontraktor / Non-Karyawan' (unknown member untuk insiden HSE).
CREATE TABLE dwh.dim_employee (
    employee_key            INTEGER        NOT NULL,
    employee_id             VARCHAR(12)    NOT NULL,
    employee_name           VARCHAR(100)   NOT NULL,
    department              VARCHAR(50)    NOT NULL,
    position                VARCHAR(60)    NOT NULL DEFAULT 'Unknown',
    grade                   VARCHAR(20)    NOT NULL,
    area_key                INTEGER        NOT NULL,
    hire_date               DATE           NOT NULL,
    status                  VARCHAR(15)    NOT NULL,
    CONSTRAINT pk_dim_employee PRIMARY KEY (employee_key),
    CONSTRAINT uq_dim_employee_employee_id UNIQUE (employee_id),
    CONSTRAINT fk_dim_employee_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key)
);
COMMENT ON TABLE dwh.dim_employee IS 'Master karyawan. employee_key = 0 adalah anggota ''Kontraktor / Non-Karyawan'' (unknown member untuk insiden HSE).';
COMMENT ON COLUMN dwh.dim_employee.employee_key IS 'Surrogate key karyawan (0 = kontraktor / non-karyawan)';
COMMENT ON COLUMN dwh.dim_employee.employee_id IS 'Nomor induk karyawan (natural key)';
COMMENT ON COLUMN dwh.dim_employee.employee_name IS 'Nama karyawan (fiktif)';
COMMENT ON COLUMN dwh.dim_employee.department IS 'Departemen';
COMMENT ON COLUMN dwh.dim_employee.position IS 'Jabatan; ''Unknown'' jika kosong di sumber';
COMMENT ON COLUMN dwh.dim_employee.grade IS 'Level: Operator / Technician / Staff / Supervisor / Manager';
COMMENT ON COLUMN dwh.dim_employee.area_key IS 'Area penempatan karyawan';
COMMENT ON COLUMN dwh.dim_employee.hire_date IS 'Tanggal mulai bekerja';
COMMENT ON COLUMN dwh.dim_employee.status IS 'Status kepegawaian';

-- dim_customer: Pelanggan batubara, domestik (DMO) maupun ekspor.
CREATE TABLE dwh.dim_customer (
    customer_key            INTEGER        NOT NULL,
    customer_name           VARCHAR(100)   NOT NULL,
    country                 VARCHAR(50)    NOT NULL DEFAULT 'Unknown',
    customer_type           VARCHAR(20)    NOT NULL,
    market                  VARCHAR(20)    NOT NULL,
    CONSTRAINT pk_dim_customer PRIMARY KEY (customer_key),
    CONSTRAINT uq_dim_customer_customer_name UNIQUE (customer_name),
    CONSTRAINT ck_dim_customer_1 CHECK (customer_type IN ('Utility','Trader','Industry')),
    CONSTRAINT ck_dim_customer_2 CHECK (market IN ('Export','Domestic (DMO)'))
);
COMMENT ON TABLE dwh.dim_customer IS 'Pelanggan batubara, domestik (DMO) maupun ekspor.';
COMMENT ON COLUMN dwh.dim_customer.customer_key IS 'Surrogate key pelanggan';
COMMENT ON COLUMN dwh.dim_customer.customer_name IS 'Nama pelanggan (fiktif)';
COMMENT ON COLUMN dwh.dim_customer.country IS 'Negara pelanggan; ''Unknown'' jika kosong di sumber';
COMMENT ON COLUMN dwh.dim_customer.customer_type IS 'Tipe: Utility / Trader / Industry';
COMMENT ON COLUMN dwh.dim_customer.market IS 'Pasar: Export / Domestic (DMO)';

-- dim_destination: Tujuan pengiriman (pelabuhan/PLTU) beserta negara dan region.
CREATE TABLE dwh.dim_destination (
    destination_key         INTEGER        NOT NULL,
    destination_name        VARCHAR(60)    NOT NULL,
    country                 VARCHAR(50)    NOT NULL,
    region                  VARCHAR(30)    NOT NULL,
    CONSTRAINT pk_dim_destination PRIMARY KEY (destination_key),
    CONSTRAINT uq_dim_destination_destination_name UNIQUE (destination_name)
);
COMMENT ON TABLE dwh.dim_destination IS 'Tujuan pengiriman (pelabuhan/PLTU) beserta negara dan region.';
COMMENT ON COLUMN dwh.dim_destination.destination_key IS 'Surrogate key tujuan';
COMMENT ON COLUMN dwh.dim_destination.destination_name IS 'Nama pelabuhan / PLTU tujuan';
COMMENT ON COLUMN dwh.dim_destination.country IS 'Negara tujuan';
COMMENT ON COLUMN dwh.dim_destination.region IS 'Region: Domestic / East Asia / South Asia / Southeast Asia';

-- dim_stockpile: Stockpile ROM per area beserta kapasitas total.
CREATE TABLE dwh.dim_stockpile (
    stockpile_key           INTEGER        NOT NULL,
    stockpile_name          VARCHAR(60)    NOT NULL,
    area_key                INTEGER        NOT NULL,
    capacity_ton            INTEGER        NOT NULL,
    CONSTRAINT pk_dim_stockpile PRIMARY KEY (stockpile_key),
    CONSTRAINT uq_dim_stockpile_stockpile_name UNIQUE (stockpile_name),
    CONSTRAINT ck_dim_stockpile_1 CHECK (capacity_ton > 0),
    CONSTRAINT fk_dim_stockpile_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key)
);
COMMENT ON TABLE dwh.dim_stockpile IS 'Stockpile ROM per area beserta kapasitas total.';
COMMENT ON COLUMN dwh.dim_stockpile.stockpile_key IS 'Surrogate key stockpile';
COMMENT ON COLUMN dwh.dim_stockpile.stockpile_name IS 'Nama stockpile';
COMMENT ON COLUMN dwh.dim_stockpile.area_key IS 'Area pemilik stockpile';
COMMENT ON COLUMN dwh.dim_stockpile.capacity_ton IS 'Kapasitas total stockpile (ton)';

-- dim_cost_category: Kategori biaya operasional (8 kategori) dan sifat biayanya.
CREATE TABLE dwh.dim_cost_category (
    cost_category_key       INTEGER        NOT NULL,
    cost_category           VARCHAR(40)    NOT NULL,
    cost_group              VARCHAR(20)    NOT NULL,
    CONSTRAINT pk_dim_cost_category PRIMARY KEY (cost_category_key),
    CONSTRAINT uq_dim_cost_category_cost_category UNIQUE (cost_category),
    CONSTRAINT ck_dim_cost_category_1 CHECK (cost_group IN ('Variable','Fixed','Statutory'))
);
COMMENT ON TABLE dwh.dim_cost_category IS 'Kategori biaya operasional (8 kategori) dan sifat biayanya.';
COMMENT ON COLUMN dwh.dim_cost_category.cost_category_key IS 'Surrogate key kategori biaya';
COMMENT ON COLUMN dwh.dim_cost_category.cost_category IS 'Nama kategori (Fuel, Maintenance, Labor, Hauling & Logistics, Explosive & Drilling, Overburden Removal, Royalty & Levy, General & Overhead)';
COMMENT ON COLUMN dwh.dim_cost_category.cost_group IS 'Sifat biaya: Variable / Fixed / Statutory';

-- dim_incident_type: Klasifikasi insiden HSE beserta tingkat keparahan.
CREATE TABLE dwh.dim_incident_type (
    incident_type_key       INTEGER        NOT NULL,
    incident_type           VARCHAR(40)    NOT NULL,
    severity_level          SMALLINT       NOT NULL,
    is_recordable           SMALLINT       NOT NULL,
    is_lost_time            SMALLINT       NOT NULL,
    CONSTRAINT pk_dim_incident_type PRIMARY KEY (incident_type_key),
    CONSTRAINT uq_dim_incident_type_incident_type UNIQUE (incident_type),
    CONSTRAINT ck_dim_incident_type_1 CHECK (severity_level BETWEEN 1 AND 5),
    CONSTRAINT ck_dim_incident_type_2 CHECK (is_recordable IN (0,1)),
    CONSTRAINT ck_dim_incident_type_3 CHECK (is_lost_time IN (0,1))
);
COMMENT ON TABLE dwh.dim_incident_type IS 'Klasifikasi insiden HSE beserta tingkat keparahan.';
COMMENT ON COLUMN dwh.dim_incident_type.incident_type_key IS 'Surrogate key tipe insiden';
COMMENT ON COLUMN dwh.dim_incident_type.incident_type IS 'Nama tipe: Near Miss / First Aid Case / Property Damage / Medical Treatment Injury / Lost Time Injury';
COMMENT ON COLUMN dwh.dim_incident_type.severity_level IS 'Tingkat keparahan 1 (ringan) s/d 5 (berat)';
COMMENT ON COLUMN dwh.dim_incident_type.is_recordable IS '1 = termasuk recordable injury (MTI dan LTI)';
COMMENT ON COLUMN dwh.dim_incident_type.is_lost_time IS '1 = Lost Time Injury (dasar LTIFR)';

-- ===================== FAKTA =====================

-- fact_production: Produksi batubara dan pengupasan overburden per pit per shift per hari.
-- Grain: 1 baris = 1 tanggal x 1 pit x 1 shift
CREATE TABLE dwh.fact_production (
    production_id           BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    pit_key                 INTEGER        NOT NULL,
    shift_key               INTEGER        NOT NULL,
    coal_ton                NUMERIC(12,1)  NOT NULL,
    overburden_bcm          NUMERIC(12,1)  NOT NULL,
    working_hours           NUMERIC(8,2)   NOT NULL,
    CONSTRAINT pk_fact_production PRIMARY KEY (production_id),
    CONSTRAINT uq_fact_production_grain UNIQUE (date_key, pit_key, shift_key),
    CONSTRAINT ck_fact_production_1 CHECK (coal_ton >= 0),
    CONSTRAINT ck_fact_production_2 CHECK (overburden_bcm >= 0),
    CONSTRAINT ck_fact_production_3 CHECK (working_hours >= 0),
    CONSTRAINT fk_fact_production_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_production_pit_key FOREIGN KEY (pit_key) REFERENCES dwh.dim_pit (pit_key),
    CONSTRAINT fk_fact_production_shift_key FOREIGN KEY (shift_key) REFERENCES dwh.dim_shift (shift_key)
);
COMMENT ON TABLE dwh.fact_production IS 'Produksi batubara dan pengupasan overburden per pit per shift per hari. Grain: 1 baris = 1 tanggal x 1 pit x 1 shift.';
COMMENT ON COLUMN dwh.fact_production.production_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_production.date_key IS 'Tanggal produksi -> dim_date';
COMMENT ON COLUMN dwh.fact_production.pit_key IS 'Pit -> dim_pit';
COMMENT ON COLUMN dwh.fact_production.shift_key IS 'Shift -> dim_shift';
COMMENT ON COLUMN dwh.fact_production.coal_ton IS 'Batubara terangkut ke stockpile (ton); = total volume hauling';
COMMENT ON COLUMN dwh.fact_production.overburden_bcm IS 'Overburden yang dikupas (BCM = bank cubic meter)';
COMMENT ON COLUMN dwh.fact_production.working_hours IS 'Jam operasi excavator + dump truck pada pit-shift tsb';

-- fact_hauling: Aktivitas hauling batubara per dump truck per shift (pit ke stockpile).
-- Grain: 1 baris = 1 tanggal x 1 dump truck x 1 shift (hanya shift dengan trip > 0)
CREATE TABLE dwh.fact_hauling (
    hauling_id              BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    equipment_key           INTEGER        NOT NULL,
    pit_key                 INTEGER        NOT NULL,
    shift_key               INTEGER        NOT NULL,
    trips                   INTEGER        NOT NULL,
    distance_km             NUMERIC(10,1)  NOT NULL,
    volume_ton              NUMERIC(12,1)  NOT NULL,
    CONSTRAINT pk_fact_hauling PRIMARY KEY (hauling_id),
    CONSTRAINT uq_fact_hauling_grain UNIQUE (date_key, equipment_key, shift_key),
    CONSTRAINT ck_fact_hauling_1 CHECK (trips > 0),
    CONSTRAINT ck_fact_hauling_2 CHECK (distance_km > 0),
    CONSTRAINT ck_fact_hauling_3 CHECK (volume_ton > 0),
    CONSTRAINT fk_fact_hauling_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_hauling_equipment_key FOREIGN KEY (equipment_key) REFERENCES dwh.dim_equipment (equipment_key),
    CONSTRAINT fk_fact_hauling_pit_key FOREIGN KEY (pit_key) REFERENCES dwh.dim_pit (pit_key),
    CONSTRAINT fk_fact_hauling_shift_key FOREIGN KEY (shift_key) REFERENCES dwh.dim_shift (shift_key)
);
COMMENT ON TABLE dwh.fact_hauling IS 'Aktivitas hauling batubara per dump truck per shift (pit ke stockpile). Grain: 1 baris = 1 tanggal x 1 dump truck x 1 shift (hanya shift dengan trip > 0).';
COMMENT ON COLUMN dwh.fact_hauling.hauling_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_hauling.date_key IS 'Tanggal -> dim_date';
COMMENT ON COLUMN dwh.fact_hauling.equipment_key IS 'Dump truck -> dim_equipment';
COMMENT ON COLUMN dwh.fact_hauling.pit_key IS 'Pit asal angkut -> dim_pit';
COMMENT ON COLUMN dwh.fact_hauling.shift_key IS 'Shift -> dim_shift';
COMMENT ON COLUMN dwh.fact_hauling.trips IS 'Jumlah trip (ritase)';
COMMENT ON COLUMN dwh.fact_hauling.distance_km IS 'Total jarak tempuh pulang-pergi (km)';
COMMENT ON COLUMN dwh.fact_hauling.volume_ton IS 'Volume batubara terangkut (ton)';

-- fact_sales: Penjualan batubara per pengiriman (shipment).
-- Grain: 1 baris = 1 shipment / invoice
CREATE TABLE dwh.fact_sales (
    sales_id                BIGINT         NOT NULL,
    shipment_no             VARCHAR(20)    NOT NULL,
    invoice_no              VARCHAR(25)    NOT NULL,
    date_key                INTEGER        NOT NULL,
    transaction_date        DATE           NOT NULL,
    customer_key            INTEGER        NOT NULL,
    coal_type_key           INTEGER        NOT NULL,
    destination_key         INTEGER        NOT NULL,
    stockpile_key           INTEGER        NOT NULL,
    area_key                INTEGER        NOT NULL,
    incoterm                VARCHAR(5)     NOT NULL,
    volume_ton              NUMERIC(12,1)  NOT NULL,
    price_per_ton_usd       NUMERIC(10,2)  NOT NULL,
    revenue_usd             NUMERIC(16,2)  NOT NULL,
    CONSTRAINT pk_fact_sales PRIMARY KEY (sales_id),
    CONSTRAINT uq_fact_sales_shipment_no UNIQUE (shipment_no),
    CONSTRAINT uq_fact_sales_invoice_no UNIQUE (invoice_no),
    CONSTRAINT ck_fact_sales_1 CHECK (volume_ton > 0),
    CONSTRAINT ck_fact_sales_2 CHECK (price_per_ton_usd > 0),
    CONSTRAINT ck_fact_sales_3 CHECK (incoterm IN ('FOB','CIF')),
    CONSTRAINT ck_fact_sales_4 CHECK (ABS(revenue_usd - volume_ton * price_per_ton_usd) <= 0.011),
    CONSTRAINT fk_fact_sales_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_sales_customer_key FOREIGN KEY (customer_key) REFERENCES dwh.dim_customer (customer_key),
    CONSTRAINT fk_fact_sales_coal_type_key FOREIGN KEY (coal_type_key) REFERENCES dwh.dim_coal_type (coal_type_key),
    CONSTRAINT fk_fact_sales_destination_key FOREIGN KEY (destination_key) REFERENCES dwh.dim_destination (destination_key),
    CONSTRAINT fk_fact_sales_stockpile_key FOREIGN KEY (stockpile_key) REFERENCES dwh.dim_stockpile (stockpile_key),
    CONSTRAINT fk_fact_sales_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key)
);
COMMENT ON TABLE dwh.fact_sales IS 'Penjualan batubara per pengiriman (shipment). Grain: 1 baris = 1 shipment / invoice.';
COMMENT ON COLUMN dwh.fact_sales.sales_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_sales.shipment_no IS 'Nomor shipment (natural key)';
COMMENT ON COLUMN dwh.fact_sales.invoice_no IS 'Nomor invoice (natural key)';
COMMENT ON COLUMN dwh.fact_sales.date_key IS 'Tanggal pengiriman -> dim_date';
COMMENT ON COLUMN dwh.fact_sales.transaction_date IS 'Tanggal transaksi (sudah distandarkan ISO oleh ETL)';
COMMENT ON COLUMN dwh.fact_sales.customer_key IS 'Pelanggan -> dim_customer';
COMMENT ON COLUMN dwh.fact_sales.coal_type_key IS 'Jenis batubara -> dim_coal_type';
COMMENT ON COLUMN dwh.fact_sales.destination_key IS 'Tujuan -> dim_destination';
COMMENT ON COLUMN dwh.fact_sales.stockpile_key IS 'Stockpile asal muat -> dim_stockpile';
COMMENT ON COLUMN dwh.fact_sales.area_key IS 'Area asal (denormalisasi dari stockpile) -> dim_mining_area';
COMMENT ON COLUMN dwh.fact_sales.incoterm IS 'Incoterm: FOB / CIF';
COMMENT ON COLUMN dwh.fact_sales.volume_ton IS 'Volume penjualan (ton)';
COMMENT ON COLUMN dwh.fact_sales.price_per_ton_usd IS 'Harga jual (USD/ton); jangan dijumlahkan, hitung ASP = revenue / volume';
COMMENT ON COLUMN dwh.fact_sales.revenue_usd IS 'Pendapatan = volume x harga (USD)';

-- fact_inventory: Saldo harian stockpile per jenis batubara (opening, masuk, keluar, closing).
-- Grain: 1 baris = 1 tanggal x 1 stockpile x 1 jenis batubara
CREATE TABLE dwh.fact_inventory (
    inventory_id            BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    stockpile_key           INTEGER        NOT NULL,
    coal_type_key           INTEGER        NOT NULL,
    opening_ton             NUMERIC(12,1)  NOT NULL,
    in_ton                  NUMERIC(12,1)  NOT NULL,
    out_ton                 NUMERIC(12,1)  NOT NULL,
    closing_ton             NUMERIC(12,1)  NOT NULL,
    CONSTRAINT pk_fact_inventory PRIMARY KEY (inventory_id),
    CONSTRAINT uq_fact_inventory_grain UNIQUE (date_key, stockpile_key, coal_type_key),
    CONSTRAINT ck_fact_inventory_1 CHECK (opening_ton >= 0),
    CONSTRAINT ck_fact_inventory_2 CHECK (in_ton >= 0),
    CONSTRAINT ck_fact_inventory_3 CHECK (out_ton >= 0),
    CONSTRAINT ck_fact_inventory_4 CHECK (closing_ton >= 0),
    CONSTRAINT ck_fact_inventory_5 CHECK (ABS(opening_ton + in_ton - out_ton - closing_ton) < 0.11),
    CONSTRAINT fk_fact_inventory_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_inventory_stockpile_key FOREIGN KEY (stockpile_key) REFERENCES dwh.dim_stockpile (stockpile_key),
    CONSTRAINT fk_fact_inventory_coal_type_key FOREIGN KEY (coal_type_key) REFERENCES dwh.dim_coal_type (coal_type_key)
);
COMMENT ON TABLE dwh.fact_inventory IS 'Saldo harian stockpile per jenis batubara (opening, masuk, keluar, closing). Grain: 1 baris = 1 tanggal x 1 stockpile x 1 jenis batubara.';
COMMENT ON COLUMN dwh.fact_inventory.inventory_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_inventory.date_key IS 'Tanggal -> dim_date';
COMMENT ON COLUMN dwh.fact_inventory.stockpile_key IS 'Stockpile -> dim_stockpile';
COMMENT ON COLUMN dwh.fact_inventory.coal_type_key IS 'Jenis batubara -> dim_coal_type';
COMMENT ON COLUMN dwh.fact_inventory.opening_ton IS 'Stok awal hari (ton)';
COMMENT ON COLUMN dwh.fact_inventory.in_ton IS 'Penerimaan dari produksi (ton)';
COMMENT ON COLUMN dwh.fact_inventory.out_ton IS 'Pengeluaran untuk penjualan (ton)';
COMMENT ON COLUMN dwh.fact_inventory.closing_ton IS 'Stok akhir hari (ton); semi-aditif: tidak boleh dijumlah lintas waktu';

-- fact_cost: Biaya operasional bulanan (aktual vs budget) per area per kategori biaya.
-- Grain: 1 baris = 1 bulan (date_key = tanggal 1) x 1 area x 1 kategori biaya
CREATE TABLE dwh.fact_cost (
    cost_id                 BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    area_key                INTEGER        NOT NULL,
    cost_category_key       INTEGER        NOT NULL,
    actual_cost_usd         NUMERIC(16,2)  NOT NULL,
    budget_cost_usd         NUMERIC(16,2)  NOT NULL,
    CONSTRAINT pk_fact_cost PRIMARY KEY (cost_id),
    CONSTRAINT uq_fact_cost_grain UNIQUE (date_key, area_key, cost_category_key),
    CONSTRAINT ck_fact_cost_1 CHECK (actual_cost_usd >= 0),
    CONSTRAINT ck_fact_cost_2 CHECK (budget_cost_usd > 0),
    CONSTRAINT fk_fact_cost_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_cost_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key),
    CONSTRAINT fk_fact_cost_cost_category_key FOREIGN KEY (cost_category_key) REFERENCES dwh.dim_cost_category (cost_category_key)
);
COMMENT ON TABLE dwh.fact_cost IS 'Biaya operasional bulanan (aktual vs budget) per area per kategori biaya. Grain: 1 baris = 1 bulan (date_key = tanggal 1) x 1 area x 1 kategori biaya.';
COMMENT ON COLUMN dwh.fact_cost.cost_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_cost.date_key IS 'Awal bulan (tanggal 1) -> dim_date';
COMMENT ON COLUMN dwh.fact_cost.area_key IS 'Area -> dim_mining_area';
COMMENT ON COLUMN dwh.fact_cost.cost_category_key IS 'Kategori biaya -> dim_cost_category';
COMMENT ON COLUMN dwh.fact_cost.actual_cost_usd IS 'Biaya aktual (USD)';
COMMENT ON COLUMN dwh.fact_cost.budget_cost_usd IS 'Biaya anggaran (USD)';

-- fact_equipment_usage: Pemakaian alat berat per alat per shift: jam operasi, standby, breakdown, dan preventive maintenance.
-- Grain: 1 baris = 1 tanggal x 1 alat x 1 shift
CREATE TABLE dwh.fact_equipment_usage (
    usage_id                BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    equipment_key           INTEGER        NOT NULL,
    shift_key               INTEGER        NOT NULL,
    scheduled_hrs           NUMERIC(5,2)   NOT NULL,
    operating_hrs           NUMERIC(5,2)   NOT NULL,
    standby_hrs             NUMERIC(5,2)   NOT NULL,
    breakdown_hrs           NUMERIC(5,2)   NOT NULL,
    pm_hrs                  NUMERIC(5,2)   NOT NULL,
    CONSTRAINT pk_fact_equipment_usage PRIMARY KEY (usage_id),
    CONSTRAINT uq_fact_equipment_usage_grain UNIQUE (date_key, equipment_key, shift_key),
    CONSTRAINT ck_fact_equipment_usage_1 CHECK (operating_hrs >= 0),
    CONSTRAINT ck_fact_equipment_usage_2 CHECK (standby_hrs >= 0),
    CONSTRAINT ck_fact_equipment_usage_3 CHECK (breakdown_hrs >= 0),
    CONSTRAINT ck_fact_equipment_usage_4 CHECK (pm_hrs >= 0),
    CONSTRAINT ck_fact_equipment_usage_5 CHECK (ABS(operating_hrs + standby_hrs + breakdown_hrs + pm_hrs - scheduled_hrs) < 0.011),
    CONSTRAINT fk_fact_equipment_usage_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_equipment_usage_equipment_key FOREIGN KEY (equipment_key) REFERENCES dwh.dim_equipment (equipment_key),
    CONSTRAINT fk_fact_equipment_usage_shift_key FOREIGN KEY (shift_key) REFERENCES dwh.dim_shift (shift_key)
);
COMMENT ON TABLE dwh.fact_equipment_usage IS 'Pemakaian alat berat per alat per shift: jam operasi, standby, breakdown, dan preventive maintenance. Grain: 1 baris = 1 tanggal x 1 alat x 1 shift.';
COMMENT ON COLUMN dwh.fact_equipment_usage.usage_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_equipment_usage.date_key IS 'Tanggal -> dim_date';
COMMENT ON COLUMN dwh.fact_equipment_usage.equipment_key IS 'Alat -> dim_equipment';
COMMENT ON COLUMN dwh.fact_equipment_usage.shift_key IS 'Shift -> dim_shift';
COMMENT ON COLUMN dwh.fact_equipment_usage.scheduled_hrs IS 'Jam terjadwal (8 per shift)';
COMMENT ON COLUMN dwh.fact_equipment_usage.operating_hrs IS 'Jam alat benar-benar beroperasi';
COMMENT ON COLUMN dwh.fact_equipment_usage.standby_hrs IS 'Jam standby (hujan, antri, menunggu)';
COMMENT ON COLUMN dwh.fact_equipment_usage.breakdown_hrs IS 'Jam rusak / corrective downtime';
COMMENT ON COLUMN dwh.fact_equipment_usage.pm_hrs IS 'Jam preventive maintenance terjadwal';

-- fact_maintenance: Work order maintenance (corrective dan preventive) beserta downtime dan biaya.
-- Grain: 1 baris = 1 work order
CREATE TABLE dwh.fact_maintenance (
    wo_id                   BIGINT         NOT NULL,
    wo_number               VARCHAR(20)    NOT NULL,
    date_key                INTEGER        NOT NULL,
    transaction_date        DATE           NOT NULL,
    equipment_key           INTEGER        NOT NULL,
    wo_type                 VARCHAR(15)    NOT NULL,
    downtime_hrs            NUMERIC(5,2)   NOT NULL,
    maintenance_cost_usd    NUMERIC(12,2)  NOT NULL,
    CONSTRAINT pk_fact_maintenance PRIMARY KEY (wo_id),
    CONSTRAINT uq_fact_maintenance_wo_number UNIQUE (wo_number),
    CONSTRAINT ck_fact_maintenance_1 CHECK (wo_type IN ('Corrective','Preventive')),
    CONSTRAINT ck_fact_maintenance_2 CHECK (downtime_hrs > 0),
    CONSTRAINT ck_fact_maintenance_3 CHECK (maintenance_cost_usd >= 0),
    CONSTRAINT fk_fact_maintenance_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_maintenance_equipment_key FOREIGN KEY (equipment_key) REFERENCES dwh.dim_equipment (equipment_key)
);
COMMENT ON TABLE dwh.fact_maintenance IS 'Work order maintenance (corrective dan preventive) beserta downtime dan biaya. Grain: 1 baris = 1 work order.';
COMMENT ON COLUMN dwh.fact_maintenance.wo_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_maintenance.wo_number IS 'Nomor work order (natural key)';
COMMENT ON COLUMN dwh.fact_maintenance.date_key IS 'Tanggal WO -> dim_date';
COMMENT ON COLUMN dwh.fact_maintenance.transaction_date IS 'Tanggal transaksi (sudah distandarkan ISO oleh ETL)';
COMMENT ON COLUMN dwh.fact_maintenance.equipment_key IS 'Alat -> dim_equipment';
COMMENT ON COLUMN dwh.fact_maintenance.wo_type IS 'Corrective / Preventive';
COMMENT ON COLUMN dwh.fact_maintenance.downtime_hrs IS 'Jam downtime akibat WO';
COMMENT ON COLUMN dwh.fact_maintenance.maintenance_cost_usd IS 'Biaya WO (USD)';

-- fact_fuel: Konsumsi bahan bakar harian per alat.
-- Grain: 1 baris = 1 tanggal x 1 alat
CREATE TABLE dwh.fact_fuel (
    fuel_id                 BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    equipment_key           INTEGER        NOT NULL,
    fuel_liter              NUMERIC(10,1)  NOT NULL,
    fuel_cost_usd           NUMERIC(12,2)  NOT NULL,
    CONSTRAINT pk_fact_fuel PRIMARY KEY (fuel_id),
    CONSTRAINT uq_fact_fuel_grain UNIQUE (date_key, equipment_key),
    CONSTRAINT ck_fact_fuel_1 CHECK (fuel_liter > 0),
    CONSTRAINT ck_fact_fuel_2 CHECK (fuel_cost_usd > 0),
    CONSTRAINT fk_fact_fuel_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_fuel_equipment_key FOREIGN KEY (equipment_key) REFERENCES dwh.dim_equipment (equipment_key)
);
COMMENT ON TABLE dwh.fact_fuel IS 'Konsumsi bahan bakar harian per alat. Grain: 1 baris = 1 tanggal x 1 alat.';
COMMENT ON COLUMN dwh.fact_fuel.fuel_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_fuel.date_key IS 'Tanggal -> dim_date';
COMMENT ON COLUMN dwh.fact_fuel.equipment_key IS 'Alat -> dim_equipment';
COMMENT ON COLUMN dwh.fact_fuel.fuel_liter IS 'Konsumsi BBM (liter)';
COMMENT ON COLUMN dwh.fact_fuel.fuel_cost_usd IS 'Biaya BBM (USD)';

-- fact_coal_quality: Hasil sampling kualitas batubara di stockpile (setiap 2 hari per stockpile-jenis).
-- Grain: 1 baris = 1 sampel (tanggal x stockpile x jenis batubara)
CREATE TABLE dwh.fact_coal_quality (
    sample_id               BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    stockpile_key           INTEGER        NOT NULL,
    coal_type_key           INTEGER        NOT NULL,
    gcv_gar_kcal            INTEGER        NOT NULL,
    total_moisture_pct      NUMERIC(5,2)   NOT NULL,
    ash_pct                 NUMERIC(5,2),
    sulphur_pct             NUMERIC(4,2),
    CONSTRAINT pk_fact_coal_quality PRIMARY KEY (sample_id),
    CONSTRAINT uq_fact_coal_quality_grain UNIQUE (date_key, stockpile_key, coal_type_key),
    CONSTRAINT ck_fact_coal_quality_1 CHECK (gcv_gar_kcal BETWEEN 3000 AND 7000),
    CONSTRAINT ck_fact_coal_quality_2 CHECK (total_moisture_pct BETWEEN 0 AND 60),
    CONSTRAINT ck_fact_coal_quality_3 CHECK (ash_pct >= 0),
    CONSTRAINT ck_fact_coal_quality_4 CHECK (sulphur_pct >= 0),
    CONSTRAINT fk_fact_coal_quality_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_coal_quality_stockpile_key FOREIGN KEY (stockpile_key) REFERENCES dwh.dim_stockpile (stockpile_key),
    CONSTRAINT fk_fact_coal_quality_coal_type_key FOREIGN KEY (coal_type_key) REFERENCES dwh.dim_coal_type (coal_type_key)
);
COMMENT ON TABLE dwh.fact_coal_quality IS 'Hasil sampling kualitas batubara di stockpile (setiap 2 hari per stockpile-jenis). Grain: 1 baris = 1 sampel (tanggal x stockpile x jenis batubara).';
COMMENT ON COLUMN dwh.fact_coal_quality.sample_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_coal_quality.date_key IS 'Tanggal sampling -> dim_date';
COMMENT ON COLUMN dwh.fact_coal_quality.stockpile_key IS 'Stockpile -> dim_stockpile';
COMMENT ON COLUMN dwh.fact_coal_quality.coal_type_key IS 'Jenis batubara -> dim_coal_type';
COMMENT ON COLUMN dwh.fact_coal_quality.gcv_gar_kcal IS 'Nilai kalori GAR (kcal/kg)';
COMMENT ON COLUMN dwh.fact_coal_quality.total_moisture_pct IS 'Total moisture (%)';
COMMENT ON COLUMN dwh.fact_coal_quality.ash_pct IS 'Kadar ash (%); NULL jika tidak terukur (tidak diimputasi)';
COMMENT ON COLUMN dwh.fact_coal_quality.sulphur_pct IS 'Kadar sulphur (%); NULL jika tidak terukur (tidak diimputasi)';

-- fact_hse: Kejadian insiden HSE (near miss s/d lost time injury).
-- Grain: 1 baris = 1 insiden
CREATE TABLE dwh.fact_hse (
    incident_id             BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    transaction_date        DATE           NOT NULL,
    area_key                INTEGER        NOT NULL,
    incident_type_key       INTEGER        NOT NULL,
    employee_key            INTEGER        NOT NULL,
    lost_days               NUMERIC(5,1)   NOT NULL,
    CONSTRAINT pk_fact_hse PRIMARY KEY (incident_id),
    CONSTRAINT ck_fact_hse_1 CHECK (lost_days >= 0),
    CONSTRAINT ck_fact_hse_2 CHECK ((lost_days > 0) = (incident_type_key = 5)),
    CONSTRAINT fk_fact_hse_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_hse_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key),
    CONSTRAINT fk_fact_hse_incident_type_key FOREIGN KEY (incident_type_key) REFERENCES dwh.dim_incident_type (incident_type_key),
    CONSTRAINT fk_fact_hse_employee_key FOREIGN KEY (employee_key) REFERENCES dwh.dim_employee (employee_key)
);
COMMENT ON TABLE dwh.fact_hse IS 'Kejadian insiden HSE (near miss s/d lost time injury). Grain: 1 baris = 1 insiden.';
COMMENT ON COLUMN dwh.fact_hse.incident_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_hse.date_key IS 'Tanggal insiden -> dim_date';
COMMENT ON COLUMN dwh.fact_hse.transaction_date IS 'Tanggal transaksi (sudah distandarkan ISO oleh ETL)';
COMMENT ON COLUMN dwh.fact_hse.area_key IS 'Area kejadian -> dim_mining_area';
COMMENT ON COLUMN dwh.fact_hse.incident_type_key IS 'Tipe insiden -> dim_incident_type';
COMMENT ON COLUMN dwh.fact_hse.employee_key IS 'Karyawan terlibat -> dim_employee (0 = kontraktor)';
COMMENT ON COLUMN dwh.fact_hse.lost_days IS 'Hari kerja hilang (hanya LTI yang > 0)';

-- fact_hse_exposure: Jam kerja (exposure) bulanan per area; penyebut perhitungan LTIFR.
-- Grain: 1 baris = 1 bulan (date_key = tanggal 1) x 1 area
CREATE TABLE dwh.fact_hse_exposure (
    exposure_id             BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    area_key                INTEGER        NOT NULL,
    employee_manhours       NUMERIC(12,1)  NOT NULL,
    contractor_manhours     NUMERIC(12,1)  NOT NULL,
    manhours_worked         NUMERIC(12,1)  NOT NULL,
    CONSTRAINT pk_fact_hse_exposure PRIMARY KEY (exposure_id),
    CONSTRAINT uq_fact_hse_exposure_grain UNIQUE (date_key, area_key),
    CONSTRAINT ck_fact_hse_exposure_1 CHECK (manhours_worked > 0),
    CONSTRAINT ck_fact_hse_exposure_2 CHECK (ABS(manhours_worked - employee_manhours - contractor_manhours) < 0.11),
    CONSTRAINT fk_fact_hse_exposure_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_hse_exposure_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key)
);
COMMENT ON TABLE dwh.fact_hse_exposure IS 'Jam kerja (exposure) bulanan per area; penyebut perhitungan LTIFR. Grain: 1 baris = 1 bulan (date_key = tanggal 1) x 1 area.';
COMMENT ON COLUMN dwh.fact_hse_exposure.exposure_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_hse_exposure.date_key IS 'Awal bulan -> dim_date';
COMMENT ON COLUMN dwh.fact_hse_exposure.area_key IS 'Area -> dim_mining_area';
COMMENT ON COLUMN dwh.fact_hse_exposure.employee_manhours IS 'Jam kerja karyawan (dari fact_employee_perf)';
COMMENT ON COLUMN dwh.fact_hse_exposure.contractor_manhours IS 'Jam kerja kontraktor';
COMMENT ON COLUMN dwh.fact_hse_exposure.manhours_worked IS 'Total jam kerja (karyawan + kontraktor)';

-- fact_employee_perf: Kinerja dan biaya tenaga kerja bulanan per karyawan.
-- Grain: 1 baris = 1 bulan (date_key = tanggal 1) x 1 karyawan
CREATE TABLE dwh.fact_employee_perf (
    perf_id                 BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    employee_key            INTEGER        NOT NULL,
    attendance_pct          NUMERIC(5,1)   NOT NULL,
    productivity_score      NUMERIC(5,1),
    overtime_hrs            NUMERIC(6,1)   NOT NULL,
    worked_hours            NUMERIC(7,1)   NOT NULL,
    labor_cost_usd          NUMERIC(12,2)  NOT NULL,
    CONSTRAINT pk_fact_employee_perf PRIMARY KEY (perf_id),
    CONSTRAINT uq_fact_employee_perf_grain UNIQUE (date_key, employee_key),
    CONSTRAINT ck_fact_employee_perf_1 CHECK (attendance_pct BETWEEN 0 AND 100),
    CONSTRAINT ck_fact_employee_perf_2 CHECK (productivity_score BETWEEN 0 AND 100),
    CONSTRAINT ck_fact_employee_perf_3 CHECK (overtime_hrs >= 0),
    CONSTRAINT ck_fact_employee_perf_4 CHECK (worked_hours >= 0),
    CONSTRAINT ck_fact_employee_perf_5 CHECK (labor_cost_usd >= 0),
    CONSTRAINT fk_fact_employee_perf_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_employee_perf_employee_key FOREIGN KEY (employee_key) REFERENCES dwh.dim_employee (employee_key)
);
COMMENT ON TABLE dwh.fact_employee_perf IS 'Kinerja dan biaya tenaga kerja bulanan per karyawan. Grain: 1 baris = 1 bulan (date_key = tanggal 1) x 1 karyawan.';
COMMENT ON COLUMN dwh.fact_employee_perf.perf_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_employee_perf.date_key IS 'Awal bulan -> dim_date';
COMMENT ON COLUMN dwh.fact_employee_perf.employee_key IS 'Karyawan -> dim_employee';
COMMENT ON COLUMN dwh.fact_employee_perf.attendance_pct IS 'Persentase kehadiran';
COMMENT ON COLUMN dwh.fact_employee_perf.productivity_score IS 'Skor produktivitas 0-100; NULL jika tidak dinilai';
COMMENT ON COLUMN dwh.fact_employee_perf.overtime_hrs IS 'Jam lembur';
COMMENT ON COLUMN dwh.fact_employee_perf.worked_hours IS 'Total jam kerja termasuk lembur';
COMMENT ON COLUMN dwh.fact_employee_perf.labor_cost_usd IS 'Biaya tenaga kerja (gaji + lembur, USD)';

-- fact_target: Target operasional bulanan per area (produksi, overburden, penjualan, revenue, availability, utilization, LTIFR).
-- Grain: 1 baris = 1 bulan (date_key = tanggal 1) x 1 area
CREATE TABLE dwh.fact_target (
    target_id               BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    area_key                INTEGER        NOT NULL,
    target_coal_ton         NUMERIC(14,1)  NOT NULL,
    target_overburden_bcm   NUMERIC(14,1)  NOT NULL,
    target_sales_ton        NUMERIC(14,1)  NOT NULL,
    target_revenue_usd      NUMERIC(16,2)  NOT NULL,
    target_availability_pct NUMERIC(5,1)   NOT NULL,
    target_utilization_pct  NUMERIC(5,1)   NOT NULL,
    target_ltifr            NUMERIC(4,2)   NOT NULL,
    CONSTRAINT pk_fact_target PRIMARY KEY (target_id),
    CONSTRAINT uq_fact_target_grain UNIQUE (date_key, area_key),
    CONSTRAINT ck_fact_target_1 CHECK (target_coal_ton > 0),
    CONSTRAINT ck_fact_target_2 CHECK (target_overburden_bcm > 0),
    CONSTRAINT ck_fact_target_3 CHECK (target_sales_ton >= 0),
    CONSTRAINT ck_fact_target_4 CHECK (target_revenue_usd >= 0),
    CONSTRAINT fk_fact_target_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_target_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key)
);
COMMENT ON TABLE dwh.fact_target IS 'Target operasional bulanan per area (produksi, overburden, penjualan, revenue, availability, utilization, LTIFR). Grain: 1 baris = 1 bulan (date_key = tanggal 1) x 1 area.';
COMMENT ON COLUMN dwh.fact_target.target_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_target.date_key IS 'Awal bulan -> dim_date';
COMMENT ON COLUMN dwh.fact_target.area_key IS 'Area -> dim_mining_area';
COMMENT ON COLUMN dwh.fact_target.target_coal_ton IS 'Target produksi batubara (ton)';
COMMENT ON COLUMN dwh.fact_target.target_overburden_bcm IS 'Target overburden (BCM)';
COMMENT ON COLUMN dwh.fact_target.target_sales_ton IS 'Target volume penjualan (ton)';
COMMENT ON COLUMN dwh.fact_target.target_revenue_usd IS 'Target revenue (USD)';
COMMENT ON COLUMN dwh.fact_target.target_availability_pct IS 'Target physical availability (%)';
COMMENT ON COLUMN dwh.fact_target.target_utilization_pct IS 'Target utilization (%)';
COMMENT ON COLUMN dwh.fact_target.target_ltifr IS 'Target LTIFR (per juta jam kerja)';

-- fact_weather: Curah hujan harian per area (faktor penjelas variasi produksi).
-- Grain: 1 baris = 1 tanggal x 1 area
CREATE TABLE dwh.fact_weather (
    weather_id              BIGINT         NOT NULL,
    date_key                INTEGER        NOT NULL,
    area_key                INTEGER        NOT NULL,
    rainfall_mm             NUMERIC(6,1)   NOT NULL,
    CONSTRAINT pk_fact_weather PRIMARY KEY (weather_id),
    CONSTRAINT uq_fact_weather_grain UNIQUE (date_key, area_key),
    CONSTRAINT ck_fact_weather_1 CHECK (rainfall_mm >= 0),
    CONSTRAINT fk_fact_weather_date_key FOREIGN KEY (date_key) REFERENCES dwh.dim_date (date_key),
    CONSTRAINT fk_fact_weather_area_key FOREIGN KEY (area_key) REFERENCES dwh.dim_mining_area (area_key)
);
COMMENT ON TABLE dwh.fact_weather IS 'Curah hujan harian per area (faktor penjelas variasi produksi). Grain: 1 baris = 1 tanggal x 1 area.';
COMMENT ON COLUMN dwh.fact_weather.weather_id IS 'Surrogate key baris fakta';
COMMENT ON COLUMN dwh.fact_weather.date_key IS 'Tanggal -> dim_date';
COMMENT ON COLUMN dwh.fact_weather.area_key IS 'Area -> dim_mining_area';
COMMENT ON COLUMN dwh.fact_weather.rainfall_mm IS 'Curah hujan harian (mm); jangan dijumlahkan lintas area';

