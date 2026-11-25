# IA-03 / BL-34: golden set e harness de avaliação da legenda IA (T67, completada na T127)

Plano: `00_docs/ia/plano-deepseek.md` item 7. Contexto da entrada: `00_docs/backlog-auto/ia-contexto-legenda.md`
(`ContextoLegenda`). Risco de origem: R-18 (a T67 foi fechada só com o harness, sem golden set, respostas, testes nem Doc).

## O que existe agora

| Arquivo | Papel |
| --- | --- |
| `04_backend/app/scripts/extrair_golden_legenda.py` | **novo**: gera o golden set a partir do Relatório Fotográfico convertido |
| `04_backend/tests/fixtures/ia/golden_legenda.jsonl` | **novo**: 80 casos anonimizados (gerado pelo extrator, versionado) |
| `04_backend/tests/fixtures/ia/respostas/sintetico.jsonl` | **novo**: 5 respostas da API feitas à mão, para o replay rodar sem chave |
| `04_backend/app/scripts/avaliar_legenda_ia.py` | harness (T67), corrigido nesta tarefa (ver «Correções no harness») |
| `04_backend/tests/test_avaliar_legenda_ia.py` | **novo**: 31 testes, todos offline e sem banco |

## Como gerar e rodar (a partir de `04_backend`, com o venv)

```bash
# 1) (Re)gerar o golden set: lê 00_docs/convertidos (somente leitura), escreve tests/fixtures/ia/golden_legenda.jsonl
python -m app.scripts.extrair_golden_legenda                # padrão: --max 80
python -m app.scripts.extrair_golden_legenda --max 200 --saida /tmp/golden_grande.jsonl

# 2) Replay offline (CI): sem argumentos usa o rótulo «sintetico» (respostas versionadas)
python -m app.scripts.avaliar_legenda_ia --modo replay --saida /tmp/resumos
python -m app.scripts.avaliar_legenda_ia --modo replay --preco-hit 0.07 --preco-miss 0.27 --preco-saida 1.10

# 3) Live (paga; exige DEEPSEEK_API_KEY): grava tests/fixtures/ia/respostas/<rotulo>.jsonl e depois avalia
python -m app.scripts.avaliar_legenda_ia --modo live --rotulo baseline --prompt ativo --limite 20
python -m app.scripts.avaliar_legenda_ia --modo live --rotulo compacto --prompt prompts/compacto.txt
python -m app.scripts.avaliar_legenda_ia --modo live --rotulo rag --prompt ativo --rag 3
# depois, para recalcular sem pagar de novo:
python -m app.scripts.avaliar_legenda_ia --modo replay --rotulo baseline
```

Opções do harness: `--modo replay|live`, `--rotulo` (padrão `sintetico` no replay e `baseline` no live; só `[A-Za-z0-9._-]`),
`--prompt <arquivo|ativo>` (live), `--limite N`, `--saida <dir>` (padrão `tests/fixtures/ia/resumos/`), `--golden`,
`--respostas <dir>`, `--sobrescrever` (live), `--rag K` (live, IA-05), `--preco-hit/--preco-miss/--preco-saida` (US$ por
1M de tokens). Sem os preços por argumento, usa `DEEPSEEK_PRECO_ENTRADA_CACHE_HIT_USD`,
`DEEPSEEK_PRECO_ENTRADA_CACHE_MISS_USD` e `DEEPSEEK_PRECO_SAIDA_USD` (as mesmas da telemetria, T68); faltando qualquer
um, o relatório traz só tokens. Erros de uso saem como `erro: ...` com código 2, sem traceback.

## Golden set

**Fonte**: aba «Relatório» do `Relatorio_Fotografico_de_Inspecao_Predial_..._Versao_Final.md` em `00_docs/convertidos/`
(tabela plana, uma linha por foto: G, U, T, pontuação, classificação, tipo, grau de risco, sistema, subsistema, localização,
observações técnicas). `01_output-context/` não foi lido.

**Complemento com o LTIP**: o LTIP convertido do mesmo empreendimento reproduz as mesmas observações técnicas, só que
quebradas em linhas de página de PDF e sem ligação confiável ao número da foto. Por isso ele não fornece uma legenda final
diferente. O extrator usa o LTIP só para confirmar a referência: `procedencia.confirmado_no_laudo = true` quando os primeiros
70 caracteres normalizados da observação aparecem no laudo. Os 80 casos estão confirmados.

**Números reais da fonte** (`python -m app.scripts.extrair_golden_legenda`):

| Etapa | Casos |
| --- | --- |
| Linhas de foto na tabela | 311 |
| Com grau de risco, classificação e pelo menos um termo técnico | 197 |
| Sem repetição de anotação/referência (ex.: «Fita de demarcação... som cavo» ×5) | 173 |
| Selecionados (`--max 80`, rodízio entre sistemas e graus) | **80** |

Ficaram de fora 114 linhas: sem grau de risco (`#N/A`/`0`), classificação «Não se Aplica» ou observação sem conteúdo
técnico (ex.: «Vista ampliada da área, conforme demonstrado na figura anterior»). Nenhum caso foi inventado: a fonte rende
até 173 casos legítimos, e a meta de ≥ 60 foi atingida.

Distribuição dos 80 casos: grau Crítico 22, Médio 31, Mínimo 27; 13 sistemas (Aberturas e Fechamentos 2, Acessibilidade 5,
Circulações 3, Cobertura e Telhamento 8, Elementos Estruturais Aparentes 8, Impermeabilização 7, Gás 5, Telecomunicação 7,
Revestimentos 7, Esquadrias 7, Incêndio 7, Elétrica 7, Hidrossanitários 7). Os sistemas com poucos casos (Aberturas,
Circulações) têm poucas fotos na fonte. A ordem do arquivo já intercala sistemas e graus, então `--limite N` também pega
uma amostra variada.

**Formato de cada linha** (`id` = `rf-foto-NNN`, o número da foto na fonte):

```json
{"id": "rf-foto-004",
 "procedencia": {"documento": "relatorio_fotografico_inspecao_predial", "foto": 4, "confirmado_no_laudo": true},
 "entrada": {"legenda_bruta": "calçada s/ sinalização tátil direcional e de alerta", "tipo_anomalia": "Endógena / De Planejamento",
             "sistema": "Acessibilidade", "subsistema": "Calçadas", "ambiente": "Calçada Frontal", "descricao": null,
             "gut_gravidade": 2.0, "gut_urgencia": 3.0, "gut_tendencia": 1.0, "grau_risco": "Mínimo",
             "nbrs": [{"codigo": "NBR 9050", "descricao": null}], "tipo_relatorio": "LTIP"},
 "esperado": {"legenda_referencia": "Calçada com ausência de sinalização tátil ... ABNT NBR 9050;", "grau_risco": "Mínimo",
              "tipo_anomalia": "Endógena / De Planejamento", "classificacao": "Anomalia / Falha",
              "termos_esperados": ["sinalização tátil", "NBR 9050"]}}
```

- `entrada` tem exatamente os campos de `ContextoLegenda` (o harness monta com `contexto_de_dict`); `nbrs` são as NBRs
  citadas na observação, no papel das NBRs do contrato; `tipo_relatorio` = `LTIP` (o relatório fotográfico é anexo do laudo).
- `legenda_bruta`: síntese **determinística** da observação, como anotação de campo. O extrator pega o primeiro trecho com
  termo de anomalia (senão, com termo técnico), tira a abertura protocolar («Constata-se a presença de», «Vista superior
  do»), corta antes de justificativas («em desacordo com», «comprometendo», «caracterizada por»), tira artigos, abrevia
  (`c/`, `s/`, `p/`, `pav`, `estac.`, `manut`, «ausência de» → «falta de»/`s/`) e põe em minúsculas, com no máximo 12 palavras.
- `termos_esperados`: até 5 termos do vocabulário técnico do extrator que aparecem **na legenda bruta e na referência** (a IA
  só pode preservar o que recebeu), em ordem de aparição na referência, mais até 2 NBRs citadas (que estão em `nbrs`).
  Todo caso tem ao menos um termo não-NBR.

**Anonimização** (no extrator e verificada nos testes): «Ap./Apto/Apartamento NNN» (inclusive «da Cobertura») vira
«unidade autônoma», «Sala do Síndico» é removida, o nome do empreendimento vira «[empreendimento]» e CPF/CNPJ/e-mail/telefone
passam por `limpar_dados_pessoais`. A procedência guarda só o tipo de documento e o nº da foto: nem nome de arquivo, nem
condomínio, nem endereço. O nome do arquivo-fonte aparece só no código (`FONTE_PADRAO` do extrator e `FONTES_GOLDEN` do
harness, que exclui a própria fonte do RAG no modo `--rag`).

## Respostas sintéticas (`respostas/sintetico.jsonl`)

Cinco registros no formato gravado pelo live (`id`, `rotulo`, `modelo`, `prompt_hash` fictício `000…`, `latencia_ms`,
`erro`, `corpo` = corpo bruto da API com `choices` e `usage`), escritos à mão para exercitar cada métrica:

| Caso | O que testa |
| --- | --- |
| `rf-foto-219` | legenda correta, termos 1/1, grau e origem (funcional) coerentes, `constatacao_direta` |
| `rf-foto-004` | 524 caracteres (passa de 481), sem a NBR 9050 (termos 1/2), `status_validacao` = `revisar` |
| `rf-foto-038` | diz «grau de risco médio» em caso Crítico e declara `tipo_anomalia` Endógena (esperado Funcional) |
| `rf-foto-194` | conteúdo JSON truncado: `json_valido` = false, tokens ainda contam |
| `rf-foto-204` | legenda boa com `hipotese_tecnica` e cache hit alto |

Saída do replay (preços de exemplo 0,07/0,27/1,10 US$/1M, só para conferir a conta; **não são os preços oficiais**,
que ficam para a tarefa humana IA-07):

```text
caso           json  tam <=481  termos  grau  tipo  dist  certeza
rf-foto-004     sim  524    não     1/2   sim   sim  0.61  constatacao_direta
rf-foto-219     sim  133    sim     1/1   sim   sim  0.52  constatacao_direta
rf-foto-194     não    -      -       -     -     -     -  JSON inválido ou sem legenda
rf-foto-038     sim  122    sim     2/2   não   não  0.69  indicio_tecnico
rf-foto-204     sim  139    sim     2/2   sim   sim  0.47  hipotese_tecnica
taxa_json_valido 0.80 · taxa_tamanho_ok 0.75 · cobertura_termos_media 0.875 · taxa_grau_risco_coerente 0.75
taxa_tipo_anomalia_coerente 0.75 · distancia_edicao_media 0.5716 · tokens entrada 5980 (hit 4224 / miss 1756), saída 346
taxa_cache_hit 0.7064 · custo_total_usd 0.0012 (0.00118…) · latencia_media_ms 914.86
```

## Definição das métricas

Por caso (a resposta passa por `DeepSeekLegendaIAClient._converter` → `sanear_resultado`, o mesmo caminho da produção):

| Métrica | Definição |
| --- | --- |
| `json_valido` | o conteúdo da mensagem é um objeto JSON com `legenda_sugerida` (ou `legenda_tecnica`) não vazia |
| `tamanho` / `tamanho_ok` | caracteres da legenda **antes** do corte do sistema (só limpeza de texto) / `tamanho ≤ 481` |
| `termos_presentes`, `termos_faltando`, `cobertura_termos` | termos de `termos_esperados` achados na legenda saneada / presentes ÷ esperados. Casamento sem acento, sem caixa, hífen = espaço, com radical simples para plural e gênero («infiltrações» ~ «infiltração») |
| `grau_risco_coerente` | `false` se a legenda cita («grau de risco X», «risco X», «risco classificado como X») ou o JSON declara (`grau_risco`) um grau diferente do esperado; `true` se não contradiz (não citar não penaliza); `null` sem gabarito |
| `tipo_anomalia_coerente` | `false` se a legenda (endógena/exógena; «anomalia/origem/natureza natural/funcional») ou o campo `tipo_anomalia` atribui origem fora das do tipo esperado |
| `distancia_edicao` | Levenshtein entre legenda e referência normalizadas ÷ tamanho da maior (0 = igual, 1 = nada em comum) |
| `nivel_certeza`, `status_validacao`, `n_alertas`, `n_pendencias` | como devolvidos/saneados pelo cliente |
| `tokens` | `entrada`, `hit`, `miss` (= entrada − hit quando a API não manda), `saida`, do `usage` |
| `custo_usd` | (hit·p_hit + miss·p_miss + saída·p_saída) / 1e6; `null` sem os 3 preços |

Agregado: `n_casos`, `n_erros`, `taxa_json_valido` (sobre todos); `taxa_tamanho_ok`, `tamanho_medio`,
`cobertura_termos_media`, `taxa_grau_risco_coerente`, `taxa_tipo_anomalia_coerente`, `distancia_edicao_media`/`_mediana` e
`nivel_certeza` (contagem) sobre as respostas válidas; `tokens_total`, `tokens_medios_por_caso`, `taxa_cache_hit`
(hit ÷ (hit+miss)), `custo_total_usd`, `custo_medio_por_legenda_usd` (média por chamada com `usage`, inclusive as que
devolveram JSON inválido, porque foram pagas) e `latencia_media_ms`.

**Saídas**: tabela no terminal e `<saida>/<rotulo>.resumo.json` com `rotulo`, `modo`, `golden` (arquivo, sha256, n_casos),
`respostas`, `prompt_hash`, `modelo`, `precos_usd_por_1m`, `limite_caracteres`, `n_golden_sem_resposta`, `agregado` e
`casos`. Rodadas com rótulos diferentes sobre o mesmo sha256 do golden são comparáveis (baseline × compacto × rag).

## Correções no harness (reveladas pelos testes)

1. **Preços**: o harness lia `DEEPSEEK_PRECO_ENTRADA_CACHE_HIT`/`_MISS`/`DEEPSEEK_PRECO_SAIDA`, mas a config e o
   `.env.example` (T68) usam o sufixo `_USD`. Assim, os preços do ambiente nunca eram achados. Agora usa os nomes `_USD`.
2. **Console Windows**: o cabeçalho da tabela (`≤481`) e a mensagem `--limite deve ser ≥ 1` quebravam com
   `UnicodeEncodeError` quando a saída é redirecionada (cp1252). Agora são `<=481` e `>= 1`, e um teste garante que a
   tabela codifica em cp1252.
3. **Replay sem argumentos**: o rótulo padrão era `baseline`, que não existe versionado, então
   `--modo replay` falhava com «Arquivo não encontrado». Agora o padrão é `sintetico` no replay e `baseline` no live.

## Testes e validação

- `pytest tests/test_avaliar_legenda_ia.py`: **31 passed** (sem rede e sem banco). Cobrem: normalização e termos;
  Levenshtein; grau e tipo coerentes (casos parametrizados); tokens e custo; preços pelas variáveis `_USD`;
  `avaliar_caso` com legenda boa, longa, JSON inválido, sem legenda e erro de rede; `agregar`; replay do arquivo
  sintético com os números acima, `--limite`, rótulo inválido ou inexistente e resposta fora do golden; live **sem chave
  aborta com código 2** e mensagem que cita `DEEPSEEK_API_KEY` e `--modo replay`, sem criar arquivo (com a rede
  bloqueada, parametrizado para `None`, `""` e só espaços); live com `httpx.MockTransport` grava o corpo bruto sem vazar
  a chave; golden válido (≥ 60, ids únicos, `ContextoLegenda` montável, 3 graus, ≥ 10 sistemas, termos presentes na
  referência e na bruta/NBRs); **golden e respostas sem padrão de dado pessoal** (nome do empreendimento, síndico,
  unidade, rua/avenida/CEP, CPF/CNPJ/CREA, e-mail, telefone, em chaves e valores); anonimização e síntese do extrator;
  regeneração do golden byte a byte igual ao versionado (pulada se a fonte convertida não estiver no checkout).
- `ruff check app/scripts/extrair_golden_legenda.py app/scripts/avaliar_legenda_ia.py tests/test_avaliar_legenda_ia.py`:
  **All checks passed!**; `ruff check .`: **All checks passed!**
- Suíte completa (`pytest`, banco `garra_engenharia_test` no PostgreSQL de 05_infra, `alembic upgrade head` antes):
  **não concluída**. A primeira tentativa parou na coleta: `tests/test_rfo_contexto.py` dá
  `OSError: cannot load library 'libpango-1.0-0'`, porque o WeasyPrint não acha as bibliotecas nativas neste PC. É um
  problema do ambiente local, anterior a esta tarefa. A segunda tentativa (`--continue-on-collection-errors`) foi
  interrompida pelo Claude Code por falta de memória do PC antes de imprimir o resultado e não foi repetida (orientação
  do lote). Esta tarefa não toca código usado pelos outros testes: só adiciona o extrator, as fixtures e o teste novo, e
  muda o harness, que é importado só pelo teste novo.
  **Ação humana**: rodar `pytest` completo no CI ou num ambiente com WeasyPrint e memória livre.
- Nenhuma chamada real à DeepSeek foi feita.

## Limitações

- **Referência humana única**: uma só legenda por foto (a do engenheiro que fez o relatório). Distância de edição alta não
  quer dizer legenda errada; use a distância para comparar rodadas, não como nota absoluta.
- **Legenda bruta sintetizada**, não colhida em campo: é derivada da própria referência por regras. Ela tende a facilitar
  a cobertura de termos e, em alguns casos, fica truncada ou pouco natural (ex.: rf-foto-217 «... da fiação elétrica
  c/ risco», rf-foto-103 «obstrução operacional e queda durante utilização»). Os erros de digitação da fonte
  («cirulação», «colpaso», «aoa estac.») foram mantidos na referência e na bruta: anotação de campo também tem erro.
- **Um só empreendimento** de origem: vocabulário e estilo de um único laudo; generalização para outros clientes não está
  medida.
- **Coerência por regex**: grau e origem só são checados quando citados com as formas reconhecidas; omitir o grau não
  penaliza. `tipo_anomalia` de falhas («De Planejamento», «Operacional») não tem origem, então qualquer origem citada conta
  como incoerente.
- **Termos por vocabulário fixo** (lista no extrator): termos fora da lista não são cobrados.
- O replay sintético valida o harness, não a qualidade do modelo: as métricas reais exigem uma rodada live com chave
  (ação humana, paga).
- Rodar o replay sem `--saida` grava em `tests/fixtures/ia/resumos/` (fica fora do commit; não há `.gitignore` para ela
  porque o arquivo não está no escopo da tarefa).

## Para o fechamento de lote

- R-18 (`00_docs/projeto/riscos.md`) pode ser encerrado: extrator, golden set (80 casos), respostas sintéticas, testes
  e Doc entregues.
- Proposta (não aplicada): incluir `04_backend/tests/fixtures/ia/resumos/` no `.gitignore` do backend.
- Próximo passo humano: rodada `--modo live --rotulo baseline` com a chave e os preços oficiais (IA-07), para ter a
  primeira linha de base real.
