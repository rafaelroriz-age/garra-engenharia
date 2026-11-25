# T122 · Suíte E2E depois do Next 15.5.29 e do Fabric 7 (R-29)

- Tarefa: T122 (Engenheiro Frontend). Data: 2026-11-25. Branch: `worktree-backlog-T122`, depois de `git merge main` (`41f4744`).
- Origem: R-29 e [golive-ci-e2e-trivy.md](golive-ci-e2e-trivy.md) §3. A T114 rodou só 8 testes: 7 passaram e `fotos-upload` falhou. A correção do editor de marcação (RF-14) ficou sem verificação por E2E.
- Nada foi enviado à origem. CI e MinIO no CI não foram tocados.

## 1. Resumo

| Item | Resultado |
|---|---|
| Specs do config padrão (15 arquivos, 49 testes, contando o novo) | **todos passam** depois das correções |
| Configs dedicados (`sw-basepath`, `offline-dec26`, `modo-leitura-dec57`) | **todos passam** (1 + 2 + 1 testes) |
| `fotos-upload` (falhou na T114) | **passa**. A correção da T114 funciona: o editor abre 2 vezes (upload e depois colagem) |
| Editor aberto duas vezes seguidas (RF-14) | **spec novo** `e2e/anotacao-editor-reabrir.spec.ts`. Passa no export estático e no `next dev`. Falha, como esperado, quando o defeito da T114 é reintroduzido (§4) |
| Falhas encontradas | 2 de **teste** (`rfo`, `ltip`), 1 de **ambiente** (`next dev` frio). Nenhuma de código do produto |
| `npm run lint` / `npm run build` / `tsc --noEmit` / `npm run test:unit` | ok / ok / ok / 23 pass, 0 fail |
| Mudança de backend necessária | nenhuma |

## 2. Ambiente

Docker 26.1.4 disponível. A stack de dev (`garra-*`, banco `garra_engenharia`, volumes `garra_*`) seguiu no ar e não foi usada nem alterada.

Foi usada uma stack descartável do mesmo `05_infra/docker-compose.yml`, em projeto compose próprio (`-p garra-t122`). Um override fora do repositório (`$CLAUDE_JOB_DIR/tmp/compose.t122.yml`) troca:

- os containers para `t122-*`;
- os volumes para `t122_postgres_data` e `t122_minio_data`, e a rede para `t122-net`;
- `restart: "no"` e uvicorn sem `--reload`.

O `e2e.env` é uma cópia do `.env.example` com:

- banco novo `garra_e2e_t122`;
- portas Postgres 5522, MinIO 9122/9123, backend 8122;
- CORS para 3122, 3100, 3110 e 3120.

Só `postgres minio createbuckets backend` subiram em container.

```text
docker compose -p garra-t122 --env-file e2e.env -f docker-compose.yml -f compose.t122.yml up -d --build postgres minio createbuckets backend
docker exec t122-backend alembic upgrade head                  -> ... -> d3e7a1c5f9b2 (head)
docker exec t122-backend python -m app.scripts.seed_gabarito   -> 15 sistemas, 113 subsistemas, 6 tipos de anomalia, 9 de falha, 47 localizações
docker exec t122-backend python -m app.scripts.seed_admin      -> auditor admin criado
curl http://localhost:8122/health                               -> {"status":"ok",...,"database":"ok"}
```

Frontend: por causa da memória do PC, a suíte principal rodou contra o **export estático**, que é o artefato de produção:

```text
NEXT_PUBLIC_API_URL=http://localhost:8122/api/v1 npm run build
E2E_OFFLINE_PORTA=3122 node e2e/servir-out.mjs
```

Os specs do editor e um spec que usa `inspecao-helpers` também rodaram contra `next dev -p 3122`, que é o que a stack e o CI usam (§3.3). Node 26.7.0 e Playwright 1.62.1, com `npm ci`.

Execução, um arquivo por vez (`workers=1`), a partir de `03_frontend/`:

```text
E2E_BASE_URL=http://localhost:3122 E2E_API_BASE_URL=http://localhost:8122/api/v1 npx playwright test e2e/<spec>.spec.ts --workers=1
```

## 3. Resultado por spec

### 3.1 Config padrão (`playwright.config.ts`, export estático)

| Spec | Testes | 1ª rodada | Final | Observação |
|---|---|---|---|---|
| `anotacao-legenda-ia` | 3 | ok (7.5s) | ok | |
| `anotacao-editor-reabrir` (novo) | 1 | — | ok (14.0s) | §4 |
| `dashboard` | 1 | ok (6.1s) | ok | |
| `edificacoes-contratos` | 2 | ok (15.9s) | ok | |
| `foto-origem` | 1 | ok (8.5s) | ok | |
| `fotos-upload` | 1 | ok (19.4s) | ok (34.5s, rerodado depois da reconstrução) | Falhou na T114. Passou nesta rodada com a correção do editor já na `main` |
| `legenda-ia-aprovacao` | 4 | ok (9.7s) | ok | |
| `legenda-ia` | 3 | ok (7.0s) | ok | |
| `ltip` | 1 | **falhou** | ok (14.9s) | causa de **teste**, §3.2 |
| `portal-perfil` | 4 | ok (6.2s) | ok | |
| `portal` | 8 | ok (13.2s) | ok | |
| `relatorio` | 9 | ok (18.3s) | ok | |
| `responsaveis-editar` | 8 | ok (16.8s) | ok | |
| `rfo` | 1 | **falhou** | ok (12.4s) | causa de **teste**, §3.2 |
| `visitas-ocorrencias` | 2 | ok (38.4s) | ok | |

Configs dedicados:

| Spec | Config | Resultado | Observação |
|---|---|---|---|
| `sw-basepath` | `playwright.sw.config.ts` | ok, 1 teste (1.8 min com o build) | |
| `offline-dec26` | `playwright.offline.config.ts` | ok, 2 testes | 1ª tentativa inválida por ambiente; ver §3.3 |
| `modo-leitura-dec57` | `playwright.modo-leitura.config.ts` | ok, 1 teste (2.6 min com o build) | `E2E_API_BASE_URL=http://localhost:8122/api/v1`; `python` do venv `04_backend/.venv` do checkout principal no `PATH`; `POSTGRES_HOST=localhost`, `POSTGRES_PORT=5522`, `POSTGRES_DB=garra_e2e_t122`. `gerar_snapshot`: 231 rotas, 34.103 bytes |

### 3.2 Falhas de teste corrigidas: `rfo` e `ltip`

Ambos falhavam no último passo:

```text
Error: expect(locator).toBeVisible() failed
Locator: getByText(/em construção/i)
```

O passo esperava o aviso "em construção" de BL-12/BL-13 na tela de relatório. A tela foi implementada no V1-06: `app/inspecoes/relatorio/page.tsx` com `EmissaoVersoes` e `ConteudoForm`. O texto não existe mais em `app/`, `components/` nem `lib/`.

No `rfo` havia também um defeito do próprio teste. `page.url().replace(/\/visitas$/, "/relatorio")` nunca casava, porque a URL é `/inspecoes/visitas/?id=…`. O `goto` recarregava a própria página de visitas.

Correção: a asserção obsoleta virou uma verificação da tela real contra o backend real. O `relatorio.spec.ts` cobre a tela só com API mockada. Agora o teste confere:

- a URL `/inspecoes/relatorio/?id=…` (no `rfo`);
- o `h1` "Relatório da inspeção";
- a descrição com o tipo certo, "Relatório de Fiscalização de Obra (RFO)" ou "Laudo Técnico de Inspeção Predial (LTIP)", vinda de `GET /inspecoes/{id}`;
- "Nenhuma versão emitida ainda.", de `GET /inspecoes/{id}/relatorios`;
- o botão "Emitir nova versão" habilitado (o usuário do teste é auditor);
- "Usando os textos padrão (ainda não salvos).", de `GET /inspecoes/{id}/conteudo/{tipo}`.

A emissão real (PDF/DOCX) não foi disparada no E2E, por causa da memória do PC. Ela segue coberta com API mockada em `relatorio.spec.ts` e no pytest.

### 3.3 Achados de ambiente (sem mudança de produto)

**`next dev` frio.** Na 1ª execução de `anotacao-editor-reabrir` contra o `next dev`, o `prepararInspecao` falhou em `toHaveURL(/inspecoes/visitas/...)` com a URL ainda em `/contratos/detalhe/?id=…`. A rota estava sendo compilada sob demanda e passou dos 5 s padrão do `expect`. Na rerodada com a rota já compilada, o teste passou (19.3s).

O CI usa `next dev`, então `e2e/inspecao-helpers.ts` passou a esperar até 30 s nas duas navegações (`toHaveURL(..., { timeout: 30_000 })`). O destino exigido é o mesmo. Revalidado no `next dev` com `visitas-ocorrencias` (2 passed) e, no export estático, com `rfo`, `ltip`, `fotos-upload` e `anotacao-editor-reabrir`.

**`reuseExistingServer` no offline.** A 1ª execução do `playwright.offline.config.ts` passou, mas contra um servidor que não era desta tarefa. Havia um `node e2e/servir-out.mjs` na porta 3120 desde 18/11, filho de `cmd /c "npm run build && node e2e/servir-out.mjs"` de outra sessão. Como `reuseExistingServer` vale fora do CI, o Playwright o reaproveitou sem buildar. Esse processo **não foi encerrado** (não é desta tarefa).

Rerodado com `E2E_OFFLINE_PORTA=3121`: build próprio e 2 passed. Ao final, o Playwright não encerrou o `webServer` no Windows e ficou pendurado. Os processos desta tarefa foram encerrados por PID: runner 7856/33872, `cmd` 6680 e servidor 40284. Esse é provavelmente o mesmo mecanismo que deixou o órfão na 3120.

Ficaram, de outros jobs:

- `node servir-out.mjs` na 3120;
- um `playwright test -c playwright.offline.config.ts` do worktree `backlog-T101` (PIDs 26968/42372).

## 4. Editor de marcação aberto duas vezes (RF-14)

Spec novo: `03_frontend/e2e/anotacao-editor-reabrir.spec.ts`. Na mesma página e na mesma visita, o editor é aberto duas vezes seguidas, por "Enviar arquivo". Em cada abertura o teste:

1. espera o editor sair de "Preparando editor..." e acha a camada de desenho do Fabric (`canvas.upper-canvas`);
2. seleciona "Retângulo" e arrasta com o mouse de (40,40) a (200,160);
3. salva e exige `201` no vínculo `POST /visitas/{id}/fotos`;
4. lê o arquivo enviado em `POST /fotos/upload` e confere:
   - PNG 320x240;
   - pelo menos 560 pixels vermelhos opacos (um por ponto do perímetro);
   - caixa dos pixels vermelhos em (40,40)-(200,160), com tolerância de 4 px.

No fim, o teste exige 2 fotos na seção e nenhum `pageerror`.

O arquivo enviado é capturado por um `addInitScript` que embrulha `window.fetch` e guarda o `FormData.get("arquivo")`. A requisição não é alterada. Foi preciso porque `Request.postDataBuffer()` do Playwright volta `null` para `FormData` com Blob (1ª versão do spec).

**Prova de que o spec pega o defeito da T114 (mutação temporária, revertida).** O `canvasElement` em estado foi trocado por um `useRef` (`const canvasElement = ref.current`), como antes da correção. Resultado depois do build:

```text
x anotacao-editor-reabrir.spec.ts:66:5 (17.8s)
  Error: expect(locator).toBeVisible() failed   (canvas.upper-canvas)
  at abrirDesenharESalvar ... spec.ts:98  <- chamada de abrirDesenharESalvar(2), linha 143
```

A 1ª abertura passou e a 2ª não criou o `Fabric.Canvas`, que é o defeito descrito na T114. O arquivo foi restaurado (`cp` do backup), reconstruído, e o spec voltou a passar (14.0s). `fotos-upload` também passou de novo (34.5s).

Resultados finais do editor:

| Front | `anotacao-editor-reabrir` | `fotos-upload` |
|---|---|---|
| Export estático (produção) | ok | ok |
| `next dev` (Strict Mode, como no CI) | ok (2ª execução; a 1ª falhou por ambiente, §3.3) | ok (23.2s) |

## 5. Arquivos alterados

| Arquivo | Mudança |
|---|---|
| `03_frontend/e2e/anotacao-editor-reabrir.spec.ts` | novo (§4) |
| `03_frontend/e2e/rfo.spec.ts`, `03_frontend/e2e/ltip.spec.ts` | último passo: asserção obsoleta → verificação da tela de relatório real (§3.2) |
| `03_frontend/e2e/inspecao-helpers.ts` | `timeout: 30_000` nas duas navegações (§3.3) |
| `03_frontend/e2e/README.md` | novo. Era citado por `playwright.config.ts` mas não existia: configs, stack isolada e cuidados |
| `03_frontend/components/photo-annotation-editor.tsx` | só um espaço que faltava entre `ref={setCanvasElement}` e `className`. Sem mudança de comportamento |

## 6. Testes do projeto (a partir de `03_frontend/`)

| Comando | Resultado |
|---|---|
| `npm ci` | ok. O npm avisa que os scripts de instalação de `unrs-resolver` não rodaram; não afetou o lint |
| `npm run lint` | `✔ No ESLint warnings or errors` (aviso: `next lint` obsoleto) |
| `npx tsc --noEmit -p .` | exit 0 |
| `npm run build` | exit 0, `✓ Compiled successfully` |
| `npm run test:unit` | 23 pass, 0 fail |
| `pytest` / `ruff` | não rodados: nenhum arquivo de `04_backend` foi alterado |

## 7. Limpeza

- `docker compose -p garra-t122 ... down`: containers `t122-*` e a rede `t122-net` removidos. A stack `garra-*` de dev seguiu no ar, intacta.
- **Não removidos**:
  - volumes `t122_postgres_data` e `t122_minio_data`: o `down -v` foi bloqueado pela barreira de dados do backlog-auto ("apagar volumes Docker"); para remover, alguém com `BACKLOG_ESCRITA=1` roda `docker volume rm t122_postgres_data t122_minio_data`;
  - imagem `garra-t122-backend:latest`: proibido apagar imagens.
- Servidores e `next dev` desta tarefa: encerrados. `03_frontend/out/` ficou com o build final sem basePath (ignorado pelo git).

## 8. Propostas para o fechamento de lote

- **R-29**: a parte de E2E está mitigada. Todos os specs rodaram e passaram, e o editor (RF-14) tem verificação por E2E. Continuam abertos na R-29: `Dockerfile.render` fora do scan do CI e `deploy-pages.yml` sem esperar o CI (R-28).
- **`03_frontend/README.md`**: apontar para `e2e/README.md`.
- **Proposta de DEC (não aplicada)**: `reuseExistingServer: !process.env.CI` no `playwright.offline.config.ts` reaproveita servidores de outros worktrees na mesma porta, e no Windows o `webServer` com `&&` não é encerrado. Opções:
  1. `reuseExistingServer: false`;
  2. trocar o `command` para um script Node que faça build e sirva no mesmo processo.

  Não foi alterado aqui porque muda o comportamento do config para todos.
- O job `e2e` do CI ainda não roda os três configs dedicados (proposta já em [golive-ci-e2e-trivy.md](golive-ci-e2e-trivy.md) §3.4). Os três passam localmente nesta tarefa.
