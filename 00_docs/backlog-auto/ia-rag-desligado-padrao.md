# T118 · RAG da legenda IA desligado por padrão (R-21, R-27)

- **Tarefa:** T118 (BACKLOG.md, Bloco I) · **Papel:** Engenheiro Backend · **Riscos:** R-21, R-27
- **Branch:** `worktree-backlog-T118`, sem push.

## Mudança de padrão

`LEGENDA_IA_RAG_ATIVO` passa de `true` para `false` nos pontos abaixo. Cada um recebeu comentário curto citando R-21 e como ligar (`LEGENDA_IA_RAG_ATIVO=true`).

| Arquivo | Antes | Depois |
|---|---|---|
| `04_backend/app/core/config.py` (`legenda_ia_rag_ativo`) | `True` | `False` |
| `04_backend/.env.example` | `true` | `false` |
| `05_infra/.env.example` | `true` | `false` |
| `05_infra/.env.render.example` | `true` | `false` |
| `05_infra/docker-compose.yml` (fallback) | `${LEGENDA_IA_RAG_ATIVO:-true}` | `${LEGENDA_IA_RAG_ATIVO:-false}` |

Busca por `RAG_ATIVO` e `rag_ativo` no repositório (yml, yaml, example, py, md) não achou outro lugar com o padrão `true`. Não há compose de produção separado: o `docker-compose.yml` é o único.

### Testes

Em `04_backend/tests/test_legenda_ia_recuperacao.py`:
- `test_rag_ligado_envia_exemplos_e_muda_a_chave_de_cache` agora liga o RAG explicitamente (`LEGENDA_IA_RAG_ATIVO=true`, com `get_settings.cache_clear()`) antes da primeira geração.
- `test_config_padrao_do_rag` espera `False` no padrão e confirma que `true` e `false` por env são aceitos.

Não houve alteração em `foto_service.py` nem em `recuperacao.py`.

## Pendências fora do toca (só registradas, não editadas)

- `04_backend/README.md:186` ainda diz "`LEGENDA_IA_RAG_ATIVO` (`true`)".
- `05_infra/README.md:120` ainda diz "padrão `true`".
- `05_infra/README.md:270` diz que o `.env.render.example` "ainda traz `LEGENDA_IA_RAG_ATIVO=true`". Isso deixou de ser verdade com esta mudança.
- `00_docs/backlog-auto/ia-rag-fts.md:95` também cita padrão `true`.
- `00_docs/projeto/riscos.md` (R-27, linhas 343–346) descreve o `.env.render.example` com `true`. Atualizar no fechamento de lote, se o integrador concordar.

## Decisão proposta (não registrada em decisoes.md)

**Proposta:** padrão de `LEGENDA_IA_RAG_ATIVO` = `false` em código, exemplos e compose, até a decisão de LGPD sobre o envio de texto de outros clientes ao provedor de IA (R-21, DEC-53 P2/P3).

**Consequência:** sem a variável definida, a legenda IA segue sem few-shots e sem referências, só com o `system` fixo. Ligar exige ação explícita por ambiente.

## Ponto de atenção para uma pessoa

**O valor definido no painel do Render prevalece sobre o padrão.** Se o painel ainda tiver `LEGENDA_IA_RAG_ATIVO=true`, a mudança de código não protege produção. Conferir no painel e definir `false` (ver `golive-backend.md` §5 e R-27). Esta mudança não foi validada no Render real.

## Verificação

Comandos a partir de `04_backend`, com `POSTGRES_DB=garra_engenharia_test`:

- `alembic upgrade head`: **falhou** com `ConnectionResetError: [WinError 64] O nome da rede especificado não está mais disponível` seguido de `asyncpg ConnectionDoesNotExistError`. Repetido após 5 s, falhou do mesmo jeito. O container `garra-postgres` aparece como `healthy` em `127.0.0.1:5433`, e a porta aceita conexão TCP. A falha ocorre no cliente asyncpg, e não há erro de autenticação. Como o teste de conexão direta com credenciais de exemplo não autenticou, não foi possível validar o banco por conta própria.
- `pytest tests/test_legenda_ia_recuperacao.py -q`: **8 passed, 1 failed, 4 errors** (47 s na última rodada). Pelos tracebacks, as falhas e erros são de conexão com o PostgreSQL (`ConnectionDoesNotExistError`), não de asserção. Os testes que falharam ou deram erro: `test_ingestao_idempotente_por_hash` (falha) e `test_busca_devolve_aprovada_parecida_e_ignora_rascunho_e_a_propria_foto`, `test_busca_respeita_k_e_corte_de_tamanho`, `test_rag_ligado_envia_exemplos_e_muda_a_chave_de_cache`, `test_rag_desligado_nao_consulta` (erros de fixture/conexão). **Status: não validado contra o banco.** Os testes de RAG que dependem do banco precisam ser rerodados por uma pessoa.
- `ruff check .` (em `04_backend`): **All checks passed!**

Não foram rodados `npm`, Playwright nem build, porque a mudança não toca o frontend. Nenhum container foi derrubado nem removido: a verificação só usou o PostgreSQL já em execução.

## Para o fechamento de lote

- Atualizar `BACKLOG.md` (T118 → done) e `status.md`, conforme o integrador.
- Registrar a decisão proposta acima em `decisoes.md`, se aprovada.
- Revisar R-21 e R-27 em `riscos.md` após a conferência no painel do Render.
- Corrigir os READMEs citados acima (fora do toca desta tarefa).
- Rerodar `pytest tests/test_legenda_ia_recuperacao.py` com o banco acessível.
