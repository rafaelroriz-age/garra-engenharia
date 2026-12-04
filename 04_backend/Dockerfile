# 04_backend/Dockerfile
# Imagem de DESENVOLVIMENTO do backend FastAPI (BL-02).
# Build context: ../04_backend (ver 05_infra/docker-compose.yml e DEC-09).
FROM python:3.15-slim

# Bibliotecas de sistema exigidas pelo WeasyPrint para geração de PDF (DEC-01).
# `apt-get upgrade` aplica as correções de segurança do Debian publicadas depois da imagem
# base (T114: o python:3.12-slim de 2026-11-25 ainda trazia libzstd1 com CVE HIGH corrigida
# no debian-security, e o Trivy do CI barrava a imagem).
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libharfbuzz-subset0 \
    libgdk-pixbuf-2.0-0 \
    libcairo2 \
    libffi-dev \
    shared-mime-info \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
