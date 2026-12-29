# Coal Mining BI - image pipeline (generate, validate, ETL, dokumen)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MPLCONFIGDIR=/tmp/mpl \
    APP_DIR=/app

# psql/pg_isready (tunggu DB & ensure schema), graphviz (regenerasi ERD), font untuk grafik, tini (sinyal)
RUN apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client graphviz fonts-dejavu-core tini \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# Image berdiri sendiri; pada docker-compose folder proyek di-mount ke /app sehingga kode & hasil ada di komputer Anda
COPY . .
RUN chmod +x docker/entrypoint.sh

WORKDIR /app/python
ENTRYPOINT ["/usr/bin/tini", "--", "/app/docker/entrypoint.sh"]
CMD ["auto"]
