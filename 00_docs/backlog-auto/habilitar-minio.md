# Habilitar o MinIO — passo a passo (ação humana)

Data: 2026-11-25. Deixado por último a pedido do dono. Nenhuma tarefa automática deve mexer nisto.

## O que foi verificado

- `docker manifest inspect minio/minio:latest` e `minio/mc:latest` retornam `denied`; o mesmo comando
  com `postgres:16-alpine` funciona. As imagens oficiais não podem mais ser baixadas do Docker Hub.
- **Causa provável** da falha do CI no passo "Subir MinIO e criar o bucket": o runner do GitHub não tem
  cópia dessas imagens. O log do run não foi lido (o `gh` está sem login), então confirme no passo 1.
- Este PC ainda tem as duas imagens em cache, e o MinIO local está no ar (`garra-minio`, porta 9000).
- A produção no Render **não precisa de MinIO**: o runbook usa `STORAGE_PROVEDOR=local` com Render Disk.
  O MinIO só importa para desenvolvimento e CI.

**Não rode `docker system prune -a` nem `docker image prune -a` neste PC:** as imagens não voltam.

## Passo 1 — Confirmar a causa

Em um PowerShell, na raiz do repositório:

```powershell
gh auth login          # GitHub.com > HTTPS > Login with a web browser
gh run list -L 5
gh run view <id-do-run-que-falhou> --log-failed
```

Esperado: erro de download da imagem `minio/minio` (`denied` ou `not found`). Se o erro for outro, pare
aqui e peça ao Claude para analisar o log.

## Passo 2 — Guardar uma cópia das imagens

```powershell
docker save -o "$HOME\minio-imagens.tar" minio/minio:latest minio/mc:latest
```

Restaurar, se um dia precisar: `docker load -i "$HOME\minio-imagens.tar"`.

## Passo 3 — Publicar a cópia no GitHub Container Registry

1. No GitHub: Settings > Developer settings > Personal access tokens > Tokens (classic). Crie um token
   com `write:packages`. Não o cole em arquivos nem no chat.
2. No terminal (o `docker login` pede o token como senha):

```powershell
docker login ghcr.io -u rafaelroriz-age
docker tag minio/minio:latest ghcr.io/rafaelroriz-age/minio:garra
docker tag minio/mc:latest    ghcr.io/rafaelroriz-age/mc:garra
docker push ghcr.io/rafaelroriz-age/minio:garra
docker push ghcr.io/rafaelroriz-age/mc:garra
```

3. No GitHub, em Packages, abra `minio` e `mc` > Package settings > Change visibility > **Public**
   (assim o CI baixa sem segredo).

O MinIO é AGPL-3.0: ao redistribuir a imagem publicamente, mantenha a referência ao código-fonte
(github.com/minio/minio). Se preferir não publicar, deixe o pacote privado e peça ao Claude para
adicionar o login no `ci.yml`. A cópia também não recebe mais correções de segurança.

## Passo 4 — Apontar o projeto para a cópia

| Arquivo | De | Para |
|---|---|---|
| `.github/workflows/ci.yml` (passo "Subir MinIO") | `minio/minio:latest` | `ghcr.io/rafaelroriz-age/minio:garra` |
| `.github/workflows/ci.yml` (mesmo passo) | `minio/mc:latest` | `ghcr.io/rafaelroriz-age/mc:garra` |
| `05_infra/docker-compose.yml` | as duas imagens | as duas de `ghcr.io` |
| `05_infra/docker-compose.prod.yml`, se citar MinIO | idem | idem |

O job `e2e` usa o `docker-compose.yml`, então esta troca também o atende.

## Passo 5 — Conferir

```powershell
cd 05_infra
docker compose up -d minio createbuckets
docker compose logs createbuckets      # esperado: Bucket "relatorios-prediais" pronto.
cd ..
git add .github/workflows/ci.yml 05_infra
git commit -m "ci: usa copia propria das imagens do MinIO"
git push origin main
gh run watch
```

O push dispara o CI; com o CI verde, o sync leva a `main` para `main_back`, que o Render observa.
Ou seja, **este push pode publicar o backend**: confira antes as variáveis do Render
(`00_docs/backlog-auto/golive-runbook.md`).

## Alternativa sem token

Trocar o MinIO do CI por outro servidor S3 com imagem disponível (`adobe/s3mock` ou
`chrislusf/seaweedfs`). Exige ajustar o passo do CI e revalidar os testes de storage; peça ao Claude.
