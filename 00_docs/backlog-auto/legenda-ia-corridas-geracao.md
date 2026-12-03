# Corridas de `gerar_legenda_ia` com aprovação e remoção (T149)

Data: 2026-11-25 · Base: seção "corridas que continuam" de
[foto-aprovacao-trava-linha.md](foto-aprovacao-trava-linha.md) e DEC-42 B.
O commit usa a referência `T145` (tarefa de origem), como pede o texto da T149.

## O que mudou

- `04_backend/app/services/foto_service.py`, `gerar_legenda_ia`: depois da resposta do provedor, da
  falha dele ou do acerto de cache, a foto é relida com `get_by_id_para_atualizacao`
  (`FOR UPDATE` + `populate_existing`) antes de inserir em `chamadas_ia`. A invalidação passa a valer
  sobre o estado atual. A trava dura até o commit; não há trava durante a chamada externa.
- A trava vem antes do `INSERT` em `chamadas_ia`: a FK `foto_id` exige a linha.
- `04_backend/tests/test_legenda_ia_corridas.py` (novo, 6 testes): o cliente falso aprova ou remove em
  outra sessão dentro de `gerar_legenda`; no cache, a ação roda logo após `buscar_em_cache`. As
  conexões de teste têm `lock_timeout` de 5 s, então uma trava mantida durante a chamada faria falhar.
- Sem migration, sem variável de ambiente, sem mudança no repository. `legenda` segue intocada.

## Comportamento

| Durante a geração | Antes | Depois |
|---|---|---|
| Outra sessão aprova (provedor ou cache) | Foto continua `aprovada` com a sugestão nova | `rascunho`, sem `aprovado_por_id`/`aprovado_em`; `legenda` aprovada preservada |
| Foto removida, provedor responde ou cache acerta | `IntegrityError` na FK (500) | 404 `foto-nao-encontrada`; chamada gravada com `foto_id` nulo (custo e resposta mantidos) |
| Foto removida e provedor falha | `IntegrityError` na FK (500), erro sem registro | 404 `foto-nao-encontrada`; chamada gravada com `sucesso=false`, `erro_tipo` do provedor e `foto_id` nulo |
| Provedor falha, foto existe | Erro do provedor | Sem mudança |

## Testes e comandos

A partir de `04_backend` do worktree, venv `04_backend/.venv` do checkout principal, variáveis
`POSTGRES_*`, `MINIO_*` e `JWT_*` de `05_infra/.env`, host `127.0.0.1:5433`,
`POSTGRES_DB=garra_engenharia_test`. Um arquivo por vez, `pytest -q -p no:warnings`.

| Comando | Resultado |
|---|---|
| `alembic upgrade head` / `current` | `d3e7a1c5f9b2 (head)` |
| `test_legenda_ia_corridas.py` antes da correção | `5 failed, 1 passed` (2 ficaram `aprovada`; 3 com `ForeignKeyViolationError`) |
| `test_legenda_ia_corridas.py`, duas vezes | `6 passed` e `6 passed` (repetido após o `ruff --fix`: `6 passed` e `6 passed`) |
| `test_legenda_ia_endpoints.py` | `14 passed` |
| `test_legenda_ia_aprovacao.py` | `6 passed` |
| `test_legenda_ia_telemetria.py` | `14 passed` |
| `test_foto_aprovacao_concorrencia.py` | `4 passed` |
| `test_seguranca_legenda_ia.py` | `19 passed` |
| `ruff check .` | 1 erro de ordem de import no teste novo, corrigido com `--fix`; depois `All checks passed!` |

Não rodaram: o resto da suíte do backend. `npm run lint`/`build` não se aplicam.

## Limitações (leitura de código, não testadas)

- Modo imagem: se a remoção apagar o objeto antes de `storage.download`, a resposta é 422
  `storage-key-inexistente`, não 404. O provedor não é chamado, então não há custo a registrar.
- A sugestão é gerada com o contexto lido antes da chamada. A geração concorrente com outra geração da
  mesma foto continua em "a última vence".
- A aprovação que chega durante a geração é desfeita sem aviso ao auditor: a resposta da aprovação dele
  é de sucesso e a foto volta a `rascunho` em seguida.

## A levar para `00_docs/` no fechamento de lote

- `riscos.md`, R-30: as duas corridas de `gerar_legenda_ia` estão corrigidas e testadas.
- Backlog: T149 concluída. Avaliar se o aviso ao auditor (última limitação) merece tarefa; a T150
  trata de assunto próximo.
- Nenhuma decisão nova: a correção aplica DEC-42 B.
