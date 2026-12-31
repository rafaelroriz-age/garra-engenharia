# Identificação do responsável no LTIP vem do cadastro

**Tarefa:** T208 · **Refs:** RF-06, RNF-03, DEC-25/ADR-13, DEC-33, OWASP A02 · **Contexto:** `00_docs/engenharia-mvp.md`

## Afirmações do enunciado conferidas no código

| Afirmação | Situação encontrada |
|---|---|
| `templates/ltip/layout.json` e o `.html.j2` trazem um responsável fixo | Confirmada: título, CREA, e-mail e telefone nas duas linhas do rodapé. O `ltip_template.docx` tinha o mesmo rodapé. |
| Capa e conclusão | Já usavam `fiscal.nome`, `fiscal.crea` e `fiscal.rnp`. A conclusão do PDF tinha o título "Eng. Civil" fixo. |
| Dado obrigatório ausente é barrado na emissão | Já resolvido: `CAMPOS_OBRIGATORIOS_LTIP` cobre `fiscal.nome` e `fiscal.crea` (422). Não mudou. |

A origem do problema era `ltip_layout_extractor.py`, que copiava o texto do rodapé do PDF do cliente para o `layout.json`. Sem corrigi-lo, a próxima extração traria os dados de volta.

## O que mudou (`04_backend`)

- **Extrator do LTIP:** as linhas do rodapé viram modelos Jinja2 (`MODELOS_RODAPE`); o texto medido é descartado.
- **`templates/ltip/`:** `layout.json` editado só em `rodape.linhas`; HTML e DOCX regerados por `python -m app.scripts.build_ltip_templates`. No DOCX, só `word/footer1.xml` mudou.
- **Rodapé (PDF e DOCX):** linha 1 = título e CREA; linha 2 = e-mail e telefone.
- **`ltip_pipeline.py`:** opcionais ausentes (título, RNP, e-mail, telefone) viram vazio e somem com o separador e a quebra de linha. O filtro `css_string` protege os valores do cadastro dentro da string CSS do rodapé.

Posição, fonte e margens não mudaram: o rodapé do PDF continua na mesma caixa `@bottom-center`, e o do DOCX no mesmo parágrafo. Sem e-mail e telefone, o rodapé fica com uma linha só.

## Outros templates

| Template | Situação |
|---|---|
| Vistoria Residencial | Sem dado pessoal, mas com o título "Eng. Civil" fixo na capa, no rodapé e na assinatura. **Corrigido** com `fiscal.titulo_profissional`, no gerador, no extrator, no HTML e no DOCX. |
| RFIP e Vistoria Cautelar | Já usavam o cadastro. |
| RFO | Já usa o cadastro. O endereço e o e-mail do cabeçalho são da empresa e ficaram. |
| `rfo_template.html.j2`, `rfo_benchmark_template.docx` e `contracts/` | Sem dado de responsável fixo. |

## Testes

Python 3.14 local, um processo por vez, PostgreSQL descartável (`localhost:55433`) com banco próprio, removido no fim.

- `ruff check .`: sem erros.
- `test_ltip_identificacao` (novo), `test_ltip_templates`, `test_ltip_pipeline`, `test_vistoria_residencial_pipeline` e `test_vistoria_residencial_templates`: **80 passed, 4 skipped**. Os 4 pulados precisam do WeasyPrint.
- `test_ltip_identificacao`, `test_ltip_rfip_contexto`, `test_vistoria_residencial_contexto` e `test_ltip_docx_fotos` juntos: **62 passed, 5 failed**. As 5 falhas são `There is no current event loop`, em `test_vistoria_residencial_contexto`. Elas se repetem no commit de partida, sem esta mudança, quando esse arquivo roda depois de `test_ltip_rfip_contexto`; sozinho, ele passa (17 passed).

O teste novo procura e-mail, telefone, CREA, CPF e "Eng. Civil" fixos nos cinco tipos de relatório (JSON, HTML e DOCX). Testes existentes ajustados: `test_ltip_templates` (o rodapé sintético usava um registro real; agora é fictício) e `test_vistoria_residencial_pipeline` (título vem do contexto).

**Não rodou:** PDF real com WeasyPrint, comparação visual e suíte completa (ficam para o CI), frontend (não tocado).

## Ressalvas

- **Cadastro:** responsável sem título profissional deixa de sair como "Eng. Civil"; o laudo mostra só o CREA. Antes de emitir, confira título, e-mail e telefone em Responsáveis.
- **Texto do título:** sai como está no cadastro. "Engenheiro Civil" substitui a abreviação "Eng. Civil" do modelo original, e a capa da Residencial fica mais larga.
- **Prefixo do CREA:** passou de "CREA-UF nº" para "CREA nº", como nos outros laudos; a UF vem do registro cadastrado.
- **RFIP, Cautelar e Residencial** ainda imprimem "—" para e-mail e telefone ausentes (DEC-33). Não mudou.
- **Dados antigos fora dos templates:** continuam no histórico do git, em documentos de `00_docs/`, em `seed_benchmark_rfo.py` e em alguns testes (`test_art_leitor`, `test_legenda_ia_recuperacao`). Fora do escopo desta tarefa.

## Para o fechamento de lote

- `engenharia-mvp.md`: retirar a identificação fixa do LTIP das pendências.
- `04_backend/README.md` (pipeline do LTIP): o rodapé vem do fiscal do contrato.
- Tarefa sugerida: trocar por dados fictícios o responsável de `seed_benchmark_rfo.py` e dos testes citados.
