# Captura de tela pelo sistema e mover/apagar marcações

Data: 2026-12-31 · Pedido do dono: tirar o print pelo próprio sistema, com edição, e poder mover e apagar cada marcação.

## O que mudou

### Capturar tela
- Botão **Capturar tela** ao lado de "Colar da área de transferência" (visitas e ocorrências). O navegador pergunta qual aba, janela ou tela; o print abre no editor para recortar e marcar.
- Só um quadro é lido, e o compartilhamento termina em seguida. Nada é gravado nem transmitido além da foto que a pessoa salvar.
- A foto é gravada com origem `lightshot`, a mesma do print colado: não há valor novo no banco.
- O botão só aparece onde o navegador permite (computador, em HTTPS). Em celular ele não existe; lá valem a câmera e o envio de arquivo.
- Cancelar a escolha não mostra erro. Código em `03_frontend/lib/captura-tela.ts`.

### Mover ou apagar marcação
- Ferramenta nova na barra, tecla **V**: clicar na marcação seleciona, arrastar move, **Delete** (ou o botão da lixeira) apaga. Vale para todas as marcações, inclusive textos.
- Mover e apagar entram no desfazer/refazer. Esc com uma marcação selecionada só tira a seleção.
- Vale antes de salvar. Depois de salva, a imagem continua achatada (DEC-19).

### Foto inteira à vista no editor
- Foto maior que a tela agora aparece reduzida, inteira, em vez de exigir rolagem: um print de tela inteira não cabia. A imagem salva mantém a resolução original.
- Traço, texto e alças acompanham a redução, para terem o mesmo tamanho na tela em qualquer foto. Consequência: em foto grande, o traço salvo fica mais grosso em pixels do que antes.

## Verificação

| Comando | Resultado |
|---|---|
| `npx tsc --noEmit` | sem erros |
| `npm run lint` | 0 erros (24 avisos que já existiam) |
| `npm run test:unit` | 30 passed |
| `npm run build` | ok |
| `npx playwright test captura-mover foto-colar-lote foto-envio-miniatura` (API simulada) | 26 passed |
| Captura real no Chromium, sem simular `getDisplayMedia` (escolha automática) | a tela inteira abriu no editor |
| Suíte E2E completa, com backend | executada no CI do PR |

O teste "foto maior que a tela" de `foto-envio-miniatura.spec.ts` contava com a rolagem; passou a conferir a foto inteira à vista e a marca no ponto certo da resolução original.

Não verificado: captura de aba e de janela com a janela de escolha real, Firefox e Safari.

## O que não entrou

- Espessura em 3 níveis e marcações editáveis depois de salvas (camada JSON): seguem com a Garra (A-81 em parte, A-82).

## Para o fechamento de lote (00_docs/)

- `cliente_sugestoes/analise-lacunas.md`: A-81 passa a parcial (mover e apagar atendidos; falta a espessura).
- `DUVIDAS.md`: na pergunta sobre a DEC-19, tirar "selecionar/mover/apagar marcação", já decidido pelo dono em 2026-12-31.
- `arquitetura.md` §6: a captura pelo navegador passa a ser uma das entradas de print, junto do Lightshot.
- `status.md` e `backlog-tarefas.md`: registrar a entrega.
