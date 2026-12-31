# Versão publicada no `/health`

`GET /health` passou a trazer `versao`: os 12 primeiros caracteres do commit que está rodando. Serve para confirmar um
deploy do backend sem abrir o painel do Render.

- O valor vem de `RENDER_GIT_COMMIT`, que o Render define sozinho. Nada a configurar.
- Fora do Render (PC, Docker, CI) o valor é `null`.
- O repositório é público, então o commit não revela nada novo. A versão do Python e das bibliotecas não é informada.

## Como conferir um deploy

O Render publica a `main_back`, então o commit informado é o da sincronização. O segundo pai dele é o merge na `main`:

```bash
git fetch origin
git log -1 --oneline <versao>^2
```

Se o resultado for o último commit da `main`, o backend está em dia.

Sem mudança no `openapi.json`: a resposta do `/health` já era um objeto livre. Os campos existentes não mudaram.

Verificação local: `tests/test_health.py` com 2 aprovados. A suíte completa roda no CI do PR.
Nada a levar para `00_docs/` no fechamento de lote; a T202 (`/health/ready`) pode reaproveitar `VERSAO_PUBLICADA`.
