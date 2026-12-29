# Laporan Validasi Tahap 5 - Model & DAX

## A. Lint statis DAX

- Jumlah measure: **127**, nama unik: **127**, kategori: **17**
- Pemeriksaan: kurung seimbang, setiap `[Measure]` terdefinisi, setiap `tabel[kolom]` ada pada skema `dwh`, setiap fungsi dikenal, tanpa dependensi melingkar
- Hasil: **LULUS (0 temuan)**

- Level dependensi: L0=46, L1=59, L2=17, L3=4, L4=1

## B. Uji identitas antar-measure (dihitung dari database)

| Status | Uji |
|---|---|
| PASS | Gross Profit = Revenue - Total Cost |
| PASS | Volume Effect + Price Effect = Revenue Variance |
| PASS | Effective Utilization = PA x UA |
| PASS | Net Stock Movement = Closing - Opening (neraca stok) |
| PASS | Hauling Volume = Total Coal Production |
| PASS | Fuel Cost (kategori) = Equipment Fuel Spend |
| PASS | Maintenance Cost (kategori) = Maintenance WO Cost |
| PASS | Labor Cost (kategori) = Employee Labor Cost |
| PASS | Stripping Ratio = Overburden / Coal |
| PASS | Production Achievement = Aktual / Target |
| PASS | Break-even ASP + Profit per Ton = ASP |
| PASS | Cumulative Production akhir tahun = Total Production |
| PASS | Kewajaran: LTIFR 2025 antara 0 dan 1,5 |
| PASS | Kewajaran: Off-Spec % antara 0 dan 100% |

**Hasil: 14/14 lulus.**

## C. Catatan
- DAX tidak dapat dieksekusi di lingkungan ini (butuh engine Power BI). Karena itu validasi dilakukan dengan (1) lint statis dan (2) nilai referensi dari SQL independen. Setelah model dibuat, bandingkan nilai card Power BI dengan kolom *Contoh hasil* di `dax_measures.md` (konteks tertulis).
