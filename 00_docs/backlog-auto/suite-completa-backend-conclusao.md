# Suíte do backend em fatias: conclusão (R-11, R-14)

- **Referência:** T141 (continua a T136, [suite-completa-backend.md](suite-completa-backend.md)) · R-11, R-14 · **Papel:** Engenheiro Backend · **Branch:** `worktree-backlog-T141`, sem push.
- **Data:** 2026-11-25.
- **Código medido:** commit `3d21ab1` (já com `main` integrada, inclusive T137 e T139).
- **Tarefa de medição:** nenhum código ou teste foi alterado.

## Resultado

**Os 78 arquivos de teste rodaram no host, e os 10 que dependem de WeasyPrint rodaram também em container.** Além dos 18 pendentes, os 60 da T136 foram repetidos, porque T137 e T139 mudaram código e testes depois daquela medição. Nenhum número da T136 entra nos totais abaixo.

| Ambiente | Arquivos | Passed | Failed | Erro de coleta | Skipped | Xfailed |
|---|---:|---:|---:|---:|---:|---:|
| Host (venv, Windows) | 78 de 78 | 959 | 1 | 1 | 13 | 1 |
| Container (imagem de dev) | 10 selecionados | 131 | 0 | 0 | 0 | 0 |

As duas linhas se sobrepõem (os 10 arquivos aparecem em ambas): **não somar**.

Nenhuma falha de produto foi encontrada. O que não passou no host:

| No host | Causa | Verificação |
|---|---|---|
| 1 failed (`test_gabarito.py`) | resíduo no banco, deixado por uma interrupção desta própria medição | 6 passed em banco limpo |
| 1 erro de coleta (`test_rfo_contexto.py`) | WeasyPrint sem Pango no Windows | 7 passed no container |
| 13 skipped (9 arquivos) | todos por WeasyPrint indisponível | passaram no container, sem skip |
| 1 xfailed (`test_visitas_lacunas.py`, lacuna 15) | marcado no teste: aguarda decisão sobre vínculo usuário e contrato (DEC-27) | esperado |

`ruff check .` em `04_backend` (ruff 0.15.1): **All checks passed!**

A falha 1 da T136 (`test_fotos_storage_key_unico.py`, event loop) não se repetiu: 2 passed, após a T137.

## Ambiente

| Item | Host | Container |
|---|---|---|
| Interpretador | venv `04_backend/.venv` do checkout principal, com o código do worktree | `garra-t122-backend:latest`, repositório montado somente leitura |
| Versões | Python 3.14.6, pytest 8.4.2, pytest-asyncio 0.26.0 | Python 3.12.16, pytest 9.2.0, pytest-asyncio 1.4.1.post1, WeasyPrint 70.0 |
| PostgreSQL e MinIO | `garra-postgres` e `garra-minio`, por porta publicada | os mesmos, pela rede `garra-net` |

- **O venv do host continua fora do `requirements.txt`** (pytest `>=9.1.1`, pytest-asyncio `>=1.4.1,<1.5`). A imagem de dev é anterior a este commit; só as dependências dela foram usadas, o código veio do repositório montado.
- **Banco:** `garra_t141_suite`, descartável, `alembic upgrade head` até `d3e7a1c5f9b2` sem erro. **Bucket:** `garra-t141-suite`.
- **Credenciais:** só usuário, senha e porta do PostgreSQL e do MinIO, lidos de `05_infra/.env` para variáveis de ambiente, sem impressão. A chave da DeepSeek não foi carregada; `LEGENDA_IA_PROVEDOR=fake`.

## Comandos

Um processo por arquivo, em sequência, a partir de `04_backend`, com log fora do repositório:

```
python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short
```

No container, o mesmo comando com um `docker run --rm --network garra-net -v <repo>:/repo:ro -w /repo/04_backend` por arquivo. Os logs ficaram na pasta temporária da sessão e não são permanentes.

## Memória e interrupções

- Memória física livre antes de começar: **1.548 MB de 16.069 MB**. Durante a rodada variou de 259 MB a cerca de 3.100 MB.
- A rodada parou duas vezes pelo piso de 400 MB que defini (311 MB no host, 347 MB no container) e uma terceira medição marcou 259 MB, com um `pytest` de outro projeto em execução no PC (não foi tocado). Retomei quando a memória passou de 900 MB.
- **Cinco arquivos foram mortos pelo meu limite de tempo na primeira tentativa** e depois repetidos até o fim: `test_seguranca_legenda_ia.py` (limite de 400 s), `test_snapshot.py`, `test_visitas.py`, `test_visitas_lacunas.py` e `test_vistoria_cautelar_contexto.py` (110 s). Só o resultado completo conta nos totais.
- **Causa da lentidão:** `localhost` no Windows. Medido com `asyncpg`: **2,2 s por conexão via `localhost` contra 0,17 s via `127.0.0.1`** (média de 3). Os containers só publicam em `127.0.0.1`. Como os testes usam `NullPool`, cada operação paga o atraso.
- A partir daí usei `POSTGRES_HOST=127.0.0.1` e `MINIO_HOST=127.0.0.1`, só por variável de ambiente. Oito dos 18 arquivos já tinham terminado com `localhost` e não foram repetidos: `test_rfo_validacao_contexto`, `test_seed_demo`, `test_seed_prompt_legenda`, `test_seguranca`, `test_storage`, `test_storage_legenda_ia`, `test_storage_local` e `test_vistoria_cabecalho_raster`.

## Falhas e propostas de correção

Nada disto foi aplicado.

### 1. `test_gabarito.py::test_endpoint_sistemas_prediais_lista_15_com_subsistemas`

- **Erro:** `assert 17 == 15`.
- **Causa:** sobraram no banco os sistemas `Revestimentos V1-04 <sufixo>` e `Hidráulica V1-04 <sufixo>` (ordem 901 e 902), criados pela fixture de `test_vistoria_cautelar_contexto.py`. Havia uma única dupla, e esse arquivo tinha sido morto uma vez pelo meu limite de tempo, antes da limpeza da fixture.
- **Confirmação:** em um segundo banco descartável (`garra_t141_limpo`), `test_gabarito.py` deu 6 passed; depois `test_vistoria_cautelar_contexto.py` (13 passed) e `test_gabarito.py` de novo (6 passed). O arquivo limpa o que cria quando termina normalmente.
- **Classificação:** fragilidade de teste exposta pela interrupção; não é defeito do produto.
- **Correção proposta:** o teste deve verificar que os 15 sistemas do gabarito estão presentes e têm subsistemas, filtrando pelos nomes que `parse_gabarito` devolve, em vez de exigir que a tabela inteira tenha 15 linhas.

### 2. `test_rfo_contexto.py` (erro de coleta no host)

- **Erro:** `OSError: cannot load library 'libpango-1.0-0': error 0x7e`.
- **Classificação:** ambiente.
- **Correção proposta:** importar o WeasyPrint só nos testes que renderizam, com `skip`, como já faz `test_ltip_pipeline.py`. Assim os demais testes do arquivo rodam no Windows.

### 3. Lentidão no Windows (não é falha de teste)

- **Correção proposta:** em `04_backend/.env.example`, usar `127.0.0.1` em `POSTGRES_HOST` e `MINIO_HOST` (hoje `localhost`, linhas 38 e 47), ou ao menos anotar o motivo no README. Vale conferir também os `.env` locais.

## Avisos sem falha

`test_golive_boot.py` e `test_seguranca.py` passaram, mas emitiram `RuntimeWarning` de corrotina nunca aguardada (`never awaited`). Não foi investigado.

## Limpeza

- Removidos: bucket `garra-t141-suite` (17 objetos) e bancos `garra_t141_suite` e `garra_t141_limpo`.
- Depois da limpeza, a lista de bancos é igual à inicial e resta só o bucket `relatorios-prediais`.
- Os containers criados usaram `--rm`; nenhum ficou. Containers que já existiam não foram parados nem removidos, e nenhuma imagem foi apagada.
- O banco de desenvolvimento `garra_engenharia` não foi usado. A tarefa pediu banco descartável, em vez do `garra_engenharia_test` da regra 6 do `BACKLOG.md`.

Frontend não foi tocado; `npm run lint` e `npm run build` não se aplicam.

## Para o fechamento de lote

- **T141 / T136:** o critério de 100% dos arquivos foi atendido.
- **R-14:** a suíte completa terminou em fatias, um processo por arquivo. Não foi testada como um único processo `pytest`; avaliar com isso em vista antes de encerrar o risco.
- **R-11:** o venv do host segue fora do `requirements.txt`. Proposta: recriá-lo a partir do arquivo, com Python 3.12.
- **Tarefas propostas:** correções 1, 2 e 3 acima, e investigar o `RuntimeWarning`.
- **Decisão proposta:** nenhuma.

## Cobertura por arquivo

`P` passed, `F` failed, `E` erro de coleta, `S` skipped, `X` xfailed. "—" indica que o arquivo não rodou no container.

| Arquivo (`04_backend/tests/`) | Host P | F | E | S | X | Container P / F / S |
|---|---:|---:|---:|---:|---:|---|
| `test_assinatura_storage_key.py` | 14 | 0 | 0 | 0 | 0 | — |
| `test_auth.py` | 8 | 0 | 0 | 0 | 0 | — |
| `test_avaliar_legenda_ia.py` | 31 | 0 | 0 | 0 | 0 | — |
| `test_brand_assets.py` | 20 | 0 | 0 | 0 | 0 | — |
| `test_chamadas_ia_resposta_null.py` | 4 | 0 | 0 | 0 | 0 | — |
| `test_config_postgres_ssl.py` | 5 | 0 | 0 | 0 | 0 | — |
| `test_contratos.py` | 6 | 0 | 0 | 0 | 0 | — |
| `test_deepseek_instrucao_json.py` | 7 | 0 | 0 | 0 | 0 | — |
| `test_edificacao_cidade_uf.py` | 37 | 0 | 0 | 0 | 0 | — |
| `test_edificacoes.py` | 7 | 0 | 0 | 0 | 0 | — |
| `test_exportar_dataset_legenda.py` | 7 | 0 | 0 | 0 | 0 | — |
| `test_foto_origem_enum.py` | 14 | 0 | 0 | 0 | 0 | — |
| `test_fotos.py` | 8 | 0 | 0 | 0 | 0 | — |
| `test_fotos_lacunas.py` | 27 | 0 | 0 | 0 | 0 | — |
| `test_fotos_storage_key_unico.py` | 2 | 0 | 0 | 0 | 0 | — |
| `test_gabarito.py` | 5 | 1 | 0 | 0 | 0 | — |
| `test_gabarito_embutido.py` | 4 | 0 | 0 | 0 | 0 | — |
| `test_golive_boot.py` | 15 | 0 | 0 | 0 | 0 | — |
| `test_health.py` | 1 | 0 | 0 | 0 | 0 | — |
| `test_imagem_truncada.py` | 2 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_aprovacao.py` | 6 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_contexto.py` | 12 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_deepseek.py` | 45 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_endpoints.py` | 14 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_limites.py` | 54 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_modelo.py` | 24 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_recuperacao.py` | 14 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_retry_after.py` | 2 | 0 | 0 | 0 | 0 | — |
| `test_legenda_ia_telemetria.py` | 14 | 0 | 0 | 0 | 0 | — |
| `test_legenda_relatorio.py` | 8 | 0 | 0 | 0 | 0 | — |
| `test_legenda_relatorio_ltip_rfip.py` | 9 | 0 | 0 | 2 | 0 | 11 / 0 / 0 |
| `test_legenda_relatorio_vistorias.py` | 8 | 0 | 0 | 2 | 0 | 10 / 0 / 0 |
| `test_limpar_chamadas_ia.py` | 9 | 0 | 0 | 0 | 0 | — |
| `test_ltip_docx_fotos.py` | 6 | 0 | 0 | 0 | 0 | — |
| `test_ltip_pipeline.py` | 13 | 0 | 0 | 2 | 0 | 15 / 0 / 0 |
| `test_ltip_rfip_contexto.py` | 16 | 0 | 0 | 0 | 0 | — |
| `test_ltip_templates.py` | 12 | 0 | 0 | 0 | 0 | — |
| `test_models.py` | 6 | 0 | 0 | 0 | 0 | — |
| `test_ocorrencias_dashboard.py` | 3 | 0 | 0 | 0 | 0 | — |
| `test_ocorrencias_prioridade.py` | 5 | 0 | 0 | 0 | 0 | — |
| `test_ocorrencias_regras.py` | 13 | 0 | 0 | 0 | 0 | — |
| `test_pipelines_url_fetcher.py` | 18 | 0 | 0 | 2 | 0 | 20 / 0 / 0 |
| `test_portal_cliente.py` | 7 | 0 | 0 | 0 | 0 | — |
| `test_portal_versoes_relatorio.py` | 18 | 0 | 0 | 0 | 0 | — |
| `test_prompt_ia_service.py` | 8 | 0 | 0 | 0 | 0 | — |
| `test_rbac_auxiliar.py` | 10 | 0 | 0 | 0 | 0 | — |
| `test_rbac_portal.py` | 4 | 0 | 0 | 0 | 0 | — |
| `test_relatorio_alerta_ia_rascunho.py` | 3 | 0 | 0 | 0 | 0 | — |
| `test_relatorio_conteudo.py` | 23 | 0 | 0 | 0 | 0 | — |
| `test_relatorio_orfaos.py` | 6 | 0 | 0 | 0 | 0 | — |
| `test_relatorio_unicidade.py` | 4 | 0 | 0 | 0 | 0 | — |
| `test_relatorios_emissao_generica.py` | 20 | 0 | 0 | 0 | 0 | — |
| `test_relatorios_rfo_api.py` | 13 | 0 | 0 | 0 | 0 | — |
| `test_responsaveis.py` | 6 | 0 | 0 | 0 | 0 | — |
| `test_responsaveis_update.py` | 11 | 0 | 0 | 0 | 0 | — |
| `test_rfip_pipeline.py` | 12 | 0 | 0 | 1 | 0 | 13 / 0 / 0 |
| `test_rfip_templates.py` | 15 | 0 | 0 | 0 | 0 | — |
| `test_rfo_art_execucao.py` | 13 | 0 | 0 | 0 | 0 | — |
| `test_rfo_contexto.py` | 0 | 0 | 1 | 0 | 0 | 7 / 0 / 0 |
| `test_rfo_templates.py` | 10 | 0 | 0 | 0 | 0 | — |
| `test_rfo_validacao_contexto.py` | 20 | 0 | 0 | 0 | 0 | — |
| `test_seed_demo.py` | 5 | 0 | 0 | 0 | 0 | — |
| `test_seed_prompt_legenda.py` | 19 | 0 | 0 | 0 | 0 | — |
| `test_seguranca.py` | 8 | 0 | 0 | 0 | 0 | — |
| `test_seguranca_legenda_ia.py` | 19 | 0 | 0 | 0 | 0 | — |
| `test_snapshot.py` | 11 | 0 | 0 | 0 | 0 | — |
| `test_storage.py` | 9 | 0 | 0 | 0 | 0 | — |
| `test_storage_legenda_ia.py` | 5 | 0 | 0 | 0 | 0 | — |
| `test_storage_local.py` | 13 | 0 | 0 | 0 | 0 | — |
| `test_visitas.py` | 6 | 0 | 0 | 0 | 0 | — |
| `test_visitas_lacunas.py` | 28 | 0 | 0 | 0 | 1 | — |
| `test_vistoria_cabecalho_raster.py` | 17 | 0 | 0 | 0 | 0 | — |
| `test_vistoria_cautelar_contexto.py` | 13 | 0 | 0 | 0 | 0 | — |
| `test_vistoria_cautelar_pipeline.py` | 8 | 0 | 0 | 1 | 0 | 9 / 0 / 0 |
| `test_vistoria_cautelar_templates.py` | 15 | 0 | 0 | 1 | 0 | 16 / 0 / 0 |
| `test_vistoria_residencial_contexto.py` | 17 | 0 | 0 | 0 | 0 | — |
| `test_vistoria_residencial_pipeline.py` | 8 | 0 | 0 | 1 | 0 | 9 / 0 / 0 |
| `test_vistoria_residencial_templates.py` | 20 | 0 | 0 | 1 | 0 | 21 / 0 / 0 |
