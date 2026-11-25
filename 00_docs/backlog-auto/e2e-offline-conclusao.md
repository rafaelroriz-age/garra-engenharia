# Conclusão da validação do E2E offline (DEC-65)

- Branch: `worktree-backlog-T138`, após `git merge --no-edit main`. A tarefa pede o rodapé `Refs T133`.
- Data: 2026-11-25. Windows 11, a partir de `03_frontend/`, um comando por vez, logs fora do repositório (`$CLAUDE_JOB_DIR/tmp`).
- Antecedentes: [e2e-offline-validacao-final.md](e2e-offline-validacao-final.md) e [e2e-offline-servidor.md](e2e-offline-servidor.md).
- **Resultado: validação parcial.** 1ª execução com 2/2 testes ok, `lint` e `build` ok. A 2ª execução seguida **não rodou**. Causa do runner que não encerrava: encontrada (§3).

## 1. Passos

| # | Passo | Resultado |
|---|---|---|
| 0 | Memória livre e `npm ci` | 420 MB livres de 16.069 MB no início (358 a 724 MB nas medições seguintes). Sem `node_modules`; `npm ci` exit 0. Depois dele: 1.082 MB. |
| 1 | `CI=1 E2E_OFFLINE_PORTA=3141 npx playwright test -c playwright.offline.config.ts` | Porta 3141 sem listeners antes. **2/2 ok** (2,7 s e 3,6 s). Resumo `2 passed (26.9m)`, só depois de eu encerrar o servidor (§2). Exit code não capturado. |
| 2 | Porta livre e 2ª execução | Porta livre após a limpeza (0 listeners). **2ª execução não rodou** (§2). |
| 3 | Órfãos do meu run | Nenhum processo da árvore do run restou (conferidos os PIDs 47464, 42096, 14224, 28944, 20868, 45068, 9108). |
| 4 | `npm run lint` | exit 0, `✔ No ESLint warnings or errors` (aviso de que `next lint` está obsoleto). |
| 5 | `npm run build` | exit 0, `✓ Compiled successfully in 27.3s`, `✓ Generating static pages (16/16)`, `✓ Exporting (2/2)`; cerca de 1 min 43 s no total. |

`pytest` e `ruff` não se aplicam: o backend não foi tocado. Não há código nem teste novo (só documentação).

## 2. Interrupção da 1ª execução

- O comando rodou em segundo plano e foi parado pelo Claude Code com a mensagem de pouca memória no sistema, com a sessão ociosa.
- O aviso pede para não reiniciar o comando sem solicitação. Por isso a 2ª execução (o mesmo comando) não rodou.
- O wrapper foi parado, mas a árvore do Playwright continuou viva. Log escrito pela última vez às 17:55:09, com os 2 testes `ok`; às 18:19 o runner (PID 20868) e o `build-e-servir.mjs` (PID 9108, ouvindo na 3141) ainda existiam.
- Encerrei só o PID 9108 (conferidos linha de comando e processo pai). O runner então saiu sozinho e gravou `2 passed (26.9m)`. Os 26,9 min são quase todos de espera no encerramento.

## 3. Causa do runner que não encerra: `System32` fora do `PATH`

Fatos:

- `C:\Windows\System32` não está no `PATH` do processo (Bash e PowerShell) nem no `Path` da máquina. `taskkill` e `cmd` não são encontrados pelo nome.
- O Playwright, no Windows, encerra o `webServer` com `spawnSync("taskkill /pid <pid> /T /F", { shell: true })` (`node_modules/playwright-core/lib/coreBundle.js:8988`).
- Teste isolado do mesmo tipo de chamada, `spawnSync("taskkill /?", { shell: true })`: status 1 sem ajuste e status 0 com `System32` acrescentado ao `PATH`.

Conclusão: a falha de `taskkill` explica o runner parado e o servidor vivo vistos aqui. É defeito do ambiente, não do config, do spec nem do script, por isso nenhum deles foi alterado.

**Não validado:** um run completo do E2E com `System32` no `PATH`, terminando sozinho. É provável, mas não confirmado, que os órfãos registrados nos Docs anteriores tenham a mesma causa.

## 4. Mudanças

- `03_frontend/e2e/README.md`: `npm ci` em worktree novo, uso de `E2E_OFFLINE_PORTA` e requisito do `System32` no `PATH`. Removido o item de "Cuidados" sobre `reuseExistingServer`, desatualizado desde a DEC-65 (o config offline usa `false` e `build-e-servir.mjs`).

## 5. Processos de outras sessões (não tocados)

| Porta | PID | Comando | Worktree (pela árvore ou pelo registro anterior) |
|---|---|---|---|
| 3120 | 37736 | `node e2e/servir-out.mjs` | `backlog-T101` (runner PID 42372 ainda vivo) |
| 3121 | 33560 | `node e2e/build-e-servir.mjs` | `backlog-T129` (runner PID 35288 ainda vivo) |
| 3122 | 50224 | `next dev` | `backlog-T122` |
| 3131 | 50800 | `node -e` ("meu ocupador") | iniciado a partir de `backlog-T123` |

Eles consomem memória e ocupam portas. Quem for o dono da máquina pode conferir e encerrar.

## 6. Pendências

1. Pôr `C:\Windows\System32` no `PATH` (ação humana, no Windows).
2. Com isso, rodar o E2E offline duas vezes seguidas na mesma porta livre, conferindo exit 0, porta livre entre elas e ausência de órfãos.

## 7. Propostas para o fechamento de lote (não aplicadas)

- **DEC-65:** manter a validação como parcial. Já validados: 2/2 testes, `lint` e `build`. Falta a 2ª execução seguida com encerramento limpo.
- **status.md / riscos.md:** registrar o `PATH` sem `System32` como risco de ambiente para as execuções automáticas no Windows (processos órfãos, portas presas, memória).
