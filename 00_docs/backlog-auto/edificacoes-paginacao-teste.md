# Correção de `test_listar_edificacoes_paginado` (R-19)

- **Tarefa:** R-19 · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T153`, sem push.
- **Origem:** item 2 de [suite-completa-pos-lote-n.md](suite-completa-pos-lote-n.md) ("Falhas e correções propostas").
- **Escopo:** só o teste. Nenhum código de produto, nenhuma edificação antiga apagada.

## Causa

A listagem (`GET /api/v1/edificacoes`) ordena por nome. O teste pedia `page=1, page_size=20` sem filtro. O banco `garra_engenharia_test` já tinha dezenas de edificações antigas ordenadas antes de `Ed. Teste …`, então a edificação criada caía fora da primeira página.

## Alteração

Arquivo: `04_backend/tests/test_edificacoes.py`, função `test_listar_edificacoes_paginado`.

- Passa o parâmetro `nome=<nome único criado>`. O router aceita `nome` (`app/api/v1/edificacoes.py`, filtro real; não é ignorado em silêncio).
- Asserções de paginação mantidas e reforçadas: `page` e `page_size` ecoados na resposta, `len(items) <= page_size`, `total >= 1` e `total >= len(items)`, e a edificação criada presente nos itens.
- O outro teste do arquivo com filtro (`test_listar_edificacoes_filtro_por_nome`) já usava `nome`; não foi alterado.
- Não havia outro teste no arquivo com a mesma suposição de primeira página.

## Comandos e resultado

Ambiente: PostgreSQL `garra-postgres` no ar em `localhost:5433`. Banco `garra_engenharia_test`. Venv `04_backend/.venv` do checkout principal, com o código do worktree. Variáveis lidas de `04_backend/.env` do checkout principal, sem impressão; `POSTGRES_HOST=localhost`, `POSTGRES_PORT=5433`, `POSTGRES_DB=garra_engenharia_test`.

```
alembic upgrade head                                  -> sem erro
pytest tests/test_edificacoes.py -q -p no:cacheprovider --tb=short   (execução 1) -> 7 passed, 6 warnings in 137.47s
pytest tests/test_edificacoes.py -q -p no:cacheprovider --tb=short   (execução 2) -> 7 passed, 6 warnings in 103.52s
ruff check . --no-cache                               -> All checks passed!
```

Os 6 warnings são `DeprecationWarning` do `pytest_asyncio` sobre a política de event loop; não vêm do teste alterado.

As duas execuções rodaram contra o banco de teste com os dados antigos ainda presentes, que é a condição que causava a falha.

## Limites

- Não reproduzi a falha antes da alteração neste worktree. A causa foi confirmada no doc da suíte (45 edificações antigas ordenadas antes), não reexecutada aqui.
- O venv não existe no worktree; o venv do checkout principal foi usado (divergência já registrada como R-11).

## Para o fechamento de lote

- **Decisão proposta:** nenhuma.
- **Ação de fechamento:** atualizar o status de R-19 no backlog e registrar a correção em `status.md`, quando o integrador fizer o fechamento. Este commit não toca os documentos de gestão.
