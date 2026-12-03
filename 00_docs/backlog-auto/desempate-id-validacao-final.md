# Validação final do desempate por id (R-34, DEC-75 proposta)

Só validação: nenhum código ou teste foi alterado. Origem: status.md 0.19(c); Docs [ordenacao-desempate-listas.md](ordenacao-desempate-listas.md) (T172) e [chave-ordem-desempate.md](chave-ordem-desempate.md).

## Levantamento

- Commits: `9ec0c00` (T172, 17 consultas em `responsaveis.py`, `visita_repository.py`, `ocorrencia_repository.py`, `portal_service.py`, `relatorio_service.py`, `legenda_ia/contexto.py` e contextos de relatório) e `6502d34` (`_chave_ordem` de LTIP/RFIP + `test_chave_ordem_desempate.py`).
- Os 13 arquivos pendentes da T172 são os listados em "Não rodados" de `ordenacao-desempate-listas.md`.
- `chave-ordem-desempate.md` já registra os 13 como passados numa execução anterior. Esta é uma segunda execução independente.

## Ambiente

PostgreSQL `garra-postgres` já no ar em `localhost:5433` (nada subido, nada a derrubar), banco `garra_engenharia_test`, `alembic upgrade head` sem erro, `LEGENDA_IA_PROVEDOR=fake`, só variáveis `POSTGRES_*`/`MINIO_*`/`JWT_*` exportadas, venv do checkout principal. Um arquivo por vez, `pytest <arquivo> -x -q`. `pytest-timeout` não está instalado, então `--timeout=180` não foi usado. WeasyPrint só roda em container: não exercitado.

## Resultados

| Arquivo | Comando | Resultado |
|---|---|---|
| test_ocorrencias_regras.py | `pytest tests/test_ocorrencias_regras.py -x` | 13 passed (284 s) |
| test_ocorrencias_dashboard.py | idem | 3 passed (83 s) |
| test_ocorrencias_prioridade.py | idem | 5 passed (124 s) |
| test_portal_cliente.py | idem | 7 passed (163 s) |
| test_portal_versoes_relatorio.py | idem | 18 passed (353 s) |
| test_relatorios_rfo_api.py | idem | 13 passed (198 s) |
| test_relatorio_unicidade.py | idem | 4 passed (69 s) |
| test_rfo_contexto.py | idem | 7 passed (91 s) |
| test_vistoria_cautelar_contexto.py | idem | 13 passed (137 s) |
| test_vistoria_residencial_contexto.py | idem | 17 passed (140 s) |
| test_ltip_rfip_contexto.py | idem | **não concluiu nesta execução** |
| test_legenda_ia_contexto.py | idem | **não rodou nesta execução** |
| test_legenda_relatorio.py | idem | **não rodou nesta execução** |
| (04_backend) | `ruff check .` | All checks passed! |

A execução em background foi encerrada pelo sistema por pouca memória durante `test_ltip_rfip_contexto.py` (sem falha de teste). Por instrução, não foi reiniciada. Os 3 arquivos acima ficam sem confirmação nesta rodada; a rodada anterior (`chave-ordem-desempate.md`) os registra como passados (16, 12 e 8 testes).

## Falhas

Nenhuma falha de teste. Nenhuma ligada ao desempate.

## Pendências observadas (sem alteração)

- `contexto_comum.py:183` `ocorrencias_ctx` ordena só por `seq_numero` (sem `id`); `rfo_contexto.py:175` ordena visitas só por `seq_numero` (coberto por `UNIQUE(inspecao_id, seq_numero)`). Proposta: acrescentar `str(o.id)` no primeiro, como em `rfo_contexto.py:176`.

## Decisão proposta

- Aceitar DEC-75 (listagens com coluna não única desempatam por `id`), com a ressalva acima, no fechamento de lote. Não registrada em `decisoes.md`.
