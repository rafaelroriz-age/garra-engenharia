# Aprovação de legenda IA sobre versão desatualizada: controle otimista (T144)

Data: 2026-11-26 · Base: [legenda-painel-sincronia.md](legenda-painel-sincronia.md) («Outra aba ou outro
usuário»), [foto-aprovacao-trava-linha.md](foto-aprovacao-trava-linha.md) (a trava serializa e a última
escrita vence), DEC-42 em [decisoes.md](../projeto/decisoes.md), R-30.

## Problema

O auditor podia aprovar a partir de uma tela desatualizada: outra aba ou outro usuário editou a `legenda`
ou regerou a sugestão depois que o painel foi aberto. A trava de linha (`get_by_id_para_atualizacao`)
apenas serializa as escritas; a aprovação gravava por cima do que o auditor nunca viu.

## Decisão proposta (para virar DEC-XX no fechamento de lote)

| Campo | Valor |
|---|---|
| **Decisão proposta** | (P1) `PUT /fotos/{id}` aceita `versao_lida: {legenda, legenda_ia_gerada_em}`, o que o cliente mostrava. (P2) Só na aprovação (`aprovar_legenda_ia: true`), com a linha já travada em `foto_service.atualizar`, o servidor compara `legenda` (`null` ≡ `""`) e `legenda_ia_gerada_em` (instante, qualquer fuso) com a linha; divergência = **409** `legenda-ia-desatualizada` (RFC 7807, `ConflictError`) e nada é gravado. (P3) O campo é **opcional**: ausente, a aprovação segue sem conferir (clientes antigos). Sem aprovação, é ignorado. (P4) `GET /fotos/{id}` (equipe) para o cliente recarregar a foto depois do 409. (P5) No painel, o 409 mostra aviso, recarrega a foto e mantém o texto digitado; a nova aprovação leva a versão recarregada. |
| **Por que esse marcador** | Sem migration: `legenda_ia_gerada_em` muda a cada geração (inclusive acerto de cache, `foto_service.gerar_legenda_ia`), e `legenda` cobre a edição manual e a aprovação concorrente com outro texto. Um contador de versão (`version_id_col`) cobriria tudo, mas exige coluna nova. |
| **Consequências** | Cliente sem `versao_lida` (ou chamada direta à API) continua com «última escrita vence». Mudanças em `alertas_ia`/`pendencias_ia`/`nivel_certeza_ia` sem nova geração, ou em `ordem`, não geram conflito (só acontecem junto de uma geração, que muda o instante). Duas aprovações com o mesmo texto não conflitam (resultado idêntico, exceto `aprovado_por_id/em`, que ficam com a última). A edição comum (sem aprovar) segue sem controle otimista. |

## O que mudou

### Backend (`04_backend/`)

- `app/schemas/foto.py`: `FotoVersaoLida` e `FotoUpdatePayload.versao_lida` (opcional, padrão `None`).
- `app/services/foto_service.py`: `_versao_divergente` e a checagem dentro do ramo de aprovação de
  `atualizar`, depois do `SELECT ... FOR UPDATE` e antes das demais recusas de aprovação
  (`legenda-ia-sem-sugestao`, `legenda-aprovada-vazia`); `obter` para a leitura.
- `app/api/v1/fotos.py`: `GET /fotos/{foto_id}` (`require_equipe`, como o `PUT`; 404
  `foto-nao-encontrada`). O 403 do auxiliar na aprovação continua antes da conferência.
- Mapeamento para 409: `app/core/errors.py::ConflictError` (já existente), `title` «Conflito de estado».
- Sem migration, sem variável de ambiente.

Consumidores de `aprovar_legenda_ia` (grep): `03_frontend/lib/api-client.ts` (`legendaIA.aprovar`, único
chamador real, via `components/legenda-ia-painel.tsx`) e testes. Todos os testes de backend que aprovam
sem `versao_lida` continuam válidos (campo opcional).

### Frontend (`03_frontend/`)

- `lib/types.ts`: `FotoVersaoLida` e `FotoUpdateInput.versao_lida`.
- `lib/api-client.ts`: `ApiError.type` (o `type` do RFC 7807 já chegava em `ProblemDetails`, mas não era
  guardado); `legendaIA.aprovar(fotoId, legenda, versaoLida)`; `legendaIA.obter(fotoId)`
  (`GET /fotos/{id}`); `isLegendaIADesatualizada(err)`.
- `components/legenda-ia-painel.tsx`: envia `versao_lida` com `foto.legenda` e
  `foto.legenda_ia_gerada_em` da prop (a string da API, sem converter). No 409: fecha a confirmação,
  mostra o alerta «A foto mudou em outra aba ou por outro usuário» (legenda e sugestão atuais, botões
  «Usar a sugestão atual» e «Usar a legenda atual»), recarrega a foto pelo `GET`, repassa ao card via
  `onFotoAtualizada` e mantém o texto do campo (passa a contar como rascunho diante da legenda recarregada).
  Falha no `GET` aparece no `ApiErrorAlert`; o marcador continua o antigo e a próxima aprovação volta a dar
  409 e a tentar recarregar.
- **Outros arquivos alterados** (fora dos três indicados): as expectativas do corpo do `PUT` de aprovação
  passam a incluir `versao_lida` em `e2e/legenda-ia-aprovacao.spec.ts`, `e2e/legenda-ia.spec.ts` e
  `e2e/legenda-painel-sincronia.spec.ts` (2 asserções). Nenhum componente além do painel mudou.

## Testes

### Backend: rodou

A partir de `04_backend` do worktree, com o venv `04_backend/.venv` do checkout principal, `POSTGRES_*`,
`MINIO_*` e `JWT_*` de `05_infra/.env`, `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5433`,
`POSTGRES_DB=garra_engenharia_test`, `MINIO_HOST=127.0.0.1` (containers `garra-postgres` e `garra-minio`
já no ar). Um arquivo por vez.

| Comando | Resultado |
|---|---|
| `alembic upgrade head` / `alembic current` | sem erro; `d3e7a1c5f9b2 (head)` |
| `pytest tests/test_legenda_ia_aprovacao_concorrente.py -v` (novo) | `11 passed in 61.43s` |
| Mesmo arquivo com a checagem trocada por `if False:` (temporário, revertido) | `5 failed, 6 passed` (os 5 que esperam 409) |
| `pytest tests/test_legenda_ia_aprovacao.py -q` | `6 passed in 42.98s` |
| `pytest tests/test_legenda_ia_endpoints.py -q` | `14 passed in 69.36s` |
| `pytest tests/test_foto_aprovacao_concorrencia.py -q` (helpers reaproveitados) | `4 passed in 9.77s` |
| `pytest tests/test_legenda_ia_corridas.py -q` | `6 passed in 12.72s` |
| `ruff check .` | `All checks passed!` |

`tests/test_legenda_ia_aprovacao_concorrente.py` cobre: `GET /fotos/{id}` (200, 404, 403 do cliente);
aprovar com a versão atual; sugestão regerada depois da leitura (409, foto igual à de antes); legenda
editada depois da leitura (409); segunda aprovação com outro texto sobre a mesma versão (409); `null` ≡
`""`; sem `versao_lida` aprova como antes (limitação); `versao_lida` sem aprovar é ignorada; 403 do
auxiliar antes da conferência; **concorrência real** (duas conexões, edição pausada com a trava, a
aprovação espera em `Lock` no `pg_stat_activity`, relê e recebe 409); instante em outro fuso conta como o
mesmo. A parte concorrente é síncrona com `asyncio.run`: na primeira versão, com testes `async` do
pytest-asyncio depois dos testes com `TestClient` (`asyncio.run` em `_nova_foto`), 2 testes falharam com
`RuntimeError: There is no current event loop`; isolados passavam.

A suíte completa do backend **não** foi rodada (só os arquivos acima), pela memória da máquina.

### Frontend: NÃO rodou

O worktree nasceu sem `node_modules`. `npm ci --no-audit --no-fund` passou de 10 min e, em segundo plano,
foi **encerrado pelo Claude Code por falta de memória na máquina**; não foi reiniciado. Por isso não
rodaram: `npm run lint`, `npm run build`, `e2e/legenda-painel-conflito.spec.ts` (novo),
`e2e/legenda-ia-aprovacao.spec.ts`, `e2e/legenda-painel-sincronia.spec.ts` e `e2e/legenda-ia.spec.ts`.
O `node_modules` do worktree pode ter ficado incompleto (ignorado pelo git).

Para rodar depois, a partir de `03_frontend/` do worktree (PowerShell, `03_frontend/e2e/README.md`):

```powershell
$env:Path += ';C:\Windows\System32'
npm ci
npm run lint
npm run build                       # gera out/
$env:E2E_OFFLINE_PORTA='3144'; node e2e/servir-out.mjs   # outro terminal; porta livre
$env:E2E_BASE_URL='http://localhost:3144'
npx playwright test e2e/legenda-painel-conflito.spec.ts --workers=1
npx playwright test e2e/legenda-ia-aprovacao.spec.ts --workers=1
npx playwright test e2e/legenda-painel-sincronia.spec.ts --workers=1
npx playwright test e2e/legenda-ia.spec.ts --workers=1
```

(A API é mockada por `page.route` em `http://localhost:8000/api/v1`; o backend real não é tocado.) O
`localhost:3000` do `garra-frontend` serve o código do checkout principal, não o deste worktree.

`e2e/legenda-painel-conflito.spec.ts` (4 testes, mock que imita a regra do backend): sugestão regerada
fora da tela (409, aviso com a sugestão nova, texto mantido, um `GET`, corpo com a versão antiga; a
segunda aprovação leva o `legenda_ia_gerada_em` recarregado e aprova); legenda editada por outro usuário
(aviso com a atual, card atualizado, «Usar a legenda atual»); «Usar a sugestão atual»; falha no `GET`
(erro exibido, texto mantido, nada aprovado).

## Não verificado e limitações

- **Todo o frontend** (lint, tipos, build, E2E): ver acima.
- Cliente antigo ou chamada direta sem `versao_lida`: «última escrita vence», como antes.
- O painel só descobre a mudança externa ao aprovar; não há aviso antes do clique (sem polling nem push).
- «Salvar edição (desfaz a aprovação)» e a edição pelo card não usam o marcador.
- `legenda_ia_gerada_em` é gravado com `datetime.now(UTC)`; duas gerações no mesmo microssegundo teriam o
  mesmo instante (não reproduzido, improvável).

## A levar para `00_docs/` no fechamento de lote

- `decisoes.md`: a decisão proposta acima como nova DEC (complementa DEC-42).
- `riscos.md`, R-30: o item «a trava não detecta edição sobre texto desatualizado na tela» fica tratado
  para a aprovação pelo painel; seguem a edição comum e os clientes sem o marcador.
- `legenda-painel-sincronia.md`, «Outra aba ou outro usuário»: passa a ter 409 na aprovação.
- `04_backend/README.md` / contrato de `legenda-ia-endpoints.md`: `GET /fotos/{id}` e `versao_lida`.
- Backlog: rodar o frontend de T144 (lint, build e os 4 specs) quando houver memória.
