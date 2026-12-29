"""config.py - konfigurasi terpusat proyek Coal Mining BI.

Skema tabel (TABLES) adalah SINGLE SOURCE OF TRUTH: dipakai oleh generator,
validator, dan (nanti) ETL + DDL agar nama tabel/kolom selalu konsisten.
"""
import os
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load_dotenv():
    """Muat ROOT/.env ke os.environ (variabel yang sudah ada di environment TIDAK ditimpa). Format: KEY=VALUE, '#' = komentar."""
    f = ROOT / ".env"
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.split(" #", 1)[0].strip().strip('"').strip("'")
        os.environ.setdefault(k.strip(), v)


_load_dotenv()
RAW_DIR = ROOT / "data" / "raw"
DOCS_DIR = ROOT / "docs"

SEED = 20261219
START = pd.Timestamp("2023-01-01")
END = pd.Timestamp("2026-11-30")          # bulan lengkap terakhir
DATE_DIM_END = pd.Timestamp("2026-12-31")  # dim_date mencakup sampai akhir 2026

CURRENCY = "USD"

# ---- parameter bisnis (dipakai generator & validator) ----
DMO_CAP = {1: 38.0, 2: 52.0, 3: 70.0}      # harga DMO maksimum per coal_type_key (USD/ton)
ROYALTY_RATE = 0.09                        # royalti & levy terhadap revenue
ISO_DATE_RE = r"^\d{4}-\d{2}-\d{2}$"

# kolom: (cols, pk, fks)
def _t(cols, pk, fks=None):
    return {"cols": cols, "pk": pk, "fks": fks or {}}

TABLES = {
    # ---------------- DIMENSIONS ----------------
    "dim_date": _t(["date_key", "date", "year", "quarter", "month_no", "month_name", "year_month",
                    "week_of_year", "day_of_week_no", "day_name", "is_weekend"], "date_key"),
    "dim_mining_area": _t(["area_key", "area_name", "province", "mine_method"], "area_key"),
    "dim_pit": _t(["pit_key", "pit_name", "area_key", "coal_type_key", "strip_ratio_plan", "haul_distance_km"],
                  "pit_key", {"area_key": "dim_mining_area", "coal_type_key": "dim_coal_type"}),
    "dim_shift": _t(["shift_key", "shift_name", "start_time", "end_time"], "shift_key"),
    "dim_equipment": _t(["equipment_key", "equipment_code", "equipment_type", "brand", "model", "capacity",
                         "capacity_unit", "home_pit_key", "year_purchased"], "equipment_key",
                        {"home_pit_key": "dim_pit"}),
    "dim_employee": _t(["employee_key", "employee_id", "employee_name", "department", "position", "grade",
                        "area_key", "hire_date", "status"], "employee_key", {"area_key": "dim_mining_area"}),
    "dim_customer": _t(["customer_key", "customer_name", "country", "customer_type", "market"], "customer_key"),
    "dim_coal_type": _t(["coal_type_key", "coal_type", "gcv_gar_spec", "tm_max_pct", "ash_max_pct",
                         "sulphur_max_pct"], "coal_type_key"),
    "dim_destination": _t(["destination_key", "destination_name", "country", "region"], "destination_key"),
    "dim_stockpile": _t(["stockpile_key", "stockpile_name", "area_key", "capacity_ton"], "stockpile_key",
                        {"area_key": "dim_mining_area"}),
    "dim_cost_category": _t(["cost_category_key", "cost_category", "cost_group"], "cost_category_key"),
    "dim_incident_type": _t(["incident_type_key", "incident_type", "severity_level", "is_recordable",
                             "is_lost_time"], "incident_type_key"),
    # ---------------- FACTS ----------------
    "fact_production": _t(["production_id", "date_key", "pit_key", "shift_key", "coal_ton", "overburden_bcm",
                           "working_hours"], "production_id",
                          {"date_key": "dim_date", "pit_key": "dim_pit", "shift_key": "dim_shift"}),
    "fact_hauling": _t(["hauling_id", "date_key", "equipment_key", "pit_key", "shift_key", "trips",
                        "distance_km", "volume_ton"], "hauling_id",
                       {"date_key": "dim_date", "equipment_key": "dim_equipment", "pit_key": "dim_pit",
                        "shift_key": "dim_shift"}),
    "fact_sales": _t(["sales_id", "shipment_no", "invoice_no", "date_key", "transaction_date", "customer_key",
                      "coal_type_key", "destination_key", "stockpile_key", "area_key", "incoterm",
                      "volume_ton", "price_per_ton_usd", "revenue_usd"], "sales_id",
                     {"date_key": "dim_date", "customer_key": "dim_customer", "coal_type_key": "dim_coal_type",
                      "destination_key": "dim_destination", "stockpile_key": "dim_stockpile",
                      "area_key": "dim_mining_area"}),
    "fact_inventory": _t(["inventory_id", "date_key", "stockpile_key", "coal_type_key", "opening_ton",
                          "in_ton", "out_ton", "closing_ton"], "inventory_id",
                         {"date_key": "dim_date", "stockpile_key": "dim_stockpile",
                          "coal_type_key": "dim_coal_type"}),
    "fact_cost": _t(["cost_id", "date_key", "area_key", "cost_category_key", "actual_cost_usd",
                     "budget_cost_usd"], "cost_id",
                    {"date_key": "dim_date", "area_key": "dim_mining_area",
                     "cost_category_key": "dim_cost_category"}),
    "fact_equipment_usage": _t(["usage_id", "date_key", "equipment_key", "shift_key", "scheduled_hrs",
                                "operating_hrs", "standby_hrs", "breakdown_hrs", "pm_hrs"], "usage_id",
                               {"date_key": "dim_date", "equipment_key": "dim_equipment",
                                "shift_key": "dim_shift"}),
    "fact_maintenance": _t(["wo_id", "wo_number", "date_key", "transaction_date", "equipment_key", "wo_type",
                            "downtime_hrs", "maintenance_cost_usd"], "wo_id",
                           {"date_key": "dim_date", "equipment_key": "dim_equipment"}),
    "fact_fuel": _t(["fuel_id", "date_key", "equipment_key", "fuel_liter", "fuel_cost_usd"], "fuel_id",
                    {"date_key": "dim_date", "equipment_key": "dim_equipment"}),
    "fact_coal_quality": _t(["sample_id", "date_key", "stockpile_key", "coal_type_key", "gcv_gar_kcal",
                             "total_moisture_pct", "ash_pct", "sulphur_pct"], "sample_id",
                            {"date_key": "dim_date", "stockpile_key": "dim_stockpile",
                             "coal_type_key": "dim_coal_type"}),
    "fact_hse": _t(["incident_id", "date_key", "transaction_date", "area_key", "incident_type_key",
                    "employee_key", "lost_days"], "incident_id",
                   {"date_key": "dim_date", "area_key": "dim_mining_area",
                    "incident_type_key": "dim_incident_type", "employee_key": "dim_employee"}),
    "fact_hse_exposure": _t(["exposure_id", "date_key", "area_key", "employee_manhours",
                             "contractor_manhours", "manhours_worked"], "exposure_id",
                            {"date_key": "dim_date", "area_key": "dim_mining_area"}),
    "fact_employee_perf": _t(["perf_id", "date_key", "employee_key", "attendance_pct", "productivity_score",
                              "overtime_hrs", "worked_hours", "labor_cost_usd"], "perf_id",
                             {"date_key": "dim_date", "employee_key": "dim_employee"}),
    "fact_target": _t(["target_id", "date_key", "area_key", "target_coal_ton", "target_overburden_bcm",
                       "target_sales_ton", "target_revenue_usd", "target_availability_pct",
                       "target_utilization_pct", "target_ltifr"], "target_id",
                      {"date_key": "dim_date", "area_key": "dim_mining_area"}),
    "fact_weather": _t(["weather_id", "date_key", "area_key", "rainfall_mm"], "weather_id",
                       {"date_key": "dim_date", "area_key": "dim_mining_area"}),
}
