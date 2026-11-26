# HarfBuzz-Subset nas imagens do backend (R-35)

- **Tarefa:** T173 · R-35 · **Papel:** Engenheiro DevOps · **Branch:** `worktree-backlog-T173`, sem push.
- **Data:** 2026-11-26.
- **Base medida:** commit `2091e01` (`main` integrada por fast-forward) mais as duas linhas abaixo, depois commitadas junto com este documento (`build(backend): instala libharfbuzz-subset0 nas imagens (R-35)`).
- **Origem:** [observação 1 da T170](suite-weasyprint-container.md).

## Mudança

Uma linha, `libharfbuzz-subset0 \`, no `apt-get install` de `04_backend/Dockerfile` e de `04_backend/Dockerfile.render`. Nada mais mudou: `requirements.txt` segue com `weasyprint>=69.0`, sem teto; MinIO das imagens e do CI intocado.

## Resultado

| Verificação | Resultado |
|---|---|
| Build das duas imagens | ok, uma de cada vez |
| Biblioteca nas imagens | presente nas duas (`libharfbuzz-subset0 10.2.0-1+deb13u1`); ausente em `garra-t122-backend:latest` |
| 10 arquivos de WeasyPrint na imagem de desenvolvimento nova | **131 passed, 0 failed, 0 skipped** |
| Aviso de HarfBuzz nos 10 logs | 0 ocorrências (na T170 aparecia em 9 arquivos) |
| Imagem do Render: HTML simples com o aviso tratado como erro | gera `%PDF-1.7` (4009 bytes), exit 0 |
| Controle: o mesmo na imagem antiga | falha com o `DeprecationWarning` |

## Imagens

| Tag | ID | Tamanho | Contexto / Dockerfile |
|---|---|---:|---|
| `garra-t173-backend:dev` | `da856e6ce903` | 475 MB | `04_backend` / `Dockerfile` |
| `garra-t173-backend:render` | `9b15b4e7a718` | 478 MB | `04_backend` / `Dockerfile.render` |
| `garra-t122-backend:latest` (antes) | `83d034677e7c` | 465 MB | dev, T122 |
| `garra-backend-render:t121` (antes) | `ba30fc560c26` | 468 MB | Render, T121 |

Os cerca de 10 MB a mais incluem também o que o `apt-get upgrade` e o `pip install` trouxeram no rebuild; não foi isolado o peso só da biblioteca.

## Passada de testes (imagem `garra-t173-backend:dev`)

| Arquivo (`04_backend/tests/`) | Passed | pytest (s) | `docker run` (s) | Memória livre antes (MB) |
|---|---:|---:|---:|---:|
| `test_legenda_relatorio_ltip_rfip.py` | 11 | 8,0 | 15,9 | 1435 |
| `test_legenda_relatorio_vistorias.py` | 10 | 7,7 | 13,8 | 1988 |
| `test_ltip_pipeline.py` | 15 | 7,3 | 13,4 | 1850 |
| `test_pipelines_url_fetcher.py` | 20 | 5,9 | 13,0 | 1751 |
| `test_rfip_pipeline.py` | 13 | 8,3 | 14,4 | 1452 |
| `test_rfo_contexto.py` | 7 | 8,3 | 14,8 | 833 |
| `test_vistoria_cautelar_pipeline.py` | 9 | 7,6 | 13,8 | 1257 |
| `test_vistoria_cautelar_templates.py` | 16 | 8,5 | 14,8 | 913 |
| `test_vistoria_residencial_pipeline.py` | 9 | 6,2 | 11,3 | 584 |
| `test_vistoria_residencial_templates.py` | 21 | 10,8 | 15,5 | 826 |
| **Total** | **131** | | | |

- A primeira tentativa rodou só `test_rfo_contexto.py` (7 passed): os outros 9 foram pulados pelo piso de 500 MB livres (379 a 470 MB). A segunda rodou os 9, com espera por memória antes de cada um. A linha do `test_rfo_contexto.py` é da primeira.
- `app.__file__` = `/repo/04_backend/app/__init__.py`; `DEEPSEEK_API_KEY` vazia.
- `alembic upgrade head` exit 0, `d3e7a1c5f9b2 (head)`, 23 tabelas.
- A imagem traz `pytest 9.2.0` e `pytest-asyncio 1.4.1.post1`; nada foi instalado à parte.

## PDF de teste: antes e depois

HTML sintético (12 seções, acentos, negrito, itálico, tabelas, numeração de página; sem imagens), gerado em diretório temporário do job, sem rede.

| Imagem | Bytes | Páginas | Texto extraído (chars / sha256, 16) | Aviso |
|---|---:|---:|---|---|
| `garra-t122-backend:latest` | 31 658 | 6 | 15 305 / `a688a7f37924d1b7` | `DeprecationWarning` HarfBuzz-Subset |
| `garra-t173-backend:dev` | 31 567 | 6 | 15 305 / `a688a7f37924d1b7` | nenhum |
| `garra-t173-backend:render` | 31 567 | 6 | 15 305 / `a688a7f37924d1b7` | nenhum |

- Diferença: −91 bytes (−0,3 %). Mesmas 7 fontes DejaVu, mesmo texto extraído, mesmo Pango (1.56.3-1) e `fonts-dejavu-core` (2.37-8). A versão do `fonttools` também difere entre as imagens, então a diferença de bytes não é atribuída só à biblioteca.
- **Conferência visual não feita:** fica com a HT-09. O teste não usa os templates dos relatórios nem fotos.

## Observação: o rebuild também atualizou pacotes Python

`pip freeze` de `garra-t122-backend:latest` contra `garra-t173-backend:dev` (`weasyprint 70.0` e `pydyf 0.13.0` iguais):

| Pacote | Antes | Depois |
|---|---|---|
| `boto3` / `botocore` | 1.44.11 | 1.44.12 |
| `fonttools` | 4.68.0 | 4.69.1 |
| `httpx` | 0.28.1 | 0.29.0 |

O `httpx` mudou de versão menor numa série 0.x. Os testes do DeepSeek e o restante da suíte **não** rodaram nesta imagem.

## Não rodou

- Suíte completa de `pytest` (só os 10 arquivos): a mudança é só de Dockerfile.
- Trivy nas imagens novas (o CI escaneia as duas, T121).
- Subida do backend a partir das imagens (`uvicorn`, `render-start.sh`).
- `npm run lint` e `npm run build`: frontend não tocado.

## Comandos

```
docker build -t garra-t173-backend:dev    -f 04_backend/Dockerfile        04_backend    # exit 0
docker build -t garra-t173-backend:render -f 04_backend/Dockerfile.render 04_backend    # exit 0

docker run --rm --pull never --network none --entrypoint sh <imagem> -c 'ldconfig -p | grep harfbuzz-subset'
#  dev e render:  libharfbuzz-subset.so.0 (libc6,x86-64) => /lib/x86_64-linux-gnu/libharfbuzz-subset.so.0
#  t122:          nada

docker run -d --rm --pull never --name garra-t173-pg --network garra-net --tmpfs /var/lib/postgresql/data \
  -e POSTGRES_USER=garra_t173 -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=garra_engenharia_test postgres:16-alpine
# <base> = --rm --pull never --network garra-net -e <variáveis> -v <worktree>:/repo:ro -w /repo/04_backend
docker run <base> --entrypoint alembic garra-t173-backend:dev upgrade head
docker run --name garra-t173-test <base> --entrypoint timeout garra-t173-backend:dev -s KILL 600 \
  python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short          # um por vez
docker stop garra-t173-pg

docker run --rm --pull never --network none --entrypoint python garra-t173-backend:render \
  -W "error:HarfBuzz:DeprecationWarning" -c 'import weasyprint; b=weasyprint.HTML(string="<h1>Ola</h1><p>teste</p>").write_pdf(); print(b[:8], len(b))'
#  b'%PDF-1.7' 4009

ruff check . --no-cache     # em 04_backend, ruff do venv do checkout principal: All checks passed!
```

Variáveis dos testes: `POSTGRES_*` do banco descartável, `MINIO_HOST=minio`, `MINIO_API_PORT=9000`, `MINIO_USE_SSL=false`, `MINIO_BUCKET_NAME=garra-t173-weasy`, `LEGENDA_IA_PROVEDOR=fake`, `ENVIRONMENT=test`, `PYTHONDONTWRITEBYTECODE=1`, sem `DEEPSEEK_API_KEY`. Credenciais do MinIO lidas de `05_infra/.env` sem impressão; `JWT_SECRET_KEY` gerada na hora.

**Limpeza:** só `garra-t173-pg` foi parado; os demais containers saíram pelo `--rm`. Nenhum prune; nenhuma imagem ou volume apagado. O bucket `garra-t173-weasy` não chegou a ser criado (só existe `relatorios-prediais`, não usado). As duas imagens `garra-t173-backend` permanecem.

## Para o fechamento de lote

- **R-35:** a causa (biblioteca ausente) está corrigida nos dois Dockerfiles; o aviso sumiu. A falta de teto em `requirements.txt` continua. A imagem em uso no deploy só muda após integrar e reconstruir.
- **HT-09:** conferir visualmente um PDF real gerado pela imagem nova.
- **Decisão proposta:** nenhuma. Não se propõe fixar o WeasyPrint nesta tarefa.
- **Tarefa proposta:** rodar a suíte completa sobre uma imagem reconstruída (por causa do `httpx 0.29.0`) e avaliar fixar versões em `requirements.txt`.
