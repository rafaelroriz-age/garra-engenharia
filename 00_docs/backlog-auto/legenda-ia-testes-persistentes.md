# Falhas persistentes dos testes de legenda IA (BL-34, R-26)

Data: 2026-11-25.

## Situação

**Causa confirmada e correção aplicada, mas a correção NÃO foi validada por `pytest`.** A rodada
posterior à mudança foi interrompida pelo Claude Code por falta de memória no PC, antes do primeiro
resultado, e não foi reiniciada. A tarefa não deve ser dada como pronta antes de rodar os comandos de
[Falta validar](#falta-validar).

## Causa: contaminação entre execuções

No modo texto, a chave do cache local (`chamadas_ia.chave_cache`) é calculada de hash do conteúdo do
prompt, modelo e contexto textual. Ela não inclui foto, usuário nem nome do prompt. Os testes usavam
sempre o mesmo conteúdo de prompt e o mesmo contexto, então a chave se repetia entre execuções. Uma
linha de sucesso antiga (TTL de 720 h) era reaproveitada e o cliente de IA do teste não era chamado.

| Teste | Efeito do acerto de cache |
|---|---|
| `test_gerar_escreve_apenas_campos_de_sugestao` | 200 com `fake_ia.chamadas == 0` |
| `test_erro_do_provedor_nao_vaza_detalhe_nem_grava_sugestao` | 200 em vez de 500: o `_ClienteQuebrado` nunca era chamado |

Em `garra_engenharia_test` (só leitura) há uma linha de sucesso para cada uma das duas chaves
(`9ee05ac9…`, de 2026-11-24 22:20, e `f9f8ed72…`, de 22:28) e 51 prompts `teste-bl34-*` que sobraram.
**Hipótese não verificada** para a origem das sobras: execuções interrompidas antes do teardown.

## Reprodução

Banco novo e descartável `garra_t126_legenda` no PostgreSQL de `05_infra` (localhost:5433), com
`alembic upgrade head`; MinIO de dev já no ar. Python do venv `04_backend/.venv` do checkout principal;
só `POSTGRES_*`, `MINIO_*` e `JWT_*` vieram do `.env`.

| Cenário (código **antes** da correção) | Resultado |
|---|---|
| Teste de endpoints isolado, 2 vezes | 1 passed, 1 passed |
| Teste de segurança isolado, 2 vezes | 1 passed, 1 passed |
| `pytest tests/test_legenda_ia_endpoints.py tests/test_seguranca_legenda_ia.py` | 28 passed, 3 xfailed (22 min 24 s) |
| Linhas em `chamadas_ia`, `prompts_ia` e `fotos` depois dessas rodadas | 0, 0, 0 |
| Os 2 testes após copiar para o banco descartável só as 2 linhas antigas | **2 failed**: `assert 0 == 1` e `assert 200 == 500` |

## Correção

Só em `04_backend/tests/test_legenda_ia_endpoints.py`:

- a fixture `prompt_ativo` acrescenta o nome único do prompt ao conteúdo, o que torna a chave de cache
  única por teste;
- a asserção de `prompt_conteudo_hash` passa a calcular o hash de `prompt_ativo.conteudo` (continua
  sendo igualdade exata).

O cache continua ligado nos testes. Não há skip nem xfail novo, e nada mudou em `app/`, no CI ou no
MinIO. Não foi criado teste novo, porque só a fixture mudou.

## Segurança

Nenhum defeito de produto encontrado nas duas falhas.

- **Vazamento de erro do provedor:** o teste passou no banco limpo (500, sem `sk-SEGREDO` nem
  `api key` no corpo, sem sugestão gravada).
- **Cache entre fotos e usuários:** por leitura de código (`foto_service.gerar_legenda_ia`,
  `legenda_ia/contexto.py`), duas fotos com prompt, modelo e contexto textual idênticos recebem a mesma
  sugestão. A sugestão deriva só dessas entradas; no modo imagem a chave inclui a `storage_key`, e com
  RAG inclui os ids dos exemplos e referências. Tratado como comportamento de projeto (R-10), não como
  achado. Consequência a conhecer: dentro do TTL, regerar sem mudar a entrada devolve a mesma sugestão.

## Testes do projeto

| Comando (04_backend) | Resultado |
|---|---|
| `ruff check .` (depois da correção) | `All checks passed!` |
| `pytest` (depois da correção) | **não concluído**: interrompido por falta de memória |
| `pytest` completo | não rodou |

## Falta validar

O banco `garra_t126_legenda` foi mantido, com as 2 linhas antigas plantadas. A partir de `04_backend`,
com o PostgreSQL e o MinIO de `05_infra` no ar:

```powershell
$env:POSTGRES_DB='garra_t126_legenda'; $env:POSTGRES_HOST='127.0.0.1'; $env:MINIO_HOST='127.0.0.1'
pytest tests/test_legenda_ia_endpoints.py tests/test_seguranca_legenda_ia.py
pytest tests/test_legenda_ia_aprovacao.py   # reaproveita a fixture alterada
```

Esperado (não observado): 28 passed e 3 xfailed no primeiro comando. Com `localhost` no lugar de
`127.0.0.1`, cada teste levou cerca de 1 minuto neste PC; com `127.0.0.1`, os 2 testes levaram 30 s.

Nenhum container foi criado. Depois de validar, o banco `garra_t126_legenda` pode ser removido.

## Para o fechamento de lote

- R-26: as duas falhas de legenda IA têm causa identificada (cache de execuções anteriores em banco
  compartilhado); manter aberto até a validação acima.
- Proposta: rodar a suíte em banco descartável, ou limpar as sobras de `garra_engenharia_test` por ação
  humana. Com esta correção, as sobras antigas deixam de casar com a chave dos testes que usam
  `prompt_ativo`.
