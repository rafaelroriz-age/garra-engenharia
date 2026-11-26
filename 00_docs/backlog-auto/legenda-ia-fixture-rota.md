# Fixture `rota` da legenda IA: releitura com trava não mockada

Refs R-19. Continuação de [suite-completa-pos-lote-n.md](suite-completa-pos-lote-n.md), item 1 de "Falhas e correções propostas".

## Causa (confirmada no código atual)

- `gerar_legenda_ia` (`04_backend/app/services/foto_service.py:280`) relê a foto com `foto_repository.get_by_id_para_atualizacao` (`SELECT ... FOR UPDATE`, R-30), dentro de `registrar_com_foto_travada`.
- A fixture `rota` em `04_backend/tests/test_legenda_ia_limites.py` substituía só `foto_repository.get_by_id`. A releitura caía na sessão falsa, devolvia `None` e a rota respondia 404.
- `test_legenda_ia_retry_after.py` reutiliza essa fixture (`from tests.test_legenda_ia_limites import rota`), então herda a falha.

## Alteração

Um arquivo de teste alterado: `04_backend/tests/test_legenda_ia_limites.py`. Na fixture `rota`, mais uma linha de `monkeypatch`, com o mesmo `buscar_foto` (a releitura passa a usar o dicionário `fotos` da fixture):

```python
monkeypatch.setattr(foto_service.foto_repository, "get_by_id_para_atualizacao", buscar_foto)
```

Nenhuma asserção foi alterada e nenhum código de produto foi tocado.

## Comandos e resultados

Ambiente: venv `04_backend/.venv` (o do checkout principal), PostgreSQL do `05_infra/docker-compose.yml` no ar em `127.0.0.1:5433` (container `garra-postgres`, já existente; não foi criado nem removido nada), `POSTGRES_DB=garra_engenharia_test`.

| Comando | Resultado |
|---|---|
| `alembic upgrade head` | aplicado sem erro |
| `pytest tests/test_legenda_ia_limites.py -q` | **54 passed** (antes: 10 falhas com 404) |
| `pytest tests/test_legenda_ia_retry_after.py -q` | **2 passed** (antes: 1 falha) |
| `ruff check .` (04_backend) | **All checks passed!** |

Os 11 testes reportados como falhos agora passam.

## Suíte completa (checklist do PR)

Rodada em um processo por arquivo (`tests/test_*.py`, 83 arquivos), para não estourar a memória da máquina, em segundo plano (`run_suite.sh`, log fora do repositório). Total: **999 passed, 6 failed** (mais skips e xfails informados pelo pytest). Os arquivos com falha:

| Arquivo | Resultado na rodada | Situação |
|---|---|---|
| `tests/test_edificacoes.py` | 1 failed, 6 passed | `test_listar_edificacoes_paginado`: a edificação criada não cai na página 1 (`page_size=20`). O banco `garra_engenharia_test` tem 51 linhas em `edificacoes` acumuladas entre rodadas, e os testes não limpam o banco. Falha dependente de estado. Não relacionada à fixture alterada. |
| `tests/test_snapshot.py` | 1 failed, 10 passed | `test_coleta_contem_rotas_esperadas`: `next(...)` não acha a edificação com o prefixo na lista `page_size=100`; o `StopIteration` dentro de corrotina vira `RuntimeError`. Mesma causa provável do item anterior (dados acumulados no banco). Reproduzida isoladamente com `-k coleta`. |
| `tests/test_legenda_ia_deepseek.py` | 4 failed, 41 passed (rodada da suíte) | Passou isolado depois (`45 passed`). Falha instável, dependente de ordem ou estado. |

Não foi possível confirmar a causa dos dois primeiros com banco limpo: criar outro banco de teste não foi feito para não mexer no ambiente. Nenhum dos três importa `test_legenda_ia_limites.py`; só `test_legenda_ia_retry_after.py` importa, e ele passa.

Não foi verificado se essas falhas já existiam em `main` antes desta alteração: o worktree não permite checkout de `main`. A alteração de uma linha na fixture não toca nos três arquivos.

Sugestão para o integrador: abrir item para isolar o banco de teste (limpeza por teste ou banco descartável por execução), o que resolve as falhas dependentes de estado. Nenhum código de produto foi alterado.

## Decisões propostas e pendências para o integrador

- Nenhuma decisão nova. O fechamento de lote deve marcar o item 1 de `suite-completa-pos-lote-n.md` como resolvido e apontar este doc.
- O `pytest --maxfail=1` do CI deixa de quebrar nesses dois arquivos com esta alteração.
- Não foi tocado: `BACKLOG.md`, `00_docs/projeto/*`, MinIO, imagens Docker, `01_output-context/`.
