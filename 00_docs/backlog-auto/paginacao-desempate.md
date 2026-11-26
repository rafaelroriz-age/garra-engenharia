# Paginação com desempate por id (R-34)

Tarefa: desempatar por `id` as listagens paginadas de edificações e contratos, e a listagem do portal, que ordenavam só por coluna não única.

## O que mudou

| Arquivo | Mudança |
|---|---|
| `04_backend/app/repositories/edificacao_repository.py` | `list_paginated`: `order_by(Edificacao.nome)` → `order_by(Edificacao.nome, Edificacao.id)` |
| `04_backend/app/repositories/contrato_repository.py` | `list_paginated`: `order_by(Contrato.numero)` → `order_by(Contrato.numero, Contrato.id)` |
| `04_backend/app/services/portal_service.py` | `listar_edificacoes`: `order_by(Edificacao.nome)` → `order_by(Edificacao.nome, Edificacao.id)` |
| `04_backend/tests/test_paginacao_desempate.py` | Teste novo (3 casos) |
| `00_docs/backlog-auto/paginacao-desempate.md` | Este registro |

Filtros, contratos da API, schemas e migrations: não alterados.

Confirmação do modelo: `Contrato.numero` é `String, nullable=False`, sem `unique` (`04_backend/app/models/contrato.py:39`). `Edificacao.nome` também não é único (`04_backend/app/models/edificacao.py:25`).

## Teste novo

`04_backend/tests/test_paginacao_desempate.py`:

- `test_listar_edificacoes_com_nome_repetido_percorre_sem_repetir_nem_omitir`: 8 edificações com o mesmo nome (marcador único por execução, filtro `nome=`); percorre com `page_size=1`; confere total, ausência de repetição, conjunto completo e ordem crescente de id.
- `test_listar_contratos_com_numero_repetido_percorre_sem_repetir_nem_omitir`: 8 contratos com o mesmo `numero` (filtro por `tipo_servico` com marcador único); mesmas verificações.
- `test_portal_listar_edificacoes_com_nome_repetido_ordena_por_id`: mesmo cenário pelo portal do contratante; confere conjunto, ausência de repetição e ordem crescente de id.

O fixture apaga somente os registros que criou (contratos, edificações, responsáveis e usuários do cenário).

## Ambiente

- PostgreSQL: `05_infra/docker-compose.yml`, container `garra-postgres`, `localhost:5433`, no ar.
- Banco: `garra_engenharia_test` (já existia), `alembic upgrade head` executado nele antes dos testes (exit 0).
- Variáveis de ambiente apenas para a execução: `POSTGRES_DB=garra_engenharia_test`, `POSTGRES_PORT=5433`, `LEGENDA_IA_PROVEDOR=fake`, e `POSTGRES_PASSWORD` lida do `.env` do checkout principal. O `.env` não foi exportado inteiro nem commitado.
- Venv: `04_backend/.venv` do checkout principal (o worktree não tem venv nem `.env`).
- Observação: a configuração padrão (sem as variáveis acima) aponta para `garra_engenharia` na porta 5432, o banco de dev. Os comandos desta tarefa não usaram esse banco.

## Antes da correção (teste novo contra o `order_by` antigo)

Comando: `python -m pytest tests/test_paginacao_desempate.py`

```
FAILED tests/test_paginacao_desempate.py::test_listar_edificacoes_com_nome_repetido_percorre_sem_repetir_nem_omitir
FAILED tests/test_paginacao_desempate.py::test_listar_contratos_com_numero_repetido_percorre_sem_repetir_nem_omitir
2 failed, 1 passed in 131.15s
E       AssertionError: registro repetido entre páginas
E       assert 6 == 8
```

Na listagem de contratos, a paginação com `page_size=1` devolveu 8 itens com apenas 6 ids distintos: 2 repetidos e a leitura incompleta. Na listagem de edificações, o mesmo tipo de falha.

O teste do portal passou nessa execução antes da correção. O empate no `DISTINCT ... ORDER BY nome` não se repetiu com esses dados; o caso permanece coberto como regressão, mas não reproduziu o defeito nesta rodada. Não há garantia de falha determinística para ele.

## Depois da correção: resultados

Execução sequencial, um arquivo por vez, a partir de `04_backend/`:

| Comando | Resultado |
|---|---|
| `python -m pytest tests/test_paginacao_desempate.py` | 3 passed (82 s) |
| `python -m pytest tests/test_edificacoes.py` | 7 passed (97 s) |
| `python -m pytest tests/test_contratos.py` | 6 passed (161 s) |
| `python -m pytest tests/test_portal_cliente.py` | 5 passed, **2 failed** (174 s) |
| `python -m ruff check .` | All checks passed! |

### Falhas em `test_portal_cliente.py` (não relacionadas à mudança)

- `test_download_docx_inexistente_retorna_404`
- `test_download_de_relatorio_de_outro_contratante_retorna_404`

Causa observada no log: `botocore.exceptions.ClientError: An error occurred (403) when calling the HeadBucket operation: Forbidden`. A rota de download consulta o bucket do MinIO, que não autoriza a checagem neste ambiente. Essas rotas não passam pelos três `order_by` alterados. Não verifiquei o comportamento no código pré-correção, então a afirmação de que a falha é anterior à mudança é inferência pelo erro S3, não execução comparativa. Para fechar isso: rodar esses dois testes no commit anterior (`55c2c88`/`ffc5309`) ou corrigir o acesso ao MinIO do ambiente de teste. Ambos ficam fora desta tarefa.

## Propostas (não aplicadas em `00_docs/projeto/`)

- Proposta de regra de código: toda listagem paginada deve ordenar por coluna única como desempate (`id`). Hoje o padrão do projeto não está documentado. Sugiro registrar em `00_docs/projeto/decisoes.md` no fechamento de lote, como decisão nova.
- Sugestão de ajuste no fechamento: verificar a infraestrutura de MinIO do ambiente de teste (ver `00_docs/backlog-auto/habilitar-minio.md`), que é a causa das duas falhas de download.

## Limites

- Nenhum push feito; branch do worktree apenas.
- Não foram editados `00_docs/projeto/`, `BACKLOG.md` nem os arquivos de status.
- `01_output-context/` não foi tocado.
