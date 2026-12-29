-- Proyek: End-to-End Coal Mining BI | Database: PostgreSQL 14+ | File ini DIHASILKAN oleh python/build_ddl_docs.py
-- Tahap 3 | 01: schema dan tabel audit ETL
CREATE SCHEMA IF NOT EXISTS staging;   -- data mentah apa adanya (semua TEXT) + metadata load
CREATE SCHEMA IF NOT EXISTS dwh;       -- data warehouse terstruktur: dim_* dan fact_* (star schema)
CREATE SCHEMA IF NOT EXISTS etl;       -- audit & monitoring proses ETL

COMMENT ON SCHEMA staging IS 'Landing area: salinan mentah CSV, semua kolom TEXT, tanpa constraint.';
COMMENT ON SCHEMA dwh     IS 'Data warehouse: star schema (dimension + fact) dengan PK/FK/CHECK lengkap.';
COMMENT ON SCHEMA etl     IS 'Log eksekusi ETL dan catatan masalah kualitas data.';

CREATE TABLE IF NOT EXISTS etl.load_log (
    load_id        BIGSERIAL    PRIMARY KEY,
    batch_id       INTEGER      NOT NULL,
    table_name     VARCHAR(60)  NOT NULL,
    load_type      VARCHAR(12)  NOT NULL CHECK (load_type IN ('FULL','INCREMENTAL')),
    started_at     TIMESTAMP    NOT NULL DEFAULT now(),
    finished_at    TIMESTAMP,
    rows_read      BIGINT,
    rows_loaded    BIGINT,
    rows_rejected  BIGINT,
    status         VARCHAR(10)  NOT NULL DEFAULT 'RUNNING' CHECK (status IN ('RUNNING','SUCCESS','FAILED')),
    message        TEXT
);
COMMENT ON TABLE etl.load_log IS 'Satu baris per tabel per eksekusi ETL (jumlah baris dibaca/dimuat/ditolak, status).';

CREATE TABLE IF NOT EXISTS etl.dq_issue (
    issue_id     BIGSERIAL    PRIMARY KEY,
    batch_id     INTEGER      NOT NULL,
    table_name   VARCHAR(60)  NOT NULL,
    column_name  VARCHAR(60),
    issue_type   VARCHAR(40)  NOT NULL,   -- duplicate_rows, null_values, non_iso_date_format, category_variants, ...
    row_count    BIGINT       NOT NULL,
    action_taken VARCHAR(120) NOT NULL,   -- mis. 'dedup', 'standardized to ISO', 'filled Unknown', 'kept NULL'
    logged_at    TIMESTAMP    NOT NULL DEFAULT now()
);
COMMENT ON TABLE etl.dq_issue IS 'Catatan masalah kualitas data yang ditemukan dan tindakan perbaikannya.';
