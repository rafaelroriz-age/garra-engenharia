# Tela de emissão: avisos, pendências, emissão simultânea e queda de conexão

**Tarefa:** T198 · **Refs:** RF-06, RN-03, RN-08, RN-10, RN-12, RNF-06 · **Contexto:** `00_docs/engenharia-mvp.md`, `mvp-t197.md`

## Afirmações do enunciado conferidas no código (antes da mudança)

| Afirmação | Situação encontrada |
|---|---|
| A emissão devolve `avisos` e a tela deve mostrá-los | O backend devolve; o front ignorava e o tipo `RelatorioEmitido` não tinha o campo. |
| 422 pode vir com ocorrências sem foto | Confirmado. A tela listava tudo como "campo faltante", sem link. |
| 503 com emissão em andamento | Já aparecia pelo `ApiErrorAlert` (título e `detail`). Só ganhou teste. |
| Impedir clique duplo | O botão já tinha `disabled={emitindo}`. Foi acrescentada trava síncrona (`useRef`). |
| Queda de conexão | Mostrava "Falha de conexão... tente novamente", sem recarregar a lista. |

## O que mudou (`03_frontend`)

- `components/relatorio/emissao-versoes.tsx`:
  - avisos da versão emitida em alerta (`role="alert"`), lista "Avisos da emissão", citado também na região `status`;
  - 422 separado em "Campos faltantes" e "Ocorrências sem foto"; cada ocorrência é link para `/inspecoes/ocorrencias?id=<inspeção>`;
  - resposta perdida (status 0, 502, 504, 520, 522, 524, 530 ou `ModoLeituraError`): alerta que manda conferir as versões antes de emitir de novo, recarrega a lista e oferece "Atualizar lista";
  - a lista também é recarregada ao entrar e sair do modo leitura.
- `lib/types.ts` (`avisos`) e `lib/api-client.ts` (`ocorrencia_id` no erro de campo).
- `e2e/relatorio.spec.ts`: testes (10) a (13).

## Testes

`node_modules` temporário (`npm ci`), porque os do PC são de Next 14/15 e o lockfile pede Next 16; removido ao final, junto com `.next` e `out`.

- `npm run lint`: 0 erros, 24 avisos. O de `emissao-versoes.tsx` (`set-state-in-effect`) é do efeito de carga que já existia.
- `npm run build`: concluído, 22 páginas estáticas.
- `E2E_BASE_URL=http://localhost:3198 npx playwright test e2e/relatorio.spec.ts`, contra o `out/` servido por `e2e/servir-out.mjs` (`E2E_OFFLINE_PORTA=3198`), API mockada: **13 passed**.

**Não rodou:** suíte E2E completa (fica para o CI), backend (não tocado) e o caminho do modo leitura (`ModoLeituraError`), que exige o build do config próprio e não tem teste novo.

## Ressalvas

- O link leva à lista de ocorrências da inspeção, não à ocorrência: a página só aceita o id da inspeção. A lista marca "sem foto", mas não mostra o "nº" citado na mensagem.
- Os avisos não são gravados: somem ao sair da tela.
- Se a resposta se perde e o servidor ainda está gerando, a lista recarregada pode não ter a versão nova; o texto pede a conferência e há o botão para atualizar.

## Para o fechamento de lote

- `engenharia-mvp.md`: RN-03/RN-08 e RN-10/RN-12 passam a ter tela.
- `03_frontend/README.md`: citar o tratamento do retorno da emissão.
- Melhoria proposta: abrir a ocorrência direto pela URL e mostrar o número na lista.
