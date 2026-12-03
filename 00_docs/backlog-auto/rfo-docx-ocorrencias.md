# T175 · O DOCX do RFO imprime a descrição das ocorrências?

Origem: R-36 (00_docs/projeto/riscos.md). Papel: backend. Doc da tarefa: este arquivo.

## Resposta

**Não.** O DOCX do RFO (`04_backend/templates/rfo/rfo_template.docx`) não itera `ocorrencias`. A `descricao` de uma Ocorrencia estruturada não chega ao documento gerado. A lacuna é a mesma do PDF (R-36 / T174), e o teste de T175 a registra como xfail estrito.

## Evidência 1: template

Extraído `word/document.xml` do `.docx` com `zipfile` e buscadas as tags Jinja (`{{ }}`, `{% %}`, `{%tr %}`). Laços presentes:

- `{% for executor in executores %}` (`executor.razao_social`, `executor.art_execucao`)
- `{% for nbr in nbrs %}` (`nbr.codigo_nbr`, `nbr.descricao`)
- `{% for visita in visitas %}` com `{%tr for mo in visita.mao_obra %}` e `{%tr for medicao in visita.medicoes %}`; dentro, `visita.servicos_executados`, `visita.observacoes`, `visita.fotos_doc`

Não há `{% for ... ocorrencias %}`, nem `{%p for %}`, nem variável de ocorrência (`ocorrencia.*`, `descricao`). A seção de ocorrências do DOCX só imprime `visita.observacoes` (texto livre), como no PDF.

## Evidência 2: teste

Arquivo novo: `04_backend/tests/test_rfo_docx_ocorrencias.py`.

- Gera o DOCX com `rfo_pipeline.gerar_docx(contexto, {}, destino)` (docxtpl, sem banco, sem rede, sem WeasyPrint).
- Contexto sintético: uma visita com `observacoes` contendo `OBS-DOCX-UNICO-4410` e uma ocorrência com `descricao` contendo `DESC-DOCX-UNICO-7731`.
- Lê o texto com python-docx (parágrafos e células de tabela, inclusive aninhadas).
- `test_docx_do_rfo_imprime_observacao_livre_da_visita`: controle positivo. Passa, então a leitura enxerga o texto do contexto.
- `test_docx_do_rfo_imprime_descricao_da_ocorrencia`: `xfail(strict=True)` apontando R-36. Com `--runxfail` a falha é `AssertionError` na linha `assert MARCADOR_OCORRENCIA in texto_docx`, ou seja, o marcador está ausente do texto, não é erro de execução.

## Comandos e saída

Ambiente: Python 3.14.6, pytest 9.2.0, python-docx 1.2.0, docxtpl 0.20.2. Sem PostgreSQL (o teste não usa banco). Sem `pytest-timeout` instalado nesta máquina: o plugin não foi adicionado, e o teste leva ~5 s.

```
cd 04_backend
python -m pytest tests/test_rfo_docx_ocorrencias.py -v -p no:cacheprovider
  tests/test_rfo_docx_ocorrencias.py::test_docx_do_rfo_imprime_observacao_livre_da_visita PASSED
  tests/test_rfo_docx_ocorrencias.py::test_docx_do_rfo_imprime_descricao_da_ocorrencia XFAIL
  1 passed, 1 xfailed in 5.14s

python -m pytest tests/test_rfo_docx_ocorrencias.py::test_docx_do_rfo_imprime_descricao_da_ocorrencia --runxfail -q
  >  assert MARCADOR_OCORRENCIA in texto_docx
  1 failed

python -m ruff check tests/test_rfo_docx_ocorrencias.py
  All checks passed!
```

Não foram alterados templates, código de app, `01_output-context/` nem os documentos de gestão compartilhados.

## Recomendação (proposta, não decidida)

A decisão de incluir a seção de ocorrências estruturadas nos dois formatos é **humana (HT-09)**. Caminho proposto, para o revisor avaliar:

1. Acrescentar ao `rfo_template.html.j2` e ao `rfo_template.docx` um laço sobre `ocorrencias` que imprima `seq_numero`, `sistema`, `localizacao`, `situacao`, `classificacao` e `descricao`. Isso é alteração de template: deve passar por `build_rfo_templates` a partir de `templates/rfo/layout.json` (ADR-13/DEC-25) e não editar o derivado à mão. Os originais em `01_output-context/` não mudam.
2. Quando o laço existir, trocar o `xfail` do teste de DOCX (e o do PDF, T174) por teste normal. O xfail é estrito: passa a falhar de propósito, forçando a remoção da marca.
3. Atualizar R-36 no fechamento de lote.

## Para o fechamento de lote (00_docs/ fora deste worktree)

- `00_docs/projeto/riscos.md`: R-36 pode ser atualizado com a confirmação de que DOCX e PDF têm a mesma lacuna.
- `00_docs/projeto/decisoes.md`: decisão humana sobre a seção de ocorrências (HT-09), se tomada.
- `BACKLOG.md` / `backlog-tarefas.md` / `backlog-kanban.md`: marcar T175 como concluída pelo integrador.
