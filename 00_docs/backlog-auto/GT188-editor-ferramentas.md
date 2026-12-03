# GT188 · Editor de anotação: linha, marca-texto, recorte, cor branca, refazer e atalhos

Origem: `00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` §9.1; análise A-78, A-79 e A-80 em `00_docs/cliente_sugestoes/analise-lacunas.md`.
Papel: frontend (`.github/agents/frontend.agent.md`). Data: 2026-12-02. Branch: `worktree-backlog-GT188` (worktree `backlog-GT188`), partindo da `main` em `28dcdb1` (`git merge --ff-only main`: fast-forward de `c01d373`).

## O que mudou

| Arquivo | Mudança |
|---|---|
| `03_frontend/components/photo-annotation-editor.tsx` | Barra única com 8 ferramentas, 6 cores, desfazer/refazer e, no recorte, trava 4:3 e "Aplicar recorte". Histórico de ações sem limite, atalhos de teclado, Enter/Esc. A seção de legenda com `LegendaContador` (GT187) foi mantida sem alteração (`:1088` em diante). |
| `03_frontend/e2e/anotacao-editor-reabrir.spec.ts` | O caso existente continua igual (o botão "Retângulo" ainda casa por nome: o nome acessível passou a ser "Retângulo (R)"). Caso novo: abrir, marcar com linha (L + Shift) e marca-texto (H), Ctrl+Z duas vezes, Ctrl+Y, Ctrl+Shift+Z, Enter para salvar; confere os pixels na tela e no arquivo enviado. |
| `00_docs/backlog-auto/GT188-editor-ferramentas.md` | Este Doc. |

Sem variável de ambiente nova, sem dependência nova (`fabric` 7.4.0 e `lucide-react` já existiam).

## Comportamento implementado

Barra (`role="toolbar"`, "Ferramentas de marcação"), botões só com ícone; cada um tem `aria-label` e `title` com o atalho:

| Ferramenta | Atalho | Como funciona |
|---|---|---|
| Recorte | C | Arrasta um retângulo tracejado com alças (cantos e bordas, sem rotação). Botão "4:3" trava a proporção (só alças de canto, escala uniforme). "Aplicar recorte" ou Enter recorta; Esc ou trocar de ferramenta descarta o retângulo. O recorte muda só a vista do canvas (`setDimensions` + `setViewportTransform`), então a imagem achatada sai com o tamanho da área recortada. Salvar com recorte pendente aplica o recorte antes de achatar. Recortes sucessivos são limitados à área visível. |
| Caneta | P | Traço livre (`PencilBrush`), espessura 3. |
| Linha reta | L | Clica e arrasta; Shift trava em múltiplos de 45° (0°, 45°, 90°...). |
| Seta | A | Haste + ponta triangular cheia proporcional à espessura (`max(12, 5 × espessura)`), em um único `Path`. Shift trava como a linha. |
| Retângulo | R | Moldura vazada; agora pode ser arrastado em qualquer direção. |
| Elipse | E | Mantida. O atalho E não está na lista do cliente (ver propostas). |
| Marca-texto | H | `PencilBrush` com a cor em `rgba(..., 0,4)` e espessura 18: translúcido, não cobre o fundo. |
| Texto | T | Clique cria a caixa "Texto" já em edição e com o texto selecionado (digitar substitui). Fundo semitransparente claro; escuro para texto branco ou amarelo. Caixa que sai da edição vazia é removida (e sai do histórico). Clicar num texto existente com a ferramenta Texto edita esse texto. |
| Cores | 1 a 6 | Vermelho `#ef4444` (padrão), amarelo `#facc15`, azul `#3b82f6`, verde `#16a34a`, preto `#111827`, branco `#ffffff`. Vale para caneta, linha, seta, retângulo, elipse, marca-texto e texto. |
| Desfazer | Ctrl+Z | Pilha de ações sem limite na sessão: cada marca é uma ação; o recorte guarda a vista anterior e a nova. |
| Refazer | Ctrl+Y ou Ctrl+Shift+Z | Ação nova limpa o que havia para refazer. |
| Salvar | Enter | Com recorte pendente, Enter confirma o recorte; o próximo Enter salva. Enter sobre um botão focado não aciona o botão (sempre recorte/salvar). |
| Cancelar | Esc | O próprio Dialog do Radix fecha e chama `onCancel`. Com recorte pendente, Esc só descarta o recorte. |

Atalhos ignorados quando o foco está em `input`, `textarea`, `select` ou `contentEditable` (legenda e o textarea oculto do Fabric durante a edição de texto). Nesse caso o Esc também não fecha o editor (o Fabric usa o Esc para sair da edição do texto). Atalhos de ferramenta e cor também são ignorados com Ctrl/Cmd ou Alt.

Salvamento: igual ao anterior (DEC-19), `canvas.toDataURL({ format: "png" })` com a imagem achatada. Não há camada JSON, espessura em 3 níveis nem selecionar/mover/apagar marcação (perguntas 5 e 6 da análise).

### Correções encontradas no caminho

- **Traço livre não desenhava no Fabric 6+.** O Fabric 6/7 não cria `freeDrawingBrush` sozinho (`node_modules/fabric/dist/index.mjs`: nenhuma chamada a `new PencilBrush`; o modo desenho só chama `this.freeDrawingBrush && ...`). O código antigo só configurava o pincel "se existir". Agora o editor cria um `PencilBrush` ao montar o canvas (`photo-annotation-editor.tsx:501`).
- **Seta sem ponta.** A "seta" antiga era um `Line` sem ponta. Agora tem ponta (§9.1: "ponta proporcional à espessura").
- **Texto não entrava em edição dentro do diálogo.** O Fabric põe o textarea oculto no `document.body` por padrão, fora do foco preso pelo Radix. Agora usa `hiddenTextareaContainer` = contêiner do canvas, dentro do diálogo, e só entra em edição no `mouse:up`, depois de o mousedown mudar o foco.
- **Marcações deixaram de ser selecionáveis/arrastáveis.** Antes cada forma nova ficava ativa com alças, e arrastar sobre uma forma existente a movia (sem histórico). Agora só o texto (com a ferramenta Texto) e o retângulo de recorte recebem clique. Mover/apagar marcação fica para a decisão A-81.

## Validação

Ambiente: worktree sem `node_modules`. O da `main` está desatualizado (`fabric` 6.9.1 instalado contra 7.4.0 no lock), por isso rodei `npm ci --no-audit --no-fund` no worktree: exit 0, só avisos `install-scripts`.

| Comando (em `03_frontend/`) | Resultado |
|---|---|
| `npm run lint` | `✔ No ESLint warnings or errors` (rodado depois do componente e de novo depois do spec) |
| `npx eslint e2e/anotacao-editor-reabrir.spec.ts components/photo-annotation-editor.tsx` | exit 0, sem saída |
| `npx tsc --noEmit -p .` (inclui `e2e/**`) | exit 0 |
| `npm run build` | exit 0, `✓ Compiled successfully in 67s`, export estático gerado |

### E2E (`e2e/anotacao-editor-reabrir.spec.ts`): rodou, mas falhou no preparo dos dados, antes do editor

Stack no ar: `garra-postgres` (5433), `garra-backend` (8000, `/health` 200), `garra-minio`, `garra-frontend` (3000). O front em 3000 é o container, com o código da `main`, e o backend só libera CORS para `http://localhost:3000` (`BACKEND_CORS_ORIGINS`). Para testar o código deste worktree, rodei o spec com um config temporário, não versionado e já apagado (`playwright.gt188-tmp.config.ts`): estende `playwright.config.ts`, serve o `out/` deste worktree com `node e2e/servir-out.mjs` na porta 3188 e abre o Chromium com `--disable-web-security`.

Resultado: **os 2 casos falharam no `prepararInspecao`**, antes de abrir o editor:

```
Error: Falha ao criar Responsavel de teste: 500 {"type":"https://garra-engenharia/erros/erro-interno",...,"instance":"/api/v1/responsaveis"}
```

Causa, no log do `garra-backend`: `sqlalchemy.exc.ProgrammingError: column "titulo_profissional" of relation "responsaveis" does not exist`. O banco de dev `garra_engenharia` está atrás do código do backend em execução (falta uma migration). Não rodei `alembic upgrade` no banco de dev compartilhado. **O E2E do editor fica sem resultado:** é preciso rodar de novo depois de migrar o banco de dev (ou contra uma stack migrada).

O runner ficou parado ao encerrar o `webServer` (sintoma conhecido do `taskkill` no Windows, `03_frontend/e2e/README.md`). Encerrei só os processos desta execução (servidor na 3188 e os dois `node` do runner com o config temporário) e apaguei `test-results/`.

### Sanidade da API do Fabric 7.4 (fora do repositório)

Para não depender só do E2E, um script Playwright temporário (`$CLAUDE_JOB_DIR/tmp/fabric-sanidade.mjs`, fora do repo) carregou `node_modules/fabric/dist/index.min.js` numa página em branco e conferiu cada premissa usada pelo editor. Saída:

```
{"versao":"7.4.0","paths":1,
 "antes":{"largura":320,"marcaTexto":[240,67,67,102],"linhaInicio":[59,130,246,255],"linhaFim":[59,130,246,255],
          "setaHaste":[22,163,74,255],"setaPonta":[21,162,73,255],"setaAsa":[22,163,74,255],"foraDaSeta":[0,0,0,0]},
 "pontoCena":{"x":40,"y":90},
 "recorte":{"tamanho":[200,120],"haste":[22,163,74,255],"marcaTexto":[240,67,67,102],"textareaNoConteiner":true,"editando":true}}
```

O que a saída mostra:
- `PencilBrush` com cor `rgba(239,68,68,0.4)` desenhado com mouse real gera um `path:created` e pixel com alfa 102 (≈ 0,4).
- `Line` com origem no canto, arrastada da direita para a esquerda, cobre os dois extremos.
- O `Path` da seta tem haste, ponta e asa no lugar, e fica vazio fora dela.
- Com `setDimensions(200x120)` + `setViewportTransform([1,0,0,1,-30,-80])`, o `toDataURL` sai 200x120 com as marcas deslocadas. O `getScenePoint` converte o clique para a cena.
- O `Textbox` com `hiddenTextareaContainer` entra em edição com o foco no textarea dentro do contêiner.

Isso não substitui o E2E: a parte React (atalhos, histórico, barra) não foi exercitada no navegador.

Memória livre no momento da validação: cerca de 580 MB. Por isso não subi `next dev` nem outro build para um harness da página.

## Propostas de decisão (para o fechamento de lote)

1. **Atalho E para a elipse.** O cliente não lista a elipse; foi mantida (pedido da tarefa) com o atalho E.
2. **Marcações não selecionáveis** enquanto A-81 (mover/apagar) não for decidida. Antes elas podiam ser arrastadas sem entrar no histórico.
3. **Enter com recorte pendente confirma o recorte**, e Esc com recorte pendente só o descarta. Salvar pelo botão com recorte pendente aplica o recorte antes de achatar.
4. **Esc não fecha o editor com o foco na legenda.** É a regra de "ignorar atalhos em campo de texto"; evita perder a legenda digitada.

## Para o fechamento de lote (00_docs)

- `00_docs/cliente_sugestoes/analise-lacunas.md`: A-78, A-79 e A-80 passam de "parcial" para atendidos no editor. A-81 a A-86 continuam pendentes de decisão.
- `03_frontend/README.md`: citar os atalhos do editor, se houver seção do editor.
- `03_frontend/e2e/README.md`: registrar que o `node_modules` da `main` estava com `fabric` 6.9.1, fora do lock (7.4.0).
- Rodar de novo `npx playwright test e2e/anotacao-editor-reabrir.spec.ts` depois de migrar o banco de dev. O container `garra-frontend` precisa servir o código já integrado.
