# Coleta do snapshot independente dos dados do banco (R-19)

- **Tarefa:** T159 · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T159`, sem push.
- **Origem:** falha de `test_coleta_contem_rotas_esperadas` registrada em [legenda-ia-fixture-rota.md](legenda-ia-fixture-rota.md). Mesma família de [edificacoes-paginacao-teste.md](edificacoes-paginacao-teste.md).
- **Escopo:** só o teste. Nenhum código de produto e nenhuma asserção alterados.

## Causa

- O teste procura a edificação semeada em `/api/v1/edificacoes?page=1&page_size=100`.
- O coletor (`app/services/snapshot/coletor.py`, `_coletar`) pede só a primeira página dessa chave, como o front.
- A listagem ordena por nome (`edificacao_repository.list_paginated`, `order_by(Edificacao.nome)`; banco com collation `en_US.utf8`).
- O nome semeado começava com `SNAPTESTE - `. Com mais de 100 edificações ordenadas antes (`Ed. …`), ele fica fora da página, o `next(...)` não acha nada e o `StopIteration` vira `RuntimeError`.

### Reprodução controlada (antes da correção)

O banco `garra_engenharia_test` tinha 51 edificações. Um script temporário (fora do repositório) criou mais 101, `Ed. T159 enchimento NNN`, total 152.

```
pytest tests/test_snapshot.py -q -k coleta
  tests\test_snapshot.py:169: edificacao = next(  ->  StopIteration
  RuntimeError: coroutine raised StopIteration
  1 failed, 10 deselected in 433.93s
```

### A falha vista com cerca de 51 edificações não foi explicada

- Com as 51 linhas atuais, o teste **sem a correção passa** (`1 passed` em 274,51 s).
- Nenhuma das 51 ordena depois de `SNAPTESTE - `, e todas cabem na página de 100. A paginação não explica aquela ocorrência.
- Hipótese não comprovada: outra sessão do mesmo lote usando o mesmo banco. A fixture chama `seed_demo.limpar` com o prefixo fixo, que apagaria a edificação de uma execução simultânea. O doc de origem diz que a falha se repetiu com `-k coleta`, e não sei se havia outra sessão ativa nesse momento.
- **Esta correção não protege duas execuções simultâneas de `test_snapshot.py` no mesmo banco.**

## Alteração

`04_backend/tests/test_snapshot.py`: `PREF = Prefixos(base="000SNAPTESTE")` (antes `SNAPTESTE`), com comentário. Os zeros fazem a edificação semeada ordenar antes dos dados acumulados.

- A edificação continua sendo exigida na própria lista `page_size=100`; as asserções das rotas coletadas são as mesmas.
- Nada que o teste não criou é apagado.
- O prefixo segue fixo, então uma execução interrompida é limpa pela seguinte.
- Limite: 100 ou mais edificações com nome ordenado antes de `000SNAPTESTE` trariam a falha de volta. Não há nenhuma no banco atual.
- Resíduos com o prefixo antigo `SNAPTESTE` não seriam mais limpos pela fixture. No banco de teste local há 0.

## Comandos e resultado

Ambiente: PostgreSQL `garra-postgres` em `localhost:5433`, `POSTGRES_DB=garra_engenharia_test`, venv `04_backend/.venv` do checkout principal com o código do worktree. `alembic upgrade head` sem erro. Um pytest por vez. Execuções depois da correção com as **152 edificações** no banco:

```
ruff check . --no-cache                     -> All checks passed!
pytest tests/test_snapshot.py -q  (1)       -> 11 passed in 450.55s
pytest tests/test_snapshot.py -q  (2)       -> 11 passed in 441.76s
```

Os pytest usaram também `-p no:cacheprovider --tb=short -W ignore::DeprecationWarning`. Ao final, as 101 edificações de enchimento foram apagadas (`apagadas 101`, total de volta a 51, 0 com `SNAPTESTE`).

Não rodado: a suíte completa do backend (a tarefa pede só este arquivo, e nenhum outro foi alterado).

**Desvio de ambiente:** o `04_backend/.env` do checkout principal foi exportado inteiro para os processos de teste, inclusive a configuração da DeepSeek. `test_snapshot.py` não aciona a geração de legenda (a coleta só faz GET).

## Limitação do produto (não alterada)

O snapshot **não** omite edificações: `_coletar` percorre todas as páginas (`page_size=10`) e coleta detalhe, dashboard e contratos filtrados de cada uma. A limitação está nos seletores do front, que leem só a primeira página, ao vivo e no modo leitura:

| Tela | Requisição | Mostra no máximo |
|---|---|---|
| `03_frontend/app/contratos/page.tsx:70` (filtro) | `/edificacoes?page=1&page_size=100` | 100 |
| `03_frontend/app/contratos/contrato-form.tsx:83` (cadastro) | idem | 100 |
| `03_frontend/app/dashboard/page.tsx:81` (seletor) | `/edificacoes` (`page_size` padrão 20) | 20 |

Evidência: leitura do código; as telas não foram exercitadas no navegador.

**Correção proposta:** nos três seletores, busca pelo parâmetro `nome` (já aceito pela API) ou leitura de todas as páginas. No segundo caso, ajustar junto as chaves que o coletor grava, para o modo leitura continuar achando as respostas.

## Para o fechamento de lote

- **Decisão proposta:** nenhuma.
- **Riscos/ações:** atualizar R-19; avaliar item para os seletores limitados à primeira página (o do dashboard já corta em 20); registrar que o tempo da coleta cresce com o banco (274 s com 51 edificações, 434 a 450 s com 152) e que um banco de teste descartável por execução resolveria isso e a colisão entre sessões.
