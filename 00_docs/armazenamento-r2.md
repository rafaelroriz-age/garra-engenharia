---
title: Armazenamento de arquivos (Cloudflare R2)
type: knowledge
status: ativo
owner: Garra Engenharia
related:
  - 00_docs/configuracao.md
  - 00_docs/projeto/decisoes.md
tags: [storage, cloudflare, r2, s3]
last_updated: 2026-12-31
---

# Armazenamento de arquivos: Cloudflare R2

**O armazenamento do sistema é o Cloudflare R2. O MinIO não é mais usado em produção** (DEC-78, que substitui a DEC-02).

Ficam no R2: fotos, assinaturas, documentos técnicos da edificação e os PDF e DOCX emitidos. O PostgreSQL guarda só a chave de cada arquivo.

## Como funciona

- O backend fala com o R2 pela API compatível com S3 (`boto3`), em `04_backend/app/services/storage/s3_client.py`.
- O bucket é privado. O navegador recebe um link assinado, válido por 15 minutos, gerado a cada leitura e nunca gravado no banco.
- Bucket: `relatorios-prediais`.

## Variáveis no Render

Os nomes começam com `MINIO_` por herança. **Os valores são do R2**, e trocar os nomes exigiria mudar o painel junto com o código.

| Variável | Valor |
|---|---|
| `MINIO_ENDPOINT` | `https://<id-da-conta>.r2.cloudflarestorage.com` |
| `MINIO_REGION` | `auto` |
| `MINIO_ROOT_USER` | Access Key ID do token do R2 |
| `MINIO_ROOT_PASSWORD` | Secret Access Key do token do R2 |
| `MINIO_BUCKET_NAME` | `relatorios-prediais` |

`MINIO_HOST`, `MINIO_API_PORT` e `MINIO_USE_SSL` são ignoradas quando `MINIO_ENDPOINT` está preenchida. `MINIO_PUBLIC_ENDPOINT` fica vazia: o endereço do R2 já é público. Chaves só no painel do Render, nunca no repositório.

## Ambiente local e testes

| Ambiente | Armazenamento |
|---|---|
| Produção | Cloudflare R2 |
| CI | `moto_server`, um simulador de S3 |
| Computador local | `moto_server` na porta 9000 ou disco (`STORAGE_PROVEDOR=local`) |

As imagens `minio/minio` e `minio/mc` não podem mais ser baixadas do Docker Hub. O `docker-compose.yml` ainda cita o MinIO; para subir localmente, use o override do CI: `COMPOSE_FILE=docker-compose.yml:docker-compose.ci.yml` (no Windows, separe com `;`). A troca definitiva no compose está na T211 do [BACKLOG.md](../BACKLOG.md).

Nunca use as chaves de produção em testes ou no computador local.

## Conferir no painel (depende de pessoa)

- [ ] Enviar uma foto pela produção e reabrir a tela: a miniatura precisa aparecer.
- [ ] CORS do bucket: liberar `GET` e `HEAD` para a origem do site no GitHub Pages. Sem isso, "Anotar foto" não consegue abrir a imagem.
- [ ] Token do R2 restrito a este bucket, com leitura e escrita de objetos.
- [ ] Cópia de segurança do bucket: definir destino e frequência (RNF-08). O script `05_infra/backup/backup-db.sh` não copia o R2.
