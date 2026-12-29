# Panduan Docker - Coal Mining BI

Menjalankan seluruh pipeline (PostgreSQL + generate data + ETL + validasi) dengan **satu perintah**, tanpa memasang PostgreSQL atau Python di komputer.

```mermaid
flowchart LR
  subgraph Host["Komputer Anda"]
    PBI["Power BI Desktop<br/>psql / DBeaver"]
    F[("folder proyek<br/>data/ docs/ powerbi/")]
  end
  subgraph Docker["docker compose"]
    DB[("db<br/>postgres:16<br/>volume pgdata")]
    ETL["etl<br/>generate -> validate -> ETL"]
    PGA["pgadmin<br/>(opsional)"]
  end
  PBI -- "localhost:5432" --> DB
  ETL -- "host: db" --> DB
  ETL <-- "mount ./ -> /app" --> F
  PGA --> DB
```

## 1. Prasyarat

| Kebutuhan | Keterangan |
|---|---|
| Docker Engine / Docker Desktop | versi 24+ dengan **Compose v2** (`docker compose version`) |
| `make` (opsional) | Linux/macOS bawaan; Windows: gunakan perintah `docker compose ...` langsung (lihat tabel bagian 4) |
| RAM / disk | ±2 GB RAM, ±1 GB disk (image, data CSV ±36 MB, volume database) |

## 2. Mulai cepat

```bash
cp .env.example .env        # atau: make env
#  -> buka .env, GANTI POSTGRES_PASSWORD (dan PGADMIN_DEFAULT_PASSWORD bila memakai pgAdmin)
docker compose up -d --build   # atau: make up
docker compose logs -f etl     # atau: make logs  (pantau pipeline)
```

Yang terjadi, berurutan:
1. **`db`** menyala; saat volume masih kosong, PostgreSQL menjalankan `sql/01..04` otomatis (skema `staging`, `dwh`, `etl` + indeks) dan healthcheck menunggu siap.
2. **`etl`** menunggu `db` sehat, lalu (jika `AUTO_RUN=once` dan warehouse masih kosong) menjalankan: generate data sintetis -> validasi 169 uji -> ETL Full Load -> validasi 18 uji SQL + 26 uji jumlah baris sebelum COMMIT. Selesai dalam ±1-2 menit (di luar waktu build pertama).
3. Kontainer `etl` berhenti dengan kode 0 (normal). Database tetap berjalan di `localhost:5432`.

Cek hasil: `make psql` lalu `SELECT count(*) FROM dwh.fact_sales;` -> **1989**.

## 3. Variabel `.env`

| Variabel | Default | Fungsi |
|---|---|---|
| `COMPOSE_PROJECT_NAME` | `coal_mining_bi` | Awalan nama kontainer/volume |
| `TZ` | `Asia/Jakarta` | Zona waktu kontainer |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | `coal_admin` / *(ganti!)* / `coal_mining_bi` | Kredensial & nama database. **Hanya dipakai saat volume pertama kali dibuat** |
| `POSTGRES_PORT` | `5432` | Port di **host**. Ubah bila bentrok (mis. `5433`) |
| `POSTGRES_BIND` | `127.0.0.1` | `127.0.0.1` = hanya komputer ini; `0.0.0.0` = dapat diakses jaringan |
| `PGHOST` | `localhost` | Dipakai bila menjalankan Python/psql **di luar** Docker. Di dalam compose otomatis `db` |
| `AUTO_RUN` | `once` | `once` jalankan jika warehouse kosong; `always` setiap `up`; `none` manual |
| `ETL_MODE` | `full` | `full` atau `incremental` |
| `ETL_CUTOFF` | *(kosong)* | `YYYYMMDD`: batasi data fakta untuk simulasi data bertahap, mis. `20261031` |
| `FORCE_REGEN` | `0` | `1` = buat ulang data sintetis walau CSV sudah ada |
| `PGADMIN_PORT` / `PGADMIN_DEFAULT_EMAIL` / `PGADMIN_DEFAULT_PASSWORD` | `5050` / `admin@example.com` / *(ganti!)* | Hanya untuk pgAdmin |
| `HOST_UID` / `HOST_GID` | `1000` / `1000` | Pemilik file hasil pipeline (Linux/macOS: isi dari `id -u` / `id -g`) |

Python yang dijalankan **di luar** Docker juga membaca `.env` otomatis (`config.py`), jadi `python run_etl.py` akan terhubung ke database di kontainer tanpa pengaturan tambahan.

## 4. Perintah

| `make` | Setara | Fungsi |
|---|---|---|
| `make up` | `docker compose up -d --build` | Database + pipeline otomatis |
| `make pipeline` | `docker compose run --rm etl all` | Jalankan pipeline manual |
| `make generate` | `docker compose run --rm -e FORCE_REGEN=1 etl generate` | Buat ulang data + validasi 169 uji |
| `make etl-full` | `docker compose run --rm etl etl full` | Full Load |
| `make etl-incr` | `docker compose run --rm etl etl incremental` | Incremental Load |
| `make docs` | `docker compose run --rm etl docs` | Regenerasi kamus data, ERD, DAX, insight, mockup |
| `make psql` | `docker compose exec db psql -U ... -d ...` | Konsol SQL |
| `make pgadmin` | `docker compose --profile tools up -d pgadmin` | pgAdmin di http://localhost:5050 (server sudah terdaftar) |
| `make logs` / `make ps` | `docker compose logs -f etl` / `ps` | Pantau |
| `make down` | `docker compose --profile tools down` | Hentikan (**data tetap**) |
| `make reset` | `docker compose --profile tools down -v` | **Hapus** kontainer + data database |
| `make config` / `make lint` | `docker compose config -q` / `shellcheck` | Validasi konfigurasi |

## 5. Menghubungkan Power BI Desktop

Gunakan parameter yang sama dengan `powerbi/power_query_m.md`:

| Parameter | Nilai |
|---|---|
| `ServerName` | `localhost:5432` (atau sesuai `POSTGRES_PORT`) |
| `DatabaseName` | `coal_mining_bi` |
| Kredensial | tipe *Database*: `POSTGRES_USER` / `POSTGRES_PASSWORD` dari `.env` |

Power BI di komputer lain: set `POSTGRES_BIND=0.0.0.0`, buka port di firewall, gunakan password kuat, lalu `ServerName=<IP-host>:5432`.

## 6. Data baru dan simulasi

```bash
# Simulasi data bertahap: muat sampai 31 Okt 2026 lalu tambah sisanya
ETL_CUTOFF=20261031 docker compose run --rm -e ETL_CUTOFF=20261031 etl etl full
docker compose run --rm etl etl incremental        # hanya data baru; aman dijalankan ulang
```

## 7. Data, backup, dan reset

- Data database ada di volume `pgdata` (bertahan saat `down`/restart). `make reset` menghapusnya.
- Backup: `docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > backup.dump`
- Restore: `docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' < backup.dump`
- Data CSV mentah ada di `data/raw/` (komputer Anda), dapat dibuat ulang kapan saja dan identik (seed tetap).

## 8. Keamanan

- **Ganti semua password** di `.env`. File `.env` ada di `.gitignore` dan `.dockerignore`; jangan di-commit.
- Port database dan pgAdmin terikat ke `127.0.0.1` secara default. Ubah `POSTGRES_BIND` hanya bila perlu, dan batasi dengan firewall.
- Kontainer `etl` berjalan sebagai pengguna non-root (`HOST_UID:HOST_GID`).
- Hindari tanda `$` pada password (Compose menafsirkannya sebagai variabel).
- Ini konfigurasi pengembangan/analitik. Untuk produksi: gunakan secret manager, TLS, backup terjadwal, dan pgAdmin dimatikan.

## 9. Pemecahan masalah

| Gejala | Penyebab & solusi |
|---|---|
| `required variable POSTGRES_PASSWORD is missing` | `.env` belum dibuat: `cp .env.example .env` |
| `port is already allocated` | Port 5432 dipakai PostgreSQL lain: set `POSTGRES_PORT=5433` |
| Ganti password di `.env` tetapi login lama masih berlaku | Kredensial hanya dipakai saat volume pertama dibuat: `make reset` lalu `make up` |
| `permission denied` pada `data/` atau `docs/` (Linux) | Isi `HOST_UID`/`HOST_GID` sesuai `id -u`/`id -g` |
| `exec ... bad interpreter` / `^M` pada `entrypoint.sh` (Windows) | Line ending CRLF. `.gitattributes` memaksa LF; jalankan `git add --renormalize .` atau simpan ulang file sebagai LF |
| `etl` berhenti dengan "database belum siap" | `docker compose logs db`; naikkan `DB_WAIT_SECONDS` |
| Skema tidak ada walau database baru | Tidak masalah: pipeline membuat skema otomatis bila belum ada (`ensure_schema`) |
| Ingin mengulang dari nol | `make reset && make up` (tambah `FORCE_REGEN=1` untuk data baru) |

## 10. CI (GitHub Actions)

`.github/workflows/ci.yml` menjalankan di setiap push: shellcheck + `docker compose config`, generate + 169 uji data, pembuatan skema, ETL full + incremental (validasi pra-COMMIT), serta lint DAX dan 14 uji identitas.

## 11. Status pengujian (jujur)

| Diuji di lingkungan pengembangan | Hasil |
|---|---|
| `docker compose config` (sintaks, interpolasi, pesan error bila `.env` hilang) | Lulus |
| `shellcheck docker/entrypoint.sh` | Bersih |
| Logika entrypoint terhadap PostgreSQL 16: DB kosong -> skema otomatis -> ETL; jalankan ulang (dilewati); `AUTO_RUN=none/bogus`; incremental idempoten; `psql`; perintah tak dikenal (exit 127); timeout DB (exit 1); `generate` (data identik) ; `docs` | Lulus |
| Pemuatan `.env` dan fallback `POSTGRES_*` di Python | Lulus |
| Skrip `sql/01..04` dijalankan satu per satu berurutan seperti `docker-entrypoint-initdb.d` | Lulus (26 tabel dwh) |
| YAML CI dan `servers.json` | Valid |
| **`docker build` dan `docker compose up` sungguhan** | **Belum diuji**: registry Docker Hub tidak dapat dijangkau dari lingkungan pengembangan. Uji pertama di komputer Anda: `make config && make up && make logs` |
