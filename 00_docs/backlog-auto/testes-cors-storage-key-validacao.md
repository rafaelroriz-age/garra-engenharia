# Validação isolada: test_cors_render e storage_key único (status-0.4)

Refs status-0.4(c). Origem: `status.md` itens 0.3(c) e 0.4(c) — `test_fotos_storage_key_unico.py` com falha registrada e `test_cors_render.py` nunca rodado isolado após entrar na suíte.

## 1. O que já existia no backlog-auto

- **`fotos-event-loop-teste.md` (T137):** a falha de `test_fotos_storage_key_unico.py` era `RuntimeError` por `asyncio.run` dentro de helper chamado por teste síncrono. A correção trocou o corpo do helper; o arquivo passou a `2 passed`. Já cobre o item 0.3(c).
- **`fotos-storage-key-unico.md`:** registra que a migration `e5a1c7d9b3f4` e o teste novo não rodaram por falta de PostgreSQL em localhost:5433 e de `docker`. Ou seja, a validação com banco nunca foi feita nesse doc.
- **`testes-fragilidades-gabarito-rfo.md`, item 3:** `pytest tests/test_cors_render.py -q -p no:warnings` → `2 passed in 0.06s`, sem causa a registrar. Esse é o lote anterior; não era isolado no ambiente atual.
- **`suite-completa-host-lote-r.md` / `suite-completa-pos-lote-n.md`:** `test_cors_render.py` com 2 passed e `test_fotos_storage_key_unico.py` com 2 passed em medições anteriores.

Nenhum doc resolve a validação atual com banco em revisão de head; por isso esta tarefa rodou de novo.

## 2. Comandos e resultados (worktree `backlog-T179`)

| Passo | Comando | Resultado |
|---|---|---|
| Merge | `git merge --no-edit main` | Ok (fast-forward com a main; sem conflito) |
| Porta 5433 | checagem TCP em `localhost:5433` | **aberta** |
| `docker` | `docker ps` / `Get-Command docker` | **indisponível** no PATH deste ambiente (bash e PowerShell) |
| Plugin de timeout | `pytest-timeout` | não instalado e **não declarado** em requirements/pyproject/pytest.ini; instalado só no ambiente local (`pip install pytest-timeout`), sem alterar o repositório |
| CORS isolado | `cd 04_backend && pytest tests/test_cors_render.py -x --timeout=120 -q -p no:cacheprovider` | **2 passed in 0.34s**, exit 0 (banco não é tocado por esse teste) |
| Storage key isolado | `pytest tests/test_fotos_storage_key_unico.py -x --timeout=120 -q -p no:cacheprovider` | **ERROR** no primeiro teste (`test_segundo_vinculo_da_mesma_chave_retorna_409`), exit 1 (ver seção 3) |
| Lint | `python -m ruff check .` em `04_backend` | **All checks passed!**, exit 0 |

Observação: nenhuma das execuções acima usou `timeout` do MSYS; os testes rodaram um de cada vez.

## 3. Falha do storage_key: causa e onde está

Saída relevante:

```
sqlalchemy.exc.ProgrammingError: <class 'asyncpg.exceptions.UndefinedColumnError'>:
coluna "bairro" da relação "edificacoes" não existe
[SQL: INSERT INTO edificacoes (..., bairro, ...) VALUES (...)]
```

**Causa provável: estado do banco de dados, não defeito do teste nem da aplicação.**

- A coluna `bairro` é criada pela migration `alembic/versions/a8c4e2f6d1b3_cadastro_campos_cliente_gt175.py` (GT175). O ORM já a usa.
- O banco que os testes atingiram (`settings.database_url` → `localhost:5432/garra_engenharia`, por causa do `.env` do backend) está na revisão `d3e7a1c5f9b2`; o head do repositório é `c7e3a9f1d5b8`. Ou seja, o banco está atrás das migrations do projeto.
- `tests/conftest.py` não roda Alembic: o schema depende de o banco estar migrado a head antes dos testes.

Por que não foi corrigido nesta tarefa:

- **Não é defeito de fixture/isolamento do teste.** Os dois arquivos de teste continuam como estavam (nenhum arquivo de teste foi alterado).
- **O banco do compose (5433) não foi acessado.** A porta está aberta, mas a autenticação com as credenciais do `04_backend/.env` falhou (`password authentication failed for user "garra"`). O `05_infra/.env` não existe neste worktree (é ignorado pelo git) e não consegui carregá-lo a partir do checkout principal, porque o ambiente bloqueou o comando.
- **Não migrei o banco de 5432.** Ele não é o banco do compose e não é meu para alterar; `alembic upgrade head` ali seria uma mudança de dados fora do escopo.

## 4. Resultado para o status

- **`test_cors_render.py` — validado isoladamente:** 2 passed (exit 0), no ambiente desta execução.
- **`test_fotos_storage_key_unico.py` — NÃO validado nesta execução:** falha de ambiente (banco não migrado a head). Não há evidência de que o teste está quebrado; a última medição com banco adequado registrou 2 passed (`fotos-event-loop-teste.md`, T137).
- **`ruff check .` — passou.** Os 3× F811 pré-existentes em `test_fotos_storage_key_unico.py` (registrados em `v1-*.md`) não aparecem mais.

## 5. Para fechar a validação (ação humana ou próxima tarefa)

1. Garantir que o PostgreSQL do compose (`05_infra/docker-compose.yml`, porta 5433) está no ar com `05_infra/.env` válido, e que `04_backend/.env` aponta para ele (`POSTGRES_PORT=5433`), ou exportar as variáveis só para o comando.
2. Em `04_backend`: `python -m alembic upgrade head` nesse banco, e confirmar `python -m alembic current` = `c7e3a9f1d5b8 (head)`.
3. Rodar `pytest tests/test_fotos_storage_key_unico.py -x --timeout=120` (com `pytest-timeout` instalado).

## 6. Propostas de decisão (não aplicadas; para o integrador)

- **Declarar `pytest-timeout` nas dependências de desenvolvimento do backend.** O `--timeout` do pytest não existe sem o plugin, e `pytest.ini` não o carrega. Hoje a instalação é manual. Registrar em `decisoes.md` se aprovado.
- **Documentar a dependência de banco migrado a head para os testes de integração** (ex.: passo `alembic upgrade head` no README de testes), porque o conftest não faz isso e a falha desta execução veio daí.

## 7. Arquivos tocados

- Criado: `00_docs/backlog-auto/testes-cors-storage-key-validacao.md` (este doc).
- Nenhum arquivo de código, teste, migration ou doc de gestão foi alterado. Nenhum container foi criado nem derrubado (sem `docker` disponível).
