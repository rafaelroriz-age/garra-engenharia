# Suíte do backend no host em uma rodada: lote R (R-19)

- **Tarefa:** T169 · R-19 · **Papel:** Engenheiro DevOps · **Branch:** `worktree-backlog-T169`, sem push.
- **Data:** 2026-11-26.
- **Código medido:** commit `014a3a0233557d4e99a15f8cb182fb8b543c74be` (`main` integrada por fast-forward a partir de `55c2c88`), sem alterações em `04_backend` (linha "Alterações em 04_backend: não" do relatório). São **87** arquivos `tests/test_*.py`.
- **Escopo:** só medição. Nenhum código ou teste foi alterado.

## Resultado

**A rodada ficou incompleta e a suíte não pode ser declarada verde.** O Claude Code encerrou o comando em segundo plano por memória crítica do sistema. O encerramento ocorreu depois do 62.º arquivo, quando o runner esperava a memória voltar a 400 MB.

| Passo | Situação |
|---|---|
| 1. Suíte inteira pelo runner | **62 de 87 arquivos**, todos `ok`: **705 passed, 0 failed, 8 skipped**, 0 tempo esgotado. 25 `não rodado` |
| 2. `test_ltip_docx_fotos.py` isolado (`--min-memoria-mb 1500`) | **não rodou**: 913 MB disponíveis depois do encerramento |
| 3. `ruff check . --no-cache` (ruff 0.15.1) | **All checks passed!** |
| Frontend | não foi tocado; `npm run lint` e `npm run build` não se aplicam |

- **Não houve retomada.** O aviso do Claude Code pede que o comando não seja reiniciado sem ordem do dono. Não usei `--retomar` nem a variável `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP`.
- **Nenhum arquivo foi interrompido no meio:** o último (`test_responsaveis.py`) terminou `ok` antes da espera.
- **Órfãos:** nenhum `python.exe` com `pytest` ou `rodar_suite` na linha de comando depois do encerramento.

### Desempenho das 239 fotos (medido dentro da suíte)

`test_ltip_docx_fotos.py` foi o 40.º arquivo da rodada e passou (6 passed, 29,1 s). A linha do log do runner:

```
[BL-22] 239 fotos 1200px: total=12.16s montagem_fotos=5.62s render_e_salvar=6.51s docx=17.8MB fotos_originais=42.9MB
```

- O limite do teste é `total < 30` s. A medição ficou em 12,16 s.
- **Não é o passo 2:** a exigência de memória foi a da suíte (400 MB), não a de 1500 MB, e a memória disponível no instante do teste não foi registrada. O runner usa um processo `pytest` por arquivo e eu não rodei outro build, pytest ou Playwright em paralelo.
- **Leitura:** os 9714 s de [suite-completa-pre-envio.md](suite-completa-pre-envio.md) não se repetiram. Isso reforça a causa já proposta (ambiente sem memória), sem correção no código.

### Skips

| Arquivo | Qtd. | Motivo (do log do pytest) |
|---|---:|---|
| `test_legenda_relatorio_ltip_rfip.py` | 2 | `WeasyPrint/GTK indisponível neste ambiente` |
| `test_legenda_relatorio_vistorias.py` | 2 | idem |
| `test_ltip_pipeline.py` | 2 | `WeasyPrint indisponível nesta máquina (OSError)`: GTK/Pango ausentes no Windows |
| `test_pipelines_url_fetcher.py` | 2 | `WeasyPrint indisponível neste ambiente: OSError` |

`test_rbac_auxiliar.py` rodou com 10 passed e nenhum skip. Na [T166](suite-completa-conclusao-lote-q.md) ele teve 9 passed e 1 skip por gabarito não semeado. Não investiguei a diferença; neste banco único a suíte compartilha estado entre arquivos, então um arquivo anterior pode ter semeado o gabarito (hipótese não verificada).

## Falhas e pendências

Nenhum dos 62 arquivos executados falhou, então não há correção de código a propor.

### 1. Encerramento por memória (R-26)

| Hora | Memória disponível | Evento |
|---|---:|---|
| 15:19 | 499 MB | depois de subir e migrar o PostgreSQL descartável |
| 15:20:46 | 377 MB | início da rodada |
| — | 258 MB | espera antes do 1.º arquivo; a memória voltou e a rodada seguiu |
| — | 283 MB | espera antes do 6.º arquivo; a memória voltou |
| 15:48:58 | 330 MB | espera depois do 62.º arquivo; última gravação do relatório |
| — | crítica | o Claude Code encerrou o comando |
| 15:49:21 | 913 MB | depois do encerramento |

Maiores consumidores às 15:49 (working set somado por nome de processo):

| Processo | MB | Quantidade |
|---|---:|---:|
| `language_server_windows_x64` | 2766 | 4 |
| `Code` (VS Code) | 1515 | 21 |
| `claude` | 1512 | 30 |
| `svchost` | 741 | 100 |
| `Gemini` | 631 | 7 |
| `msedge` | 545 | 19 |
| `vmmemWSL` | 384 | 1 |

- **Causa provável:** os aplicativos abertos no PC ocupam a memória. O `language_server_windows_x64` passou de 389 MB (antes da rodada) para 2766 MB (depois). Os `claude` somam 1,5 GB. A suíte roda um processo por arquivo e libera cada um ao terminar.
- **Correção proposta (não aplicada):**
  - (a) Rodar com o VS Code, o Gemini e as outras sessões do Claude Code fechados, ou em outra máquina ou no CI.
  - (b) Rodar o runner em um terminal comum, fora do Claude Code. O encerramento por memória atinge o comando em segundo plano da sessão. A espera de `--esperar-memoria-s` funcionou nas duas primeiras pausas.

### 2. `test_ltip_docx_fotos.py` isolado

Pendente com `--min-memoria-mb 1500`, conforme o comando em "Para concluir". A medição dentro da suíte está acima.

## Ambiente

| Item | Valor |
|---|---|
| Sistema | Windows 11 Pro, 16 GB |
| Interpretador | venv `04_backend/.venv` do checkout principal, com o código do worktree (`app.__file__` confirmado): Python 3.14.6, pytest 8.4.2 (fora do `requirements.txt`; R-11) |
| Runner | `python -m app.scripts.rodar_suite`, `--limite 600 --min-memoria-mb 400 --esperar-memoria-s 1800`, `--env-file` apontando para um arquivo vazio |
| PostgreSQL | **descartável**: `garra-t169-pg`, `postgres:16-alpine` (16.14), `--rm`, `--tmpfs /var/lib/postgresql/data`, porta `127.0.0.1:5434`. O `garra-postgres` (5433) não foi usado |
| Banco | `garra_engenharia_test` no container descartável; `alembic upgrade head` até `d3e7a1c5f9b2 (head)`, 23 tabelas |
| MinIO | `garra-minio` local, bucket próprio `garra-t169-suite`. O `relatorios-prediais` não foi tocado |
| Variáveis | `POSTGRES_HOST=127.0.0.1`, `POSTGRES_PORT=5434`, `POSTGRES_DB=garra_engenharia_test`, `MINIO_HOST=127.0.0.1`, `MINIO_API_PORT=9000`, `MINIO_BUCKET_NAME=garra-t169-suite`, `LEGENDA_IA_PROVEDOR=fake`, `ENVIRONMENT=test`, `DEEPSEEK_API_KEY` removida. De `05_infra/.env` foram lidos só `POSTGRES_USER`, `POSTGRES_PASSWORD`, `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD` e `JWT_SECRET_KEY`, sem impressão. `get_settings()` confirmou porta, banco, bucket, provedor `fake` e chave da DeepSeek vazia |

**Limpeza:** bucket `garra-t169-suite` esvaziado (17 objetos) e removido; restou `relatorios-prediais`. `docker stop garra-t169-pg`, removido pelo `--rm`. Nenhum outro container foi parado. Nenhuma imagem ou volume foi apagado e não houve prune.

## Comandos e saídas

A partir de `04_backend`, com as variáveis acima:

```
alembic upgrade head
python -u -m app.scripts.rodar_suite --limite 600 --min-memoria-mb 400 --esperar-memoria-s 1800 --env-file <tmp>/vazio.env --relatorio <tmp>/suite.md
  -> [1/87] … [62/87] ok; "Memória livre 330 MB < mínimo 400 MB; esperando até 1800 s."; encerrado pelo Claude Code
python -m ruff check . --no-cache
  -> All checks passed!
```

Relatório e logs ficaram em `$CLAUDE_JOB_DIR/tmp` (`suite.md`, `suite_logs/`), que não é permanente. A tabela completa está abaixo.

## Para concluir

Com os aplicativos fechados, a partir de `04_backend`, com o PostgreSQL descartável de "Ambiente":

```powershell
python -m app.scripts.rodar_suite --limite 600 --min-memoria-mb 400 --esperar-memoria-s 1800 --env-file <vazio.env> --relatorio <tmp>\suite.md
python -m app.scripts.rodar_suite test_ltip_docx_fotos.py --limite 300 --min-memoria-mb 1500 --esperar-memoria-s 1800 --env-file <vazio.env> --relatorio <tmp>\ltip.md
```

- `--retomar <tmp>\suite.md` só serve se o relatório ainda existir e o commit for o mesmo. O commit deste documento já muda o `HEAD`, então a retomada exige um checkout de `014a3a0`. O mais simples é rodar tudo de novo sobre a `main` do momento.

## Para o fechamento de lote

- **R-19:** continua sem rodada completa em um mesmo commit. Faltam 25 arquivos sobre `014a3a0`. Não somar com a T166 (`84c8e10`): entre os dois commits mudaram `rodar_suite.py`, `portal_service.py`, dois repositórios e dois arquivos de teste em `04_backend`.
- **R-19, item 0.12(z):** medição de 12,16 s dentro da suíte; o passo isolado com 1500 MB segue pendente.
- **R-26:** terceira medição interrompida por memória (T161, T166 e esta). Repetir a tarefa neste PC, nas mesmas condições, tende a parar de novo.
- **Contagem de arquivos:** são 87 agora contra 86 na T166; o novo é `test_paginacao_desempate.py`, que não existe em `84c8e10`.
- **Decisão proposta:** a evidência de suíte completa deve vir do CI ou de um terminal fora do Claude Code, não de uma tarefa em segundo plano neste PC.

## Tabela por arquivo (cópia de `<tmp>/suite.md`)

| Arquivo | Estado | passed | failed | skipped | Duração (s) | Detalhe |
|---|---|---:|---:|---:|---:|---|
| `tests/test_assinatura_storage_key.py` | ok | 14 | 0 | 0 | 33.4 |  |
| `tests/test_auth.py` | ok | 8 | 0 | 0 | 28.7 |  |
| `tests/test_avaliar_legenda_ia.py` | ok | 31 | 0 | 0 | 12.1 |  |
| `tests/test_brand_assets.py` | ok | 20 | 0 | 0 | 4.4 |  |
| `tests/test_chamadas_ia_resposta_null.py` | ok | 4 | 0 | 0 | 12.7 |  |
| `tests/test_config_postgres_ssl.py` | ok | 5 | 0 | 0 | 6.9 |  |
| `tests/test_conftest_provedor_fake.py` | ok | 2 | 0 | 0 | 12.1 |  |
| `tests/test_contratos.py` | ok | 6 | 0 | 0 | 27.2 |  |
| `tests/test_cors_render.py` | ok | 2 | 0 | 0 | 4.5 |  |
| `tests/test_deepseek_instrucao_json.py` | ok | 7 | 0 | 0 | 7.4 |  |
| `tests/test_docx_fotos_reduzidas.py` | ok | 14 | 0 | 0 | 14.0 |  |
| `tests/test_edificacao_cidade_uf.py` | ok | 37 | 0 | 0 | 44.1 |  |
| `tests/test_edificacoes.py` | ok | 7 | 0 | 0 | 23.1 |  |
| `tests/test_exportar_dataset_legenda.py` | ok | 7 | 0 | 0 | 22.6 |  |
| `tests/test_foto_aprovacao_concorrencia.py` | ok | 4 | 0 | 0 | 20.9 |  |
| `tests/test_foto_origem_enum.py` | ok | 14 | 0 | 0 | 27.1 |  |
| `tests/test_fotos.py` | ok | 8 | 0 | 0 | 41.1 |  |
| `tests/test_fotos_lacunas.py` | ok | 27 | 0 | 0 | 110.8 |  |
| `tests/test_fotos_storage_key_unico.py` | ok | 2 | 0 | 0 | 40.0 |  |
| `tests/test_gabarito.py` | ok | 7 | 0 | 0 | 21.6 |  |
| `tests/test_gabarito_embutido.py` | ok | 4 | 0 | 0 | 6.5 |  |
| `tests/test_golive_boot.py` | ok | 15 | 0 | 0 | 15.5 |  |
| `tests/test_health.py` | ok | 1 | 0 | 0 | 22.8 |  |
| `tests/test_imagem_truncada.py` | ok | 2 | 0 | 0 | 8.5 |  |
| `tests/test_legenda_ia_aprovacao.py` | ok | 6 | 0 | 0 | 61.7 |  |
| `tests/test_legenda_ia_aprovacao_concorrente.py` | ok | 11 | 0 | 0 | 73.4 |  |
| `tests/test_legenda_ia_contexto.py` | ok | 12 | 0 | 0 | 11.8 |  |
| `tests/test_legenda_ia_corridas.py` | ok | 6 | 0 | 0 | 25.9 |  |
| `tests/test_legenda_ia_deepseek.py` | ok | 46 | 0 | 0 | 12.1 |  |
| `tests/test_legenda_ia_endpoints.py` | ok | 14 | 0 | 0 | 86.5 |  |
| `tests/test_legenda_ia_limites.py` | ok | 54 | 0 | 0 | 19.4 |  |
| `tests/test_legenda_ia_modelo.py` | ok | 24 | 0 | 0 | 20.0 |  |
| `tests/test_legenda_ia_recuperacao.py` | ok | 14 | 0 | 0 | 25.5 |  |
| `tests/test_legenda_ia_retry_after.py` | ok | 2 | 0 | 0 | 21.0 |  |
| `tests/test_legenda_ia_telemetria.py` | ok | 14 | 0 | 0 | 32.4 |  |
| `tests/test_legenda_relatorio.py` | ok | 8 | 0 | 0 | 4.6 |  |
| `tests/test_legenda_relatorio_ltip_rfip.py` | ok | 9 | 0 | 2 | 8.9 |  |
| `tests/test_legenda_relatorio_vistorias.py` | ok | 8 | 0 | 2 | 11.9 |  |
| `tests/test_limpar_chamadas_ia.py` | ok | 9 | 0 | 0 | 15.6 |  |
| `tests/test_ltip_docx_fotos.py` | ok | 6 | 0 | 0 | 29.1 |  |
| `tests/test_ltip_pipeline.py` | ok | 13 | 0 | 2 | 11.2 |  |
| `tests/test_ltip_rfip_contexto.py` | ok | 16 | 0 | 0 | 43.2 |  |
| `tests/test_ltip_templates.py` | ok | 12 | 0 | 0 | 17.3 |  |
| `tests/test_models.py` | ok | 6 | 0 | 0 | 17.1 |  |
| `tests/test_ocorrencias_dashboard.py` | ok | 3 | 0 | 0 | 24.1 |  |
| `tests/test_ocorrencias_prioridade.py` | ok | 5 | 0 | 0 | 26.7 |  |
| `tests/test_ocorrencias_regras.py` | ok | 13 | 0 | 0 | 51.6 |  |
| `tests/test_origem_front_unica.py` | ok | 3 | 0 | 0 | 5.6 |  |
| `tests/test_paginacao_desempate.py` | ok | 3 | 0 | 0 | 20.0 |  |
| `tests/test_pipelines_url_fetcher.py` | ok | 18 | 0 | 2 | 9.4 |  |
| `tests/test_portal_cliente.py` | ok | 7 | 0 | 0 | 39.8 |  |
| `tests/test_portal_versoes_relatorio.py` | ok | 18 | 0 | 0 | 72.0 |  |
| `tests/test_prompt_ia_service.py` | ok | 8 | 0 | 0 | 10.8 |  |
| `tests/test_rbac_auxiliar.py` | ok | 10 | 0 | 0 | 46.3 |  |
| `tests/test_rbac_portal.py` | ok | 4 | 0 | 0 | 18.7 |  |
| `tests/test_relatorio_alerta_ia_rascunho.py` | ok | 3 | 0 | 0 | 18.7 |  |
| `tests/test_relatorio_conteudo.py` | ok | 23 | 0 | 0 | 49.0 |  |
| `tests/test_relatorio_orfaos.py` | ok | 6 | 0 | 0 | 6.1 |  |
| `tests/test_relatorio_unicidade.py` | ok | 4 | 0 | 0 | 19.0 |  |
| `tests/test_relatorios_emissao_generica.py` | ok | 20 | 0 | 0 | 60.6 |  |
| `tests/test_relatorios_rfo_api.py` | ok | 13 | 0 | 0 | 47.1 |  |
| `tests/test_responsaveis.py` | ok | 6 | 0 | 0 | 27.1 |  |
| `tests/test_responsaveis_update.py` | não rodado | - | - | - | - |  |
| `tests/test_rfip_pipeline.py` | não rodado | - | - | - | - |  |
| `tests/test_rfip_templates.py` | não rodado | - | - | - | - |  |
| `tests/test_rfo_art_execucao.py` | não rodado | - | - | - | - |  |
| `tests/test_rfo_contexto.py` | não rodado | - | - | - | - |  |
| `tests/test_rfo_templates.py` | não rodado | - | - | - | - |  |
| `tests/test_rfo_validacao_contexto.py` | não rodado | - | - | - | - |  |
| `tests/test_rodar_suite.py` | não rodado | - | - | - | - |  |
| `tests/test_seed_demo.py` | não rodado | - | - | - | - |  |
| `tests/test_seed_prompt_legenda.py` | não rodado | - | - | - | - |  |
| `tests/test_seguranca.py` | não rodado | - | - | - | - |  |
| `tests/test_seguranca_legenda_ia.py` | não rodado | - | - | - | - |  |
| `tests/test_snapshot.py` | não rodado | - | - | - | - |  |
| `tests/test_storage.py` | não rodado | - | - | - | - |  |
| `tests/test_storage_legenda_ia.py` | não rodado | - | - | - | - |  |
| `tests/test_storage_local.py` | não rodado | - | - | - | - |  |
| `tests/test_visitas.py` | não rodado | - | - | - | - |  |
| `tests/test_visitas_lacunas.py` | não rodado | - | - | - | - |  |
| `tests/test_vistoria_cabecalho_raster.py` | não rodado | - | - | - | - |  |
| `tests/test_vistoria_cautelar_contexto.py` | não rodado | - | - | - | - |  |
| `tests/test_vistoria_cautelar_pipeline.py` | não rodado | - | - | - | - |  |
| `tests/test_vistoria_cautelar_templates.py` | não rodado | - | - | - | - |  |
| `tests/test_vistoria_residencial_contexto.py` | não rodado | - | - | - | - |  |
| `tests/test_vistoria_residencial_pipeline.py` | não rodado | - | - | - | - |  |
| `tests/test_vistoria_residencial_templates.py` | não rodado | - | - | - | - |  |

**Arquivos (87):** ok: 62, falha: 0, tempo esgotado: 0, não rodado: 25.
**Testes:** 705 passed, 0 failed, 8 skipped (arquivos sem contagem, marcados com `-`, não entram).
