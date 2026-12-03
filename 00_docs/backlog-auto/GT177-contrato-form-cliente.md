# GT177 · Formulário de Contrato com seletores de responsáveis, contratante e dados do contrato

Origem: pedido do cliente em `00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` §6 (Contrato de serviço).
Papel: frontend (`.github/agents/frontend.agent.md`). Depende de GT175 (campos no backend) e GT176
(formulário de Edificação). Data: 2026-12-02. Ponto de partida: `git merge --ff-only main` → `5ecabed`.

## O que mudou

| Arquivo | Mudança |
|---|---|
| `03_frontend/lib/responsaveis.ts` (novo) | `listarResponsaveis(api.get)`: `GET /responsaveis` **não pagina** (`04_backend/app/api/v1/responsaveis.py` devolve `list[ResponsavelRead]` ordenada por nome), então uma chamada traz tudo. Se um dia vier o envelope `Paginated`, percorre as páginas como `listarTodasEdificacoes`. `rotuloResponsavel` ("Nome · CREA X", senão "Nome · CPF/CNPJ Y", senão "Nome"). `gruposOpcoesResponsavel` monta os `<optgroup>`: tipos preferidos primeiro, depois "Demais responsáveis"; id salvo que não está na lista vira o grupo "Cadastro atual" com "ID … (não está na lista)". Sem import `@/` (testável com `node --test`). |
| `03_frontend/lib/types.ts` | `Responsavel`: `endereco`, `representante_legal`. `Contrato`: `contratante_id`, `data_assinatura`, `valor_contrato` (número). `ContratoInput`: os mesmos três. |
| `03_frontend/app/contratos/contrato-form.tsx` | Seções "Dados do contrato", "Contratante", "Responsável técnico e ART", "Empresas executoras", "NBRs aplicáveis" (`fieldset` + `legend` + `Separator`, no estilo que já existia). Fiscal, responsável legal e RTE viraram `Select` (componente local `SeletorResponsavel`): fiscal com o grupo "Fiscais / responsáveis técnicos" primeiro, responsável legal com "Responsáveis legais", RTE com "RTEs" e opção vazia "Sem RTE (opcional)". Seletor novo de **Contratante** ("Contratantes e síndicos" primeiro, opção vazia "Sem contratante"). Acima das seções: link "Cadastrar responsável" para `/responsaveis` (nova aba, para não perder o formulário aberto no diálogo) e botão "Atualizar lista", que recarrega os responsáveis. Campos novos **Data de assinatura** (`type=date`) e **Valor do contrato (R$)** (`inputMode=decimal`). Placeholder "NNN/AAAA" no número, sem validação de formato. Erro do responsável legal agora aparece sob o campo (antes era validado mas não era mostrado). Mensagens de 422 do backend sem o prefixo "Value error, ". |
| `03_frontend/app/contratos/detalhe/page.tsx` | "Dados do contrato" ganhou Data de assinatura (DD/MM/AAAA) e Valor do contrato (R$ no formato pt-BR). Blocos novos **Contratante** (nome, CPF/CNPJ, representante legal, telefone, e-mail, endereço) e **Local do serviço** (edificação com link para `/edificacoes/detalhe?id=…`, endereço, bairro, cidade/UF, contato no local "nome · telefone", orientações de acesso). Traço quando vazio. Os dados vêm de `GET /responsaveis` e `GET /edificacoes/{id}` (`Promise.allSettled`): se uma leitura falhar (ex.: modo leitura sem `/responsaveis` no snapshot), o bloco mostra traços e o resto da página continua. Contratante com id fora da lista mostra "ID …". |
| `03_frontend/app/responsaveis/responsavel-form.tsx` | Campos **Endereço** e **Representante legal** (`maxLength` 160, teto do GT175). Entram em `camposAlterados`, então o `PUT` parcial envia só se mudaram; rótulos em `ROTULOS_CAMPO` para as mensagens de 422. |
| `03_frontend/e2e/edificacoes-contratos.spec.ts` | Fiscal e responsáveis legais por `selectOption(id)` em vez de `fill(UUID)`; rótulo "Nome" da edificação com `getByRole("textbox", { name: "Nome", exact: true })` (ver abaixo). |
| `03_frontend/e2e/inspecao-helpers.ts`, `ltip.spec.ts`, `rfo.spec.ts`, `modo-leitura-dec57.spec.ts`, `offline-dec26.spec.ts` | **Fora do campo Toca**, ver a seção seguinte. |

`03_frontend/e2e/dashboard.spec.ts` não mudou: ele cria o contrato direto pela API (`fiscal_id` no corpo do `POST`), sem preencher o formulário.

### Arquivos fora do campo Toca (e por quê)

1. `e2e/inspecao-helpers.ts`, `e2e/ltip.spec.ts`, `e2e/rfo.spec.ts` e `e2e/modo-leitura-dec57.spec.ts` preenchiam `getByLabel("Engenheiro fiscal (ID)")` e `getByLabel("Responsável legal (ID)")` com UUID. Esses rótulos deixaram de existir, então os specs quebrariam. Troca mecânica para `getByLabel("Engenheiro fiscal").selectOption(fiscalId)` e `getByLabel("Responsável legal").selectOption(responsavelLegalId)`. Todos usam o backend real, sem mock de `/responsaveis`, então a opção existe. Nenhuma tarefa em andamento (GT181, GT182, GT188) toca esses arquivos.
2. **Regressão do GT176 nos specs:** o formulário de Edificação ganhou "Nome do contato", e `dialog.getByLabel("Nome")` passou a achar 2 campos (*strict mode violation*). Foi a 1ª falha desta execução. `getByLabel("Nome", { exact: true })` não resolve, porque o `*` de campo obrigatório (`<span aria-hidden>` em `components/ui/label.tsx`) entra no texto do rótulo. A troca foi para `getByRole("textbox", { name: "Nome", exact: true })`, que é o que o próprio Playwright sugere, nos 6 specs que criam edificação pela UI (incluindo `offline-dec26.spec.ts`, que só tem essa linha alterada).

## Validação

### Lint e build (a partir de `03_frontend`, um de cada vez)

O worktree não tem `node_modules`. Usei uma junction temporária para `node_modules` do checkout principal (mesmo commit `5ecabed`, mesmo `package.json`), removida no fim com `[IO.Directory]::Delete(path, $false)`, sem apagar o destino.

| Comando | Saída |
|---|---|
| `npm run lint` | `✔ No ESLint warnings or errors` |
| `npm run build` | `✓ Compiled successfully`, 16/16 páginas estáticas, `/contratos` 3.28 kB, `/contratos/detalhe` 5.26 kB, `/responsaveis` 7.9 kB. Aviso já conhecido do Next 14 ("Failed to patch lockfile … Cannot read properties of undefined (reading 'os')"), que tenta baixar binários SWC; não altera arquivo (`git status` sem `package-lock.json`) e não interrompe o build. |

Teste rápido de `lib/responsaveis.ts` com `node --test`, num script descartável fora do repositório: 4/4 ok (lista em array e paginada, rótulo CREA/CPF-CNPJ/nome, grupos com id fora da lista). Ele não foi para `npm run test:unit` porque `package.json` está fora do Toca. Proposta: criar `lib/responsaveis.test.ts` e incluí-lo no script.

### E2E

Ambiente encontrado: os containers da 05_infra estavam no ar, mas com imagem antiga. O backend em `:8000` não tinha `valor_contrato` no `/openapi.json`, o frontend em `:3000` também era o da imagem, e o CORS só aceita `http://localhost:3000`. O banco `garra_engenharia_test` estava numa revisão (`c7e3a9f1d5b8`) que não existe nesta árvore, ou seja, em uso por outra sessão, e não foi tocado.

Por isso subi uma stack própria e descartável:

- banco **`garra_e2e_gt177`** criado no PostgreSQL da 05_infra (`localhost:5433`) com `alembic upgrade head` (até `b4e8d2a6f0c3`) e `python -m app.scripts.seed_gabarito` (15 sistemas, 113 subsistemas), **apagado no fim** (`DROP DATABASE … WITH (FORCE)`);
- backend do worktree com `uvicorn app.main:app --port 8100` (venv do checkout principal). Variáveis exportadas uma a uma: `POSTGRES_*` (usuário e senha lidos do `05_infra/.env`, sem exportar o arquivo), `STORAGE_PROVEDOR=local` (diretório temporário), `LEGENDA_IA_PROVEDOR=fake`, `BACKEND_CORS_ORIGINS=http://localhost:3100` e `JWT_SECRET_KEY` aleatório;
- frontend do worktree com `next dev -p 3100` e `NEXT_PUBLIC_API_URL=http://127.0.0.1:8100/api/v1`;
- specs com `E2E_BASE_URL=http://localhost:3100` e `E2E_API_BASE_URL=http://127.0.0.1:8100/api/v1`, `--workers=1`, um arquivo por vez.

| Comando | Resultado |
|---|---|
| `npx playwright test e2e/edificacoes-contratos.spec.ts` (1ª) | 2 falhas: `getByLabel("Nome")` ambíguo (regressão do GT176, ver acima) |
| idem, depois da correção | 1 passou (contrato com 2 executoras pelos seletores), 1 falhou em `toHaveURL(/edificacoes/detalhe/…)`: era a 1ª compilação da rota pelo `next dev`. Rodado de novo sozinho: passou (16,1 s). |
| idem, arquivo inteiro de novo | **2 passed (59,5 s)** |
| `npx playwright test e2e/dashboard.spec.ts` (1ª) | 1 skipped: gabarito ausente no banco novo (`test.skip` do próprio spec) |
| idem, depois do `seed_gabarito` | **1 passed (20,6 s)** |

Verificação extra dos campos novos com um spec temporário (`e2e/zz-gt177-tmp.spec.ts`, **apagado antes do commit**): **1 passed**. Ele cobriu:

- placeholder "NNN/AAAA" no número;
- contratante no grupo "Contratantes e síndicos" e fiscal no grupo dos fiscais com "CREA 999-GO";
- valor "158.750,40" enviado como `158750.4`, `data_assinatura` `2026-11-30` e `contratante_id` no `POST`;
- detalhe com todos os campos de Contratante e Local do serviço, "30/11/2026" e "R$ 158.750,40", e o link da edificação;
- na edição, contratante, valor ("158.750,40") e data voltam preenchidos; "1234,5" vai como `1234.5` no `PUT`;
- na tela de Responsáveis, endereço e representante aparecem na edição, e o `PUT` leva só `{"representante_legal": …}`.

As capturas (`test-results/`, ignorado pelo git) mostraram o visual no padrão atual.

Não rodados: os specs que só tiveram troca de seletor (`ltip`, `rfo`, `inspecao-helpers` via quem o usa, `modo-leitura-dec57`, `offline-dec26`), por causa do limite de memória do PC. Os dois últimos exigem config dedicado com build de produção. A troca é a mesma já validada em `edificacoes-contratos.spec.ts`.

Limpeza: spec temporário apagado; processos `next dev` e `uvicorn` encerrados (portas 3100 e 8100 livres); banco descartável apagado; junction do `node_modules` removida. Nenhum container foi criado, parado ou removido, e nenhuma imagem Docker foi apagada.

## Regras de negócio

Nenhuma mudou. A validação do cliente ficou como estava: fiscal e responsável legal obrigatórios, RTE e contratante opcionais. Os únicos acréscimos são o aviso de valor não numérico e a conversão de texto para número. Os limites do valor (≥ 0, 2 casas, teto) continuam no backend (GT175), e a mensagem dele aparece sob o campo.

Formatos aceitos no valor: "1.234,56", "1234,56", "1234.56", "1.500" (milhar), "R$ 10,00". Com vírgula, ela é o separador decimal; sem vírgula, só grupos de 3 dígitos depois do ponto contam como milhar. Negativo ou texto livre → "Informe um valor numérico, ex.: 1.234,56.".

## Para o fechamento de lote (00_docs/projeto e READMEs)

- `status.md` / `backlog-tarefas.md` / `backlog-kanban.md`: GT177 concluída. Fiscal, RTE e responsável legal agora são escolhidos por seletor, o que fecha a pendência "`GET /responsaveis` para substituir UUID" citada no antigo comentário do `contrato-form.tsx` (DEC-23).
- `riscos.md`: os specs E2E de fluxo dependem da stack Docker atualizada. A imagem que estava no ar em 2026-12-02 não tinha o GT175 e o banco de teste está sendo compartilhado entre sessões. Sugestão: banco por sessão ou `docker compose up --build` antes do lote de E2E.
- Proposta (DEC): o formulário de Edificação do GT176 quebrou `getByLabel("Nome")` em 6 specs; corrigido aqui. Para rótulos curtos que podem repetir, os specs devem usar `getByRole(..., { name, exact: true })`.
- Proposta: incluir `lib/responsaveis.test.ts` em `npm run test:unit`.
- `00_docs/arquitetura.md`: nada obrigatório (nenhum endpoint novo; só consumo de `GET /responsaveis` e `GET /edificacoes/{id}`).
- Sem variável de ambiente nova e sem `.env.example` alterado.
