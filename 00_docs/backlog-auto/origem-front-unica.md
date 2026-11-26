# Origem do front única em config.py (R-32)

Tarefa: teste que detecta a duplicação de `ORIGEM_FRONT_PRODUCAO` em `04_backend/app/core/config.py`.
Risco: R-32 em `00_docs/projeto/riscos.md`. Item 0.11(y) de `00_docs/projeto/status.md`.

## O que mudou

- Novo arquivo `04_backend/tests/test_origem_front_unica.py` com três testes:
  1. `test_origem_front_tem_uma_unica_atribuicao_no_modulo`: lê o fonte de `app/core/config.py`, faz `ast.parse` e exige exatamente uma atribuição de módulo a `ORIGEM_FRONT_PRODUCAO` (`ast.Assign` e `ast.AnnAssign`, só no corpo do módulo).
  2. `test_contagem_detecta_atribuicao_repetida`: prova que a mesma função de contagem pega a duplicação. Aplica a contagem a um texto-fonte com um `Assign` e um `AnnAssign` da constante e exige 2. Uma atribuição dentro de `def` não entra na conta.
  3. `test_origem_aparece_uma_vez_na_lista_de_cors_no_render`: com `RENDER` definido por `monkeypatch` e a origem já presente em `BACKEND_CORS_ORIGINS` (no meio de uma lista, com barra final), exige `count == 1` na lista resultante. Não repete o caso isolado que `test_cors_render.py` já cobre.
- Nenhum banco é usado. Os testes não abrem conexão.
- `config.py` não foi alterado. Nenhum arquivo de `00_docs/projeto/` foi alterado.

## Comandos e resultado

Executados em `04_backend/` do worktree `backlog-T162`, com `LEGENDA_IA_PROVEDOR=fake` e `POSTGRES_DB=garra_engenharia_test` definidos só no processo. O `.env` não foi exportado.

- `pytest tests/test_origem_front_unica.py tests/test_cors_render.py -q` → `5 passed, 1 warning in 0.50s`. O aviso é um `DeprecationWarning` do `pytest_asyncio` (`asyncio.get_event_loop_policy`), sem relação com a tarefa.
- `ruff check .` → `All checks passed!`

Observações sobre o ambiente:

- O worktree não tem `04_backend/.venv`. Usei o interpretador do venv do checkout principal (`.../garra-engenharia/04_backend/.venv/Scripts/python.exe`) com `-m pytest` e `-m ruff`, a partir do `04_backend` do worktree. Assim o `app` importado é o do worktree.
- A suíte completa do backend não foi rodada. Só os dois arquivos pedidos.
- Nenhum container foi criado nem derrubado. Os containers `garra-postgres` e `garra-backend` que já estavam no ar não foram tocados.

## Defeito encontrado em config.py

Nenhum defeito que quebre o comportamento. Um ponto para acompanhar, sem ação agora:

- `cors_origins_list` checa `os.environ.get("RENDER")`. Qualquer valor não vazio liga a regra, inclusive `RENDER=false`. O Render define `true`, então não é problema em produção. Fora dele, quem exportar `RENDER` com outro valor ativa a inclusão.

## Decisões propostas

Nenhuma. A tarefa não tem decisão nova.

## Para o fechamento de lote

- `00_docs/projeto/riscos.md`, R-32: registrar que há teste que barra a duplicação da constante (`test_origem_front_unica.py`).
- `00_docs/projeto/status.md`, item 0.11(y): conferir se pode ser marcado como coberto por este teste.
- `04_backend/README.md`: a seção de testes pode citar o arquivo, se houver lista de testes por tema.
