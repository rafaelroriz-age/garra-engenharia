# Desempate por id nas listagens restantes (R-34, DEC-75 proposta)

- **Origem:** R-34; [paginacao-desempate.md](paginacao-desempate.md) (T168) cobriu edificações e contratos. DEC-75 (proposta) registra que as demais listagens não tinham sido auditadas.
- **Branch:** `worktree-backlog-T172`, a partir de `main` (2091e01, fast-forward).

## Mudanças (04_backend/)

Colunas de ordenação não únicas ganharam `id` como último critério. Filtros, schemas e contratos da API não mudaram. Nenhuma migration.

| Arquivo | Consulta | Critério anterior → novo |
|---|---|---|
| `app/api/v1/responsaveis.py` | listagem de responsáveis | `nome` → `nome, id` |
| `app/repositories/visita_repository.py` | `list_mao_obra` | `funcao` → `funcao, id` |
| `app/repositories/visita_repository.py` | `list_medicoes` | `descricao` → `descricao, id` |
| `app/repositories/ocorrencia_repository.py` | `list_by_inspecao`, `list_all_by_inspecao` | `seq_numero` → `seq_numero, id` |
| `app/services/portal_service.py` | contratos do acompanhamento | `created_at desc` → `created_at desc, id desc` |
| `app/services/portal_service.py` | visitas do portal (várias inspeções) | `seq_numero` → `seq_numero, id` |
| `app/services/portal_service.py` | ocorrências do portal (várias inspeções) | `seq_numero` → `seq_numero, id` |
| `app/services/portal_service.py` | relatórios do portal | `emitido_em desc nullslast, versao` → `+ id` |
| `app/services/relatorio_service.py` | versões emitidas | `emitido_em, tipo, versao desc` → `+ id` |
| `app/services/legenda_ia/contexto.py` | NBRs do contrato | `codigo_nbr` → `codigo_nbr, id` |
| `app/services/report_generator/rfo_contexto.py` | executores | `razao_social` → `(razao_social, str(id))` |
| `app/services/report_generator/rfo_contexto.py` | NBRs | `codigo_nbr` → `(codigo_nbr, str(id))` |
| `app/services/report_generator/rfo_contexto.py` | ocorrências | `seq_numero` → `(seq_numero, str(id))` |
| `app/services/report_generator/vistoria_cautelar_contexto.py` | grupos por sistema | `(ordem, nome)` → `+ str(sistema_id)` |
| `app/services/report_generator/vistoria_cautelar_contexto.py` | ocorrências | `seq_numero` → `(seq_numero, str(id))` |
| `app/services/report_generator/vistoria_residencial_contexto.py` | ocorrências | `seq_numero` → `(seq_numero, str(id))` |
| `app/services/report_generator/ltip_contexto.py` | NBRs | `codigo_nbr` → `(codigo_nbr, str(id))` |

Sem mudança, com motivo:
- `visita_repository` / `portal_service` por `Visita.seq_numero` **dentro de uma inspeção**: `UNIQUE(inspecao_id, seq_numero)` (migration `e5a1c3f7b9d2`) já garante desempate. `inspecao_repository.py:24` e `rfo_contexto.py:175` ordenam visitas de uma só inspeção, então também estão cobertos.
- `portal_service.py` `Edificacao.nome, id`: já tinha `id` (T168).
- `relatorio_service.py` `Foto.storage_key, id`: já tinha `id`.
- `ltip_pipeline.py` `_chave_ordem` / `rfip_pipeline.py`: ordenam dicts, com chave `(ordem, subsistema, seq_numero)`. Ocorrência não tem unicidade de `seq_numero`, então pode haver empate. **Não alterado**: o dict normalizado não garante `id` nas chaves (precisaria conferir `_normalizar_ocorrencia`). Pendência.
- `ltip_pipeline.py:189` sistemas: `posicao[nome]`, mapa por nome, sem empate possível. Não alterado.
- `scripts/` (benchmark, exportar dataset, avaliar): fora do escopo de listagem/relatório. Não alterados.

## Teste novo

`04_backend/tests/test_ordenacao_desempate_listas.py`: 3 testes (responsáveis via endpoint; `list_mao_obra`; `list_medicoes`) com marcador único por execução, conferência de ordem por `id` nos empates e limpeza só do que criou.

**Antes da correção** (`pytest tests/test_ordenacao_desempate_listas.py`): 3 failed. Exemplo: `AssertionError: desempate por id deve deixar a ordem crescente de id` em `list_medicoes`, por ordem de inserção/heap, não por id.

**Depois da correção**: `3 passed, 6 warnings in 53.19s`.

Cobertura não incluída no teste novo: ocorrências, portal, relatórios, contexto da legenda IA e os contextos de relatório. Esses dependem dos testes existentes, listados abaixo.

## Ambiente e comandos

- PostgreSQL: `garra-postgres` ativo em `localhost:5433`, banco `garra_engenharia_test`. Variáveis passadas por linha de comando (senha lida de `.env` do checkout principal, não impressa). Nenhum `.env` exportado inteiro.
- `LEGENDA_IA_PROVEDOR=fake`.
- Venv: `04_backend/.venv` do checkout principal (o worktree não tem).
- `alembic upgrade head` no banco de teste: executado, sem erro.
- Execução: um arquivo por vez, sequencial, via script em `$CLAUDE_JOB_DIR/tmp/run_suite.sh`.

### Resultados

| Arquivo | Resultado |
|---|---|
| `tests/test_ordenacao_desempate_listas.py` | 3 passed |
| `tests/test_responsaveis.py` | 6 passed |
| `tests/test_responsaveis_update.py` | 11 passed |
| `tests/test_visitas.py` | 6 passed |
| `tests/test_visitas_lacunas.py` | 28 passed, 1 xfailed |

**Não rodados.** A execução em background foi interrompida pelo sistema (pressão de memória, "killed"). Por instrução, não foi reiniciada automaticamente:

- `tests/test_ocorrencias_regras.py`, `test_ocorrencias_dashboard.py`, `test_ocorrencias_prioridade.py`
- `tests/test_portal_cliente.py`, `test_portal_versoes_relatorio.py`
- `tests/test_relatorios_rfo_api.py`, `test_relatorio_unicidade.py`
- `tests/test_rfo_contexto.py`, `test_vistoria_cautelar_contexto.py`, `test_vistoria_residencial_contexto.py`, `test_ltip_rfip_contexto.py`
- `tests/test_legenda_ia_contexto.py`, `test_legenda_relatorio.py`
- `ruff check .`

## Decisões propostas (para DEC-75, não registradas em 00_docs/projeto/)

- **Proposta:** toda listagem ordenada por coluna não única desempata por `id` como último critério. Consultas com `seq_numero` unicamente garantido dentro da inspeção (`visitas`) ficam como estão.

## Para o fechamento de lote

- Atualizar `decisoes.md` com a DEC-75 se aceita.
- Decidir a pendência de `ltip_pipeline`/`rfip_pipeline` (`_chave_ordem`).
- Rodar os testes não executados e `ruff check .` antes de fechar R-34.
