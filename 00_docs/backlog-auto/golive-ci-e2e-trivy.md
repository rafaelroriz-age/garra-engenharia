# T114 · Go-live: reproduzir os jobs `docker-build-scan` (Trivy) e `e2e` do CI

- Tarefa: T114 (Engenheiro DevOps). Data: 2026-11-25. Branch: `worktree-backlog-T114` (a partir da `main` em `1e2cd51`).
- Contexto: os dois jobs dependem de `backend` e `frontend` (`needs:`). Como o backend falhava, eles eram sempre pulados ([golive-envio.md](golive-envio.md)). Nunca tinham rodado de fato.
- Ponto de partida: o trabalho parcial, não validado, de uma sessão interrompida (branch local `backup/T114-parcial`, commit `c0ba4c6`). Foi aplicado com `git cherry-pick --no-commit` e revalidado abaixo. Tudo foi aproveitado, com uma correção de comentário (ver §3.3).
- Nada foi enviado à origem. O passo do MinIO no `ci.yml` e as imagens do MinIO não foram tocados ([habilitar-minio.md](habilitar-minio.md)).

## 1. Resumo

| Job | Estado na `main` | Depois desta tarefa | Validação local |
|---|---|---|---|
| `docker-build-scan`: resolução da action | **falha**: `aquasecurity/trivy-action@0.24.0` não existe | action fixada por SHA (0.35.0) e binário v0.69.3 | `git ls-remote` (§2.1) |
| `docker-build-scan` / backend | **falha**: Trivy acha 39 HIGH/CRITICAL | 0 achados (exit 0) | build + Trivy 0.69.3 (§2.2) |
| `docker-build-scan` / frontend | **falha**: Trivy acha 49 HIGH/CRITICAL | 0 achados (exit 0) | build `--no-cache` + Trivy (§2.3) |
| `e2e` | não roda (pulado); 3 specs sempre falhariam; seletores desatualizados; editor de fotos quebrado | specs corrigidos; defeito do editor corrigido | **parcial**: 7 ok e 1 falha (corrigida) antes de o processo ser morto por falta de memória (§3) |

Nenhum achado do Trivy ficou sem correção. **Não há exceção (`.trivyignore`) a propor.**

## 2. `docker-build-scan`

Reprodução: `docker build` em cada contexto, sem push, e depois o Trivy na mesma versão do CI corrigido (`aquasec/trivy:0.69.3`, imagem já em cache local), com a mesma severidade e as mesmas flags do `ci.yml`:

```bash
docker run --rm -v //var/run/docker.sock:/var/run/docker.sock -v trivy-cache-t114:/root/.cache/trivy \
  aquasec/trivy:0.69.3 image --no-progress --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 \
  --format table <imagem>
```

### 2.1 A action do Trivy não resolvia (defeito do workflow)

```text
$ git ls-remote --tags https://github.com/aquasecurity/trivy-action | grep -E "0\.24\.0|0\.35\.0"
57a97c7e7821a5776cebc9bb87c984fa69cba8f1	refs/tags/0.35.0
6e7b7d1fd3e4fef0c5fa8cce1229c54b2c9bd0d8	refs/tags/v0.24.0
57a97c7e7821a5776cebc9bb87c984fa69cba8f1	refs/tags/v0.35.0
```

A tag `0.24.0` (sem `v`), usada pelo `ci.yml`, não existe mais. O job falharia antes do scan. Correção (vinda da backup e conferida): `uses: aquasecurity/trivy-action@57a97c7e…  # 0.35.0` (SHA conferido acima) e `version: v0.69.3` (o binário escaneado localmente). O comentário no `ci.yml` registra o motivo do pin por SHA: o incidente de supply chain da trivy-action em mar/2026. Esse incidente vem da sessão anterior e não foi reverificado nesta.

### 2.2 Backend (`04_backend`)

Na `main` (`garra-backend:t114-main`), exit 1:

- `debian 13.8`: 1 HIGH. `libzstd1` 1.5.7+dfsg-1, CVE-2026-124851, corrigida em 1.5.7+dfsg-1+deb13u1. O `python:3.12-slim` recém-baixado (`docker pull`, 2026-11-25) **ainda** traz a versão vulnerável.
- `python-pkg`: 38 (34 HIGH, 4 CRITICAL), todas no `pillow` 10.4.0 (por exemplo CVE-2026-112393, CRITICAL, heap overflow em `_tiffWriteProc`). A maior versão de correção listada é 13.0.0.

Correções:

- `04_backend/requirements.txt`: `pillow>=13.0,<14.0` (vinda da backup).
- `04_backend/Dockerfile`: `apt-get upgrade -y --no-install-recommends` antes do `apt-get install` (nova, desta sessão), para aplicar o debian-security publicado depois da imagem base.

Depois (`garra-backend:t114`): **Trivy exit 0**, `pillow` 13.0.0, `libzstd1:amd64 1.5.7+dfsg-1+deb13u1`.

### 2.3 Frontend (`03_frontend`)

Na `main` (`garra-frontend:t114-main`, `node:20-alpine`, `npm install`), exit 1:

- `alpine 3.23.4`: 7 HIGH (`libcrypto3`/`libssl3` → 3.5.8-r0, `musl` → 1.2.5-r24, `zlib` → 1.3.2-r1).
- `node-pkg`: 42 (38 HIGH, 4 CRITICAL). Os principais:
  - `next` 14.2.35: CVE-2026-75604, **CRITICAL**, RCE sem autenticação, corrigida em 15.5.24 / 16.3.3;
  - `fabric` 6.9.1: CVE-2026-27013, XSS via SVG, corrigida em 7.2.0;
  - `postcss` 8.4.31 (embutido no `next`): corrigida em 8.5.12;
  - npm global do Node 20: `tar` (CRITICAL), `glob`, `cross-spawn`, `pacote`, `sigstore`, `ip-address`, `minimatch`, `brace-expansion`.

Correções (todas vindas da backup e revalidadas):

- `03_frontend/Dockerfile`: `node:24-alpine` (o Node 20 chegou ao fim de vida), `apk upgrade`, `npm install -g npm@12.2.3`, `COPY package-lock.json` e `npm ci`.
- `03_frontend/package.json` + `package-lock.json`: `next` e `eslint-config-next` 15.5.29, `fabric` ^7.4.0 e `overrides.next.postcss = $postcss`.
- `03_frontend/components/photo-annotation-editor.tsx`: adaptação à API do Fabric 7. `backgroundImage` passa a ser propriedade, `getScenePoint` substitui `getPointer`, e a origem `left/top` fica explícita (o padrão do v7 é `center`).
- `03_frontend/tsconfig.json`: reescrito pelo próprio `next build` 15 (formatação e `target: ES2017`).

Depois (`garra-frontend:t114`, `docker build --no-cache`): **Trivy exit 0** (`alpine 3.24.4`).

O pin do npm é necessário. O `node:24-alpine` puro, escaneado com as mesmas flags, dá exit 1 com 6 HIGH no npm 11.19.1 embutido (`brace-expansion` 5.0.9 e `undici` 6.28.0).

## 3. `e2e`

### 3.1 Como foi reproduzido

Foi usada uma stack descartável com o mesmo `05_infra/docker-compose.yml` do CI. Um override isola nomes, volumes e rede (`t114-*`), e as portas foram trocadas para não colidir com a stack de dev `garra-*`, que estava no ar. O override ficou em `$CLAUDE_JOB_DIR/tmp/compose.t114.yml` e as portas em `e2e.env`, copiado do `.env.example` com as portas trocadas: frontend 3100, backend 8100, Postgres 5543, MinIO 9100/9101.

```bash
docker compose -p garra-t114 --env-file e2e.env -f docker-compose.yml -f compose.t114.yml up -d --build   # exit 0
curl -sf http://localhost:8100/health   # {"status":"ok",...,"database":"ok"}
curl -sf http://localhost:3100          # ok
docker exec t114-backend alembic upgrade head                 # ... -> d3e7a1c5f9b2 (exit 0)
docker exec t114-backend python -m app.scripts.seed_gabarito  # 15 sistemas, 113 subsistemas...
docker exec t114-backend python -m app.scripts.seed_admin     # auditor admin criado
CI=1 E2E_BASE_URL=http://localhost:3100 E2E_API_BASE_URL=http://localhost:8100/api/v1 npx playwright test
```

### 3.2 Resultado (parcial)

O Claude Code matou o processo do Playwright por **falta de memória na máquina**. Por regra da sessão, ele não foi relançado. Até ali:

```text
ok 1-3 anotacao-legenda-ia.spec.ts (3 testes)
ok 4   dashboard.spec.ts
ok 5-6 edificacoes-contratos.spec.ts (2 testes, inclusive a mensagem nova da ART)
ok 7   foto-origem.spec.ts
x  8   fotos-upload.spec.ts: Test timeout of 60000ms exceeded (page.waitForResponse)
```

Não chegaram a rodar: `legenda-ia*.spec.ts`, `ltip`, `portal`, `portal-perfil`, `relatorio`, `rfo`, `visitas-ocorrencias`.

**Falha 8: defeito real, corrigido.** O `error-context.md` do Playwright mostrava, no editor aberto pela 2ª vez (colagem da área de transferência), a mensagem `Cannot set properties of undefined (setting 'ctx')`.

Causa: o `<canvas>` do editor fica dentro do Portal do Radix, que só monta o conteúdo no render seguinte ao da abertura. O efeito que cria o `Fabric.Canvas` lia `canvasRef.current` e dependia de `[fabricLib, imageSource, isOpen]`:

- na 1ª abertura, o import do `fabric` termina depois e reexecuta o efeito, então funciona;
- na 2ª, o `fabricLib` já está carregado, o efeito roda com o ref nulo e não roda mais.

O "Salvar marcação" então chamava `toDataURL` no canvas descartado da abertura anterior (`Canvas.toCanvasElement` → `this.elements.upper.ctx`).

Correção em `photo-annotation-editor.tsx`:

- o elemento passa a ser guardado em estado, com callback ref (`setCanvasElement`), e entra nas dependências do efeito;
- o cleanup zera `fabricCanvasRef` quando ele aponta para o canvas descartado;
- o canvas criado durante um carregamento interrompido também é descartado (antes vazava).

**A correção não foi verificada pelo E2E** (não relançado por falta de memória). Foi verificada com lint, build e unitários (§4).

### 3.3 Mudanças nos specs (vindas da backup e conferidas contra o código atual)

- `rfo`, `ltip`, `inspecao-helpers`: os links do detalhe do contrato agora se chamam "Visitas" e "Ocorrências" (`app/contratos/detalhe/page.tsx:129,135`), não mais "Visitas (RF-03)". Foi usado `exact: true`.
- `inspecao-helpers`: a regex `\/detalhe\/\\?id=` exigia uma barra invertida opcional seguida de `id=` e nunca casava com `/detalhe/?id=`. Corrigida para `\/detalhe\/\?id=`.
- `edificacoes-contratos`: a mensagem passou a ser "ART de Fiscalização é obrigatória." (`app/contratos/contrato-form.tsx:101`). O teste passou na stack.
- `portal` (e): a lacuna que o teste documentava foi fechada no BL-32 (`app/portal/layout.tsx`: auditor vai para `/dashboard`). O teste agora verifica o redirecionamento e que a API do portal nem é chamada. A verificação ficou mais forte, não mais fraca.
- `playwright.config.ts`: `testIgnore` para `modo-leitura-dec57`, `offline-dec26` e `sw-basepath`. Esses specs têm config próprio (`playwright.{modo-leitura,offline,sw}.config.ts`): fazem build de produção e sobem servidor em porta própria. Pelo config padrão, contra o `next dev`, falhariam sempre. O comentário da backup dizia que o CI os roda "em passos próprios", o que é falso. Foi corrigido para apontar a proposta abaixo.

### 3.4 Proposta (não aplicada, para decisão)

O job `e2e` não roda os três configs dedicados. Hoje eles só rodam manualmente, como já era antes, porque pelo config padrão nunca passariam. Proposta: passos novos no job `e2e`, depois da suíte principal:

- `npx playwright test -c playwright.sw.config.ts` e `npx playwright test -c playwright.offline.config.ts`: API toda mockada, sem backend; só precisam de `npm run build`.
- `modo-leitura`: precisa de Python com as dependências do backend no runner (roda `python -m app.scripts.gerar_snapshot` com as `POSTGRES_*` da stack) e de `BACKEND_CORS_ORIGINS` com `http://localhost:3100`. Fica para uma tarefa própria.

Não foi aplicada porque nada disso pôde ser validado localmente nesta sessão (memória).

## 4. Testes do projeto

| Comando | Resultado |
|---|---|
| `ruff check .` (04_backend, ruff do venv da `main`) | `All checks passed!` |
| `npm ci` (03_frontend, Node 26.7 / npm 11.19 local) | exit 0 |
| `npm run lint` | `✔ No ESLint warnings or errors` (aviso: `next lint` está obsoleto e sai no Next 16) |
| `npm run test:unit` | 23 pass, 0 fail |
| `npm run build` (Next 15.5.29), antes e depois da correção do editor | exit 0, `✓ Compiled successfully` |
| `pytest` (dentro de `garra-backend:t114`, Pillow 13, banco `garra_engenharia_test` do Postgres de dev em `:5433`, `.env` local) | **881 passed, 10 failed, 3 errors, 7 skipped, 3 xfailed** (15 min) |

As falhas do pytest **não vêm do Pillow 13**:

- Os 13 testes que falharam foram repetidos na imagem da `main` (`garra-backend:t114-main`, Pillow 10.4) com o mesmo ambiente. Resultado idêntico nas duas: `9 failed, 44 passed`. Os 3 errors e o teste do portal passaram isolados (interferência do banco de teste compartilhado).
- Repetidos com o ambiente do job `backend` do CI (sem o `.env` local): os 4 de `test_legenda_ia_deepseek.py` passam. Sobram 5, todos de ambiente:
  - `test_gabarito`: `assert 16 == 15`, o banco compartilhado tem um sistema a mais;
  - `test_listar_edificacoes_paginado`: dados de outros jobs no banco;
  - `test_exportar_dataset_legenda` e `test_legenda_ia_recuperacao`: precisam de `.git` e de `00_docs/`, que não estão na imagem;
  - `test_seguranca_legenda_ia::test_erro_do_provedor…`: `200 == 500`, igual na imagem da `main`.
- Uma rodada completa como no CI (Postgres descartável novo em `:5544` e o repositório montado em `/repo`) foi **morta por falta de memória** logo depois do `alembic upgrade head` e não foi relançada.

## 5. O que não foi reproduzido e por quê

- **Suíte E2E completa**: morta por falta de memória depois de 8 testes. A falha encontrada foi corrigida, mas falta rerodar a suíte, sobretudo `fotos-upload`, `rfo`, `ltip` e `portal`.
- **pytest em banco limpo**: morto por falta de memória. A rodada no banco compartilhado e a comparação com a `main` mostram que as falhas restantes são de ambiente.
- **Cache `type=gha` do `docker/build-push-action`**: só existe no GitHub Actions. Localmente o build foi `docker build` (e `--no-cache` no frontend).
- **Node 20 do job `frontend`**: o build local rodou em Node 26. O Next 15.5 aceita Node ≥ 18.18, então não se espera diferença, mas não foi testado em Node 20.

Para rerodar (de `03_frontend`, com a stack de §3.1 no ar):

```bash
CI=1 E2E_BASE_URL=http://localhost:3100 E2E_API_BASE_URL=http://localhost:8100/api/v1 npx playwright test
```

Ou basta deixar o CI rodar depois do push.

## 6. Riscos e pendências para o fechamento de lote

- **Upgrade grande no frontend**: Next 14 → 15.5.29 e Fabric 6 → 7. Lint, build, unitários e 7 E2E passaram, mas as telas não testadas pelo E2E não foram exercitadas. Sugestão de risco para `riscos.md`.
- **`next lint` obsoleto** no Next 15: migrar para o ESLint CLI antes do Next 16.
- **`apt-get upgrade` e `apk upgrade`** nos Dockerfiles deixam o build menos reprodutível, em troca de não depender de a imagem base estar em dia. Proposta de decisão (DEC) para `decisoes.md`.
- **Resíduos locais**, não apagados por regra (barreira de volumes e proibição de apagar imagens):
  - volumes `t114_postgres_data`, `t114_minio_data` e `trivy-cache-t114`;
  - imagens `garra-backend:t114`, `garra-backend:t114-main`, `garra-frontend:t114`, `garra-frontend:t114-main`, `garra-t114-backend` e `garra-t114-frontend`.

  Os containers `t114-*` foram removidos (`docker compose … down`, `docker rm -f t114-pytest t114-pgtest`).
