# READMEs das GT182 e GT188 · pendências de documentação

Origem: seções "Para o fechamento de lote (00_docs/)" de `GT182-exportacao-completa.md` e `GT188-editor-ferramentas.md`.
Papel: Engenheiro de Software. Doc de execução; não é documento de gestão (o backlog, kanban, status, decisões e riscos continuam para o integrador).

## O que mudou

| Arquivo | Mudança |
|---|---|
| `04_backend/README.md` | Seção nova "Exportação completa em ZIP (GT182)", antes de "Como rodar os testes": rota `GET /api/v1/exportacao` (só `auditor`), conteúdo do ZIP, o que fica de fora, `manifesto.versao = "1.0"`, esquema em `app/data/exportacao.schema.json`. |
| `03_frontend/README.md` | Seção nova "Editor de anotação de fotos (GT188)", antes de "Referências": ferramentas com tecla e atalhos, copiados de `components/photo-annotation-editor.tsx`. |
| `03_frontend/e2e/README.md` | Seção nova "Versão do `fabric` no E2E do editor (GT188)", antes de "Cuidados": `fabric` 6.9.1 no `node_modules` da `main`, fora do lock; correção `npm ci` a partir de `03_frontend`. |
| `00_docs/backlog-auto/readmes-gt182-gt188.md` | Este Doc. |

Nenhum código de produção, teste, migration, variável de ambiente ou dependência foi alterado.

## Conferência feita (leitura de código)

- **GT182 (backend):** `app/api/v1/exportacao.py` declara `GET /api/v1/exportacao` com `Depends(require_auditor)` e `FileResponse` `application/zip`. `exportacao_service.py` tem `VERSAO_FORMATO = "1.0"` e a lista explícita `ENTIDADES` (sem tokens nem tabelas de IA). `EXCLUIDOS` e o cabeçalho do serviço confirmam a lista de exclusões. `tests/test_exportacao.py` cobre 403 para auxiliar e cliente e 401 sem token. O esquema `app/data/exportacao.schema.json` existe e declara `$schema` Draft 2020-12.
- **GT188 (frontend):** `TOOL_OPTIONS` em `photo-annotation-editor.tsx` define C (recorte, 4:3), P, L e A (Shift trava 0°/45°/90°), R, E, H e T. O handler de teclado trata 1 a 6 (cores), Ctrl+Z, Ctrl+Y, Ctrl+Shift+Z, Enter e Esc, e ignora atalhos quando o foco está em campo de texto. Nada foi acrescentado além do que está no código.
- **GT188 (fabric):** `03_frontend/package.json` pede `^7.4.0`; `package-lock.json` (lockfileVersion 3) fixa `node_modules/fabric` em `7.4.0`. A versão 6.9.1 vem do Doc da GT188, não foi reproduzida aqui.

## Testes e builds

- **Não rodados.** Esta tarefa era só texto: sem `pytest`, `ruff`, `npm run lint`, `npm run build` nem Playwright. Nenhum container foi subido ou derrubado.
- Mudança só em Markdown; não altera nenhum teste de deriva (o `openapi.json` não depende de README).

## Pendências e observações

- `04_backend/README.md` tem um cabeçalho `## ` vazio logo antes de "Como rodar os testes" (já existia). Não foi tocado, para manter o diff restrito à tarefa.
- Para o fechamento de lote, em `00_docs/` (sem editar aqui):
  - `00_docs/cliente_sugestoes/analise-lacunas.md`: A-78, A-79 e A-80 passam de "parcial" para atendidos no editor; A-81 a A-86 seguem pendentes (GT188). A-13, I-08 e I-22 passam de "ausente" para "atendido (fotos armazenadas)"; o "original" depende da pergunta 5 (C-06) (GT182).
  - Propostas de decisão, da GT182 (se aceitas, viram DEC nova em `decisoes.md`): (1) formato de exportação versionado (`manifesto.versao = "1.0"`), com atualização do esquema a cada mudança de coluna; (2) fora da exportação: e-mail de login e hash de senha, URLs assinadas, tokens de acesso, tabelas e catálogos de IA; (3) validação de esquema nos testes sem `jsonschema`, para não criar dependência.
  - Risco da GT182 (para `riscos.md`): em base grande, leitura integral das tabelas e download de um binário por vez em memória.
  - Da GT188, para o E2E: rodar de novo `npx playwright test e2e/anotacao-editor-reabrir.spec.ts` depois de migrar o banco de dev, com o container `garra-frontend` servindo o código já integrado. Não executado aqui.
