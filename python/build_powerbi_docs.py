"""build_powerbi_docs.py - Tahap 5: dokumentasi model Power BI + pustaka DAX (dari dax_library.py).

Menghasilkan: powerbi/dax_measures.md, measures_all.dax, measures.csv, power_query_m.md, model_setup.md
              docs/dax_validation_report_tahap5.md
Validasi otomatis: lint DAX (kurung, referensi measure/kolom/tabel, fungsi dikenal, tanpa dependensi melingkar),
nilai contoh dihitung dari PostgreSQL (butuh PG* env var), dan uji identitas antar-measure.
"""
import csv, re, sys
from decimal import Decimal
from config import ROOT, TABLES
from schema_meta import META, ORDER, INACTIVE
from etl import db
import dax_library as L

OUT = ROOT / "powerbi"; OUT.mkdir(exist_ok=True)
MEAS = {m[1]: m for m in L.MEASURES}
assert len(MEAS) == len(L.MEASURES), "nama measure ganda"

GLOSS = {
    "SUM": "menjumlahkan seluruh nilai kolom pada filter context saat ini.",
    "AVERAGE": "rata-rata kolom; sel kosong diabaikan (bukan dihitung nol).",
    "COUNTROWS": "menghitung jumlah baris tabel pada filter context.",
    "DISTINCTCOUNT": "menghitung nilai unik pada kolom (kebal terhadap baris ganda).",
    "DIVIDE": "pembagian aman: mengembalikan BLANK (bukan error) bila penyebut 0/kosong.",
    "CALCULATE": "menghitung ekspresi dengan MENGUBAH filter context (inti DAX).",
    "IF": "percabangan kondisional.", "SWITCH": "percabangan banyak kondisi (SWITCH(TRUE(), ...) = IF bertingkat).",
    "TRUE": "nilai logika benar (dipakai pada pola SWITCH(TRUE(), ...)).",
    "ISFILTERED": "TRUE bila kolom/tabel disaring LANGSUNG oleh slicer/filter (bukan lewat relationship).",
    "ISBLANK": "TRUE bila nilai kosong.", "BLANK": "mengembalikan nilai kosong (visual menyembunyikannya).",
    "ALLSELECTED": "menghapus filter baris tetapi mempertahankan pilihan slicer/filter luar -> penyebut persentase 'dari yang dipilih'.",
    "ALL": "menghapus seluruh filter pada tabel/kolom.", "REMOVEFILTERS": "menghapus filter pada tabel/kolom (pengganti ALL di dalam CALCULATE).",
    "RANKX": "peringkat nilai ekspresi terhadap himpunan baris (DENSE = tanpa lompatan nomor).",
    "TOTALYTD": "nilai akumulasi dari awal tahun sampai tanggal terakhir pada konteks.",
    "DATEADD": "menggeser himpunan tanggal sejauh N interval (mis. -1 MONTH).",
    "SAMEPERIODLASTYEAR": "himpunan tanggal yang sama setahun sebelumnya.",
    "FILTER": "menyaring baris tabel berdasarkan kondisi (iterator).", "MAX": "nilai terbesar.", "MIN": "nilai terkecil.",
    "RELATED": "mengambil nilai kolom dari sisi 'one' relationship (dimensi) pada baris fakta.",
    "DATEDIFF": "selisih dua tanggal dalam satuan tertentu (DAY).",
    "FORMAT": "mengubah nilai menjadi teks dengan format tertentu (mis. tanggal \"d MMM yyyy\").",
    "SELECTEDVALUE": "mengembalikan nilai bila kolom hanya punya satu nilai terpilih, jika tidak mengembalikan nilai alternatif.",
}
KNOWN_TABLES = set(TABLES)


# ------------------------------------------------------------------ lint
def strip_strings(s):
    return re.sub(r'"[^"]*"', '""', s)


def refs(dax):
    s = strip_strings(dax)
    meas = re.findall(r"(?<![\w'])\[([^\]]+)\]", s)
    cols = re.findall(r"\b((?:dim|fact)_\w+)\[([^\]]+)\]", s)
    tabs = set(re.findall(r"\b((?:dim|fact)_\w+)\b", s))
    funcs = re.findall(r"\b([A-Z][A-Z0-9\.]*)\(", s)
    return meas, cols, tabs, funcs


lint, deps = [], {}
for name, m in MEAS.items():
    dax = m[2]
    s = strip_strings(dax)
    if s.count("(") != s.count(")"):
        lint.append(f"{name}: kurung tidak seimbang")
    mr, cols, tabs, funcs = refs(dax)
    deps[name] = []
    for r in mr:
        if r not in MEAS:
            lint.append(f"{name}: measure [{r}] tidak ada")
        elif r not in deps[name]:
            deps[name].append(r)
    for t, c in cols:
        if t not in KNOWN_TABLES or c not in TABLES[t]["cols"]:
            lint.append(f"{name}: kolom {t}[{c}] tidak ada di skema dwh")
    for t in tabs:
        if t not in KNOWN_TABLES:
            lint.append(f"{name}: tabel {t} tidak ada")
    for f in funcs:
        if f not in GLOSS:
            lint.append(f"{name}: fungsi {f} belum ada di glosarium")
LEVEL = {}


def level(n, stack=()):
    if n in stack:
        lint.append(f"dependensi melingkar: {' -> '.join(stack + (n,))}"); return 0
    if n not in LEVEL:
        LEVEL[n] = 0 if not deps[n] else 1 + max(level(d, stack + (n,)) for d in deps[n])
    return LEVEL[n]


for n in MEAS:
    level(n)
used_by = {n: [k for k, d in deps.items() if n in d] for n in MEAS}

# ------------------------------------------------------------------ nilai contoh dari PostgreSQL
conn = db.connect(autocommit=True); cur = conn.cursor()


def q(sql):
    cur.execute(sql); v = cur.fetchone()[0]
    return float(v) if isinstance(v, Decimal) else v


class V(dict):
    def __missing__(self, name):
        ref = MEAS[name][7]
        val = q(ref) if isinstance(ref, str) else ref(self, q)
        self[name] = val
        return val


vals = V()
for n in MEAS:
    vals[n]


def show(n):
    v = vals[n]; m = MEAS[n]
    return "(BLANK)" if v is None else m[4].format(v)


def ctx(n):
    m = MEAS[n]
    return m[8] if len(m) > 8 else (L.OKT if m[0] == L.CAT_TIME else L.FY)


# ------------------------------------------------------------------ uji identitas antar-measure
v = vals
ident = [
    ("Gross Profit = Revenue - Total Cost", abs(v["Gross Profit (USD)"] - (v["Total Revenue (USD)"] - v["Total Operational Cost (USD)"])) < 1),
    ("Volume Effect + Price Effect = Revenue Variance", abs(v["Revenue Volume Effect (USD)"] + v["Revenue Price Effect (USD)"] - v["Revenue Variance vs Target (USD)"]) < 1),
    ("Effective Utilization = PA x UA", abs(v["Effective Utilization %"] - v["Physical Availability %"] * v["Utilization of Availability %"]) < 1e-9),
    ("Net Stock Movement = Closing - Opening (neraca stok)", abs(v["Net Stock Movement (ton)"] - (v["Closing Stock (ton)"] - v["Opening Stock (ton)"])) < 1),
    ("Hauling Volume = Total Coal Production", abs(v["Hauling Volume (ton)"] - v["Total Coal Production (ton)"]) < 1),
    ("Fuel Cost (kategori) = Equipment Fuel Spend", abs(v["Fuel Cost (USD)"] - v["Equipment Fuel Spend (USD)"]) < 1),
    ("Maintenance Cost (kategori) = Maintenance WO Cost", abs(v["Maintenance Cost (USD)"] - v["Maintenance WO Cost (USD)"]) < 1),
    ("Labor Cost (kategori) = Employee Labor Cost", abs(v["Labor Cost (USD)"] - v["Employee Labor Cost (USD)"]) < 1),
    ("Stripping Ratio = Overburden / Coal", abs(v["Stripping Ratio (BCM/ton)"] - v["Total Overburden (BCM)"] / v["Total Coal Production (ton)"]) < 1e-9),
    ("Production Achievement = Aktual / Target", abs(v["Production Achievement %"] - v["Total Coal Production (ton)"] / v["Production Target (ton)"]) < 1e-9),
    ("Break-even ASP + Profit per Ton = ASP", abs(v["Break-even ASP (USD/ton)"] + v["Profit per Ton Sold (USD/ton)"] - v["Average Selling Price (USD/ton)"]) < 1e-6),
    ("Cumulative Production akhir tahun = Total Production", abs(v["Cumulative Production (ton)"] - v["Total Coal Production (ton)"]) < 1),
    ("Kewajaran: LTIFR 2025 antara 0 dan 1,5", 0 <= v["LTIFR"] <= 1.5),
    ("Kewajaran: Off-Spec % antara 0 dan 100%", 0 <= v["Off-Spec Sample %"] <= 1),
]

# ------------------------------------------------------------------ dax_measures.md
md = ["# DAX Measures Library - Coal Mining BI", "",
      f"**{len(MEAS)} measure** dalam **{len(L.CATEGORIES)} kategori**, seluruhnya divalidasi otomatis (lint kolom/tabel/measure, tanpa dependensi melingkar). "
      "Contoh hasil dihitung langsung dari database PostgreSQL `dwh` dengan SQL independen, sehingga angka yang sama harus muncul di Power BI pada konteks yang disebutkan.", "",
      "## Konvensi", "",
      "- Semua measure disimpan di tabel kosong `_Measures`; nama menyertakan satuan: `(ton)`, `(USD)`, `%`.",
      "- Tabel kalender: `dim_date` (kolom `[date]` ditandai **Mark as date table**). Fungsi time intelligence memakai `dim_date[date]`.",
      "- `DIVIDE()` dipakai untuk semua rasio (tidak pernah `/`). Rasio dihitung dari komponen, tidak pernah merata-ratakan rasio.",
      "- **Guard `ISFILTERED`**: target dan biaya hanya tersedia pada grain area-bulan. Measure yang membandingkannya dengan data berdimensi lebih halus (pit, shift, pelanggan) mengembalikan BLANK pada konteks itu, bukan angka menyesatkan.",
      "- **Semi-aditif**: stok (`Closing/Opening Stock`) diambil pada hari terakhir/pertama periode, tidak dijumlah antar hari.",
      "- Relationship non-aktif (lihat `model_setup.md`) diaktifkan lewat `USERELATIONSHIP` bila diperlukan; tidak ada measure di sini yang membutuhkannya.",
      "- Untuk time intelligence lintas banyak measure, alternatif praktik terbaik: *calculation group* (Tabular Editor). Di sini ditulis eksplisit agar langsung bisa dipakai tanpa alat tambahan.", "",
      "## Hierarki dependensi", "",
      "Level 0 = measure dasar (langsung dari kolom); level N = bergantung pada measure level N-1.", "",
      "| Level | Jumlah | Contoh |", "|--:|--:|---|"]
for lv in sorted(set(LEVEL.values())):
    names = [n for n, x in LEVEL.items() if x == lv]
    md.append(f"| {lv} | {len(names)} | {', '.join('`' + n + '`' for n in names[:3])} |")
md += ["", "Contoh rantai: `Gross Margin %` -> `Gross Profit (USD)` -> (`Total Revenue (USD)` <- `fact_sales[revenue_usd]`, `Total Operational Cost (USD)` <- `fact_cost[actual_cost_usd]`).", "",
       "## Daftar isi", ""]
for i, c in enumerate(L.CATEGORIES, 1):
    md.append(f"{i}. {c} ({sum(1 for m in L.MEASURES if m[0] == c)} measure)")
md.append("")
for c in L.CATEGORIES:
    md += [f"---", f"## {c}", ""]
    for m in [m for m in L.MEASURES if m[0] == c]:
        n = m[1]; mr, cols, tabs, funcs = refs(m[2])
        used = sorted({f for f in funcs}); tc = sorted({f"`{t}[{col}]`" for t, col in cols})
        md += [f"### {n}", "", "```dax", f"{n} =", *["    " + ln for ln in m[2].split("\n")], "```", "",
               f"- **Fungsi & tujuan:** {m[5]}",
               "- **Penjelasan fungsi DAX:** " + "; ".join(f"`{f}` {GLOSS[f].rstrip('.')}" for f in used) if used else "- **Penjelasan fungsi DAX:** referensi measure saja (tanpa fungsi tambahan).",
               "- **Tabel & kolom:** " + (", ".join(tc) if tc else "tidak langsung (hanya lewat measure lain)"),
               "- **Hubungan dengan measure lain:** " + ("bergantung pada " + ", ".join(f"`[{d}]`" for d in deps[n]) if deps[n] else "measure dasar (level 0)") +
               ("; dipakai oleh " + ", ".join(f"`[{u}]`" for u in used_by[n][:6]) + (" dst." if len(used_by[n]) > 6 else "") if used_by[n] else "; tidak dipakai measure lain (measure akhir)") + f". Level dependensi: {LEVEL[n]}.",
               f"- **Contoh hasil** ({ctx(n)}): **{show(n)}**",
               f"- **Penggunaan di dashboard:** {m[6]}", f"- **Format:** `{m[3]}`", ""]
(OUT / "dax_measures.md").write_text("\n".join(md), encoding="utf-8")

# ------------------------------------------------------------------ measures_all.dax + csv
dx = [f"// Coal Mining BI - DAX Measures Library ({len(MEAS)} measure) - dihasilkan oleh python/build_powerbi_docs.py",
      "// Cara pakai: Power BI Desktop > DAX query view > tempel > 'Update model: add new measure' (tabel _Measures harus sudah ada).", "", "DEFINE"]
for c in L.CATEGORIES:
    dx.append(f"    // ---------- {c} ----------")
    for m in [m for m in L.MEASURES if m[0] == c]:
        body = m[2].replace("\n", "\n        ")
        dx.append(f"    MEASURE _Measures[{m[1]}] =\n        {body}")
dx += ["", f'EVALUATE ROW("Measures defined", {len(MEAS)})']
(OUT / "measures_all.dax").write_text("\n".join(dx), encoding="utf-8")
with open(OUT / "measures.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["table", "name", "expression", "format_string", "display_folder"])
    for m in L.MEASURES:
        w.writerow(["_Measures", m[1], m[2], m[3], m[0]])

# ------------------------------------------------------------------ power_query_m.md
pq = ["# Power Query (M) - Koneksi PostgreSQL", "",
      "1. **Home > Transform data > Manage parameters > New**: buat `ServerName` (Text, mis. `localhost:5432`) dan `DatabaseName` (Text, `coal_mining_bi`).",
      "2. Untuk setiap tabel: **New Source > Blank Query > Advanced Editor**, tempel kode di bawah, beri nama sama dengan nama tabel.",
      "3. Mode **Import** (total ±0,9 juta baris; `fact_equipment_usage` terbesar ±395 ribu baris, muat < 1 menit). Untuk refresh bertahap gunakan *Incremental refresh* pada kolom tanggal "
      "(parameter RangeStart/RangeEnd) di fakta harian setelah proyek dipublikasikan.",
      "4. Kredensial: pilih *Database* dan isi user/password PostgreSQL.", "", "```m", "// ---- pola yang sama untuk SEMUA tabel (ganti Item) ----",
      "let", "    Source = PostgreSQL.Database(ServerName, DatabaseName),", '    Tbl    = Source{[Schema = "dwh", Item = "fact_production"]}[Data]', "in", "    Tbl", "```", "",
      "**Daftar tabel yang diimpor (26):** " + ", ".join(f"`{t}`" for t in ORDER) + ".", "",
      "Tipe data sudah benar dari database (DATE, NUMERIC, INTEGER). Tidak ada transformasi di Power Query: seluruh pembersihan sudah dilakukan ETL (Tahap 4), "
      "sehingga model Power BI ringan dan konsisten. Jangan memuat skema `staging` dan `etl`.", ""]
(OUT / "power_query_m.md").write_text("\n".join(pq), encoding="utf-8")

# ------------------------------------------------------------------ model_setup.md
rels = [(t, c, d, TABLES[d]["pk"]) for t in ORDER for c, d in TABLES[t]["fks"].items()]
ms = ["# Panduan Model Power BI (Star Schema)", "",
      "## 1. Langkah penyusunan", "",
      "1. Impor 26 tabel (`power_query_m.md`). Buat tabel kosong **`_Measures`** (Enter Data, 1 kolom lalu sembunyikan kolomnya).",
      "2. **Model view**: buat relationship sesuai tabel di bagian 2 (Many-to-One, arah filter **Single**). Power BI biasanya mendeteksi otomatis dari nama kolom `*_key`; periksa hasilnya.",
      "3. Tandai `dim_date` sebagai **Date table** (kolom `date`).",
      "4. Tempel `measures_all.dax` pada **DAX query view** lalu *Update model*. Atur *Display folder* = kategori (lihat `measures.csv`) dan *format string* tiap measure.",
      "5. Sembunyikan seluruh kolom `*_key`/`*_id` pada tabel fakta dan kolom ukuran mentah (gunakan measure). Set summarization numeric = *Don't summarize*.", "",
      "## 2. Relationship (46 FK; 43 aktif, 3 non-aktif)", "",
      "Semua **Many-to-One**, filter **Single** (dimensi menyaring fakta). Tiga relationship non-aktif mencegah jalur filter ganda (ambigu):", "",
      "| Dari (Many) | Ke (One) | Status | Catatan |", "|---|---|:-:|---|"]
for (a, c, b, pk) in rels:
    ina = INACTIVE.get((a, c))
    ms.append(f"| `{a}[{c}]` | `{b}[{pk}]` | {'Non-aktif' if ina else 'Aktif'} | {ina or ''} |")
ms += ["", "## 3. Pengaturan kolom & hierarki", "",
       "| Tabel | Pengaturan |", "|---|---|",
       "| `dim_date` | **Sort by column**: `month_name` by `month_no`; `day_name` by `day_of_week_no`. Hierarki **Date**: `year` > `quarter` > `month_name` > `date` |",
       "| `dim_mining_area` / `dim_pit` | Hierarki **Lokasi**: `area_name` > `pit_name` (pit berada di tabel `dim_pit`; gunakan `area_name` dari `dim_mining_area` pada slicer) |",
       "| `dim_equipment` | Hierarki **Alat**: `equipment_type` > `model` > `equipment_code` |",
       "| `dim_customer` | Hierarki **Pasar**: `market` > `country` > `customer_name` |",
       "| `dim_destination` | Hierarki: `region` > `country` > `destination_name`; Data category `country` = Country/Region |",
       "| `dim_coal_type` | Urutkan `coal_type` berdasarkan `gcv_gar_spec` (Low > Medium > High) |",
       "| `dim_cost_category` | Urutkan `cost_category` berdasarkan `cost_category_key` |", "",
       "## 4. Aturan emas model", "",
       "- Slicer SELALU memakai kolom dari tabel **dimensi**, bukan dari tabel fakta.",
       "- `dim_date` adalah satu-satunya sumbu waktu; fakta bulanan (biaya, target, exposure, kinerja karyawan) memakai tanggal 1 setiap bulan, sehingga visual tren harus pada level **bulan**.",
       "- Target hanya per **area-bulan**; measure target otomatis BLANK jika pit/shift/pelanggan difilter (guard `ISFILTERED`).",
       "- `employee_key = 0` (Kontraktor) sengaja ada di `dim_employee` agar insiden kontraktor tidak hilang.",
       "- Nilai uang seluruhnya **USD**.", ""]
(OUT / "model_setup.md").write_text("\n".join(ms), encoding="utf-8")

# ------------------------------------------------------------------ laporan validasi
rep = ["# Laporan Validasi Tahap 5 - Model & DAX", "",
       "## A. Lint statis DAX", "",
       f"- Jumlah measure: **{len(MEAS)}**, nama unik: **{len(set(MEAS))}**, kategori: **{len(L.CATEGORIES)}**",
       "- Pemeriksaan: kurung seimbang, setiap `[Measure]` terdefinisi, setiap `tabel[kolom]` ada pada skema `dwh`, setiap fungsi dikenal, tanpa dependensi melingkar",
       f"- Hasil: **{'LULUS (0 temuan)' if not lint else str(len(lint)) + ' TEMUAN'}**"]
rep += [f"  - {x}" for x in lint]
rep += ["", f"- Level dependensi: " + ", ".join(f"L{lv}={sum(1 for x in LEVEL.values() if x == lv)}" for lv in sorted(set(LEVEL.values()))), "",
        "## B. Uji identitas antar-measure (dihitung dari database)", "", "| Status | Uji |", "|---|---|"]
rep += [f"| {'PASS' if ok else 'FAIL'} | {t} |" for t, ok in ident]
nok = sum(ok for _, ok in ident)
rep += ["", f"**Hasil: {nok}/{len(ident)} lulus.**", "",
        "## C. Catatan",
        "- DAX tidak dapat dieksekusi di lingkungan ini (butuh engine Power BI). Karena itu validasi dilakukan dengan (1) lint statis dan (2) nilai referensi dari SQL independen. "
        "Setelah model dibuat, bandingkan nilai card Power BI dengan kolom *Contoh hasil* di `dax_measures.md` (konteks tertulis).", ""]
(ROOT / "docs" / "dax_validation_report_tahap5.md").write_text("\n".join(rep), encoding="utf-8")
print(f"measure={len(MEAS)} lint={len(lint)} identitas={nok}/{len(ident)} level={sorted(set(LEVEL.values()))}")
for x in lint:
    print("LINT:", x)
for t, ok in ident:
    if not ok:
        print("GAGAL:", t)
sys.exit(1 if (lint or nok != len(ident)) else 0)
