"""render_dashboard_mockups.py - mockup beresolusi penuh (1920x1080) yang terisi DATA NYATA dari dwh, sesuai layout di dashboard_layout.py.

Konteks tampilan: slicer Tahun = 2025, seluruh area. Hasil: docs/mockups/*.png
Validasi: setiap visual pada spesifikasi memiliki renderer; field KPI card sama dengan spesifikasi; nilai utama dicocokkan dengan pustaka DAX.
"""
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from config import DOCS_DIR
import dax_library as L
from dashboard_layout import PAGES, SUPPORT, TOOLTIPS, K, layout, W_CANVAS
from mockup_lib import *
from mockup_data import D, EXC, CUS, PIT

OUT = DOCS_DIR / "mockups"; OUT.mkdir(parents=True, exist_ok=True)
REND, CARDS = {}, {}

# ================================================================== nilai agregat (konteks 2025)
pm, tg, sm = D["prod_m"], D["tgt_m"], D["sales_m"]
COAL, OB, HRS = pm.coal.sum(), pm.ob.sum(), pm.hrs.sum()
T_COAL, T_OB, T_SV, T_REV = tg.t.sum(), tg.tob.sum(), tg.ts.sum(), tg.tr.sum()
VOL, REV = sm.vol.sum(), sm.rev.sum()
cba = D["cost_ba"].set_index("cname"); COST, BUD = cba.actual.sum(), cba.budget.sum()
PY = D["py"]; CPT = COST / COAL; ASP = REV / VOL
eqt = D["eq_type"].set_index("t"); SCH, OPH, BDH, PMH, SBH = [eqt[c].sum() for c in ("sched", "op", "bd", "pm", "sb")]
PA, UA = 1 - (BDH + PMH) / SCH, OPH / (SCH - BDH - PMH)
LTI, MH = D["area"].lti.sum(), D["area"].mh.sum(); LTIFR = LTI * 1e6 / MH
inv = D["inv"]; UTIL = inv.closing / inv.cap
DAYS_LTI = (pd.Timestamp("2025-12-31") - pd.Timestamp(D["last_lti"])).days
ach = lambda a, t: a / t
ach_col = lambda v: C["green"] if v >= 1 else (C["amber"] if v >= .95 else C["red"])
ach_hex = lambda v: "#2E7D32" if v >= 1 else ("#F9A825" if v >= .95 else "#C62828")
Mt = lambda v: f"{v / 1e6:.2f} Mt"
usd = lambda v, d=1: f"${v / 1e6:,.{d}f}M"
sgn_usd = lambda v: f"{'+' if v >= 0 else '-'}${abs(v) / 1e6:,.1f}M"


# ================================================================== verifikasi terhadap pustaka DAX
class _V(dict):
    def __missing__(self, n):
        r = {m[1]: m for m in L.MEASURES}[n][7]; self[n] = Q(r).iloc[0, 0] if isinstance(r, str) else r(self, lambda s: float(Q(s).iloc[0, 0])); return self[n]


_v = _V()
for name, mine in [("Total Coal Production (ton)", COAL), ("Total Revenue (USD)", REV), ("Cost per Ton (USD/ton)", CPT), ("Average Selling Price (USD/ton)", ASP),
                   ("Physical Availability %", PA), ("LTIFR", LTIFR), ("Production Achievement %", COAL / T_COAL), ("Utilization of Availability %", UA)]:
    assert abs(float(_v[name]) - mine) / abs(mine) < 1e-6, f"{name}: mockup {mine} != DAX ref {_v[name]}"


# ================================================================== KPI card (field harus sama dengan spesifikasi)
def card_def(key, title, f):
    CARDS[(key, title)] = f


gr = C["grey"]
card_def(1, "Total Production", lambda: [("Total Coal Production (ton)", Mt(COAL), 0), ("Coal Production YoY %", *delta(COAL / PY.coal - 1, True, " YoY"))])
card_def(1, "Total Sales", lambda: [("Total Sales Volume (ton)", Mt(VOL), 0), ("Sales Achievement %", f"Pencapaian {VOL / T_SV:.1%}", ach_col(VOL / T_SV))])
card_def(1, "Total Revenue", lambda: [("Total Revenue (USD)", usd(REV), 0), ("Revenue YoY %", *delta(REV / PY.rev - 1, True, " YoY"))])
card_def(1, "Total Operational Cost", lambda: [("Total Operational Cost (USD)", usd(COST), 0), ("Operational Cost YoY %", *delta(COST / PY.cost - 1, False, " YoY"))])
card_def(1, "Gross Profit", lambda: [("Gross Profit (USD)", usd(REV - COST), 0), ("Gross Margin %", f"Margin {(REV - COST) / REV:.1%}", C["green"])])
card_def(1, "Cost per Ton", lambda: [("Cost per Ton (USD/ton)", f"${CPT:.2f}", 0), ("Cost per Ton YoY %", *delta(CPT / (PY.cost / PY.coal) - 1, False, " YoY"))])
card_def(2, "Coal Production", lambda: [("Total Coal Production (ton)", Mt(COAL), 0), ("Production Achievement %", f"Pencapaian {COAL / T_COAL:.1%}", ach_col(COAL / T_COAL))])
card_def(2, "Overburden Removal", lambda: [("Total Overburden (BCM)", f"{OB / 1e6:.1f} Mbcm", 0), ("Overburden Achievement %", f"Pencapaian {OB / T_OB:.1%}", ach_col(OB / T_OB))])
card_def(2, "Stripping Ratio", lambda: [("Stripping Ratio (BCM/ton)", f"{OB / COAL:.2f}", 0)])
card_def(2, "Mining Productivity", lambda: [("Mining Productivity (ton/hr)", f"{COAL / HRS:.1f} t/jam", 0)])
card_def(2, "Avg Daily Production", lambda: [("Average Daily Production (ton)", f"{COAL / 365 / 1e3:.1f} kt", 0)])
card_def(2, "Equipment Utilization", lambda: [("Utilization of Availability %", f"{UA:.1%}", 0)])
export_rev = D["mkt"].loc["Export", "rev"] / D["mkt"].rev.sum(); dmo_vol = D["mkt"].loc["Domestic (DMO)", "vol"] / D["mkt"].vol.sum()
vol_eff, price_eff = (VOL - T_SV) * (T_REV / T_SV), (ASP - T_REV / T_SV) * VOL
card_def(3, "Sales Volume", lambda: [("Total Sales Volume (ton)", Mt(VOL), 0), ("Sales Achievement %", f"Pencapaian {VOL / T_SV:.1%}", ach_col(VOL / T_SV))])
card_def(3, "Total Revenue", lambda: [("Total Revenue (USD)", usd(REV), 0), ("Revenue Achievement %", f"Pencapaian {REV / T_REV:.1%}", ach_col(REV / T_REV))])
card_def(3, "Average Selling Price", lambda: [("Average Selling Price (USD/ton)", f"${ASP:.2f}", 0), ("Target ASP (USD/ton)", f"Target ${T_REV / T_SV:.2f}", gr)])
card_def(3, "Shipments", lambda: [("Shipment Count", f"{D['ship']:,.0f}", 0), ("Average Shipment Size (ton)", f"Rata-rata {VOL / D['ship'] / 1e3:.1f} kt", gr)])
card_def(3, "Export Revenue Share", lambda: [("Export Revenue Share %", f"{export_rev:.1%}", 0), ("DMO Volume Share %", f"DMO {dmo_vol:.1%} volume", gr)])
card_def(3, "Revenue Variance vs Target", lambda: [("Revenue Variance vs Target (USD)", sgn_usd(REV - T_REV), 0),
                                                   ("Revenue Volume Effect (USD)", f"Volume {sgn_usd(vol_eff)}", C["green"] if vol_eff >= 0 else C["red"]),
                                                   ("Revenue Price Effect (USD)", f"Harga {sgn_usd(price_eff)}", C["green"] if price_eff >= 0 else C["red"])])
card_def(4, "Total Operational Cost", lambda: [("Total Operational Cost (USD)", usd(COST), 0), ("Operational Cost YoY %", *delta(COST / PY.cost - 1, False, " YoY"))])
card_def(4, "Cost per Ton", lambda: [("Cost per Ton (USD/ton)", f"${CPT:.2f}", 0), ("Cost per Ton YoY %", *delta(CPT / (PY.cost / PY.coal) - 1, False, " YoY"))])
card_def(4, "Fuel Cost", lambda: [("Fuel Cost (USD)", usd(cba.loc["Fuel", "actual"]), 0), ("Cost Share %", f"{cba.loc['Fuel', 'actual'] / COST:.1%} dari biaya", gr)])
card_def(4, "Maintenance Cost", lambda: [("Maintenance Cost (USD)", usd(cba.loc["Maintenance", "actual"]), 0)])
card_def(4, "Labor Cost", lambda: [("Labor Cost (USD)", usd(cba.loc["Labor", "actual"]), 0)])
card_def(4, "Hauling Cost", lambda: [("Hauling Cost (USD)", usd(cba.loc["Hauling & Logistics", "actual"]), 0)])
fuel_rate = D["fuel"] / OPH
status = "Low" if UTIL < .25 else ("High" if UTIL > .40 else "Optimal")
card_def(5, "Physical Availability", lambda: [("Physical Availability %", f"{PA:.1%}", 0), ("Availability Gap vs Target (pp)", f"{(PA - .90) * 100:+.1f} pp vs target 90%", C["green"] if PA >= .9 else (C["amber"] if PA >= .87 else C["red"])),
                                              ("Availability Color", "#2E7D32" if PA >= .9 else ("#F9A825" if (PA - .9) * 100 >= -3 else "#C62828"), 0)])
card_def(5, "Fuel Consumption", lambda: [("Total Fuel (L)", f"{D['fuel'] / 1e6:.1f} ML", 0), ("Fuel Burn Rate (L/op hr)", f"{fuel_rate:.1f} L/jam operasi", gr)])
card_def(5, "Closing Stock", lambda: [("Closing Stock (ton)", f"{inv.closing / 1e3:.0f} kt", 0), ("Stock Level Status", f"Status: {status} ({UTIL:.0%} kapasitas)", C["amber"] if status != "Optimal" else C["green"])])
card_def(5, "Off-Spec Samples", lambda: [("Off-Spec Sample %", f"{D['offspec_all']:.1f}%", 0)])
card_def(5, "LTIFR", lambda: [("LTIFR", f"{LTIFR:.2f}", 0), ("LTIFR Target", "Target 0.50", gr), ("LTIFR Color", "#2E7D32" if LTIFR <= .5 else ("#F9A825" if LTIFR <= .75 else "#C62828"), 0)])
card_def(5, "Days Since Last LTI", lambda: [("Days Since Last LTI", f"{DAYS_LTI} hari", 0)])
# --- halaman pendukung
pt = D["pit_tot"]
pit_plan = D["pit"].set_index("pit_name").sr_plan[PIT]
ea = D["pit_eqt"]; pit_ua = ea.op.sum() / (ea.sched.sum() - ea.bd.sum() - ea.pm.sum())
card_def("pit", "Coal Production", lambda: [("Total Coal Production (ton)", Mt(pt.coal), 0)])
card_def("pit", "Overburden Removal", lambda: [("Total Overburden (BCM)", f"{pt.ob / 1e6:.1f} Mbcm", 0)])
card_def("pit", "Stripping Ratio", lambda: [("Stripping Ratio (BCM/ton)", f"{pt.ob / pt.coal:.2f}", 0), ("dim_pit[strip_ratio_plan]", f"Rencana {pit_plan:.2f}", gr)])
card_def("pit", "Mining Productivity", lambda: [("Mining Productivity (ton/hr)", f"{pt.coal / pt.hrs:.1f} t/jam", 0)])
card_def("pit", "Avg Daily Production", lambda: [("Average Daily Production (ton)", f"{pt.coal / pt.days / 1e3:.1f} kt", 0)])
card_def("pit", "Equipment Utilization", lambda: [("Utilization of Availability %", f"{pit_ua:.1%}", 0)])
cm_, cu = D["cus_m"], D["cust"].iloc[0]
card_def("customer", "Total Revenue", lambda: [("Total Revenue (USD)", usd(cu.rev), 0)])
card_def("customer", "Sales Volume", lambda: [("Total Sales Volume (ton)", Mt(cu.vol), 0)])
card_def("customer", "Average Selling Price", lambda: [("Average Selling Price (USD/ton)", f"${cu.rev / cu.vol:.2f}", 0)])
card_def("customer", "Shipments", lambda: [("Shipment Count", f"{D['cus_n']:.0f}", 0)])
card_def("customer", "Avg Shipment Size", lambda: [("Average Shipment Size (ton)", f"{cu.vol / D['cus_n'] / 1e3:.1f} kt", 0)])
card_def("customer", "Customer Contribution", lambda: [("Customer Contribution %", f"{cu.rev / D['cust'].rev.sum():.1%}", 0)])
em = D["eq_m"]; e_pa = 1 - (em.bd.sum() + em.pm.sum()) / em.sched.sum(); e_ua = em.op.sum() / (em.sched.sum() - em.bd.sum() - em.pm.sum())
mttr = D["eq_mttr"]
card_def("equipment", "Physical Availability", lambda: [("Physical Availability %", f"{e_pa:.1%}", 0)])
card_def("equipment", "Utilization of Availability", lambda: [("Utilization of Availability %", f"{e_ua:.1%}", 0)])
card_def("equipment", "Operating Hours", lambda: [("Operating Hours", f"{em.op.sum():,.0f} jam", 0)])
card_def("equipment", "Breakdown Hours", lambda: [("Breakdown Hours", f"{em.bd.sum():,.0f} jam", 0)])
card_def("equipment", "MTBF", lambda: [("MTBF (hrs)", f"{em.op.sum() / mttr.n:.1f} jam", 0)])
card_def("equipment", "MTTR", lambda: [("MTTR (hrs)", f"{mttr.v:.2f} jam", 0)])


# ================================================================== helper grafik
def R(key, title):
    def deco(f):
        REND[(key, title)] = f; return f
    return deco


def barlabels(ax, rects, vals, fmt, size=8.4, dy=0.0):
    top = max(r.get_height() for r in rects)
    for r, v in zip(rects, vals):
        ax.text(r.get_x() + r.get_width() / 2, top * 0.03, fmt(v), ha="center", va="bottom", fontsize=size, color="white", fontweight="bold")


def combo(cv, b, title, bars, line, bar_lab, line_lab, bar_c, line_c, f_bar, f_line, line_lim=None, ylab=None, labels=True):
    x0, y0, w, h = card(cv, b, title)
    ax = style(cv.axes(x0, y0, w, h)); ax2 = ax.twinx(); ax2.spines["top"].set_visible(False); ax2.spines["right"].set_color(C["line"])
    ax2.tick_params(labelsize=8.6, colors=C["steel"], length=0)
    rects = ax.bar(range(12), bars, color=bar_c, width=.6, label=bar_lab)
    if labels:
        barlabels(ax, rects, bars, f_bar)
    ax.set_ylim(0, bars.max() * 1.28); ax.set_xticks(range(12)); ax.set_xticklabels(MON)
    ax2.plot(range(12), line, color=line_c, marker="o", lw=2.4, ms=5, label=line_lab)
    ax2.set_ylim(*(line_lim or (line.min() * .8, line.max() * 1.15))); ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f_line(v)))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}"))
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=2, fontsize=8.6, frameon=False)
    if ylab:
        ax.set_ylabel(ylab, fontsize=8.6, color=C["steel"])


def month_series(df, col, key="m"):
    return df.set_index(key)[col].reindex(range(1, 13)).fillna(0).to_numpy()


def hbar_labels(ax, vals, fmt, size=9, pad=.01):
    mx = max(vals)
    for i, v in enumerate(vals):
        ax.text(v + mx * pad, i, fmt(i, v), va="center", fontsize=size, color=C["char"])


def LEG_ACH(ax):
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[Patch(color=C["green"], label="≥ 100%"), Patch(color=C["amber"], label="95-100%"), Patch(color=C["red"], label="< 95%"),
                       Line2D([0], [0], color=C["char"], ls="--", lw=2, label="Target")], loc="upper left", ncol=4, fontsize=8.4, frameon=False)


# ================================================================== HALAMAN 1
@R(1, "Production Trend (Actual vs Target)")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "Mt per bulan")
    ax = style(cv.axes(x0, y0, w, h)); act, t = month_series(pm, "coal") / 1e6, month_series(tg, "t") / 1e6
    rects = ax.bar(range(12), act, color=C["char"], width=.6, label="Aktual"); barlabels(ax, rects, act, lambda v: f"{v:.2f}")
    ax.plot(range(12), t, color=C["amber"], marker="o", lw=2.5, ms=5, label="Target")
    ax.set_ylim(0, act.max() * 1.25); ax.set_xticks(range(12)); ax.set_xticklabels(MON); ax.legend(loc="upper left", ncol=2, fontsize=8.6, frameon=False)


@R(1, "Revenue Trend & ASP")
def _(cv, b):
    combo(cv, b, b["title"], month_series(sm, "rev") / 1e6, month_series(sm, "rev") / month_series(sm, "vol"), "Revenue (USD juta)", "ASP (USD/ton, kanan)",
          C["steel"], C["amber"], lambda v: f"{v:.0f}", lambda v: f"${v:.0f}", (40, 80))


REV_COST = lambda cv, b: combo(cv, b, b["title"], month_series(sm, "rev") / 1e6, (month_series(sm, "rev") - D["cost_cat_m"].groupby("m").v.sum().reindex(range(1, 13)).to_numpy()) / month_series(sm, "rev"),
                               "Revenue (USD juta)", "Gross margin % (kanan)", C["steel"], C["green"], lambda v: f"{v:.0f}", lambda v: f"{v:.0%}", (0, .6), labels=False)


@R(1, "Cost vs Revenue")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "USD juta")
    ax = style(cv.axes(x0, y0, w, h)); ax2 = ax.twinx(); ax2.spines["top"].set_visible(False); ax2.spines["right"].set_color(C["line"]); ax2.tick_params(labelsize=8.6, colors=C["steel"], length=0)
    rev, cst = month_series(sm, "rev") / 1e6, D["cost_cat_m"].groupby("m").v.sum().reindex(range(1, 13)).to_numpy() / 1e6
    x = np.arange(12); ax.bar(x - .2, rev, .38, color=C["steel"], label="Revenue"); ax.bar(x + .2, cst, .38, color=C["copper"], label="Biaya")
    ax2.plot(x, (rev - cst) / rev, color=C["green"], marker="o", lw=2.2, ms=4, label="Gross margin % (kanan)"); ax2.set_ylim(0, .6)
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}")); ax.set_ylim(0, rev.max() * 1.3); ax.set_xticks(x); ax.set_xticklabels(MON)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=3, fontsize=8.4, frameon=False)


@R(1, "Executive KPI Overview per Area")
def _(cv, b):
    card(cv, b, b["title"])
    a = D["area"]; rows, dots = [], {}
    for i, r in a.iterrows():
        pa_, sa_, gm, cpt, lf = r.coal / r.tc, r.vol / r.ts, (r.rev - r.cost) / r.rev, r.cost / r.coal, r.lti * 1e6 / r.mh
        rows.append([r.area_name, f"{r.coal / 1e6:.2f}", f"{pa_:.1%}", f"{sa_:.1%}", f"{gm:.1%}", f"${cpt:.2f}", f"{lf:.2f}"])
        dots[(i, 2)] = ach_col(pa_); dots[(i, 3)] = ach_col(sa_); dots[(i, 6)] = C["green"] if lf <= .5 else (C["amber"] if lf <= .75 else C["red"])
    rows.append(["Total", f"{COAL / 1e6:.2f}", f"{COAL / T_COAL:.1%}", f"{VOL / T_SV:.1%}", f"{(REV - COST) / REV:.1%}", f"${CPT:.2f}", f"{LTIFR:.2f}"])
    dots[(3, 2)] = ach_col(COAL / T_COAL); dots[(3, 3)] = ach_col(VOL / T_SV); dots[(3, 6)] = C["green"] if LTIFR <= .5 else C["amber"]
    table(cv, b, ["Area", "Produksi Mt", "Ach. Prod", "Ach. Sales", "Gross Mgn", "Cost/ton", "LTIFR"], rows, [.21, .15, .15, .14, .14, .12, .09], dots=dots, row_h=52, font=14)
    cv.text(b["x"] + 16, b["y"] + b["h"] - 22, "● hijau ≥ 100% / LTIFR ≤ 0,5   ● kuning 95-100%   ● merah < 95%  (measure warna)", 11, C["grey"])


@R(1, "Achievement Gauges")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "skala 0-120%")
    gauge(cv.axes(x0, y0 + 20, w / 2, 210), COAL / T_COAL, "Production", color=ach_col(COAL / T_COAL))
    gauge(cv.axes(x0 + w / 2, y0 + 20, w / 2, 210), VOL / T_SV, "Sales", color=ach_col(VOL / T_SV))
    for i, (a, t_) in enumerate(((COAL, T_COAL), (VOL, T_SV))):
        cx = x0 + w / 4 + i * w / 2
        cv.text(cx, y0 + 262, f"{a / 1e6:.2f} Mt dari target {t_ / 1e6:.2f} Mt", 12.5, C["char"], "bold", ha="center")
        cv.text(cx, y0 + 286, f"selisih {(a - t_) / 1e3:+,.0f} kt", 12, ach_col(a / t_), "bold", ha="center")
    cv.text(b["x"] + b["w"] / 2, b["y"] + b["h"] - 22, "penanda hitam = 100% target", 11, C["grey"], ha="center")


# ================================================================== HALAMAN 2
@R(2, "Daily / Monthly Production Trend (bookmark toggle)")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "◉ Harian   ○ Bulanan")
    ax = style(cv.axes(x0, y0, w, h)); ax2 = ax.twinx(); ax2.spines["top"].set_visible(False); ax2.spines["right"].set_color(C["line"]); ax2.tick_params(labelsize=8.6, colors=C["steel"], length=0)
    d = D["prod_d"]; ax.plot(d.dt, d.coal / 1e3, color=C["char"], lw=.9, label="Produksi harian (kt)"); ax2.plot(d.dt, d.coal.cumsum() / 1e6, color=C["amber"], lw=2.4, label="Kumulatif (Mt, kanan)")
    ax.set_ylim(0, 60); ax.margins(x=0); h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=2, fontsize=8.6, frameon=False)
    ax.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%b"))


@R(2, "Production Target vs Actual (bulanan)")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "Mt per bulan")
    ax = style(cv.axes(x0, y0, w, h)); act, t = month_series(pm, "coal") / 1e6, month_series(tg, "t") / 1e6
    rects = ax.bar(range(12), act, color=[ach_col(a / b_) for a, b_ in zip(act, t)], width=.62, label="Aktual")
    for i, (a, b_) in enumerate(zip(act, t)):
        ax.text(i, act.max() * .03, f"{a / b_:.0%}", ha="center", va="bottom", fontsize=8.4, color="white", fontweight="bold")
    ax.plot(range(12), t, color=C["char"], lw=2, ls="--", marker="_", ms=14, label="Target")
    ax.set_ylim(0, act.max() * 1.22); ax.set_xticks(range(12)); ax.set_xticklabels(MON); LEG_ACH(ax)


@R(2, "Production by Mining Area")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"])
    ax = style(cv.axes(x0, y0, w, h), grid="x"); a = D["area"].sort_values("coal"); y = np.arange(len(a))
    ax.barh(y, a.coal / 1e6, color=[C["char"], C["steel"], C["amber"]][::-1][:len(a)], height=.55); ax.set_yticks(y); ax.set_yticklabels(a.area_name)
    ax.set_xlim(0, a.coal.max() / 1e6 * 1.45); hbar_labels(ax, list(a.coal / 1e6), lambda i, v: f"{v:.2f} Mt  #{len(a) - i}")


@R(2, "Production by Pit")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "warna = Stripping Ratio")
    p = D["pit"].assign(sr=lambda t: t.ob / t.coal, tph=lambda t: t.coal / t.hrs).sort_values("coal"); cm = LinearSegmentedColormap.from_list("sr", ["#FFCC80", C["copper"], C["red"]])
    ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(p)); ax.barh(y, p.coal / 1e6, color=[cm(Normalize(4, 12)(s)) for s in p.sr], height=.62)
    ax.set_yticks(y); ax.set_yticklabels(p.pit_name.str.replace("Pit ", ""), fontsize=9); ax.set_xlim(0, p.coal.max() / 1e6 * 1.6)
    hbar_labels(ax, list(p.coal / 1e6), lambda i, v: f"{v:.2f}  ({p.tph.iloc[i]:.0f} t/j)", size=8.2)


@R(2, "Production by Shift")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"])
    ax = cv.axes(x0, y0, w, h); s = D["shift"]
    ax.pie(s.coal, colors=[C["char"], C["steel"], C["amber"]], startangle=90, counterclock=False, wedgeprops=dict(width=.42, edgecolor="white"), autopct=lambda p: f"{p:.0f}%", pctdistance=.79, textprops=dict(fontsize=9, color="white", fontweight="bold"))
    ax.text(0, 0, f"{COAL / 1e6:.1f}\nMt", ha="center", va="center", fontsize=12 * PT * 1.1, fontweight="bold", color=C["char"])
    ax.legend(s.shift_name.str.replace(r" \(.*\)", "", regex=True), loc="lower center", ncol=3, fontsize=8, frameon=False, bbox_to_anchor=(.5, -.12))


@R(2, "Stripping Ratio Actual vs Plan")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"])
    p = D["pit"].assign(sr=lambda t: t.ob / t.coal).sort_values("sr"); ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(p))
    ax.barh(y, p.sr, color=C["steel"], height=.55); ax.scatter(p.sr_plan, y, marker="D", color=C["amber"], s=34, zorder=5, edgecolor=C["char"], linewidth=.6)
    ax.set_yticks(y); ax.set_yticklabels(p.pit_name.str.replace("Pit ", ""), fontsize=9); ax.set_xlim(0, 14); ax.text(13.8, -.45, "◆ = rencana", ha="right", fontsize=8.6, color=C["steel"])
    for i, (s_, pl) in enumerate(zip(p.sr, p.sr_plan)):
        ax.text(max(s_, pl) + .45, i, f"{s_:.1f}", va="center", fontsize=8.5, color=C["char"])


@R(2, "Equipment Utilization by Type")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"])
    ax = style(cv.axes(x0, y0, w, h), grid="x"); e = D["eq_type"].assign(pa=lambda t: 1 - (t.bd + t.pm) / t.sched, ua=lambda t: t.op / (t.sched - t.bd - t.pm)); y = np.arange(len(e))
    ax.barh(y + .19, e.pa, .36, color=C["char"], label="PA"); ax.barh(y - .19, e.ua, .36, color=C["amber"], label="UA")
    ax.set_yticks(y); ax.set_yticklabels(e.t.str.replace("Dump Truck", "Truck"), fontsize=9); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}")); ax.set_xticks([0, .5, 1])
    for i, (p_, u_) in enumerate(zip(e.pa, e.ua)):
        ax.text(p_ + .015, i + .19, f"{p_:.0%}", va="center", fontsize=8); ax.text(u_ + .015, i - .19, f"{u_:.0%}", va="center", fontsize=8)
    ax.set_xlim(0, 1.7); ax.legend(loc="center right", fontsize=8.6, frameon=False, ncol=1)


# ================================================================== HALAMAN 3
REND[(3, "Revenue Trend & ASP")] = REND[(1, "Revenue Trend & ASP")]


@R(3, "Sales Target vs Actual")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "Mt per bulan")
    ax = style(cv.axes(x0, y0, w, h)); act, t = month_series(sm, "vol") / 1e6, month_series(tg, "ts") / 1e6
    ax.bar(range(12), act, color=[ach_col(a / b_) for a, b_ in zip(act, t)], width=.62, label="Aktual")
    for i, (a, b_) in enumerate(zip(act, t)):
        ax.text(i, act.max() * .03, f"{a / b_:.0%}", ha="center", va="bottom", fontsize=8.4, color="white", fontweight="bold")
    ax.plot(range(12), t, color=C["char"], lw=2, ls="--", marker="_", ms=14, label="Target"); ax.set_ylim(0, act.max() * 1.22)
    ax.set_xticks(range(12)); ax.set_xticklabels(MON); LEG_ACH(ax)


@R(3, "Sales by Customer (Top 10)")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "revenue · kontribusi %")
    c = D["cust"].head(10).iloc[::-1]; tot = D["cust"].rev.sum(); ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(c))
    ax.barh(y, c.rev / 1e6, color=[C["amber"] if m == "Export" else C["steel"] for m in c.market], height=.62); ax.set_yticks(y); ax.set_yticklabels([n[:26] for n in c.customer_name], fontsize=8.8)
    ax.set_xlim(0, c.rev.max() / 1e6 * 1.5); hbar_labels(ax, list(c.rev / 1e6), lambda i, v: f"${v:.0f}M · {v * 1e6 / tot:.1%}", size=8.6)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=C["amber"], label="Export"), Patch(color=C["steel"], label="DMO")], loc="lower right", fontsize=8.6, frameon=False)


@R(3, "Sales by Coal Type")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "Mt per bulan")
    ax = style(cv.axes(x0, y0, w, h)); df = D["sales_ct_m"]; bottom = np.zeros(12)
    for ct, col in zip(["Low CV GAR 4200", "Medium CV GAR 5000", "High CV GAR 5800"], [C["steel"], C["amber"], C["char"]]):
        v = month_series(df[df.coal_type == ct], "vol") / 1e6; ax.bar(range(12), v, bottom=bottom, color=col, width=.66, label=ct.split(" GAR")[0].replace(" CV", "") + " CV"); bottom += v
    ax.set_xticks(range(12)); ax.set_xticklabels([m[0] for m in MON]); ax.set_ylim(0, bottom.max() * 1.3); ax.legend(loc="upper left", ncol=3, fontsize=8, frameon=False)


@R(3, "Sales by Destination")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "Mt · bar per negara")
    c = D["country"].head(8).iloc[::-1]; ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(c)); tot = D["country"].vol.sum()
    ax.barh(y, c.vol / 1e6, color=C["char"], height=.62); ax.set_yticks(y); ax.set_yticklabels(c.country, fontsize=9); ax.set_xlim(0, c.vol.max() / 1e6 * 1.45)
    hbar_labels(ax, list(c.vol / 1e6), lambda i, v: f"{v:.2f} · {v * 1e6 / tot:.0%}", size=8.8)


@R(3, "Sales Performance Ranking")
def _(cv, b):
    card(cv, b, b["title"]); c = D["cust"].head(8)
    rows = [[f"{i + 1}", r.customer_name[:26], (f"{r.vol / 1e3:,.0f}", r.vol / 1e3), f"${r.rev / 1e6:,.1f}M", f"${r.rev / r.vol:.1f}"] for i, r in enumerate(c.itertuples())]
    table(cv, b, ["#", "Pelanggan", "Volume (kt)", "Revenue", "ASP"], rows, [.07, .42, .22, .15, .14], aligns=["l", "l", "r", "r", "r"], row_h=36, bars={2: (c.vol.max() / 1e3 * 1.05, "#CFD8DC")}, font=12.5)


# ================================================================== HALAMAN 4
REND[(4, "Revenue vs Cost & Margin")] = REND[(1, "Cost vs Revenue")]
CATS = ["Overburden Removal", "Hauling & Logistics", "Royalty & Levy", "General & Overhead", "Labor", "Explosive & Drilling", "Maintenance", "Fuel"]
CCOL = dict(zip(CATS, [C["char"], C["steel"], C["amber"], "#90A4AE", C["copper"], "#8D6E63", C["green"], C["red"]]))


@R(4, "Monthly Cost Trend by Category")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "USD juta · garis = cost/ton")
    ax = style(cv.axes(x0, y0, w, h)); ax2 = ax.twinx(); ax2.spines["top"].set_visible(False); ax2.spines["right"].set_color(C["line"]); ax2.tick_params(labelsize=8.6, colors=C["steel"], length=0)
    df = D["cost_cat_m"]; bottom = np.zeros(12)
    for cat in CATS:
        v = month_series(df[df.cname == cat], "v") / 1e6; ax.bar(range(12), v, bottom=bottom, color=CCOL[cat], width=.64, label=cat); bottom += v
    ax2.plot(range(12), bottom * 1e6 / month_series(pm, "coal"), color="black", marker="o", ms=4, lw=2, label="Cost/ton (kanan)"); ax2.set_ylim(20, 48)
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v:.0f}")); ax.set_ylim(0, bottom.max() * 1.55); ax.set_xticks(range(12)); ax.set_xticklabels(MON)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=5, fontsize=7.6, frameon=False, columnspacing=1)


@R(4, "Cost Breakdown")
def _(cv, b):
    import textwrap
    x0, y0, w, h = card(cv, b, b["title"]); c = D["cost_ba"]; th = h - 46; ax = cv.axes(x0, y0, w, th); ax.set_xlim(0, w); ax.set_ylim(th, 0); ax.axis("off"); small = []
    for (rx, ry, rw, rh), (_, r_) in zip(squarify(list(c.actual), 0, 0, w, th), c.iterrows()):
        ax.add_patch(plt.Rectangle((rx, ry), rw, rh, fc=CCOL[r_.cname], ec="white", lw=2)); dark = r_.cname in ("Royalty & Levy", "General & Overhead"); col = C["char"] if dark else "white"
        if rw > 64 and rh > 56:
            nm = textwrap.fill(r_.cname, width=max(7, int(rw / 7.0))); ln = nm.count("\n") + 1
            ax.text(rx + 7, ry + 7, nm, va="top", fontsize=9.2, fontweight="bold", color=col, linespacing=1.15)
            ax.text(rx + 7, ry + 9 + ln * 15, f"${r_.actual / 1e6:.0f}M", va="top", fontsize=8.6, color=col); ax.text(rx + 7, ry + 9 + ln * 15 + 14, f"{r_.actual / COST:.0%}", va="top", fontsize=8.6, color=col)
        else:
            small.append(r_)
    xx, yy = x0, y0 + th + 12
    for r_ in small:
        t = f"{r_.cname} ${r_.actual / 1e6:.0f}M · {r_.actual / COST:.0%}"; need = 16 + len(t) * 6.3 + 14
        if xx + need > x0 + w:
            xx, yy = x0, yy + 17
        cv.bg.add_patch(plt.Rectangle((xx, yy - 5), 11, 11, color=CCOL[r_.cname], zorder=6)); cv.text(xx + 16, yy, t, 10.5, C["char"]); xx += need


@R(4, "Budget vs Actual by Category")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "USD juta · variance %")
    c = D["cost_ba"].iloc[::-1]; ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(c))
    ax.barh(y + .19, c.actual / 1e6, .36, color=C["char"], label="Aktual"); ax.barh(y - .19, c.budget / 1e6, .36, color="#B0BEC5", label="Budget")
    ax.set_yticks(y); ax.set_yticklabels(c.cname, fontsize=9); ax.set_xlim(0, c.actual.max() / 1e6 * 1.4)
    for i, (a, bu) in enumerate(zip(c.actual, c.budget)):
        v = a / bu - 1; col = C["red"] if v > .02 else (C["amber"] if v > 0 else C["green"])
        ax.text(a / 1e6 + 3, i + .19, f"${a / 1e6:.0f}M  {v:+.1%}", va="center", fontsize=8.6, fontweight="bold", color=col)
    ax.legend(loc="lower right", fontsize=8.4, frameon=False, ncol=2)


@R(4, "Profitability")
def _(cv, b):
    card(cv, b, b["title"]); gp = REV - COST
    items = [("Gross Profit", usd(gp), C["green"]), ("Gross Margin", f"{gp / REV:.1%}", C["green"]), ("Profit per Ton Sold", f"${gp / VOL:.2f}", C["char"]), ("Break-even ASP", f"${COST / VOL:.2f}", C["char"])]
    cw, ch = (b["w"] - 14 * 3) / 2, (b["h"] - 52 - 14 * 2) / 2
    for i, (t, v, col) in enumerate(items):
        xx, yy = b["x"] + 14 + (i % 2) * (cw + 14), b["y"] + 46 + (i // 2) * (ch + 14)
        cv.rect(xx, yy, cw, ch, "#FAFBFC", C["line"], 1, r=8, z=3); cv.rect(xx, yy + 10, 5, ch - 20, col if col != C["char"] else C["amber"], r=2, z=4)
        cv.text(xx + 20, yy + 26, t, 13, C["grey"], "bold"); cv.text(xx + 20, yy + ch / 2 + 18, v, 30, col, "bold")


# ================================================================== HALAMAN 5
EQC = dict(op=C["green"], sb=C["amber"], bd=C["red"], pm=C["steel"])


@R(5, "Equipment Hours by Type")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "ribu jam")
    e = D["eq_type"]; ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(e)); left = np.zeros(len(e))
    for k, lab in (("op", "Operating"), ("sb", "Standby"), ("bd", "Breakdown"), ("pm", "PM")):
        ax.barh(y, e[k] / 1e3, left=left, color=EQC[k], height=.55, label=lab)
        for i, (v, l0) in enumerate(zip(e[k] / 1e3, left)):
            if v > e[["op", "sb", "bd", "pm"]].sum(axis=1).max() / 1e3 * .06:
                ax.text(l0 + v / 2, i, f"{v:.0f}", ha="center", va="center", fontsize=8, color="white", fontweight="bold")
        left += e[k] / 1e3
    ax.set_yticks(y); ax.set_yticklabels(e.t.str.replace("Dump Truck", "Truck"), fontsize=9.5); ax.legend(loc="lower right", ncol=2, fontsize=8.6, frameon=False)


@R(5, "Inventory Movement")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "Mt · 2025")
    ax = style(cv.axes(x0, y0, w, h)); o, i_, ou, c_ = inv.opening / 1e6, inv.tin / 1e6, inv.tout / 1e6, inv.closing / 1e6
    ax.bar(0, o, color=C["steel"], width=.55); ax.bar(1, i_, bottom=o, color=C["green"], width=.55); ax.bar(2, ou, bottom=o + i_ - ou, color=C["red"], width=.55); ax.bar(3, c_, color=C["char"], width=.55)
    ax.set_ylim(0, (o + i_) * 1.12); ax.set_xticks(range(4)); ax.set_xticklabels(["Stok awal\n1 Jan", "+ Masuk\n(produksi)", "- Keluar\n(penjualan)", "Stok akhir\n31 Des"])
    for x_, v, yy in ((0, o, o), (1, i_, o + i_), (2, ou, o + i_), (3, c_, c_)):
        ax.text(x_, yy + (o + i_) * .015, f"{v:,.2f}" if x_ in (0, 3) else f"{'+' if x_ == 1 else '-'}{v:,.2f}", ha="center", fontsize=9.5, fontweight="bold")
    ax.text(1.5, (o + i_) * .5, f"Net {i_ - ou:+.2f} Mt\n(stok {inv.closing / inv.opening - 1:+.1%})", ha="center", va="center", fontsize=10, color=C["char"], fontweight="bold", bbox=dict(boxstyle="round", fc="white", ec=C["line"]))


@R(5, "LTIFR Trend vs Target")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "per 1 juta jam kerja")
    lti = D["hse_m"][D["hse_m"].t == "Lost Time Injury"]; l = month_series(lti, "n"); mh = month_series(D["mh_m"], "mh"); v = l * 1e6 / mh
    ax = style(cv.axes(x0, y0, w, h)); ax.plot(range(12), v, color=C["char"], marker="o", lw=2.2, ms=6, label="LTIFR bulanan"); ax.axhline(.5, color=C["red"], ls="--", lw=1.4, label="Target 0,5")
    for i, x in enumerate(v):
        if x > 0:
            ax.text(i, x + .08, f"{x:.2f}", ha="center", fontsize=8.5, fontweight="bold")
    ax.set_xticks(range(12)); ax.set_xticklabels(MON); ax.set_ylim(0, max(v.max() * 1.3, .9)); ax.legend(loc="upper right", fontsize=8.4, frameon=False)
    cv.text(x0 + 8, y0 + 14, f"{int(l.sum())} LTI sepanjang 2025 → LTIFR tahunan {LTIFR:.2f}", 11.5, C["char"], "bold")


@R(5, "Equipment Needing Attention")
def _(cv, b):
    card(cv, b, b["title"], "Top 10 PA terendah"); w_ = D["worst_eq"]; rows, dots = [], {}
    for i, r in enumerate(w_.itertuples()):
        rows.append([f"{i + 1}", r.code, r.t.replace("Dump Truck", "Truck"), f"{r.pa:.1%}", f"{r.mtbf:.1f}", f"${r.cph:.0f}"]); dots[(i, 3)] = C["red"] if r.pa < .87 else C["amber"]
    table(cv, b, ["#", "Unit", "Tipe", "PA", "MTBF (jam)", "Maint $/jam"], rows, [.07, .18, .19, .17, .2, .19], aligns=["l", "l", "l", "r", "r", "r"], row_h=30, dots=dots, font=12.5)


@R(5, "Coal Quality by Type")
def _(cv, b):
    card(cv, b, b["title"]); q = D["quality"].sort_values("gcv"); rows, dots = [], {}
    for i, r in enumerate(q.itertuples()):
        rows.append([r.coal_type.split(" GAR")[0].replace(" CV", ""), f"{r.gcv:,.0f}", f"{r.tm:.1f}", f"{r.ash:.2f}", f"{r.s:.2f}", f"{r.offspec:.1f}%"]); dots[(i, 5)] = C["red"] if r.offspec > 10 else (C["amber"] if r.offspec > 5 else C["green"])
    y_end = table(cv, b, ["Jenis", "GCV", "TM %", "Ash %", "S %", "Off-spec"], rows, [.2, .17, .14, .14, .13, .22], aligns=["l", "r", "r", "r", "r", "r"], row_h=44, dots=dots, font=13.5)
    cv.text(b["x"] + 16, y_end + 28, "GCV = kcal/kg GAR · TM = total moisture · ● hijau ≤ 5%  ● kuning 5-10%  ● merah > 10%", 11, C["grey"])
    cv.text(b["x"] + 16, y_end + 52, f"Moisture adalah penyebab utama off-spec pada batubara Low CV.", 11.5, C["char"], "bold")


@R(5, "Incidents by Type")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "jumlah per bulan")
    ax = style(cv.axes(x0, y0, w, h)); df = D["hse_m"]; bottom = np.zeros(12)
    for t, col in (("Near Miss", "#B0BEC5"), ("First Aid Case", C["amber"]), ("Property Damage", C["copper"]), ("Medical Treatment Injury", "#E57373"), ("Lost Time Injury", C["red"])):
        v = month_series(df[df.t == t], "n"); ax.bar(range(12), v, bottom=bottom, color=col, width=.62, label=t.replace("Medical Treatment Injury", "MTI").replace("Lost Time Injury", "LTI").replace("First Aid Case", "First Aid")); bottom += v
    ax.set_xticks(range(12)); ax.set_xticklabels(MON); ax.set_ylim(0, bottom.max() * 1.35); ax.legend(loc="upper left", ncol=5, fontsize=7.8, frameon=False, columnspacing=.9)


# ================================================================== HALAMAN PENDUKUNG
@R("pit", "Monthly Production & Stripping Ratio")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "kt · SR (kanan)")
    p = D["pit_m"]; ax = style(cv.axes(x0, y0, w, h)); ax2 = ax.twinx(); ax2.spines["top"].set_visible(False); ax2.spines["right"].set_color(C["line"]); ax2.tick_params(labelsize=8.6, colors=C["steel"], length=0)
    c = month_series(p, "coal") / 1e3; sr = month_series(p, "ob") / month_series(p, "coal")
    rects = ax.bar(range(12), c, color=C["steel"], width=.6, label="Produksi (kt)"); barlabels(ax, rects, c, lambda v: f"{v:.0f}")
    ax2.plot(range(12), sr, color=C["red"], marker="o", lw=2.3, ms=5, label="Stripping ratio"); ax2.axhline(pit_plan, color=C["amber"], ls="--", lw=1.6, label=f"SR rencana {pit_plan:.1f}"); ax2.set_ylim(0, 14)
    ax.set_ylim(0, c.max() * 1.4); ax.set_xticks(range(12)); ax.set_xticklabels(MON); h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=3, fontsize=8.4, frameon=False)


@R("pit", "Production by Shift")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"]); s = D["pit_shift"].assign(shift_name=lambda t: t.shift_name.str.replace(r" \(.*\)", "", regex=True)); ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(s))
    ax.barh(y, s.coal / 1e3, color=[C["char"], C["steel"], C["amber"]], height=.5); ax.set_yticks(y); ax.set_yticklabels(s.shift_name, fontsize=9.5); ax.set_xlim(0, s.coal.max() / 1e3 * 1.4)
    hbar_labels(ax, list(s.coal / 1e3), lambda i, v: f"{v:,.0f} kt · {v * 1e3 / s.coal.sum():.0%}", size=9.5); ax.invert_yaxis()


@R("pit", "Equipment Assigned to Pit")
def _(cv, b):
    card(cv, b, b["title"]); e = D["pit_eq"]; rows, dots = [], {}
    for i, r in enumerate(e.itertuples()):
        rows.append([r.code, r.t.replace("Dump Truck", "Truck"), f"{r.pa:.1%}", f"{r.ua:.1%}", "-" if pd.isna(r.mtbf) else f"{r.mtbf:.1f}"]); dots[(i, 2)] = C["green"] if r.pa >= .9 else (C["amber"] if r.pa >= .87 else C["red"])
    table(cv, b, ["Unit", "Tipe", "PA", "UA", "MTBF (jam)"], rows, [.2, .22, .18, .18, .22], aligns=["l", "l", "r", "r", "r"], row_h=28, dots=dots, font=12.5)


@R("pit", "Equipment Hours by Type")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "ribu jam"); e = D["pit_eqt"]; ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(e)); left = np.zeros(len(e))
    for k, lab in (("op", "Operating"), ("sb", "Standby"), ("bd", "Breakdown"), ("pm", "PM")):
        ax.barh(y, e[k] / 1e3, left=left, color=EQC[k], height=.55, label=lab)
        for i, (v, l0) in enumerate(zip(e[k] / 1e3, left)):
            if v > 2:
                ax.text(l0 + v / 2, i, f"{v:.1f}", ha="center", va="center", fontsize=8, color="white", fontweight="bold")
        left += e[k] / 1e3
    ax.set_yticks(y); ax.set_yticklabels(e.t.str.replace("Dump Truck", "Truck"), fontsize=9.5); ax.legend(loc="upper center", ncol=4, fontsize=8.4, frameon=False, bbox_to_anchor=(.5, 1.12))


@R("customer", "Monthly Volume & ASP")
def _(cv, b):
    combo(cv, b, b["title"], month_series(cm_, "vol") / 1e3, month_series(cm_, "rev") / month_series(cm_, "vol"), "Volume (kt)", "ASP (USD/ton, kanan)", C["steel"], C["amber"], lambda v: f"{v:.0f}", lambda v: f"${v:.0f}", (40, 80))


@R("customer", "Sales by Coal Type")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"]); s = D["cus_ct"].set_index("coal_type").reindex(["Low CV GAR 4200", "Medium CV GAR 5000", "High CV GAR 5800"]).dropna().reset_index(); ax = cv.axes(x0, y0, w, h)
    ax.pie(s.vol, colors=[C["steel"], C["amber"], C["char"]][:len(s)], startangle=90, counterclock=False, wedgeprops=dict(width=.42, edgecolor="white"), autopct=lambda p: f"{p:.0f}%", pctdistance=.79, textprops=dict(fontsize=10, color="white", fontweight="bold"))
    ax.text(0, 0, f"{s.vol.sum() / 1e6:.2f}\nMt", ha="center", va="center", fontsize=13, fontweight="bold", color=C["char"])
    ax.legend(s.coal_type.str.split(" GAR").str[0], loc="center left", bbox_to_anchor=(1.0, .5), fontsize=9, frameon=False)


@R("customer", "Sales by Destination")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"]); d = D["cus_dest"].iloc[::-1]; ax = style(cv.axes(x0, y0, w, h), grid="x"); y = np.arange(len(d))
    ax.barh(y, d.vol / 1e3, color=C["char"], height=.5); ax.set_yticks(y); ax.set_yticklabels(d.n, fontsize=10); ax.set_xlim(0, d.vol.max() / 1e3 * 1.35)
    hbar_labels(ax, list(d.vol / 1e3), lambda i, v: f"{v:,.0f} kt", size=9.5)


@R("customer", "Recent Shipments")
def _(cv, b):
    card(cv, b, b["title"], "8 terakhir"); s = D["cus_ship"]
    rows = [[r.shipment_no.replace("SHP-", ""), r.dt, r.coal_type.split(" GAR")[0].replace(" CV", ""), f"{r.volume_ton:,.0f}", f"${r.price_per_ton_usd:.2f}", f"${r.revenue_usd / 1e6:.2f}M"] for r in s.itertuples()]
    table(cv, b, ["Shipment", "Tanggal", "Jenis", "Volume t", "Harga", "Revenue"], rows, [.18, .17, .15, .17, .15, .18], aligns=["l", "l", "l", "r", "r", "r"], row_h=36, font=12)


@R("equipment", "Monthly Equipment Hours")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "jam per bulan"); e = D["eq_m"]; ax = style(cv.axes(x0, y0, w, h)); bottom = np.zeros(12)
    for k, lab in (("op", "Operating"), ("sb", "Standby"), ("bd", "Breakdown"), ("pm", "PM")):
        v = month_series(e, k); ax.bar(range(12), v, bottom=bottom, color=EQC[k], width=.62, label=lab); bottom += v
    ax.set_xticks(range(12)); ax.set_xticklabels(MON); ax.set_ylim(0, bottom.max() * 1.3); ax.legend(loc="upper left", ncol=4, fontsize=8.4, frameon=False)


@R("equipment", "Monthly Maintenance Cost")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "USD ribu"); c = month_series(D["eq_cost_m"], "c") / 1e3; ax = style(cv.axes(x0, y0, w, h))
    rects = ax.bar(range(12), c, color=C["copper"], width=.6); barlabels(ax, rects, c, lambda v: f"{v:.0f}"); ax.set_xticks(range(12)); ax.set_xticklabels(MON); ax.set_ylim(0, c.max() * 1.22)


@R("equipment", "Work Orders")
def _(cv, b):
    card(cv, b, b["title"], "8 terakhir"); w_ = D["eq_wo"]
    rows = [[r.wo_number, r.dt, r.wo_type, f"{r.downtime_hrs:.1f}", f"${r.maintenance_cost_usd:,.0f}"] for r in w_.itertuples()]
    dots = {(i, 2): (C["red"] if r.wo_type == "Corrective" else C["steel"]) for i, r in enumerate(w_.itertuples())}
    table(cv, b, ["No. WO", "Tanggal", "Tipe", "Downtime (jam)", "Biaya"], rows, [.25, .19, .2, .2, .16], aligns=["l", "l", "l", "r", "r"], row_h=36, dots=dots, font=12.5)


@R("equipment", "Fuel Consumption")
def _(cv, b):
    x0, y0, w, h = card(cv, b, b["title"], "ribu liter · L/jam (kanan)")
    f = month_series(D["eq_fuel_m"], "l"); op = month_series(D["eq_m"], "op"); ax = style(cv.axes(x0, y0, w, h)); ax2 = ax.twinx(); ax2.spines["top"].set_visible(False); ax2.spines["right"].set_color(C["line"]); ax2.tick_params(labelsize=8.6, colors=C["steel"], length=0)
    ax.bar(range(12), f / 1e3, color=C["steel"], width=.6, label="BBM (ribu L)"); ax2.plot(range(12), f / op, color=C["amber"], marker="o", lw=2.2, ms=4, label="L/jam operasi"); ax2.set_ylim(0, (f / op).max() * 1.5)
    ax.set_xticks(range(12)); ax.set_xticklabels(MON); ax.set_ylim(0, f.max() / 1e3 * 1.4); h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=2, fontsize=8.2, frameon=False)


# ================================================================== RENDER HALAMAN
PERIOD = "Semua Area  |  1 Jan 2025 - 31 Dec 2025"
SL = {1: [("Tahun", "2025"), ("Bulan", "Semua"), ("Area", "Semua")],
      2: [("Tahun", "2025"), ("Bulan", "Semua"), ("Area", "Semua"), ("Pit", "Semua"), ("Shift", "Semua"), ("Jenis batubara", "Semua")],
      3: [("Tahun", "2025"), ("Bulan", "Semua"), ("Pasar", "Semua"), ("Jenis batubara", "Semua"), ("Region tujuan", "Semua")],
      4: [("Tahun", "2025"), ("Bulan", "Semua"), ("Area", "Semua"), ("Kategori biaya", "Semua")],
      5: [("Tahun", "2025"), ("Bulan", "Semua"), ("Area", "Semua"), ("Tipe alat", "Semua"), ("Stockpile", "Semua")]}
FILES = {1: "page1_executive_summary", 2: "page2_mining_production", 3: "page3_sales_commercial", 4: "page4_cost_financial", 5: "page5_equipment_inventory_hse",
         "pit": "drill_pit_detail", "customer": "drill_customer_detail", "equipment": "drill_equipment_detail"}
used_keys = set()


def render(key, spec, name, nav_no, slicers, sub, drill=None):
    cv = Canvas(); chrome(cv, name, nav_no, slicers, sub, drill=drill)
    for b in layout(spec):
        k = (key, b["title"])
        if b["vtype"] == K:
            items = CARDS[k](); assert [i[0] for i in items] == b["fields"], f"{k}: field KPI {[i[0] for i in items]} != spesifikasi {b['fields']}"
            kpi(cv, b, b["title"], [(n, t, c) for n, t, c in items])
        else:
            REND[k](cv, b)
        used_keys.add(k)
    cv.save(OUT / f"{FILES[key]}.png")


for p in PAGES:
    render(p["no"], p, p["name"], p["no"], SL[p["no"]], PERIOD)
for sp in SUPPORT:
    d = sp["drill"]; render(sp["key"], sp, sp["name"], 0, [("Tahun", "2025")], "Halaman tersembunyi · diakses lewat klik kanan > Drill through", drill=(d[0].split("[")[1][:-1], d[1]))

# contoh drill-through di spesifikasi harus sama dengan hasil data (pit bermasalah, pelanggan terbesar, excavator terburuk)
assert [sp["drill"][1] for sp in SUPPORT] == [PIT, CUS, EXC], ([sp["drill"][1] for sp in SUPPORT], PIT, CUS, EXC)
# kelengkapan: setiap visual spesifikasi punya renderer & sebaliknya
spec_keys = {(p["no"], b["title"]) for p in PAGES for b in layout(p)} | {(s["key"], b["title"]) for s in SUPPORT for b in layout(s)}
assert spec_keys == used_keys, (spec_keys - used_keys, used_keys - spec_keys)


# ================================================================== TOOLTIP 320x240
def tooltip(tp, fname, title, rows, bars=None):
    cv = Canvas(320, 240, bg="#FFFFFF"); cv.rect(2, 2, 316, 236, "white", C["line"], 2, r=10)
    cv.rect(2, 2, 316, 38, C["char"], r=10); cv.rect(2, 22, 316, 18, C["char"], r=0); cv.text(14, 21, title, 14, "white", "bold")
    for i, (lab, val, col) in enumerate(rows):
        cv.text(14, 62 + i * 26, lab, 13, C["grey"]); cv.text(306, 62 + i * 26, val, 14, col, "bold", ha="right")
    if bars:
        for j, (lab, v, vmax, col) in enumerate(bars):
            yy = 62 + len(rows) * 26 + 8 + j * 14; cv.rect(14, yy, 292 * v / vmax, 8, col, r=3)
    cv.save(OUT / f"{fname}.png")


t = D["tt"]; var = t.a - t.t
assert set(f for f in TOOLTIPS[0]["fields"]) >= {"Total Coal Production (ton)", "Production Target (ton)"}
tooltip(TOOLTIPS[0], "tooltip_production", "Jul 2025 · Production",
        [("Total Coal Production (ton)", f"{t.a / 1e6:.2f} Mt", C["char"]), ("Production Target (ton)", f"{t.t / 1e6:.2f} Mt", C["steel"]),
         ("Production Variance (ton)", f"{var / 1e3:+,.0f} kt", C["green"] if var >= 0 else C["red"]),
         ("Coal Production MoM %", f"{t.a / t.pm - 1:+.1%}", C["green"] if t.a >= t.pm else C["red"]), ("Coal Production YoY %", f"{t.a / t.py - 1:+.1%}", C["green"] if t.a >= t.py else C["red"])],
        [("Aktual", t.a, max(t.a, t.t), C["char"]), ("Target", t.t, max(t.a, t.t), C["amber"])])
f_ = cba.loc["Fuel"]; v = f_.actual / f_.budget - 1
tooltip(TOOLTIPS[1], "tooltip_cost", "Fuel · 2025 · Cost",
        [("Total Operational Cost (USD)", usd(f_.actual), C["char"]), ("Budget Cost (USD)", usd(f_.budget), C["steel"]), ("Cost Variance %", f"{v:+.1%}", C["red"] if v > .02 else (C["amber"] if v > 0 else C["green"])),
         ("Cost Share %", f"{f_.actual / COST:.1%}", C["char"])], [("Aktual", f_.actual, max(f_.actual, f_.budget), C["char"]), ("Budget", f_.budget, max(f_.actual, f_.budget), "#B0BEC5")])
print(f"OK: {len(PAGES)} halaman + {len(SUPPORT)} drill-through + 2 tooltip -> {len(list(OUT.glob('*.png')))} gambar; {len(used_keys)} visual cocok dengan spesifikasi; nilai utama cocok dengan pustaka DAX")
