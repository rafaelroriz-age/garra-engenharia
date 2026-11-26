# `test_legenda_ia_deepseek.py` instável: o teste lia a configuração do ambiente

Refs R-19. Tarefa T160. Continuação de [legenda-ia-fixture-rota.md](legenda-ia-fixture-rota.md) (4 failed, 41 passed na suíte; 45 passed isolado).

## Causa

Parte dos testes monta `Settings()` esperando os padrões (`legenda_ia_provedor="fake"`, sem chave). `Settings` (`04_backend/app/core/config.py`) também lê as variáveis de ambiente do processo e o `.env` do diretório atual. Com `LEGENDA_IA_PROVEDOR=deepseek` e `DEEPSEEK_API_KEY` preenchida, por qualquer das duas vias, falham sempre os mesmos 4 testes, o mesmo placar da T152:

| Teste | Falha |
|---|---|
| `test_padrao_e_fake_e_nao_exige_chave` | `assert 'deepseek' == 'fake'` |
| `test_deepseek_sem_chave_em_desenvolvimento_responde_503` | `DID NOT RAISE DomainError` |
| `test_fake_em_producao_responde_503` | `DID NOT RAISE DomainError` |
| `test_producao_com_deepseek_sem_chave_falha_na_inicializacao` | `DID NOT RAISE ValidationError` |

Não há defeito no código de produto: ler ambiente e `.env` é o comportamento esperado.

**Por que apareceu só na rodada da suíte (inferência, não confirmada):** o `04_backend/.env` do checkout principal (modificado em 2026-11-12) tem `LEGENDA_IA_PROVEDOR=deepseek` e `DEEPSEEK_API_KEY` preenchida (valor não lido). O worktree não tem `.env`. Se o `run_suite.sh` da T152 exportou esse arquivo para obter a senha do banco, as duas variáveis foram junto, e a repetição isolada, sem a exportação, passou. O script e o log ficaram fora do repositório e não foram conferidos. A T151, que definiu `LEGENDA_IA_PROVEDOR=fake` e não carregou a chave, teve 45 passed.

## Reprodução

Antes da correção, a partir de `04_backend`, sem chave real e sem chamada à DeepSeek:

| Cenário | Resultado |
|---|---|
| Arquivo isolado, 6 vezes | 45 passed em todas |
| Rodado 3 vezes depois dos outros `tests/test_legenda_ia*.py` (um processo por arquivo; nessa passada os outros tinham erros de setup, por falta das credenciais do banco no worktree) | 45 passed em todas |
| `LEGENDA_IA_PROVEDOR=deepseek DEEPSEEK_API_KEY=sk-falsa-t160 pytest tests/test_legenda_ia_deepseek.py` | **4 failed, 41 passed** |
| Mesmos valores falsos em um `04_backend/.env` temporário (removido depois) | **4 failed, 41 passed** |

Traceback (variáveis de ambiente, `--tb=short`):

```
tests\test_legenda_ia_deepseek.py:167: in test_padrao_e_fake_e_nao_exige_chave
    assert Settings().legenda_ia_provedor == "fake"
E   AssertionError: assert 'deepseek' == 'fake'
tests\test_legenda_ia_deepseek.py:179: in test_deepseek_sem_chave_em_desenvolvimento_responde_503
    with pytest.raises(DomainError) as exc:
E   Failed: DID NOT RAISE <class 'app.core.errors.DomainError'>
tests\test_legenda_ia_deepseek.py:186: in test_fake_em_producao_responde_503
    with pytest.raises(DomainError) as exc:
E   Failed: DID NOT RAISE <class 'app.core.errors.DomainError'>
tests\test_legenda_ia_deepseek.py:192: in test_producao_com_deepseek_sem_chave_falha_na_inicializacao
    with pytest.raises(ValidationError, match="DEEPSEEK_API_KEY"):
E   Failed: DID NOT RAISE <class 'pydantic_core._pydantic_core.ValidationError'>
```

Banco e cache de chamadas de IA não participam: o arquivo não abre sessão de banco. Não é o precedente do R-26.

## Correção (só teste)

`04_backend/tests/test_legenda_ia_deepseek.py`:

- fixture `autouse` `_configuracao_isolada`: desliga o `env_file` de `Settings` e remove do ambiente as variáveis com nome de campo de `Settings`, só durante cada teste (`monkeypatch`);
- teste novo `test_configuracao_dos_testes_ignora_ambiente_e_env`, que cobre as duas vias;
- nenhuma asserção alterada. `conftest.py`, código de produto e `test_snapshot.py` não foram tocados.

## Validação depois da correção

Venv `04_backend/.venv` do checkout principal.

| Cenário | Resultado |
|---|---|
| Arquivo isolado, 3 vezes | 46 passed |
| Com as variáveis falsas | 46 passed |
| Com o `.env` falso | 46 passed |
| Depois dos outros `test_legenda_ia*.py` | 46 passed |
| `ruff check .` | All checks passed! |

Os outros dez arquivos, um processo cada, com o `garra-postgres` já no ar (`127.0.0.1:5433`), `POSTGRES_DB=garra_engenharia_test`, `alembic upgrade head`, `LEGENDA_IA_PROVEDOR=fake` e `STORAGE_PROVEDOR=local` em pasta temporária: `aprovacao` 6, `aprovacao_concorrente` 11, `contexto` 12, `corridas` 6, `endpoints` 14, `limites` 54, `modelo` 24, `recuperacao` 14, `retry_after` 2, `telemetria` 14, todos passed. Do `.env` principal foram carregados só usuário e senha do PostgreSQL e o segredo JWT. Nenhum container foi criado.

A suíte completa do backend não foi rodada: a mudança fica em um arquivo de teste.

## Pendências propostas para o integrador

1. **R-19:** registrar a parte dos 4 testes instáveis como resolvida. A suíte completa sobre o código integrado e o `test_snapshot.py` continuam fora desta tarefa.
2. **Scripts de suíte:** não exportar o `.env` inteiro; carregar só `POSTGRES_*`, `MINIO_*` e `JWT_SECRET_KEY` e definir `LEGENDA_IA_PROVEDOR=fake`.
3. **Chave real em testes (não verificado):** se a inferência acima estiver certa, a suíte da T152 rodou com a chave real no ambiente. Não foi verificado se algum outro teste chegou a chamar a DeepSeek; vale conferir o consumo no painel do provedor. Quem rodar `pytest` no checkout principal também carrega esse `.env`.
4. **Proteção global (proposta):** avaliar no `conftest.py` um padrão que force `LEGENDA_IA_PROVEDOR=fake` e remova `DEEPSEEK_API_KEY` na suíte toda. Os outros arquivos não foram testados com o provedor `deepseek` no ambiente.
