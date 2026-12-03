# PDF real do RFO em container (R-19)

- **Tarefa:** T174 · R-19 · **Papel:** backend · **Branch:** `worktree-backlog-T174`, sem push.
- **Origem:** [observação 2 da T170](suite-weasyprint-container.md): nenhum teste gerava o PDF real do RFO.
- **Mudança:** só o teste novo `04_backend/tests/test_rfo_pipeline_pdf.py`. Nenhum código de produção, template ou `01_output-context/` foi alterado.

## O que o teste faz

Chama `rfo_pipeline.gerar_pdf` (o caminho da emissão), sem mock do WeasyPrint, com contexto 100% sintético (2 visitas, 2 fotos JPEG/PNG geradas em memória com Pillow, 1 ocorrência no contexto). Sem banco e sem rede: as fotos vão pelo `url_fetcher` em memória (DEC-41). Sem as bibliotecas nativas, pula com o motivo (`OSError`), como `test_ltip_pipeline.py`. Texto extraído com `pypdf` (já em `requirements.txt`).

| Teste | Confere |
|---|---|
| `..._tem_cabecalho_e_paginas` | bytes começam com `%PDF`; ≥ 1 página; `n_paginas` e `tamanho_bytes` batem com o arquivo |
| `..._traz_identificadores_do_contexto` | edificação, contrato, fiscal, executora, observação da visita e as 2 legendas aparecem no texto |
| `..._embute_as_imagens` | ≥ 2 imagens nas páginas |
| `..._traz_descricao_da_ocorrencia_do_contexto` | **xfail estrito**, ver abaixo |

## Resultado

| Onde | Comando | Saída |
|---|---|---|
| Container `garra-t173-backend:dev` (`da856e6ce903`, com libharfbuzz-subset0), `--pull never`, worktree `:ro` em `/repo`, `-w /repo/04_backend`, `ENVIRONMENT=test`, `LEGENDA_IA_PROVEDOR=fake` | `python -m pytest tests/test_rfo_pipeline_pdf.py -p no:cacheprovider -q -rA` | **3 passed, 1 xfailed** em 17,9 s |
| Host Windows (`04_backend/.venv`) | mesmo pytest | **4 skipped** (`WeasyPrint indisponível ... (OSError)`) |
| Host | `ruff check .` | All checks passed |

Sem PostgreSQL: o conftest e o teste não precisaram de banco, então nenhum container de banco foi criado. Nenhum container ficou no ar (`--rm`).

## Defeito registrado (xfail estrito)

- **Trecho:** `04_backend/templates/rfo/rfo_template.html.j2`. O template só imprime `visita.observacoes_lista` sob "Ocorrências / Não Conformidades"; não há laço sobre `ocorrencias` do contexto.
- **Efeito:** `descricao` das ocorrências estruturadas (`rfo_contexto.montar_contexto_rfo`) não vai ao PDF; só o texto livre da visita.
- **Correção proposta (não aplicada, fora do escopo):** acrescentar ao template uma seção que itere `ocorrencias` (sistema, localização, descrição); depois remover o `xfail` do teste. Depende de decisão de produto: o layout do cliente (HT-09) pode não prever essa seção. Se for intencional, trocar o `xfail` por um teste que afirme a ausência.

## Limites

- PDF não conferido visualmente (HT-09 segue humano).
- Imagem de desenvolvimento; a do Render não foi usada.
- O texto do PDF foi extraído em linha única (espaços normalizados), então o teste não valida a ordem das seções.
