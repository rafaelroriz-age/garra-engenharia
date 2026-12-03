# Runner da suíte do backend por arquivo

- **Tarefa:** T164 · R-19, R-33 · status 0.12(bb) e 0.11(v) · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T164`, sem push.
- **Data:** 2026-11-26.
- **Arquivos novos:** `04_backend/app/scripts/rodar_suite.py` (só biblioteca padrão) e `04_backend/tests/test_rodar_suite.py` (arquivos temporários, sem banco).

## O que faz

- Roda cada `tests/test_*.py` em um processo `sys.executable -m pytest` próprio, um de cada vez.
- Aplica limite por arquivo (padrão: 900 s). Ao estourar, encerra a árvore de processos: no Windows com `%SystemRoot%\System32\taskkill.exe /T /F` (não depende do `PATH`); em POSIX com `killpg` no grupo do filho. Ctrl+C também encerra a árvore.
- Ambiente do filho: do `.env` entram só `POSTGRES_*`, `MINIO_*` e `JWT_SECRET_KEY`; a `DEEPSEEK_API_KEY` herdada é removida; `LEGENDA_IA_PROVEDOR=fake`. Nenhum valor de variável é impresso.
- Para antes do próximo arquivo se a memória física livre estiver abaixo de `--min-memoria-mb` (desligado por padrão).
- Estados por arquivo: `ok`, `falha`, `tempo esgotado`, `não rodado`, com passed, failed (falhas + erros), skipped e duração. `xfail` conta como skipped. Arquivo com tempo esgotado fica sem contagem (`-`).
- Código de saída: 0 se todos `ok`; 1 se algum falhou, estourou o tempo ou não rodou; 2 para erro de uso.

## Comandos

A partir de `04_backend`, com o PostgreSQL no ar e o banco de testes já migrado:

```powershell
# suíte inteira (usa 04_backend/.env)
.venv\Scripts\python.exe -m app.scripts.rodar_suite

# limite de 600 s e parada se houver menos de 1000 MB livres
.venv\Scripts\python.exe -m app.scripts.rodar_suite --limite 600 --min-memoria-mb 1000

# só alguns arquivos, com relatório em caminho escolhido
.venv\Scripts\python.exe -m app.scripts.rodar_suite test_auth.py tests/test_snapshot.py --relatorio $env:TEMP\suite.md

# worktree (sem 04_backend/.env): apontar para outro .env
.venv\Scripts\python.exe -m app.scripts.rodar_suite --env-file ..\05_infra\.env
```

- **Relatório:** padrão `<temp>/garra-suite-<data-hora>.md`, fora do repositório. É regravado a cada arquivo, então sobra um parcial se a rodada for interrompida.
- **Saída do pytest:** em `<relatório>_logs/` (um `.log` e um `.xml` por arquivo). Esses arquivos não são filtrados: um traceback pode conter valores de configuração. Não os anexar nem versionar sem revisar.

## Precedência das variáveis

- O que já está no ambiente vence o `.env` (ex.: `$env:POSTGRES_PORT='5434'`).
- **`POSTGRES_DB` nunca vem do `.env`.** Sem a variável no ambiente, o runner usa `garra_engenharia_test` (Regra de pronto, item 6 do `BACKLOG.md`). Para outro banco: `$env:POSTGRES_DB='...'`. A migração (`alembic upgrade head`) continua sendo um passo manual; o runner não a roda.
- Se o `--env-file` for o `05_infra/.env`, conferir `POSTGRES_HOST`, `POSTGRES_PORT`, `MINIO_HOST` e `MINIO_BUCKET_NAME`, que podem precisar ser definidos no ambiente.

## Verificação

A partir de `04_backend`, com o venv `04_backend/.venv` do checkout principal (pytest 8.4.2) e o código do worktree:

| Comando | Resultado |
|---|---|
| `python -m pytest tests/test_rodar_suite.py -q -p no:cacheprovider --durations=4` | **10 passed**, 1 warning (depreciação do `pytest-asyncio`), 43,8 s |
| `python -m ruff check . --no-cache` | **All checks passed!** |
| `python -m app.scripts.rodar_suite test_config_postgres_ssl.py tests/test_cors_render.py --limite 300 --min-memoria-mb 200 --relatorio <tmp>` | saída 0; 2 arquivos `ok`, 7 passed |

- **Árvore de processos:** o teste `test_tempo_esgotado_mata_pytest_e_processo_filho` roda um teste que abre um processo filho e dorme, com limite de 30 s, e confirma que os PIDs do pytest e do filho morreram. Passou no Windows. O ramo POSIX não foi executado.
- **Órfãos:** depois dos testes, `Get-CimInstance Win32_Process -Filter "Name='python.exe'"` não mostrou nenhum pytest nem `sleep`; só processos alheios à tarefa (`qgis-mcp-server` e `backlog_auto`).
- **Não rodou:** a suíte completa do backend. A tarefa pede só o teste do runner e o `ruff`; havia cerca de 680 MB de memória livre. Nenhum teste com banco foi executado. Frontend não foi tocado.

## Limitações

- O `taskkill /T` e o `killpg` só atuam quando o limite estoura (ou no Ctrl+C). Um processo que um teste deixe rodando depois de o pytest terminar normalmente não é encerrado.
- Se o próprio runner for morto à força (ex.: pelo Claude Code por falta de memória), o pytest em andamento pode continuar. Conferir órfãos com o comando acima.
- O pytest filho roda em `04_backend`, e o `pydantic-settings` da aplicação ainda lê o `04_backend/.env` para o que não estiver no ambiente. A chave da DeepSeek e o provedor ficam neutralizados pelo `tests/conftest.py` (R-33); as demais variáveis do `.env` continuam valendo dentro da aplicação, como em um `pytest` comum.
- A leitura do `.env` é simples (`CHAVE=valor`, aspas, `export`, comentário no fim); não faz interpolação `${VAR}`.

## Para o fechamento de lote

- **Status 0.12(bb):** há agora um limite por arquivo que funciona no Windows, versionado.
- **Status 0.11(v) / R-33:** o runner substitui os scripts que exportavam o `.env` inteiro.
- **R-19:** continua pendente a rodada completa (ver [suite-completa-pre-envio.md](suite-completa-pre-envio.md)); usar este runner.
- **Decisão proposta:** nenhuma.
