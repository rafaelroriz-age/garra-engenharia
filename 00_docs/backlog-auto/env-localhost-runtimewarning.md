# Host 127.0.0.1 no .env.example e RuntimeWarning de corrotina (R-14)

- **Referência:** T143 · Papel: Engenheiro Backend · Branch: `worktree-backlog-T143`, sem push.
- **Data:** 2026-11-25.
- **Origem:** [suite-completa-backend-conclusao.md](suite-completa-backend-conclusao.md), itens "Falhas e propostas de correção" (3) e "Avisos sem falha".

## Resumo

1. `04_backend/.env.example`: `POSTGRES_HOST` e `MINIO_HOST` passaram de `localhost` para `127.0.0.1`, com comentário sobre o motivo. Nenhum consumidor dentro de container foi alterado.
2. `RuntimeWarning: coroutine 'Connection._cancel' was never awaited` em `tests/test_golive_boot.py` e `tests/test_seguranca.py`: origem identificada e corrigida nos dois arquivos de teste, com fixture local. **Nenhum arquivo de `app/` foi alterado.** Os dois arquivos passam sem o aviso.

## 1. `04_backend/.env.example`

### Quem lê o arquivo (busca por `env.example`, por `POSTGRES_HOST` e `MINIO_HOST`)

| Consumidor | Como usa | Efeito da troca |
|---|---|---|
| `README.md` do backend (`cp .env.example .env`) | cópia manual para desenvolvimento local, fora de Docker | é o alvo da mudança |
| `.github/workflows/ci.yml`, job do backend | define `POSTGRES_HOST: localhost` e demais variáveis no `env:` do job; não copia `04_backend/.env.example` | nenhum (variáveis de ambiente têm precedência sobre `.env`) |
| `.github/workflows/ci.yml`, passo "Subir a stack" | `cp .env.example .env` dentro de `05_infra/`, que é outro arquivo (`05_infra/.env.example`) | nenhum |
| `05_infra/docker-compose.yml` e `docker-compose.prod.yml` | fixam `POSTGRES_HOST: postgres` e `MINIO_HOST: minio` no serviço `backend` | nenhum: dentro do container o compose prevalece |
| `05_infra/local/*`, `05_infra/.env.render.example`, `garra-local.ps1` | arquivos próprios, não leem `04_backend/.env.example` | nenhum |

Nenhum arquivo `.env` real foi lido para exibição nem commitado. O `04_backend/.env` local deste worktree foi copiado do checkout principal só para rodar os testes; `git check-ignore` confirma que está ignorado (`.gitignore:2`).

### Mudança

```
POSTGRES_HOST=127.0.0.1   # antes: localhost
MINIO_HOST=127.0.0.1      # antes: localhost
```

Com comentário explicando o IPv6 primeiro no Windows, a medição de 2,2 s contra 0,17 s, e que o compose fixa `postgres`/`minio` dentro de containers.

Medição de origem (suite-completa-backend-conclusao.md, com `asyncpg`): 2,2 s por conexão via `localhost` contra 0,17 s via `127.0.0.1`. Esta tarefa não repetiu essa medição; apenas registra a troca.

Também foi atualizado o `04_backend/README.md`? **Não.** O README já menciona `127.0.0.1` em uma nota (linha 178, feita na T141). Nada a mudar nele.

## 2. RuntimeWarning `Connection._cancel`

### Reprodução

Comandos a partir de `04_backend`, um arquivo por vez, com `PYTHONTRACEMALLOC=10` e `-W default::RuntimeWarning`, antes da correção:

```
python -m pytest tests/test_golive_boot.py -q -p no:cacheprovider -W default::RuntimeWarning --tb=short
python -m pytest tests/test_seguranca.py -q -p no:cacheprovider -W default::RuntimeWarning --tb=short
```

Saída relevante (antes):

- `test_golive_boot.py`: `15 passed, 6 warnings in 118.36s` e `RuntimeWarning: coroutine 'Connection._cancel' was never awaited`.
- `test_seguranca.py`: `8 passed, 2 warnings in 123.21s` e o mesmo aviso.

O traceback do `tracemalloc` aponta a mesma cadeia nos dois arquivos:

```
sqlalchemy/dialects/postgresql/asyncpg.py:912  await self._connection.close(timeout=2)
asyncpg/connection.py:1513  await self._protocol.close(timeout)
asyncpg/connection.py:1682  self._cancellations.add(self._loop.create_task(self._cancel(waiter)))
```

A conexão é fechada durante a coleta de lixo (`gc.collect()`), dentro de um `anyio`/`asyncio.run` de outra loop. A tarefa `_cancel` é criada numa loop que já não roda mais, então nunca é aguardada.

### Origem

- `app/core/database.py:15` cria um engine global `create_async_engine(settings.database_url, pool_pre_ping=True)`, **com pool padrão**.
- `app/main.py:114` (`/health`) faz `async with engine.connect()` nesse engine global.
- `tests/test_golive_boot.py` e `tests/test_seguranca.py` chamam o app com `TestClient` sem `with` (`test_seguranca.py` usa `client = TestClient(app)` no nível do módulo). Cada requisição do `TestClient` roda numa **event loop nova**.
- Uma conexão do pool aberta numa loop é reutilizada ou descartada na seguinte. Quando o pool a fecha, o asyncpg tenta cancelar na loop errada.

Os arquivos de teste que tocam o banco com engine próprio `NullPool` (a maioria, ex.: `tests/test_auth.py`, que também sobrescreve `get_db`) não usam o engine global; por isso não mostram o aviso. Não foi feita varredura completa dos demais arquivos: só os dois da tarefa foram executados nesta rodada.

**Classificação:** a origem é o engine com pool global de `app/` (`app/core/database.py` e `/health` em `app/main.py`). Em produção, com uma única loop do uvicorn, o padrão não causa o aviso. O aviso aparece porque o teste cria várias loops. A regra da tarefa (corrigir só se for mock ou fixture de teste) permite corrigir nos dois arquivos de teste, sem tocar em `app/`.

### Correção aplicada (somente nos dois arquivos de teste)

- `tests/test_golive_boot.py`: fixture `autouse` `_health_sem_pool_entre_loops`, que troca `app.main.engine` por um engine `NullPool` durante cada teste (`monkeypatch.setattr`). O `/health` abre e fecha a conexão dentro da própria requisição.
- `tests/test_seguranca.py`: fixture `autouse` `_banco_sem_pool_entre_loops`, que faz o mesmo para `app.main.engine` e sobrescreve `get_db` (`app.dependency_overrides`, via `monkeypatch.setitem`) por uma sessão de engine `NullPool`. O padrão segue o de `tests/test_auth.py`.

Nenhum código de `app/` foi alterado.

### Resultado depois da correção

```
python -m pytest tests/test_golive_boot.py -q -p no:cacheprovider -W default::RuntimeWarning --tb=short
→ 15 passed in 104.13s (0:01:44), exit=0, sem "never awaited"

python -m pytest tests/test_seguranca.py -q -p no:cacheprovider -W default::RuntimeWarning --tb=short
→ 8 passed in 125.33s (0:02:05), exit=0, sem "never awaited"
```

Os avisos restantes (`StarletteDeprecationWarning` do `httpx`, e `DeprecationWarning` de `asyncio.get_event_loop_policy` vindos do `pytest_asyncio`) não são do escopo desta tarefa.

### Observação sobre `test_golive_boot.py`

O cabeçalho do arquivo diz "Nenhum teste aqui toca o banco". Isso não é exato: o `/health` consulta o banco (`SELECT 1` no engine), e a conexão ocorre de fato porque o `.env` aponta para o banco de teste. Não alterei o texto do cabeçalho. Proposta: trocar a frase por "os testes não dependem do banco; o `/health` consulta o banco de teste pelo engine isolado da fixture".

## Proposta de correção em `app/` (não aplicada)

- **Proposta A (opcional):** no `/health` de `app/main.py`, obter a sessão por `Depends(get_db)` em vez de `engine.connect()` direto. Assim, testes conseguem sobrescrever a dependência com `dependency_overrides`, sem precisar trocar o atributo `engine` do módulo. Não é necessária para corrigir o aviso: a correção aplicada funciona sem ela.
- **Proposta B:** documentar como convenção de teste que qualquer arquivo com `TestClient` sem `with` que toque o banco deve usar engine `NullPool` (padrão já usado em `tests/`). Cabe ao arquivo de convenções de teste, não ao código do app.

## Validações

- `ruff check .` em `04_backend`: `All checks passed!` (ruff do `.venv` do checkout principal).
- `alembic upgrade head` no banco `garra_engenharia_test` (127.0.0.1:5433): `alembic current` → `d3e7a1c5f9b2 (head)`.
- PostgreSQL de `05_infra/docker-compose.yml` no ar: `garra-postgres` em `127.0.0.1:5433`, confirmado por conexão TCP e `docker ps`.
- `pytest` completo da suíte **não** foi rodado nesta tarefa. Foram rodados os dois arquivos pedidos, um por vez, como instruído. O checklist de PR pede `pytest` completo; fica registrado como pendência para o fechamento de lote, conforme o aviso de memória do PC.
- `npm run lint` e `npm run build`: não se aplicam (sem mudança em `03_frontend/`).
- Docker: nenhum container foi criado ou derrubado; nenhuma imagem foi apagada.

## Para o fechamento de lote (não editado aqui)

- Propor a tarefa de correção em `app/` (Proposta A) só se o time quiser; a correção de teste já resolve o aviso.
- Atualizar o cabeçalho de `test_golive_boot.py` (Observação acima) em uma próxima tarefa de teste.
- Os itens "Falhas e propostas" 1 e 2 e a correção 3 da conclusão da suíte continuam no doc de origem; a 3 foi tratada aqui.
