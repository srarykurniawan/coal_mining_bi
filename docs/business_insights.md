# Business Insights & Rekomendasi Manajemen - Coal Mining BI

> **Catatan penting.** Dataset ini **sintetis**: pola dan angka di bawah adalah hasil simulasi, bukan kondisi perusahaan nyata. Tujuan dokumen ini mendemonstrasikan cara membaca dashboard menjadi keputusan. Seluruh angka dihitung langsung dari database (`sql/06_analysis_queries.sql`).
> **Periode.** Data sampai **30 Nov 2026**. Perbandingan antartahun memakai periode setara **Jan-Nov** (ditandai *YTD*); rasio per ton aman dibandingkan antara tahun penuh dan YTD. Biaya per pit adalah **estimasi alokasi** (biaya tercatat per area-kategori, bukan per pit).

## Ringkasan eksekutif (5 temuan)

1. **Produksi stabil, tetapi uang ditentukan harga.** Produksi YTD naik +2.9% (2023 -> 2026), namun revenue YTD 2025 turun 12.3% dibanding 2023: efek harga **-129 juta USD** vs efek volume **+25 juta USD**. Gross margin menyempit dari **45.3%** ke **35.0%** (2025), pulih ke **37.1%** (2026 YTD) karena harga naik.
2. **Biaya per ton naik pelan tapi pasti, didorong labor dan maintenance - bukan BBM.** Biaya per ton 38.94 -> 40.95 USD (+5.2%). Tanpa royalti (yang ikut harga), kenaikannya +7.7%. Labor +23.3%/ton, Maintenance +19.4%/ton.
3. **Satu pit diperkirakan merugi.** **Pit Foxtrot** (stripping ratio 11.4, batubara Low CV) diestimasi **-3.3 USD/ton** pada harga 2025; harga impas ≈ **47.7 USD/ton** vs realisasi 44.0.
4. **Hujan memberi ayunan produksi musiman yang besar dan tak terkendali:** produksi harian musim basah 34.1 kt vs kering 38.1 kt (-10.5%), standby alat 28.7% vs 21.4%.
5. **Keselamatan membaik, tetapi ada tanda pelaporan kontraktor yang perlu diaudit.** LTIFR 0.82 (2023) -> 0.32 (2025), 2026 YTD 0.44; kontraktor = 69% jam kerja tetapi hanya 46% insiden.

---

## Halaman 1 - Executive Summary

**Apakah produksi batubara mencapai target?** Secara tahunan ya, secara bulanan tidak merata.

| Tahun | Produksi (Mt) | Target (Mt) | Achievement | Stripping ratio |
|---|--:|--:|--:|--:|
| 2023 | 12.95 | 12.95 | 100.0% | 6.66 |
| 2024 | 13.09 | 13.24 | 98.9% | 6.60 |
| 2025 | 13.23 | 13.35 | 99.1% | 6.51 |
| 2026 | 12.28 | 12.11 | 101.4% | 6.39 |

Namun pada level **area-bulan**, **48%** kombinasi berada di bawah target (terendah 88.2% dari target). Pada musim basah (Des-Mar) **80%** area-bulan gagal target vs **35%** di musim kering. *Implikasi:* target bulanan tidak mengantisipasi musim; target yang diberi faktor musim akan lebih adil dan memberi sinyal dini yang lebih jujur.

**Apakah kenaikan produksi sejalan dengan revenue?** **Tidak.**

![](charts/01_volume_vs_asp.png)

| Jan-Nov | Volume jual (Mt) | ASP (USD/ton) | Revenue (juta USD) | Biaya (juta USD) | Gross margin |
|---|--:|--:|--:|--:|--:|
| 2023 | 11.90 | 71.26 | 848 | 464 | 45.3% |
| 2024 | 11.98 | 65.11 | 780 | 471 | 39.6% |
| 2025 | 12.24 | 60.73 | 744 | 483 | 35.0% |
| 2026 | 12.28 | 65.10 | 799 | 503 | 37.1% |

Dekomposisi perubahan revenue: 2023 -> 2025: total **-104** juta USD = volume **+25** + harga **-129**. 2025 -> 2026: total **+56** = volume **+2** + harga **+54**. *Revenue sepenuhnya digerakkan harga; menambah ton tidak menyelamatkan margin ketika harga turun.* Break-even ASP 2025 sekitar **39.5 USD/ton** (biaya total / volume) vs ASP 60.7: bantalan harga ±35%. Sensitivitas: setiap **-5 USD/ton** ASP = **-61** juta USD revenue (≈ -56 juta setelah royalti).

## Halaman 2 - Mining & Production

**Area/pit mana yang paling produktif?**

| Pit | Area | Jenis | Produksi 2025 (Mt) | Produktivitas (ton/jam) | SR aktual | SR rencana | Jarak angkut (km) |
|---|---|---|--:|--:|--:|--:|--:|
| Pit Alpha | Area Utara | Medium CV | 2.64 | 38.8 | 5.37 | 5.49 | 4.5 |
| Pit Delta | Area Tengah | Low CV | 2.34 | 37.8 | 5.31 | 5.14 | 3.5 |
| Pit Hotel | Area Selatan | Medium CV | 1.20 | 33.1 | 6.26 | 6.05 | 4.0 |
| Pit Bravo | Area Utara | Medium CV | 1.96 | 31.6 | 4.62 | 4.69 | 6.0 |
| Pit Echo | Area Tengah | Medium CV | 1.59 | 28.5 | 5.94 | 6.07 | 5.5 |
| Pit Golf | Area Selatan | High CV | 1.16 | 24.1 | 7.33 | 7.28 | 7.0 |
| Pit Charlie | Area Utara | High CV | 1.34 | 21.9 | 10.06 | 9.75 | 8.5 |
| Pit Foxtrot | Area Tengah | Low CV | 1.01 | 20.5 | 11.44 | 11.94 | 9.0 |

- Produktivitas tertinggi: **Pit Alpha** (38.8 ton/jam); terendah **Pit Foxtrot** (20.5 ton/jam, SR 11.4, jarak angkut 9 km). Selisih 1.9x.
- Area: **Area Utara** 5.94 Mt (31.1 ton/jam); **Area Tengah** 4.94 Mt (29.6 ton/jam); **Area Selatan** 2.36 Mt (28.0 ton/jam).
- Stripping ratio aktual berada dekat rencana pada semua pit (selisih terbesar 0.50): perencanaan pengupasan akurat; masalahnya struktural (pit berstripping tinggi), bukan eksekusi.

**Estimasi ekonomi per pit (2025)** - laba/ton = ASP jenis batubara x (1 - royalti 9%) - biaya non-pengupasan 22.1 USD/ton - SR x biaya pengupasan 1.86 USD/BCM:

![](charts/03_pit_profit_per_ton.png)

| Pit | ASP jenis (USD/t) | Laba est. (USD/t) | Harga impas (USD/t) | Laba est. tahunan (juta USD) |
|---|--:|--:|--:|--:|
| Pit Foxtrot | 44.0 | -3.3 | 47.7 | -3.4 |
| Pit Delta | 44.0 | +8.1 | 35.1 | +18.9 |
| Pit Hotel | 61.1 | +21.8 | 37.1 | +26.2 |
| Pit Echo | 61.1 | +22.4 | 36.4 | +35.7 |
| Pit Alpha | 61.1 | +23.5 | 35.3 | +62.0 |
| Pit Bravo | 61.1 | +24.9 | 33.7 | +48.8 |
| Pit Charlie | 83.1 | +34.8 | 44.9 | +46.6 |
| Pit Golf | 83.1 | +39.8 | 39.3 | +46.2 |

*Insight:* stripping ratio tinggi pada batubara bernilai rendah (**Pit Foxtrot**) adalah kombinasi paling berbahaya; pit Low CV lain (**Pit Delta**, SR 5.3) masih menguntungkan karena SR rendah. Pit High CV tetap kuat walau SR tinggi karena harga.

## Halaman 3 - Sales & Commercial

- **Kontribusi pelanggan 2025:** top 3 = **37.1%** revenue; pelanggan terbesar **Huadong Power Fuel Co.** 14.6%. Negara: **China 33.3%** dari revenue. Konsentrasi moderat; risiko terbesar adalah *pasar* (satu negara), bukan satu pelanggan.
- **DMO:** 21.0% volume dijual domestik dengan harga dibatasi, diskon **17-18%** terhadap ekspor untuk jenis yang sama. Biaya peluang kewajiban DMO 2025 ≈ **30.3 juta USD** (kewajiban regulasi, bukan keputusan komersial; tetapi harus masuk perhitungan margin dan perencanaan alokasi jenis batubara).
- **Mix jenis batubara:** ASP 2025 High CV 83.1, Medium 61.1, Low 44.0 USD/ton. Harga 2023 -> 2025: High CV 99.3 -> 83.1 (-16.3%), Medium 70.5 -> 61.1 (-13.3%), Low 48.5 -> 44.0 (-9.3%): kelas kalori tertinggi paling terpukul.

## Halaman 4 - Operational Cost & Financial

**Berapa biaya per ton dan apa pendorong kenaikannya?**

![](charts/02_cost_per_ton_change.png)

| USD/ton | 2023 | 2024 | 2025 | 2026 (YTD) | Perubahan 2023->2026 |
|---|--:|--:|--:|--:|--:|
| Labor | 1.96 | 2.11 | 2.26 | 2.42 | +23.3% |
| Maintenance | 1.36 | 1.45 | 1.51 | 1.63 | +19.4% |
| Hauling & Logistics | 10.76 | 10.95 | 11.39 | 11.68 | +8.6% |
| General & Overhead | 4.50 | 4.60 | 4.67 | 4.75 | +5.5% |
| Explosive & Drilling | 1.89 | 1.93 | 1.96 | 1.98 | +4.7% |
| Overburden Removal | 9.79 | 9.99 | 10.15 | 10.25 | +4.7% |
| Fuel | 2.33 | 2.31 | 2.27 | 2.39 | +2.7% |
| Royalty & Levy | 6.34 | 5.75 | 5.49 | 5.86 | -7.6% |
| **Total** | **38.94** | **39.08** | **39.70** | **40.95** | **+5.2%** |

- **Labor** naik +23.3%/ton: rata-rata headcount 1020 -> 1182 (+15.9%) di saat produksi hanya +2.9% (ditambah inflasi gaji 3%/tahun). **Maintenance** +19.4%/ton sejalan dengan penuaan armada (lihat Halaman 5).
- **BBM bukan masalah per ton** (+2.7%), tetapi **kategori dengan overrun terbesar terhadap budget**: Fuel +3.6% (2025) dan +2.6% (2026), diikuti Overburden Removal +1.9% / +1.0%. Kategori lain dalam ±2,5%: **disiplin budget baik**; asumsi harga BBM yang perlu dikoreksi.
- **Struktur biaya:** Hauling & Logistics (29%) dan Overburden Removal (26%) adalah dua pos terbesar (2025); BBM hanya 5.7%.
- **Royalti turun otomatis** saat harga turun (6.34 -> 5.49 USD/ton): meredam sekitar 0.85 USD/ton dari penurunan harga; biaya *non-royalti* naik +7.7% - itulah inflasi biaya yang sesungguhnya.

## Halaman 5 - Equipment, Inventory & HSE

**Bagaimana efektivitas alat berat?**

![](charts/05_hse_umur_alat.png)

| Tipe | PA 2025 | UA 2025 | Biaya maintenance (USD/jam operasi) | MTBF (jam) |
|---|--:|--:|--:|--:|
| Excavator | 89.4% | 77.6% | 65.20 | 31.8 |
| Dump Truck | 90.8% | 77.7% | 29.02 | 37.9 |
| Dozer | 92.2% | 62.0% | 23.93 | 36.5 |
| Grader | 94.3% | 42.6% | 15.17 | 37.5 |

- **PA turun perlahan** 91.6% (2023) -> 90.5% (2026), UA datar (72.3% -> 72.8%): armada menua. Dump truck umur 12-13 tahun PA 88.9% vs 93.0% pada truk berumur 2 tahun.
- **Excavator** paling bermasalah: PA terendah (89.4%), MTBF terpendek (31.8 jam), biaya maintenance per jam **2.2x** dump truck. Lima excavator terburuk: **EX-018** (PC1250-8, 2012, PA 86.1%), **EX-015** (PC1250-8, 2012, PA 87.0%), **EX-001** (PC2000-8, 2014, PA 87.1%), **EX-008** (PC1250-8, 2013, PA 87.1%), **EX-003** (PC2000-8, 2012, PA 87.6%).
- **Nilai peningkatan:** setiap **+1 poin persen** utilisasi dump truck ≈ **170 kt/tahun** produksi (≈ 10.3 juta USD revenue). UA grader (42.6%) dan dozer (62.0%) rendah wajar (alat penunjang), tidak perlu dikejar.

![](charts/04_musim.png)

**Apakah inventory stockpile optimal?** Utilisasi stok total rata-rata **32.0%** dari kapasitas (rentang tahunan 31.1-32.8%), ±9-10 hari persediaan: sehat dan stabil. Namun puncak per stockpile jauh lebih tinggi: **ROM Stockpile Selatan** maks 61% (rata-rata 27%); **ROM Stockpile Tengah** maks 69% (rata-rata 33%); **ROM Stockpile Utara** maks 77% (rata-rata 35%). Hari dengan utilisasi total > 40%: 30 (2023), 47 (2024), 56 (2025). *Risiko* bukan kekurangan stok, melainkan **penumpukan lokal saat pengapalan tertunda** (risiko swabakar & overflow).

**Bagaimana tren keselamatan kerja?**

| Tahun | LTI | LTIFR | Target | Near miss | Hari hilang |
|---|--:|--:|--:|--:|--:|
| 2023 | 7 | 0.82 | 0,50 | 340 | 81 |
| 2024 | 6 | 0.67 | 0,50 | 340 | 62 |
| 2025 | 3 | 0.32 | 0,50 | 305 | 44 |
| 2026 (Jan-Nov) | 4 | 0.44 | 0,50 | 279 | 35 |

- LTIFR **membaik -61%** (2023 -> 2025) dan 2026 YTD (0.44) di bawah target 0,50. Tetapi 2026 sedikit di atas 2025: jangan berpuas diri. **LTI terakhir 2026-11-13** (17 hari sebelum akhir periode).
- Rasio near miss : LTI **membaik**: 49:1 (2023) -> 102:1 (2025) (basis LTI kecil: satu kejadian saja mengubah rasio banyak). Namun jumlah near miss absolut menurun (340 -> 305); bisa berarti kondisi lebih aman **atau** budaya pelaporan melemah, perlu dipastikan.
- **Kontraktor:** menyumbang 69% jam kerja tetapi hanya 46% insiden. Hipotesis: *under-reporting* atau paparan berisiko lebih rendah. Perlu audit sebelum disimpulkan.
- **Kualitas batubara:** off-spec **11.9%** pada Low CV (penyebab utama moisture: 10.1%), Medium 6.4%, High 3.5%.

---

## Rekomendasi keputusan (berurutan berdasarkan dampak)

| # | Keputusan | Dasar data | Estimasi dampak | Owner |
|--:|---|---|---|---|
| 1 | **Lindungi margin dari risiko harga**: kontrak/lindung nilai sebagian volume, perluas porsi High CV bila cadangan memungkinkan | Revenue ditentukan harga; -5 USD/ton = -56 juta USD (setelah royalti) | Mengamankan ±7% revenue per -5 USD | Commercial / CFO |
| 2 | **Tinjau rencana tambang Pit Foxtrot** (tunda pengupasan, ubah urutan penambangan, atau blending untuk menaikkan nilai jual) sampai harga Low CV > 48 USD/ton | Laba est. -3.3 USD/ton, SR 11.4, jarak 9 km | -3.4 juta USD/tahun menjadi ≥ 0; membebaskan alat untuk Pit Alpha/Bravo (produktivitas 39/32 ton/jam) | Mine Planning |
| 3 | **Kendalikan biaya per ton non-royalti**: bekukan penambahan headcount, tinjau lembur & kontrak maintenance | Labor +23%/ton, Maintenance +19%/ton | Menahan 1% biaya total = ±4.8 juta USD/tahun | COO / HR |
| 4 | **Program peremajaan/overhaul excavator** (prioritas EX-018, EX-015, EX-001) dan truk > 10 tahun | PA excavator 89.4%, biaya per jam 2.2x truk, PA turun tiap tahun | +1 pp UA truk ≈ 170 kt/th; menahan penurunan PA | Maintenance |
| 5 | **Target produksi berfaktor musim + rencana hujan** (dewatering, perkerasan jalan hauling, penjadwalan PM di musim basah) | -10.5% produksi harian; kekurangan ±480 kt/musim basah (≈ 29 juta USD) | Pulihkan 25% = ±120 kt (±7.3 juta USD) | Operations |
| 6 | **Koreksi asumsi harga BBM pada budget** (overrun terbesar dan konsisten dua tahun) | Fuel +3.6% / +2.6% vs budget | Perbaikan akurasi budget; bukan penghematan | Finance |
| 7 | **Audit pelaporan insiden kontraktor** dan jaga rasio near miss | 69% jam vs 46% insiden; near miss turun 10% | Deteksi risiko tersembunyi; jaga LTIFR < 0,5 | HSE |
| 8 | **Batas operasi stockpile** (alarm 60% per stockpile) dan penjadwalan kapal saat musim basah | Puncak 77% pada ROM Stockpile Utara | Cegah overflow/swabakar | Logistics |
| 9 | **Kurangi moisture Low CV** (drainase stockpile, blending dengan Medium CV) | Off-spec 11.9% (moisture) | Kurangi risiko klaim/penalti | Quality |

## Batasan analisis

- Data sintetis: relasi sebab-akibat dibuat oleh generator (mis. cuaca -> jam operasi -> produksi); tidak ada faktor tersembunyi dunia nyata (mis. harga bahan bakar yang berkorelasi dengan harga batubara).
- Biaya tercatat per area-kategori-bulan; laba per pit adalah **alokasi estimasi** (biaya non-pengupasan dirata-rata per ton, biaya pengupasan mengikuti SR pit).
- Kualitas batubara tidak diatur bergantung musim di generator, sehingga tidak ada kesimpulan musim-kualitas.
- Kenaikan headcount rata-rata (1020 -> 1182) sebagian mencerminkan sebaran tanggal masuk karyawan pada data sintetis; pada data nyata perlu dibedakan antara penambahan karyawan dan inflasi gaji.
- 2026 baru 11 bulan; seluruh perbandingan antartahun memakai Jan-Nov.
