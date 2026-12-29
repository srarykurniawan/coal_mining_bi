# End-to-End Coal Mining BI (PostgreSQL + Python + Power BI)

Proyek BI lengkap dengan data sintetis tambang batubara Indonesia (2023-01 s/d 2026-11, USD): dari generator data, database, ETL, model dan 127 measure DAX, spesifikasi 5 halaman dashboard, sampai insight dan rekomendasi manajemen.

**Mulai dari sini:** `docs/implementation_guide.md` (urutan, struktur folder, pemeriksaan deliverable, batasan).

| Butuh apa | Buka |
|---|---|
| Insight & rekomendasi untuk manajemen | `docs/business_insights.md` |
| Membangun dashboard di Power BI | `docs/dashboard_design.md`, `powerbi/` |
| Memahami data | `docs/data_dictionary.md`, `docs/erd.png`, `docs/architecture.md` |
| Menjalankan pipeline | `docs/docker_guide.md` (Docker) atau `docs/implementation_guide.md` bagian 0-2 |

## Jalankan dengan Docker (disarankan)
```bash
cp .env.example .env     # lalu ganti password
docker compose up -d --build   # db + pipeline otomatis (make up)
docker compose logs -f etl     # pantau (make logs)
```
Panduan lengkap, variabel `.env`, koneksi Power BI, dan pemecahan masalah: `docs/docker_guide.md`.

## Jalankan tanpa Docker
```bash
pip install -r requirements.txt
cd python && python generate_data.py && python validate.py     # data (169 uji)
cd ../sql && psql -d coal_mining_bi -f 00_run_all.sql          # skema
cd ../python && python run_etl.py --mode full                  # ETL + validasi
```
Status validasi: data 169/169, ETL 18 uji SQL + 26 uji jumlah baris, DAX lint 0 temuan + 14/14 identitas. `.pbix` belum dibuat (butuh Power BI Desktop); lihat batasan di panduan.
