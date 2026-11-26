# Suíte completa do backend antes do envio (R-19)

- **Tarefa:** T161 · R-19, R-26 · status 0.10(n) · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T161`, sem push.
- **Data:** 2026-11-26.
- **Código medido:** commit `688f0fc` (`main` integrada por fast-forward a partir de `55c2c88`).
- **Escopo:** só medição. Nenhum código ou teste do repositório foi alterado.
- **Modelo de procedimento:** [suite-completa-pos-lote-n.md](suite-completa-pos-lote-n.md) (T151).

## Resultado

**A rodada ficou incompleta e a suíte não pode ser declarada verde.** Dos 83 arquivos `tests/test_*.py`, 45 rodaram no host e 38 não rodaram. Os testes de WeasyPrint não rodaram em container.

- **Host, 45 arquivos:** 543 passed, 1 failed, 6 skipped, 0 xfailed, 0 erros de coleta.
- **Não executados (38):** de `test_ocorrencias_regras.py` em diante, na ordem alfabética. Entre eles estão `test_snapshot.py` e os 7 arquivos que só rodam inteiros em container.
- **Container (WeasyPrint):** não rodou. A imagem servia; o motivo foi a memória (ver abaixo).
- **`ruff check .`** em `04_backend` (ruff 0.15.1, `--no-cache`): **All checks passed!**

### Por que a rodada parou

O PC ficou com 312 a 370 MB de memória física livre durante toda a tarefa, de 16 GB. Esse nível já estava assim **antes** de a rodada começar (317 MB medidos às 10:29). Às 13:31 o Claude Code encerrou o runner por memória crítica e pediu que ele não fosse reiniciado sem ordem do dono.

- O processo `bash` do runner sobreviveu ao encerramento e rodou mais 4 arquivos: `test_ltip_templates.py`, `test_models.py`, `test_ocorrencias_dashboard.py` e `test_ocorrencias_prioridade.py`. Os 4 terminaram e estão na tabela.
- Em seguida parei o runner e os pytest que ele tinha aberto. O log parcial de `test_ocorrencias_regras.py` foi descartado; o arquivo conta como **não executado**.
- Não reiniciei a rodada, não repeti a falha isolada e não rodei a passada em container.

## Falhas

### 1. `test_ltip_docx_fotos.py::test_desempenho_com_239_fotos_sinteticas`

- **Sintoma:** `assert total < 30`, com `total = 9714.06`. A linha de métrica do teste diz: `239 fotos 1200px: total=9714.06s montagem_fotos=9672.69s render_e_salvar=41.31s docx=17.8MB fotos_originais=42.9MB`. O arquivo levou 2h42 (10:46 → 13:29); os outros 5 testes do arquivo passaram.
- **Causa provável: ambiente, não código.** Nada em `04_backend/app/services/report_generator/`, em `tests/test_ltip_docx_fotos.py` nem em `requirements.txt` mudou desde `5148b12`. Naquele commit, a T151 rodou este arquivo em 32 s, sem falha (`git log 5148b12..688f0fc` sobre esses caminhos não mostra nada). O tempo concentra-se na montagem das fotos, que descomprime 239 JPEG de 1200 px em memória, durante o período em que o sistema estava com memória crítica.
- **Não confirmado:** a repetição isolada não rodou, porque a memória continuava crítica. Até ela rodar, a falha fica como **instável por ambiente (suspeita)**, não como regressão descartada.
- **Correção proposta:** nenhuma no código por ora. Repetir isolado com memória livre:

  ```
  python -m pytest tests/test_ltip_docx_fotos.py -q -p no:cacheprovider -rfEsxX --tb=short
  ```

  Se passar perto dos 32 s, confirma-se a falha por ambiente. Uma proposta opcional é marcar o teste de desempenho para rodar fora da suíte padrão, só se a falha voltar com memória normal.

### 2. O limite de tempo por arquivo não funcionou no Windows

O runner chamava `timeout 900` (coreutils do Git Bash), mas o arquivo acima rodou 9754 s sem ser interrompido. No Windows, o `python.exe` do venv é um lançador que abre o `python.exe` base do Anaconda como processo filho. O sinal do `timeout` do MSYS não chega a esse processo filho.

- **Consequência:** um arquivo travado prende a rodada inteira.
- **Proposta para a próxima rodada:** usar o limite do próprio pytest (`pytest-timeout`), ou um runner em PowerShell que encerre a árvore com `Stop-Process`. Não usar o `timeout` do MSYS.

## Arquivos que pediram atenção

- **`test_legenda_ia_deepseek.py`:** **46 passed** em 13 s, com `LEGENDA_IA_PROVEDOR=fake` e sem `DEEPSEEK_API_KEY`. O worktree não tem `.env`, e do `05_infra/.env` só foram carregadas as variáveis `POSTGRES_*`, `MINIO_*` e `JWT_SECRET_KEY`. Na T151 eram 45 testes; hoje são 46.
- **`test_snapshot.py`:** **não executado.** É o mais lento da suíte, com 102 s na T151.
- **`test_legenda_ia_limites.py` e `test_legenda_ia_retry_after.py`**, que falhavam na T151: agora 54 passed e 2 passed.
- **`test_edificacoes.py`**, que falhava na T151 por dados antigos no banco: 7 passed no banco descartável.

## Ambiente

| Item | Valor |
|---|---|
| Interpretador | venv `04_backend/.venv` do checkout principal, com o código do worktree: Python 3.14.6, pytest 8.4.2, pytest-asyncio 0.26.0 (fora do `requirements.txt`, que pede pytest ≥ 9.1.1 e pytest-asyncio ≥ 1.4.1; R-11) |
| PostgreSQL | **descartável**: `garra-t161-pg`, `postgres:16-alpine` (a imagem do `05_infra/docker-compose.yml`), PostgreSQL 16.14, mesmo usuário e senha de dev, `--tmpfs /var/lib/postgresql/data`, `--rm`, rede `garra-net`, porta `127.0.0.1:5434` |
| Banco | `garra_engenharia_test` dentro do container descartável. Confirmado vazio antes da migração (0 tabelas em `public`) |
| Migrations | `alembic upgrade head` sem erro, `d3e7a1c5f9b2 (head)`; 23 tabelas no fim |
| Semeadura | nenhuma: o job `backend` de `.github/workflows/ci.yml` só roda `alembic upgrade head` antes do `pytest` |
| MinIO | o `garra-minio` local, já no ar, com o bucket próprio `garra-t161-suite`, criado e removido nesta tarefa (16 objetos). `relatorios-prediais` tinha 1395 objetos antes e depois. Nada do MinIO do CI foi tocado |
| Variáveis | `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5434`, `POSTGRES_DB=garra_engenharia_test`, `MINIO_HOST=127.0.0.1`, `MINIO_BUCKET_NAME=garra-t161-suite`, `LEGENDA_IA_PROVEDOR=fake`, `ENVIRONMENT=test`. Usuário e senha do PostgreSQL e do MinIO e `JWT_SECRET_KEY` foram lidos de `05_infra/.env` sem impressão. Nomes conferidos em `04_backend/app/core/config.py` e confirmados por `get_settings()` antes da rodada |
| Container WeasyPrint | `garra-t122-backend:latest` (de 2026-11-25) serve: pillow 13.0.0, WeasyPrint 70.0, pytest 9.2.0. **Não foi executado** por causa da memória |

- **Limpeza:** `docker stop garra-t161-pg`, removido pelo `--rm` (não aparece em `docker ps -a`). Nenhum outro container foi parado. Nenhuma imagem, volume ou rede foi apagada, e nenhum prune foi rodado.
- **Logs:** em `$CLAUDE_JOB_DIR/tmp/logs`, fora do repositório. Não são permanentes.

## Comandos

A partir de `04_backend`, com as variáveis acima:

```
alembic upgrade head
python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short   # um processo por arquivo, em sequência
ruff check . --no-cache
```

Frontend não foi tocado: `npm run lint` e `npm run build` não se aplicam.

## Para concluir a medição (pendente)

Com memória livre, de preferência com navegadores e IDEs fechados:

1. Subir de novo o PostgreSQL descartável e migrar, como na tabela "Ambiente".
2. Rodar os 38 arquivos não executados, com limite de tempo que funcione no Windows (falha 2).
3. Repetir isolado `test_ltip_docx_fotos.py` (falha 1).
4. Rodar no container os 10 arquivos de WeasyPrint, como na T151. Já rodaram no host, com skip: `test_legenda_relatorio_ltip_rfip.py`, `test_legenda_relatorio_vistorias.py` e `test_ltip_pipeline.py`. Não rodaram: `test_pipelines_url_fetcher.py`, `test_rfip_pipeline.py`, `test_rfo_contexto.py`, `test_vistoria_cautelar_pipeline.py`, `test_vistoria_cautelar_templates.py`, `test_vistoria_residencial_pipeline.py` e `test_vistoria_residencial_templates.py`.

## Para o fechamento de lote

- **R-19:** continua sem rodada completa sobre o código integrado; esta cobriu 45 de 83 arquivos. Não marcar o item 0.10(n) do status como concluído.
- **R-26 / memória do PC:** com cerca de 300 MB livres, o PC não sustenta a suíte inteira. Uma rodada completa depende de liberar memória antes, ou de rodar em outra máquina ou no CI.
- **R-11:** o venv do host segue divergente do `requirements.txt`.
- **Tarefas propostas:**
  - (a) Concluir esta medição, seguindo a seção "Para concluir a medição".
  - (b) Trocar o `timeout` do MSYS por um limite que funcione no Windows, nos runners de suíte.
- **Decisão proposta:** nenhuma.

## Cobertura por arquivo

"Host (s)" é o tempo de parede do processo. "Container": "—" porque não rodou.

| Ambiente | Arquivos | Passed | Failed | Erros | Skipped | Xfailed | Xpassed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Host (venv, Windows) | 45 de 83 | 543 | 1 | 0 | 6 | 0 | 0 |
| Container (imagem de dev) | 0 | — | — | — | — | — | — |

| Arquivo (`04_backend/tests/`) | Host P | F | E | S | X | Host (s) | Container |
|---|---:|---:|---:|---:|---:|---:|---|
| `test_assinatura_storage_key.py` | 14 | 0 | 0 | 0 | 0 | 43 | — |
| `test_auth.py` | 8 | 0 | 0 | 0 | 0 | 27 | — |
| `test_avaliar_legenda_ia.py` | 31 | 0 | 0 | 0 | 0 | 20 | — |
| `test_brand_assets.py` | 20 | 0 | 0 | 0 | 0 | 10 | — |
| `test_chamadas_ia_resposta_null.py` | 4 | 0 | 0 | 0 | 0 | 15 | — |
| `test_config_postgres_ssl.py` | 5 | 0 | 0 | 0 | 0 | 7 | — |
| `test_contratos.py` | 6 | 0 | 0 | 0 | 0 | 38 | — |
| `test_cors_render.py` | 2 | 0 | 0 | 0 | 0 | 9 | — |
| `test_deepseek_instrucao_json.py` | 7 | 0 | 0 | 0 | 0 | 10 | — |
| `test_docx_fotos_reduzidas.py` | 14 | 0 | 0 | 0 | 0 | 21 | — |
| `test_edificacao_cidade_uf.py` | 37 | 0 | 0 | 0 | 0 | 55 | — |
| `test_edificacoes.py` | 7 | 0 | 0 | 0 | 0 | 31 | — |
| `test_exportar_dataset_legenda.py` | 7 | 0 | 0 | 0 | 0 | 25 | — |
| `test_foto_aprovacao_concorrencia.py` | 4 | 0 | 0 | 0 | 0 | 21 | — |
| `test_foto_origem_enum.py` | 14 | 0 | 0 | 0 | 0 | 28 | — |
| `test_fotos.py` | 8 | 0 | 0 | 0 | 0 | 38 | — |
| `test_fotos_lacunas.py` | 27 | 0 | 0 | 0 | 0 | 87 | — |
| `test_fotos_storage_key_unico.py` | 2 | 0 | 0 | 0 | 0 | 30 | — |
| `test_gabarito.py` | 7 | 0 | 0 | 0 | 0 | 21 | — |
| `test_gabarito_embutido.py` | 4 | 0 | 0 | 0 | 0 | 7 | — |
| `test_golive_boot.py` | 15 | 0 | 0 | 0 | 0 | 15 | — |
| `test_health.py` | 1 | 0 | 0 | 0 | 0 | 18 | — |
| `test_imagem_truncada.py` | 2 | 0 | 0 | 0 | 0 | 6 | — |
| `test_legenda_ia_aprovacao.py` | 6 | 0 | 0 | 0 | 0 | 53 | — |
| `test_legenda_ia_aprovacao_concorrente.py` | 11 | 0 | 0 | 0 | 0 | 81 | — |
| `test_legenda_ia_contexto.py` | 12 | 0 | 0 | 0 | 0 | 17 | — |
| `test_legenda_ia_corridas.py` | 6 | 0 | 0 | 0 | 0 | 26 | — |
| `test_legenda_ia_deepseek.py` | 46 | 0 | 0 | 0 | 0 | 13 | — |
| `test_legenda_ia_endpoints.py` | 14 | 0 | 0 | 0 | 0 | 100 | — |
| `test_legenda_ia_limites.py` | 54 | 0 | 0 | 0 | 0 | 20 | — |
| `test_legenda_ia_modelo.py` | 24 | 0 | 0 | 0 | 0 | 18 | — |
| `test_legenda_ia_recuperacao.py` | 14 | 0 | 0 | 0 | 0 | 22 | — |
| `test_legenda_ia_retry_after.py` | 2 | 0 | 0 | 0 | 0 | 18 | — |
| `test_legenda_ia_telemetria.py` | 14 | 0 | 0 | 0 | 0 | 39 | — |
| `test_legenda_relatorio.py` | 8 | 0 | 0 | 0 | 0 | 9 | — |
| `test_legenda_relatorio_ltip_rfip.py` | 9 | 0 | 0 | 2 | 0 | 6 | — |
| `test_legenda_relatorio_vistorias.py` | 8 | 0 | 0 | 2 | 0 | 8 | — |
| `test_limpar_chamadas_ia.py` | 9 | 0 | 0 | 0 | 0 | 16 | — |
| `test_ltip_docx_fotos.py` | 5 | 1 | 0 | 0 | 0 | 9754 | — |
| `test_ltip_pipeline.py` | 13 | 0 | 0 | 2 | 0 | 65 | — |
| `test_ltip_rfip_contexto.py` | 16 | 0 | 0 | 0 | 0 | 66 | — |
| `test_ltip_templates.py` | 12 | 0 | 0 | 0 | 0 | 14 | — |
| `test_models.py` | 6 | 0 | 0 | 0 | 0 | 16 | — |
| `test_ocorrencias_dashboard.py` | 3 | 0 | 0 | 0 | 0 | 23 | — |
| `test_ocorrencias_prioridade.py` | 5 | 0 | 0 | 0 | 0 | 26 | — |
| `test_ocorrencias_regras.py` | não executado | | | | | | — |
| `test_pipelines_url_fetcher.py` | não executado | | | | | | — |
| `test_portal_cliente.py` | não executado | | | | | | — |
| `test_portal_versoes_relatorio.py` | não executado | | | | | | — |
| `test_prompt_ia_service.py` | não executado | | | | | | — |
| `test_rbac_auxiliar.py` | não executado | | | | | | — |
| `test_rbac_portal.py` | não executado | | | | | | — |
| `test_relatorio_alerta_ia_rascunho.py` | não executado | | | | | | — |
| `test_relatorio_conteudo.py` | não executado | | | | | | — |
| `test_relatorio_orfaos.py` | não executado | | | | | | — |
| `test_relatorio_unicidade.py` | não executado | | | | | | — |
| `test_relatorios_emissao_generica.py` | não executado | | | | | | — |
| `test_relatorios_rfo_api.py` | não executado | | | | | | — |
| `test_responsaveis.py` | não executado | | | | | | — |
| `test_responsaveis_update.py` | não executado | | | | | | — |
| `test_rfip_pipeline.py` | não executado | | | | | | — |
| `test_rfip_templates.py` | não executado | | | | | | — |
| `test_rfo_art_execucao.py` | não executado | | | | | | — |
| `test_rfo_contexto.py` | não executado | | | | | | — |
| `test_rfo_templates.py` | não executado | | | | | | — |
| `test_rfo_validacao_contexto.py` | não executado | | | | | | — |
| `test_seed_demo.py` | não executado | | | | | | — |
| `test_seed_prompt_legenda.py` | não executado | | | | | | — |
| `test_seguranca.py` | não executado | | | | | | — |
| `test_seguranca_legenda_ia.py` | não executado | | | | | | — |
| `test_snapshot.py` | não executado | | | | | | — |
| `test_storage.py` | não executado | | | | | | — |
| `test_storage_legenda_ia.py` | não executado | | | | | | — |
| `test_storage_local.py` | não executado | | | | | | — |
| `test_visitas.py` | não executado | | | | | | — |
| `test_visitas_lacunas.py` | não executado | | | | | | — |
| `test_vistoria_cabecalho_raster.py` | não executado | | | | | | — |
| `test_vistoria_cautelar_contexto.py` | não executado | | | | | | — |
| `test_vistoria_cautelar_pipeline.py` | não executado | | | | | | — |
| `test_vistoria_cautelar_templates.py` | não executado | | | | | | — |
| `test_vistoria_residencial_contexto.py` | não executado | | | | | | — |
| `test_vistoria_residencial_pipeline.py` | não executado | | | | | | — |
| `test_vistoria_residencial_templates.py` | não executado | | | | | | — |
