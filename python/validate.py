"""validate.py - Validasi dataset mentah (data/raw) Tahap 2.

Lima kelompok uji:
  A. Struktur       : file, kolom, jumlah baris
  B. Anomali        : anomali yang disisipkan HARUS terdeteksi dan cocok dengan _anomaly_log.csv
  C. Integritas     : primary key unik, foreign key valid, rentang tanggal
  D. Rekonsiliasi   : konsistensi antar tabel (produksi=hauling, stok=produksi-penjualan, biaya=sumber, dst)
  E. Kewajaran bisnis: produksi, stripping ratio, margin, musim hujan, availability, LTIFR

Uji D/E dijalankan pada data yang sudah di-dedup (anomali B dibersihkan di ETL Tahap 4).
Exit code 1 jika ada uji yang GAGAL.   Pemakaian:  python validate.py
"""
import sys
import numpy as np
import pandas as pd
from config import *

results = []   # (grup, uji, status, detail)


def check(group, name, ok, detail=""):
    results.append((group, name, "PASS" if ok else "FAIL", detail))


# ------------------------------------------------------------------ A. STRUKTUR
raw, missing = {}, []
for n, spec in TABLES.items():
    f = RAW_DIR / f"{n}.csv"
    if not f.exists():
        missing.append(n); continue
    raw[n] = pd.read_csv(f)
check("A", "Semua 26 file tabel tersedia", not missing, f"hilang: {missing}" if missing else f"{len(raw)} file")
if missing:
    sys.exit("File tidak lengkap, jalankan generate_data.py dulu.")
for n, spec in TABLES.items():
    ok = list(raw[n].columns) == spec["cols"] and len(raw[n]) > 0
    check("A", f"Kolom & baris {n}", ok, f"{len(raw[n]):,} baris")
log = pd.read_csv(RAW_DIR / "_anomaly_log.csv")

# ------------------------------------------------------------------ B. ANOMALI TERSISIP
CAN_TYPE = {"Utility", "Trader", "Industry"}
CAN_DEPT = set(raw["dim_employee"].department.str.strip().str.title().unique()) | {"HSE", "Hr & General Affairs", "Finance & Admin"}
CANON_DEPT = {"Production", "Maintenance", "Logistics & Hauling", "Engineering & Geology", "HSE", "Finance & Admin",
              "Procurement", "HR & General Affairs", "Commercial", "Contractor"}
for r in log.itertuples():
    df = raw[r.table]
    if r.anomaly_type == "duplicate_rows":
        got = int(df.duplicated().sum())
    elif r.anomaly_type == "non_iso_date_format":
        got = int((~df[r.column].astype(str).str.match(ISO_DATE_RE)).sum())
    elif r.anomaly_type == "null_values":
        got = int(df[r.column].isna().sum())
    else:  # category_variants
        canon = CAN_TYPE if r.column == "customer_type" else CANON_DEPT
        got = int((~df[r.column].isin(canon)).sum())
    check("B", f"Terdeteksi {r.table}.{r.column} [{r.anomaly_type}]", got == r.affected_rows,
          f"log={r.affected_rows}, terdeteksi={got}")

# ------------------------------------------------------------------ DEDUP + parsing tanggal (versi ringkas ETL)
d = {n: df.drop_duplicates().reset_index(drop=True) for n, df in raw.items()}


def parse_dates(s):
    s = s.astype(str)
    out = pd.to_datetime(s.where(s.str.match(ISO_DATE_RE)), format="%Y-%m-%d", errors="coerce")
    sl = s.str.match(r"^\d{2}/\d{2}/\d{4}$")
    out = out.fillna(pd.to_datetime(s.where(sl), format="%d/%m/%Y", errors="coerce"))
    return out.fillna(pd.to_datetime(s.where(~sl), format="%d %b %Y", errors="coerce"))


for n in ("fact_sales", "fact_maintenance", "fact_hse"):
    pdte = parse_dates(d[n].transaction_date)
    k = (pdte.dt.year * 10000 + pdte.dt.month * 100 + pdte.dt.day)
    check("B", f"Tanggal campur format di {n} bisa diparse & cocok dengan date_key", bool((k == d[n].date_key).all()),
          f"{int(pdte.isna().sum())} gagal parse")

# ------------------------------------------------------------------ C. INTEGRITAS
for n, spec in TABLES.items():
    df = d[n]
    check("C", f"PK unik & tidak NULL: {n}.{spec['pk']}", bool(df[spec["pk"]].is_unique and df[spec["pk"]].notna().all()))
    for fk, dim in spec["fks"].items():
        bad = int((~df[fk].isin(d[dim][TABLES[dim]["pk"]])).sum())
        check("C", f"FK {n}.{fk} -> {dim}", bad == 0, f"{bad} orphan")
lo, hi = int(START.strftime("%Y%m%d")), int(END.strftime("%Y%m%d"))
for n in [t for t in TABLES if t.startswith("fact_")]:
    ok = d[n].date_key.between(lo, hi).all()
    check("C", f"Rentang tanggal {n}", bool(ok), f"{d[n].date_key.min()} s/d {d[n].date_key.max()}")
ND = (END - START).days + 1
check("C", "Granularitas usage = alat x hari x 3 shift", len(d["fact_equipment_usage"]) == len(d["dim_equipment"]) * ND * 3)
check("C", "Granularitas produksi = pit x hari x 3 shift", len(d["fact_production"]) == len(d["dim_pit"]) * ND * 3)
check("C", "Granularitas inventory = kombinasi stockpile-coal x hari", len(d["fact_inventory"]) == 6 * ND)

# ------------------------------------------------------------------ D. REKONSILIASI
K3 = ["date_key", "pit_key", "shift_key"]
prod, haul, use = d["fact_production"], d["fact_hauling"], d["fact_equipment_usage"]
m = prod[K3 + ["coal_ton"]].merge(haul.groupby(K3, as_index=False).volume_ton.sum(), on=K3, how="outer").fillna(0)
check("D", "Produksi batubara = total volume hauling (pit x shift x hari)", bool((m.coal_ton - m.volume_ton).abs().max() < 0.2),
      f"selisih maks {(m.coal_ton - m.volume_ton).abs().max():.3f} ton")
check("D", "Usage: operasi+standby+breakdown+PM = jam terjadwal",
      bool(((use.operating_hrs + use.standby_hrs + use.breakdown_hrs + use.pm_hrs - use.scheduled_hrs).abs() < 0.011).all()))
check("D", "Usage: tidak ada jam negatif", bool((use[["operating_hrs", "standby_hrs", "breakdown_hrs", "pm_hrs"]] >= 0).all().all()))
wo = d["fact_maintenance"]
dt_wo = wo.groupby("equipment_key").downtime_hrs.sum()
dt_us = (use.groupby("equipment_key").breakdown_hrs.sum() + use.groupby("equipment_key").pm_hrs.sum())
check("D", "Downtime work order = breakdown + PM pada usage (per alat)", bool((dt_wo - dt_us).abs().max() < 0.01),
      f"selisih maks {(dt_wo - dt_us).abs().max():.3f} jam")
check("D", "Jumlah WO korektif = jumlah shift breakdown", int((wo.wo_type == "Corrective").sum()) == int((use.breakdown_hrs > 0).sum()))
fuel, eq = d["fact_fuel"], d["dim_equipment"]
fx = fuel.merge(eq[["equipment_key", "equipment_type"]], on="equipment_key")
fu = use.groupby(["date_key", "equipment_key"], as_index=False)[["operating_hrs", "standby_hrs"]].sum()
fx = fx.merge(fu, on=["date_key", "equipment_key"])
fx["lph"] = fx.fuel_liter / (fx.operating_hrs + 0.25 * fx.standby_hrs)
rng_lph = {"Excavator": (90, 180), "Dump Truck": (28, 44), "Dozer": (28, 40), "Grader": (14, 20)}
okf = all(fx[fx.equipment_type == t].lph.between(a, b).all() for t, (a, b) in rng_lph.items())
check("D", "Konsumsi BBM (L/jam) wajar per tipe alat", okf, str(fx.groupby("equipment_type").lph.median().round(1).to_dict()))
check("D", "Harga BBM implisit 0,70-1,25 USD/L", bool((fuel.fuel_cost_usd / fuel.fuel_liter).between(0.70, 1.25).all()))
sal, inv = d["fact_sales"], d["fact_inventory"]
check("D", "Revenue = volume x harga (toleransi 0,01)", bool((sal.revenue_usd - sal.volume_ton * sal.price_per_ton_usd).abs().max() <= 0.011))
dom = sal.merge(d["dim_customer"][["customer_key", "market"]], on="customer_key")
dom = dom[dom.market.str.startswith("Domestic")]
check("D", "Harga DMO tidak melebihi cap per tipe batubara", bool((dom.price_per_ton_usd <= dom.coal_type_key.map(DMO_CAP) + 1e-9).all()))
check("D", "Area penjualan = area stockpile asal", bool((sal.area_key == sal.stockpile_key).all()))
check("D", "Inventory: opening + in - out = closing", bool((inv.opening_ton + inv.in_ton - inv.out_ton - inv.closing_ton).abs().max() < 0.11))
inv = inv.sort_values(["stockpile_key", "coal_type_key", "date_key"])
cont = inv.groupby(["stockpile_key", "coal_type_key"]).closing_ton.shift(1)
check("D", "Inventory: opening hari ini = closing kemarin", bool((inv.opening_ton - cont).abs().dropna().max() < 0.11))
pin = prod.assign(stockpile_key=prod.pit_key.map(d["dim_pit"].set_index("pit_key").area_key),
                  coal_type_key=prod.pit_key.map(d["dim_pit"].set_index("pit_key").coal_type_key)) \
    .groupby(["date_key", "stockpile_key", "coal_type_key"], as_index=False).coal_ton.sum()
mi = inv.merge(pin, on=["date_key", "stockpile_key", "coal_type_key"], how="left").fillna(0)
check("D", "Inventory in_ton = produksi per stockpile-coal", bool((mi.in_ton - mi.coal_ton).abs().max() < 0.6),
      f"selisih maks {(mi.in_ton - mi.coal_ton).abs().max():.3f}")
so = sal.groupby(["date_key", "stockpile_key", "coal_type_key"], as_index=False).volume_ton.sum()
mo = inv.merge(so, on=["date_key", "stockpile_key", "coal_type_key"], how="left").fillna(0)
check("D", "Inventory out_ton = volume penjualan (shipment)", bool((mo.out_ton - mo.volume_ton).abs().max() < 0.2))
check("D", "Stok tidak pernah negatif", bool((inv.closing_ton >= 0).all()))
cap = d["dim_stockpile"].set_index("stockpile_key").capacity_ton
tot = inv.groupby(["date_key", "stockpile_key"]).closing_ton.sum().reset_index()
check("D", "Stok total per stockpile <= kapasitas", bool((tot.closing_ton <= tot.stockpile_key.map(cap)).all()),
      f"maks utilisasi {(tot.closing_ton / tot.stockpile_key.map(cap)).max():.0%}")
last = inv.groupby(["stockpile_key", "coal_type_key"]).closing_ton.last().sum()
check("D", "Neraca massa: produksi - penjualan = perubahan stok", abs(prod.coal_ton.sum() - sal.volume_ton.sum() - (last - 6 * 40000.0)) < 5,
      f"selisih {prod.coal_ton.sum() - sal.volume_ton.sum() - (last - 240000.0):.2f} ton")
cost = d["fact_cost"]
cat = d["dim_cost_category"].set_index("cost_category").cost_category_key
mk = lambda df: (df.date_key // 100) * 100 + 1
amap = eq.set_index("equipment_key").home_pit_key.map(d["dim_pit"].set_index("pit_key").area_key)


def cost_vs(cname, src):
    a = cost[cost.cost_category_key == cat[cname]].set_index(["date_key", "area_key"]).actual_cost_usd
    s = src.reindex(a.index).fillna(0)
    return float((a - s).abs().max())


check("D", "Biaya Fuel = jumlah fact_fuel (bulan x area)", cost_vs("Fuel", fuel.assign(m=mk(fuel), a=fuel.equipment_key.map(amap)).groupby(["m", "a"]).fuel_cost_usd.sum().rename_axis(["date_key", "area_key"])) < 0.02)
check("D", "Biaya Maintenance = jumlah fact_maintenance", cost_vs("Maintenance", wo.assign(m=mk(wo), a=wo.equipment_key.map(amap)).groupby(["m", "a"]).maintenance_cost_usd.sum().rename_axis(["date_key", "area_key"])) < 0.02)
pf = d["fact_employee_perf"]
ea = d["dim_employee"].set_index("employee_key").area_key
check("D", "Biaya Labor = jumlah fact_employee_perf", cost_vs("Labor", pf.assign(a=pf.employee_key.map(ea)).groupby(["date_key", "a"]).labor_cost_usd.sum().rename_axis(["date_key", "area_key"])) < 0.02)
check("D", f"Royalty & Levy = {ROYALTY_RATE:.0%} x revenue", cost_vs("Royalty & Levy", (sal.assign(m=mk(sal)).groupby(["m", "area_key"]).revenue_usd.sum() * ROYALTY_RATE).rename_axis(["date_key", "area_key"])) < 0.02)
check("D", "Budget cost > 0 dan 3 area x 8 kategori x bulan lengkap", bool((cost.budget_cost_usd > 0).all()) and len(cost) == 3 * 8 * 47)
h, x = d["fact_hse"], d["fact_hse_exposure"]
check("D", "HSE: lost_days > 0 hanya pada Lost Time Injury", bool(((h.lost_days > 0) == (h.incident_type_key == 5)).all()))
mh = pf.assign(a=pf.employee_key.map(ea)).groupby(["date_key", "a"]).worked_hours.sum()
xm = x.set_index(["date_key", "area_key"]).employee_manhours
check("D", "Manhours karyawan = jumlah jam kerja employee_perf", bool((xm - mh.reindex(xm.index.set_names(mh.index.names))).abs().max() < 0.6))
check("D", "Manhours total = karyawan + kontraktor", bool((x.manhours_worked - x.employee_manhours - x.contractor_manhours).abs().max() < 0.11))

# ------------------------------------------------------------------ E. KEWAJARAN BISNIS
prod["y"] = prod.date_key // 10000; sal["y"] = sal.date_key // 10000; cost["y"] = cost.date_key // 10000
full = [2023, 2024, 2025]
cy = prod.groupby("y").coal_ton.sum() / 1e6
check("E", "Produksi tahunan 8-15 Mt (2023-2025)", bool(cy.loc[full].between(8, 15).all()), str(cy.round(2).to_dict()))
sr = prod.overburden_bcm.sum() / prod.coal_ton.sum()
check("E", "Stripping ratio keseluruhan 4,5-9 BCM/ton", 4.5 <= sr <= 9, f"{sr:.2f}")
rev, cst = sal.revenue_usd.sum(), cost.actual_cost_usd.sum()
check("E", "Gross margin keseluruhan 15-55%", 0.15 <= (rev - cst) / rev <= 0.55, f"{(rev - cst) / rev:.1%}")
mm = prod.assign(mo=(prod.date_key // 100) % 100).groupby("mo").coal_ton.sum()
wet_avg = mm.loc[[1, 2, 3, 12]].mean(); dry_avg = mm.loc[[6, 7, 8, 9]].mean()
check("E", "Musim hujan (Des-Mar) produksi lebih rendah dari musim kering", wet_avg < dry_avg, f"{wet_avg / dry_avg - 1:+.1%}")
w = d["fact_weather"].groupby("date_key").rainfall_mm.mean()
dp = prod.groupby("date_key").coal_ton.sum()
cr = np.corrcoef(w.reindex(dp.index), dp)[0, 1]
check("E", "Korelasi curah hujan vs produksi harian negatif (< -0,10)", cr < -0.10, f"r = {cr:.2f}")
us = use.assign(pa=use.scheduled_hrs - use.breakdown_hrs - use.pm_hrs)
pa = us.pa.sum() / use.scheduled_hrs.sum(); ua = use.operating_hrs.sum() / us.pa.sum()
check("E", "Physical availability 85-95%", 0.85 <= pa <= 0.95, f"{pa:.1%}")
check("E", "Utilization of availability 60-85%", 0.60 <= ua <= 0.85, f"{ua:.1%}")
tg = d["fact_target"].merge(prod.assign(a=prod.pit_key.map(d["dim_pit"].set_index("pit_key").area_key),
                                        date_key=mk(prod)).groupby(["date_key", "a"], as_index=False).coal_ton.sum()
                            .rename(columns={"a": "area_key"}), on=["date_key", "area_key"])
ach = tg.coal_ton / tg.target_coal_ton
check("E", "Production achievement per area-bulan 80-115%", bool(ach.between(0.8, 1.15).all()),
      f"min {ach.min():.1%}, maks {ach.max():.1%}, bulan < 100%: {(ach < 1).mean():.0%}")
ltifr = h[h.incident_type_key == 5].assign(y=lambda t: t.date_key // 10000).groupby("y").size() * 1e6 / x.assign(y=x.date_key // 10000).groupby("y").manhours_worked.sum()
check("E", "LTIFR tahunan 0-1,5", bool(ltifr.between(0, 1.5).all()), str(ltifr.round(2).to_dict()))
q = d["fact_coal_quality"].merge(d["dim_coal_type"], on="coal_type_key")
check("E", "GCV rata-rata sampel dekat spesifikasi tipe (+-3%)", bool(((q.groupby("coal_type_key").gcv_gar_kcal.mean() / d["dim_coal_type"].set_index("coal_type_key").gcv_gar_spec - 1).abs() < 0.03).all()))
asp = sal.groupby("coal_type_key").apply(lambda g: g.revenue_usd.sum() / g.volume_ton.sum(), include_groups=False)
check("E", "ASP urut logis: Low < Medium < High", bool(asp[1] < asp[2] < asp[3]), str(asp.round(1).to_dict()))

# ------------------------------------------------------------------ LAPORAN
rep = pd.DataFrame(results, columns=["grup", "uji", "status", "detail"])
names = {"A": "A. Struktur", "B": "B. Anomali Tersisip", "C": "C. Integritas", "D": "D. Rekonsiliasi", "E": "E. Kewajaran Bisnis"}
lines = ["# Laporan Validasi Tahap 2 - Dataset Mentah", "", f"Periode data: {START.date()} s/d {END.date()}  |  "
         f"Total baris: {sum(len(v) for v in raw.values()):,}  |  Tabel: {len(raw)}", ""]
for g, sub in rep.groupby("grup"):
    lines += [f"## {names[g]}  ({(sub.status == 'PASS').sum()}/{len(sub)} lulus)", "", "| Status | Uji | Detail |", "|---|---|---|"]
    lines += [f"| {r.status} | {r.uji} | {r.detail} |" for r in sub.itertuples()]
    lines.append("")
fails = rep[rep.status == "FAIL"]
lines.append(f"**HASIL AKHIR: {'SEMUA UJI LULUS' if fails.empty else str(len(fails)) + ' UJI GAGAL'}** "
             f"({(rep.status == 'PASS').sum()}/{len(rep)})")
DOCS_DIR.mkdir(exist_ok=True)
(DOCS_DIR / "validation_report_tahap2.md").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(l for l in lines if l.startswith(("## ", "**", "| FAIL"))))
sys.exit(1 if len(fails) else 0)
