# 03_frontend/Dockerfile
# Imagem de DESENVOLVIMENTO do frontend Next.js (BL-03), usada pelo docker-compose e pelo job
# e2e do CI; o job docker-build-scan passa o Trivy (HIGH/CRITICAL) nela.
#
# T114 (00_docs/backlog-auto/golive-ci-e2e-trivy.md):
# - node:24-alpine: o node:20 chegou ao fim de vida em abr/2026 e a imagem parou de receber
#   correções (OpenSSL, musl, zlib e o npm embutido acusavam HIGH/CRITICAL no Trivy);
# - `apk upgrade` aplica as correções do Alpine publicadas depois da imagem base;
# - npm fixado em 12.2.3: o npm que vem com o Node 24 ainda traz dependências vulneráveis;
# - `npm ci` instala exatamente o package-lock.json (o que foi escaneado e testado).
FROM node:24-alpine

RUN apk upgrade --no-cache \
    && npm install -g npm@12.2.3 \
    && npm cache clean --force

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev"]
