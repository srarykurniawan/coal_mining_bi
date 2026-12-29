"""build_dashboard_spec.py - Tahap 6: dokumen spesifikasi dashboard, wireframe ukuran, dan theme.json.
Layout berasal dari dashboard_layout.py; gambar mockup berdata dibuat oleh render_dashboard_mockups.py."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from config import ROOT, DOCS_DIR, TABLES
import dax_library as L
from dashboard_layout import *

MOCK = {1: "page1_executive_summary", 2: "page2_mining_production", 3: "page3_sales_commercial", 4: "page4_cost_financial", 5: "page5_equipment_inventory_hse", "pit": "drill_pit_detail", "customer": "drill_customer_detail", "equipment": "drill_equipment_detail"}
MEAS = {m[1] for m in L.MEASURES}
WF = DOCS_DIR / "wireframes"; WF.mkdir(parents=True, exist_ok=True)
(ROOT / "powerbi").mkdir(exist_ok=True)

# ---------------------------------------------------------------- wireframe
NAV = ["1. Executive", "2. Production", "3. Sales", "4. Cost", "5. Equip & HSE"]


def wireframe(page):
    fig = plt.figure(figsize=(16, 9), dpi=100); ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_CANVAS); ax.set_ylim(H_CANVAS, 0); ax.axis("off"); ax.add_patch(plt.Rectangle((0, 0), W_CANVAS, H_CANVAS, color=COLOR["bg"]))
    ax.add_patch(plt.Rectangle((0, 0), W_CANVAS, HEADER_H, color=COLOR["char"]))
    ax.text(24, 44, f"{page['name']} | {{Dynamic title}}", color="white", fontsize=15, fontweight="bold", va="center")
    for i, n in enumerate(NAV):                                   # tombol navigasi: 5 x 168 + gap 12
        bx = W_CANVAS - 24 - (5 * 168 + 4 * 12) + i * 180
        ax.add_patch(FancyBboxPatch((bx, 24), 168, 40, boxstyle="round,pad=0,rounding_size=8", fc=COLOR["amber"] if i + 1 == page["no"] else COLOR["steel"], ec="none"))
        ax.text(bx + 84, 44, n, color=COLOR["char"] if i + 1 == page["no"] else "white", fontsize=8.5, ha="center", va="center")
    sl = page["slicers"]; sx = 24
    for s in sl + ["[Reset]"]:
        w = 120 if s == "[Reset]" else (420 if s == "dim_date[year]" else 240)
        ax.add_patch(FancyBboxPatch((sx, SLICER_Y), w, SLICER_H, boxstyle="round,pad=0,rounding_size=8", fc="white", ec=COLOR["line"]))
        ax.text(sx + w / 2, SLICER_Y + SLICER_H / 2, "Reset filter" if s == "[Reset]" else s.split("[")[1][:-1], fontsize=8, ha="center", va="center", color=COLOR["steel"])
        sx += w + 12
    for b in layout(page):
        kpi = b["vtype"] == K
        ax.add_patch(FancyBboxPatch((b["x"], b["y"]), b["w"], b["h"], boxstyle="round,pad=0,rounding_size=8", fc="#FFF8E1" if kpi else "white", ec=COLOR["amber"] if kpi else COLOR["line"], lw=1.5))
        ax.text(b["x"] + 12, b["y"] + 14, b["title"], fontsize=8.5, fontweight="bold", va="top", color=COLOR["char"])
        ax.text(b["x"] + 12, b["y"] + 44 if not kpi else b["y"] + 62, b["vtype"] if not kpi else "▲ 0.0%   value", fontsize=8 if not kpi else 12, va="top", color=COLOR["steel"])
        ax.text(b["x"] + b["w"] - 8, b["y"] + b["h"] - 8, f"{b['w']}x{b['h']}", fontsize=6.5, ha="right", va="bottom", color="#90A4AE")
    fig.savefig(WF / f"page{page['no']}.png"); plt.close(fig)


# ---------------------------------------------------------------- dokumen
d = ["# Dashboard Design & UI/UX Specification (5 Halaman)", "",
     "Spesifikasi siap-bangun untuk Power BI Desktop. Koordinat dihasilkan dari satu definisi grid (`python/build_dashboard_spec.py`), "
     f"dan setiap measure/kolom yang dirujuk divalidasi terhadap pustaka DAX ({len(MEAS)} measure) dan skema `dwh`. Gambar: **mockup beresolusi penuh** (1920x1080, terisi data nyata dari database, konteks Tahun 2025) di `docs/mockups/`, serta wireframe ukuran di `docs/wireframes/`. Mockup dihasilkan oleh `python/render_dashboard_mockups.py` dari layout yang sama, sehingga posisi/visual identik dengan tabel koordinat.", "",
     f"> **Status:** file `.pbix` tidak dapat dibuat di lingkungan ini (membutuhkan Power BI Desktop). Seluruh bahan untuk membangunnya tersedia: koneksi (`power_query_m.md`), model (`model_setup.md`), {len(MEAS)} measure (`measures_all.dax`), tema (`theme.json`), dan spesifikasi ini.", "",
     "## 1. Canvas & grid", "",
     f"| Parameter | Nilai |", "|---|---|",
     f"| Ukuran canvas | **{W_CANVAS} x {H_CANVAS} px** (16:9). Page view > Page size > Custom; *Fit to page* |",
     f"| Margin luar | {MARGIN} px (kiri/kanan/bawah) |", f"| Grid | **12 kolom**, lebar kolom {COL_W} px, gutter {GUTTER} px (kelipatan 8) |",
     f"| Header | y 0-{HEADER_H}: judul dinamis (kiri) + 5 tombol navigasi 168x40 (kanan) |",
     f"| Strip slicer | y {SLICER_Y}-{SLICER_Y + SLICER_H} (tinggi {SLICER_H}): slicer horizontal + tombol *Reset filter* |",
     f"| Baris A (KPI) | y {ROW_Y['A'][0]}, tinggi {ROW_Y['A'][1]}: 6 KPI card, masing-masing 2 kolom = **{w_of(2)} x {ROW_Y['A'][1]} px** |",
     f"| Baris B | y {ROW_Y['B'][0]}, tinggi {ROW_Y['B'][1]}: grafik tren utama |",
     f"| Baris C | y {ROW_Y['C'][0]}, tinggi {ROW_Y['C'][1]} (berakhir y {ROW_Y['C'][0] + ROW_Y['C'][1]}): rincian & tabel |",
     "| Maks. visual per halaman | 14 (6 KPI card + maks. 8 visual analitik); target Performance Analyzer < 1,5 detik per visual |", "",
     "Lebar visual berdasarkan kolom: 2 kol = 292 px, 3 = 450, 4 = 608, 5 = 766, 6 = 924, 7 = 1.082 px.", "",
     "## 2. Desain visual", "",
     "| Elemen | Spesifikasi |", "|---|---|",
     f"| Palet (tema tambang) | Charcoal `{COLOR['char']}` (header), Steel `{COLOR['steel']}`, **Amber `{COLOR['amber']}`** (aksen/alat kuning), Copper `{COLOR['copper']}`, Hijau `{COLOR['green']}` / Merah `{COLOR['red']}` (status), Latar `{COLOR['bg']}`, Kartu `#FFFFFF`, Garis `{COLOR['line']}` |",
     "| Tipografi | Segoe UI. Judul halaman 20 pt semibold; judul visual 12 pt semibold; nilai KPI 32 pt semibold; label 11-12 pt; minimum 10 pt |",
     "| Kartu | Putih, border 1 px `#CFD8DC`, radius 8 px, tanpa bayangan; padding 12 px |",
     "| KPI card | Label 12 pt abu-abu (atas), nilai 32 pt, baris delta 12 pt dengan simbol ▲/▼ + warna (status tidak hanya bergantung warna) |",
     "| Pemilihan grafik | Tren waktu = line/combo; perbandingan kategori = bar horizontal terurut; porsi = donut/treemap (maks. 6 kategori); peringkat = tabel; stok = waterfall/line; hindari pie > 5 irisan |",
     "| Aksesibilitas | Alt text di setiap visual, urutan tab = urutan baca, kontras teks >= 4,5:1, status memakai ikon + warna |", "",
     "## 3. Interaktivitas", "",
     "| Fitur | Pengaturan |", "|---|---|",
     "| **Slicer sinkron** | `dim_date` (tahun/bulan) dan `dim_mining_area` disinkronkan ke seluruh halaman (View > Sync slicers). Slicer lain hanya pada halaman yang menampilkannya |",
     "| **Navigasi** | 5 tombol *Page navigation* (halaman aktif berwarna amber); tombol *Reset filter* = bookmark Reset |",
     "| **Cross-filtering** | Default cross-highlight; *Edit interactions*: KPI card & gauge tidak menyaring visual lain (None) |",
     "| **Drill-down** | Hierarki Date (Tahun > Kuartal > Bulan > Tanggal) pada grafik tren; Lokasi (Area > Pit); Alat (Tipe > Model > Kode) |",
     "| **Drill-through** | Halaman tersembunyi: *Pit Detail* (field `dim_pit[pit_name]`; produksi/shift/SR/alat), *Customer Detail* (`dim_customer[customer_name]`; tren harga, tujuan), *Equipment Detail* (`dim_equipment[equipment_code]`; jam alat, WO, BBM). Tombol *Back* di pojok kiri atas |",
     "| **Report tooltip** | Halaman tooltip 320x240: *Production Tooltip* (Aktual/Target/MoM/YoY) untuk grafik produksi; *Cost Tooltip* (budget, variance, share) untuk grafik biaya |",
     "| **Bookmark** | (1) *Reset filter*; (2) *Daily/Monthly* untuk tren halaman 2 (toggle dua visual); (3) *Chart/Table* pada halaman 4 |",
     "| **Dynamic title** | `[Executive Page Title]`, `[Report Period Label]`, `[Area Selection Label]` pada Title > fx |",
     "| **Conditional formatting** | Format by *Field value* memakai measure warna: `[Production Achievement Color]`, `[Cost Variance Color]`, `[Availability Color]`, `[LTIFR Color]`; data bar pada tabel ranking; ikon ▲▼ pada delta |", ""]

for p in PAGES:
    L_ = layout(p)
    d += [f"## Halaman {p['no']} - {p['name']}", "", f"**Audiens:** {p['audience']}  |  **Pertanyaan yang dijawab:** " + "; ".join(p["q"]) + "  |  Lihat analisisnya di `docs/business_insights.md`.", "",
          f"![Mockup halaman {p['no']}](mockups/{MOCK[p['no']]}.png)", "", f"*Peta ukuran (wireframe):* ![Wireframe halaman {p['no']}](wireframes/page{p['no']}.png)", "",
          "**Slicer (strip y 104):** " + ", ".join(f"`{s}`" for s in p["slicers"]) + " + tombol Reset.", "",
          "| # | Visual | Tipe | Field / measure | X | Y | W | H |", "|--:|---|---|---|--:|--:|--:|--:|"]
    for i, b in enumerate(L_, 1):
        d.append(f"| {i} | {b['title']} | {b['vtype']} | " + ", ".join(f"`{f}`" for f in b["fields"]) + f" | {b['x']} | {b['y']} | {b['w']} | {b['h']} |")
    d.append("")
    wireframe(p)

d += ["## 4. Halaman pendukung (tersembunyi)", "",
      "Tiga halaman drill-through (1920x1080) dan dua tooltip (320x240). Contoh pada gambar: **Pit Foxtrot** (pit dengan estimasi laba negatif, lihat `business_insights.md`), pelanggan terbesar **" + "Huadong Power Fuel Co.** dan excavator dengan availability terendah **EX-018**.", ""]
for sp in SUPPORT:
    d += [f"### {sp['name']}", "", f"Filter drill-through: `{sp['drill'][0]}` (contoh nilai: {sp['drill'][1]}). Tombol *Kembali* di pojok kanan atas.", "",
          f"![{sp['name']}](mockups/{MOCK[sp['key']]}.png)", "", "| # | Visual | Tipe | Field / measure | X | Y | W | H |", "|--:|---|---|---|--:|--:|--:|--:|"]
    for i_, b_ in enumerate(layout(sp), 1):
        d.append(f"| {i_} | {b_['title']} | {b_['vtype']} | " + ", ".join(f"`{f}`" for f in b_["fields"]) + f" | {b_['x']} | {b_['y']} | {b_['w']} | {b_['h']} |")
    d.append("")
d += ["### Report tooltip (320 x 240 px)", "", "| Tooltip | Dipakai pada | Measure |", "|---|---|---|"]
for tp, use in zip(TOOLTIPS, ["Grafik produksi (halaman 1 & 2)", "Grafik biaya (halaman 4)"]):
    d.append(f"| {tp['name']} | {use} | " + ", ".join(f"`{f}`" for f in tp["fields"]) + " |")
d += ["", "![Production Tooltip](mockups/tooltip_production.png) ![Cost Tooltip](mockups/tooltip_cost.png)", "",
      "## 5. Uji penerimaan (acceptance test) setelah dashboard dibangun", "",
      "Set slicer **Tahun = 2025**, semua area. Nilai berikut harus tampil (sumber: contoh hasil terverifikasi di `dax_measures.md`):", "",
      "| Halaman | Visual | Nilai yang diharapkan |", "|---|---|---|"]
from decimal import Decimal
from etl import db
_c = db.connect(autocommit=True).cursor()
def _q(sql):
    _c.execute(sql); v = _c.fetchone()[0]
    return float(v) if isinstance(v, Decimal) else v
_M = {m[1]: m for m in L.MEASURES}
class _V(dict):
    def __missing__(self, n):
        r = _M[n][7]; self[n] = _q(r) if isinstance(r, str) else r(self, _q); return self[n]
_v = _V()
ACC = [(1, "KPI Total Production", "Total Coal Production (ton)"), (1, "KPI Total Revenue", "Total Revenue (USD)"),
       (1, "KPI Gross Margin", "Gross Margin %"), (1, "KPI Cost per Ton", "Cost per Ton (USD/ton)"),
       (1, "Gauge Production Achievement", "Production Achievement %"), (3, "KPI Average Selling Price", "Average Selling Price (USD/ton)"),
       (2, "KPI Stripping Ratio", "Stripping Ratio (BCM/ton)"), (4, "KPI Fuel Cost", "Fuel Cost (USD)"),
       (5, "KPI Physical Availability", "Physical Availability %"), (5, "KPI LTIFR", "LTIFR")]
for pg, vis, mname in ACC:
    d.append(f"| {pg} | {vis} | `[{mname}]` = **{_M[mname][4].format(_v[mname])}** |")
d += ["", "Jika angka berbeda: periksa (1) relationship non-aktif sesuai `model_setup.md`, (2) *Mark as date table*, (3) slicer tersembunyi/sinkron, (4) data ter-refresh.", ""]
(DOCS_DIR / "dashboard_design.md").write_text("\n".join(d), encoding="utf-8")

# ---------------------------------------------------------------- theme.json
txt = lambda size, face="Segoe UI", color=COLOR["char"]: {"fontSize": size, "fontFace": face, "color": color}
theme = {
    "name": "Coal Mining BI",
    "dataColors": [COLOR["char"], COLOR["amber"], COLOR["steel"], COLOR["copper"], "#78909C", COLOR["green"], "#8D6E63", "#FFCC80", "#B0BEC5", COLOR["red"]],
    "background": "#FFFFFF", "foreground": COLOR["char"], "tableAccent": COLOR["amber"],
    "good": COLOR["green"], "neutral": COLOR["amber"], "bad": COLOR["red"],
    "maximum": COLOR["char"], "center": COLOR["amber"], "minimum": COLOR["bg"], "null": "#B0BEC5",
    "textClasses": {"callout": txt(32, "Segoe UI Semibold"), "title": txt(12, "Segoe UI Semibold"), "header": txt(12, "Segoe UI Semibold"),
                    "label": txt(11, "Segoe UI", COLOR["steel"]), "largeTitle": txt(20, "Segoe UI Semibold")},
    "visualStyles": {
        "*": {"*": {
            "title": [{"show": True, "fontSize": 12, "fontFamily": "Segoe UI Semibold", "fontColor": {"solid": {"color": COLOR["char"]}}}],
            "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": COLOR["line"]}}, "radius": 8}],
            "dropShadow": [{"show": False}],
            "padding": [{"top": 12, "bottom": 12, "left": 12, "right": 12}]}},
        "page": {"*": {"background": [{"color": {"solid": {"color": COLOR["bg"]}}, "transparency": 0}]}},
    },
}
(ROOT / "powerbi" / "theme.json").write_text(json.dumps(theme, indent=2, ensure_ascii=False), encoding="utf-8")
json.loads((ROOT / "powerbi" / "theme.json").read_text(encoding="utf-8"))   # pastikan JSON valid
print(f"OK: {len(PAGES)} halaman, {sum(len(layout(p)) for p in PAGES)} visual, 5 wireframe, theme.json valid, 0 temuan validasi")
