# Coal Mining BI - perintah singkat (Docker). Jalankan `make help`.
COMPOSE ?= docker compose

.DEFAULT_GOAL := help
.PHONY: help env build up down reset logs ps pipeline generate validate etl-full etl-incr docs psql shell pgadmin config lint test

help: ## Tampilkan daftar perintah
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[33m%-12s\033[0m %s\n", $$1, $$2}'

env: ## Buat .env dari .env.example (jika belum ada)
	@test -f .env && echo ".env sudah ada" || (cp .env.example .env && echo ".env dibuat: GANTI password di dalamnya")

build: ## Build image pipeline
	$(COMPOSE) build etl

up: env ## Jalankan database + pipeline otomatis (lihat AUTO_RUN)
	$(COMPOSE) up -d --build
	@echo "Pantau pipeline: make logs"

down: ## Hentikan semua kontainer (data database TETAP ada)
	$(COMPOSE) --profile tools down

reset: ## HAPUS semua kontainer DAN data database (volume)
	$(COMPOSE) --profile tools down -v

logs: ## Ikuti log pipeline
	$(COMPOSE) logs -f --tail=100 etl

ps: ## Status layanan
	$(COMPOSE) --profile tools ps

pipeline: env ## Generate (jika perlu) + ETL + validasi, manual
	$(COMPOSE) run --rm etl all

generate: env ## Buat ulang data sintetis + validasi 169 uji
	$(COMPOSE) run --rm -e FORCE_REGEN=1 etl generate

validate: ## Validasi data mentah (169 uji)
	$(COMPOSE) run --rm etl validate

etl-full: env ## Full Load ke data warehouse
	$(COMPOSE) run --rm etl etl full

etl-incr: env ## Incremental Load (hanya data baru)
	$(COMPOSE) run --rm etl etl incremental

docs: env ## Regenerasi kamus data, ERD, DAX, insight, mockup
	$(COMPOSE) run --rm etl docs

psql: ## Buka psql ke database
	$(COMPOSE) exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

shell: env ## Shell di kontainer pipeline
	$(COMPOSE) run --rm etl shell

pgadmin: env ## Jalankan pgAdmin di http://localhost:5050 (port: PGADMIN_PORT)
	$(COMPOSE) --profile tools up -d pgadmin

config: ## Validasi sintaks docker-compose.yml
	$(COMPOSE) config -q && echo "docker-compose.yml valid"

lint: ## shellcheck untuk skrip shell
	shellcheck docker/entrypoint.sh

test: ## Uji ujung-ke-ujung: pipeline + hitung baris dwh
	$(COMPOSE) run --rm etl all
	$(COMPOSE) exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -Atc "SELECT count(*) FROM dwh.fact_sales"'
