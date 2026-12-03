# E2E offline: duas execuções seguidas com `System32` no `PATH` (T146, DEC-65, R-31)

- Branch: `worktree-backlog-T146`, após `git merge --ff-only main` (HEAD `41cee02`).
- Data: 2026-11-25. Windows 11, PowerShell 5.1, a partir de `03_frontend/`, um comando por vez.
- Antecedente: [e2e-offline-conclusao.md](e2e-offline-conclusao.md).
- **Resultado: validação concluída.** Duas execuções seguidas na porta 3146, ambas 2/2 com exit code 0, porta livre depois de cada uma e nenhum processo do run vivo. `lint` e `build` verdes.

## 1. `PATH` (só na sessão)

Antes do ajuste, `System32` não estava no `PATH` do processo nem no `Path` da máquina, e `Get-Command taskkill` não devolveu nada.

```powershell
$env:PATH += ';C:\Windows\System32'
taskkill /? | Out-Null; $LASTEXITCODE   # 0
(Get-Command taskkill).Source           # C:\Windows\System32\taskkill.exe
```

O ambiente não persiste entre chamadas da ferramenta, então a linha foi repetida em cada comando. Nenhuma variável de usuário ou de máquina foi alterada.

Uma primeira chamada, `taskkill /? | Select-Object -First 4`, mostrou a ajuda mas deixou `$LASTEXITCODE` em -1. Repetida sem cortar o pipeline, devolveu 0.

## 2. Preparação

`node_modules` não existia. `npm ci --no-audit --no-fund`: exit 0, 481 pacotes, 99 s (memória livre: 1.037 MB antes, 1.403 MB depois). A porta 3146 não tinha listeners.

## 3. Execuções

Comando, com `CI=1` e `E2E_OFFLINE_PORTA=3146`:

```text
npx playwright test -c playwright.offline.config.ts
```

Ele foi lançado por um script temporário, fora do repositório, que usa `Start-Process npx.cmd`, lê o `ExitCode`, e a cada ~3 s anota os descendentes do processo (limite de 570 s, não atingido).

| | Execução 1 | Execução 2 |
|---|---|---|
| Início e fim | 20:16:13 a 20:18:31 | 20:19:24 a 20:21:16 |
| **Exit code** | **0** | **0** |
| Duração medida pelo script | 125 s | 98 s |
| Resumo do Playwright | `2 passed (2.0m)` | `2 passed (1.5m)` |
| Testes (1) e (2) | ok 1,7 s e 2,8 s | ok 1,9 s e 3,2 s |
| Listeners na 3146 antes / depois | 0 / 0 | 0 / 0 |
| Processos da árvore observados / vivos depois | 57 / 0 | 45 / 0 |
| Memória livre antes / depois | 1.639 / 1.738 MB | 1.831 / 1.834 MB |

Saída da execução 2:

```text
Running 2 tests using 1 worker
  ok 1 [chromium] › e2e\offline-dec26.spec.ts:64:7 › Offline online-first (DEC-26) › (1) leitura da allowlist segue dentro do TTL sem rede; fora da allowlist cai no offline.html (1.9s)
  ok 2 [chromium] › e2e\offline-dec26.spec.ts:93:7 › Offline online-first (DEC-26) › (2) escrita sem rede mostra erro explícito e não cria fila local (3.2s)
  2 passed (1.5m)
```

O `stderr` das duas só mostrou, no trecho final lido, o aviso `The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set`.

Árvore da execução 2 (resumo): `cmd` (npx.cmd) → `node` (npx) → `cmd` → `node` (Playwright, PID 34808) → `cmd` → `node e2e/build-e-servir.mjs` (PID 46152, com o `npm run build` e os workers do `next build`) e o worker de teste (PID 37384) com o `chrome-headless-shell`. Na execução 1 a amostragem chegou a ver o `taskkill.exe` (PID 47272), filho do worker de teste (PID 50032 → `cmd` 35000).

Depois de tudo, uma varredura por `node`, `chrome` e `cmd` com `backlog-T146` na linha de comando não achou nada.

Limite do método: a amostragem pode não ver processos muito curtos. Por isso a conferência de órfãos também usa a porta e a varredura final.

Nenhum processo precisou ser encerrado.

## 4. `lint` e `build`

| Comando | Memória livre antes | Resultado |
|---|---|---|
| `npm run lint` | 1.506 MB | exit 0, 16 s, `✔ No ESLint warnings or errors` (aviso de que `next lint` está obsoleto) |
| `npm run build` | 1.506 MB | exit 0, 96 s, `✓ Compiled successfully in 28.5s`, `✓ Generating static pages (16/16)`, `✓ Exporting (2/2)` |

Nenhum comando foi interrompido por memória. `pytest` e `ruff` não se aplicam (backend intocado).

## 5. Mudanças

- `03_frontend/e2e/README.md`: conferência com `taskkill /?` e registro do passo validado.
- `playwright.offline.config.ts` e `e2e/build-e-servir.mjs`: sem alteração, pois não houve falha neles. Sem código novo, não há teste novo.

## 6. Processos de outras sessões (só listados)

| Porta | PID | PID pai |
|---|---|---|
| 3001 | 15184 | 38340 |
| 3120 | 37736 | 27244 |
| 3121 | 33560 | 40384 |
| 3122 | 50224 | 19088 |
| 3131 | 50800 | 35604 |

Pelas linhas de comando: 3001 é um `next start` do worktree `backlog-T74`; 3120 `servir-out.mjs`; 3121 `build-e-servir.mjs`; 3122 `next dev` do `backlog-T122`; 3131 um `node -e` "ocupador". Continuam ocupando portas e memória.

## 7. Propostas para o fechamento de lote (não aplicadas)

- **DEC-65:** trocar "validação parcial" por "validada localmente (T146, 2026-11-25): duas execuções seguidas na mesma porta, 2/2, exit 0, sem órfãos; `lint` e `build` ok". A aprovação do dono continua pendente. Não houve execução no GitHub Actions.
- **R-31:** manter aberto, com a nota: "Confirmado em T146: com `System32` acrescentado ao `PATH` da sessão, o runner encerra sozinho e não deixa órfão. O `Path` da máquina continua sem `System32`; sem o ajuste por sessão, o problema volta." Mitigação: ajuste por sessão (`03_frontend/e2e/README.md`) para execuções automáticas; correção permanente do `Path` e encerramento dos órfãos da §6 seguem como ação humana.
- **R-29:** acrescentar que o E2E offline passou duas vezes seguidas localmente (T146).
