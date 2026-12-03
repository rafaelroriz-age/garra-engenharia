# Validação do frontend do conflito de aprovação de legenda IA (T155)

Data: 2026-11-26 · Base: [legenda-ia-aprovacao-concorrente.md](legenda-ia-aprovacao-concorrente.md)
(«Frontend: NÃO rodou»), DEC-71 (proposta), DEC-42, R-30.

## Resultado

Lint, build e os 4 specs passaram (**18/18**) na primeira execução. **Nenhuma correção** em
`03_frontend/src` ou `e2e`; nenhum contrato de API mudou. Este commit só acrescenta este documento.

## Ambiente

- Worktree `backlog-T155`, `git merge --ff-only main` (`55c2c88..fbe4ac2`, fast-forward).
- Windows 11, Node `v26.7.0`, npm `11.19.0`, Playwright `1.62.1`, projeto `chromium`, `--workers=1`.
- `C:\Windows\System32` acrescentado ao `PATH` em cada sessão de comando.
- Porta 3144 conferida como livre antes de subir o servidor (nenhum servidor alheio reaproveitado).

## Comandos e saídas

Todos a partir de `03_frontend/`, um por vez.

| Comando | Saída |
|---|---|
| `npm ci --no-audit --no-fund` | exit 0; `added 481 packages in 4m` |
| `npm run lint` | exit 0; `✔ No ESLint warnings or errors` |
| `npm run build` | exit 0; `✓ Compiled successfully in 78s`, tipos conferidos, `✓ Generating static pages (16/16)`, `✓ Exporting (2/2)` |
| `$env:E2E_OFFLINE_PORTA='3144'; node e2e/servir-out.mjs` | em segundo plano, serve `out/` |
| `$env:E2E_BASE_URL='http://localhost:3144'; npx playwright test e2e/legenda-painel-conflito.spec.ts --workers=1` | `4 passed (21.7s)` |
| `npx playwright test e2e/legenda-ia-aprovacao.spec.ts --workers=1` | `4 passed (21.3s)` |
| `npx playwright test e2e/legenda-painel-sincronia.spec.ts --workers=1` | `7 passed (27.1s)` |
| `npx playwright test e2e/legenda-ia.spec.ts --workers=1` | `3 passed (12.0s)` |

Ao final, o servidor aberto por esta tarefa foi encerrado (porta 3144 sem escuta) e
`git status` não mostrava arquivo alterado.

Avisos que não impediram a execução:

- `npm ci`: pacotes obsoletos (`eslint@8`, `glob@7`, entre outros) e 2 scripts de instalação fora de
  `allowScripts` (`canvas@3.2.3`, `unrs-resolver@1.12.2`); nada foi aprovado nem alterado.
- `next lint` está obsoleto e sai no Next.js 16.
- Playwright: `The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set`.

## O que os specs cobrem sobre a regra

No 409 `legenda-ia-desatualizada`: aviso, foto recarregada por `GET /fotos/{id}`, texto digitado
mantido, nada aprovado, nova aprovação com a versão recarregada; falha no `GET` mostra o erro e mantém o
texto.

## Não verificado

- A API é mockada (`page.route`): a integração com o backend real não foi exercitada aqui. O lado do
  servidor está registrado no documento base.
- `pytest` e `ruff` não rodaram: o backend não foi tocado.
- Demais specs E2E (inclusive `legenda-card-aprovada.spec.ts`) e `npm run test:unit` não rodaram: fora
  do escopo da tarefa.

## A levar para `00_docs/` no fechamento de lote

- A pendência «rodar o frontend de T144/T150 (lint, build e os 4 specs)» e o item «Todo o frontend» em
  «Não verificado» do documento base estão resolvidos por esta validação.
- DEC-71 (proposta): o lado do frontend está validado contra a API mockada. Nenhuma decisão nova.
