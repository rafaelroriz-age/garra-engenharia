# Testes forçam o provedor de IA fake (R-33)

**Risco:** R-33 em `00_docs/projeto/riscos.md` (item 0.11(v) de `status.md`). O `pytest` rodado no checkout principal carrega `04_backend/.env`, que tem `LEGENDA_IA_PROVEDOR=deepseek` e chave real, e pode gerar consumo no provedor.

## O que mudou

- `04_backend/tests/conftest.py`: antes de qualquer import que leia configuração (`get_settings()` e `app.core.database`), define em `os.environ`:
  - `LEGENDA_IA_PROVEDOR=fake`
  - `DEEPSEEK_API_KEY=""`
- Por que funciona: no pydantic-settings a variável de ambiente tem prioridade sobre o `.env` (`env_file=".env"` em `app/core/config.py`). Chave vazia vira `SecretStr("")`, e `_validar_segredos_de_producao` trata chave vazia como ausente (`.strip()`). Resultado: nenhuma chave utilizável.
- `04_backend/tests/test_conftest_provedor_fake.py` (novo, 2 testes): roda `tests.conftest` + `get_settings()` num subprocesso com `LEGENDA_IA_PROVEDOR=deepseek` e chave fictícia. Confere que o provedor vira `fake` e que a chave não é utilizável. O subprocesso devolve só o nome do provedor e um booleano; a chave não é impressa.
- Código de produção: não alterado. Testes existentes: não alterados.

## Comandos e resultados

Ambiente: Python 3.14 (`anaconda3`), pytest 9.2.0. Com banco, rodei a partir de `04_backend/` carregando do `05_infra/.env` apenas `POSTGRES_*`, `MINIO_*` e `JWT_SECRET_KEY` (valores não impressos), com `POSTGRES_HOST=127.0.0.1` e `POSTGRES_PORT=5433`. Um arquivo por vez.

| Comando | Resultado |
|---|---|
| `pytest tests/test_conftest_provedor_fake.py` | **2 passed** |
| `pytest tests/test_conftest_provedor_fake.py tests/test_legenda_ia_deepseek.py tests/test_deepseek_instrucao_json.py` | **55 passed** (após o último ajuste) |
| `pytest tests/test_avaliar_legenda_ia.py` | 31 passed |
| `pytest tests/test_legenda_ia_contexto.py` | 12 passed |
| `pytest tests/test_legenda_ia_deepseek.py` | 46 passed |
| `pytest tests/test_legenda_ia_limites.py` | 54 passed (1 warning) |
| `pytest tests/test_legenda_ia_modelo.py` | 24 passed |
| `pytest tests/test_legenda_ia_retry_after.py` | 2 passed |
| `pytest tests/test_storage_legenda_ia.py` | 5 passed |
| `pytest tests/test_deepseek_instrucao_json.py` | 7 passed |
| `pytest tests/test_legenda_ia_aprovacao.py` | 12 errors (banco) |
| `pytest tests/test_legenda_ia_aprovacao_concorrente.py` | 2 passed, 18 errors (banco) |
| `pytest tests/test_legenda_ia_corridas.py` | 6 failed, 6 errors (banco) |
| `pytest tests/test_legenda_ia_endpoints.py` | 2 passed, 25 errors (banco) |
| `pytest tests/test_legenda_ia_recuperacao.py` | 8 passed, 1 failed, 5 errors (banco) |
| `pytest tests/test_legenda_ia_telemetria.py` | 8 passed, 6 errors (banco) |
| `pytest tests/test_seguranca_legenda_ia.py` | 8 passed, 30 errors (banco) |
| `pytest tests/test_chamadas_ia_resposta_null.py` | 4 failed (banco) |
| `pytest tests/test_exportar_dataset_legenda.py` | 3 passed, 4 errors (banco) |
| `pytest tests/test_limpar_chamadas_ia.py` | 4 passed, 5 errors (banco) |
| `ruff check .` (em `04_backend/`) | **All checks passed!** (após remover `noqa: E402` que o ruff acusava como não usado) |

### Falhas de banco: causa

Todas as falhas com banco têm a mesma origem: o Postgres do `garra-postgres` (localhost:5433, no ar) está com schema atrás das migrations.

- `relation "chamadas_ia" does not exist` (test_chamadas_ia_resposta_null, test_legenda_ia_corridas, test_limpar_chamadas_ia)
- `column "cidade" of relation "edificacoes" does not exist` (test_legenda_ia_aprovacao*, test_legenda_ia_endpoints, test_legenda_ia_recuperacao, test_seguranca_legenda_ia, test_exportar_dataset_legenda, test_legenda_ia_telemetria)

Não rodei `alembic upgrade head` nesse banco porque ele é de dev compartilhado e o schema não é meu para alterar. Essas falhas não vêm do conftest: no worktree não existe `04_backend/.env`, então o padrão já era `fake` antes da mudança. Ainda assim, **esses testes não foram validados com a mudança**.

Para fechar: aplicar as migrations em um banco descartável (ou no dev, com aprovação) e rodar de novo os arquivos marcados acima.

## Pendências e decisões propostas

- Validar os 14 arquivos de legenda IA com banco no schema de head (ver acima).
- Propor (não aplicado): ao rodar `pytest` no checkout principal, confirmar que o `.env` do checkout não entra em chamadas reais. O conftest já neutraliza, mas o risco fica fechado só quando o próprio risco R-33 for reclassificado em `riscos.md` (fora do escopo deste job).
- Containers: não subi nenhum. Os que estavam no ar (`garra-postgres`, `garra-minio`, `garra-backend`, `garra-frontend`) não são descartáveis e foram mantidos. Nenhuma imagem foi removida.

## Commit

`test(backend): forçar provedor de IA fake nos testes (R-33)`, com `Refs R-33`.
