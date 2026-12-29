-- Proyek: End-to-End Coal Mining BI | Database: PostgreSQL 14+ | File ini DIHASILKAN oleh python/build_ddl_docs.py
-- Jalankan dari folder sql/ :  psql -d coal_mining_bi -f 00_run_all.sql
\set ON_ERROR_STOP on
\i 01_schemas_etl.sql
\i 02_dwh_tables.sql
\i 03_staging_tables.sql
\i 04_indexes.sql
