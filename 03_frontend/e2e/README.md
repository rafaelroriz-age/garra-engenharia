# E2E (Playwright)

Testes de navegador do frontend (BL-21, RNF-06). Rodam contra uma stack real (backend FastAPI,
PostgreSQL e MinIO), exceto os specs que mockam a API com `page.route`/`context.route`.

## Configs

| Config | Specs | Precisa de |
|---|---|---|
| `playwright.config.ts` | todos os `e2e/*.spec.ts`, exceto os três abaixo | front em `E2E_BASE_URL` (padrão `http://localhost:3000`) e API em `E2E_API_BASE_URL` (padrão `http://localhost:8000/api/v1`), com migrations, `seed_gabarito` e `seed_admin` aplicados |
| `playwright.sw.config.ts` | `sw-basepath.spec.ts` | nada: faz o build e sobe o próprio servidor (porta 3110); API mockada |
| `playwright.offline.config.ts` | `offline-dec26.spec.ts` | nada: `webServer` faz o build e serve `out/` (porta `E2E_OFFLINE_PORTA`, padrão 3120); API mockada |
| `playwright.modo-leitura.config.ts` | `modo-leitura-dec57.spec.ts` | backend em `E2E_API_BASE_URL` com CORS para `http://localhost:3100`, e `python` com as dependências do backend no `PATH`, com as `POSTGRES_*` do mesmo banco (roda `app.scripts.gerar_snapshot`) |

Os três configs dedicados reescrevem `03_frontend/out/`.

## Worktree ou clone novo

Rode `npm ci` em `03_frontend/` antes de qualquer E2E, lint ou build: o worktree nasce sem
`node_modules`, e o Playwright falha com `Cannot find module '@playwright/test'`.

## Porta do E2E offline (`E2E_OFFLINE_PORTA`)

O padrão é 3120. O config não reaproveita servidor (DEC-65): se a porta estiver ocupada (por exemplo,
por outro worktree), o run falha com `... is already used`. Escolha uma porta livre.

```bash
# Git Bash, a partir de 03_frontend/
CI=1 E2E_OFFLINE_PORTA=3141 npx playwright test -c playwright.offline.config.ts
```

```powershell
# PowerShell: a porta está livre se o comando não devolver nada
Get-NetTCPConnection -LocalPort 3141 -State Listen -ErrorAction SilentlyContinue
$env:CI='1'; $env:E2E_OFFLINE_PORTA='3141'; npx playwright test -c playwright.offline.config.ts
```

**Windows: `C:\Windows\System32` precisa estar no `PATH`.** O Playwright encerra o `webServer` com
`taskkill`. Sem ele no `PATH`, os testes passam, mas o runner fica parado e o servidor continua na
porta. Confira com `Get-Command taskkill`; se faltar, acrescente só para a sessão:

```bash
export PATH="$PATH:/c/Windows/System32"      # Git Bash
```

```powershell
$env:Path += ';C:\Windows\System32'          # PowerShell
taskkill /?                                  # deve mostrar a ajuda
```

O passo em PowerShell foi validado em 2026-11-25 (T146): duas execuções seguidas na mesma porta,
ambas com exit 0, porta livre depois e sem processo órfão. A linha de Git Bash não foi usada em um
run completo. O ajuste vale só para a sessão: repita-o em cada terminal novo (se a ferramenta não
preserva o ambiente entre comandos, ponha-o no mesmo comando do run).

Se o runner for morto à força (por exemplo, por falta de memória), o `build-e-servir.mjs` pode
continuar ouvindo na porta. Confira o PID e a linha de comando e encerre só o processo do seu run.

## Stack isolada para o E2E (sem tocar no banco de dev)

O `05_infra/docker-compose.yml` fixa `container_name`, nomes de volume e de rede (`garra-*`). Para
não usar o banco de dev (`garra_engenharia`) nem os volumes `garra_*`, suba um projeto compose
próprio com um override que troca esses nomes e um `.env` com outras portas (T122):

```yaml
# compose.e2e.yml (fora do repositório, ex.: pasta temporária)
services:
  postgres: { container_name: e2e-postgres, restart: "no" }
  minio: { container_name: e2e-minio, restart: "no" }
  createbuckets: { container_name: e2e-minio-createbuckets }
  backend:
    container_name: e2e-backend
    restart: "no"
    command: ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
  frontend: { container_name: e2e-frontend, restart: "no" }
volumes:
  postgres_data: { name: e2e_postgres_data }
  minio_data: { name: e2e_minio_data }
networks:
  garra-net: { name: e2e-net }
```

`e2e.env`: cópia de `05_infra/.env.example` com `POSTGRES_DB=garra_e2e`, `POSTGRES_PORT=5522`,
`MINIO_API_PORT=9122`, `MINIO_CONSOLE_PORT=9123`, `BACKEND_PORT=8122` e
`BACKEND_CORS_ORIGINS=http://localhost:3122,http://localhost:3100`.

```bash
cd 05_infra
docker compose -p garra-e2e --env-file e2e.env -f docker-compose.yml -f compose.e2e.yml up -d --build postgres minio createbuckets backend
docker exec e2e-backend alembic upgrade head
docker exec e2e-backend python -m app.scripts.seed_gabarito
docker exec e2e-backend python -m app.scripts.seed_admin

cd ../03_frontend
npm ci
# Front: export estático (mais leve) ou `npx next dev -p 3122` (o que o CI usa).
NEXT_PUBLIC_API_URL=http://localhost:8122/api/v1 npm run build
E2E_OFFLINE_PORTA=3122 node e2e/servir-out.mjs &

export E2E_BASE_URL=http://localhost:3122 E2E_API_BASE_URL=http://localhost:8122/api/v1
npx playwright test e2e/fotos-upload.spec.ts --workers=1   # um arquivo por vez se a máquina tiver pouca memória
```

Ao terminar: `docker compose -p garra-e2e ... down`. Os volumes `e2e_*` só saem com `down -v`.

## Versão do `fabric` no E2E do editor (GT188)

Na GT188, o `node_modules` da `main` estava com `fabric` 6.9.1, fora do lock. O `package.json` pede `^7.4.0` e o `package-lock.json` fixa `7.4.0`. Correção: rodar `npm ci` a partir de `03_frontend` antes do E2E do editor (`npx playwright test e2e/anotacao-editor-reabrir.spec.ts`). `npm ci` reinstala exatamente o que está no lock.

## Cuidados

- Em máquina com pouca memória, rode um arquivo por vez. A suíte inteira de uma vez já foi morta por
  falta de memória (T114).
- Os specs criam dados com nomes únicos (`nomeUnico`). A API não tem DELETE para edificação,
  contrato, inspeção nem visita, então esses registros ficam no banco usado.
