# Resíduo de `responsaveis` em `test_assinatura_storage_key.py`

- **Tarefa:** R-19 (item 3 de "Falhas e correções propostas" em `suite-completa-pos-lote-n.md`).
- **Papel:** Engenheiro Backend.
- **Branch:** `worktree-backlog-T154`, sem push.
- **Data:** 2026-11-26.
- **Escopo:** só o arquivo de teste e este doc. Nenhum código de produto, nenhum documento de gestão e nenhum dado existente foi alterado.

## Problema

`test_post_com_chave_valida_cria` cria pela API um responsável `Fiscal` (`POST /api/v1/responsaveis`) e não o apagava. Cada execução deixava uma linha a mais em `responsaveis` do banco de teste.

## O que mudou

Arquivo: `04_backend/tests/test_assinatura_storage_key.py`.

- `test_post_com_chave_valida_cria` passou a receber o fixture `ids_para_limpar` e registra o `id` devolvido pela API logo após o `POST` (se a resposta for 201), antes das asserções. O fixture apaga esses ids no teardown, mesmo se uma asserção falhar.
- A limpeza usa o mesmo `_limpar` do arquivo, que apaga só por `id`.

Revisão dos outros testes do arquivo:

- `test_post_com_chave_fora_do_padrao_retorna_422` e `test_post_com_chave_inexistente_no_storage_retorna_422`: retornam 422 e não criam linha. Sem alteração.
- `test_put_*`: alteram só o responsável do fixture `responsavel_com_assinatura_antiga`, que já é apagado no teardown. Sem alteração.
- `test_sem_assinatura_nova_nao_abre_o_storage`: já registrava o `id` criado em `ids_para_limpar`. Sem alteração.

## Resíduos anteriores (ação humana)

Não foram apagados. Eram 4 linhas `Fiscal` antes desta correção, todas com `assinatura_storage_key = fotos/6f1c2a3e-1111-4222-8333-444455556666.png`, criadas por execuções anteriores do teste:

| id | nome | tipo |
|---|---|---|
| `2acbd2f9-c85f-490a-b962-6ede69f11227` | Fiscal | fiscal |
| `9f79409a-a17b-4359-8cbc-6932225dd5b8` | Fiscal | fiscal |
| `b74c24a2-3314-4847-88ae-187b1fa88fa4` | Fiscal | fiscal |
| `d1a41efb-db90-4b89-b8d2-9f6a781c337f` | Fiscal | fiscal |

Ação humana: apagar essas 4 linhas do `garra_engenharia_test` (ou recriar o banco de teste) em uma janela sem outros testes rodando. Não há como separar, pelo conteúdo, qual delas veio de qual execução; os ids acima são a referência.

## Contagens (consulta somente de leitura)

Comando, a partir de `04_backend`, com `POSTGRES_DB=garra_engenharia_test`:

```
docker exec garra-postgres psql -U <POSTGRES_USER> -d garra_engenharia_test -tAc "SELECT count(*) FROM responsaveis;"
docker exec garra-postgres psql -U <POSTGRES_USER> -d garra_engenharia_test -tAc "SELECT id, nome, tipo, assinatura_storage_key FROM responsaveis WHERE nome='Fiscal' ORDER BY id;"
```

| Momento | `responsaveis` total | Linhas `Fiscal` |
|---|---:|---:|
| Antes do teste | 54 | 4 |
| Depois do teste (mesmo arquivo, 14 passed) | 54 | 4 |

Não houve linha nova: o teste não deixa mais resíduo nesta execução.

## Comandos e resultados

Todos a partir de `04_backend` do worktree, com o venv `04_backend/.venv` do checkout principal (o worktree não tem `.venv`), PostgreSQL de `05_infra/docker-compose.yml` no ar em `127.0.0.1:5433` (container `garra-postgres`, saudável), e variáveis de conexão carregadas de `05_infra/.env` sem impressão de valores:

```
POSTGRES_DB=garra_engenharia_test POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5433 MINIO_HOST=127.0.0.1
python -m alembic upgrade head              # sem erro
python -m pytest tests/test_assinatura_storage_key.py -q -p no:cacheprovider -rfEsxX --tb=short
python -m ruff check . --no-cache
```

- `alembic upgrade head`: concluiu sem erro.
- `pytest tests/test_assinatura_storage_key.py`: **14 passed**, 6 warnings de deprecação do próprio pytest-asyncio e do starlette (não relacionadas ao teste), 69 s.
- `ruff check .` em `04_backend`: **All checks passed!**

Frontend não foi tocado: `npm run lint` e `npm run build` não se aplicam.

## Para o fechamento de lote

- Ação humana: apagar as 4 linhas `Fiscal` listadas acima do `garra_engenharia_test`.
- Decisão proposta: nenhuma.
- Item 3 de `suite-completa-pos-lote-n.md` está corrigido por este commit; o status no backlog fica para o integrador.
