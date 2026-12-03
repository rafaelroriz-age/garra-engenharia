# E2E offline sem reaproveitar servidor (DEC-65 / T123)

> Atualização (T129, 2026-11-25): as validações pendentes deste Doc **continuam pendentes**; ver [ci-e2e-configs-dedicados.md](ci-e2e-configs-dedicados.md) §3.
> Nova rodada (T129): [e2e-offline-validacao-final.md](e2e-offline-validacao-final.md). Não passou nesta rodada: o run foi morto por pouca memória e a 3121 estava ocupada por outra sessão. Continuam pendentes a 2ª execução seguida, a checagem de porta livre, `npm run lint` e `npm run build`.

Registro da tarefa de frontend que aplica a DEC-65 (`00_docs/projeto/decisoes.md`, proposta em T122).
Contexto: `00_docs/backlog-auto/e2e-pos-upgrade.md` §3.3 e §7.

## 1. Problema observado

- `reuseExistingServer: !process.env.CI` em `03_frontend/playwright.offline.config.ts` fazia o Playwright
  reaproveitar um servidor de outro worktree (falso verde contra build alheio).
- `webServer.command` = `npm run build && node e2e/servir-out.mjs` (`cmd /c` no Windows). Ao final, o
  Playwright não encerrava a árvore e o `node` ficava órfão na porta.

## 2. Mudanças

| Arquivo | Mudança |
|---|---|
| `03_frontend/playwright.offline.config.ts` | `reuseExistingServer: false`; `command: "node e2e/build-e-servir.mjs"`; comentário explicando DEC-65. `env` preservado (`E2E_OFFLINE_PORTA`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_API_DISCOVERY_URL`, `NEXT_PUBLIC_BASE_PATH`). |
| `03_frontend/e2e/build-e-servir.mjs` (novo) | (a) checa se a porta `E2E_OFFLINE_PORTA` (padrão 3120) está livre e, se não estiver, sai com erro explícito; (b) roda `npm run build` em filho síncrono e aborta se falhar; (c) importa `e2e/servir-out.mjs`, que sobe o servidor no mesmo processo. |
| `03_frontend/e2e/servir-out.mjs` | não alterado. |

## 3. Verificações

Todos os comandos a partir de `03_frontend/`.

| # | Verificação | Resultado |
|---|---|---|
| V1 | Porta ocupada por processo meu (`node` ouvindo em 3131), `E2E_OFFLINE_PORTA=3131 npx playwright test -c playwright.offline.config.ts` | **Passou:** falha com `Error: http://localhost:3131/login/ is already used, make sure that nothing is running on the port/url ...`, exit 1. Processo meu encerrado depois. |
| V2 | Primeira execução do E2E, porta 3132 | **Parcial:** os 2 testes ficaram `ok` (`offline-dec26.spec.ts`: (1) allowlist/offline.html 1.7s; (2) escrita sem rede 3.1s). A execução foi **interrompida pelo harness por pouca memória** antes do resumo final e do encerramento do `webServer`. Sem resumo final no log. |
| V3 | Segunda execução seguida, porta livre entre elas | **Não rodou.** Motivo: a V2 foi encerrada por pressão de memória; não reiniciei sem autorização do harness. |
| V4 | `npm run lint` | **Não rodou** (ver §4). |
| V5 | `npm run build` | **Não rodou** isolado (ver §4). O build do E2E rodou dentro da V2 (`npm run build` no `build-e-servir.mjs`), sem falha registrada até o início dos testes. |

### Achados de ambiente (fatos observados)

- **Porta 3120 ocupada por outro processo** (não iniciado por esta tarefa): PID 37736, `node e2e/servir-out.mjs`.
  Não foi encerrado. Por isso as execuções usaram `E2E_OFFLINE_PORTA=3131`/`3132`.
  Enquanto esse processo existir, a execução padrão (porta 3120) falha com o erro claro da V1.
- **Porta 3122** estava ocupada por `next dev` de outro worktree (`backlog-T122`). Não foi tocada.
- **Órfão do próprio run (resolvido):** após a interrupção, sobrou um `node e2e/build-e-servir.mjs` ouvindo na 3132 (PID 17556),
  filho de um runner que já tinha morrido. Foi encerrado por PID (era processo desta tarefa); a 3132 ficou livre.
  Observação: com o runner morto abruptamente, o `webServer` não é encerrado pelo Playwright. O fix garante uma árvore só, mas não substitui o encerramento limpo do runner.
- **Memória:** o PC ficou com pouca memória durante a execução (≈1,3 GB livres de 16 GB no fim). O harness parou o run.

## 4. Pendências

1. Rodar `npx playwright test -c playwright.offline.config.ts` duas vezes seguidas (em uma porta livre) e confirmar que a porta fica livre entre elas.
2. Rodar `npm run lint` e depois `npm run build`, **um de cada vez**, quando houver memória.
3. Conferir que nenhum `build-e-servir.mjs` sobra depois do run concluído.

## 5. Propostas para o fechamento de lote (não aplicadas)

- Mudar DEC-65 de "Proposta, não aplicada" para aplicada, quando as pendências da §4 forem validadas.
- Acrescentar ao `03_frontend/e2e/README.md` a porta alternativa (`E2E_OFFLINE_PORTA`) e o aviso de que o run exige porta livre.
- Investigar se o Playwright deve encerrar o `webServer` mesmo quando o runner é morto (fora do escopo desta tarefa).
