# CI: validação dos E2E de Service Worker e offline (DEC-62 / T129)

- Tarefa: T129 (Engenheiro DevOps). Branch: `worktree-backlog-T129`, depois de `git merge --no-edit main`.
- Origem: T125 acrescentou ao job `e2e` de `.github/workflows/ci.yml` os passos dos configs dedicados
  (`playwright.sw.config.ts` e `playwright.offline.config.ts`), sem este Doc nem registro de execução.
  A T123 (DEC-65) teve só validação parcial (ver `e2e-offline-servidor.md` §4).
- **Aviso: o CI não foi executado no GitHub.** Esta validação é local, no Windows, com `CI=1`.
  Nada foi enviado à origem.

## 1. Resumo

| Item | Resultado |
|---|---|
| YAML de `.github/workflows/ci.yml` | parse ok (jobs: backend, frontend, docker-build-scan, e2e; e2e com 12 passos) |
| `npm ci` em `03_frontend` | ok (avisos de auditoria e de scripts de instalação; não bloqueou) |
| `playwright.sw.config.ts` (`CI=1`) | **passou**: 1/1 (`sw-basepath.spec.ts`), exit 0 |
| `playwright.offline.config.ts` (`CI=1`, `E2E_OFFLINE_PORTA=3121`), 1ª execução | **não concluída**: ver §3.2 |
| `playwright.offline.config.ts`, 2ª execução (porta livre entre elas) | **não rodou** (depende da 1ª) |
| `npm run lint` | **não rodou** (pendente) |
| `npm run build` | **não rodou** isolado (pendente). O build do config SW rodou dentro do spec e terminou com `✓ Compiled successfully` |

Nenhum arquivo de código, config ou workflow foi alterado nesta tarefa. Nenhum teste foi desativado nem pulado.

## 2. Ambiente

- Windows 11, a partir de `03_frontend/` no worktree `backlog-T129`.
- Variáveis do CI para estes passos: o `ci.yml` não define `env` nos dois passos. Só `CI=1` foi usado, e os configs definem o restante.
- Portas antes dos testes (`Get-NetTCPConnection`):
  - **3120 ocupada** por PID 37736 (`node e2e/servir-out.mjs`, filho de `cmd /c "npm run build && node e2e/servir-out.mjs"` de outra sessão, worktree `backlog-T101`). Não foi encerrado. Por isso o offline foi rodado com `E2E_OFFLINE_PORTA=3121`, que estava livre.
  - 3110 livre (porta do config SW, que não tem `webServer`).
  - 3000 ocupada por outro processo (não usada pelos configs desta tarefa).
- Processos de outra sessão também listados no mesmo momento (não tocados): `playwright test -c playwright.offline.config.ts` (PID 26968/28508/42372) do worktree `backlog-T101`.

## 3. Execuções

### 3.1 Service Worker (`playwright.sw.config.ts`)

```text
cd 03_frontend
CI=1 npx playwright test -c playwright.sw.config.ts
...
✓ Compiled successfully in 49s
...
  ok 1 [chromium] › e2e\sw-basepath.spec.ts:128:7 › Service Worker sob basePath do Pages (R-22) › registra com scope do basePath, cacheia leitura, limpa no logout e nunca cacheia auth/portal/não-GET (2.8s)

  1 passed (2.5m)
EXIT=0
```

### 3.2 Offline (`playwright.offline.config.ts`), 1ª execução: não concluída

- Tentativa A, em primeiro plano, com `CI=1 E2E_OFFLINE_PORTA=3121` e `timeout 540`: o comando estourou o tempo (exit 124) e a saída foi perdida, porque o `tail` estava no pipe. Depois do estouro não restou processo meu escutando na 3121.
- Tentativa B, em segundo plano, com log em arquivo: foi **encerrada pelo sistema por pressão de memória** (o PC ficou sem memória livre). Não há resumo final do Playwright. Não é falha do comando, mas o resultado dos dois testes de `offline-dec26.spec.ts` não foi observado nesta tarefa.
- Pelo histórico, o offline já passou (2 testes) em execução anterior (`e2e-offline-servidor.md` §3, V2) e em outra porta, mas isso não substitui esta validação.

Consequência: a 2ª execução seguida (conferir que a porta fica livre entre elas) e o conferir de que nenhum `build-e-servir.mjs` sobrou depois do run **continuam pendentes**.

### 3.3 Pendências de validação

Nenhuma destas foi rodada, por falta de memória. Rodar um de cada vez, quando houver memória livre:

1. `cd 03_frontend && CI=1 E2E_OFFLINE_PORTA=3121 npx playwright test -c playwright.offline.config.ts > log1 2>&1` (1ª execução; registrar o resumo final e o exit).
2. Repetir o mesmo comando (2ª execução seguida) e confirmar que a 3121 não ficou ocupada entre elas: `Get-NetTCPConnection -LocalPort 3121`.
3. Conferir que não sobrou `build-e-servir.mjs` nem `servir-out.mjs` dos próprios runs.
4. `npm run lint` e depois `npm run build`, um de cada vez.

## 4. Mudanças

Nenhuma no código. Este Doc é o único arquivo novo desta tarefa.

## 5. Propostas para o fechamento de lote (não aplicadas)

- Quando as pendências da §3.3 passarem, registrar em `e2e-offline-servidor.md` §4 que foram validadas.
- Porta 3120 ocupada por processo órfão de outra sessão: o `webServer` no Windows não encerra a árvore quando o runner morre. Isso já está em `e2e-offline-servidor.md` §3 e segue em aberto.
- Confirmar no GitHub (CI real) o job `e2e` com os dois passos dedicados. Esta validação local não substitui isso.
