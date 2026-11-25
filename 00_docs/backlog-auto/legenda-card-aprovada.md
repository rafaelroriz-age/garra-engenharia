# Card da foto: aviso e proteção da legenda aprovada

- **Data:** 2026-11-25 · **Tarefa:** T140 (branch `worktree-backlog-T140`, sem push); fecha a lacuna da T34 ([legenda-ia-aprovacao-frontend.md](legenda-ia-aprovacao-frontend.md), seções 5 e 6) e o item 4 das limitações de [seg-ia-06-remocao-foto-aprovada.md](seg-ia-06-remocao-foto-aprovada.md).
- **Tocado:** `03_frontend/components/foto-upload.tsx`, `03_frontend/e2e/legenda-card-aprovada.spec.ts` (novo), este doc. Backend não alterado.
- **Dependências e variáveis de ambiente novas:** nenhuma.

## O que mudou

1. Em foto com `status_validacao_ia = "aprovada"`, o card mostra «Editar a legenda desfaz a aprovação.», ligado ao campo «Legenda da foto» por `aria-describedby`.
2. `updateLegenda` mostra o aviso quando a foto estava `aprovada` e a resposta veio `rascunho`. A condição e o texto ficam em um só lugar (`avisarSeDesfezAprovacao` e `AVISO_APROVACAO_DESFEITA`), usado também pelo caminho da anotação. Uma nova edição pelo campo limpa o aviso anterior.
3. Para `auxiliar`, «Remover foto» fica desabilitado em foto aprovada, com o texto visível «Só o auditor remove foto com legenda aprovada.», também ligado ao botão por `aria-describedby`. O controle de acesso real é o 403 do backend.
4. Modo leitura (`bloquearEscrita`): campo e botões continuam desabilitados e os textos novos não aparecem.

A maior parte das linhas do diff em `foto-upload.tsx` é reindentação do `<li>` (`git diff -w` mostra só a mudança real).

## Comandos e resultados (a partir de `03_frontend`)

Ordem usada: o build veio antes dos testes, porque o Playwright rodou contra o `out/` estático (menos memória que o `next dev`; cerca de 1,5 GB livres). O código não mudou depois do build.

| Comando | Resultado |
|---|---|
| `npm ci --no-audit --no-fund` | concluído |
| `npm run build` | exit 0, 16/16 páginas, export concluído |
| `E2E_OFFLINE_PORTA=3123 node e2e/servir-out.mjs` + `E2E_BASE_URL=http://localhost:3123 npx playwright test e2e/legenda-card-aprovada.spec.ts e2e/legenda-ia-aprovacao.spec.ts e2e/anotacao-legenda-ia.spec.ts` | `12 passed (24.9s)`: 5 novos, 4 de aprovação, 3 de anotação |
| `npm run lint` | `No ESLint warnings or errors` |

O servidor foi encerrado e a porta 3123 ficou livre. A porta 3000 já estava ocupada por outro processo, não tocado. `C:\Windows\System32` foi acrescentado ao PATH só no comando do Playwright (`taskkill` não era achado).

## Não verificado

- Backend real: a API foi toda mockada. `pytest` e `ruff` não se aplicam (backend não alterado).
- Modo leitura: preservado por leitura do código; `modo-leitura-dec57.spec.ts` (build e config próprios) não rodou.
- Leitor de tela real, layout em celular e temas claro/escuro.

## Limitações observadas (não tratadas)

1. **Painel de IA aberto não acompanha a edição feita no card** (leitura de código, não executado): `legenda-ia-painel.tsx` só reinicia o campo quando muda `foto.id`. Depois de editar pelo card, o painel pode mostrar o texto anterior, e um auditor que aprovar ali gravaria esse texto por cima da edição (a confirmação exibe o texto que será gravado).
2. **Contorno do auxiliar** (já registrado na SEG-IA-06): ao editar a legenda a foto volta a `rascunho` e «Remover foto» volta a ficar habilitado.
3. Enquanto o perfil carrega, ou se `GET /auth/me` falhar, o botão fica habilitado; nesse caso o backend responde 403 ao auxiliar e o card mostra o erro.

## Propostas para o fechamento de lote (`00_docs/`)

- `backlog-tarefas.md` / `status.md`: lacuna do card (T34) e item 4 da SEG-IA-06 tratados no frontend.
- Avaliar tarefa para a limitação 1.
- Limitação 2: segue a decisão pendente do dono registrada na SEG-IA-06. Nenhuma decisão nova proposta aqui.
