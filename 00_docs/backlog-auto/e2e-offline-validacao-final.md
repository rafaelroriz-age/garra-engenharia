# Validação final do E2E offline (T129 / DEC-65)

- Tarefa: T129 (Engenheiro frontend). Branch: `worktree-backlog-T133`, após `git merge --no-edit main`.
- Lidos: `ci-e2e-configs-dedicados.md` (§3.2 e §3.3) e `e2e-offline-servidor.md` (§4).
- Ambiente: Windows 11, a partir de `03_frontend/`. Os passos rodaram um de cada vez, em segundo plano, com log em `$CLAUDE_JOB_DIR/tmp`.
- **Resultado geral: validação não concluída.** O E2E offline não passou nesta rodada. Motivo principal: pouca memória do PC e porta 3121 ocupada por processo de outra sessão.

## 1. Resumo

| # | Passo | Comando | Resultado |
|---|---|---|---|
| 0 | Preparação | `npm ci` em `03_frontend/` | **ok**, exit 0. Necessário: o worktree novo não tinha `node_modules`. |
| 1a | E2E offline, 1ª tentativa | `CI=1 E2E_OFFLINE_PORTA=3121 npx playwright test -c playwright.offline.config.ts` | **falhou antes de rodar** (`Cannot find module '@playwright/test'`), exit 1. Causa: falta de `node_modules`, corrigida pelo `npm ci`. |
| 1b | E2E offline, 1ª tentativa após `npm ci` | mesmo comando, porta 3121 | **falhou**: `http://localhost:3121/login/ is already used`, exit 1. A 3121 estava ocupada (ver §2). |
| 1c | E2E offline, porta alternativa | `CI=1 E2E_OFFLINE_PORTA=3141 npx playwright test -c playwright.offline.config.ts` | **interrompido** pelo sistema por pouca memória (status `killed`). Sem resumo final do Playwright, sem exit code do runner. |
| 2 | Porta livre entre execuções | `Get-NetTCPConnection -LocalPort 3141` | **não rodou como previsto**: a 3141 ficou com o servidor órfão do próprio run (ver §3). Depois da limpeza, a 3141 ficou livre (0 listeners). |
| 3 | 2ª execução seguida | repetir 1c | **não rodou.** Motivo: o run 1c foi encerrado por pressão de memória, e o sistema pediu para não reiniciar sem autorização. |
| 4 | Processos órfãos | conferência de `build-e-servir.mjs` / `servir-out.mjs` | **feito**: o órfão do meu run (PID 52016 e árvore) foi encerrado. Não restou nenhum `build-e-servir` ou `servir-out` do worktree `backlog-T133`. |
| 5 | `npm run lint` | — | **não rodou.** Motivo: não foi executado após o encerramento por memória, para não arriscar nova pressão. Pendente. |
| 6 | `npm run build` | — | **não rodou.** Mesmo motivo do passo 5. Pendente. |

Nenhum código de produto nem config foi alterado. Nenhum teste foi desativado.

## 2. Porta 3121 ocupada por outra sessão (não tocada)

- Processo: `node e2e/build-e-servir.mjs`, PID 33560, pai PID 40384, iniciado em 25/11/2026 16:24 a partir do worktree `backlog-T129`.
- Não é deste worktree. Não foi encerrado.
- Consequência: a execução com a porta padrão do passo 1 não pode rodar enquanto esse processo existir. Usei a 3141, que estava livre.
- Porta 3120 também estava ocupada na sessão anterior (PID 37736, `servir-out.mjs`, worktree `backlog-T101`). Não foi tocada.

## 3. Órfão do próprio run (encerrado)

- Após o encerramento por memória, o runner morreu, mas o `build-e-servir.mjs` continuou ouvindo na 3141 (PID 52016).
- Árvore: 52016 ← 14740 (`cmd`) ← 49496 (runner do worktree `backlog-T133`) ← 4736 ← 23684 ← 29924 ← 45944 (wrappers de `npx`).
- Todos iniciados no mesmo run (16:57:42 a 16:57:49). Encerrados por PID. Porta 3141 ficou livre.
- Isso confirma o achado já registrado em `e2e-offline-servidor.md` §3: com o runner morto abruptamente, o `webServer` não é encerrado pelo Playwright.

## 4. Propostas (não aplicadas)

1. Porta padrão 3120/3121 ocupada por processos de outras sessões: o `E2E_OFFLINE_PORTA` existe para isso, mas o passo de CI deveria escolher uma porta livre ou falhar com mensagem clara antes de subir o servidor. O `build-e-servir.mjs` já sai com erro explícito quando a porta está ocupada; isso está correto.
2. Encerramento do `webServer` quando o runner morre: segue em aberto (ver `e2e-offline-servidor.md` §5). Sugestão: no `build-e-servir.mjs`, tratar `SIGTERM`/`SIGINT`/`exit` do processo pai e matar a própria árvore. Isso precisa ser validado antes de virar código.
3. `npm ci` é pré-requisito para qualquer run em worktree novo. Vale mencionar em `03_frontend/e2e/README.md`.

## 5. Próximos passos (para quem retomar)

Com memória livre e um comando por vez:

1. `cd 03_frontend && CI=1 E2E_OFFLINE_PORTA=<porta livre> npx playwright test -c playwright.offline.config.ts > log1 2>&1`, registrar resumo e exit.
2. Repetir o comando 1 na mesma porta, e conferir `Get-NetTCPConnection -LocalPort <porta>` entre as execuções.
3. Conferir que não sobrou `build-e-servir.mjs` nem `servir-out.mjs` do próprio run.
4. `npm run lint`, depois `npm run build`, um de cada vez.
