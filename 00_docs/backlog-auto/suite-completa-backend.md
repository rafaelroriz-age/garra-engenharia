# Suíte do backend em fatias (R-11, R-14)

- **Referência:** T136 · R-11, R-14 · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T136`, sem push.
- **Data:** 2026-11-25.
- **Tarefa de medição:** nenhum código ou teste foi alterado.

## Resultado

**A tarefa não está concluída: 60 dos 78 arquivos de teste rodaram (77%). Faltam 18.** O Claude Code encerrou a rodada por falta crítica de memória no PC. Ela não foi reiniciada. A passada em container, para os testes que dependem de WeasyPrint, não chegou a começar.

Nos 60 arquivos executados:

| Passed | Failed | Erro de coleta | Skipped |
|---:|---:|---:|---:|
| 718 | 1 | 1 | 9 |

`ruff check .` em `04_backend` (ruff 0.15.1): **All checks passed!**

Estes totais **não** são o resultado da suíte completa.

## Ambiente

| Item | Valor |
|---|---|
| Interpretador | venv `04_backend/.venv` do checkout principal, com o código do worktree (após `git merge main`) |
| Versões no host | Python 3.14.6, pytest 8.4.2, pytest-asyncio 0.26.0 |
| Exigido por `requirements.txt` | pytest `>=9.1.1`, pytest-asyncio `>=1.4.1,<1.5` |
| Imagem de dev (não usada na rodada) | `garra-t122-backend:latest`: Python 3.12.16, pytest 9.2.0, pytest-asyncio 1.4.1.post1, WeasyPrint 70.0 |
| PostgreSQL | `garra-postgres` (`127.0.0.1:5433`), banco descartável `garra_t136_suite`, `alembic upgrade head` até `d3e7a1c5f9b2` sem erro |
| MinIO | `garra-minio`, bucket descartável `garra-t136-suite` |
| Credenciais | só usuário e senha do PostgreSQL e do MinIO, lidos de `05_infra/.env` para a memória do processo; a chave da DeepSeek não foi carregada |
| Memória física livre | 1.587 MB de 16.069 MB antes de começar; 851 MB logo após a interrupção |

**O venv do host não corresponde ao `requirements.txt`.** Os resultados abaixo valem para as versões do host, não para as da imagem nem, necessariamente, para as do CI.

Limpeza: o bucket (17 objetos) e o banco descartável foram removidos. A lista de bancos ficou igual à anterior e restou só o bucket `relatorios-prediais`. O banco de desenvolvimento não foi usado. Nenhum container foi criado, parado ou removido, e nenhuma imagem foi apagada.

## Comando

Um processo por arquivo, em sequência, a partir de `04_backend`, com o log de cada um fora do repositório:

```
python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short
```

Os logs ficaram na pasta temporária da sessão e não são permanentes.

## Falhas

### 1. `test_fotos_storage_key_unico.py::test_banco_rejeita_storage_key_duplicada`

- **Erro:** `RuntimeError: There is no current event loop in thread 'MainThread'.` (1 failed, 1 passed).
- **Classificação:** teste.
- **Causa provável:** o teste anterior, síncrono, chama `_cleanup_foto` (`tests/test_fotos.py`), que usa `asyncio.run` (importado como `run_async`). Isso remove o event loop de sessão do `pytest-asyncio`, e o teste assíncrono seguinte não o encontra. É o mesmo padrão corrigido na T131 (`validacao-banco-t118-t119.md`, defeito 2).
- **Limite da análise:** inferida da leitura do código e do erro. Não foi confirmada com o teste isolado nem com as versões do `requirements.txt`; a falha pode depender do pytest-asyncio 0.26.
- **Correção proposta:** trocar a limpeza por uma fixture assíncrona com `await`, no loop de sessão. Depois, validar na imagem de dev (pytest-asyncio 1.4.1).

### 2. `test_rfo_contexto.py` (erro de coleta, nenhum teste executado)

- **Erro:** `OSError: cannot load library 'libpango-1.0-0': error 0x7e`.
- **Classificação:** ambiente (WeasyPrint sem Pango no Windows).
- **Correção proposta:** rodar o arquivo em container com a imagem de dev. Como melhoria de teste, importar o WeasyPrint só nos testes que renderizam, com `skip`, como já faz `test_ltip_pipeline.py`.

## Pulados (9, todos por ambiente)

Motivo registrado pelo pytest: WeasyPrint/GTK indisponível. Precisam rodar em container.

| Arquivo | Skipped | Linha |
|---|---:|---:|
| `test_legenda_relatorio_ltip_rfip.py` | 2 | 116 |
| `test_legenda_relatorio_vistorias.py` | 2 | 114 |
| `test_ltip_pipeline.py` | 2 | 289 |
| `test_pipelines_url_fetcher.py` | 2 | 29 |
| `test_rfip_pipeline.py` | 1 | 262 |

## Avisos sem falha

`test_golive_boot.py` passou (15), mas terminou com `RuntimeWarning: coroutine 'Connection._cancel' was never awaited`. Não foi investigado.

## Cobertura por arquivo

| Arquivo (`04_backend/tests/`) | Passed | Failed | Erro | Skipped | Situação |
|---|---:|---:|---:|---:|---|
| `test_assinatura_storage_key.py` | 14 | 0 | 0 | 0 | ok |
| `test_auth.py` | 8 | 0 | 0 | 0 | ok |
| `test_avaliar_legenda_ia.py` | 31 | 0 | 0 | 0 | ok |
| `test_brand_assets.py` | 20 | 0 | 0 | 0 | ok |
| `test_chamadas_ia_resposta_null.py` | 4 | 0 | 0 | 0 | ok |
| `test_config_postgres_ssl.py` | 5 | 0 | 0 | 0 | ok |
| `test_contratos.py` | 6 | 0 | 0 | 0 | ok |
| `test_deepseek_instrucao_json.py` | 7 | 0 | 0 | 0 | ok |
| `test_edificacao_cidade_uf.py` | 37 | 0 | 0 | 0 | ok |
| `test_edificacoes.py` | 7 | 0 | 0 | 0 | ok |
| `test_exportar_dataset_legenda.py` | 7 | 0 | 0 | 0 | ok |
| `test_foto_origem_enum.py` | 14 | 0 | 0 | 0 | ok |
| `test_fotos.py` | 8 | 0 | 0 | 0 | ok |
| `test_fotos_lacunas.py` | 27 | 0 | 0 | 0 | ok |
| `test_fotos_storage_key_unico.py` | 1 | 1 | 0 | 0 | falha 1 |
| `test_gabarito.py` | 6 | 0 | 0 | 0 | ok |
| `test_gabarito_embutido.py` | 4 | 0 | 0 | 0 | ok |
| `test_golive_boot.py` | 15 | 0 | 0 | 0 | ok, com aviso |
| `test_health.py` | 1 | 0 | 0 | 0 | ok |
| `test_imagem_truncada.py` | 2 | 0 | 0 | 0 | ok |
| `test_legenda_ia_aprovacao.py` | 6 | 0 | 0 | 0 | ok |
| `test_legenda_ia_contexto.py` | 12 | 0 | 0 | 0 | ok |
| `test_legenda_ia_deepseek.py` | 45 | 0 | 0 | 0 | ok |
| `test_legenda_ia_endpoints.py` | 14 | 0 | 0 | 0 | ok |
| `test_legenda_ia_limites.py` | 54 | 0 | 0 | 0 | ok |
| `test_legenda_ia_modelo.py` | 24 | 0 | 0 | 0 | ok |
| `test_legenda_ia_recuperacao.py` | 14 | 0 | 0 | 0 | ok |
| `test_legenda_ia_retry_after.py` | 2 | 0 | 0 | 0 | ok |
| `test_legenda_ia_telemetria.py` | 14 | 0 | 0 | 0 | ok |
| `test_legenda_relatorio.py` | 8 | 0 | 0 | 0 | ok |
| `test_legenda_relatorio_ltip_rfip.py` | 9 | 0 | 0 | 2 | ok, com pulados |
| `test_legenda_relatorio_vistorias.py` | 8 | 0 | 0 | 2 | ok, com pulados |
| `test_limpar_chamadas_ia.py` | 9 | 0 | 0 | 0 | ok |
| `test_ltip_docx_fotos.py` | 6 | 0 | 0 | 0 | ok |
| `test_ltip_pipeline.py` | 13 | 0 | 0 | 2 | ok, com pulados |
| `test_ltip_rfip_contexto.py` | 16 | 0 | 0 | 0 | ok |
| `test_ltip_templates.py` | 12 | 0 | 0 | 0 | ok |
| `test_models.py` | 6 | 0 | 0 | 0 | ok |
| `test_ocorrencias_dashboard.py` | 3 | 0 | 0 | 0 | ok |
| `test_ocorrencias_prioridade.py` | 5 | 0 | 0 | 0 | ok |
| `test_ocorrencias_regras.py` | 13 | 0 | 0 | 0 | ok |
| `test_pipelines_url_fetcher.py` | 18 | 0 | 0 | 2 | ok, com pulados |
| `test_portal_cliente.py` | 7 | 0 | 0 | 0 | ok |
| `test_portal_versoes_relatorio.py` | 18 | 0 | 0 | 0 | ok |
| `test_prompt_ia_service.py` | 8 | 0 | 0 | 0 | ok |
| `test_rbac_auxiliar.py` | 10 | 0 | 0 | 0 | ok |
| `test_rbac_portal.py` | 4 | 0 | 0 | 0 | ok |
| `test_relatorio_alerta_ia_rascunho.py` | 3 | 0 | 0 | 0 | ok |
| `test_relatorio_conteudo.py` | 23 | 0 | 0 | 0 | ok |
| `test_relatorio_orfaos.py` | 6 | 0 | 0 | 0 | ok |
| `test_relatorio_unicidade.py` | 4 | 0 | 0 | 0 | ok |
| `test_relatorios_emissao_generica.py` | 20 | 0 | 0 | 0 | ok |
| `test_relatorios_rfo_api.py` | 13 | 0 | 0 | 0 | ok |
| `test_responsaveis.py` | 6 | 0 | 0 | 0 | ok |
| `test_responsaveis_update.py` | 11 | 0 | 0 | 0 | ok |
| `test_rfip_pipeline.py` | 12 | 0 | 0 | 1 | ok, com pulados |
| `test_rfip_templates.py` | 15 | 0 | 0 | 0 | ok |
| `test_rfo_art_execucao.py` | 13 | 0 | 0 | 0 | ok |
| `test_rfo_contexto.py` | 0 | 0 | 1 | 0 | falha 2 |
| `test_rfo_templates.py` | 10 | 0 | 0 | 0 | ok |

## Não rodou (18 arquivos)

Motivo: rodada interrompida por falta de memória. A contagem é de funções `def test_` no código, sem expandir parametrizações. "Cita WeasyPrint" é uma busca por texto: indica que o arquivo pode precisar de container, não que vá falhar.

| Arquivo (`04_backend/tests/`) | Funções | Cita WeasyPrint |
|---|---:|---|
| `test_rfo_validacao_contexto.py` | 8 | não |
| `test_seed_demo.py` | 5 | não |
| `test_seed_prompt_legenda.py` | 12 | não |
| `test_seguranca.py` | 8 | não |
| `test_seguranca_legenda_ia.py` | 11 | não |
| `test_snapshot.py` | 11 | não |
| `test_storage.py` | 9 | não |
| `test_storage_legenda_ia.py` | 5 | não |
| `test_storage_local.py` | 8 | não |
| `test_visitas.py` | 6 | não |
| `test_visitas_lacunas.py` | 21 | não |
| `test_vistoria_cabecalho_raster.py` | 6 | sim |
| `test_vistoria_cautelar_contexto.py` | 10 | sim |
| `test_vistoria_cautelar_pipeline.py` | 9 | sim |
| `test_vistoria_cautelar_templates.py` | 16 | sim |
| `test_vistoria_residencial_contexto.py` | 13 | não |
| `test_vistoria_residencial_pipeline.py` | 9 | sim |
| `test_vistoria_residencial_templates.py` | 21 | sim |

Também não rodaram:

- A passada em container, inclusive `test_rfo_contexto.py` e os 9 testes pulados.
- Frontend: não foi tocado.

## Para concluir

1. Liberar memória antes (há containers de outros projetos e o `garra-frontend` no ar).
2. Criar banco e bucket descartáveis, aplicar `alembic upgrade head` e rodar só os 18 arquivos acima, um por vez.
3. Rodar em container `test_rfo_contexto.py`, os 5 arquivos com testes pulados e os que, dos 18, falharem ou pularem por WeasyPrint. Usar a imagem de dev com o repositório montado somente leitura (há testes que leem `00_docs/`), na rede `garra-net`.
4. O Claude Code pode encerrar comandos em segundo plano quando falta memória. Para uma rodada longa, convém executá-la direto no terminal.

## Para o fechamento de lote

- **T136:** não marcar como concluída; o critério de 100% dos arquivos não foi atendido.
- **R-11:** continua aberto. Há um fato novo: o venv do host está fora do `requirements.txt` (pytest 8.4.2 e pytest-asyncio 0.26.0, com Python 3.14.6). Proposta: recriar o venv a partir do `requirements.txt` com Python 3.12.
- **R-14:** continua aberto; a suíte completa segue sem terminar.
- **Tarefa proposta:** corrigir a falha 1 (`test_fotos.py` / `test_fotos_storage_key_unico.py`).
- **Observação fora do escopo:** `ruff check .` executado por engano na raiz do repositório apontou 18 erros em `backlog-auto/` e `00_docs/cliente/`, fora de `04_backend`. Nada foi alterado.
