# GT185 · Contrato OpenAPI versionado no repositório, com teste de deriva

Origem: `00_docs/cliente_sugestoes/analise-lacunas.md` (I-02) e `Especificacao_Integracao_Claude.md` §2.1.
Papel: backend (`.github/agents/backend.agent.md`). Data: 2026-12-02.

## O que mudou

| Arquivo | Mudança |
|---|---|
| `04_backend/app/scripts/exportar_openapi.py` | Script novo. Importa `app.main.app`, chama `app.openapi()` e grava `04_backend/openapi/openapi.json` com `indent=2`, `sort_keys=True`, `ensure_ascii=False`, quebra de linha final `\n` (sem CRLF). Expõe `gerar_esquema()` e `serializar()` para o teste reutilizar. |
| `04_backend/openapi/openapi.json` | Contrato gerado e versionado (OpenAPI `3.1.0`, gerado pelo FastAPI 0.162.0; 7982 linhas, 205626 bytes). |
| `04_backend/tests/test_openapi_versionado.py` | Teste novo (3 casos): arquivo existe; arquivo bate byte a byte com o gerado em memória (falha com a mensagem "…rode python -m app.scripts.exportar_openapi…"); arquivo é OpenAPI 3.x com ao menos um caminho. |
| `04_backend/README.md` | Um parágrafo sobre o comando e o teste, antes de "Os testes de `tests/test_models.py`…". |
| `00_docs/backlog-auto/GT185-openapi-versionado.md` | Este Doc. |

`app/main.py` não foi alterado. `/docs`, `/redoc` e `/openapi.json` continuam desligados fora de desenvolvimento (`main.py:63-70`); a publicação em homologação segue dependendo da pergunta 12 da análise.

## Variáveis de ambiente usadas pelo script

O script não lê o `.env` real nem usa banco. Define só, com `os.environ.setdefault` antes do import de `app.main`, as mesmas que `tests/conftest.py` usa:

- `LEGENDA_IA_PROVEDOR=fake`
- `DEEPSEEK_API_KEY=` (vazio)

Nenhuma variável nova foi criada, então `.env.example` não precisou de alteração.

## Conteúdo que varia por ambiente

Verificado no arquivo gerado: não há `servers` (sem URL de servidor), não há `dsn`, `localhost`, `secret` nem caminho de `.env`. O único metadado é `info.version` = `"0.1.0"`, fixo no código (`app/main.py`). Nada precisou ser removido do esquema. A versão do FastAPI não entra no arquivo.

Ponto para decisão futura (não bloqueia): o FastAPI gera `openapi: 3.1.0`. A especificação pede "OpenAPI 3"; 3.1 é da família 3.x e o teste aceita qualquer `3.*`. Se o cliente exigir 3.0.x, a conversão é uma decisão nova.

## Determinismo

Duas execuções seguidas de `python -m app.scripts.exportar_openapi` produziram o mesmo MD5 (`55b0173b48074bd4ce5a12e637424c21`) e o mesmo tamanho (205626 bytes), com LF e sem CR.

## Validação

Rodado de `04_backend` (Python do sistema, 3.14.6; o projeto pede 3.12 — ver README). O worktree não tinha `.venv`, então usei as dependências do Python do sistema (FastAPI 0.162.0, Pydantic 2.13.4).

```text
$ python -m app.scripts.exportar_openapi
OpenAPI gravado em …\04_backend\openapi\openapi.json

$ python -m pytest tests/test_openapi_versionado.py -q
...                                                                      [100%]
3 passed in 21.61s

$ ruff check .
All checks passed!
```

- O teste novo não usa banco (nenhum fixture de `db_session`). Nenhum PostgreSQL foi subido nem tocado.
- O PostgreSQL de `localhost:5433` não foi verificado (`pg_isready` não existe neste PC). Não foi necessário para este teste.
- `pytest` da suíte completa não foi rodado, porque a tarefa pediu só o teste novo e o `ruff`.

## Decisões propostas

- **Proposta (não aplicada em `decisoes.md`):** manter o contrato como arquivo gerado e versionado, regenerado por comando explícito, com teste de deriva no CI da suíte backend. A publicação de `/docs` em homologação continua pendente da pergunta 12.

## Para o fechamento de lote

- `00_docs/projeto/backlog-tarefas.md` e `backlog-kanban.md`: GT185 → concluído (pelo integrador).
- `00_docs/projeto/status.md`: registrar que I-02 tem o arquivo versionado; a publicação em homologação ficou em aberto (C-09 na análise de lacunas).
- `00_docs/cliente_sugestoes/analise-lacunas.md`: I-02 de "parcial" para "feito (versionamento); publicação pendente".
