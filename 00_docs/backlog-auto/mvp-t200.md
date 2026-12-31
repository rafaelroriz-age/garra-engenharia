# T200 — Abrir documento técnico da edificação

## Conferência das afirmações da tarefa
| Afirmação | No código antes da mudança |
|---|---|
| (1) não há como baixar o documento | confirmado: só existia o `POST` |
| (2) a tela de detalhe não abre o documento | confirmado: só nome e tipo |
| (3) o envio chama `load()` e desmonta o formulário | confirmado: `load()` liga o esqueleto |
| (4) upload ao storage em `asyncio.to_thread` | **já estava resolvido** em `app/api/v1/edificacoes.py`; sem mudança |

## O que mudou
- Backend: `GET /api/v1/edificacoes/{id}/documentos/{indice}/download` (auditor e auxiliar), com URL assinada de 15 min.
  O cliente informa só a posição na lista `documentos_tecnicos`, nunca a chave.
  Como o `PUT` aceita essa lista como JSON livre, só é assinada chave sob `edificacoes/{id}/documentos/`.
  Item inexistente, chave fora desse prefixo ou arquivo ausente no storage dão 404.
- `openapi/openapi.json` regenerado.
- Tela de detalhe: botão **Abrir** por documento (desativado em modo leitura). O Service Worker já não cacheia `/documentos` nem `/download`.
- Envio de documento: atualiza só a lista com a resposta do `POST`, sem chamar `load()`.
- Formulário de edificação: deixou de reenviar `documentos_tecnicos` no `PUT` (o backend preserva a lista ausente, DEC-59).
  Assim, salvar não apaga um documento anexado em paralelo.
- Testes: `tests/test_documentos_tecnicos.py` (download e `POST`) e `e2e/documentos-tecnicos.spec.ts` (API simulada).

## Verificação (2026-12-31, Windows, PostgreSQL descartável em `localhost:55433`)
- `alembic upgrade head` em banco próprio: ok.
- `pytest tests/test_documentos_tecnicos.py tests/test_protecoes_mvp.py tests/test_openapi_versionado.py`: 27 passaram.
- `ruff check .`: limpo.
- `npm run lint`: 0 erros, 24 avisos.
- `next build --webpack`: ok. O `npm run build` (Turbopack) **não rodou até o fim**: o `node_modules` veio por junção
  de outro worktree com o mesmo `package-lock.json`, e o Turbopack recusa arquivos fora da raiz. O CI roda o build normal.
- `playwright test e2e/documentos-tecnicos.spec.ts` sobre o export estático: 1 passou.
- Não rodou: suíte completa do backend e dos E2E (ficam no CI) e envio/download contra o R2 real.

## Para o fechamento de lote
- `00_docs/engenharia-mvp.md`: T200 deixa de ser lacuna (seções 5, linha RF-01, e 8).
- Decisão proposta: documento técnico é identificado pela posição na lista. Se vier a existir remoção ou reordenação,
  passar a gravar um `id` por item.
- Fora do escopo, vale uma tarefa: o `POST` grava o `Content-Type` informado pelo navegador. No R2, um `.pdf` enviado
  como `text/html` por um auditor abriria como HTML (no domínio do storage). Sugestão: derivar o tipo da extensão.
- A conferir em celular: o botão usa `window.open` depois da chamada à API, como o portal e a tela de relatório;
  alguns navegadores móveis bloqueiam essa janela.
