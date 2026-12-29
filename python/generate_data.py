"""generate_data.py - Generator dataset sintetis tambang batubara (2023-01 s/d 2026-11).

Prinsip konsistensi (rantai sebab-akibat, bukan angka acak berdiri sendiri):
  cuaca -> jam operasi alat (usage) -> trips hauling -> produksi batubara
  usage (breakdown/PM) -> work order maintenance ; usage -> bahan bakar
  produksi -> stockpile (inventory) -> shipment (sales) -> revenue
  fuel/maintenance/labor/sales/produksi -> biaya bulanan (fact_cost)
Setelah data bersih dibuat, anomali terkontrol disisipkan (duplikat, NULL, format tanggal,
variasi kategori) dan dicatat di data/raw/_anomaly_log.csv untuk diuji oleh validate.py
dan dibersihkan pada tahap ETL (Tahap 4).
"""
import re
import numpy as np
import pandas as pd
from config import *

rng = np.random.default_rng(SEED)

# ============================================================ KALENDER
dates = pd.date_range(START, END, freq="D")
ND = len(dates)
dkeys = (dates.year * 10000 + dates.month * 100 + dates.day).to_numpy()
midx = ((dates.year - dates[0].year) * 12 + dates.month - dates[0].month).to_numpy()
month_starts = pd.date_range(START, END, freq="MS")
NM = len(month_starts)
mkeys = (month_starts.year * 10000 + month_starts.month * 100 + 1).to_numpy()
infl_m = 1.03 ** ((month_starts.year - 2023) + (month_starts.month - 1) / 12).to_numpy()  # inflasi 3%/th
SHIFTS = [1, 2, 3]


def month_key(date_key):
    return (date_key // 100) * 100 + 1


def iso(date_key):
    s = pd.Series(date_key).astype(str)
    return (s.str[:4] + "-" + s.str[4:6] + "-" + s.str[6:8]).to_numpy()


# ============================================================ DIMENSI
dim_date_idx = pd.date_range(START, DATE_DIM_END, freq="D")
dim_date = pd.DataFrame({
    "date_key": (dim_date_idx.year * 10000 + dim_date_idx.month * 100 + dim_date_idx.day).to_numpy(),
    "date": dim_date_idx.strftime("%Y-%m-%d"),
    "year": dim_date_idx.year, "quarter": dim_date_idx.quarter, "month_no": dim_date_idx.month,
    "month_name": dim_date_idx.strftime("%B"), "year_month": dim_date_idx.strftime("%Y-%m"),
    "week_of_year": dim_date_idx.isocalendar().week.to_numpy(),
    "day_of_week_no": dim_date_idx.dayofweek + 1, "day_name": dim_date_idx.strftime("%A"),
    "is_weekend": (dim_date_idx.dayofweek >= 5).astype(int)})

dim_mining_area = pd.DataFrame({
    "area_key": [1, 2, 3], "area_name": ["Area Utara", "Area Tengah", "Area Selatan"],
    "province": ["Kalimantan Timur", "Kalimantan Timur", "Kalimantan Selatan"], "mine_method": ["Open Pit"] * 3})

dim_coal_type = pd.DataFrame({
    "coal_type_key": [1, 2, 3], "coal_type": ["Low CV GAR 4200", "Medium CV GAR 5000", "High CV GAR 5800"],
    "gcv_gar_spec": [4200, 5000, 5800], "tm_max_pct": [40.0, 34.0, 22.0],
    "ash_max_pct": [6.0, 7.0, 9.0], "sulphur_max_pct": [0.40, 0.70, 0.80]})
CT = {1: dict(gcv=(4200, 90), tm=(38.5, 1.2), ash=(4.5, 0.7), s=(0.28, 0.05), base=52.0),
      2: dict(gcv=(5000, 100), tm=(31.5, 1.3), ash=(5.5, 0.8), s=(0.50, 0.08), base=72.0),
      3: dict(gcv=(5800, 110), tm=(19.5, 1.0), ash=(7.0, 0.9), s=(0.60, 0.09), base=96.0)}

PIT_ROWS = [  # key, name, area, coal_type, sr_plan(diisi ulang dari aktual), haul_km, trucks, excavators, dozers, geo
    (1, "Pit Alpha", 1, 2, 6.5, 4.5, 8, 3, 2, 1.00),
    (2, "Pit Bravo", 1, 2, 7.0, 6.0, 7, 3, 1, 0.95),
    (3, "Pit Charlie", 1, 3, 8.0, 8.5, 6, 4, 2, 0.85),
    (4, "Pit Delta", 2, 1, 5.5, 3.5, 7, 3, 1, 1.10),
    (5, "Pit Echo", 2, 2, 6.8, 5.5, 6, 3, 2, 1.00),
    (6, "Pit Foxtrot", 2, 1, 6.0, 9.0, 5, 3, 1, 1.05),
    (7, "Pit Golf", 3, 3, 8.5, 7.0, 5, 3, 2, 0.80),
    (8, "Pit Hotel", 3, 2, 7.2, 4.0, 4, 2, 1, 0.95)]
dim_pit = pd.DataFrame([r[:6] for r in PIT_ROWS],
                       columns=["pit_key", "pit_name", "area_key", "coal_type_key", "strip_ratio_plan",
                                "haul_distance_km"])
pit_area = dim_pit.set_index("pit_key").area_key.to_dict()
pit_ct = dim_pit.set_index("pit_key").coal_type_key.to_dict()
pit_dist = dim_pit.set_index("pit_key").haul_distance_km.to_dict()
pit_geo = {r[0]: r[9] for r in PIT_ROWS}

dim_shift = pd.DataFrame({"shift_key": SHIFTS, "shift_name": ["Shift 1 (Pagi)", "Shift 2 (Sore)", "Shift 3 (Malam)"],
                          "start_time": ["06:00", "14:00", "22:00"], "end_time": ["14:00", "22:00", "06:00"]})

# ---- equipment ----
EQ_SPEC = {  # type: (models[(brand, model, capacity, unit, bcm_per_hr, burn_lph)], breakdown_p, wo_cost_per_hr, pm_cost, util_factor)
    "Excavator": ([("Komatsu", "PC1250-8", 6.7, "m3", 520, 105), ("Hitachi", "EX1200-6", 6.7, "m3", 505, 100),
                   ("Komatsu", "PC2000-8", 11.0, "m3", 780, 165)], 0.16, 350, 2500, 1.00),
    "Dump Truck": ([("Komatsu", "HD465-7R", 55, "ton", 0, 38), ("Caterpillar", "773E", 55, "ton", 0, 40),
                    ("Volvo", "A40G", 39, "ton", 0, 32)], 0.14, 180, 1500, 1.00),
    "Dozer": ([("Komatsu", "D155A-6", 8.8, "m3", 0, 36), ("Caterpillar", "D8R", 8.4, "m3", 0, 33)],
              0.12, 140, 1100, 0.80),
    "Grader": ([("Caterpillar", "140K", 4.3, "m", 0, 18), ("Komatsu", "GD705A-4", 4.0, "m", 0, 17)],
               0.09, 90, 700, 0.55)}
eq_rows, code_ctr = [], {"Excavator": 0, "Dump Truck": 0, "Dozer": 0, "Grader": 0}
prefix = {"Excavator": "EX", "Dump Truck": "DT", "Dozer": "DZ", "Grader": "GR"}
eq_hidden = {}
ek = 0
for pit_row in PIT_ROWS:
    pk = pit_row[0]
    plan = [("Excavator", pit_row[7]), ("Dump Truck", pit_row[6]), ("Dozer", pit_row[8]), ("Grader", 1)]
    for etype, n in plan:
        for _ in range(n):
            ek += 1
            code_ctr[etype] += 1
            brand, model, cap, unit, bcm, burn = EQ_SPEC[etype][0][rng.integers(len(EQ_SPEC[etype][0]))]
            eq_rows.append((ek, f"{prefix[etype]}-{code_ctr[etype]:03d}", etype, brand, model, cap, unit, pk,
                            int(rng.integers(2012, 2024))))
            eq_hidden[ek] = dict(bcm=bcm, burn=burn, type=etype)
dim_equipment = pd.DataFrame(eq_rows, columns=TABLES["dim_equipment"]["cols"])
E = len(dim_equipment)
eq_keys = dim_equipment.equipment_key.to_numpy()
eq_type = dim_equipment.equipment_type.to_numpy()
eq_pit = dim_equipment.home_pit_key.to_numpy()
eq_area = np.array([pit_area[p] for p in eq_pit])
type_map = dim_equipment.set_index("equipment_key").equipment_type.to_dict()
pit_map = dim_equipment.set_index("equipment_key").home_pit_key.to_dict()
area_map = {k: pit_area[p] for k, p in pit_map.items()}

# ---- stockpile / cost category / incident ----
dim_stockpile = pd.DataFrame({"stockpile_key": [1, 2, 3],
                              "stockpile_name": ["ROM Stockpile Utara", "ROM Stockpile Tengah", "ROM Stockpile Selatan"],
                              "area_key": [1, 2, 3], "capacity_ton": [300000, 280000, 250000]})
dim_cost_category = pd.DataFrame({
    "cost_category_key": range(1, 9),
    "cost_category": ["Fuel", "Maintenance", "Labor", "Hauling & Logistics", "Explosive & Drilling",
                      "Overburden Removal", "Royalty & Levy", "General & Overhead"],
    "cost_group": ["Variable", "Variable", "Fixed", "Variable", "Variable", "Variable", "Statutory", "Fixed"]})
dim_incident_type = pd.DataFrame({
    "incident_type_key": [1, 2, 3, 4, 5],
    "incident_type": ["Near Miss", "First Aid Case", "Property Damage", "Medical Treatment Injury",
                      "Lost Time Injury"],
    "severity_level": [1, 2, 3, 4, 5], "is_recordable": [0, 0, 0, 1, 1], "is_lost_time": [0, 0, 0, 0, 1]})

# ---- customer / destination ----
CUST = [  # nama, negara, tipe, market, bobot
    ("PT Nusantara Daya Listrik", "Indonesia", "Utility", "Domestic (DMO)", .10),
    ("PT Energi Jawa Perkasa", "Indonesia", "Utility", "Domestic (DMO)", .08),
    ("PT Semen Garuda Persada", "Indonesia", "Industry", "Domestic (DMO)", .04),
    ("PT Kertas Sumatera Makmur", "Indonesia", "Industry", "Domestic (DMO)", .03),
    ("Huadong Power Fuel Co.", "China", "Utility", "Export", .12),
    ("Shengda Coal Trading", "China", "Trader", "Export", .10),
    ("Pearl River Energy Ltd", "China", "Utility", "Export", .08),
    ("Bharat Thermal Fuels", "India", "Utility", "Export", .09),
    ("Gujarat Cement Industries", "India", "Industry", "Export", .06),
    ("Sakura Power Supply", "Japan", "Utility", "Export", .06),
    ("Hanbit Energy Corp", "South Korea", "Utility", "Export", .06),
    ("Saigon Thermal Power", "Vietnam", "Utility", "Export", .05),
    ("Luzon Coal Import Inc", "Philippines", "Trader", "Export", .04),
    ("Siam Industrial Fuels", "Thailand", "Industry", "Export", .03),
    ("Bengal Power Partners", "Bangladesh", "Utility", "Export", .03),
    ("Malaya Cement Berhad", "Malaysia", "Industry", "Export", .03)]
dim_customer = pd.DataFrame([(i + 1, *c[:4]) for i, c in enumerate(CUST)], columns=TABLES["dim_customer"]["cols"])
cust_w = np.array([c[4] for c in CUST])
cust_country = [c[1] for c in CUST]
cust_dom = np.array([c[3].startswith("Domestic") for c in CUST])

DEST = [("PLTU Suralaya", "Indonesia", "Domestic"), ("PLTU Paiton", "Indonesia", "Domestic"),
        ("Pelabuhan Semarang", "Indonesia", "Domestic"), ("Guangzhou", "China", "East Asia"),
        ("Qingdao", "China", "East Asia"), ("Ningbo", "China", "East Asia"), ("Mundra", "India", "South Asia"),
        ("Krishnapatnam", "India", "South Asia"), ("Kashima", "Japan", "East Asia"),
        ("Dangjin", "South Korea", "East Asia"), ("Haiphong", "Vietnam", "Southeast Asia"),
        ("Batangas", "Philippines", "Southeast Asia"), ("Map Ta Phut", "Thailand", "Southeast Asia"),
        ("Chittagong", "Bangladesh", "South Asia"), ("Port Klang", "Malaysia", "Southeast Asia")]
dim_destination = pd.DataFrame([(i + 1, *d) for i, d in enumerate(DEST)], columns=TABLES["dim_destination"]["cols"])
dest_by_country = {}
for i, d in enumerate(DEST):
    dest_by_country.setdefault(d[1], []).append(i + 1)
# preferensi tipe batubara per negara (baris=customer, kolom=coal_type 1..3)
pref = {"Japan": (0.2, 1, 3), "South Korea": (0.2, 1, 3), "India": (2, 1.5, 0.3), "Bangladesh": (2, 1.5, 0.3),
        "China": (1, 1.5, 1), "Indonesia": (1.5, 1.5, 0.5)}
cust_ct_w = np.array([[cust_w[i] * pref.get(cust_country[i], (1, 1, 1))[t] for t in range(3)]
                      for i in range(len(CUST))])
cust_ct_w = cust_ct_w / cust_ct_w.sum(axis=0)

# ---- karyawan ----
N_EMP = 1200
FIRST = ["Agus", "Budi", "Cahyo", "Dedi", "Eko", "Fajar", "Gunawan", "Hendra", "Irfan", "Joko", "Kurniawan", "Lukman",
         "Muhammad", "Nanda", "Oki", "Putra", "Rizki", "Slamet", "Teguh", "Udin", "Wahyu", "Yusuf", "Ahmad", "Bayu",
         "Siti", "Dewi", "Rina", "Ayu", "Fitri", "Lestari", "Maya", "Nur", "Sari", "Wulan", "Yuni", "Indah"]
LAST = ["Santoso", "Wijaya", "Pratama", "Saputra", "Hidayat", "Kusuma", "Nugroho", "Setiawan", "Rahman", "Hakim",
        "Firmansyah", "Susanto", "Purnomo", "Utomo", "Wibowo", "Lubis", "Siregar", "Nasution", "Harahap", "Simanjuntak",
        "Maulana", "Ramadhan", "Syahputra", "Permana", "Kurniawan", "Gunadi", "Halim", "Suryadi", "Anwar", "Basri"]
DEPT = {"Production": (.30, [("Mine Operator", "Operator", (750, 1100)), ("Mine Supervisor", "Supervisor", (1800, 2800)),
                             ("Mine Superintendent", "Manager", (3500, 5500))]),
        "Maintenance": (.22, [("Mechanic", "Technician", (900, 1300)), ("Maintenance Planner", "Staff", (1200, 2000)),
                              ("Maintenance Supervisor", "Supervisor", (1800, 2800))]),
        "Logistics & Hauling": (.12, [("Hauling Operator", "Operator", (750, 1100)),
                                      ("Logistics Staff", "Staff", (1200, 2000)),
                                      ("Logistics Supervisor", "Supervisor", (1800, 2800))]),
        "Engineering & Geology": (.08, [("Mine Planner", "Staff", (1400, 2200)), ("Geologist", "Staff", (1500, 2400)),
                                        ("Chief Engineer", "Manager", (3800, 6000))]),
        "HSE": (.06, [("Safety Officer", "Staff", (1200, 2000)), ("HSE Supervisor", "Supervisor", (1800, 2800))]),
        "Finance & Admin": (.07, [("Accounting Staff", "Staff", (1200, 2000)), ("Finance Manager", "Manager", (3500, 5500))]),
        "Procurement": (.05, [("Procurement Staff", "Staff", (1200, 2000)), ("Procurement Supervisor", "Supervisor", (1800, 2800))]),
        "HR & General Affairs": (.05, [("HR Staff", "Staff", (1200, 2000)), ("GA Supervisor", "Supervisor", (1800, 2800))]),
        "Commercial": (.05, [("Sales Staff", "Staff", (1300, 2100)), ("Commercial Manager", "Manager", (3500, 5800))])}
dnames = list(DEPT)
emp_rows, emp_salary = [], {}
for i in range(1, N_EMP + 1):
    d = dnames[rng.choice(len(dnames), p=[DEPT[x][0] for x in dnames])]
    pos, grade, (lo, hi) = DEPT[d][1][rng.choice(len(DEPT[d][1]), p=None)] if False else \
        DEPT[d][1][min(int(rng.choice([0, 1, 2], p=[.6, .3, .1])), len(DEPT[d][1]) - 1)]
    hire = pd.Timestamp("2008-01-01") + pd.Timedelta(days=int(rng.integers(0, (pd.Timestamp("2026-09-30") - pd.Timestamp("2008-01-01")).days)))
    emp_salary[i] = round(float(rng.uniform(lo, hi)), 2)
    emp_rows.append((i, f"EMP{i:05d}", f"{FIRST[rng.integers(len(FIRST))]} {LAST[rng.integers(len(LAST))]}", d, pos,
                     grade, int(rng.choice([1, 2, 3], p=[.38, .34, .28])), hire.strftime("%Y-%m-%d"), "Active"))
dim_employee = pd.DataFrame(emp_rows, columns=TABLES["dim_employee"]["cols"])
dim_employee = pd.concat([pd.DataFrame([(0, "CONTRACTOR", "Kontraktor / Non-Karyawan", "Contractor", "Contractor",
                                         "Contractor", 1, "2008-01-01", "N/A")], columns=dim_employee.columns),
                          dim_employee], ignore_index=True)

# ============================================================ CUACA
wet_p = np.array([.55, .55, .55, .42, .35, .25, .20, .20, .28, .38, .50, .55])
rain = np.zeros((3, ND))
for a in range(3):
    rainy = rng.random(ND) < wet_p[dates.month - 1]
    rain[a] = np.where(rainy, rng.gamma(1.6, 14.0, ND), 0.0).round(1)
rain_factor = 1 - np.clip(rain / 70.0, 0, 0.65)       # (3, ND)
fact_weather = pd.DataFrame({"date_key": np.tile(dkeys, 3), "area_key": np.repeat([1, 2, 3], ND),
                             "rainfall_mm": rain.reshape(-1)})

# ============================================================ USAGE ALAT (inti seluruh rantai)
base_p = np.array([EQ_SPEC[t][1] for t in eq_type])
age = dates.year.to_numpy()[None, :] - dim_equipment.year_purchased.to_numpy()[:, None]
p_bd = base_p[:, None] * np.clip(1 + 0.05 * (age - 6), 0.6, 2.0)
bd = np.where(rng.random((E, ND, 3)) < p_bd[:, :, None],
              np.round(rng.uniform(1, 8, (E, ND, 3)) * 2) / 2, 0.0)
pm = np.zeros((E, ND, 3))
month_days = [np.where(midx == m)[0] for m in range(NM)]
for e in range(E):                                     # 1 PM per bulan per unit
    for m in range(NM):
        d = rng.choice(month_days[m]); s = rng.integers(3)
        bd[e, d, s] = 0.0
        pm[e, d, s] = 6.0
remaining = 8.0 - bd - pm
rf = rain_factor[eq_area - 1][:, :, None]
delay = rng.uniform(0.04, 0.18, (E, ND, 3)) + np.array([0, 0, 0.03])[None, None, :]
util = np.array([EQ_SPEC[t][4] for t in eq_type])[:, None, None]
operating = np.round(remaining * rf * (1 - delay) * util, 2)
standby = np.round(remaining - operating, 2)

usage = pd.DataFrame({
    "date_key": np.tile(np.repeat(dkeys, 3), E), "equipment_key": np.repeat(eq_keys, ND * 3),
    "shift_key": np.tile(np.tile(SHIFTS, ND), E), "scheduled_hrs": 8.0,
    "operating_hrs": operating.reshape(-1), "standby_hrs": standby.reshape(-1),
    "breakdown_hrs": bd.reshape(-1), "pm_hrs": pm.reshape(-1)})
usage.insert(0, "usage_id", np.arange(1, len(usage) + 1))
usage["eq_type"] = usage.equipment_key.map(type_map)
usage["pit_key"] = usage.equipment_key.map(pit_map)

# ============================================================ HAULING -> PRODUCTION
tk = usage[usage.eq_type == "Dump Truck"].copy()
payload_map = dim_equipment.set_index("equipment_key").capacity.to_dict()
cycle_min = 2 * tk.pit_key.map(pit_dist) / 18.0 * 60 + 30          # kecepatan 18 km/jam + 30 mnt load/dump/antri
tph = 60.0 / cycle_min * (1 + 0.015 * (tk.date_key // 10000 - 2023))
tk["trips"] = np.round(tk.operating_hrs * tph * rng.uniform(0.9, 1.1, len(tk))).astype(int)
tk = tk[tk.trips > 0]
fact_hauling = pd.DataFrame({
    "date_key": tk.date_key.to_numpy(), "equipment_key": tk.equipment_key.to_numpy(),
    "pit_key": tk.pit_key.to_numpy(), "shift_key": tk.shift_key.to_numpy(), "trips": tk.trips.to_numpy(),
    "distance_km": (tk.trips * 2 * tk.pit_key.map(pit_dist)).round(1).to_numpy(),
    "volume_ton": (tk.trips * tk.equipment_key.map(payload_map) * rng.uniform(0.94, 1.0, len(tk))).round(1).to_numpy()})

ex = usage[usage.eq_type == "Excavator"].copy()
ex["ob"] = (ex.operating_hrs * ex.equipment_key.map(lambda k: eq_hidden[k]["bcm"]) *
            ex.pit_key.map(pit_geo) * rng.uniform(0.92, 1.08, len(ex))).round(1)
keys3 = ["date_key", "pit_key", "shift_key"]
coal = fact_hauling.groupby(keys3, as_index=False).volume_ton.sum().rename(columns={"volume_ton": "coal_ton"})
ob = ex.groupby(keys3, as_index=False).ob.sum().rename(columns={"ob": "overburden_bcm"})
hrs = pd.concat([ex[keys3 + ["operating_hrs"]], tk[keys3 + ["operating_hrs"]]]).groupby(keys3, as_index=False) \
    .operating_hrs.sum().rename(columns={"operating_hrs": "working_hours"})
fact_production = ob.merge(coal, on=keys3, how="left").merge(hrs, on=keys3, how="left")
fact_production["coal_ton"] = fact_production.coal_ton.fillna(0.0).round(1)
fact_production["overburden_bcm"] = fact_production.overburden_bcm.round(1)
fact_production["working_hours"] = fact_production.working_hours.round(2)
fact_production = fact_production.sort_values(keys3).reset_index(drop=True)
fact_production.insert(0, "production_id", np.arange(1, len(fact_production) + 1))
fact_production = fact_production[TABLES["fact_production"]["cols"]]

# strip ratio plan = SR aktual per pit (+ noise perencanaan kecil)
sr_act = fact_production.groupby("pit_key").apply(lambda g: g.overburden_bcm.sum() / g.coal_ton.sum(), include_groups=False)
dim_pit["strip_ratio_plan"] = (sr_act.reindex(dim_pit.pit_key).to_numpy() * rng.uniform(0.96, 1.04, len(dim_pit))).round(2)

# ============================================================ FUEL
fuel_price = np.zeros(NM); fuel_price[0] = 0.95
for t in range(1, NM):
    fuel_price[t] = np.clip(fuel_price[t - 1] * np.exp(0.15 * np.log(0.92 / fuel_price[t - 1]) + rng.normal(0, 0.035)), 0.72, 1.20)
fd = usage.groupby(["date_key", "equipment_key"], as_index=False)[["operating_hrs", "standby_hrs"]].sum()
burn = fd.equipment_key.map(lambda k: eq_hidden[k]["burn"])
fd["fuel_liter"] = ((fd.operating_hrs + 0.25 * fd.standby_hrs) * burn * rng.uniform(0.92, 1.08, len(fd))).round(1)
fd = fd[fd.fuel_liter > 0]
fd["fuel_cost_usd"] = (fd.fuel_liter * fuel_price[pd.Series(fd.date_key // 100).map(
    dict(zip((month_starts.year * 100 + month_starts.month).tolist(), range(NM)))).to_numpy()]).round(2)
fact_fuel = fd[["date_key", "equipment_key", "fuel_liter", "fuel_cost_usd"]].reset_index(drop=True)
fact_fuel.insert(0, "fuel_id", np.arange(1, len(fact_fuel) + 1))

# ============================================================ MAINTENANCE
mm_idx = dict(zip((month_starts.year * 100 + month_starts.month).tolist(), range(NM)))
ev = usage[(usage.breakdown_hrs > 0) | (usage.pm_hrs > 0)].copy()
ev["m"] = (ev.date_key // 100).map(mm_idx)
cost_hr = ev.eq_type.map(lambda t: EQ_SPEC[t][2]); pm_cost = ev.eq_type.map(lambda t: EQ_SPEC[t][3])
is_cm = ev.breakdown_hrs > 0
fact_maintenance = pd.DataFrame({
    "date_key": ev.date_key.to_numpy(), "equipment_key": ev.equipment_key.to_numpy(),
    "wo_type": np.where(is_cm, "Corrective", "Preventive"),
    "downtime_hrs": np.where(is_cm, ev.breakdown_hrs, ev.pm_hrs),
    "maintenance_cost_usd": np.where(is_cm, ev.breakdown_hrs * cost_hr * rng.lognormal(0, 0.5, len(ev)) * infl_m[ev.m],
                                     pm_cost * rng.uniform(0.9, 1.1, len(ev)) * infl_m[ev.m]).round(2)})
fact_maintenance = fact_maintenance.sort_values(["date_key", "equipment_key"]).reset_index(drop=True)
fact_maintenance.insert(0, "wo_id", np.arange(1, len(fact_maintenance) + 1))
fact_maintenance.insert(1, "wo_number", ["WO-" + t[0] + f"-{i:06d}" for i, t in zip(fact_maintenance.wo_id, fact_maintenance.wo_type)])
fact_maintenance["transaction_date"] = iso(fact_maintenance.date_key.to_numpy())

# ============================================================ INVENTORY + SALES
prod_in = fact_production.assign(area_key=fact_production.pit_key.map(pit_area),
                                 coal_type_key=fact_production.pit_key.map(pit_ct)) \
    .groupby(["date_key", "area_key", "coal_type_key"], as_index=False).coal_ton.sum()
combos = sorted(prod_in[["area_key", "coal_type_key"]].drop_duplicates().itertuples(index=False, name=None))
price_idx = np.interp(np.arange(NM), [0, 5, 11, 17, 23, 29, 35, 41, 47], [1.30, 1.05, .95, .98, .90, .85, .92, .95, 1.0])
ar = np.zeros(NM)
for t in range(1, NM):
    ar[t] = 0.6 * ar[t - 1] + rng.normal(0, 0.025)
price_idx = price_idx * (1 + ar)

SAFETY, MAX_LOT = 15000.0, 60000.0
cap_map = dim_stockpile.set_index("stockpile_key").capacity_ton.to_dict()
inv_rows, sales_rows, ship_ctr = [], [], {}
wet = np.isin(dates.month, [11, 12, 1, 2, 3])
for (area, ct) in combos:
    cap = cap_map[area] / 2.0
    inn = prod_in[(prod_in.area_key == area) & (prod_in.coal_type_key == ct)].set_index("date_key").coal_ton \
        .reindex(dkeys).fillna(0.0).to_numpy()
    disrupt = np.zeros(ND, bool)                          # jendela gangguan pengapalan (cuaca/kapal)
    for _ in range(14):
        s = int(rng.integers(0, ND - 14)); disrupt[s:s + int(rng.integers(6, 15))] = True
    stock = 40000.0
    cw = cust_ct_w[:, ct - 1]
    for d in range(ND):
        opening = stock; avail = stock + inn[d]; out = 0.0
        p = 0.12 if disrupt[d] else (0.20 if wet[d] else 0.28)
        force = avail > 0.85 * cap
        if (rng.random() < p or force) and avail - SAFETY > 6000:
            frac = rng.uniform(0.7, 0.95) if force else rng.uniform(0.5, 0.9)
            out = round(min(MAX_LOT, (avail - SAFETY) * frac) / 100.0) * 100.0
            if out >= 5000:
                c = int(rng.choice(len(CUST), p=cw))
                dest = int(rng.choice(dest_by_country[cust_country[c]]))
                market = CT[ct]["base"] * price_idx[midx[d]] * rng.uniform(0.97, 1.03)
                price = round(min(market, DMO_CAP[ct]) if cust_dom[c] else market, 2)
                yr = dates[d].year; ship_ctr[yr] = ship_ctr.get(yr, 0) + 1
                sales_rows.append((d, c + 1, ct, dest, area, area, "CIF" if rng.random() < 0.1 else "FOB",
                                   out, price, round(out * price, 2), yr, ship_ctr[yr]))
            else:
                out = 0.0
        stock = avail - out
        inv_rows.append((dkeys[d], area, ct, round(opening, 1), round(float(inn[d]), 1), round(out, 1), round(stock, 1)))
fact_inventory = pd.DataFrame(inv_rows, columns=["date_key", "stockpile_key", "coal_type_key", "opening_ton",
                                                 "in_ton", "out_ton", "closing_ton"])
fact_inventory["closing_ton"] = (fact_inventory.opening_ton + fact_inventory.in_ton - fact_inventory.out_ton).round(1)
fact_inventory = fact_inventory.sort_values(["date_key", "stockpile_key", "coal_type_key"]).reset_index(drop=True)
fact_inventory.insert(0, "inventory_id", np.arange(1, len(fact_inventory) + 1))
# opening hari t = closing hari t-1 (pastikan identik setelah pembulatan)
g = fact_inventory.groupby(["stockpile_key", "coal_type_key"])
fact_inventory["opening_ton"] = g.closing_ton.shift(1).fillna(40000.0)
fact_inventory["closing_ton"] = (fact_inventory.opening_ton + fact_inventory.in_ton - fact_inventory.out_ton).round(1)
# propagasi ulang closing -> opening berantai (loop ringan per kombinasi)
for _, idx in g.groups.items():
    op, cl = fact_inventory.loc[idx, "opening_ton"].to_numpy().copy(), None
    inn_, out_ = fact_inventory.loc[idx, "in_ton"].to_numpy(), fact_inventory.loc[idx, "out_ton"].to_numpy()
    cl = np.zeros(len(idx)); cur = 40000.0
    for i in range(len(idx)):
        op[i] = cur; cl[i] = round(cur + inn_[i] - out_[i], 1); cur = cl[i]
    fact_inventory.loc[idx, "opening_ton"] = op; fact_inventory.loc[idx, "closing_ton"] = cl

sales = pd.DataFrame(sales_rows, columns=["d", "customer_key", "coal_type_key", "destination_key", "stockpile_key",
                                          "area_key", "incoterm", "volume_ton", "price_per_ton_usd", "revenue_usd",
                                          "yr", "seq"])
sales["date_key"] = dkeys[sales.d.to_numpy()]
sales = sales.sort_values(["date_key", "stockpile_key", "coal_type_key"]).reset_index(drop=True)
sales["sales_id"] = np.arange(1, len(sales) + 1)
sales["shipment_no"] = ["SHP-" + str(k // 10000) + f"-{i:05d}" for i, k in zip(sales.sales_id, sales.date_key)]
sales["invoice_no"] = ["INV-" + str(k // 100) + f"-{i:05d}" for i, k in zip(sales.sales_id, sales.date_key)]
sales["transaction_date"] = iso(sales.date_key.to_numpy())
fact_sales = sales[TABLES["fact_sales"]["cols"]].copy()

# ============================================================ KUALITAS BATUBARA
q_rows = []
for (area, ct) in combos:
    off = int(rng.integers(0, 2))
    for d in range(off, ND, 2):
        c = CT[ct]
        q_rows.append((dkeys[d], area, ct, round(rng.normal(*c["gcv"]), 0), round(rng.normal(*c["tm"]), 2),
                       round(max(rng.normal(*c["ash"]), 1.0), 2), round(max(rng.normal(*c["s"]), 0.05), 2)))
fact_coal_quality = pd.DataFrame(q_rows, columns=["date_key", "stockpile_key", "coal_type_key", "gcv_gar_kcal",
                                                  "total_moisture_pct", "ash_pct", "sulphur_pct"]) \
    .sort_values(["date_key", "stockpile_key", "coal_type_key"]).reset_index(drop=True)
fact_coal_quality.insert(0, "sample_id", np.arange(1, len(fact_coal_quality) + 1))

# ============================================================ KARYAWAN (performa & biaya tenaga kerja)
perf = []
emp_area = dim_employee.set_index("employee_key").area_key.to_dict()
emp_dept = dim_employee.set_index("employee_key").department.to_dict()
for e in range(1, N_EMP + 1):
    hire = pd.Timestamp(dim_employee.loc[dim_employee.employee_key == e, "hire_date"].iloc[0])
    ot_mean = 25 if emp_dept[e] in ("Production", "Maintenance", "Logistics & Hauling") else 6
    for m in range(NM):
        if month_starts[m] + pd.offsets.MonthEnd(0) < hire:
            continue
        att = float(np.clip(rng.normal(0.96, 0.025), 0.85, 1.0))
        ot = round(float(rng.gamma(2.0, ot_mean / 2.0)), 1)
        sal = emp_salary[e] * infl_m[m]
        perf.append((mkeys[m], e, round(att * 100, 1), round(float(np.clip(rng.normal(78, 9), 45, 100)), 1), ot,
                     round(att * 26 * 8 + ot, 1), round(sal + ot * (sal / 173.0) * 1.75, 2)))
fact_employee_perf = pd.DataFrame(perf, columns=["date_key", "employee_key", "attendance_pct", "productivity_score",
                                                 "overtime_hrs", "worked_hours", "labor_cost_usd"])
fact_employee_perf.insert(0, "perf_id", np.arange(1, len(fact_employee_perf) + 1))

# ============================================================ HSE
fe = fact_employee_perf.assign(area_key=fact_employee_perf.employee_key.map(emp_area))
exp = fe.groupby(["date_key", "area_key"], as_index=False).worked_hours.sum().rename(columns={"worked_hours": "employee_manhours"})
exp["employee_manhours"] = exp.employee_manhours.round(1)
exp["contractor_manhours"] = (exp.employee_manhours * rng.uniform(2.0, 2.4, len(exp))).round(1)
exp["manhours_worked"] = (exp.employee_manhours + exp.contractor_manhours).round(1)
fact_hse_exposure = exp.reset_index(drop=True)
fact_hse_exposure.insert(0, "exposure_id", np.arange(1, len(fact_hse_exposure) + 1))
RATE = {5: 0.45, 4: 3.0, 3: 6.0, 2: 11.0, 1: 38.0}       # per 1 juta jam kerja
emp_by_area = {a: dim_employee[(dim_employee.area_key == a) & (dim_employee.employee_key > 0)].employee_key.to_numpy() for a in (1, 2, 3)}
inc = []
for r in fact_hse_exposure.itertuples():
    y = r.date_key // 10000; trend = max(1 - 0.08 * (y - 2023), 0.5)
    mdays = int(pd.Timestamp(str(r.date_key)).days_in_month)
    for t, rate in RATE.items():
        n = rng.poisson(rate * trend * r.manhours_worked / 1e6)
        for _ in range(n):
            day = int(rng.integers(1, mdays + 1)); dk_ = r.date_key + day - 1
            if dk_ > dkeys[-1]:
                continue
            ek_ = 0 if rng.random() < 0.45 else int(rng.choice(emp_by_area[r.area_key]))
            inc.append((dk_, r.area_key, t, ek_, float(round(rng.gamma(2.0, 6.0) + 1)) if t == 5 else 0.0))
fact_hse = pd.DataFrame(inc, columns=["date_key", "area_key", "incident_type_key", "employee_key", "lost_days"]) \
    .sort_values(["date_key", "area_key"]).reset_index(drop=True)
fact_hse.insert(0, "incident_id", np.arange(1, len(fact_hse) + 1))
fact_hse["transaction_date"] = iso(fact_hse.date_key.to_numpy())

# ============================================================ BIAYA (fact_cost) - turunan dari fakta lain
def mon(df, val, area_col):
    d = df.assign(month_key=month_key(df.date_key)).groupby(["month_key", area_col])[val].sum()
    return d

idx_full = pd.MultiIndex.from_product([mkeys, [1, 2, 3]], names=["month_key", "area_key"])
infl_s = pd.Series(infl_m, index=mkeys)
parts = {}
parts[1] = mon(fact_fuel.assign(a=fact_fuel.equipment_key.map(area_map)), "fuel_cost_usd", "a")
parts[2] = mon(fact_maintenance.assign(a=fact_maintenance.equipment_key.map(area_map)), "maintenance_cost_usd", "a")
parts[3] = mon(fact_employee_perf.assign(a=fact_employee_perf.employee_key.map(emp_area)), "labor_cost_usd", "a")
trk_h = mon(tk.assign(a=tk.equipment_key.map(area_map)), "operating_hrs", "a")
barg = mon(fact_sales.rename(columns={"area_key": "a"}), "volume_ton", "a")
mk_lvl = lambda s: pd.Series(infl_s.reindex(s.index.get_level_values(0)).to_numpy(), index=s.index)
parts[4] = trk_h * 48.0 * mk_lvl(trk_h) + barg * 9.5 * mk_lvl(barg)
prod_a = fact_production.assign(a=fact_production.pit_key.map(pit_area))
ob_m = mon(prod_a, "overburden_bcm", "a")
parts[5] = ob_m * 0.28 * mk_lvl(ob_m)
parts[6] = ob_m * 1.45 * mk_lvl(ob_m)
rev_m = mon(fact_sales.rename(columns={"area_key": "a"}), "revenue_usd", "a")
parts[7] = rev_m * ROYALTY_RATE
fixed = pd.Series([1.8e6, 1.6e6, 1.4e6], index=[1, 2, 3])
parts[8] = pd.Series([fixed[a] * infl_s[m] * rng.uniform(0.97, 1.03) for m, a in idx_full], index=idx_full)
cost_rows = []
for ck, s in parts.items():
    s = s.reindex(idx_full).fillna(0.0)
    for (mk_, a), v in s.items():
        yr = mk_ // 10000
        lo, hi = (0.95, 1.12) if (ck == 1 and yr >= 2025) else (0.92, 1.08)   # BBM overrun 2025+
        cost_rows.append((mk_, a, ck, round(float(v), 2), round(float(v) / rng.uniform(lo, hi), 2)))
fact_cost = pd.DataFrame(cost_rows, columns=["date_key", "area_key", "cost_category_key", "actual_cost_usd",
                                             "budget_cost_usd"]).sort_values(["date_key", "area_key", "cost_category_key"]).reset_index(drop=True)
fact_cost.insert(0, "cost_id", np.arange(1, len(fact_cost) + 1))

# ============================================================ TARGET (bulanan per area)
coal_m = mon(prod_a, "coal_ton", "a").reindex(idx_full)
sale_m = barg.reindex(idx_full).fillna(0.0)
rev_m2 = rev_m.reindex(idx_full).fillna(0.0)
ob_m2 = ob_m.reindex(idx_full)
t_rows = []
for (mk_, a) in idx_full:
    mo = (mk_ // 100) % 100
    ach = rng.uniform(0.88, 1.03) if mo in (12, 1, 2, 3) else rng.uniform(0.94, 1.10)
    t_rows.append((mk_, a, round(coal_m[(mk_, a)] / ach, 1), round(ob_m2[(mk_, a)] / rng.uniform(0.92, 1.06), 1),
                   round(sale_m[(mk_, a)] / rng.uniform(0.90, 1.10), 1), round(rev_m2[(mk_, a)] / rng.uniform(0.88, 1.08), 2),
                   90.0, 75.0, 0.5))
fact_target = pd.DataFrame(t_rows, columns=["date_key", "area_key", "target_coal_ton", "target_overburden_bcm",
                                            "target_sales_ton", "target_revenue_usd", "target_availability_pct",
                                            "target_utilization_pct", "target_ltifr"])
fact_target.insert(0, "target_id", np.arange(1, len(fact_target) + 1))

# ============================================================ FINALISASI TABEL BERSIH
fact_hauling = fact_hauling.sort_values(["date_key", "equipment_key", "shift_key"]).reset_index(drop=True)
fact_hauling.insert(0, "hauling_id", np.arange(1, len(fact_hauling) + 1))
fact_weather = fact_weather.sort_values(["date_key", "area_key"]).reset_index(drop=True)
fact_weather.insert(0, "weather_id", np.arange(1, len(fact_weather) + 1))
fact_hse_exposure = fact_hse_exposure.sort_values(["date_key", "area_key"]).reset_index(drop=True)
fact_hse_exposure["exposure_id"] = np.arange(1, len(fact_hse_exposure) + 1)

fact_equipment_usage = usage[TABLES['fact_equipment_usage']['cols']].copy()
clean = {n: globals()[n] for n in TABLES}
for n, df in clean.items():
    clean[n] = df[TABLES[n]["cols"]].copy()

# ============================================================ INJEKSI ANOMALI TERKONTROL
log = []
NONISO = lambda s: (~s.astype(str).str.match(ISO_DATE_RE)).sum()
raw = {k: v.copy() for k, v in clean.items()}


def inject_dups(name, frac):
    df = raw[name]; n = max(1, int(len(df) * frac))
    dup = df.sample(n, random_state=SEED)
    raw[name] = pd.concat([df, dup], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)
    log.append((name, "*", "duplicate_rows", n))


def inject_date_format(name, frac):
    df = raw[name]; idx = df.sample(int(len(df) * frac), random_state=SEED + 1).index
    d = pd.to_datetime(df.loc[idx, "transaction_date"])
    half = np.arange(len(idx)) % 2 == 0
    df["transaction_date"] = df["transaction_date"].astype(object)
    df.loc[idx, "transaction_date"] = np.where(half, d.dt.strftime("%d/%m/%Y"), d.dt.strftime("%d %b %Y"))
    raw[name] = df


def inject_nulls(name, col, n_or_frac):
    df = raw[name]; n = n_or_frac if n_or_frac >= 1 else int(len(df) * n_or_frac)
    idx = df.sample(int(n), random_state=SEED + 2).index
    df[col] = df[col].astype(float) if pd.api.types.is_numeric_dtype(df[col]) else df[col].astype(object)
    df.loc[idx, col] = np.nan


for name, f_dup, f_date in (("fact_sales", 0.004, 0.03), ("fact_maintenance", 0.003, 0.02), ("fact_hse", 0.01, 0.03)):
    inject_date_format(name, f_date)
    inject_dups(name, f_dup)
    log.append((name, "transaction_date", "non_iso_date_format", int(NONISO(raw[name].transaction_date))))
inject_nulls("fact_coal_quality", "sulphur_pct", 0.015); inject_nulls("fact_coal_quality", "ash_pct", 0.01)
inject_nulls("fact_employee_perf", "productivity_score", 0.02)
inject_nulls("dim_employee", "position", 0.03)
inject_nulls("dim_customer", "country", 2); inject_nulls("dim_equipment", "brand", 3)
for name, col in (("fact_coal_quality", "sulphur_pct"), ("fact_coal_quality", "ash_pct"), ("fact_employee_perf", "productivity_score"),
                  ("dim_employee", "position"), ("dim_customer", "country"), ("dim_equipment", "brand")):
    log.append((name, col, "null_values", int(raw[name][col].isna().sum())))
# variasi kategori (casing / spasi)
cu = raw["dim_customer"]; cu["customer_type"] = cu.customer_type.astype(object)
cu.loc[[1, 5, 8, 12], "customer_type"] = ["utility", " Trader ", "INDUSTRY", "utility "]
log.append(("dim_customer", "customer_type", "category_variants", 4))
em = raw["dim_employee"]; em["department"] = em.department.astype(object)
vi = em[em.employee_key > 0].sample(24, random_state=SEED).index
em.loc[vi, "department"] = [x.upper() if i % 2 == 0 else " " + x + " " for i, x in enumerate(em.loc[vi, "department"])]
log.append(("dim_employee", "department", "category_variants", 24))

# ============================================================ TULIS
RAW_DIR.mkdir(parents=True, exist_ok=True)
for n, df in raw.items():
    df.to_csv(RAW_DIR / f"{n}.csv", index=False)
pd.DataFrame(log, columns=["table", "column", "anomaly_type", "affected_rows"]).to_csv(RAW_DIR / "_anomaly_log.csv", index=False)
print(f"{'table':<24}{'rows':>10}")
for n, df in raw.items():
    print(f"{n:<24}{len(df):>10,}")
print(f"TOTAL ROWS {sum(len(d) for d in raw.values()):,}  -> {RAW_DIR}")
