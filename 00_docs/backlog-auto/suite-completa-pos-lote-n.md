# Suíte completa do backend após o lote N (R-19)

- **Tarefa:** T151 · R-19 · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T151`, sem push.
- **Data:** 2026-11-26.
- **Código medido:** commit `5148b12` (`main` integrada por fast-forward).
- **Escopo:** só verificação; nenhum código ou teste do repositório foi alterado.

## Resultado

**Os 83 arquivos `tests/test_*.py` rodaram no host, um processo por arquivo, e a suíte não está verde: 12 testes falharam, em 3 arquivos.** As falhas têm causa identificada em teste desatualizado ou em dado antigo do banco; nenhuma apontou defeito de produto. Os 10 arquivos ligados ao WeasyPrint rodaram também em container, sem falha nem skip.

Host: 993 passed, 12 failed, 13 skipped, 1 xfailed, 0 erros de coleta. Container: 131 passed. As duas linhas se sobrepõem: **não somar**.

| Arquivo | Falhas | Causa | Como foi confirmado |
|---|---:|---|---|
| `test_legenda_ia_limites.py` | 10 | banco falso do teste desatualizado | 56 passed (os dois arquivos) com a função simulada por plugin externo |
| `test_legenda_ia_retry_after.py` | 1 | mesma fixture `rota`, importada do arquivo acima | idem |
| `test_edificacoes.py` | 1 | dados antigos no banco e teste que supõe a primeira página | 7 passed em banco vazio descartável |

- **13 skipped:** WeasyPrint não carrega no Windows. Os arquivos com skip passaram inteiros no container.
- **1 xfailed:** `test_visitas_lacunas.py`, lacuna 15, aguarda decisão do dono (DEC-27).
- **`ruff check .`** em `04_backend` (ruff 0.15.1): **All checks passed!**
- **22 arquivos não rodados na T145:** rodaram primeiro, todos sem falha.
- `test_gabarito.py` passou (7 passed), apesar de haver 16 linhas em `sistemas_prediais`; a falha vista antes não se repetiu.
- `test_rfo_contexto.py`, erro de coleta no host na T141, agora passa no host (7 passed).
- O `RuntimeWarning` de corrotina citado na T141 não apareceu em nenhum log do host.

## Falhas e correções propostas

Nada disto foi aplicado.

### 1. `test_legenda_ia_limites.py` (10) e `test_legenda_ia_retry_after.py` (1)

- **Sintoma:** 404 onde se esperava 200 ou 502 (`assert [404, 404, 404, 429] == [200, 200, 200, 429]`); em dois testes, `KeyError: 'legenda_ia_sugerida'`.
- **Causa:** o commit `ef4ea63` (corridas na geração, T149; o título do commit diz T145) fez `gerar_legenda_ia` reler a foto com `foto_repository.get_by_id_para_atualizacao`. A fixture `rota` só substitui `get_by_id`; a releitura cai em `_BancoFalso`, que devolve `None`, e o serviço responde 404.
- **Por que passou despercebido:** a lista de testes em [legenda-ia-corridas-geracao.md](legenda-ia-corridas-geracao.md) não inclui estes dois arquivos.
- **Confirmação:** um plugin pytest fora do repositório fez a releitura chamar o `get_by_id` falso: `56 passed`.
- **Classificação:** teste desatualizado. Com banco real, `test_legenda_ia_corridas.py` (6 passed) e `test_legenda_ia_endpoints.py` (14 passed) passam.
- **Correção proposta:** na fixture `rota` (`tests/test_legenda_ia_limites.py`), acrescentar `monkeypatch.setattr(foto_service.foto_repository, "get_by_id_para_atualizacao", buscar_foto)`. Uma linha, que deve resolver os dois arquivos.

### 2. `test_edificacoes.py::test_listar_edificacoes_paginado`

- **Sintoma:** `assert any(item["id"] == edificacao_criada["id"] ...)` falso.
- **Causa:** a listagem ordena por nome e o teste pede `page=1, page_size=20`. O banco tem 51 edificações antigas, 45 ordenadas antes de `Ed. Teste …`.
- **Confirmação:** em `garra_t151_limpo` (criado, migrado e removido nesta tarefa), `7 passed`.
- **Classificação:** fragilidade de teste.
- **Correção proposta:** filtrar pelo nome criado (parâmetro `nome`) ou percorrer as páginas até `total`.

### 3. `test_assinatura_storage_key.py` deixa resíduo (passa, mas não limpa)

- `test_post_com_chave_valida_cria` cria pela API o responsável `Fiscal` e não o apaga: uma linha a mais por execução.
- **Correção proposta:** apagar no fim o `id` devolvido, com `_limpar`.

## Resíduo no banco de teste

Contagem de linhas de todas as tabelas de `garra_engenharia_test` antes e depois da rodada inteira:

- **Única diferença:** `responsaveis` 53 → 54. É o `Fiscal` do item 3 (linha mais recente por `xmin`, id `d1a41efb-db90-4b89-b8d2-9f6a781c337f`). **Não foi apagado.**
- **Já existia antes e não foi tocado:** entre outros, 51 `edificacoes`, 47 `contratos`, 163 `usuarios`, 172 `chamadas_ia`, 52 `prompts_ia`, 5 `relatorios` e um sistema predial `Sistema BL-34 bcebeec2-…` (ordem 934, nome usado por `test_legenda_ia_endpoints.py`). O resíduo possível da interrupção citada na T145 não foi separado dos demais.
- Só o número de linhas foi comparado: isso não prova que nenhuma linha antiga foi modificada.

## Ambiente

| Item | Host | Container |
|---|---|---|
| Interpretador | venv `04_backend/.venv` do checkout principal, com o código do worktree | `garra-t122-backend:latest` (imagem já existente), repositório montado somente leitura |
| Versões | Python 3.14.6, pytest 8.4.2, pytest-asyncio 0.26.0 | pytest 9.2.0, pytest-asyncio 1.4.1.post1, WeasyPrint 70.0 |
| PostgreSQL e MinIO | `garra-postgres` e `garra-minio`, já no ar, em `127.0.0.1` | os mesmos, pela rede `garra-net` |

- **Banco:** `garra_engenharia_test`; `alembic upgrade head` sem erro, `d3e7a1c5f9b2 (head)`. O banco de desenvolvimento `garra_engenharia` não foi usado.
- **Bucket:** `garra-t151-suite`, criado para esta tarefa, para não gravar em `relatorios-prediais`. Removido no fim (17 objetos); `relatorios-prediais` continua com 1361 objetos.
- **Variáveis:** usuário, senha e porta do PostgreSQL e do MinIO e segredo JWT lidos de `05_infra/.env`, sem impressão; `LEGENDA_IA_PROVEDOR=fake`; chave da DeepSeek não carregada.
- **Venv fora do `requirements.txt`** (R-11): pytest e pytest-asyncio do host são mais antigos que os da imagem.
- **Memória:** a passada em container pausou uma vez com 331 MB livres (piso de 400 MB) e foi retomada acima de 900 MB. Nenhum arquivo estourou o limite de 360 s.
- **Containers:** os desta tarefa usaram `--rm` e nenhum ficou. Os que já existiam não foram parados. Nenhuma imagem foi apagada.

## Comandos

A partir de `04_backend`, com `POSTGRES_DB=garra_engenharia_test`, `POSTGRES_HOST=127.0.0.1`, `MINIO_HOST=127.0.0.1`, `MINIO_BUCKET_NAME=garra-t151-suite`:

```
alembic upgrade head
python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short
ruff check . --no-cache
```

No container, o mesmo `pytest`, um `docker run --rm --pull never --network garra-net -v <repo>:/repo:ro -w /repo/04_backend --entrypoint python garra-t122-backend:latest` por arquivo (`POSTGRES_HOST=postgres`, `MINIO_HOST=minio`). Os arquivos rodaram em sequência por um script retomável na pasta temporária da sessão; os logs não são permanentes.

Frontend não foi tocado: `npm run lint` e `npm run build` não se aplicam.

## Para o fechamento de lote

- **Tarefas propostas:** correções 1 (prioritária: a falha não depende dos dados do banco), 2 e 3.
- **R-19:** a suíte completa foi executada em fatias; não foi testada como um único processo `pytest`.
- **R-11:** o venv do host segue divergente do `requirements.txt`.
- **Decisão proposta:** nenhuma.

## Cobertura por arquivo

`P` passed, `F` failed, `E` erro de coleta, `S` skipped, `X` xfailed. "—": não rodou no container. "Host (s)" é o tempo do processo no host.

| Ambiente | Arquivos | Passed | Failed | Erros | Skipped | Xfailed | Xpassed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Host (venv, Windows) | 83 | 993 | 12 | 0 | 13 | 1 | 0 |
| Container (imagem de dev) | 10 | 131 | 0 | 0 | 0 | 0 | 0 |

| Arquivo (`04_backend/tests/`) | Host P | F | E | S | X | Host (s) | Container P / F / E / S |
|---|---:|---:|---:|---:|---:|---:|---|
| `test_assinatura_storage_key.py` | 14 | 0 | 0 | 0 | 0 | 35 | — |
| `test_auth.py` | 8 | 0 | 0 | 0 | 0 | 19 | — |
| `test_avaliar_legenda_ia.py` | 31 | 0 | 0 | 0 | 0 | 13 | — |
| `test_brand_assets.py` | 20 | 0 | 0 | 0 | 0 | 5 | — |
| `test_chamadas_ia_resposta_null.py` | 4 | 0 | 0 | 0 | 0 | 11 | — |
| `test_config_postgres_ssl.py` | 5 | 0 | 0 | 0 | 0 | 4 | — |
| `test_contratos.py` | 6 | 0 | 0 | 0 | 0 | 29 | — |
| `test_cors_render.py` | 2 | 0 | 0 | 0 | 0 | 3 | — |
| `test_deepseek_instrucao_json.py` | 7 | 0 | 0 | 0 | 0 | 5 | — |
| `test_docx_fotos_reduzidas.py` | 14 | 0 | 0 | 0 | 0 | 15 | — |
| `test_edificacao_cidade_uf.py` | 37 | 0 | 0 | 0 | 0 | 47 | — |
| `test_edificacoes.py` | 6 | 1 | 0 | 0 | 0 | 26 | — |
| `test_exportar_dataset_legenda.py` | 7 | 0 | 0 | 0 | 0 | 16 | — |
| `test_foto_aprovacao_concorrencia.py` | 4 | 0 | 0 | 0 | 0 | 14 | — |
| `test_foto_origem_enum.py` | 14 | 0 | 0 | 0 | 0 | 18 | — |
| `test_fotos.py` | 8 | 0 | 0 | 0 | 0 | 34 | — |
| `test_fotos_lacunas.py` | 27 | 0 | 0 | 0 | 0 | 77 | — |
| `test_fotos_storage_key_unico.py` | 2 | 0 | 0 | 0 | 0 | 22 | — |
| `test_gabarito.py` | 7 | 0 | 0 | 0 | 0 | 14 | — |
| `test_gabarito_embutido.py` | 4 | 0 | 0 | 0 | 0 | 5 | — |
| `test_golive_boot.py` | 15 | 0 | 0 | 0 | 0 | 14 | — |
| `test_health.py` | 1 | 0 | 0 | 0 | 0 | 14 | — |
| `test_imagem_truncada.py` | 2 | 0 | 0 | 0 | 0 | 2 | — |
| `test_legenda_ia_aprovacao.py` | 6 | 0 | 0 | 0 | 0 | 51 | — |
| `test_legenda_ia_aprovacao_concorrente.py` | 11 | 0 | 0 | 0 | 0 | 78 | — |
| `test_legenda_ia_contexto.py` | 12 | 0 | 0 | 0 | 0 | 6 | — |
| `test_legenda_ia_corridas.py` | 6 | 0 | 0 | 0 | 0 | 21 | — |
| `test_legenda_ia_deepseek.py` | 45 | 0 | 0 | 0 | 0 | 6 | — |
| `test_legenda_ia_endpoints.py` | 14 | 0 | 0 | 0 | 0 | 85 | — |
| `test_legenda_ia_limites.py` | 44 | 10 | 0 | 0 | 0 | 13 | — |
| `test_legenda_ia_modelo.py` | 24 | 0 | 0 | 0 | 0 | 14 | — |
| `test_legenda_ia_recuperacao.py` | 14 | 0 | 0 | 0 | 0 | 19 | — |
| `test_legenda_ia_retry_after.py` | 1 | 1 | 0 | 0 | 0 | 16 | — |
| `test_legenda_ia_telemetria.py` | 14 | 0 | 0 | 0 | 0 | 35 | — |
| `test_legenda_relatorio.py` | 8 | 0 | 0 | 0 | 0 | 4 | — |
| `test_legenda_relatorio_ltip_rfip.py` | 9 | 0 | 0 | 2 | 0 | 7 | 11 / 0 / 0 / 0 |
| `test_legenda_relatorio_vistorias.py` | 8 | 0 | 0 | 2 | 0 | 7 | 10 / 0 / 0 / 0 |
| `test_limpar_chamadas_ia.py` | 9 | 0 | 0 | 0 | 0 | 11 | — |
| `test_ltip_docx_fotos.py` | 6 | 0 | 0 | 0 | 0 | 32 | — |
| `test_ltip_pipeline.py` | 13 | 0 | 0 | 2 | 0 | 10 | 15 / 0 / 0 / 0 |
| `test_ltip_rfip_contexto.py` | 16 | 0 | 0 | 0 | 0 | 42 | — |
| `test_ltip_templates.py` | 12 | 0 | 0 | 0 | 0 | 8 | — |
| `test_models.py` | 6 | 0 | 0 | 0 | 0 | 14 | — |
| `test_ocorrencias_dashboard.py` | 3 | 0 | 0 | 0 | 0 | 17 | — |
| `test_ocorrencias_prioridade.py` | 5 | 0 | 0 | 0 | 0 | 26 | — |
| `test_ocorrencias_regras.py` | 13 | 0 | 0 | 0 | 0 | 45 | — |
| `test_pipelines_url_fetcher.py` | 18 | 0 | 0 | 2 | 0 | 6 | 20 / 0 / 0 / 0 |
| `test_portal_cliente.py` | 7 | 0 | 0 | 0 | 0 | 35 | — |
| `test_portal_versoes_relatorio.py` | 18 | 0 | 0 | 0 | 0 | 64 | — |
| `test_prompt_ia_service.py` | 8 | 0 | 0 | 0 | 0 | 7 | — |
| `test_rbac_auxiliar.py` | 10 | 0 | 0 | 0 | 0 | 35 | — |
| `test_rbac_portal.py` | 4 | 0 | 0 | 0 | 0 | 17 | — |
| `test_relatorio_alerta_ia_rascunho.py` | 3 | 0 | 0 | 0 | 0 | 22 | — |
| `test_relatorio_conteudo.py` | 23 | 0 | 0 | 0 | 0 | 45 | — |
| `test_relatorio_orfaos.py` | 6 | 0 | 0 | 0 | 0 | 7 | — |
| `test_relatorio_unicidade.py` | 4 | 0 | 0 | 0 | 0 | 16 | — |
| `test_relatorios_emissao_generica.py` | 20 | 0 | 0 | 0 | 0 | 68 | — |
| `test_relatorios_rfo_api.py` | 13 | 0 | 0 | 0 | 0 | 48 | — |
| `test_responsaveis.py` | 6 | 0 | 0 | 0 | 0 | 21 | — |
| `test_responsaveis_update.py` | 11 | 0 | 0 | 0 | 0 | 55 | — |
| `test_rfip_pipeline.py` | 12 | 0 | 0 | 1 | 0 | 13 | 13 / 0 / 0 / 0 |
| `test_rfip_templates.py` | 15 | 0 | 0 | 0 | 0 | 25 | — |
| `test_rfo_art_execucao.py` | 13 | 0 | 0 | 0 | 0 | 7 | — |
| `test_rfo_contexto.py` | 7 | 0 | 0 | 0 | 0 | 18 | 7 / 0 / 0 / 0 |
| `test_rfo_templates.py` | 10 | 0 | 0 | 0 | 0 | 9 | — |
| `test_rfo_validacao_contexto.py` | 20 | 0 | 0 | 0 | 0 | 27 | — |
| `test_seed_demo.py` | 5 | 0 | 0 | 0 | 0 | 48 | — |
| `test_seed_prompt_legenda.py` | 19 | 0 | 0 | 0 | 0 | 11 | — |
| `test_seguranca.py` | 8 | 0 | 0 | 0 | 0 | 14 | — |
| `test_seguranca_legenda_ia.py` | 19 | 0 | 0 | 0 | 0 | 97 | — |
| `test_snapshot.py` | 11 | 0 | 0 | 0 | 0 | 102 | — |
| `test_storage.py` | 9 | 0 | 0 | 0 | 0 | 8 | — |
| `test_storage_legenda_ia.py` | 5 | 0 | 0 | 0 | 0 | 6 | — |
| `test_storage_local.py` | 13 | 0 | 0 | 0 | 0 | 14 | — |
| `test_visitas.py` | 6 | 0 | 0 | 0 | 0 | 29 | — |
| `test_visitas_lacunas.py` | 28 | 0 | 0 | 0 | 1 | 113 | — |
| `test_vistoria_cabecalho_raster.py` | 17 | 0 | 0 | 0 | 0 | 7 | — |
| `test_vistoria_cautelar_contexto.py` | 13 | 0 | 0 | 0 | 0 | 31 | — |
| `test_vistoria_cautelar_pipeline.py` | 8 | 0 | 0 | 1 | 0 | 10 | 9 / 0 / 0 / 0 |
| `test_vistoria_cautelar_templates.py` | 15 | 0 | 0 | 1 | 0 | 14 | 16 / 0 / 0 / 0 |
| `test_vistoria_residencial_contexto.py` | 17 | 0 | 0 | 0 | 0 | 29 | — |
| `test_vistoria_residencial_pipeline.py` | 8 | 0 | 0 | 1 | 0 | 8 | 9 / 0 / 0 / 0 |
| `test_vistoria_residencial_templates.py` | 20 | 0 | 0 | 1 | 0 | 30 | 21 / 0 / 0 / 0 |
