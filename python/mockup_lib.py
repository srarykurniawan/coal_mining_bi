"""mockup_lib.py - infrastruktur render mockup dashboard (kanvas piksel 1920x1080, gaya sesuai theme.json)."""
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Wedge, Rectangle
from etl import db
from dashboard_layout import (W_CANVAS, H_CANVAS, HEADER_H, SLICER_Y, SLICER_H, COLOR, K, layout)

warnings.filterwarnings("ignore")
PT = 0.72                                   # piksel -> poin (dpi 100)
C = dict(char=COLOR["char"], steel=COLOR["steel"], amber=COLOR["amber"], copper=COLOR["copper"], green=COLOR["green"], red=COLOR["red"],
         bg=COLOR["bg"], card="#FFFFFF", line=COLOR["line"], grey="#78909C", pale="#FFF8E1", light="#B0BEC5")
SERIES = [C["char"], C["amber"], C["steel"], C["copper"], "#78909C", C["green"], "#8D6E63", "#FFCC80"]
MON = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
_conn = None


def Q(sql):
    global _conn
    if _conn is None:
        _conn = db.connect(autocommit=True)
    df = pd.read_sql(sql, _conn)
    for c in df.columns:
        if df[c].dtype == object:
            try:
                df[c] = df[c].astype(float)
            except (TypeError, ValueError):
                pass
    return df


class Canvas:
    def __init__(self, W=W_CANVAS, H=H_CANVAS, bg=C["bg"]):
        self.W, self.H = W, H
        self.fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
        self.bg = self.fig.add_axes([0, 0, 1, 1]); self.bg.set_xlim(0, W); self.bg.set_ylim(H, 0); self.bg.axis("off")
        self.bg.add_patch(Rectangle((0, 0), W, H, color=bg, zorder=0))

    def rect(self, x, y, w, h, fc, ec="none", lw=1, r=8, z=1):
        self.bg.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z))

    def text(self, x, y, s, px=14, color=C["char"], weight="normal", ha="left", va="center", z=5, **kw):
        self.bg.text(x, y, s, fontsize=px * PT, color=color, fontweight=weight, ha=ha, va=va, zorder=z, **kw)

    def axes(self, x, y, w, h):
        ax = self.fig.add_axes([x / self.W, 1 - (y + h) / self.H, w / self.W, h / self.H], zorder=6)
        ax.patch.set_alpha(0)
        return ax

    def save(self, path):
        self.fig.savefig(path, dpi=100); plt.close(self.fig)


def style(ax, grid="y", size=8.6):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(C["line"])
    ax.tick_params(labelsize=size, colors=C["steel"], length=0)
    if grid:
        ax.grid(axis=grid, color=C["line"], lw=.6); ax.set_axisbelow(True)
    return ax


LEFTS = {"Production by Mining Area": 104, "Production by Pit": 62, "Production by Shift": 44, "Stripping Ratio Actual vs Plan": 62, "Equipment Utilization by Type": 84,
         "Sales by Customer (Top 10)": 196, "Sales by Destination": 104, "Equipment Hours by Type": 74, "Sales by Coal Type": 44, "Budget vs Actual by Category": 150, "Incidents by Type": 44}
RIGHTS = {"Revenue Trend & ASP": 46, "Cost vs Revenue": 46, "Revenue vs Cost & Margin": 46, "Daily / Monthly Production Trend (bookmark toggle)": 46, "Monthly Cost Trend by Category": 46,
          "Monthly Production & Stripping Ratio": 46, "Monthly Volume & ASP": 46, "Fuel Consumption": 46}


def card(cv, b, title=None, sub=None):
    cv.rect(b["x"], b["y"], b["w"], b["h"], C["card"], C["line"], 1.2)
    if title:
        cv.text(b["x"] + 16, b["y"] + 20, title, 15, C["char"], "bold")
    if sub:
        cv.text(b["x"] + b["w"] - 16, b["y"] + 20, sub, 11.5, C["grey"], ha="right")
    left, right = LEFTS.get(title, 44), RIGHTS.get(title, 16)
    return b["x"] + left, b["y"] + 44, b["w"] - left - right, b["h"] - 58


def kpi(cv, b, title, items):
    """items: [(nama_measure, teks, warna)]; item pertama = nilai utama; nama berakhiran 'Color' = warna aksen (tidak ditampilkan)."""
    accent = C["amber"]; main = None; subs = []
    for name, txt, col in items:
        if name.endswith("Color"):
            accent = txt
        elif main is None:
            main = txt
        else:
            subs.append((txt, col))
    cv.rect(b["x"], b["y"], b["w"], b["h"], C["card"], C["line"], 1.2)
    cv.rect(b["x"], b["y"] + 10, 6, b["h"] - 20, accent, r=3, z=3)
    cv.text(b["x"] + 22, b["y"] + 22, title, 14, C["grey"], "bold")
    cv.text(b["x"] + 22, b["y"] + 62, main, 36, C["char"], "bold")
    for i, (t, col) in enumerate(subs[:2]):
        cv.text(b["x"] + 22, b["y"] + 96 + i * 20 if len(subs) > 1 else b["y"] + 100, t, 13, col, "bold" if col != C["grey"] else "normal")


def table(cv, b, headers, rows, widths, aligns=None, row_h=30, dots=None, bars=None, font=13):
    """Tabel gaya Power BI di dalam kartu. widths = fraksi lebar; dots = {(r,c): warna}; bars = {c: (nilai_maks, warna)}."""
    x0, y0, w = b["x"] + 14, b["y"] + 44, b["w"] - 28
    xs = np.cumsum([0] + list(widths)) * w + x0
    aligns = aligns or ["l"] + ["r"] * (len(headers) - 1)
    cv.rect(x0 - 4, y0, w + 8, row_h, "#ECEFF1", r=4, z=2)
    for i, h in enumerate(headers):
        tx = xs[i] + 6 if aligns[i] == "l" else xs[i + 1] - 8
        cv.text(tx, y0 + row_h / 2, h, 12, C["steel"], "bold", ha="left" if aligns[i] == "l" else "right")
    for r, row in enumerate(rows):
        yy = y0 + row_h * (r + 1)
        if r % 2:
            cv.rect(x0 - 4, yy, w + 8, row_h, "#FAFBFC", r=0, z=2)
        for i, v in enumerate(row):
            tx = xs[i] + 6 if aligns[i] == "l" else xs[i + 1] - 8
            if bars and i in bars:
                mx, colr = bars[i]; frac = min(float(v[1]) / mx, 1)
                cv.rect(xs[i] + 4, yy + 7, (xs[i + 1] - xs[i] - 12) * frac, row_h - 14, colr, r=2, z=3)
                cv.text(xs[i + 1] - 8, yy + row_h / 2, v[0], font, C["char"], ha="right", z=7)
                continue
            col = C["char"]
            if dots and (r, i) in dots:
                if aligns[i] == "l":
                    cv.bg.add_patch(plt.Circle((tx + 4, yy + row_h / 2), 5.5, color=dots[(r, i)], zorder=6)); tx = tx + 18
                else:
                    cv.bg.add_patch(plt.Circle((xs[i + 1] - 13, yy + row_h / 2), 5.5, color=dots[(r, i)], zorder=6)); tx = xs[i + 1] - 26
            cv.text(tx, yy + row_h / 2, v, font, col, ha="left" if aligns[i] == "l" else "right")
    return y0 + row_h * (len(rows) + 1)


def chrome(cv, name, nav_no, slicers, title_right, nav=("1. Executive", "2. Production", "3. Sales", "4. Cost", "5. Equip & HSE"), drill=None):
    cv.rect(0, 0, cv.W, HEADER_H, C["char"], r=0)
    cv.text(24, 32, name, 24, "white", "bold")
    cv.text(24, 66, title_right, 14, "#B0BEC5")
    if drill is None:
        for i, n in enumerate(nav):
            bx = cv.W - 24 - (5 * 168 + 4 * 12) + i * 180
            act = (i + 1 == nav_no)
            cv.rect(bx, 24, 168, 40, C["amber"] if act else C["steel"], r=8)
            cv.text(bx + 84, 44, n, 14, C["char"] if act else "white", "bold" if act else "normal", ha="center")
    else:
        cv.rect(cv.W - 24 - 150, 24, 150, 40, C["steel"], r=8); cv.text(cv.W - 24 - 75, 44, "◀  Kembali", 14, "white", ha="center")
        cv.rect(cv.W - 24 - 150 - 12 - 390, 24, 390, 40, C["amber"], r=8)
        cv.text(cv.W - 24 - 150 - 12 - 195, 44, f"{drill[0]} = {drill[1]}", 13, C["char"], "bold", ha="center")
    sx = 24
    for lab, val in slicers + [("", "Reset filter")]:
        reset = lab == ""
        w = 120 if reset else (420 if lab == "Tahun" else 240)
        cv.rect(sx, SLICER_Y, w, SLICER_H, "white" if not reset else C["bg"], C["line"], 1.2, r=8)
        if reset:
            cv.text(sx + w / 2, SLICER_Y + SLICER_H / 2, "↺  Reset filter", 13, C["steel"], ha="center")
        elif lab == "Tahun":
            cv.text(sx + 14, SLICER_Y + SLICER_H / 2, "Tahun", 12, C["grey"], "bold")
            for i, yv in enumerate(["2023", "2024", "2025", "2026"]):
                tx = sx + 82 + i * 82; sel = yv == val
                cv.rect(tx, SLICER_Y + 8, 74, SLICER_H - 16, C["amber"] if sel else "#ECEFF1", r=6, z=3)
                cv.text(tx + 37, SLICER_Y + SLICER_H / 2, yv, 14, C["char"], "bold" if sel else "normal", ha="center", z=6)
        else:
            cv.text(sx + 14, SLICER_Y + 14, lab, 10.5, C["grey"]); cv.text(sx + 14, SLICER_Y + 33, val, 14, C["char"], "bold")
            cv.text(sx + w - 18, SLICER_Y + SLICER_H / 2, "▾", 14, C["steel"], ha="center")
        sx += w + 12


def gauge(ax, value, label, vmax=1.2, color=C["amber"]):
    ax.set_xlim(-1.25, 1.25); ax.set_ylim(-0.35, 1.2); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Wedge((0, 0), 1, 0, 180, width=.28, color="#ECEFF1"))
    frac = min(value / vmax, 1)
    ax.add_patch(Wedge((0, 0), 1, 180 - 180 * frac, 180, width=.28, color=color))
    tx = np.pi * (1 - 1 / vmax)
    ax.plot([.62 * np.cos(tx), 1.08 * np.cos(tx)], [.62 * np.sin(tx), 1.08 * np.sin(tx)], color=C["char"], lw=2)
    ax.text(0, .22, f"{value * 100:.1f}%", ha="center", va="center", fontsize=22 * PT, fontweight="bold", color=C["char"])
    ax.text(0, -.2, label, ha="center", va="center", fontsize=12 * PT, color=C["steel"])
    ax.text(-1, -.06, "0%", ha="center", fontsize=10 * PT, color=C["grey"]); ax.text(1, -.06, "120%", ha="center", fontsize=10 * PT, color=C["grey"])


def squarify(vals, x, y, w, h):
    tot = float(sum(vals)); v = [a * w * h / tot for a in vals]; out = []

    def worst(row, side):
        s = sum(row); return max(max(side * side * r / (s * s), (s * s) / (side * side * r)) for r in row)

    def place(row, x, y, w, h):
        s = sum(row)
        if w >= h:
            cw = s / h; yy = y
            for r in row:
                out.append((x, yy, cw, r / cw)); yy += r / cw
            return x + cw, y, w - cw, h
        rh = s / w; xx = x
        for r in row:
            out.append((xx, y, r / rh, rh)); xx += r / rh
        return x, y + rh, w, h - rh

    row, i = [], 0
    while i < len(v):
        side = min(w, h)
        if not row or worst(row + [v[i]], side) <= worst(row, side):
            row.append(v[i]); i += 1
        else:
            x, y, w, h = place(row, x, y, w, h); row = []
    if row:
        place(row, x, y, w, h)
    return out


def fmtM(v, d=1, pre=""):
    return f"{pre}{v / 1e6:,.{d}f}M"


def delta(v, up_good=True, suffix=""):
    good = (v >= 0) == up_good
    return (f"{'▲' if v >= 0 else '▼'} {v * 100:+.1f}%{suffix}", C["green"] if good else C["red"])
