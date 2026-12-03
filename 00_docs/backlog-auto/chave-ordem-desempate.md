# Desempate em `_chave_ordem` (LTIP/RFIP) — R-34

Pendência herdada da T172 (`ordenacao-desempate-listas.md`, DEC-75 proposta).

## Fatos

- `04_backend/app/services/report_generator/ltip_pipeline.py::_chave_ordem` ordenava por `(subsistema_ordem, subsistema, seq_numero or 0)`. Empates dependiam da ordem de entrada.
- `rfip_pipeline.py` importa a mesma função (`sistema["ocorrencias"].sort(key=_chave_ordem)`), então a correção cobre os dois.
- O dict de ocorrência montado por `contexto_comum.ocorrencia_ctx` **carrega `id`** (`str(oc.id)`). Mas chamadores que passam dicts à mão (testes, fixtures) podem não trazê-lo.
- Contrato do contexto de template e `layout.json`: inalterados.

## Correção

`_chave_ordem` agora termina com `(…, str(id or ""), str(descricao or ""), str(localizacao or ""))`. `id` é o desempate principal; descrição e localização só valem para dict sem `id` (**limitação**: se dois dicts sem `id` tiverem os mesmos três campos, são idênticos para o relatório e a ordem entre eles é irrelevante). Ocorrências já distintas pelos três primeiros elementos mantêm a ordem (RN-11).

## Teste novo

`04_backend/tests/test_chave_ordem_desempate.py` (3 testes, sem banco): permutações com mesmo subsistema/`seq_numero`; ordem de distintas preservada; dict sem `id`.

- Antes da correção: `2 failed, 1 passed` (ordem dependia da entrada).
- Depois: `3 passed`.

## Outras ordenações em memória em `app/services/report_generator/` (grep `sort(`/`sorted(`)

- Já com `id` como desempate: `contexto_comum.fotos_ordenadas`, `ltip_contexto` (nbrs), `rfo_contexto` (mao_obra, medicoes, executores, nbrs, ocorrencias), `vistoria_cautelar_contexto`, `vistoria_residencial_contexto`.
- **Mesmo defeito, não editado (fora do Toca):** `contexto_comum.py:183` `ocorrencias_ctx`: `sorted(inspecao.ocorrencias, key=lambda o: o.seq_numero)`, sem `id`. `rfo_contexto.py:175` `sorted(inspecao.visitas, key=seq_numero)` também (se `seq_numero` for único por inspeção, é inócuo). Proposta: acrescentar `str(o.id)` como na linha 176 do `rfo_contexto`.
- `ltip_pipeline.py:189` (`sistemas.sort` por ordem + posição de primeira aparição) é determinístico dado o input.

## Execução dos testes

Ambiente: PostgreSQL de `05_infra` em `localhost:5433` (no ar), banco `garra_engenharia_test`, `alembic upgrade head` ok, `LEGENDA_IA_PROVEDOR=fake`, só variáveis `POSTGRES_*`/`MINIO_*`/`JWT_*` do `.env` exportadas, venv do checkout principal, um arquivo de cada vez com `--timeout=600`.

| Arquivo | Resultado |
|---|---|
| `test_chave_ordem_desempate.py` | 3 passed |
| `test_ordenacao_desempate_listas.py` | 3 passed |
| `test_ltip_rfip_contexto.py` | 16 passed |
| `test_ocorrencias_regras.py` | 13 passed |
| `test_ocorrencias_dashboard.py` | 3 passed |
| `test_ocorrencias_prioridade.py` | 5 passed |
| `test_portal_cliente.py` | 7 passed |
| `test_portal_versoes_relatorio.py` | 18 passed |
| `test_relatorios_rfo_api.py` | 13 passed |
| `test_relatorio_unicidade.py` | 4 passed |
| `test_rfo_contexto.py` | 7 passed |
| `test_vistoria_cautelar_contexto.py` | 13 passed |
| `test_vistoria_residencial_contexto.py` | 17 passed |
| `test_legenda_ia_contexto.py` | 12 passed |
| `test_legenda_relatorio.py` | 8 passed |

`ruff check .` em `04_backend`: `All checks passed!`. Os 13 arquivos que a T172 deixou por rodar passaram todos.

Notas: `pytest-timeout` não está instalado no venv (`--timeout` falha); não houve travamento. Testes que exigem WeasyPrint (PDF) só rodam em container e não foram exercitados. Nenhum container criado; o banco `garra_engenharia_test` já existia.
