# Suíte completa do backend: conclusão do lote Q (R-19)

- **Tarefa:** T166 · R-19 · status 0.12(z) e 0.12(aa) · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T166`, sem push.
- **Data:** 2026-11-26.
- **Código medido:** commit `84c8e10` (`main` integrada por fast-forward a partir de `55c2c88`). Desde a rodada anterior (`688f0fc`, [suite-completa-pre-envio.md](suite-completa-pre-envio.md)) entraram 3 arquivos de teste: `test_conftest_provedor_fake.py`, `test_origem_front_unica.py` e `test_rodar_suite.py`. Agora são **86** arquivos `tests/test_*.py`.
- **Escopo:** só medição. Nenhum código ou teste do repositório foi alterado.

## Resultado

**A rodada ficou de novo incompleta e a suíte não pode ser declarada verde.** O Claude Code encerrou o runner por memória crítica no 12.º arquivo da segunda passada. Os passos (4) container e (5) `test_ltip_docx_fotos.py` isolado não rodaram.

- **Host, 49 de 86 arquivos:** **575 passed, 0 failed, 8 skipped, 1 xfailed**, 0 erros de coleta, 0 tempo esgotado.
- **Os 38 arquivos que não rodaram na rodada anterior rodaram todos**, inclusive `test_snapshot.py`: 462 passed, 0 failed, 8 skipped, 1 xfailed.
- **Segunda passada (os 47 arquivos que já tinham rodado em `688f0fc`, mais os 3 novos):** 11 rodaram, todos `ok` (113 passed). `test_edificacao_cidade_uf.py` foi interrompido no meio e conta como **não executado**. Outros 35 não rodaram.
- **`test_ltip_docx_fotos.py` isolado (passo 5):** **não rodou**. A falha de 9714 s continua **não confirmada**.
- **Container WeasyPrint (passo 4):** **não rodou**. A imagem `garra-t122-backend:latest` existe (criada em 2026-11-25 12:52, 465 MB). Não conferi o código montado, porque o container não chegou a subir.
- **`ruff check . --no-cache`** em `04_backend` (ruff 0.15.1): **All checks passed!**
- **Frontend:** não foi tocado. `npm run lint` e `npm run build` não se aplicam.

### Skips e xfail (todos esperados)

| Arquivo | Qtd. | Motivo (do log do pytest) |
|---|---:|---|
| `test_pipelines_url_fetcher.py` | 2 | WeasyPrint indisponível no Windows (`OSError`) |
| `test_rfip_pipeline.py` | 1 | idem |
| `test_vistoria_cautelar_pipeline.py` | 1 | idem |
| `test_vistoria_cautelar_templates.py` | 1 | idem |
| `test_vistoria_residencial_pipeline.py` | 1 | idem |
| `test_vistoria_residencial_templates.py` | 1 | idem (`cannot load library 'libpango-1.0-0'`) |
| `test_rbac_auxiliar.py` | 1 | gabarito de sistemas prediais não semeado no banco descartável (`app.scripts.seed_gabarito`), como no CI |
| `test_visitas_lacunas.py` | 1 xfail | `test_lacuna_15_auxiliar_nao_edita_visita_de_outro_autor`: pendente de decisão do dono (DEC-27, L15) |

O runner conta o xfail como skipped. Por isso a tabela por arquivo mostra 9 skipped.

## Por que a rodada parou

A falta de memória vem de fora da suíte. O PC tem 16 GB. A memória **disponível** (Windows `AvailableMBytes` / `GlobalMemoryStatusEx`, que inclui o cache em espera) oscilou assim:

| Hora | Memória | Evento |
|---|---|---|
| antes de 14:13 | 791 MB livres | antes de subir o PostgreSQL descartável |
| 14:13 | 614 MB livres | início da rodada 1 (38 arquivos), piso `--min-memoria-mb 400` |
| ~14:22 | **120 MB disponíveis** | o runner parou sozinho depois de `test_responsaveis.py` (14 arquivos `ok`, 24 `não rodado`) |
| 14:23 | 303 MB livres | maiores consumidores: Gemini 844 MB, VS Code (6 processos, ~1,97 GB), `vmmemWSL` 535 MB, Memory Compression 317 MB, dois `claude` 291 + 227 MB, `com.docker.backend` 274 MB, `MsMpEng` 257 MB |
| ~14:24 | 1173 MB disponíveis | retomada arquivo a arquivo, com espera por memória ≥ 400 MB antes de cada um |
| 14:24–14:37 | ≥ 400 MB | os 24 arquivos restantes rodaram sem pausa |
| 14:37–14:39 | — | segunda passada: 11 arquivos `ok` |
| ~14:39 | crítica | **o Claude Code encerrou o comando em segundo plano por memória crítica do sistema**, durante `test_edificacao_cidade_uf.py` |
| 14:40 / 14:41 | 689 / 497 MB disponíveis | depois do encerramento |

- O aviso do Claude Code diz que a memória pode continuar curta e pede que o comando não seja reiniciado sem ordem do dono. **Não reiniciei** a segunda passada. Também não rodei a passada em container nem o teste de 239 fotos, que são os passos que mais usam memória (`vmmemWSL` e as 239 fotos descomprimidas).
- **Órfãos:** depois do encerramento, nenhum `python.exe` com `pytest` ou `rodar_suite` na linha de comando (`Get-CimInstance Win32_Process`).
- **Limite de tempo:** nenhum arquivo chegou perto dos 600 s. O mais lento foi `test_visitas_lacunas.py`, com 115,8 s. O `taskkill /T` do runner não foi acionado.

## Falhas e pendências

### 1. `test_ltip_docx_fotos.py::test_desempenho_com_239_fotos_sinteticas` (R-19, item 0.12(z))

- **Situação:** **não repetido.** Sem `total`, `montagem_fotos` nem `render_e_salvar` novos.
- **Causa provável:** continua a de [suite-completa-pre-envio.md](suite-completa-pre-envio.md): ambiente. `git log 688f0fc..84c8e10 -- app/services/report_generator tests/test_ltip_docx_fotos.py requirements.txt` não retorna nada, ou seja, o gerador e o teste não mudaram desde que o arquivo rodou em 32 s na T151 (`5148b12`). Os 9714 s da rodada anterior foram medidos com 312–370 MB livres. Esta tarefa viu a memória disponível cair a 120 MB de novo. Não há medição nova que confirme ou descarte a causa.
- **Correção proposta:** nenhuma no código. Repetir isolado, com memória livre, pelo runner (o limite de tempo funciona no Windows):

  ```powershell
  .venv\Scripts\python.exe -m app.scripts.rodar_suite test_ltip_docx_fotos.py --limite 300 --min-memoria-mb 1500 --env-file <arquivo .env vazio> --relatorio <tmp>\ltip.md
  ```

  A linha de métrica (`239 fotos 1200px: total=… montagem_fotos=… render_e_salvar=…`) sai no log em `<tmp>\ltip.md_logs\`. Se passar perto de 32 s, a causa é ambiente. Se passar de 30 s com memória folgada, abrir tarefa de desempenho em `montagem_fotos`.

### 2. A passada inteira não cabe na memória deste PC com os aplicativos abertos (R-26, item 0.12(aa))

- **Causa provável:** os aplicativos do usuário ocupam a memória (Gemini, VS Code, WSL/Docker, outras sessões do Claude Code). A suíte roda um processo por arquivo e não acumula memória: cada arquivo terminou e liberou o processo.
- **Correções propostas:**
  - (a) Rodar a suíte com o Gemini e o VS Code fechados, ou fora deste PC (CI ou outra máquina).
  - (b) Runner `rodar_suite`: hoje `--min-memoria-mb` **para** a rodada e marca o resto como `não rodado`. Propor uma opção para **esperar** a memória voltar (com espera máxima) e uma opção para **retomar** a partir de um relatório anterior, pulando os arquivos `ok`. Nesta tarefa isso foi feito por um script descartável fora do repositório (`retomar.ps1`, na pasta temporária da sessão).
  - (c) Decisão do dono: o Claude Code tem a variável `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1`, que desliga o encerramento por memória. Ela precisa ser definida no ambiente que inicia o Claude Code. **Não recomendo** usá-la com 120 MB disponíveis: o encerramento protegeu o sistema.

### 3. Sem falhas de teste

Nenhum dos 49 arquivos executados falhou. Não há correção de código a propor por esta rodada.

## Ambiente

| Item | Valor |
|---|---|
| Interpretador | venv `04_backend/.venv` do checkout principal, com o código do worktree: Python 3.14.6, pytest 8.4.2 (fora do `requirements.txt`; R-11). `pytest-timeout` não está instalado; o limite vem do runner |
| Runner | `python -m app.scripts.rodar_suite` (T164), `--limite 600 --min-memoria-mb 400`, `--env-file` apontando para um arquivo vazio na pasta temporária. As variáveis vieram do ambiente do processo |
| PostgreSQL | **descartável**: `garra-t166-pg`, `postgres:16-alpine` (a imagem de `05_infra/docker-compose.yml`), PostgreSQL 16.14, `--tmpfs /var/lib/postgresql/data`, `--rm`, porta `127.0.0.1:5434`. O `garra-postgres` (5433) e o banco `garra_engenharia_test` dele não foram usados |
| Banco | `garra_engenharia_test` dentro do container descartável, com 0 tabelas em `public` antes da migração |
| Migrations | `alembic upgrade head` sem erro, `d3e7a1c5f9b2 (head)`; 23 tabelas no fim |
| MinIO | o `garra-minio` local, com o bucket próprio `garra-t166-suite`, criado pelos testes e removido no fim (1 objeto). O `relatorios-prediais` não foi tocado |
| Variáveis | `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5434`, `POSTGRES_DB=garra_engenharia_test`, `MINIO_HOST=127.0.0.1`, `MINIO_API_PORT=9000`, `MINIO_BUCKET_NAME=garra-t166-suite`, `LEGENDA_IA_PROVEDOR=fake`, `ENVIRONMENT=test`, `DEEPSEEK_API_KEY` removida. `POSTGRES_USER`, `POSTGRES_PASSWORD`, `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD` e `JWT_SECRET_KEY` foram lidos de `05_infra/.env` sem impressão. O `.env` não foi exportado inteiro. `get_settings()` confirmou porta 5434, banco `garra_engenharia_test`, bucket `garra-t166-suite`, provedor `fake` e chave da DeepSeek vazia |

- **Limpeza:** `docker stop garra-t166-pg`, removido pelo `--rm` (não aparece em `docker ps -a`). O container de WeasyPrint não chegou a ser criado. Nenhum volume foi criado (o banco usou tmpfs). Nenhum outro container foi parado. Nenhuma imagem, volume ou rede foi apagada, e nenhum prune foi rodado.
- **Logs e relatórios do runner:** em `$CLAUDE_JOB_DIR/tmp` (`rodada1.md`, `r2/`, `r3/`), fora do repositório e não permanentes.

## Comandos

A partir de `04_backend`, com as variáveis acima:

```
alembic upgrade head
python -m app.scripts.rodar_suite <38 arquivos> --limite 600 --min-memoria-mb 400 --env-file <vazio.env> --relatorio <tmp>/rodada1.md
# retomada: um rodar_suite por arquivo, esperando memória disponível >= 400 MB antes de cada um (espera máxima 1800 s)
python -m app.scripts.rodar_suite <arquivo> --limite 600 --min-memoria-mb 400 --env-file <vazio.env> --relatorio <tmp>/r2/<arquivo>.md
ruff check . --no-cache
```

Passo (4), preparado e não executado: um `docker run --rm --pull never --network garra-net -e <variáveis> -v <worktree>:/repo:ro -w /repo/04_backend --entrypoint timeout garra-t122-backend:latest -s KILL 600 python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short` por arquivo, com `POSTGRES_HOST=garra-t166-pg` (ligado à `garra-net`) e `MINIO_HOST=minio`.

## Para concluir a medição (pendente)

Com o Gemini e o VS Code fechados, ou em outra máquina:

1. Subir de novo o PostgreSQL descartável e migrar, como na tabela "Ambiente".
2. Rodar pelo runner os 36 arquivos que não rodaram sobre `84c8e10` (lista na tabela abaixo, "não executado").
3. Repetir isolado `test_ltip_docx_fotos.py` (falha 1).
4. Rodar no container, um de cada vez, os 10 arquivos de WeasyPrint: `test_legenda_relatorio_ltip_rfip.py`, `test_legenda_relatorio_vistorias.py`, `test_ltip_pipeline.py`, `test_pipelines_url_fetcher.py`, `test_rfip_pipeline.py`, `test_rfo_contexto.py`, `test_vistoria_cautelar_pipeline.py`, `test_vistoria_cautelar_templates.py`, `test_vistoria_residencial_pipeline.py` e `test_vistoria_residencial_templates.py`. Antes, confirmar dentro do container que `app.__file__` aponta para `/repo/04_backend/app`.

## Para o fechamento de lote

- **R-19:** continua sem rodada completa sobre o código integrado. Somando esta rodada (`84c8e10`) e a anterior (`688f0fc`), todos os 83 arquivos antigos rodaram no host ao menos uma vez, e só `test_ltip_docx_fotos.py` falhou. Entre os 3 arquivos novos, só `test_conftest_provedor_fake.py` rodou aqui. A soma não substitui uma rodada única: o código mudou entre as duas. Não marcar 0.12(z) nem 0.12(aa) como concluídos.
- **R-26 / memória do PC:** a memória disponível chegou a 120 MB sem a suíte acumular nada. A rodada completa depende de fechar aplicativos ou de usar outra máquina ou o CI.
- **R-11:** o venv do host segue divergente do `requirements.txt` (pytest 8.4.2).
- **Tarefas propostas:**
  - (a) Concluir a medição, seguindo "Para concluir a medição".
  - (b) Runner: opção de esperar a memória e opção de retomar a partir de um relatório (correção 2b).
- **Decisão proposta:** nenhuma.

## Cobertura por arquivo

"Host (s)" é a duração medida pelo runner. "Passada": `1` = rodada 1, `R` = retomada, `2` = segunda passada. O container não rodou.

| Ambiente | Arquivos | Passed | Failed | Erros | Skipped | Xfailed |
|---|---:|---:|---:|---:|---:|---:|
| Host (venv, Windows) | 49 de 86 | 575 | 0 | 0 | 8 | 1 |
| Container (imagem de dev) | 0 | — | — | — | — | — |

| Arquivo (`04_backend/tests/`) | Passada | P | F | S | Host (s) |
|---|---|---:|---:|---:|---:|
| `test_assinatura_storage_key.py` | 2 | 14 | 0 | 0 | 29,4 |
| `test_auth.py` | 2 | 8 | 0 | 0 | 23,4 |
| `test_avaliar_legenda_ia.py` | 2 | 31 | 0 | 0 | 10,9 |
| `test_brand_assets.py` | 2 | 20 | 0 | 0 | 4,0 |
| `test_chamadas_ia_resposta_null.py` | 2 | 4 | 0 | 0 | 6,1 |
| `test_config_postgres_ssl.py` | 2 | 5 | 0 | 0 | 5,9 |
| `test_conftest_provedor_fake.py` (novo) | 2 | 2 | 0 | 0 | 6,6 |
| `test_contratos.py` | 2 | 6 | 0 | 0 | 27,2 |
| `test_cors_render.py` | 2 | 2 | 0 | 0 | 2,8 |
| `test_deepseek_instrucao_json.py` | 2 | 7 | 0 | 0 | 4,5 |
| `test_docx_fotos_reduzidas.py` | 2 | 14 | 0 | 0 | 11,5 |
| `test_edificacao_cidade_uf.py` | 2 | interrompido: não executado | | | |
| `test_edificacoes.py` | — | não executado | | | |
| `test_exportar_dataset_legenda.py` | — | não executado | | | |
| `test_foto_aprovacao_concorrencia.py` | — | não executado | | | |
| `test_foto_origem_enum.py` | — | não executado | | | |
| `test_fotos.py` | — | não executado | | | |
| `test_fotos_lacunas.py` | — | não executado | | | |
| `test_fotos_storage_key_unico.py` | — | não executado | | | |
| `test_gabarito.py` | — | não executado | | | |
| `test_gabarito_embutido.py` | — | não executado | | | |
| `test_golive_boot.py` | — | não executado | | | |
| `test_health.py` | — | não executado | | | |
| `test_imagem_truncada.py` | — | não executado | | | |
| `test_legenda_ia_aprovacao.py` | — | não executado | | | |
| `test_legenda_ia_aprovacao_concorrente.py` | — | não executado | | | |
| `test_legenda_ia_contexto.py` | — | não executado | | | |
| `test_legenda_ia_corridas.py` | — | não executado | | | |
| `test_legenda_ia_deepseek.py` | — | não executado | | | |
| `test_legenda_ia_endpoints.py` | — | não executado | | | |
| `test_legenda_ia_limites.py` | — | não executado | | | |
| `test_legenda_ia_modelo.py` | — | não executado | | | |
| `test_legenda_ia_recuperacao.py` | — | não executado | | | |
| `test_legenda_ia_retry_after.py` | — | não executado | | | |
| `test_legenda_ia_telemetria.py` | — | não executado | | | |
| `test_legenda_relatorio.py` | — | não executado | | | |
| `test_legenda_relatorio_ltip_rfip.py` | — | não executado | | | |
| `test_legenda_relatorio_vistorias.py` | — | não executado | | | |
| `test_limpar_chamadas_ia.py` | — | não executado | | | |
| `test_ltip_docx_fotos.py` | — | não executado (passo 5) | | | |
| `test_ltip_pipeline.py` | — | não executado | | | |
| `test_ltip_rfip_contexto.py` | — | não executado | | | |
| `test_ltip_templates.py` | — | não executado | | | |
| `test_models.py` | — | não executado | | | |
| `test_ocorrencias_dashboard.py` | — | não executado | | | |
| `test_ocorrencias_prioridade.py` | — | não executado | | | |
| `test_ocorrencias_regras.py` | 1 | 13 | 0 | 0 | 55,6 |
| `test_origem_front_unica.py` (novo) | — | não executado | | | |
| `test_pipelines_url_fetcher.py` | 1 | 18 | 0 | 2 | 11,2 |
| `test_portal_cliente.py` | 1 | 7 | 0 | 0 | 39,0 |
| `test_portal_versoes_relatorio.py` | 1 | 18 | 0 | 0 | 59,5 |
| `test_prompt_ia_service.py` | 1 | 8 | 0 | 0 | 11,0 |
| `test_rbac_auxiliar.py` | 1 | 9 | 0 | 1 | 33,0 |
| `test_rbac_portal.py` | 1 | 4 | 0 | 0 | 56,6 |
| `test_relatorio_alerta_ia_rascunho.py` | 1 | 3 | 0 | 0 | 29,5 |
| `test_relatorio_conteudo.py` | 1 | 23 | 0 | 0 | 69,5 |
| `test_relatorio_orfaos.py` | 1 | 6 | 0 | 0 | 29,4 |
| `test_relatorio_unicidade.py` | 1 | 4 | 0 | 0 | 28,9 |
| `test_relatorios_emissao_generica.py` | 1 | 20 | 0 | 0 | 71,0 |
| `test_relatorios_rfo_api.py` | 1 | 13 | 0 | 0 | 46,9 |
| `test_responsaveis.py` | 1 | 6 | 0 | 0 | 21,6 |
| `test_responsaveis_update.py` | R | 11 | 0 | 0 | 56,8 |
| `test_rfip_pipeline.py` | R | 12 | 0 | 1 | 13,0 |
| `test_rfip_templates.py` | R | 15 | 0 | 0 | 20,9 |
| `test_rfo_art_execucao.py` | R | 13 | 0 | 0 | 5,8 |
| `test_rfo_contexto.py` | R | 7 | 0 | 0 | 13,4 |
| `test_rfo_templates.py` | R | 10 | 0 | 0 | 6,9 |
| `test_rfo_validacao_contexto.py` | R | 20 | 0 | 0 | 23,6 |
| `test_rodar_suite.py` (novo) | — | não executado | | | |
| `test_seed_demo.py` | R | 5 | 0 | 0 | 41,1 |
| `test_seed_prompt_legenda.py` | R | 19 | 0 | 0 | 9,9 |
| `test_seguranca.py` | R | 8 | 0 | 0 | 13,0 |
| `test_seguranca_legenda_ia.py` | R | 19 | 0 | 0 | 115,2 |
| `test_snapshot.py` | R | 12 | 0 | 0 | 65,7 |
| `test_storage.py` | R | 9 | 0 | 0 | 19,1 |
| `test_storage_legenda_ia.py` | R | 5 | 0 | 0 | 11,6 |
| `test_storage_local.py` | R | 13 | 0 | 0 | 57,9 |
| `test_visitas.py` | R | 6 | 0 | 0 | 35,8 |
| `test_visitas_lacunas.py` | R | 28 | 0 | 1 (xfail) | 115,8 |
| `test_vistoria_cabecalho_raster.py` | R | 17 | 0 | 0 | 10,1 |
| `test_vistoria_cautelar_contexto.py` | R | 13 | 0 | 0 | 31,3 |
| `test_vistoria_cautelar_pipeline.py` | R | 8 | 0 | 1 | 9,4 |
| `test_vistoria_cautelar_templates.py` | R | 15 | 0 | 1 | 14,5 |
| `test_vistoria_residencial_contexto.py` | R | 17 | 0 | 0 | 33,9 |
| `test_vistoria_residencial_pipeline.py` | R | 8 | 0 | 1 | 6,0 |
| `test_vistoria_residencial_templates.py` | R | 20 | 0 | 1 | 26,4 |
