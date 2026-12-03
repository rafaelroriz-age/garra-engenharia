# Painel de IA em sincronia com a edição feita no card (R-30)

- **Data:** 2026-11-25 · **Tarefa:** T144 (branch `worktree-backlog-T144`, sem push); trata a limitação 1 de [legenda-card-aprovada.md](legenda-card-aprovada.md).
- **Tocado:** `03_frontend/components/legenda-ia-painel.tsx`, `03_frontend/components/foto-upload.tsx`, `03_frontend/e2e/legenda-painel-sincronia.spec.ts` (novo), este doc. Backend e DEC-69 não alterados.
- **Dependências e variáveis de ambiente novas:** nenhuma.

## Reprodução (antes da correção)

Build do código sem alteração, API mockada, spec novo (então com 6 casos): **`6 failed`**. O risco, antes só lido no código, se confirma no navegador.

- Depois de editar no card, o campo do painel continuava com `...fachada norte.` (esperado: o texto novo, `...fachada sul (3º pavimento).`).
- A confirmação de aprovação aberta continuava aberta.
- No caso «Confirmar aprovação» com a edição do card ainda por salvar, o campo também ficou com o texto antigo.

Pelo `foto_service.atualizar` (leitura de código), editar a legenda aprovada muda `legenda` e o status, mas não `legenda_ia_sugerida`. Como o painel em rascunho inicia pela sugestão, ele também mostra o texto antigo ao ser **reaberto**. O mock imita esse comportamento.

## O que mudou

1. **Sem rascunho no painel:** quando a legenda muda fora dele (campo do card ou anotação), o campo passa a mostrar o texto atual, com o aviso «A legenda foi alterada fora deste painel. O campo mostra o texto atual.». O selo de status segue a foto.
2. **Com rascunho não salvo:** o texto digitado é mantido. Um alerta mostra a legenda atual e pede a escolha entre «Usar a legenda atual» e «Manter meu texto». Até lá, aprovar e salvar edição ficam desabilitados.
3. Mudança externa fecha a confirmação aberta e apaga a mensagem de sucesso anterior.
4. Enquanto o `PUT` da legenda (card ou anotação) está em andamento, o painel não aprova nem salva. Cobre o clique que tira o foco do card e cai em «Confirmar aprovação».
5. A confirmação mostra «A legenda atual da foto será substituída: …» quando a foto tem legenda diferente do texto a aprovar. Vale também para o painel reaberto.
6. O painel recebe `key={foto.id}`; o efeito que reiniciava o estado na troca de foto saiu.

DEC-42 preservada: só o auditor vê «Aprovar»; sincronizar não chama a API nem aprova; o status vem da resposta do backend.

## Comandos e resultados (a partir de `03_frontend`)

Um comando por vez (cerca de 620 MB de RAM livre no início). O Playwright rodou contra o `out/` estático.

| Comando | Resultado |
|---|---|
| `npm ci --no-audit --no-fund` | `added 481 packages`, exit 0 |
| `npm run build` (antes da correção) | exit 0 |
| `E2E_OFFLINE_PORTA=3144 node e2e/servir-out.mjs` + `E2E_BASE_URL=http://localhost:3144 npx playwright test e2e/legenda-painel-sincronia.spec.ts` (antes) | `6 failed` |
| `npm run build` (versão final) | exit 0 |
| `npx playwright test e2e/legenda-ia-aprovacao.spec.ts e2e/legenda-ia.spec.ts e2e/legenda-painel-sincronia.spec.ts e2e/anotacao-legenda-ia.spec.ts e2e/legenda-card-aprovada.spec.ts --workers=1` | `22 passed (42.5s)`: 7 novos, 4 de aprovação, 3 de legenda IA, 3 de anotação, 5 do card |
| `npm run lint` | `No ESLint warnings or errors` |

O caso da anotação (7º) entrou depois da reprodução, ao revisar a correção: não foi executado contra o código antigo.

`C:\Windows\System32` foi acrescentado ao PATH só na sessão do Playwright. O servidor foi encerrado e a porta 3144 ficou livre. Nenhum processo de outra sessão foi encerrado. `pytest` e `ruff` não se aplicam (backend não alterado).

## Não verificado e limitações

- Backend real: a API foi toda mockada.
- Leitor de tela, layout em celular e temas claro/escuro.
- **Painel reaberto:** o campo em rascunho continua iniciando pela sugestão da IA. Os dados da foto não dizem se a legenda é anterior ou posterior à sugestão; a proteção é o aviso na confirmação.
- **Fechar o painel** descarta o rascunho não salvo, como antes.
- **«Gerar nova sugestão»** substitui o texto do campo, inclusive um rascunho, como antes.
- **Outra aba ou outro usuário:** o painel só percebe mudanças que chegam à tela atual. Aprovar com dados desatualizados continua possível; exigiria controle de concorrência no backend. Atualização (T150): a aprovação pelo painel passa a receber 409 nesse caso ([legenda-ia-aprovacao-concorrente.md](legenda-ia-aprovacao-concorrente.md)).

## Propostas para o fechamento de lote (`00_docs/`)

- `riscos.md`, R-30: a parte «o painel de IA aberto não acompanha a edição feita no card» foi reproduzida e corrigida no frontend; os demais caminhos do risco continuam.
- Avaliar: concorrência no `PUT /fotos/{id}` (por exemplo, recusar aprovação de foto alterada desde a leitura) e o texto inicial do painel reaberto. Nenhuma decisão nova proposta.
