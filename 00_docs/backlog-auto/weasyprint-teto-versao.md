# Teto de versão do WeasyPrint (R-35)

- **Tarefa:** T176 · R-35 · **Papel:** Engenheiro DevOps · **Branch:** `worktree-backlog-T176`, sem push.
- **Data:** 2026-12-03.
- **Origem:** decisão aberta na [T173](weasyprint-harfbuzz-subset.md) (`requirements.txt` com `weasyprint>=69.0`, sem teto). Método de testes igual ao da [T170](suite-weasyprint-container.md) e da T173.

## Mudança

`04_backend/requirements.txt`, uma linha:

```
-weasyprint>=69.0
+weasyprint>=69.0,<71
```

Teto na major seguinte à 70, que é a major já testada em container. Nada mais mudou: Dockerfiles, MinIO (CI e imagens) e `01_output-context/` intocados.

## Versões medidas

| Imagem | Comando | WeasyPrint | pydyf |
|---|---|---|---|
| `garra-t173-backend:dev` (`da856e6ce903`) | `pip show weasyprint pydyf` | 70.0 | 0.13.0 |
| `garra-t173-backend:render` (`9b15b4e7a718`) | `pip show weasyprint` | 70.0 | não consultado |

Ambas as imagens já existiam; nenhuma foi reconstruída. A versão 70.0 é a mesma que passou na T170 e na T173, então está dentro da regra da tarefa (major mais recente já testada → `<N` com N = 71).

## Testes em container

Os 10 arquivos de WeasyPrint, um por `docker run --rm`, sequenciais, na imagem `garra-t173-backend:dev`.

| Ambiente | Valor |
|---|---|
| Worktree | montado em `/repo`, somente leitura |
| PostgreSQL | descartável `garra-t176-pg`, `postgres:16-alpine`, rede `garra-net`, tmpfs, `POSTGRES_HOST_AUTH_METHOD=trust`, banco `garra_engenharia_test` |
| Migração | `alembic upgrade head` exit 0; últimas revisões aplicadas `c7e3a9f1d5b8` (eventos_auditoria) |
| Variáveis | `POSTGRES_*` do banco descartável, `LEGENDA_IA_PROVEDOR=fake`, `ENVIRONMENT=test`, `PYTHONDONTWRITEBYTECODE=1`, sem `DEEPSEEK_API_KEY`, `JWT_SECRET_KEY` de teste |
| MinIO | não usado pelos testes; `MINIO_ROOT_USER`/`PASSWORD` com valores de placeholder, em vez de ler `05_infra/.env` (nenhum segredo lido ou impresso) |

| Arquivo (`04_backend/tests/`) | Resultado |
|---|---|
| `test_legenda_relatorio_ltip_rfip.py` | 11 passed |
| `test_legenda_relatorio_vistorias.py` | 10 passed |
| `test_ltip_pipeline.py` | 15 passed |
| `test_pipelines_url_fetcher.py` | 20 passed |
| `test_rfip_pipeline.py` | 13 passed |
| `test_rfo_contexto.py` | 7 passed |
| `test_vistoria_cautelar_pipeline.py` | 9 passed |
| `test_vistoria_cautelar_templates.py` | 16 passed |
| `test_vistoria_residencial_pipeline.py` | 9 passed |
| `test_vistoria_residencial_templates.py` | 21 passed |
| **Total** | **131 passed**, 0 failed, 0 skipped, 0 erros |

Comando de cada um: `python -m pytest tests/<arquivo>.py -q -p no:cacheprovider -rfEsxX --tb=short`, com `timeout -s KILL 600`. Tempo de pytest por arquivo entre 4 e 14 s.

Memória livre do host ficou em torno de 420 MB no início da tarefa (abaixo do piso de 500 MB da T173). Mesmo assim, rodei um container por vez, sem paralelismo; nenhum arquivo foi pulado.

**Limpeza:** `garra-t176-pg` parado e removido. Nenhuma imagem, volume ou rede apagada; nenhum `prune`. Os containers `garra-frontend`, `garra-backend`, `garra-minio`, `garra-postgres` e os do airflow já estavam rodando e não foram tocados.

## Lint

`ruff check .` em `04_backend` (ruff 0.15.1, host): **All checks passed!**

## Não rodou

- `pytest` da suíte completa: só os 10 arquivos de WeasyPrint, como pede a tarefa. A passada completa no host segue pendente, como na T170.
- Subida do backend a partir da imagem Render.
- Verificação da versão 71 no índice do PyPI: não consultada; o teto é só um limite superior.
- Frontend (`npm run lint`, `npm run build`): não tocado.
- Conferência visual do PDF (HT-09): humana.

## Decisão proposta (para o Doc e para o integrador)

- **Proposta D-WP-1:** fixar `weasyprint>=69.0,<71` em `04_backend/requirements.txt`. Aplicada nesta branch; o integrador registra em `decisoes.md` se aceitar. Quando sair a major 71, ela precisa de nova passada de 10 arquivos em container antes de subir o teto.
- **Pendência:** a imagem de produção (Render) só passa a ter o teto depois de integrar e reconstruir. Rebuild não foi feito aqui.

## Comandos

```
docker run -d --rm --pull never --name garra-t176-pg --network garra-net --tmpfs /var/lib/postgresql/data \
  -e POSTGRES_USER=garra_t176 -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=garra_engenharia_test postgres:16-alpine
docker run --rm --pull never --network garra-net --env-file <base.env> -v <worktree>:/repo:ro -w /repo/04_backend --entrypoint alembic garra-t173-backend:dev upgrade head
docker run --rm --pull never --network garra-net --env-file <base.env> -v <worktree>:/repo:ro -w /repo/04_backend --entrypoint timeout garra-t173-backend:dev -s KILL 600 python -m pytest tests/<arquivo>.py -q -p no:cacheprovider -rfEsxX --tb=short   # um por vez
docker run --rm --pull never --network none --entrypoint python garra-t173-backend:dev -m pip show weasyprint pydyf
docker run --rm --pull never --network none --entrypoint python garra-t173-backend:render -m pip show weasyprint
cd 04_backend && ruff check .
docker stop garra-t176-pg
```

`MSYS_NO_PATHCONV=1` foi necessário no Git Bash; sem ele, o Docker recebia `/var/lib/...` convertido em caminho Windows.

## Para o fechamento de lote

- **R-35:** teto aplicado (`<71`). Causa da T173 (HarfBuzz-Subset) segue corrigida; a pendência de teto sai desta tarefa, mas a passada completa e o rebuild de produção continuam.
- **HT-09:** conferência visual humana do PDF dos relatórios, sem mudança nesta tarefa.
- **Proposta:** registrar D-WP-1 em `decisoes.md` no fechamento de lote.

## Complemento (T181, 2026-12-03): fonttools e PDF real do RFO

A T181 encontrou o teto `weasyprint>=69.0,<71` já aplicado pela T176 (`f7a3b2f`). Por isso **`04_backend/requirements.txt` não foi alterado**. A T181 cobriu o que a T176 deixou de fora: versões de `fonttools` e das demais dependências, e o teste do PDF real do RFO da [T174](rfo-pdf-real-container.md), que não estava entre os 10 arquivos da T176.

### Versões instaladas (imagem `garra-t173-backend:dev`, `da856e6ce903`)

| Pacote | Versão |
|---|---|
| weasyprint | 70.0 |
| pydyf | 0.13.0 |
| fonttools | 4.69.1 |
| tinyhtml5 | 2.1.0 |
| tinycss2 | 1.5.1 |
| pillow | 13.0.0 |

Comando: `docker run --rm --pull never --network none --entrypoint python garra-t173-backend:dev -m pip show weasyprint pydyf fonttools tinyhtml5 tinycss2 pillow`.

### Raciocínio

- O teto `<71` vale: 70.0 é a major testada em container (T170, T173, T176, T181). Nenhuma dependência transitiva (pydyf, fonttools, tinyhtml5) está fixada em `requirements.txt`; elas seguem o que o WeasyPrint 70 declara. Fixar `fonttools`/`pydyf` à parte seria um segundo teto sem evidência de quebra, então **não proposto**.
- **Sem rebuild.** Com o teto, o `pip install` resolve as mesmas versões (70.0 já satisfaz `>=69.0,<71`), então a imagem existente é equivalente. Host com ~470 MB livres e outra sessão (T178) com Postgres no ar. A imagem `render` de produção só ganha o teto após integrar e reconstruir; isso segue pendente, como na T176.

### Teste

Imagem `garra-t173-backend:dev`, worktree `:ro` em `/repo`, Postgres descartável `garra-t181-pg` (`postgres:16-alpine`, tmpfs, rede `garra-net`), `alembic upgrade head` ok até `c7e3a9f1d5b8`, `LEGENDA_IA_PROVEDOR=fake`, `ENVIRONMENT=test`.

```
python -m pytest tests/test_rfo_pipeline_pdf.py -q -p no:cacheprovider -rfEsxX --tb=short
3 passed, 1 xfailed in 9.30s
```

O xfail é o defeito já registrado na T174 (template do RFO não itera `ocorrencias`), sem relação com a versão do WeasyPrint. Resultado idêntico ao da T174. Os 10 arquivos de WeasyPrint (131 passed) são os da T176. Não validado visualmente (HT-09 segue humano).

### Limpeza

`garra-t181-pg` parado (`--rm`, removido). Nenhuma imagem, volume ou rede apagada; nenhum `prune`.

### Para o fechamento de lote

- **R-35:** a pendência "teto de versão" está resolvida pela T176; a T181 confirma com `fonttools` 4.69.1 / `pydyf` 0.13.0 e o PDF real do RFO. Resta o rebuild da imagem de produção.
- **Decisão D-WP-1** (teto `<71`): sem objeção; registrar em `decisoes.md`.
