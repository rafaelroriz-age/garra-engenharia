# Trava de linha entre aprovar e remover foto (R-30)

Data: 2026-11-25 · Base: R-30 em [riscos.md](../projeto/riscos.md),
[seg-ia-06-remocao-foto-aprovada.md](seg-ia-06-remocao-foto-aprovada.md) (limitação 3).

## O que mudou

- `04_backend/app/repositories/foto_repository.py`: `get_by_id_para_atualizacao`, com
  `SELECT ... FOR UPDATE` e `populate_existing=True` (a foto já carregada na sessão recebe a versão
  lida sob a trava). `Foto` só tem relações lazy, então a consulta não tem JOIN.
- `04_backend/app/services/foto_service.py`: `remover` e `atualizar` usam essa leitura. A trava vai da
  leitura até o commit; nas recusas (403, 404, 422), até o fechamento da sessão da requisição.
- `04_backend/tests/test_foto_aprovacao_concorrencia.py` (novo): 4 testes, conexões próprias, storage
  falso, `lock_timeout` de 10 s e `asyncio.wait_for` de 15 s. Apaga só os 2 usuários e a foto que cria.
- Sem migration, sem variável de ambiente, sem mudança de regra de negócio. A recusa 403 continua antes
  de qualquer efeito no storage.

## Comportamento sob concorrência

| Quem trava primeiro | Resultado do segundo |
|---|---|
| Aprovação | A remoção pelo auxiliar espera, lê `aprovada` e recebe 403; storage e registro intactos |
| Remoção | A aprovação espera e recebe 404 (`foto-nao-encontrada`) |

`remover` mantém a trava durante `storage.delete` (é o que impede a aprovação entre a checagem e a
exclusão). Um storage lento faz esperar as escritas na mesma foto.

## Testes e comandos

A partir de `04_backend` do worktree, com o venv `04_backend/.venv` do checkout principal, as variáveis
`POSTGRES_*`, `MINIO_*` e `JWT_*` carregadas de `05_infra/.env`, `POSTGRES_HOST=127.0.0.1` e
`POSTGRES_DB=garra_engenharia_test` (porta 5433, container já no ar).

| Comando | Resultado |
|---|---|
| `alembic upgrade head` / `alembic current` | sem erro; `d3e7a1c5f9b2 (head)` |
| `pytest tests/test_foto_aprovacao_concorrencia.py -v` | `4 passed, 5 warnings in 10.61s` |
| Mesmo arquivo, sem `with_for_update` e `populate_existing` (temporário, revertido) | `4 failed in 14.69s` |
| `ruff check .` | `All checks passed!` |
| `npm run lint` / `build` | não se aplica (frontend não tocado) |

### Suíte do backend: INCOMPLETA

Um processo `pytest -q -p no:warnings` por arquivo, em sequência (`MINIO_HOST=127.0.0.1`). A tarefa em
segundo plano foi **encerrada pelo Claude Code por falta de memória na máquina** e não foi reiniciada. O
loop sobreviveu como processo órfão; foi encerrado à mão durante `tests/test_rfip_pipeline.py` (cerca de
1 GB de memória livre).

- 58 dos 80 arquivos `tests/test_*.py` terminaram: **692 passed, 2 failed, 8 skipped**.
- Passaram todos os arquivos `test_foto*`, `test_legenda*` e `test_seguranca_legenda_ia.py` (o que
  inclui `test_fotos.py` 8, `test_fotos_lacunas.py` 27, `test_seguranca_legenda_ia.py` 19 e
  `test_legenda_ia_endpoints.py` 14).
- Falhas, com causa **não investigada** e sem execução na base sem a mudança para comparar:
  - `tests/test_edificacoes.py::test_listar_edificacoes_paginado`
  - `tests/test_gabarito.py::test_endpoint_sistemas_prediais_lista_15_com_subsistemas`
- **Não rodaram** (22): `test_rfip_pipeline`, `test_rfip_templates`, `test_rfo_art_execucao`,
  `test_rfo_contexto`, `test_rfo_templates`, `test_rfo_validacao_contexto`, `test_seed_demo`,
  `test_seed_prompt_legenda`, `test_seguranca`, `test_snapshot`, `test_storage`,
  `test_storage_legenda_ia`, `test_storage_local`, `test_visitas`, `test_visitas_lacunas`,
  `test_vistoria_cabecalho_raster`, `test_vistoria_cautelar_contexto`, `test_vistoria_cautelar_pipeline`,
  `test_vistoria_cautelar_templates`, `test_vistoria_residencial_contexto`,
  `test_vistoria_residencial_pipeline`, `test_vistoria_residencial_templates`.

Com `test_rfip_pipeline.py` interrompido, a limpeza das fixtures dele pode não ter rodado em
`garra_engenharia_test` e no MinIO local. Nada foi conferido nem apagado.

## `gerar_legenda_ia`: corridas que continuam (fora do escopo)

Levantadas por **leitura de código, não executadas**. A função lê a foto sem trava, chama o provedor e
grava depois; nenhuma trava foi posta nela.

1. **Aprovação durante a geração, em foto já em `rascunho`:** o objeto na sessão segue `rascunho`, e
   `_invalidar_aprovacao` reatribui os mesmos valores. O SQLAlchemy grava só o que mudou, então a
   sugestão nova é salva e `status_validacao_ia`, `aprovado_por_id` e `aprovado_em` continuam os da
   aprovação concorrente. A foto ficaria `aprovada` com uma `legenda_ia_sugerida` que ninguém aprovou
   (contraria DEC-42 B; `legenda` não é alterada).
2. **Remoção durante a geração:** a gravação posterior não encontra a linha (ou a FK de
   `chamadas_ia.foto_id` falha) e a requisição tende a responder 500.

Correção possível, sem manter trava durante a chamada de IA: reler com `get_by_id_para_atualizacao`
depois da resposta do provedor, antes de gravar.

## Não tratado em R-30

- O auxiliar editar a legenda e depois remover a foto (DEC-69, proposta).
- Excluir a ocorrência desvincular a foto aprovada (depende do dono).
- Painel de IA que não acompanha a edição feita no card (frontend).
- A trava não detecta edição sobre texto desatualizado na tela: serializa as escritas, e a última vence.

## A levar para `00_docs/` no fechamento de lote

- `riscos.md`, R-30: a falta de trava entre aprovar e remover está corrigida; os demais itens seguem.
  Acrescentar as duas corridas de `gerar_legenda_ia` (leitura de código).
- Backlog: avaliar tarefa para essas corridas.
- Nenhuma decisão nova proposta.
