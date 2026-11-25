# Event loop na limpeza dos testes de fotos (falha 1 da T136)

- **Referência:** T137 · origem: falha 1 de `suite-completa-backend.md` (R-11, R-14) · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T137`, sem push.
- **Data:** 2026-11-25.
- **Escopo:** só código de teste. Nenhum código de produção, migration ou variável de ambiente foi alterado.

## Resultado

**Concluído e validado.** A falha 1 deixou de ocorrer. A causa estava no helper síncrono `_cleanup_foto`, que usava `asyncio.run` e derrubava o event loop de sessão do pytest-asyncio. Corrigido no próprio helper, sem mudar a assinatura, então os demais usos continuam válidos. Nenhum `skip` ou `xfail` foi acrescentado e nenhuma asserção foi alterada.

## Causa confirmada

Reproduzida nesta rodada, não só inferida:

| Execução | Resultado |
|---|---|
| Arquivo inteiro, antes da correção | **1 failed, 1 passed**: `RuntimeError: There is no current event loop in thread 'MainThread'` em `test_banco_rejeita_storage_key_duplicada` |
| Só `test_banco_rejeita_storage_key_duplicada`, antes da correção | **1 passed** |

O teste assíncrono passa isolado. A falha só aparece quando o teste síncrono `test_segundo_vinculo_da_mesma_chave_retorna_409` roda antes e chama `_cleanup_foto`. O mesmo padrão já tinha sido corrigido em `_cleanup_visita` (`test_visitas.py`), conforme `validacao-banco-t118-t119.md`, defeito 2.

## Mudança

Arquivo: `04_backend/tests/test_fotos.py`.

1. `_cleanup_foto` (assinatura inalterada, `foto_id: uuid.UUID -> None`) passou a usar um loop próprio, criado com `asyncio.new_event_loop()`, sem registrá-lo como loop corrente. Ele é fechado no `finally`. Foi removido `asyncio.run`.
2. Import `from asyncio import run as run_async` trocado por `import asyncio`; `run_async` não tinha outros usos no arquivo.

**Por que não uma fixture assíncrona com `await`:** o teste que chama o helper é síncrono, porque usa `TestClient`. Um helper `await` exigiria reescrever esse teste e os demais chamadores. Trocar o corpo do helper corrige todos os chamadores de uma vez. Chamadores verificados por busca: `test_fotos.py` (2 usos, linhas 218 e 254), `test_fotos_lacunas.py` (9 usos) e `test_fotos_storage_key_unico.py` (1 uso). Nenhum outro arquivo precisou ser alterado.

## Ambiente

- PostgreSQL de `05_infra/docker-compose.yml`: `garra-postgres`, já no ar, `127.0.0.1:5433`. MinIO `garra-minio`, também no ar. Nenhum container foi iniciado, parado ou removido.
- Banco de testes: `garra_engenharia_test`, com `alembic upgrade head` aplicado, `alembic current` = `d3e7a1c5f9b2 (head)`. O banco de desenvolvimento `garra_engenharia` não foi usado.
- Venv do host: `04_backend/.venv` do checkout principal, com o código do worktree. Versões observadas: **pytest 8.4.2, pytest-asyncio 0.26.0, SQLAlchemy 2.0.51**. Isso não bate com o `requirements.txt` (pytest `>=9.1.1`, pytest-asyncio `>=1.4.1,<1.5`). Por isso a validação foi repetida na imagem.
- Imagem de dev `garra-t122-backend:latest`: **Python 3.12.16, pytest 9.2.0, pytest-asyncio 1.4.1.post1**, a versão exigida pelo `requirements.txt`.
- Credenciais: lidas do `04_backend/.env` do checkout principal para a memória do processo. Não foram impressas, copiadas para o worktree nem commitadas. A chave da DeepSeek não foi carregada.

## Comandos e resultados

Todos em `04_backend`, um por vez.

### Host (venv do checkout principal, `POSTGRES_DB=garra_engenharia_test`)

| Comando | Antes | Depois |
|---|---|---|
| `pytest tests/test_fotos_storage_key_unico.py -q` | 1 failed, 1 passed (`RuntimeError`) | **2 passed** |
| `pytest tests/test_fotos_storage_key_unico.py::test_banco_rejeita_storage_key_duplicada -q` | 1 passed | 1 passed |
| `pytest tests/test_fotos.py -q` | não rodado antes | **8 passed** |
| `pytest tests/test_fotos_lacunas.py -q` | não rodado antes | **27 passed** |
| `ruff check .` | All checks passed | **All checks passed!** (ruff 0.15.1) |

Os totais de `test_fotos.py` (8) e `test_fotos_lacunas.py` (27) batem com a medição de T136 (`suite-completa-backend.md`).

### Imagem `garra-t122-backend:latest` (pytest-asyncio 1.4.1.post1)

Repositório do worktree montado somente leitura em `/repo`, workdir `/repo/04_backend`, rede `garra-net`, `POSTGRES_HOST=garra-postgres`, `MINIO_HOST=garra-minio`, banco `garra_engenharia_test`. Os containers rodaram com `--rm`, então foram removidos ao terminar.

| Comando | Resultado |
|---|---|
| `python -m pytest tests/test_fotos_storage_key_unico.py -q -p no:cacheprovider` | **2 passed** |
| `python -m pytest tests/test_fotos.py -q -p no:cacheprovider` | **8 passed** |

Uma primeira tentativa na imagem falhou por configuração do container: o arquivo de env temporário saiu com as chaves em uma linha só, e a aplicação caiu em `127.0.0.1:5432`. Não era problema do teste. Corrigido e repetido.

## Não rodado

- **`test_fotos_lacunas.py` na imagem:** não rodou nela, só no host. A mudança é no helper compartilhado, então vale rodar também lá na próxima passada em container.
- **Suíte completa:** não rodou. Esta tarefa cobre só a falha 1. A falha 2 (`test_rfo_contexto.py`, WeasyPrint sem Pango no host) continua aberta, como registrado em `suite-completa-backend.md`.
- **Frontend:** não tocado. `npm run lint` e `npm run build` não se aplicam.
- **Teste novo:** nenhum foi criado. A regressão é coberta pelo próprio `test_fotos_storage_key_unico.py`, cuja ordem (síncrono antes de assíncrono) reproduz a falha. Se o helper voltar a usar `asyncio.run`, o teste falha.

## Efeitos colaterais dos testes

- Os testes de fotos usam o bucket padrão do MinIO (`relatorios-prediais`), como já faziam antes. Objetos de upload podem ficar no bucket, porque a limpeza remove a linha do banco e não o objeto no storage. Isso é comportamento existente da suíte, não foi alterado aqui.

## Para o fechamento de lote

- **T136 / R-14:** o item 1 da falha da suíte está resolvido. A suíte completa continua incompleta (falha 2 e 18 arquivos não rodados), então R-14 segue aberto.
- **Proposta de convenção de teste:** todo helper síncrono de limpeza usado por teste de banco deve criar um loop próprio sem `asyncio.run`. Já existe em `test_visitas.py` e `test_fotos.py`. Vale generalizar, por exemplo para `test_contratos.py::_cleanup_contrato` e `test_responsaveis.py::_cleanup_responsavel`, que também usam `asyncio.run` ou padrão parecido. Não foi alterado nesta tarefa.
- **Divergência de ID:** o prompt pedia `Refs T136` no commit. A branch e o backlog desta execução são T137, por isso o commit usa `Refs T137`. Confirmar no fechamento.
- **`riscos.md`:** R-14 pode receber a nota de que a causa da falha 1 foi confirmada e corrigida.
