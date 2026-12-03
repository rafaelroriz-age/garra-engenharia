# T121 · Construir e escanear o `Dockerfile.render` do backend

- Tarefa: T121 (Engenheiro DevOps). Origem: R-29, DEC-62, [golive-ci-e2e-trivy.md](golive-ci-e2e-trivy.md). Data: 2026-11-25. Branch: `worktree-backlog-T121` (após `git merge --no-edit main`, em `6b2c79f`).
- Nada foi enviado à origem. O CI do GitHub não foi executado. Os passos do MinIO não foram tocados.

## 1. Resultado

| Item | Resultado |
|---|---|
| Build de `04_backend/Dockerfile.render` (`--pull --no-cache`) | exit 0, `garra-backend-render:t121` |
| Pillow na imagem | 13.0.0 |
| Teste de fumaça (WeasyPrint, PIL, PDF) | ok |
| Boot pelo `render-start.sh` | uvicorn como UID 1000 na porta de `$PORT` |
| Trivy 0.69.3, HIGH/CRITICAL, `--ignore-unfixed`, `--exit-code 1` | **exit 0, 0 achados** |
| Matriz do `docker-build-scan` | entrada `backend-render` acrescentada |

Não há achado restante nem `.trivyignore`.

## 2. Comparação dos Dockerfiles e mudança

A única correção de segurança do `04_backend/Dockerfile` que faltava no `Dockerfile.render` era o `apt-get upgrade -y --no-install-recommends` antes do `apt-get install`. Foi aplicada. O Pillow 13 vem do `requirements.txt`, comum às duas imagens.

Preservado, específico do Render: usuário `appuser`, ausência de `USER` (o disco persistente é montado como root), `EXPOSE 8000`, `CMD ["sh", "/app/render-start.sh"]` e o uso de `$PORT`. `render-start.sh` não mudou.

No `ci.yml`, a matriz passou a ter o campo `dockerfile`, usado em `file:` do `docker/build-push-action`, com a entrada `backend-render` (contexto `04_backend`). O scan passa a cobrir `garra-backend-render:ci` com as mesmas flags. A `trivy-action` continua fixada por SHA (`57a97c7e…`, 0.35.0). As demais actions já eram referenciadas por tag (`actions/checkout@v4`, `docker/build-push-action@v7`) e não foram alteradas.

## 3. Comandos e saídas

Contexto de build `04_backend`, o mesmo do Render ([golive-runbook.md](golive-runbook.md), passo 3: Dockerfile Path `./04_backend/Dockerfile.render`, Docker Build Context `./04_backend`).

```bash
docker build --pull --no-cache -f 04_backend/Dockerfile.render -t garra-backend-render:t121 04_backend   # exit 0
```

```text
FROM docker.io/library/python:3.12-slim@sha256:191083cdf6c7bda8c76158983163ead5d5cf7b77cf3033e805bb0f5296f51b4b
1 upgraded, 0 newly installed, 0 to remove and 0 not upgraded.
Unpacking libzstd1:amd64 (1.5.7+dfsg-1+deb13u1) over (1.5.7+dfsg-1) ...
Successfully installed ... pillow-13.0.0 ...
```

A imagem base ainda traz o `libzstd1` vulnerável (o achado HIGH de T114); o `upgrade` o corrige. A imagem sem a mudança não foi construída nem escaneada.

Fumaça (`docker run --rm`, importando `weasyprint` e `PIL` e gerando um PDF):

```text
weasyprint 70.0
pillow 13.0.0 jpg True webp True
pdf 2725 bytes
```

Entrypoint (`docker run -d -e PORT=10000 -e STORAGE_PROVEDOR=local -e STORAGE_LOCAL_DIR=/var/data/storage`, sem banco e sem volume):

```text
200 {"status":"degraded",...,"database":"unavailable","storage":"ok"}
1000 /usr/local/bin/python3.12 /usr/local/bin/uvicorn app.main:app --host 0.0.0.0 --port 10000
drwxr-xr-x 2 appuser appuser 4096 ... /var/data/storage
```

`degraded` é esperado, porque não havia banco. O disco montado de verdade (volume com dono root) não foi simulado nesta tarefa.

Trivy:

```bash
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v trivy-cache-t114:/root/.cache/trivy \
  aquasec/trivy:0.69.3 image --no-progress --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 \
  --format table garra-backend-render:t121     # exit 0
```

```text
garra-backend-render:t121 (debian 13.8)   debian       0
(pacotes python-pkg)                      python-pkg   0 em todos
```

O cache do Trivy é o volume reaproveitado de T114; a saída não registra a data da base de vulnerabilidades.

## 4. Testes do projeto

| Comando | Resultado |
|---|---|
| `ruff check .` (04_backend) | `All checks passed!` |
| `alembic upgrade head` em `garra_engenharia_test` (venv do host) | exit 0 |
| `pytest` no venv do host (Windows) | **não rodou**: erro de coleta, `cannot load library 'libpango-1.0-0'` |
| `pytest` dentro de `garra-backend-render:t121` | **889 passed, 6 failed, 3 errors, 3 skipped, 4 xfailed** (18 min) |
| Repetição dos 9 que falharam, mesma imagem | 5 passed, 4 failed |
| Os mesmos 4 na imagem `garra-backend:t114` (de T114) | os mesmos 4 falham |

O `pytest` na imagem montou o repositório em `/repo`, com o Postgres e o MinIO de dev em `host.docker.internal` e o banco `garra_engenharia_test`. O venv do host tem Pillow 12.3.0, não 13; a execução na imagem é a que cobre o Pillow 13.

Os 4 que persistem não vêm desta mudança, que não toca código Python e não altera o resultado em relação à imagem de T114:

- `test_edificacoes::test_listar_edificacoes_paginado` e `test_gabarito::…lista_15_com_subsistemas` (`16 == 15`): dados acumulados no banco de teste compartilhado, como em T114.
- `test_seguranca_legenda_ia::test_erro_do_provedor_nao_vaza_detalhe_nem_grava_sugestao`: já falhava na `main` segundo T114.
- `test_legenda_ia_endpoints::test_gerar_escreve_apenas_campos_de_sugestao` (`fake_ia.chamadas == 0`): não aparece na lista de T114. A resposta é 200 e a falha é só a contagem de chamadas. Causa **não determinada** (hipótese não verificada: reaproveitamento de sugestão gravada no banco de teste).

Os outros 5 (com `TimeoutError`/500 na primeira rodada) passaram na repetição. Havia outra stack (`t122-*`) no ar na mesma máquina.

`npm run lint` e `npm run build` não se aplicam: o frontend não foi tocado. Não há teste novo no `pytest`: a mudança é de imagem e de CI, e é verificada pelo build, pela fumaça e pelo Trivy acima. A matriz do `ci.yml` foi conferida só com `yaml.safe_load`.

## 5. Pendências para o fechamento de lote

- **R-29**: a parte do `Dockerfile.render` (não escaneado, sem `apt-get upgrade`, não construído com Pillow 13) pode ser dada como resolvida localmente. A parte do E2E continua.
- **DEC-62**: a frase «`Dockerfile.render` não recebeu o `apt-get upgrade` e não é escaneado (R-29)» deixa de valer.
- **05_infra/README.md**: citar que o `docker-build-scan` também cobre o `Dockerfile.render`.
- **CI**: `docker-build-scan` tem `needs: [backend, frontend]`. Enquanto o passo do MinIO falhar ([habilitar-minio.md](habilitar-minio.md)), o job é pulado e a nova entrada não roda. O `sync-deploy-branches.yml` só propaga para `main_back` com o CI verde (DEC-61).
- **Fora do escopo, não alterado**: o cabeçalho do `Dockerfile.render` ainda cita `../render.yaml`, que não existe; `05_infra/README.md` mantém ao mesmo tempo o Render como aposentado e como alvo do go-live.
- **Resíduos locais**: a imagem `garra-backend-render:t121` ficou (não apagar imagens). Os containers `t121-*` foram removidos.
