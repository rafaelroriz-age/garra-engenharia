# T120 — Frontend: editar responsável já cadastrado (R-20, item 1)

## O que mudou

- `03_frontend/app/responsaveis/page.tsx`: botão **Editar** em cada item, só para o auditor
  (`useUsuarioAtual`), desabilitado em modo leitura. Abre um diálogo na própria página
  (sem rota nova, compatível com `output: "export"`).
- `03_frontend/app/responsaveis/responsavel-form.tsx`: modo de edição (prop `responsavel`),
  preenchido com os dados atuais, inclusive título e qualificações.
- `03_frontend/lib/api-client.ts` e `lib/types.ts`: `responsaveis.atualizar` e `ResponsavelUpdateInput`.
- `03_frontend/e2e/responsaveis-editar.spec.ts`: spec novo, API mockada.

## Semântica do `PUT /responsaveis/{id}`

- Só vão os campos que mudaram (comparação após a mesma normalização do cadastro).
- Campo esvaziado vai como `null`.
- `assinatura_storage_key` só vai quando há imagem nova.
- `usuario_id` nunca é enviado (o formulário não o edita), então o vínculo com o portal é preservado.
- Sem alteração, o diálogo fecha sem chamar a API.

## Erros

403, 404 e 422 têm título e texto próprios em português. No 422, as mensagens do Pydantic (em inglês)
são trocadas por "<campo>: valor inválido.". No 409 o título é próprio e o texto é o `detail` do
backend, que já está em português. O mesmo tratamento passou a valer para o cadastro.

## Limites conhecidos

- A edição não **remove** a assinatura, só a substitui (não foi pedido).
- A imagem da assinatura atual não é exibida: `ResponsavelRead` devolve só a `storage_key`, sem URL.
  A tela informa que já há assinatura cadastrada.

## Validação (em `03_frontend`)

| Comando | Resultado |
|---|---|
| `npm ci --prefer-offline` | ok (o worktree não tinha `node_modules`) |
| `npm run lint` | sem avisos nem erros |
| `npm run build` (1ª vez) | falhou no `next/font/google` (`IBM_Plex_Sans`, `TypeError: Cannot read properties of null`) |
| `npm run build` (2ª vez, sem mudar nada) | passou; `/responsaveis` estática (7,66 kB) |
| `npx playwright test responsaveis-editar.spec.ts` | **8 passed** (16,3 s) |

O spec rodou contra o `out/` desse build, servido por
`E2E_OFFLINE_PORTA=3187 node e2e/servir-out.mjs` com `E2E_BASE_URL=http://localhost:3187`.
Ele bloqueia o Service Worker, que no build de produção interceptaria as chamadas mockadas.
Não houve teste contra o backend real. O backend não foi alterado (`pytest`/`ruff` não se aplicam).

## Para o fechamento de lote

- `00_docs/projeto/riscos.md`: marcar o item 1 do R-20 como resolvido.
- `03_frontend/README.md`: citar a edição de responsáveis, se a tela for listada.
- Sem decisão nova (DEC) proposta.
