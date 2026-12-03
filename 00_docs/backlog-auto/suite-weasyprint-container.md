# Testes de WeasyPrint em container (R-19)

- **Tarefa:** T170 · R-19 · **Papel:** Engenheiro DevOps · **Branch:** `worktree-backlog-T170`, sem push.
- **Data:** 2026-11-26.
- **Código medido:** commit `ac0b7a0` (`main` integrada por fast-forward a partir de `55c2c88`), árvore limpa.
- **Escopo:** só medição. Nenhum código, teste ou arquivo de infraestrutura foi alterado.

## Resultado

**Os 10 arquivos de WeasyPrint passaram em container: 131 passed, 0 failed, 0 erros, 0 skipped, 0 xfailed.** Nenhum chegou perto do limite de 600 s. Fecha o passo (4) que ficou pendente em [suite-completa-conclusao-lote-q.md](suite-completa-conclusao-lote-q.md) (T161 e T166).

Isto **não** torna a suíte completa verde: só estes 10 arquivos rodaram. Os demais pendentes daquele documento continuam como estavam.

| Arquivo (`04_backend/tests/`) | Passed | Failed | Skipped | pytest (s) | `docker run` (s) | Memória disponível antes (MB) |
|---|---:|---:|---:|---:|---:|---:|
| `test_legenda_relatorio_ltip_rfip.py` | 11 | 0 | 0 | 5,9 | 10,5 | 753 |
| `test_legenda_relatorio_vistorias.py` | 10 | 0 | 0 | 9,9 | 15,5 | 564 |
| `test_ltip_pipeline.py` | 15 | 0 | 0 | 4,8 | 8,5 | 945 |
| `test_pipelines_url_fetcher.py` | 20 | 0 | 0 | 3,7 | 7,8 | 880 |
| `test_rfip_pipeline.py` | 13 | 0 | 0 | 7,8 | 12,0 | 777 |
| `test_rfo_contexto.py` | 7 | 0 | 0 | 7,1 | 11,2 | 627 |
| `test_vistoria_cautelar_pipeline.py` | 9 | 0 | 0 | 5,0 | 9,0 | 1925 |
| `test_vistoria_cautelar_templates.py` | 16 | 0 | 0 | 6,7 | 10,9 | 1813 |
| `test_vistoria_residencial_pipeline.py` | 9 | 0 | 0 | 4,5 | 8,2 | 2018 |
| `test_vistoria_residencial_templates.py` | 21 | 0 | 0 | 13,0 | 17,0 | 1946 |
| **Total** | **131** | **0** | **0** | | | |

- Os 7 testes que o host Windows pulava na T166 por falta do WeasyPrint (`url_fetcher` 2, `rfip`, `cautelar` pipeline e templates, `residencial` pipeline e templates) rodaram: nos arquivos deles o skip é 0.
- Nada ficou de fora por memória (piso adotado: 500 MB disponíveis antes de cada arquivo).

## Falhas

Nenhuma. Não há causa nem correção de teste a propor.

## Observações

### 1. Aviso de descontinuação do WeasyPrint: falta HarfBuzz-Subset na imagem

Aparece em 9 dos 10 arquivos (todos menos `test_rfo_contexto.py`):

```
/usr/local/lib/python3.12/site-packages/weasyprint/text/ffi.py:528: DeprecationWarning: HarfBuzz-Subset will be required by future versions of WeasyPrint. Please install this library with your package manager.
```

- **Causa provável:** `04_backend/Dockerfile` e `04_backend/Dockerfile.render` não citam nenhum pacote `harfbuzz-subset`, e o `requirements.txt` aceita `weasyprint>=69.0` sem teto (a imagem tem 70.0).
- **Risco:** uma versão futura do WeasyPrint passa a exigir a biblioteca, e um rebuild quebra a geração de PDF.
- **Correção proposta (não aplicada):** acrescentar `libharfbuzz-subset0` ao `apt-get install` dos dois Dockerfiles, reconstruir e repetir esta passada. Conferir se o tamanho ou a fidelidade do PDF mudam, porque o recorte de fontes passa a ser outro.

### 2. Nenhum teste da lista gera o PDF real do RFO

- `test_rfo_contexto.py` só renderiza HTML. O WeasyPrint é importado dentro de `gerar_pdf`, que o arquivo não chama.
- Nos demais testes, uma busca por `gerar_pdf`, `write_pdf` e `import weasyprint` em `tests/test_*.py` não achou chamada real a `rfo_pipeline.gerar_pdf`. `test_relatorios_rfo_api.py` e `test_relatorios_emissao_generica.py` usam renderizadores falsos.
- **Proposta:** um teste que gere o PDF do RFO no container, como os de LTIP, RFIP e vistorias.

### 3. Outros arquivos dependentes de WeasyPrint

Não achei arquivo novo a incluir. A busca por `weasyprint`, `skipif` e `pytest.skip` em `tests/` só mostra dependência de execução nos arquivos da lista. `test_imagem_truncada.py` cita o WeasyPrint, mas simula a flag com `monkeypatch`; `test_relatorios_rfo_api.py` simula a ausência da biblioteca.

## Limites da medição

- Imagem de **desenvolvimento** (`garra-t122-backend:latest`). A imagem do Render não foi testada.
- A imagem não foi reconstruída. O `requirements.txt` copiado nela é igual, linha a linha, ao de `ac0b7a0`. As versões instaladas são as resolvidas no build de 2026-11-25.
- Os PDFs não foram conferidos visualmente; valem as asserções dos testes.

## Ambiente

| Item | Valor |
|---|---|
| Docker | servidor 26.1.4; PC com 15,7 GB de RAM |
| Imagem de teste | `garra-t122-backend:latest` (`sha256:83d034677e7c…`, criada em 2026-11-25), `--pull never`. Python 3.12.16, WeasyPrint 70.0, pydyf 0.13.0, Pango 1.56.3, pytest 9.2.0, pytest-asyncio 1.4.1 |
| Código | worktree montado somente leitura em `/repo`, `-w /repo/04_backend`. Antes dos testes, `app.__file__` = `/repo/04_backend/app/__init__.py` |
| PostgreSQL | descartável `garra-t170-pg`, `postgres:16-alpine`, `--rm`, tmpfs, rede `garra-net`, sem porta publicada, autenticação `trust`. Banco `garra_engenharia_test` |
| Migrations | `alembic upgrade head` sem erro, `d3e7a1c5f9b2 (head)`, 23 tabelas em `public` |
| MinIO | `garra-minio` local, bucket configurado `garra-t170-weasy`. Os testes não o criaram: ao fim só existia `relatorios-prediais`, que não foi usado |
| Variáveis | `POSTGRES_*`, `MINIO_HOST=minio`, `MINIO_API_PORT=9000`, `MINIO_USE_SSL=false`, `MINIO_BUCKET_NAME=garra-t170-weasy`, `LEGENDA_IA_PROVEDOR=fake`, `ENVIRONMENT=test`, `PYTHONDONTWRITEBYTECODE=1`, sem `DEEPSEEK_API_KEY` (confirmada vazia). `MINIO_ROOT_USER` e `MINIO_ROOT_PASSWORD` lidos de `05_infra/.env` sem impressão; `JWT_SECRET_KEY` gerada na hora |

## Comandos

```
docker run -d --rm --pull never --name garra-t170-pg --network garra-net --tmpfs /var/lib/postgresql/data \
  -e POSTGRES_USER=garra_t170 -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=garra_engenharia_test postgres:16-alpine

# <base> = --rm --pull never --network garra-net -e <variáveis da tabela> -v <worktree>:/repo:ro -w /repo/04_backend
docker run <base> --entrypoint alembic garra-t122-backend:latest upgrade head
docker run <base> --entrypoint alembic garra-t122-backend:latest current

# um por vez
docker run --name garra-t170-test <base> --entrypoint timeout garra-t122-backend:latest -s KILL 600 \
  python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short

docker stop garra-t170-pg
```

- `ruff check . --no-cache` em `04_backend` (ruff do venv do checkout principal): **All checks passed!**
- **Frontend:** não foi tocado; `npm run lint` e `npm run build` não se aplicam.
- **Limpeza:** só `garra-t170-pg` foi parado (removido pelo `--rm`); os containers de teste saíram pelo `--rm`. Nenhuma imagem, volume, rede ou bucket foi apagado.
- **Barreira de dados:** um primeiro comando de conferência foi bloqueado pelo hook do `backlog-auto` (padrão "apagar originais do cliente") porque listava `01_output-context/` junto de um `tr -d`. Era só leitura e nada foi executado; a listagem foi retirada, pois não era necessária.

## Para o fechamento de lote

- **R-19:** a passada em container para WeasyPrint está feita sobre `ac0b7a0`, verde. A pendência da rodada completa no host permanece.
- **Tarefas propostas:**
  - (a) `fix(backend)`: instalar `libharfbuzz-subset0` nos dois Dockerfiles (observação 1).
  - (b) `test(backend)`: gerar o PDF real do RFO em container (observação 2).
- **Decisão proposta:** nenhuma.
