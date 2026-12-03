# Validação do CRUD de Ocorrências com PostgreSQL (R-13)

**Risco:** R-13 (00_docs/projeto/riscos.md) — correções L1–L7 do CRUD de Ocorrências (DEC-34) foram aplicadas na T08 sem execução dos testes, por falta de PostgreSQL.

**Conclusão: R-13 permanece ABERTO (manter).** Os testes não rodaram neste ambiente porque o PostgreSQL de `05_infra/docker-compose.yml` (localhost:5433) não subiu. Nenhum resultado foi inventado. O fechamento depende de rodar a validação abaixo com o banco no ar.

## 1. Subida do banco

Comandos executados (a partir de `05_infra/`):

```
cp .env.example .env            # só se .env não existia (não versionado)
docker compose up -d postgres
```

Resultado:

- `docker` não estava no PATH do PowerShell; o executável existe em `C:\Program Files\Docker\Docker\resources\bin\docker.exe`.
- O serviço Windows `com.docker.service` estava **Stopped**. `Start-Service` não concluiu (provável falta de elevação).
- Docker Desktop foi iniciado manualmente, mas `docker info` não respondeu em ~40 s após a espera. O engine não ficou disponível.
- Não houve `docker compose up` bem-sucedido. Nenhum container foi criado, então não há containers a derrubar.
- Na porta 5433 escuta apenas `com.docker.backend`, sem Postgres de contêiner acessível.
- Existe um PostgreSQL 17 nativo (serviço `postgresql-x64-17`, Running) na porta 5432. **Não foi usado**: não é o banco declarado do projeto (5433, compose), e as credenciais dele não são conhecidas neste contexto. Usá-lo exigiria adivinhar credenciais e mudaria o ambiente de validação.

## 2. Testes do backend

Nenhum teste foi executado contra o PostgreSQL, porque o banco não subiu.

| Arquivo | passed | failed | skipped | Situação |
|---|---|---|---|---|
| tests/test_ocorrencias_regras.py | — | — | — | não rodou (sem banco) |
| tests/test_ocorrencias_prioridade.py | — | — | — | não rodou (sem banco) |
| tests/test_ocorrencias_gut.py | — | — | — | não rodou (sem banco) |
| tests/test_ocorrencias_dashboard.py | — | — | — | não rodou (sem banco) |
| tests/test_rfo_docx_ocorrencias.py | — | — | — | não rodou (sem banco) |

Comando previsto (a partir de `04_backend/`, um arquivo por vez, com limite de tempo via pytest-timeout, sem exportar o `.env` inteiro; o `conftest.py` já força `LEGENDA_IA_PROVEDOR=fake`):

```
python -m pytest tests/test_ocorrencias_regras.py --timeout=300 -q
```

## 3. Correções

Nenhuma. Sem execução dos testes não há falha observada para classificar entre defeito de código e teste desatualizado. Nenhum arquivo de `app/` ou `tests/` foi alterado. Nenhuma migration foi criada.

## 4. Lint

```
ruff check .   # em 04_backend/
```

Resultado: **All checks passed!**

## 5. Próximos passos para fechar R-13

1. Iniciar o Docker Desktop com o engine de pé (`docker info` respondendo) e, em `05_infra/`, rodar `docker compose up -d postgres` (garantir `POSTGRES_PASSWORD` no `.env`).
2. Em `04_backend/`, rodar cada um dos cinco arquivos acima, um por vez, com `--timeout`.
3. Para cada falha, classificar como defeito do código (`app/services/ocorrencia_service.py`, `app/repositories/ocorrencia_repository.py`, `app/api/v1/ocorrencias.py`) ou teste desatualizado, e registrar aqui.
4. Se todos passarem, propor ao integrador fechar R-13 com a evidência de contagens desta página. Não editar riscos.md neste worktree.
5. Derrubar os containers ao terminar (`docker compose down`, sem `-v` e sem prune de imagens).

## Decisões propostas

- Nenhuma decisão nova. Sugestão ao integrador: manter R-13 aberto até a execução acima ter contagens reais.
