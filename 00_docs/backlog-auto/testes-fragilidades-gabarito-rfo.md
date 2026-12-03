# Testes: fragilidades do gabarito e do RFO (T142)

Origem: `00_docs/backlog-auto/suite-completa-backend-conclusao.md`, seção "Falhas e propostas de correção", itens 1 e 2. O item 3 (`test_cors_render.py`) veio junto, por ter entrado depois da última medição.

Escopo: só arquivos de teste e este doc. Nenhum código de `04_backend/app/` foi alterado. Nenhum doc de gestão foi editado.

## Ambiente usado

- Worktree `backlog-T142`, com `git merge --no-edit main` feito antes de tudo.
- O `.venv` de `04_backend` existe só no checkout principal (é ignorado pelo git). Usei `pytest.exe`, `ruff.exe` e `alembic.exe` de lá, rodando a partir de `04_backend` do worktree.
- PostgreSQL: container `garra-postgres` (healthy), publicado em `127.0.0.1:5433`. Os demais containers em execução não foram tocados.
- Banco: `garra_engenharia_test`, com `alembic upgrade head` (exit 0).
- Variáveis usadas: `POSTGRES_USER=garra`, `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5433`, `POSTGRES_DB=garra_engenharia_test`, e `POSTGRES_PASSWORD` lido de `05_infra/.env` (valor não registrado aqui).

**Achado de ambiente:** o `POSTGRES_PORT` padrão do app é `5432` (`app/core/config.py:45`). Quem roda os testes contra o compose de `05_infra` precisa exportar `POSTGRES_PORT=5433`. Sem isso, `alembic` e `pytest` falham com `asyncpg ... connection was closed in the middle of operation`. Numa primeira tentativa, exportando só `POSTGRES_HOST`, o erro foi `WinError 64`. Ele vinha da porta errada, não da rede: uma conexão `asyncpg` direta na 5433 funcionou 3 de 3 vezes (`select 1`). Ver proposta P2.

## Item 1: `tests/test_gabarito.py::test_endpoint_sistemas_prediais_lista_15_com_subsistemas`

**Antes** (`pytest tests/test_gabarito.py -q`):
```
FAILED tests/test_gabarito.py::test_endpoint_sistemas_prediais_lista_15_com_subsistemas
E       AssertionError: assert 16 == 15
1 failed, 5 passed in 17.73s
```
O resíduo desta execução foi de 16 sistemas. O doc de conclusão registrava 17, de outra execução. A causa é a mesma: sistemas criados por outros testes (fixture de `test_vistoria_cautelar_contexto.py`) e não removidos.

**Mudança:**
- Helper `_verificar_sistemas_do_gabarito(body)`. Ele obtém os 15 nomes com `build_gabarito()["sistemas"]`, que chama `parse_gabarito()`. Exige que cada um esteja na resposta e tenha subsistemas. Os demais sistemas da tabela são ignorados.
- O teste original passa a chamar o helper.
- Novo teste `test_endpoint_sistemas_prediais_ignora_sistema_extra_criado_e_removido_pelo_teste`. Ele cria `Sistema extra teste <uuid>` (ordem 977), confirma que o sistema aparece na resposta e que os 15 do gabarito continuam verificados, e o remove no `finally`. Depois confirma que ele saiu da resposta.
- Imports novos: `asyncio`, `uuid`, `delete`, `SistemaPredial`.

**Depois:**
```
pytest tests/test_gabarito.py -q -p no:warnings
.......                                                                  [100%]
7 passed in 10.01s
```
Isso aconteceu com os 16 sistemas de resíduo ainda no banco. Nenhum dado preexistente foi apagado.

## Item 2: `tests/test_rfo_contexto.py` (erro de coleta no host)

**Causa:** `app/services/report_generator/rfo_pipeline.py:24` faz `from weasyprint import HTML` no topo. O arquivo de teste importava `rfo_pipeline` também no topo, então a coleta falhava com `OSError: cannot load library 'libpango-1.0-0'`. Esse erro é o relatado no doc de conclusão. Não o reproduzi de novo nesta tarefa, porque a correção foi aplicada antes de medir.

**Mudança** (só no arquivo de teste, seguindo `tests/test_ltip_pipeline.py:285`):
- `_exigir_weasyprint()` faz skip se `import weasyprint` falhar com `ImportError` ou `OSError`.
- `_rfo_pipeline()` chama `_exigir_weasyprint()` e importa `rfo_pipeline` sob demanda.
- Apenas os dois testes que passam pelo pipeline usam `_rfo_pipeline()`: `test_resultado_passa_por_normalizar_e_renderizar_html` e `test_legenda_ia_nao_aparece_no_html_renderizado`.
- Os demais testes só usam `montar_contexto_rfo` e rodam no host.

**Depois** (`pytest tests/test_rfo_contexto.py -q -p no:warnings -rs`):
```
....s.s                                                                  [100%]
SKIPPED [2] tests\test_rfo_contexto.py:43: WeasyPrint indisponível nesta máquina (OSError): ...
5 passed, 2 skipped in 12.93s
```

## Item 3: `tests/test_cors_render.py`

Resultado: `pytest tests/test_cors_render.py -q -p no:warnings` → `2 passed in 0.06s` (exit 0). Não há falha, então nenhuma causa a registrar e nenhum código de produção foi tocado.

## Lint

`ruff check .` em `04_backend` → `All checks passed!` (exit 0).

## Não executado

- A suíte completa do backend não foi rodada como um único processo. Seguindo a instrução de um arquivo por vez (limite de memória do PC), rodei só `test_gabarito.py`, `test_rfo_contexto.py` e `test_cors_render.py`, além do `ruff`.
- Frontend (`npm run lint` / `npm run build`): não se aplica, a tarefa não tocou `03_frontend/`.
- Playwright: não usado.
- Containers: nenhum criado nesta tarefa e nenhum parado. Nenhuma imagem Docker foi removida.

## Propostas (não aplicadas; para o fechamento de lote)

- **P1 (exige mudança em `app/`, fora desta tarefa):** tirar `from weasyprint import HTML` do topo de `rfo_pipeline.py:24` e torná-lo preguiçoso, como em `ltip_pipeline.py:289` e `rfip_pipeline.py:137`. Assim os dois testes de HTML rodam no host sem skip.
- **P2 (ambiente):** documentar `POSTGRES_PORT=5433` e `POSTGRES_HOST=127.0.0.1` para testes locais no Windows, em `04_backend/.env.example` ou no README. Hoje o padrão de porta é 5432.
- **P3 (fonte do resíduo):** o resíduo de sistemas no banco de teste vem de `test_vistoria_cautelar_contexto.py`, que não limpa tudo quando é interrompido. Vale corrigir a fixture daquele arquivo. Isso fica fora do escopo de T142.

**Decisão proposta:** nenhuma.
