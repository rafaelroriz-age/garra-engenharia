# R-23: reconciliação do status de T84–T89 com os artefatos (T183)

- **Tarefa:** T183, papel Engenheiro DevOps (`.github/agents/devops.agent.md`)
- **Risco:** R-23 em `00_docs/projeto/riscos.md`
- **Data:** 2026-12-03
- **Natureza:** tarefa **documental e de leitura**. **Nenhum teste foi rodado** (nem pytest, ruff, npm, Playwright). Nenhum arquivo de código foi alterado.
- **Escopo de edição:** só este Doc. `riscos.md`, `status.md`, `decisoes.md` e os backlogs não foram editados (fechamento de lote).
- **Ambiente:** o disco do volume temporário do Claude Code (`AppData\Local\Temp`) estava cheio (0 MB livres) durante a sessão. A leitura não foi afetada, mas nada foi gerado em disco além deste arquivo.

## 1. Método

1. `BACKLOG.md` (raiz, após `git merge --no-edit main`): status, `Toca` e `Doc` de T84 a T89.
2. Existência, com `ls`, dos arquivos de `Toca` e `Doc`.
3. Leitura do Doc para verificar se há **resultado real** registrado (saída de comando, contagem, `passed`), não só intenção.
4. `git log --oneline main -- <arquivo>` para confirmar que o commit do Doc está na `main` local.

## 2. Tabela de conciliação

| Tarefa | Status no BACKLOG.md | Doc (`Doc`) | Doc existe e está na `main` | Toca existe | Resultado real no Doc | Conclusão |
|---|---|---|---|---|---|---|
| T84 | `done` | `00_docs/backlog-auto/importar-render.md` | Sim (`69442eb`) | Sim (`05_infra/local/importar-render.ps1`) | Sim: §4.2 com 23 tabelas, `RESULTADO: OK`, 38 s. Falha prévia no alembic registrada em §4.1 | **Consistente** |
| T85 | `done` | `00_docs/backlog-auto/aposentar-render.md` | Sim (`20930f5`) | Parcial: `render.yaml` e `03_frontend/Dockerfile.render` removidos; `04_backend/Dockerfile.render` **existe** | Lint e build verdes. **pytest não verde** (32 failed, 328 errors) e não comparado com a `main` | **Divergente**: ver §3, itens A, B e C |
| T86 | `done` | `00_docs/backlog-auto/e2e-modo-leitura.md` | Sim (`2cdea2f`) | Sim (`03_frontend/e2e/modo-leitura-dec57.spec.ts`, `03_frontend/playwright.modo-leitura.config.ts`) | Sim: §4 com `1 passed (33.3s)`, lint e build verdes | **Consistente**. O "resta a T86" da linha R-23 está **superado** |
| T87 | `done` | `00_docs/backlog-auto/neon-banco.md` | Sim (`7d5c288`) | Sim (`05_infra/local/garra-local.ps1`, `garra-agente.ps1`, `.env.example`, `04_backend/app/core/config.py` com `postgres_ssl`) | Parcial: `test_config_postgres_ssl.py` 5 passed; suíte completa com 65 failed e 229 errors (falta de libpango, ver Doc) | **Consistente** no entregável. Critério "pytest continua verde" **não atendido** (item C) |
| T88 | `done` | `00_docs/backlog-auto/migrar-render-neon.md` | Sim (`57eb1dd`) | Sim (`05_infra/local/importar-render.ps1`) | Sim: três execuções com `OK` (destino vazio, destino migrado, modo local). Caso `DIVERGENTE` não forçado (registrado) | **Consistente** |
| T89 | `done` | `00_docs/backlog-auto/neon-backup.md` | Sim (`8f06e89`) | Sim (`05_infra/local/garra-local.ps1`, `05_infra/README.md`, `00_docs/configuracao.md`) | `ruff` verde. **pytest sem número válido** (wrapper, suíte não rodou por falta de memória e libpango) | **Divergente**: ver §3, item C |

Observação sobre o estado anterior, citado na própria linha R-23: T84 e T86 eram `doing` sem Doc, e T87/T88 estavam fora do `BACKLOG.md`. Hoje as seis tarefas estão no `BACKLOG.md` como `done`, com Doc presente na `main`. Essas duas causas **foram corrigidas**.

## 3. O que ainda diverge

**A. Desativação do sync `main` → `main_back` (T85) não foi feita.** O Pronto da T85 pede que `sync-deploy-branches.yml` "deixa de sincronizar `main_front`/`main_back` (desativado com comentário, não apagado)". O Doc §3 afirma que "o job está em `if: false`", mas o arquivo **não tem `if: false`**. O job `sync` ainda roda em `workflow_run` de CI verde na `main` (condição `github.event.workflow_run.conclusion == 'success'`) e faz merge em `main_back`. O Doc de T85 está, portanto, incorreto neste ponto. Até essa correção, a propagação ainda acontece, e o risco original (código com CI vermelho publicado) fica mitigado só pelo gatilho de CI verde, não pela desativação prometida.

**B. Artefatos do Render ainda presentes no backend e na infra (T85).** O Pronto da T85 manda remover `render.yaml` e os `Dockerfile.render`. Hoje:
- `render.yaml`: removido (ok).
- `03_frontend/Dockerfile.render`: removido (ok).
- `04_backend/Dockerfile.render`: **existe**.
- `04_backend/render-start.sh`, `05_infra/.env.render.example`: existem, não citados no Pronto.
- Referências a `onrender` em `04_backend/app/core/bootstrap.py` e `04_backend/.env.example`.

O Doc §3 afirma "03_frontend/ e 04_backend/: nenhuma referência de deploy restante", o que é **falso** para `04_backend/`. Ou se remove esses arquivos, ou se registra no Doc de T85 a exceção de cada um (por que fica).

**C. Critério "pytest verde" não comprovado (T85, T87, T89).** O Pronto de T85, T87 e T89 pede que `pytest` continue verde. Nenhum desses Docs tem uma execução verde:
- T85: `32 failed, 445 passed, 14 skipped, 7 xfailed, 328 errors`. Causa dominante: asyncpg no loop do Windows e `OSError` do WeasyPrint em venv dentro do OneDrive. A comparação com a `main` não foi feita.
- T87: suíte completa com `65 failed, 229 errors`. Causa: falta da libpango. Não comparada com a `main`.
- T89: sem número válido (wrapper; a suíte não rodou).

Portanto "pytest verde" **não está demonstrado** para essas três tarefas. Isso é um risco de qualidade ainda aberto, separado do status do backlog. Para fechar: rodar pytest com venv fora do OneDrive, confirmar `alembic upgrade head` e comparar com a `main` (é o que o próprio Doc de T85 propõe).

**D. Observação (não é divergência de status).** O banco de dev `garra_engenharia` tem duplicata de versão de relatório que bloqueia a migration `e5a1f0c2b7d4` (T84 §4.1, T86 §5, T88). O Doc de T88 recomenda rodar a checagem de duplicatas antes da importação real. Isso não muda o status, mas segue aberto no ambiente de dev.

## 4. Conclusão sobre R-23

**R-23 não pode ser dado como mitigado por completo.** Os dois problemas que originaram o risco (status `doing` sem Doc e tarefas fora do `BACKLOG.md`) estão **resolvidos**: as seis tarefas T84 a T89 estão `done`, com Doc real na `main` e artefatos existentes. A linha original estava desatualizada em um ponto: "resta a T86" já não vale, porque o Doc de T86 tem saída real (`1 passed`).

Restam três divergências entre o que o status diz e o que o entregável faz: a desativação do sync (A), os artefatos do Render no backend (B) e o pytest verde sem prova (C). Por isso sugiro **rebaixar R-23 para "Em mitigação (resíduo)"** e não fechá-lo, até que A, B e C sejam tratados. Sugestão de severidade: mantém-se Média, porque o item A ainda é protegido pelo gatilho de CI verde, e o item C é só de verificação.

## 5. Redação proposta para `00_docs/projeto/riscos.md` (fechamento de lote)

**Linha R-23 (substituir a coluna de descrição e status):**

> R-23 — Lote de backlog-auto com status divergente do entregue. Causa original (T84/T86 `doing` sem Doc; T87/T88 fora do `BACKLOG.md`) **corrigida**: T84 a T89 estão `done`, com Doc real na `main` (verificado em 2026-12-03, T183). Resíduos: sync `main` → `main_back` ainda ativo (T85), artefatos do Render no backend (T85) e pytest verde não comprovado (T85, T87, T89). DEC-57 e DEC-58 dependem desses itens para aposentar o Render. Mitigação em andamento; ver Resta. Responsável: Engenheiro DevOps. | Média | Em mitigação (resíduo) (2026-12-03)

**Campo "Resta" (proposta):**

> Resta: (A) fazer o job `sync` de `.github/workflows/sync-deploy-branches.yml` não rodar de fato (o Doc de T85 afirma `if: false`, mas não é o caso); (B) remover `04_backend/Dockerfile.render` e `04_backend/render-start.sh`, `05_infra/.env.render.example` e as referências a `onrender` em `04_backend/app/core/bootstrap.py` e `04_backend/.env.example`, ou registrar no Doc de T85 a exceção de cada um; (C) rodar pytest em venv fora do OneDrive, confirmar `alembic upgrade head` e comparar com a `main` para T85, T87 e T89, registrando o resultado no Doc de cada tarefa. Corrigir também a afirmação do Doc de T85 (§3) sobre `if: false` e "nenhuma referência restante".

## 6. Propostas para o fechamento de lote (não aplicadas)

- Reabrir ou criar uma tarefa de correção para os itens A, B e C (não cadastrada aqui, porque o backlog é do integrador).
- Atualizar o `status.md` apenas depois da decisão do integrador sobre R-23.
- Nenhuma DEC nova é proposta por este Doc.

## 7. Limites desta reconciliação

- Não foi verificado o estado da `main` remota, só da `main` local.
- O conteúdo de `riscos.md` foi lido apenas na linha R-23, para comparação.
- "Consistente" aqui significa que o artefato existe e o Doc tem saída real. Não significa que o código foi revalidado nesta tarefa.
