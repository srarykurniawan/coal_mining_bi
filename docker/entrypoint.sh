#!/usr/bin/env bash
# entrypoint.sh - orkestrasi pipeline Coal Mining BI di dalam kontainer (juga bisa dipakai di host).
# Perintah: auto | all | generate | validate | etl [full|incremental] | docs | psql [args] | shell | <perintah lain>
set -euo pipefail

APP_DIR="${APP_DIR:-/app}"
PY_DIR="$APP_DIR/python"
SQL_DIR="$APP_DIR/sql"

export PGHOST="${PGHOST:-db}"
export PGPORT="${PGPORT:-5432}"
export PGUSER="${PGUSER:-${POSTGRES_USER:-postgres}}"
export PGPASSWORD="${PGPASSWORD:-${POSTGRES_PASSWORD:-}}"
export PGDATABASE="${PGDATABASE:-${POSTGRES_DB:-coal_mining_bi}}"

AUTO_RUN="${AUTO_RUN:-once}"
ETL_MODE="${ETL_MODE:-full}"
ETL_CUTOFF="${ETL_CUTOFF:-}"
FORCE_REGEN="${FORCE_REGEN:-0}"

log() { printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }

wait_for_db() {
  local limit="${DB_WAIT_SECONDS:-120}" waited=0
  until pg_isready -q -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE"; do
    waited=$((waited + 2))
    if [ "$waited" -ge "$limit" ]; then
      log "ERROR: database belum siap setelah ${limit} detik (${PGHOST}:${PGPORT}/${PGDATABASE})"
      exit 1
    fi
    sleep 2
  done
  log "database siap (${PGHOST}:${PGPORT}/${PGDATABASE})"
}

psql_q() { psql -X -q -At -v ON_ERROR_STOP=1 "$@"; }

schema_exists() { [ "$(psql_q -c "SELECT to_regclass('dwh.fact_sales') IS NOT NULL")" = "t" ]; }

ensure_schema() {
  if schema_exists; then
    log "skema dwh sudah ada"
  else
    log "skema belum ada -> menjalankan sql/01..04"
    local f
    for f in 01_schemas_etl 02_dwh_tables 03_staging_tables 04_indexes; do
      psql_q -f "$SQL_DIR/$f.sql" > /dev/null
    done
  fi
}

is_loaded() {
  schema_exists && [ "$(psql_q -c "SELECT count(*) FROM dwh.fact_sales")" -gt 0 ]
}

raw_ready() {
  [ -f "$APP_DIR/data/raw/fact_sales.csv" ] && [ -f "$APP_DIR/data/raw/_anomaly_log.csv" ]
}

cmd_generate() {
  cd "$PY_DIR"
  log "generate data sintetis"
  python generate_data.py
  log "validasi data mentah (169 uji)"
  python validate.py
}

cmd_etl() {
  local mode="${1:-$ETL_MODE}"
  local args=(--mode "$mode")
  [ -n "$ETL_CUTOFF" ] && args+=(--cutoff "$ETL_CUTOFF")
  ensure_schema
  cd "$PY_DIR"
  log "ETL mode=${mode} cutoff=${ETL_CUTOFF:-tidak ada}"
  python run_etl.py "${args[@]}"
}

cmd_all() {
  if [ "$FORCE_REGEN" = "1" ] || ! raw_ready; then
    cmd_generate
  else
    log "data mentah sudah ada (set FORCE_REGEN=1 untuk membuat ulang)"
  fi
  cmd_etl "$ETL_MODE"
  log "pipeline selesai"
}

cmd_docs() {
  cd "$PY_DIR"
  python build_ddl_docs.py
  python build_powerbi_docs.py
  python analysis_insights.py
  python build_dashboard_spec.py
  python render_dashboard_mockups.py
}

cmd_auto() {
  case "$AUTO_RUN" in
    none)
      log "AUTO_RUN=none: pipeline tidak dijalankan. Jalankan manual: make pipeline" ;;
    once)
      if is_loaded; then
        log "data warehouse sudah terisi -> dilewati (AUTO_RUN=once)"
      else
        cmd_all
      fi ;;
    always)
      cmd_all ;;
    *)
      log "ERROR: AUTO_RUN tidak dikenal: '${AUTO_RUN}' (gunakan once | always | none)"
      exit 2 ;;
  esac
}

main() {
  local cmd="${1:-auto}"
  [ "$#" -gt 0 ] && shift
  case "$cmd" in
    auto)     wait_for_db; cmd_auto ;;
    all)      wait_for_db; cmd_all ;;
    generate) cmd_generate ;;
    validate) cd "$PY_DIR"; python validate.py ;;
    etl)      wait_for_db; cmd_etl "${1:-}" ;;
    docs)     wait_for_db; cmd_docs ;;
    psql)     wait_for_db; exec psql "$@" ;;
    shell|bash) exec bash ;;
    *)        exec "$cmd" "$@" ;;
  esac
}

main "$@"
