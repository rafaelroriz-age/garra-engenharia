# Seletores de edificação com todas as páginas (R-34)

- **Tarefa:** T165 · **Papel:** Engenheiro Frontend · **Branch:** `worktree-backlog-T165` (com a `main` em `e6d21d2`), sem push.
- **Origem:** R-34 e [snapshot-coleta-banco.md](snapshot-coleta-banco.md), seção "Limitação do produto".

## Alteração

- **Helper novo** `03_frontend/lib/edificacoes.ts` (`listarTodasEdificacoes`): pede `/edificacoes?page=N&page_size=100` até alcançar `total` ou receber página vazia. Resposta em array é devolvida direto, com um pedido só. Itens repetidos entre páginas (cadastro durante a leitura) são removidos por `id`. Erro em qualquer página propaga: não há lista parcial.
- **Três seletores** passam a usar o helper: filtro (`app/contratos/page.tsx`), cadastro (`app/contratos/contrato-form.tsx`) e dashboard (`app/dashboard/page.tsx`). Tratamento de erro e visual não mudaram. A coluna com o nome da edificação na lista de contratos usa a mesma lista, então deixa de mostrar "—" para as que estavam além da 100ª.
- **Coletor do snapshot** (`04_backend/app/services/snapshot/coletor.py`): grava todas as páginas de `page_size=100` e **deixou de pedir `/edificacoes` sem query**, que nenhuma tela usa mais.
- Contrato da API inalterado. Nenhuma variável de ambiente, migration ou dependência nova.

## Compatibilidade no modo leitura

`resolverRota` (`lib/modo-leitura.ts`, não alterado) usa a chave exata e, se ela faltar, junta as páginas gravadas do mesmo caminho. Os dois casos de versões diferentes de front e snapshot estão cobertos em `lib/modo-leitura.test.ts`:

| Caso | Resultado |
|---|---|
| Front antigo (dashboard sem query) com snapshot novo | responde pelas páginas gravadas, até 100 itens (antes: 20) |
| Front novo com snapshot antigo (sem `page=2&page_size=100`) | a página 2 sai da junção das páginas de 10 já gravadas |

## Testes

- `lib/edificacoes.test.ts` (novo, incluído em `test:unit`): várias páginas, total múltiplo de 100, lista vazia, página vazia antes do `total`, item repetido, array e falha na página 2.
- `tests/test_snapshot.py::test_coleta_grava_todas_as_paginas_dos_seletores` (novo): API falsa com 230 edificações, sem banco; exige as páginas 1 a 3, sem a 4 e sem a chave sem query. Em `test_coleta_contem_rotas_esperadas` saiu a exigência de `/api/v1/edificacoes`.
- `e2e/seletores-edificacao.spec.ts` (novo): 230 edificações mockadas; os três seletores oferecem e selecionam a última. Roda no config padrão, só precisa do front servido.

## Comandos e resultado

Em `03_frontend/` (após `npm ci`):

```
npm run test:unit   -> tests 30, pass 30, fail 0
npm run lint        -> No ESLint warnings or errors
npm run build       -> Exporting (2/2), 16/16 páginas
E2E_OFFLINE_PORTA=3165 node e2e/servir-out.mjs   (em segundo plano, encerrado depois)
E2E_BASE_URL=http://localhost:3165 npx playwright test e2e/seletores-edificacao.spec.ts --workers=1
                    -> 2 passed (8.1s)
```

Em `04_backend/` (venv do checkout principal, código do worktree):

```
alembic upgrade head              (banco descartável garra_t165_tmp, em localhost:5433) -> sem erro
ruff check . --no-cache           -> All checks passed!
pytest tests/test_snapshot.py -q  -> 12 passed in 132.34s
```

- Do `.env` principal foram carregadas só `POSTGRES_*`, `MINIO_*` e `JWT_SECRET_KEY`; `LEGENDA_IA_PROVEDOR=fake`.
- O primeiro `npm ci` terminou com `npm error`; a segunda execução instalou normalmente. A causa não foi investigada.
- Limpeza: `garra_t165_tmp` apagado, porta 3165 livre, nenhum processo Node do run restante. Nenhum container foi criado.

**Não rodado:** a suíte completa do backend (a tarefa pede só este arquivo); os demais specs E2E, que exigem a stack real (o front em `localhost:3000` é um container com build anterior); o modo leitura ponta a ponta (`playwright.modo-leitura.config.ts`).

## Limites que restam

- A API ordena só por `nome` (`edificacao_repository.list_paginated`). Com nomes iguais na divisa de duas páginas, o PostgreSQL não garante a ordem, e uma edificação pode ser repetida (o helper remove) ou omitida. Vale também para a tela paginada de Edificações.
- Cada seletor faz um pedido por 100 edificações, em sequência. O `<select>` nativo fica longo com centenas de itens.
- A tabela de rotas em [snapshot-cifrado.md](snapshot-cifrado.md) (linhas de `/api/v1/edificacoes`) ficou desatualizada; não foi editada por estar fora do `Toca` da tarefa.

## Para o fechamento de lote

- **Decisão proposta:** nenhuma.
- **Riscos/ações:** encerrar R-34; atualizar as duas linhas de `snapshot-cifrado.md` (sem query: removida; `page=N&page_size=100`: todas as páginas, usada por contratos e dashboard); avaliar desempate `order_by(Edificacao.nome, Edificacao.id)` no backend; busca por nome no seletor, se a lista crescer muito.
