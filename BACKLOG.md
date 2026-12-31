# Backlog executável — Garra Engenharia — Automação de Relatórios Prediais

Cada tarefa vira uma sessão em background do Claude Code. O bloco `Prompt` é copiável como está.
Comandos: `backlog-auto list`, `backlog-auto next`, `backlog-auto run`, `backlog-auto auto`. Manual: [00_docs/backlog-auto/BACKLOG-MANUAL.md](00_docs/backlog-auto/BACKLOG-MANUAL.md).

**Campos:** `Status` (todo, doing, done, blocked) · `Papel` (livre) · `Depende` (ids que precisam estar `done`, ou `—`) · `Ambiente` (veja `ambientes` em backlog.toml) · `Dificuldade` (baixa, media, alta: define modelo e teto de gasto) · `Toca` (arquivos/pastas que a tarefa escreve; tarefas com `Toca` sobreposto nunca rodam juntas) · `Doc` (onde registrar o resultado) · `Pronto` (critério verificável).

## Regra de pronto (vale para toda tarefa)

1. Com código: testes verdes, com testes novos para o que foi criado (`pytest` + `ruff check .` em `04_backend`; `npm run lint` + `npm run build` em `03_frontend`), como no checklist de `.github/pull_request_template.md`.
2. Registrar o resultado no doc indicado em `Doc` (fatos, números, caminhos, comandos e saída dos testes); decisão nova vai como proposta no `Doc`, não direto em `00_docs/projeto/decisoes.md`.
3. Em lote paralelo, **não editar este arquivo**: o status é atualizado por `backlog-auto`.
4. Nunca alterar nem apagar dados existentes; ler é livre (barreira configurada em `[guard]`).
5. Antes de qualquer outra coisa, rode `git merge --ff-only main` no worktree (ou `git merge main` se o ff falhar): o worktree pode nascer de `origin/main`, que está atrás da `main` local.
6. Testes do backend rodam no banco isolado `garra_engenharia_test` (já migrado), nunca no `garra_engenharia` de dev: em PowerShell `$env:POSTGRES_DB='garra_engenharia_test'`, em bash `export POSTGRES_DB=garra_engenharia_test`; rode `alembic upgrade head` nele antes do `pytest`. Use o venv `04_backend/.venv` (o `ruff` está instalado nele). O Docker fica em `C:/Program Files/Docker/Docker/resources/bin`.

## Fechamento de lote

Rodar depois que um lote terminar, antes do próximo:

```text
Rode `git status` e `git log` para ver o que o último lote mudou. Para cada tarefa concluída, atualize a documentação do projeto com os fatos novos — status do item em 00_docs/projeto/backlog-tarefas.md e backlog-kanban.md, 00_docs/projeto/status.md, decisões propostas como DEC-XX em 00_docs/projeto/decisoes.md, riscos em riscos.md e o README da pasta tocada (04_backend/README.md, 03_frontend/README.md, 05_infra/README.md) — e confira se este backlog reflete os status reais (`backlog-auto list`). Não altere código.
```

---

## Bloco 0 — Preparo da documentação (automático)

Gerado por `backlog-auto preparo`. Enquanto estas tarefas não estiverem `done`, nenhuma outra é liberada.

### D01 · Mapear o sistema e seu objetivo
- **Status:** done
- **Fase:** preparo
- **Papel:** analista
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 00_docs/_preparo/01_sistema.md
- **Doc:** 00_docs/_preparo/01_sistema.md
- **Pronto:** `00_docs/_preparo/01_sistema.md` descreve objetivo, componentes, fluxo e como instalar, rodar e testar, com evidências.
- **Prompt:**
```text
Tarefa D01. Leia o sistema deste repositório (estrutura, código-fonte, configuração, testes, dependências, histórico do git) e escreva 00_docs/_preparo/01_sistema.md com: (1) objetivo do sistema e quem o usa; O dono declara o objetivo do sistema como: «Sistema web (PWA) da Garra Engenharia que automatiza a produção de relatórios técnicos de engenharia predial (RFO, LTIP e relatório fotográfico): o engenheiro registra edificações, contratos, visitas e ocorrências com fotos pelo celular e gera PDF e DOCX fiéis aos modelos do cliente, com classificação de anomalias (CMM/GUT), dashboard de saúde da edificação e portal do cliente.». Use-o como referência e aponte qualquer divergência com o que o código realmente faz. (2) entradas e saídas; (3) tabela de componentes (caminho → responsabilidade); (4) fluxo principal de dados ou de execução; (5) como instalar, rodar e testar (rode os testes se existirem e registre o resultado); (6) dependências e serviços externos; (7) riscos e lacunas visíveis no código. Escreva em português do Brasil. Só altere arquivos de documentação (nunca código-fonte, testes ou dados). O projeto pode já ter documentação ou regras de documentação sob qualquer nome (AGENTS.md, CLAUDE.md, LEIA-ME, CONTRIBUTING, índice, plano, guia, manual, pastas docs_* ou wiki): procure por conteúdo, não só pelo nome, e siga as convenções de pasta, formato e índice que encontrar. Não invente: cada afirmação precisa de um caminho de arquivo ou comando que você verificou. Onde não der para saber, escreva 'não determinado' em vez de supor. Siga a "Regra de pronto" do BACKLOG.md.
```

### D02 · Inventariar a documentação existente
- **Status:** done
- **Fase:** preparo
- **Papel:** analista
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 00_docs/_preparo/02_inventario.md
- **Doc:** 00_docs/_preparo/02_inventario.md
- **Pronto:** `00_docs/_preparo/02_inventario.md` lista todo documento existente ou declara explicitamente que não há nenhum.
- **Prompt:**
```text
Tarefa D02. Encontre toda a documentação que já existe no repositório: arquivos .md/.rst/.txt/.docx, READMEs em qualquer pasta, wiki, docstrings de módulo, cabeçalhos de scripts, notebooks com texto explicativo, AGENTS.md/CLAUDE.md. Escreva 00_docs/_preparo/02_inventario.md com uma tabela (caminho, tema, tamanho, data do último commit que o tocou via `git log -1 --format=%cs -- <arquivo>`, uma linha de resumo do que ele diz). Se não houver nenhuma documentação além do código, escreva exatamente 'Nenhuma documentação existente.' no topo. Não avalie a qualidade aqui (isso é a próxima etapa). Escreva em português do Brasil. Só altere arquivos de documentação (nunca código-fonte, testes ou dados). O projeto pode já ter documentação ou regras de documentação sob qualquer nome (AGENTS.md, CLAUDE.md, LEIA-ME, CONTRIBUTING, índice, plano, guia, manual, pastas docs_* ou wiki): procure por conteúdo, não só pelo nome, e siga as convenções de pasta, formato e índice que encontrar. Não invente: cada afirmação precisa de um caminho de arquivo ou comando que você verificou. Onde não der para saber, escreva 'não determinado' em vez de supor. Siga a "Regra de pronto" do BACKLOG.md.
```

### D03 · Classificar a documentação: efetiva ou refazer
- **Status:** done
- **Fase:** preparo
- **Papel:** analista
- **Depende:** D01, D02
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 00_docs/_preparo/03_classificacao.md
- **Doc:** 00_docs/_preparo/03_classificacao.md
- **Pronto:** `00_docs/_preparo/03_classificacao.md` dá um veredito com evidência para cada documento e lista o que criar e refazer.
- **Prompt:**
```text
Tarefa D03. Leia 00_docs/_preparo/01_sistema.md e 00_docs/_preparo/02_inventario.md e confronte cada documento com o código real. Dê a cada um um veredito: **efetiva** (correta, atual e cobre o seu tema: não será tocada), **parcial** (correta em parte; aponte as seções obsoletas ou faltantes) ou **refazer** (obsoleta, contradiz o código ou é vaga demais para ser útil). Critérios verificáveis: os caminhos e comandos citados existem e funcionam; os nomes batem com o código; o objetivo do sistema está dito; a data é compatível com as mudanças recentes no código. Cada veredito leva a evidência (arquivo e trecho). Depois liste as lacunas, isto é, documentos que deveriam existir e não existem (veredito **ausente**): no mínimo visão geral e objetivo, arquitetura, como instalar/rodar/testar, e, quando o projeto tiver, dicionário de dados, decisões e guia de contribuição. Se o inventário disser que não há documentação, todos os itens são **ausente**. Escreva 00_docs/_preparo/03_classificacao.md com a tabela de vereditos e, no fim, o 'Plano de ação': a lista exata de arquivos a criar e a refazer, cada um com o que deve conter. Escreva em português do Brasil. Só altere arquivos de documentação (nunca código-fonte, testes ou dados). O projeto pode já ter documentação ou regras de documentação sob qualquer nome (AGENTS.md, CLAUDE.md, LEIA-ME, CONTRIBUTING, índice, plano, guia, manual, pastas docs_* ou wiki): procure por conteúdo, não só pelo nome, e siga as convenções de pasta, formato e índice que encontrar. Não invente: cada afirmação precisa de um caminho de arquivo ou comando que você verificou. Onde não der para saber, escreva 'não determinado' em vez de supor. Siga a "Regra de pronto" do BACKLOG.md.
```

### D04 · Criar e refazer a documentação
- **Status:** done
- **Fase:** preparo
- **Papel:** analista
- **Depende:** D03
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 00_docs, README.md
- **Doc:** 00_docs/README.md
- **Pronto:** Todo item do plano de ação de 03_classificacao.md foi criado ou refeito; documentos efetivos ficaram intactos.
- **Prompt:**
```text
Tarefa D04. Execute o 'Plano de ação' de 00_docs/_preparo/03_classificacao.md. Crie os documentos **ausente** e refaça os **refazer** e **parcial** (nas parciais, preserve o que está correto). Não altere os **efetiva**, só acrescente link para eles no índice. Baseie-se em 00_docs/_preparo/01_sistema.md e no código. Ao substituir um documento, não deixe a versão antiga ao lado (o git guarda o histórico). Crie ou atualize um índice em 00_docs/README.md que liste todos os documentos com uma linha cada, e garanta que o README.md da raiz diga o objetivo do sistema e aponte para o índice. Escreva em português do Brasil. Só altere arquivos de documentação (nunca código-fonte, testes ou dados). O projeto pode já ter documentação ou regras de documentação sob qualquer nome (AGENTS.md, CLAUDE.md, LEIA-ME, CONTRIBUTING, índice, plano, guia, manual, pastas docs_* ou wiki): procure por conteúdo, não só pelo nome, e siga as convenções de pasta, formato e índice que encontrar. Não invente: cada afirmação precisa de um caminho de arquivo ou comando que você verificou. Onde não der para saber, escreva 'não determinado' em vez de supor. Siga a "Regra de pronto" do BACKLOG.md.
```

### D05 · Verificar a documentação contra o código
- **Status:** done
- **Fase:** preparo
- **Papel:** analista
- **Depende:** D04
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 00_docs, 00_docs/_preparo/04_relatorio.md, README.md
- **Doc:** 00_docs/_preparo/04_relatorio.md
- **Pronto:** `00_docs/_preparo/04_relatorio.md` confirma que a documentação final bate com o código e lista o que sobrou.
- **Prompt:**
```text
Tarefa D05. Confira a documentação final contra o código: abra cada caminho citado, siga cada link relativo, rode os comandos documentados que forem seguros (instalar, testar, ajuda do CLI) e compare nomes de funções, parâmetros e configurações. Corrija direto o que estiver errado. Escreva 00_docs/_preparo/04_relatorio.md com: o veredito final de cada documento (todos devem ficar **efetiva**), o que foi corrigido nesta verificação e as pendências que exigem decisão humana (por exemplo objetivo inferido com confiança baixa). Escreva em português do Brasil. Só altere arquivos de documentação (nunca código-fonte, testes ou dados). O projeto pode já ter documentação ou regras de documentação sob qualquer nome (AGENTS.md, CLAUDE.md, LEIA-ME, CONTRIBUTING, índice, plano, guia, manual, pastas docs_* ou wiki): procure por conteúdo, não só pelo nome, e siga as convenções de pasta, formato e índice que encontrar. Não invente: cada afirmação precisa de um caminho de arquivo ou comando que você verificou. Onde não der para saber, escreva 'não determinado' em vez de supor. Siga a "Regra de pronto" do BACKLOG.md.
```

---

## Bloco A — Verificação do ambiente

### T01 · Diagnosticar o ambiente de desenvolvimento
- **Status:** done
- **Papel:** devops
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/diagnostico.md
- **Doc:** 00_docs/backlog-auto/diagnostico.md
- **Pronto:** `00_docs/backlog-auto/diagnostico.md` registra versões, serviços do `05_infra/docker-compose.yml` no ar e o resultado de `pytest` (04_backend) e de `npm run lint` (03_frontend), com a saída resumida.
- **Prompt:**
```text
Tarefa T01. Leia 04_backend/README.md, 03_frontend/README.md e 05_infra/README.md. Registre em 00_docs/backlog-auto/diagnostico.md: versões de Python, Node e Docker; se o PostgreSQL e o MinIO de 05_infra/docker-compose.yml estão no ar (`docker compose ps` a partir de 05_infra; não suba nem derrube serviços); o resultado de `pytest -q` e `ruff check .` a partir de 04_backend e de `npm run lint` a partir de 03_frontend (instale dependências só se faltarem). Não altere código. Siga a "Regra de pronto" do BACKLOG.md.
```

### T02 · Corrigir incompatibilidade pytest × pytest-asyncio no backend
- **Status:** done
- **Origem:** DEC-31
- **Papel:** backend
- **Depende:** T01
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/requirements.txt, 00_docs/backlog-auto/pytest-compat.md
- **Doc:** 00_docs/backlog-auto/pytest-compat.md
- **Pronto:** `pytest --collect-only -q` em 04_backend, usando um venv Python 3.12, coleta todos os testes sem INTERNALERROR. `requirements.txt` fixa uma combinação compatível de pytest e pytest-asyncio. O doc registra versões antes e depois e a saída da coleta.
- **Prompt:**
```text
Tarefa A (DEC-31 / risco R-11). Contexto: 00_docs/backlog-auto/diagnostico.md §3.1 mostra que `pytest -q` em 04_backend falha na coleta com `AttributeError: 'Package' object has no attribute 'obj'` em pytest_asyncio/plugin.py. A causa provável é pytest 9.2.0 combinado com pytest-asyncio 0.23.3. 04_backend/requirements.txt (linhas 41-42) aceita `pytest>=9.1.1,<10.0` e `pytest-asyncio>=0.23,<1.0`. Passos: (1) Use ou crie um venv Python 3.12 em 04_backend/.venv (por exemplo `uv venv --python 3.12 .venv`). O Python 3.14 do sistema não instala o pillow, então não o use. Instale `requirements.txt` nele. (2) Reproduza o erro com `python -m pytest --collect-only -q`. (3) Corrija com a menor mudança em 04_backend/requirements.txt. Prefira subir o pytest-asyncio para uma versão compatível com pytest 9, verificando qual versão resolve de fato. Se não resolver, fixe `pytest<9`. Não use `>=` aberto: fixe um intervalo estreito. (4) Rode `python -m pytest --collect-only -q`. Os testes de integração precisam de PostgreSQL em localhost:5433 e MinIO; Docker não existe nesta máquina, então registre que a suíte completa não rodou, sem inventar resultado. Rode também os testes que não dependem de banco, como test_health, test_brand_assets, test_rfo_templates e test_ltip_templates, e registre a saída resumida. (5) Registre em 00_docs/backlog-auto/pytest-compat.md as versões antes e depois, os comandos e as saídas, e proponha o texto de ajuste da DEC-31 como proposta no próprio doc. Não edite 00_docs/projeto/decisoes.md. Não altere nenhum outro arquivo. Siga a "Regra de pronto" do BACKLOG.md.
```

### T03 · Avaliar vulnerabilidades do npm audit no frontend
- **Status:** done
- **Origem:** DEC-31
- **Papel:** frontend
- **Depende:** T01
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/npm-audit.md
- **Doc:** 00_docs/backlog-auto/npm-audit.md
- **Pronto:** `00_docs/backlog-auto/npm-audit.md` classifica os 30 achados do `npm audit` (2 críticos, 11 altos, 17 moderados) como dependência direta ou transitiva, de produção ou de desenvolvimento. O doc diz quais têm correção sem breaking change e traz um plano priorizado. Nenhum arquivo de código ou de dependências foi alterado.
- **Prompt:**
```text
Tarefa B (T01 §4 item 5). Contexto: 00_docs/backlog-auto/diagnostico.md §3.3 relata que `npm ci` em 03_frontend reportou 30 vulnerabilidades (17 moderadas, 11 altas, 2 críticas) e não foram tratadas. Esta tarefa é só análise, sem alterar código nem package*.json. Passos: (1) Em 03_frontend, instale as dependências só se faltarem (`npm ci`). (2) Rode `npm audit --json` e `npm audit --omit=dev` e registre a contagem de cada um. (3) Para cada pacote vulnerável, indique a severidade, se a dependência é direta (em package.json) ou transitiva, se é de produção ou de dev, e se o `fix` disponível é breaking (`npm audit fix --dry-run`; nunca rode `npm audit fix` sem --dry-run e não toque em package.json nem package-lock.json). (4) Avalie a exposição real: uma vulnerabilidade só de build/lint (dev) pesa menos que uma em runtime do Next.js. Não invente exploração; baseie-se no texto do advisory. (5) Escreva 00_docs/backlog-auto/npm-audit.md em português, com uma tabela e um plano priorizado de correções, indicando quais exigem upgrade de major do Next.js, o que é decisão a tomar à parte. Registre também os comandos executados. Siga a "Regra de pronto" do BACKLOG.md.
```

### T04 · Configurar o ruff e limpar os 214 achados do backend
- **Status:** done
- **Origem:** DEC-31
- **Papel:** backend
- **Depende:** T02
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/pyproject.toml, 04_backend/ruff.toml, 04_backend/app, 04_backend/alembic, 04_backend/tests, 00_docs/backlog-auto/ruff.md
- **Doc:** 00_docs/backlog-auto/ruff.md
- **Pronto:** `ruff check .` em 04_backend sai com exit 0, com configuração do ruff versionada e justificada. Os F821 foram analisados e classificados (falso positivo de TYPE_CHECKING ou erro real). Nenhum `# noqa` global foi usado para esconder erro real. `pytest` roda como na tarefa A. Se o PostgreSQL de 05_infra estiver no ar, a suíte não regride; se não estiver, o doc registra que não rodou.
- **Prompt:**
```text
Tarefa C (DEC-31 / R-11). Contexto: 00_docs/backlog-auto/diagnostico.md §3.2: `ruff check .` em 04_backend dá 214 erros e não há configuração do ruff em 04_backend nem na raiz. Os erros são B008 (87, Depends em default de argumento, idiomático do FastAPI), F821 (38, nomes de relacionamento em app/models/), I001 (36), UP007 (18), UP017 (8), F401 (7), UP035 (6), B905 (4), RUF007 (2), RUF022 (2), RUF100 (2), F541 (1), RUF003, RUF005 e UP046 (1 cada). O CI (.github/workflows/ci.yml) roda `pip install ruff` e `ruff check .`. Antes de editar, leia a seção de lint de .github/pull_request_template.md e o step de ruff do ci.yml. Passos: (1) Use o venv Python 3.12 de 04_backend/.venv, criado conforme a tarefa A, e instale ruff nele. Registre a versão usada. (2) Descubra quais regras o projeto escolheu: procure `[tool.ruff]` ou ruff.toml em qualquer lugar e leia a documentação do backend. Se não houver nada, crie 04_backend/ruff.toml (não crie arquivos na raiz) com `extend-immutable-calls` para fastapi.Depends, fastapi.Query e fastapi.Security em vez de ignorar a B008 globalmente. Justifique cada ignore no próprio arquivo. (3) Investigue os F821 um a um: confirme se vêm de referências por string a classes importadas só sob TYPE_CHECKING (falso positivo, resolvido importando sob TYPE_CHECKING) ou de nome realmente inexistente (erro real, que você deve corrigir e relatar). Valide com `python -c 'import app.models'` e `alembic heads`. (4) Aplique `ruff check . --fix` apenas nas regras seguras e revise o diff, pois não pode mudar comportamento. Corrija à mão B905, RUF007, RUF003 e RUF005 conforme a regra. (5) Não modifique migrations já aplicadas além de ordenação de imports, se necessário; exclua alembic/versions do lint só se a mudança alterar semântica, e justifique. (6) Rode `ruff check .` (deve dar exit 0) e `pytest`. Os testes de integração exigem PostgreSQL em localhost:5433 (`docker compose ps` em 05_infra); se não estiver no ar, registre que não rodou em vez de inventar resultado. (7) Registre em 00_docs/backlog-auto/ruff.md a configuração adotada e o porquê, a tabela de F821 com o veredito de cada um, o antes/depois de erros por regra e os comandos executados. Proponha mudanças no ci.yml no doc; não as aplique. Siga a "Regra de pronto" do BACKLOG.md.
```

### T05 · Pipeline de renderização do LTIP (ltip_pipeline.py)
- **Status:** done
- **Origem:** BL-17
- **Papel:** backend
- **Depende:** T04
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/report_generator/ltip_pipeline.py, 04_backend/app/services/report_generator/__init__.py, 04_backend/tests/test_ltip_pipeline.py, 00_docs/backlog-auto/ltip-pipeline.md
- **Doc:** 00_docs/backlog-auto/ltip-pipeline.md
- **Pronto:** Existe `ltip_pipeline.py` equivalente ao `rfo_pipeline.py`, que renderiza PDF (WeasyPrint) e DOCX (docxtpl) a partir dos templates derivados de `templates/ltip/layout.json`. `tests/test_ltip_pipeline.py` tem testes novos que passam; os de PDF são pulados com motivo explícito quando o WeasyPrint não estiver disponível. `pytest` e `ruff check .` em 04_backend estão verdes, ou o doc registra o que não rodou e por quê.
- **Prompt:**
```text
Tarefa D (BL-17, pendência 'pipeline de renderização'). Contexto: BL-17 gerou os templates do LTIP em 04_backend/templates/ltip/ (layout.json, ltip_template.html.j2, ltip_template.docx) via app/scripts/build_ltip_templates.py, mas não o pipeline que os renderiza com dados. O equivalente do RFO existe em 04_backend/app/services/report_generator/rfo_pipeline.py, e seus testes em tests/test_rfo_templates.py. Leia esses arquivos, tests/test_ltip_templates.py e a arquitetura em 00_docs/arquitetura.md (ADR-13, seção do gerador de relatórios; leia só essa seção). Passos: (1) Estude a API pública do rfo_pipeline.py (entrada, saída, uso de storage, tratamento de fotos) e espelhe-a em ltip_pipeline.py, reaproveitando funções comuns por import em vez de copiar. Se precisar extrair código comum de rfo_pipeline.py, não o faça: está fora do escopo de `toca`, então duplique o mínimo e registre a sugestão de refatoração no doc. (2) O pipeline deve montar o contexto do template LTIP (capa, dados da edificação, ocorrências agrupadas por sistema, relatório fotográfico com 2 fichas por página, RN-11, rodapé do emitente) a partir dos campos que o template realmente usa; leia os placeholders do ltip_template.html.j2 e não invente campos. (3) Gere PDF via WeasyPrint e DOCX via docxtpl. O WeasyPrint não roda no Windows local; importe-o de forma preguiçosa e escreva os testes de PDF com `pytest.importorskip`/skip e motivo explícito. Os testes de DOCX devem rodar em qualquer lugar. Não dependa de 01_output-context/; use dados sintéticos como em test_ltip_templates.py. Nunca altere esse diretório. (4) Crie tests/test_ltip_pipeline.py com testes do contexto e do DOCX, e do PDF quando houver WeasyPrint. (5) Rode `pytest tests/test_ltip_pipeline.py tests/test_ltip_templates.py` e `ruff check .`. Os testes de integração geral exigem PostgreSQL em localhost:5433; se não estiver no ar, registre que não rodou. (6) Registre em 00_docs/backlog-auto/ltip-pipeline.md a API criada, os campos do contexto, o que ficou fora (conferência visual do PDF depende de HT-09) e os comandos com suas saídas. Siga a "Regra de pronto" do BACKLOG.md.
```

### T06 · Revisar regras de negócio e enums de Ocorrências (BL-14)
- **Status:** done
- **Origem:** BL-14
- **Papel:** backend
- **Depende:** T04
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/api/v1/ocorrencias.py, 04_backend/app/services/ocorrencia_service.py, 04_backend/app/schemas/ocorrencia.py, 04_backend/tests/test_ocorrencias_regras.py, 00_docs/backlog-auto/ocorrencias-revisao.md
- **Doc:** 00_docs/backlog-auto/ocorrencias-revisao.md
- **Pronto:** `00_docs/backlog-auto/ocorrencias-revisao.md` confronta o backend de Ocorrências com RF-04, RN-03, RN-05 e RN-10 e lista as lacunas encontradas. Cada lacuna corrigida tem teste novo em `tests/test_ocorrencias_regras.py`. `pytest tests/test_ocorrencias_dashboard.py tests/test_ocorrencias_prioridade.py tests/test_ocorrencias_regras.py` passa com PostgreSQL no ar, ou o doc registra que não rodou.
- **Prompt:**
```text
Tarefa E (BL-14, pendência 'revisão das regras de negócio/enum no backend'). Contexto: 00_docs/projeto/backlog-tarefas.md descreve BL-14 como parcial: existem 04_backend/app/api/v1/ocorrencias.py e a tela 03_frontend/app/inspecoes/[id]/ocorrencias/page.tsx, mas falta revisar as regras de negócio e os enums no backend. A BL-15 (Prioridade derivada do Grau de Risco, Prioridade 0 = não aplicável, migration d3b7c9e4f1a2) e a BL-16 (validação de intervalo 0 a 5) já estão concluídas; não as refaça. Leia só as seções de RF-04, RN-03, RN-05, RN-10 e DEC-29 em 00_docs/estudo-do-contexto.md e 00_docs/projeto/decisoes.md, além de ocorrencias.py, ocorrencia_service.py, app/schemas/ocorrencia.py, app/models/ocorrencia.py e dos testes test_ocorrencias_dashboard.py e test_ocorrencias_prioridade.py. Passos: (1) Monte no doc uma tabela com cada regra aplicável (classificação CMM/GUT, valores válidos de enums, sistema/subsistema/localização coerentes entre si, 'Não se Aplica' = prioridade 0, relação com Visita/Inspeção, permissões do perfil auxiliar) e marque se o backend a impõe, com caminho e linha. (2) Para cada lacuna real, escreva primeiro o teste que falha em tests/test_ocorrencias_regras.py e depois corrija o mínimo no service/schema/endpoint. Não crie migration nem altere models; se uma lacuna exigir isso, apenas registre-a no doc como proposta. Erros de domínio seguem o padrão RFC 7807 já existente (DomainError). (3) Não toque no frontend. (4) Rode `pytest tests/test_ocorrencias_dashboard.py tests/test_ocorrencias_prioridade.py tests/test_ocorrencias_regras.py` e `ruff check .` em 04_backend. Os testes exigem o PostgreSQL de 05_infra/docker-compose.yml em localhost:5433; se ele não estiver no ar, registre que não rodou e entregue só a análise e os testes escritos, sem inventar resultado. (5) Registre no doc as lacunas, as correções, os comandos e as saídas. Siga a "Regra de pronto" do BACKLOG.md.
```

### T07 · Aplicar npm audit fix sem --force nos 5 pacotes sem major do frontend
- **Status:** done
- **Origem:** DEC-32
- **Papel:** frontend
- **Depende:** T03
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/package-lock.json, 03_frontend/package.json, 00_docs/backlog-auto/npm-audit-fix.md
- **Doc:** 00_docs/backlog-auto/npm-audit-fix.md
- **Pronto:** `00_docs/backlog-auto/npm-audit-fix.md` registra a contagem do `npm audit` antes e depois e os pacotes atualizados. Foram corrigidos apenas os pacotes sem upgrade de major (brace-expansion, js-yaml, nanoid, postcss-selector-parser, source-map-js), sem `--force`. `npm run lint` e `npm run build` em 03_frontend passam. `next`, `fabric`, `react` e `eslint` ficaram nas mesmas versões major de antes.
- **Prompt:**
```text
Tarefa A (DEC-32, item 1 da decisão proposta). Contexto: 00_docs/backlog-auto/npm-audit.md (resultado da T03) classificou os 30 achados do `npm audit` em 03_frontend. DEC-32 em 00_docs/projeto/decisoes.md propõe rodar `npm audit fix` SEM `--force` nos 5 pacotes que têm correção sem major: brace-expansion, js-yaml, nanoid, postcss-selector-parser e source-map-js. Leia o npm-audit.md e a seção DEC-32 (só ela) antes de começar. Passos: (1) A partir de 03_frontend, rode `npm ci` se faltarem dependências, depois `npm audit --json` e `npm audit --omit=dev` e guarde as contagens 'antes' (por severidade). Anote também as versões instaladas de next, react, react-dom, fabric, eslint e eslint-config-next. (2) Rode `npm audit fix --dry-run` e leia o que seria alterado. Nunca use `--force`. Se o dry-run propuser qualquer upgrade de major ou downgrade de next, fabric, react, eslint ou eslint-config-next, NÃO aplique o fix global: atualize apenas os 5 pacotes citados com `npm update <pacote>` (ou `npm install <pacote>@<versão-corrigida> --save-exact` se o pacote for dependência direta) e registre o motivo. (3) Aplique a correção e confira com `git diff --stat` que só package-lock.json (e package.json, se algum dos 5 for dependência direta) mudaram. (4) Rode `npm audit` e `npm audit --omit=dev` de novo e registre as contagens 'depois'. (5) Rode `npm run lint` e `npm run build` em 03_frontend; ambos devem passar. Se o build falhar por causa da mudança, reverta com `git checkout -- package.json package-lock.json` e registre a falha no doc. (6) Escreva 00_docs/backlog-auto/npm-audit-fix.md em português: comandos executados com a saída resumida, tabela antes/depois por severidade e por pacote, versões antes/depois, o que continua pendente (upgrade do Next, fabric 7) e o status do lint/build. Não altere nenhum outro arquivo e não edite 00_docs/projeto/decisoes.md; qualquer decisão nova vai como proposta no doc. Siga a "Regra de pronto" do BACKLOG.md.
```

### T08 · Corrigir as lacunas L1–L7 de validação de Ocorrências (DEC-34)
- **Status:** done
- **Origem:** DEC-34
- **Papel:** backend
- **Depende:** T06
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/api/v1/ocorrencias.py, 04_backend/app/services/ocorrencia_service.py, 04_backend/app/schemas/ocorrencia.py, 04_backend/tests/test_ocorrencias_regras.py, 00_docs/backlog-auto/ocorrencias-correcoes.md
- **Doc:** 00_docs/backlog-auto/ocorrencias-correcoes.md
- **Pronto:** Cada lacuna L1 a L7 do documento de revisão tem correção aplicada, e os testes `test_lacuna_*` de `tests/test_ocorrencias_regras.py` passam com o PostgreSQL de 05_infra no ar. `pytest tests/test_ocorrencias_dashboard.py tests/test_ocorrencias_prioridade.py tests/test_ocorrencias_regras.py` e `ruff check .` em 04_backend estão verdes. Se o PostgreSQL não estiver no ar, o doc registra que os testes não rodaram e entrega só as correções com a análise. P1 a P4 continuam sem alteração e listadas como pendentes de decisão.
- **Prompt:**
```text
Tarefa B (DEC-34 / risco R-13, continuação da T06). Contexto: 00_docs/projeto/revisao-regras-ocorrencias.md (revisão da T06) e 00_docs/backlog-auto/ocorrencias-revisao.md listam 7 lacunas no backend de Ocorrências: L1 situação sem enum; L2 classificação sem enum; L3 sistema inexistente vira 500; L4 subsistema inexistente ou incoerente com o sistema vira 500; L5 inspeção inexistente vira 500; L6 `PUT` sobrescreve `inspecao_id` e `seq_numero`; L7 filtro `sistema_id` inválido vira 500. Os testes `test_lacuna_*` já existem em 04_backend/tests/test_ocorrencias_regras.py, mas nunca rodaram por falta de PostgreSQL. Leia o doc de revisão, a seção DEC-34 de 00_docs/projeto/decisoes.md e os arquivos 04_backend/app/api/v1/ocorrencias.py, app/services/ocorrencia_service.py, app/schemas/ocorrencia.py e app/models/ocorrencia.py. Passos: (1) Verifique se o PostgreSQL de 05_infra/docker-compose.yml está no ar (`docker compose ps` a partir de 05_infra; não suba nem derrube serviços). Rode a linha de base `pytest tests/test_ocorrencias_dashboard.py tests/test_ocorrencias_prioridade.py tests/test_ocorrencias_regras.py` a partir de 04_backend e registre quais `test_lacuna_*` falham. Se o banco não estiver no ar, registre isso e siga só com a análise estática. (2) Corrija o mínimo para cada lacuna: valide os enums com `DomainError` (RFC 7807, padrão que já existe, 422) usando os valores de RN-03 e do modelo; cheque existência de sistema, subsistema (e pertencimento ao sistema) e inspeção com `NotFoundError`/`DomainError`; exclua `inspecao_id` e `seq_numero` do `PUT`; tipe `sistema_id` do filtro como UUID. Se algum teste `test_lacuna_*` estiver errado em relação à regra, corrija o teste e explique no doc. (3) NÃO resolva P1 a P4 (restringir ocorrência a Inspeção LTIP, auxiliar excluir, enums no banco, autoria de `prioridade_ajustada_*`): são decisões do dono e P3 exigiria migration. Não crie migration, não altere models e não toque no frontend. (4) Mantenha o comportamento de BL-15 (derivação da prioridade pelo Grau de Risco, prioridade 0 = não aplicável) e de BL-16 (intervalo 0 a 5): os testes dessas tarefas precisam continuar verdes. (5) Rode os três arquivos de teste e `ruff check .` em 04_backend; não relate resultado que não rodou. (6) Escreva 00_docs/backlog-auto/ocorrencias-correcoes.md com: tabela L1 a L7 (antes, depois, arquivo e linha, teste), P1 a P4 como pendentes, comandos e saídas. Não edite 00_docs/projeto/decisoes.md nem o revisao-regras-ocorrencias.md. Siga a "Regra de pronto" do BACKLOG.md.
```

### T09 · Templates PDF/DOCX da Vistoria Cautelar de Recebimento a partir do PDF original
- **Status:** done
- **Origem:** DEC-25
- **Papel:** backend
- **Depende:** T04
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 04_backend/templates/vistoria_cautelar, 04_backend/app/scripts/vistoria_cautelar_layout_extractor.py, 04_backend/app/scripts/build_vistoria_cautelar_templates.py, 04_backend/tests/test_vistoria_cautelar_templates.py, 00_docs/backlog-auto/vistoria-cautelar-templates.md
- **Doc:** 00_docs/backlog-auto/vistoria-cautelar-templates.md
- **Pronto:** Existem `04_backend/templates/vistoria_cautelar/layout.json` (só geometria medida, sem dados pessoais do exemplar), `vistoria_cautelar_template.html.j2` e `vistoria_cautelar_template.docx`, gerados por `python -m app.scripts.build_vistoria_cautelar_templates`. Os dois templates derivam do mesmo `layout.json`. `tests/test_vistoria_cautelar_templates.py` roda sobre PDF sintético, sem `01_output-context/`, e passa. `pytest` desse arquivo e `ruff check .` em 04_backend estão verdes. O doc registra as medidas, o que ficou pendente e a conferência visual como pendência de HT-09.
- **Prompt:**
```text
Tarefa C (DEC-25 / ADR-13, fatia 'Vistoria Cautelar' do modelo incremental; mesmo método do LTIP em BL-17). Contexto: o original do cliente é o PDF `01_output-context/Laudo Técnico de Vistoria Cautelar de Recebimento - Reforma New York - V01.pdf`. NUNCA altere nem apague nada em 01_output-context/. O layout do LTIP já foi derivado assim: 04_backend/app/scripts/ltip_layout_extractor.py (pdfplumber) → 04_backend/templates/ltip/layout.json → app/scripts/build_ltip_templates.py → ltip_template.html.j2 (WeasyPrint) + ltip_template.docx (docxtpl), com 11 testes em 04_backend/tests/test_ltip_templates.py sobre um PDF sintético. Leia esses quatro arquivos antes de escrever qualquer coisa e leia a seção de ADR-13 em 00_docs/arquitetura.md (só ela) e as seções do §2 de 00_docs/projeto/status.md que descrevem os tipos de documento. Passos: (1) Crie app/scripts/vistoria_cautelar_layout_extractor.py espelhando o do LTIP: meça com pdfplumber o tamanho de página, margens, famílias e corpos tipográficos, cores dos cabeçalhos, estrutura de seções, grade de fotos, cabeçalho/rodapé e bloco de assinaturas. Reaproveite funções do extrator do LTIP por import quando possível, sem editá-lo. Mapeie também a ordem e os títulos das seções do laudo (extraia só os títulos fixos, não o conteúdo do caso). (2) O `layout.json` guarda APENAS geometria e rótulos fixos: descarte nomes de pessoas, CPF, CREA, e-mails, endereços e telefones do exemplar antes de gravar (OWASP A02); troque-os por placeholders Jinja2 nomeados. (3) Crie app/scripts/build_vistoria_cautelar_templates.py que gera, de forma determinística e só a partir do layout.json, o .html.j2 e o .docx em 04_backend/templates/vistoria_cautelar/. Use a marca de 04_backend/templates/assets/ como o LTIP faz. (4) Crie tests/test_vistoria_cautelar_templates.py com um PDF sintético gerado no próprio teste (não leia 01_output-context/): teste o extrator, o JSON sem dados pessoais, a presença dos placeholders nos dois templates e que PDF e DOCX derivam do mesmo layout. Testes que exigem WeasyPrint usam skip com motivo explícito, pois ele não roda no Windows local. (5) Rode `pytest tests/test_vistoria_cautelar_templates.py` e `ruff check .` a partir de 04_backend. Este arquivo não exige banco; não rode a suíte completa de integração. (6) Escreva 00_docs/backlog-auto/vistoria-cautelar-templates.md: medidas obtidas, seções mapeadas, lista de placeholders, comandos e saídas, pendências (conferência visual do PDF depende de HT-09; pipeline de renderização é tarefa à parte, como o ltip_pipeline.py). Não toque em outros templates nem na pasta do LTIP e do RFO. Siga a "Regra de pronto" do BACKLOG.md.
```

### T10 · Templates PDF/DOCX da Vistoria de Imóvel Residencial a partir do PDF original
- **Status:** done
- **Origem:** DEC-25
- **Papel:** backend
- **Depende:** T04
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 04_backend/templates/vistoria_residencial, 04_backend/app/scripts/vistoria_residencial_layout_extractor.py, 04_backend/app/scripts/build_vistoria_residencial_templates.py, 04_backend/tests/test_vistoria_residencial_templates.py, 00_docs/backlog-auto/vistoria-residencial-templates.md
- **Doc:** 00_docs/backlog-auto/vistoria-residencial-templates.md
- **Pronto:** Existem `04_backend/templates/vistoria_residencial/layout.json` (só geometria medida, sem dados pessoais do exemplar), `vistoria_residencial_template.html.j2` e `vistoria_residencial_template.docx`, gerados por `python -m app.scripts.build_vistoria_residencial_templates`. Os dois templates derivam do mesmo `layout.json`. `tests/test_vistoria_residencial_templates.py` roda sobre PDF sintético, sem `01_output-context/`, e passa. `pytest` desse arquivo e `ruff check .` em 04_backend estão verdes. O doc registra as medidas, o que ficou pendente e a conferência visual como pendência de HT-09.
- **Prompt:**
```text
Tarefa D (DEC-25 / ADR-13, fatia 'Vistoria Residencial' do modelo incremental; mesmo método do LTIP em BL-17). Contexto: o original do cliente é o PDF `01_output-context/Laudo Técnico de Vistoria de Imóvel Residencial - Ap. 1404.pdf`. NUNCA altere nem apague nada em 01_output-context/. O layout do LTIP já foi derivado assim: 04_backend/app/scripts/ltip_layout_extractor.py (pdfplumber) → 04_backend/templates/ltip/layout.json → app/scripts/build_ltip_templates.py → ltip_template.html.j2 (WeasyPrint) + ltip_template.docx (docxtpl), com 11 testes em 04_backend/tests/test_ltip_templates.py sobre um PDF sintético. Leia esses quatro arquivos antes de escrever qualquer coisa e leia a seção de ADR-13 em 00_docs/arquitetura.md (só ela) e as seções do §2 de 00_docs/projeto/status.md que descrevem os tipos de documento. Passos: (1) Crie app/scripts/vistoria_residencial_layout_extractor.py espelhando o do LTIP: meça com pdfplumber o tamanho de página, margens, famílias e corpos tipográficos, cores dos cabeçalhos, estrutura de seções, grade de fotos, cabeçalho/rodapé e bloco de assinaturas. Reaproveite funções do extrator do LTIP por import quando possível, sem editá-lo, e não importe nada da tarefa paralela da Vistoria Cautelar (arquivos ainda inexistentes). Mapeie a ordem e os títulos das seções do laudo (só títulos fixos, não o conteúdo do caso). (2) O `layout.json` guarda APENAS geometria e rótulos fixos: descarte nomes de pessoas, CPF, CREA, e-mails, endereços, número do apartamento e telefones do exemplar antes de gravar (OWASP A02); troque-os por placeholders Jinja2 nomeados. (3) Crie app/scripts/build_vistoria_residencial_templates.py que gera, de forma determinística e só a partir do layout.json, o .html.j2 e o .docx em 04_backend/templates/vistoria_residencial/. Use a marca de 04_backend/templates/assets/ como o LTIP faz. (4) Crie tests/test_vistoria_residencial_templates.py com um PDF sintético gerado no próprio teste (não leia 01_output-context/): teste o extrator, o JSON sem dados pessoais, a presença dos placeholders nos dois templates e que PDF e DOCX derivam do mesmo layout. Testes que exigem WeasyPrint usam skip com motivo explícito, pois ele não roda no Windows local. (5) Rode `pytest tests/test_vistoria_residencial_templates.py` e `ruff check .` a partir de 04_backend. Este arquivo não exige banco; não rode a suíte completa de integração. (6) Escreva 00_docs/backlog-auto/vistoria-residencial-templates.md: medidas obtidas, seções mapeadas, lista de placeholders, comandos e saídas, pendências (conferência visual do PDF depende de HT-09; pipeline de renderização é tarefa à parte, como o ltip_pipeline.py). Não toque em outros templates nem na pasta do LTIP, do RFO e da Vistoria Cautelar. Siga a "Regra de pronto" do BACKLOG.md.
```

### T11 · Pipeline de renderização da Vistoria Cautelar (vistoria_cautelar_pipeline.py)
- **Status:** done
- **Origem:** DEC-35
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/vistoria_cautelar_pipeline.py, 04_backend/tests/test_vistoria_cautelar_pipeline.py, 00_docs/backlog-auto/vistoria-cautelar-pipeline.md
- **Doc:** 00_docs/backlog-auto/vistoria-cautelar-pipeline.md
- **Pronto:** O módulo vistoria_cautelar_pipeline.py expõe renderizar_html, gerar_pdf e gerar_docx, no mesmo formato de ltip_pipeline.py. Cada função consome os templates de templates/vistoria_cautelar/. test_vistoria_cautelar_pipeline.py cobre HTML, DOCX, campo vazio como '—' e foto ausente. pytest e ruff check . passam em 04_backend, e o teste de PDF roda no container Docker ou é registrado como não executado. O resultado está em 00_docs/backlog-auto/vistoria-cautelar-pipeline.md.
- **Prompt:**
```text
Contexto: T09 entregou o extrator, o layout.json e os templates PDF (WeasyPrint) e DOCX (docxtpl) da Vistoria Cautelar de Recebimento em 04_backend/templates/vistoria_cautelar/ (ver 00_docs/backlog-auto/vistoria-cautelar-templates.md e DEC-35). O pipeline de renderização ainda não existe. T05 fez isso para o LTIP; use 04_backend/app/services/report_generator/ltip_pipeline.py e 00_docs/backlog-auto/ltip-pipeline.md como modelo estrutural. Trabalhe em 04_backend/.

Tarefa: crie 04_backend/app/services/report_generator/vistoria_cautelar_pipeline.py com `renderizar_html(contexto, fotos_bytes) -> str`, `gerar_pdf(contexto, fotos_bytes, destino) -> dict` e `gerar_docx(contexto, fotos_bytes, destino, *, template_path=None) -> dict`. Siga as mesmas convenções do ltip_pipeline: Jinja2/docxtpl com autoescape, fotos como data URI no HTML, o módulo não acessa o MinIO (quem chama entrega `fotos_bytes` por `storage_key`), mesmas chaves de métricas, `KeyError` para foto referenciada e ausente, campos vazios como '—' (DEC-33). Descubra as variáveis do contexto lendo o template .html.j2 e o layout.json, e documente a tabela de campos no Doc.

Testes: crie 04_backend/tests/test_vistoria_cautelar_pipeline.py com contexto sintético, sem depender de 01_output-context/. O teste de PDF deve usar `pytest.importorskip` ou skip se o WeasyPrint não carregar no Windows. Rode no Docker quando possível (docker compose a partir de 05_infra/). Rode `pytest` e `ruff check .` em 04_backend. O PostgreSQL fica em localhost:5433. Se não estiver no ar, registre que não rodou em vez de inventar resultado.

Não altere os templates gerados (se achar defeito neles, registre no Doc como proposta). Não altere nem apague 01_output-context/. Siga a 'Regra de pronto' do BACKLOG.md: registre fatos, comandos e saída dos testes em 00_docs/backlog-auto/vistoria-cautelar-pipeline.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): pipeline de renderização da Vistoria Cautelar (DEC-35)` com `Refs DEC-35`. Não faça push.
```

### T12 · Pipeline de renderização da Vistoria de Imóvel Residencial (vistoria_residencial_pipeline.py)
- **Status:** done
- **Origem:** DEC-35
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/vistoria_residencial_pipeline.py, 04_backend/tests/test_vistoria_residencial_pipeline.py, 00_docs/backlog-auto/vistoria-residencial-pipeline.md
- **Doc:** 00_docs/backlog-auto/vistoria-residencial-pipeline.md
- **Pronto:** O módulo vistoria_residencial_pipeline.py expõe renderizar_html, gerar_pdf e gerar_docx, no mesmo formato de ltip_pipeline.py. Cada função consome os templates de templates/vistoria_residencial/. test_vistoria_residencial_pipeline.py cobre HTML, DOCX, campo vazio como '—' e foto ausente. pytest e ruff check . passam em 04_backend, e o teste de PDF roda no container Docker ou é registrado como não executado. O resultado está em 00_docs/backlog-auto/vistoria-residencial-pipeline.md.
- **Prompt:**
```text
Contexto: T10 entregou o extrator, o layout.json e os templates PDF (WeasyPrint) e DOCX (docxtpl) da Vistoria de Imóvel Residencial em 04_backend/templates/vistoria_residencial/ (ver 00_docs/backlog-auto/vistoria-residencial-templates.md e DEC-35). O pipeline de renderização ainda não existe. T05 fez isso para o LTIP; use 04_backend/app/services/report_generator/ltip_pipeline.py e 00_docs/backlog-auto/ltip-pipeline.md como modelo estrutural. Trabalhe em 04_backend/.

Tarefa: crie 04_backend/app/services/report_generator/vistoria_residencial_pipeline.py com `renderizar_html(contexto, fotos_bytes) -> str`, `gerar_pdf(contexto, fotos_bytes, destino) -> dict` e `gerar_docx(contexto, fotos_bytes, destino, *, template_path=None) -> dict`. Siga as mesmas convenções do ltip_pipeline: Jinja2/docxtpl com autoescape, fotos como data URI no HTML, o módulo não acessa o MinIO (quem chama entrega `fotos_bytes` por `storage_key`), mesmas chaves de métricas, `KeyError` para foto referenciada e ausente, campos vazios como '—' (DEC-33). Descubra as variáveis do contexto lendo o template .html.j2 e o layout.json, e documente a tabela de campos no Doc.

Testes: crie 04_backend/tests/test_vistoria_residencial_pipeline.py com contexto sintético, sem depender de 01_output-context/. O teste de PDF deve usar skip se o WeasyPrint não carregar no Windows. Rode no Docker quando possível (docker compose a partir de 05_infra/). Rode `pytest` e `ruff check .` em 04_backend. O PostgreSQL fica em localhost:5433. Se não estiver no ar, registre que não rodou em vez de inventar resultado.

Não altere os templates gerados (se achar defeito neles, registre no Doc como proposta). Não altere nem apague 01_output-context/. Siga a 'Regra de pronto' do BACKLOG.md: registre fatos, comandos e saída dos testes em 00_docs/backlog-auto/vistoria-residencial-pipeline.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): pipeline de renderização da Vistoria Residencial (DEC-35)` com `Refs DEC-35`. Não faça push.
```

### T13 · Extrator e templates PDF/DOCX do RFIP (planilha de 479 MB)
- **Status:** done
- **Origem:** BL-12
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 04_backend/app/scripts/rfip_layout_extractor.py, 04_backend/app/scripts/build_rfip_templates.py, 04_backend/templates/rfip/, 04_backend/tests/test_rfip_templates.py, 00_docs/backlog-auto/rfip-templates.md
- **Doc:** 00_docs/backlog-auto/rfip-templates.md
- **Pronto:** Existem templates/rfip/layout.json (só geometria e rótulos fixos), rfip_template.html.j2 e rfip_template.docx, todos gerados por build_rfip_templates.py a partir do mesmo layout.json. O extrator lê o xlsx em modo read_only/streaming. test_rfip_templates.py roda sobre uma planilha sintética, sem depender de 01_output-context/. pytest e ruff check . passam em 04_backend, ou o doc registra por que não rodaram. O resultado está em 00_docs/backlog-auto/rfip-templates.md.
- **Prompt:**
```text
Contexto: o RFIP (Relatório Fotográfico de Inspeção Predial) é o último dos 5 modelos sem template. O original é a planilha `Relatório Fotográfico de Inspeção Predial - CORTINA D'AMPAREZZO - Versão Final.xlsx` (~479 MB) em 01_output-context/. Nunca altere nem apague nada em 01_output-context/. O método é o ADR-13/DEC-25 (00_docs/arquitetura.md): medir o layout do original, gravá-lo em layout.json e derivar dele o .html.j2 (WeasyPrint) e o .docx (docxtpl), de modo que PDF e DOCX nunca divirjam. Referências de implementação: 04_backend/app/scripts/rfo_layout_extractor.py e build_rfo_templates.py (origem planilha, openpyxl) e os scripts equivalentes da Vistoria Cautelar (origem PDF), descritos em 00_docs/backlog-auto/vistoria-cautelar-templates.md. Leia também DEC-35 em 00_docs/projeto/decisoes.md: o layout.json guarda só geometria e rótulos fixos. Descarte nomes, CPF, e-mails e outros valores preenchidos do exemplar do cliente antes de gravar qualquer coisa no Git (OWASP A02). Trabalhe em 04_backend/.

Passos:
1. Escreva app/scripts/rfip_layout_extractor.py usando openpyxl com `read_only=True` (streaming). Não carregue o arquivo inteiro na memória e não extraia as imagens embutidas. Extraia dimensões de página, margens, tipografia, cores, grade fotográfica e rótulos fixos, medidos do original. Limite o trabalho às primeiras planilhas/linhas necessárias e documente o tempo e o pico de memória observados.
2. Grave 04_backend/templates/rfip/layout.json. Escreva build_rfip_templates.py, que gera rfip_template.html.j2 e rfip_template.docx do mesmo layout.json em um único comando (`python -m app.scripts.build_rfip_templates`).
3. Testes em 04_backend/tests/test_rfip_templates.py usando uma planilha SINTÉTICA criada no teste (tmp_path), sem depender de 01_output-context/. Cubra: o extrator lê em read_only, o layout.json não contém dado pessoal, o HTML e o DOCX derivam do mesmo layout.json, o .j2 compila e o DOCX abre com docxtpl.
4. Se o original não puder ser lido (arquivo ausente, memória insuficiente), registre o motivo no Doc e entregue o extrator e os testes sintéticos, sem inventar medidas.
5. Rode `pytest` e `ruff check .` em 04_backend. O PostgreSQL fica em localhost:5433. Se não estiver no ar, registre que não rodou em vez de inventar resultado.

Siga a 'Regra de pronto' do BACKLOG.md: registre fatos, números, comandos e saída dos testes em 00_docs/backlog-auto/rfip-templates.md, com decisões propostas como proposta. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): extrator e templates do RFIP pelo método do ADR-13 (BL-12)` com `Refs BL-12`. Não faça push.
```

### T39 · Tornar o lint (ruff) bloqueante no CI
- **Status:** done
- **Origem:** BL-26
- **Papel:** devops
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** .github/workflows/ci.yml, 00_docs/backlog-auto/ci-lint-bloqueante.md
- **Doc:** 00_docs/backlog-auto/ci-lint-bloqueante.md
- **Pronto:** No passo «Lint (ruff)» de `.github/workflows/ci.yml` não há mais `continue-on-error: true` nem o comentário «Lint ainda não é bloqueante». A versão do ruff está fixada com a mesma versão registrada em `04_backend/ruff.toml` ou no doc `00_docs/backlog-auto/ruff.md`. `ruff check .` em `04_backend` sai com exit 0, e o YAML é válido (`python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"`). O doc registra o antes e o depois do trecho alterado, e diz explicitamente que o CI real não foi executado aqui.
- **Prompt:**
```text
Tarefa (BL-26, proposta da T04). Contexto: `00_docs/backlog-auto/ruff.md` (seção de propostas, perto da linha 95) propõe, para `.github/workflows/ci.yml`, remover `continue-on-error: true` do passo «Lint (ruff)» e o comentário «Lint ainda não é bloqueante», e fixar a versão do ruff para o resultado ser reprodutível. A T04 deixou `ruff check .` limpo em `04_backend` com a configuração versionada em `04_backend/ruff.toml`. Hoje o `ci.yml` tem `pip install ruff` (sem versão) perto da linha 77 e `continue-on-error: true` nas linhas ~83 e ~109.

Passos: (1) Leia `00_docs/backlog-auto/ruff.md` e `.github/workflows/ci.yml` inteiro, e `.github/pull_request_template.md`. (2) Descubra a versão de ruff usada na T04 (consulte o ruff.md; confirme com `ruff --version` a partir de `04_backend`, usando `04_backend/.venv` se existir). Fixe essa versão exata no `pip install` do passo de lint. (3) No passo «Lint (ruff)» remova `continue-on-error: true` e o comentário que diz que o lint não é bloqueante. Altere SÓ esse passo. O `continue-on-error: true` da linha ~109 pertence a outro passo: leia-o, explique no doc do que se trata e deixe como está, a menos que seja evidentemente o mesmo lint do backend duplicado. (4) Rode `ruff check .` a partir de `04_backend` e confirme exit 0. Se acusar erros, NÃO corrija código nesta tarefa: registre os erros no doc e mantenha o passo bloqueante apenas se o resultado for limpo; caso contrário, reverta a edição do CI e registre o motivo. (5) Valide o YAML com `python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` (a partir da raiz do repositório). (6) Registre em `00_docs/backlog-auto/ci-lint-bloqueante.md`: trecho antes/depois, versão fixada, comandos e saídas, e a observação de que o workflow não foi executado no GitHub. Não altere `04_backend/requirements.txt` nem nenhum outro workflow. Não edite `00_docs/projeto/*`. Commit: `ci: torna o lint do backend bloqueante (BL-26)` com rodapé `Refs BL-26`. Não faça push. Siga a «Regra de pronto» do BACKLOG.md.
```

### T41 · Testes E2E (API mockada) do Portal do Cliente
- **Status:** done
- **Origem:** BL-32
- **Papel:** frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/e2e/portal.spec.ts, 00_docs/backlog-auto/portal-e2e.md
- **Doc:** 00_docs/backlog-auto/portal-e2e.md
- **Pronto:** Existe `03_frontend/e2e/portal.spec.ts` com testes Playwright e API mockada cobrindo: listagem de edificações do portal, dashboard/acompanhamento de uma edificação, listagem de documentos e download por URL pré-assinada (nunca a chave do storage), e redirecionamento/ocultação para perfil que não é `cliente`. Os testes passam com `npx playwright test e2e/portal.spec.ts`, e `npm run lint` e `npm run build` em `03_frontend` passam. O doc registra comandos, saídas e o que não foi coberto.
- **Prompt:**
```text
Tarefa (BL-32/BL-33 — o Portal do Cliente não tem teste E2E). Contexto: o Portal do Cliente está implementado em `03_frontend/app/portal/page.tsx` e `03_frontend/app/portal/documentos/page.tsx`, com navegação em `03_frontend/components/layout/nav-items.ts`; o backend correspondente é `04_backend/app/api/v1/portal.py` (`GET /portal/edificacoes`, `/portal/edificacoes/{id}/dashboard`, `/acompanhamento`, `GET /portal/relatorios`, `GET /portal/relatorios/{id}/download/{formato}`, que devolve URL pré-assinada). Já existem specs com API mockada que servem de modelo de estilo: `03_frontend/e2e/legenda-ia.spec.ts`, `foto-origem.spec.ts`, `anotacao-legenda-ia.spec.ts` e o auxiliar `03_frontend/e2e/helpers.ts`; leia-os primeiro, e `03_frontend/playwright.config.ts`.

Passos: (1) Leia as duas páginas do portal, `lib/api-client.ts` (funções do portal), `lib/types.ts` e `lib/use-usuario-atual.ts` para descobrir os formatos exatos das respostas e como o perfil é obtido. Não invente campos: use os que o código consome. (2) Crie `03_frontend/e2e/portal.spec.ts` com API mockada via `page.route` (como nos specs existentes; nenhum backend real): (a) cliente vê a lista de edificações do portal; (b) abre o dashboard/acompanhamento de uma edificação e vê os números mockados; (c) a página de documentos lista relatórios e o clique em baixar chama o endpoint de download e usa a URL pré-assinada devolvida (assert que a chave do storage não aparece na interface); (d) estados vazio e de erro (404/403 do mock) mostram a mensagem esperada; (e) perfil `auditor` ou `auxiliar` não vê o item de navegação do portal, ou é redirecionado, conforme o código atual fizer (descreva o comportamento real; se o código não faz nada, registre como lacuna no doc em vez de alterar a UI). (3) Não altere código de produção; se um teste revelar defeito, marque o teste com `test.fixme` e descreva no doc. Não adicione dependências nem variáveis de ambiente. (4) Rode a partir de `03_frontend`: `npx playwright test e2e/portal.spec.ts`, `npm run lint` e `npm run build`. Se o navegador do Playwright não estiver instalado, rode `npx playwright install chromium` e registre. Não relate resultado que não rodou. (5) Registre em `00_docs/backlog-auto/portal-e2e.md`: cenários, comandos, saídas, lacunas. Não edite `00_docs/projeto/*`. Commit: `test(frontend): E2E do Portal do Cliente com API mockada (BL-32)` com `Refs BL-32`. Não faça push. Siga a «Regra de pronto» do BACKLOG.md.
```

### T42 · Verificar os scripts de backup e restore com comandos simulados
- **Status:** done
- **Origem:** BL-29
- **Papel:** devops
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 05_infra/backup, 00_docs/backlog-auto/backup-verificacao.md
- **Doc:** 00_docs/backlog-auto/backup-verificacao.md
- **Pronto:** Existe um teste de shell em `05_infra/backup/tests/` que roda `backup-db.sh` e `restore-db.sh` com `pg_dump`, `pg_restore`/`psql` e o cliente do MinIO substituídos por stubs no PATH, sem tocar em banco ou bucket reais, e verifica: dump válido antes da retenção apagar backups antigos, retenção preservada quando o dump falha, e o restore pedir confirmação explícita e gerar o dump `pre-restore`. `bash -n` passa nos dois scripts (e `shellcheck`, se instalado). O doc registra os comandos, saídas e qualquer defeito encontrado e corrigido.
- **Prompt:**
```text
Tarefa (BL-29 — scripts de backup nunca foram exercitados por teste automatizado). Contexto: `05_infra/backup/backup-db.sh` faz dump `pg_dump --format=custom` + espelho do bucket MinIO e só aplica retenção depois de um dump válido; `05_infra/backup/restore-db.sh` exige confirmação explícita e faz um dump `pre-restore` antes de restaurar. O cron sugerido está em `05_infra/README.md`. Esta tarefa NÃO usa banco nem MinIO reais e nunca deve rodar o restore contra dados existentes.

Passos: (1) Leia os dois scripts por inteiro, a seção de backup de `05_infra/README.md` e RNF-08 em `00_docs/estudo-do-contexto.md` (só essa seção). Anote quais comandos externos cada script chama (pg_dump, pg_restore, psql, mc/aws/rclone, docker exec etc.). (2) Rode `bash -n` em cada script e `shellcheck` se estiver instalado (registre se não estiver). (3) Crie `05_infra/backup/tests/test_backup_scripts.sh` (shell puro, sem dependência nova; pode usar um diretório temporário de `mktemp -d`) que coloca stubs dos comandos externos num diretório no início do PATH e variáveis de ambiente fictícias, e verifica: (a) backup feliz cria o arquivo de dump e executa a retenção só depois; (b) quando o stub de `pg_dump` falha ou produz arquivo vazio, o script sai com código ≠ 0 e NÃO apaga backups antigos (crie arquivos antigos falsos no diretório temporário); (c) restore sem a confirmação explícita aborta sem chamar `pg_restore`/`psql`; (d) restore com confirmação chama primeiro o dump `pre-restore`. Adapte-se ao que os scripts realmente fazem (nomes de variáveis, flags, formato da confirmação); não suponha. Use sempre diretórios temporários. (4) Se o teste revelar defeito real nos scripts, corrija o mínimo neles, mantendo o comportamento documentado, e descreva no doc. Se a correção mudar comportamento visível, registre-a como proposta em vez de aplicá-la. (5) Execute o teste (`bash 05_infra/backup/tests/test_backup_scripts.sh`) e registre a saída; no Windows use Git Bash. Não relate resultado que não rodou. (6) Registre em `00_docs/backlog-auto/backup-verificacao.md`: comandos externos mapeados, cenários, comandos, saídas, defeitos e propostas; destino externo do backup segue `[A ESCLARECER]` e fica fora. Não altere `.env`, nem crie pastas fora de `05_infra/backup/`. Não edite `00_docs/projeto/*`. Commit: `test(infra): verifica scripts de backup e restore com stubs (BL-29)` com `Refs BL-29`. Não faça push. Siga a «Regra de pronto» do BACKLOG.md.
```

### T43 · Zerar os 11 erros do ruff no backend e fixar a versão do ruff no CI
- **Status:** done
- **Origem:** DEC-46
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/ (somente os arquivos com achados do ruff, listados no Doc), .github/workflows/ci.yml, 00_docs/backlog-auto/lint-backend-limpeza.md
- **Doc:** 00_docs/backlog-auto/lint-backend-limpeza.md
- **Pronto:** `ruff check .` em 04_backend sai com código 0 e sem achados; `ci.yml` instala `ruff==0.17.3` (ou a versão que o ruff local reportar); nenhuma mudança de comportamento (os testes que já passavam continuam passando, ou o Doc registra que o PostgreSQL não estava no ar); o Doc lista cada arquivo corrigido e a regra (RUF001, I001, RUF043, RUF005).
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: a DEC-46 (00_docs/projeto/decisoes.md, proposta da T39) registra que `ruff check .` em 04_backend (config em 04_backend/ruff.toml) acusa 11 erros em arquivos criados depois da T04: 2 RUF001 (caracteres ambíguos), 4 I001 (imports desordenados), 2 RUF043 e 3 RUF005 (concatenação de listas). Passos: (1) em 04_backend, rode `ruff check .` e anote cada achado (a lista pode ter mudado; vale o que o ruff reportar). (2) Corrija: use `ruff check . --fix` apenas para I001 e outros fixes seguros; RUF005 e RUF043 corrija à mão preservando o comportamento (ex.: `[*a, x]` no lugar de `a + [x]`; string de `pytest.raises(match=...)` como raw string); RUF001 troque o caractere ambíguo pelo equivalente ASCII sem alterar o sentido de mensagens exibidas ao usuário (se estiver em texto pt-BR legítimo, prefira `# noqa: RUF001` com justificativa curta ao invés de mudar o texto). Não altere lógica, nem o `ruff.toml`, nem arquivos sem achado. (3) Em .github/workflows/ci.yml troque a instalação do ruff por versão fixa igual à do ruff local (`ruff --version`; a DEC-46 cita 0.17.3). NÃO remova `continue-on-error` do passo de lint: isso depende da aprovação da DEC-46 pelo dono. (4) Se o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) estiver no ar, rode `pytest` em 04_backend; se não, registre que não rodou. (5) Registre no Doc 00_docs/backlog-auto/lint-backend-limpeza.md: achados antes/depois, arquivos alterados, versão fixada, o que fica para o dono (remover continue-on-error, status check obrigatório). Não edite decisoes.md nem outros documentos de gestão. Commit em Conventional Commits, ex.: `chore(backend): zera achados do ruff e fixa versão no CI (DEC-46)` com rodapé `Refs DEC-46`. Nunca faça push.
```

### T44 · Restore: abortar quando o dump pre-restore falhar e aplicar retenção aos pre-restore-*
- **Status:** done
- **Origem:** DEC-45
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 05_infra/backup/restore-db.sh, 05_infra/backup/backup-db.sh (somente se a retenção morar nele), 05_infra/backup/tests/test_backup_scripts.sh, 00_docs/backlog-auto/restore-pre-restore.md
- **Doc:** 00_docs/backlog-auto/restore-pre-restore.md
- **Pronto:** `bash 05_infra/backup/tests/test_backup_scripts.sh` roda com stubs e passa: (a) `restore-db.sh` sai com código ≠ 0 e NÃO chama `pg_restore` quando o dump `pre-restore` falha ou sai vazio; (b) `FORCAR_SEM_PRE_RESTORE=1` permite seguir, com aviso explícito; (c) arquivos `pre-restore-*.dump` mais antigos que a retenção são removidos e os recentes permanecem; o bloco INFO do teste que documentava o problema virou asserção; o Doc descreve o novo comportamento.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro DevOps (.github/agents/devops.agent.md). Contexto: a DEC-45 (00_docs/projeto/decisoes.md, proposta da T42, ainda aguardando aprovação do dono) aponta que 05_infra/backup/restore-db.sh termina o dump `pre-restore` com `|| true`: se ele falhar ou sair vazio, o script diz «Estado anterior salvo» e executa `pg_restore --clean`, destruindo o banco sem rede de segurança; além disso os `pre-restore-*.dump` nunca expiram. O teste com stubs está em 05_infra/backup/tests/test_backup_scripts.sh (45 verificações; leia como os stubs de pg_dump/pg_restore/psql/cliente do MinIO funcionam e o bloco INFO que registra o problema). Implemente a decisão proposta: (1) abortar com exit ≠ 0, antes de qualquer `pg_restore`, se o dump `pre-restore` falhar ou tiver tamanho zero, com a mensagem clara; a variável `FORCAR_SEM_PRE_RESTORE=1` ignora a checagem de forma explícita, emitindo aviso. (2) incluir os `pre-restore-*.dump` na retenção por `-mtime` já usada para os dumps normais (reutilize a variável de retenção existente; leia backup-db.sh e restore-db.sh para ver onde ela vive). Atualize o teste: converta o bloco INFO em asserções e adicione casos para falha do pre-restore, dump vazio, override e retenção. Rode o teste com `bash` (Git Bash no Windows serve; não precisa de Docker). Se uma variável de ambiente nova for documentada, registre-a em 05_infra/.env.example e na seção de backup de 05_infra/README.md só se já existir seção equivalente (não crie pastas). Registre no Doc 00_docs/backlog-auto/restore-pre-restore.md o comportamento novo, a saída do teste e a observação de que a DEC-45 continua proposta até o dono aprovar. Não edite decisoes.md, riscos.md ou status.md. Commit: `fix(infra): restore aborta sem pre-restore valido e expira pre-restore-* (DEC-45)` com rodapé `Refs DEC-45`. Nunca faça push.
```

---

## Bloco B — Revisão de regras e lacunas (pré-requisitos de B-04)

### T14 · Análise de lacunas do modelo de dados para o fluxo de legendas por IA (revisão de integração do BL-04)
- **Status:** done
- **Origem:** BL-04
- **Papel:** arquiteto-software
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/modelagem-legendas-ia-lacunas.md
- **Doc:** 00_docs/backlog-auto/modelagem-legendas-ia-lacunas.md
- **Pronto:** O arquivo 00_docs/backlog-auto/modelagem-legendas-ia-lacunas.md existe e traz: (1) tabela do que já existe hoje em Foto, Anotacao e Storage (campo, tipo, arquivo de origem); (2) tabela de campos/entidades que faltam para RF-15/RN-16/RN-17/DEC-21, separando o que independe do provedor de LLM do que depende dele; (3) esboço da interface do adapter `LegendaIAClient` sem escolher fornecedor; (4) propostas de DEC (não gravadas em decisoes.md). Nenhum arquivo de código foi alterado e `git status` mostra só este arquivo novo.
- **Prompt:**
```text
Você está no monorepo Garra Engenharia. Tarefa SOMENTE de análise e documentação; não altere código, migrations nem os documentos de gestão compartilhados.

Contexto: BL-04 (modelagem de dados) está concluída, mas precisa de revisão de integração para o fluxo de legendas assistidas por IA (BL-34 a BL-39, bloqueadas pela escolha do provedor, B-04). Queremos deixar pronto tudo o que independe do provedor.

Passos:
1. Leia em 00_docs/estudo-do-contexto.md os requisitos RF-15, RN-16 e RN-17; em 00_docs/projeto/decisoes.md leia DEC-21 e DEC-19; em 00_docs/arquitetura.md leia a seção de modelo de dados (§3) e a do storage.
2. Leia os modelos em 04_backend/app/models/ (Foto e entidades relacionadas), os schemas de fotos em 04_backend/app/schemas/, 04_backend/app/api/v1/fotos.py e o serviço de storage em 04_backend/app/services/. Veja também as migrations em 04_backend/alembic/versions/ apenas para ler.
3. Escreva 00_docs/backlog-auto/modelagem-legendas-ia-lacunas.md com: (a) inventário do que existe hoje (campo, tipo, arquivo:linha); (b) lacunas para RF-15/RN-16/RN-17 (legenda gerada, status rascunho/aprovada, pendências/alertas, prompt e versão usados, quem aprovou e quando, tabela `prompts_ia`), marcando cada uma como 'independe do provedor' ou 'depende do provedor'; (c) esboço, em pseudo-código Python, da interface do adapter `LegendaIAClient` e de um cliente fake para testes; (d) ordem sugerida de implementação de BL-36, BL-37, BL-34, BL-38, BL-39, BL-35; (e) decisões propostas (texto), sem editar decisoes.md.
4. Siga a 'Regra de pronto' do BACKLOG.md (registrar fatos, caminhos e comandos no Doc). Não há testes a rodar, pois não há código; diga isso no Doc.
5. Commit opcional em Conventional Commits: `docs(00_docs): lacunas de modelagem para legendas por IA (BL-04)` com rodapé `Refs BL-04`. Nunca faça push.
```

### T15 · Revisão das regras de negócio de Visitas (RN-01/RN-02) com testes de lacuna
- **Status:** done
- **Origem:** BL-10
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_visitas_lacunas.py, 00_docs/backlog-auto/revisao-regras-visitas.md
- **Doc:** 00_docs/backlog-auto/revisao-regras-visitas.md
- **Pronto:** Existe 00_docs/backlog-auto/revisao-regras-visitas.md com a matriz regra x código x teste (RF-03, RN-01, RN-02) e a lista de lacunas numeradas V1..Vn, e existe 04_backend/tests/test_visitas_lacunas.py com um teste `test_lacuna_*` por lacuna encontrada. Se o PostgreSQL (localhost:5433) estava no ar, a saída do pytest dos testes novos e da suíte test_visitas.py está colada no Doc; se não estava, o Doc diz explicitamente que os testes não rodaram. `ruff check .` em 04_backend passa. Nenhum código de produção foi alterado.
- **Prompt:**
```text
Você está no monorepo Garra Engenharia e atua como engenheiro backend (siga .github/agents/ backend). Esta tarefa é uma REVISÃO: encontrar e provar lacunas com testes, sem corrigi-las (uma tarefa posterior corrige).

Contexto: BL-10 (Registro de Visitas do RFO: equipe, serviços, medições) está 🟢 parcial. Já existe 04_backend/app/api/v1/visitas.py e 04_backend/tests/test_visitas.py. O mesmo método foi aplicado a Ocorrências (BL-14): veja 00_docs/backlog-auto/revisao-regras-ocorrencias.md (ou 00_docs/projeto/revisao-regras-ocorrencias.md, onde estiver) e o arquivo de testes `test_lacuna_*` correspondente em 04_backend/tests/ como modelo de formato.

Passos:
1. Em 00_docs/estudo-do-contexto.md leia RF-03, RN-01 e RN-02 (e RN-06/RN-18 se tocarem visitas); em 00_docs/projeto/decisoes.md leia DEC-27 (perfil auxiliar) e DEC-28 se relevantes.
2. Leia visitas.py, os modelos de Visita/VisitaMedicao/equipe em 04_backend/app/models/, os schemas em 04_backend/app/schemas/ e qualquer serviço usado; leia test_visitas.py.
3. Monte a matriz regra -> onde é imposta no código -> teste que cobre. Identifique lacunas: validação de enums, existência de FKs (inspeção, responsáveis), datas incoerentes, unidade de medição (DEC-29: livre por item), PUT sobrescrevendo campos imutáveis, permissões por papel (auxiliar x auditor x cliente), paginação/filtros sem validação.
4. Escreva 04_backend/tests/test_visitas_lacunas.py com um teste `test_lacuna_<n>_<assunto>` por lacuna, reutilizando as fixtures de conftest.py; o teste afirma o comportamento CORRETO (então falhará hoje) e cada um leva docstring com a regra violada. Se alguma lacuna não for testável, descreva-a no Doc.
5. Se o PostgreSQL de 05_infra/docker-compose.yml estiver no ar (localhost:5433), rode a partir de 04_backend: `pytest tests/test_visitas.py tests/test_visitas_lacunas.py` e cole a saída (falhas dos `test_lacuna_*` são esperadas; as de test_visitas.py não). Se não estiver no ar, registre que não rodou, sem inventar resultado. Rode `ruff check .`.
6. Registre tudo em 00_docs/backlog-auto/revisao-regras-visitas.md seguindo a 'Regra de pronto' do BACKLOG.md. Propostas de DEC vão apenas nesse Doc.
7. Commit: `test(backend): lacunas de regras de visitas (BL-10)` com rodapé `Refs BL-10`. Não altere código de produção, nem os documentos de gestão compartilhados. Nunca faça push.
```

### T16 · Revisão de segurança e regras do upload de fotos (RF-05/RNF-02) com testes de lacuna
- **Status:** done
- **Origem:** BL-11
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_fotos_lacunas.py, 00_docs/backlog-auto/revisao-regras-fotos.md
- **Doc:** 00_docs/backlog-auto/revisao-regras-fotos.md
- **Pronto:** Existe 00_docs/backlog-auto/revisao-regras-fotos.md com a matriz requisito x código x teste (RF-05, RNF-02, OWASP A01/A03/A04 aplicáveis a upload) e lacunas F1..Fn, e existe 04_backend/tests/test_fotos_lacunas.py com um `test_lacuna_*` por lacuna testável. O Doc traz a saída do pytest se o PostgreSQL (localhost:5433) estava no ar, ou declara que não rodou. `ruff check .` em 04_backend passa. Nenhum código de produção foi alterado.
- **Prompt:**
```text
Você está no monorepo Garra Engenharia e atua como engenheiro backend (siga .github/agents/ backend). Esta tarefa é uma REVISÃO com testes de lacuna, sem corrigir código de produção.

Contexto: BL-11 (upload de fotos por clipboard e arquivo manual, vinculado a Visitas) está 🟢 parcial. Código: 04_backend/app/api/v1/fotos.py, serviço de storage (MinIO/S3 via boto3) em 04_backend/app/services/, testes em 04_backend/tests/test_fotos.py. Use como modelo de formato o relatório e os testes `test_lacuna_*` de Ocorrências (00_docs/backlog-auto/revisao-regras-ocorrencias.md ou 00_docs/projeto/revisao-regras-ocorrencias.md).

Passos:
1. Leia em 00_docs/estudo-do-contexto.md os requisitos RF-05, RNF-02, RN-15 e RNF-05/RNF-07; em 00_docs/projeto/revisao-seguranca-owasp.md a parte sobre upload (para não repetir achados já corrigidos); DEC-19 e DEC-29 (#4) em 00_docs/projeto/decisoes.md.
2. Leia fotos.py, o modelo Foto, os schemas e test_fotos.py.
3. Verifique, por leitura do código e do teste, lacunas como: validação do tipo real do arquivo (magic bytes, não só Content-Type/extensão), limite de tamanho, imagem corrompida, nome de arquivo/chave de storage controlado pelo servidor (path traversal), foto de visita inexistente ou de outro contexto, ordenação/legenda editável, permissões por papel (auxiliar pode enviar; cliente não; DEC-27), otimização de imagem no upload (RNF-02), exclusão que deixa objeto órfão no storage, e URL pré-assinada que vaza a chave.
4. Escreva 04_backend/tests/test_fotos_lacunas.py com um `test_lacuna_<n>_<assunto>` por lacuna testável, afirmando o comportamento CORRETO, com docstring da regra violada; use fixtures de conftest.py e o mesmo mecanismo de storage falso/real dos testes existentes. Lacunas não testáveis vão só para o Doc.
5. Se o PostgreSQL de 05_infra/docker-compose.yml estiver no ar (localhost:5433), rode a partir de 04_backend `pytest tests/test_fotos.py tests/test_fotos_lacunas.py` e cole a saída (falhas dos `test_lacuna_*` são esperadas). Se não estiver, registre que não rodou, sem inventar resultado. Rode `ruff check .`.
6. Escreva 00_docs/backlog-auto/revisao-regras-fotos.md conforme a 'Regra de pronto' do BACKLOG.md; decisões propostas ficam só nesse Doc.
7. Commit: `test(backend): lacunas de upload de fotos (BL-11)` com rodapé `Refs BL-11`. Não toque em app/, nos docs de gestão compartilhados nem em 01_output-context/. Nunca faça push.
```

### T17 · Re-medir o benchmark de geração PDF/DOCX com os pipelines finais
- **Status:** done
- **Origem:** BL-22
- **Papel:** arquiteto-software
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 00_docs/backlog-auto/benchmark-pipelines-finais.md
- **Doc:** 00_docs/backlog-auto/benchmark-pipelines-finais.md
- **Pronto:** 00_docs/backlog-auto/benchmark-pipelines-finais.md traz, para cada pipeline existente (RFO, LTIP, Vistoria Cautelar, Vistoria Residencial), tempo e memória de pico de PDF e DOCX com ao menos 150 fotos sintéticas e ~200 páginas, comparados com a meta de RNF-06 e com o resultado anterior (191 páginas/570 fotos em 44,2 s), ou declara explicitamente que o Docker/WeasyPrint não estava disponível e o que ficou sem medir. Os comandos usados e a saída bruta estão no Doc. Nenhum arquivo de código ou de dados do repositório foi alterado além do Doc.
- **Prompt:**
```text
Você está no monorepo Garra Engenharia. Tarefa de MEDIÇÃO e documentação; não altere código de produção.

Contexto: BL-22 mediu em 2026-08-05 a geração de 191 páginas/570 fotos em 44,2 s (ver 00_docs/projeto/relatorio-benchmark-geracao-pdf-docx.md) e dizia para re-medir quando os pipelines finais existissem. Agora existem os pipelines em 04_backend/app/services/report_generator/: rfo_pipeline.py, ltip_pipeline.py, vistoria_cautelar_pipeline.py e vistoria_residencial_pipeline.py (o do RFIP ainda não existe; não o inclua). O WeasyPrint não roda no Windows local: o PDF só pode ser gerado dentro do container do backend (docker compose, a partir de 05_infra/).

Passos:
1. Leia o relatório de benchmark anterior e o script que o gerou (procure em 04_backend/app/scripts/ e 04_backend/tests/ por 'benchmark'), a meta de RNF-06 em 00_docs/estudo-do-contexto.md e a API pública de cada pipeline (assinatura, dados de entrada, como o teste de cada um os alimenta, por exemplo tests/test_ltip_pipeline.py).
2. Verifique se o Docker está disponível (`docker version`) e suba, a partir de 05_infra/, apenas o necessário (backend; PostgreSQL só se o pipeline exigir). Se o Docker ou o WeasyPrint não estiver disponível, NÃO invente números: faça só o DOCX (docxtpl roda no host), meça-o e declare no Doc que o PDF não foi medido e por quê.
3. Escreva um script de medição FORA de qualquer pasta rastreada pelo Git de produção, em um diretório temporário (por exemplo o temp do sistema) ou em 00_docs/backlog-auto/ apenas se pequeno, gerando fotos sintéticas (JPEG com Pillow, tamanho realista) e entradas sintéticas para ~200 páginas e 150+ fotos. Meça tempo (perf_counter) e memória de pico (tracemalloc ou resource/psutil) por pipeline e formato, 3 execuções cada, reportando mediana.
4. Registre em 00_docs/backlog-auto/benchmark-pipelines-finais.md: ambiente (versões, CPU/RAM), tabela de resultados, comparação com a meta e com a medição de 2026-08-05, gargalos observados e recomendações. Comandos e saída bruta devem constar. Siga a 'Regra de pronto' do BACKLOG.md. Propostas de DEC ficam só no Doc.
5. Não leia nem altere arquivos de 01_output-context/ (use só dados sintéticos). Commit opcional: `docs(00_docs): benchmark dos pipelines finais (BL-22)` com rodapé `Refs BL-22`. Nunca faça push.
```

### T18 · Pipeline de renderização do RFIP (rfip_pipeline.py)
- **Status:** done
- **Origem:** DEC-36
- **Papel:** Engenheiro Backend
- **Depende:** T13, T05
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/rfip_pipeline.py, 04_backend/tests/test_rfip_pipeline.py, 00_docs/backlog-auto/rfip-pipeline.md
- **Doc:** 00_docs/backlog-auto/rfip-pipeline.md
- **Pronto:** rfip_pipeline.py expõe normalizar_contexto, renderizar_html, gerar_pdf e gerar_docx, com a mesma convenção de ltip_pipeline.py e consumindo templates/rfip/. tests/test_rfip_pipeline.py cobre HTML, DOCX, campo vazio como '—', foto ausente (KeyError) e o quadro-resumo; o teste de PDF é pulado com motivo explícito se o WeasyPrint não carregar. pytest dos arquivos de pipeline/templates do RFIP e ruff check . passam em 04_backend. O resultado está em 00_docs/backlog-auto/rfip-pipeline.md.
- **Prompt:**
```text
Contexto: a T13 entregou extrator e templates do RFIP em 04_backend/templates/rfip/ (layout.json, rfip_template.html.j2, rfip_template.docx; ver 00_docs/backlog-auto/rfip-templates.md e DEC-36 em 00_docs/projeto/decisoes.md). Falta o pipeline de renderização, que já existe para LTIP, Vistoria Cautelar e Vistoria Residencial. Modelo estrutural: 04_backend/app/services/report_generator/ltip_pipeline.py e vistoria_cautelar_pipeline.py, mais 00_docs/backlog-auto/ltip-pipeline.md e vistoria-cautelar-pipeline.md. Trabalhe a partir de 04_backend/.

Tarefa: crie app/services/report_generator/rfip_pipeline.py com `normalizar_contexto`, `renderizar_html(contexto, fotos_bytes) -> str`, `gerar_pdf(contexto, fotos_bytes, destino) -> dict` e `gerar_docx(contexto, fotos_bytes, destino, *, template_path=None) -> dict`. Convenções: Jinja2/docxtpl com autoescape, fotos como data URI no HTML, o módulo não acessa o MinIO (quem chama entrega `fotos_bytes` por `storage_key`), mesmas chaves de métricas dos outros pipelines, `KeyError` para foto referenciada e ausente, campos vazios como '—' (DEC-33). Descubra as variáveis do contexto lendo rfip_template.html.j2 e layout.json (incluindo o quadro-resumo e a numeração de páginas de DEC-36); não invente campos. Reaproveite helpers dos outros pipelines por import; não edite os arquivos deles nem os templates (defeito encontrado vira proposta no Doc).

Testes: crie tests/test_rfip_pipeline.py com contexto sintético, sem depender de 01_output-context/ (nunca altere nem apague esse diretório). O teste de PDF usa skip com motivo se o WeasyPrint não carregar. Rode `pytest tests/test_rfip_pipeline.py tests/test_rfip_templates.py` e `ruff check .`. A suíte completa exige o PostgreSQL de 05_infra em localhost:5433; se não estiver no ar, registre que não rodou em vez de inventar resultado.

Registre em 00_docs/backlog-auto/rfip-pipeline.md: API, tabela de campos do contexto, pendências (PDF real no container/HT-09, mapeamento banco → contexto), comandos e saídas. Não edite documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): pipeline de renderização do RFIP (BL-12)` com `Refs DEC-36`. Siga a "Regra de pronto" do BACKLOG.md. Não faça push.
```

### T19 · Corrigir as lacunas do upload de fotos (storage_key, EXIF, validações)
- **Status:** done
- **Origem:** DEC-39
- **Papel:** Engenheiro Backend
- **Depende:** T16
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/api/v1/fotos.py, 04_backend/app/services/image_processing.py, 04_backend/app/schemas/foto.py, 04_backend/tests/test_fotos_lacunas.py, 00_docs/backlog-auto/fotos-correcoes.md
- **Doc:** 00_docs/backlog-auto/fotos-correcoes.md
- **Pronto:** Cada lacuna das 9 de 00_docs/backlog-auto/revisao-regras-fotos.md está corrigida ou explicitamente adiada no doc com motivo. Em especial: o storage_key do vínculo é gerado/validado pelo servidor (rejeita '../', prefixo fora do esperado e objeto inexistente) e reprocessar_imagem aplica exif_transpose. Os testes test_lacuna_* passam com PostgreSQL e MinIO no ar, ou o doc registra que não rodaram. ruff check . passa. Sem migration e sem alteração no frontend.
- **Prompt:**
```text
Contexto: a T16 revisou o upload de fotos (BL-11) e deixou 00_docs/backlog-auto/revisao-regras-fotos.md (9 lacunas) e 04_backend/tests/test_fotos_lacunas.py (27 testes test_lacuna_*, que afirmam o comportamento correto e nunca rodaram por falta de PostgreSQL/MinIO). DEC-39 em 00_docs/projeto/decisoes.md é a proposta de correção (leia só ela). As lacunas graves: (1) `POST /ocorrencias|visitas/{id}/fotos` aceita `storage_key` do cliente sem validação (permite apontar para qualquer objeto do bucket e `DELETE /fotos/{id}` o apagaria, OWASP A01); (2) `reprocessar_imagem` descarta o EXIF sem `exif_transpose`, então foto de celular em pé sai deitada. Também faltam validação de `ordem`/`origem`/`legenda`, descarte de upload órfão e limite de corpo. Leia o doc de revisão, 04_backend/app/api/v1/fotos.py, app/services/image_processing.py, app/schemas/foto.py, app/services/storage/ e o teste.

Passos: (1) A partir de 04_backend, verifique se o PostgreSQL (localhost:5433) e o MinIO (localhost:9000) de 05_infra/docker-compose.yml estão no ar (`docker compose ps` em 05_infra; não suba nem derrube serviços). Se estiverem, rode `pytest tests/test_fotos.py tests/test_fotos_lacunas.py` e registre a linha de base; se não, siga com análise estática e registre que não rodou. (2) Corrija o mínimo por lacuna, na ordem de gravidade: a chave de storage passa a ser validada contra o prefixo esperado do contrato/visita/ocorrência e checada no storage (ou gerada pelo servidor), com erro de domínio RFC 7807 (DomainError, padrão existente); aplique `ImageOps.exif_transpose` antes do reprocessamento; valide os demais campos. Se algum test_lacuna_* estiver errado em relação à regra, corrija o teste e explique no doc. (3) Não crie migration, não altere models, não toque no frontend e não resolva o vínculo usuário↔contrato (fora de escopo, DEC-27/L15). (4) O comportamento de RBAC do auxiliar (BL-42) e os testes de tests/test_fotos.py e tests/test_rbac_auxiliar.py devem continuar verdes. (5) Rode `ruff check .` e os testes citados; não relate resultado que não rodou.

Registre em 00_docs/backlog-auto/fotos-correcoes.md: tabela das 9 lacunas (antes, depois, arquivo:linha, teste), o que ficou adiado, comandos e saídas. Não edite 00_docs/projeto/decisoes.md nem revisao-regras-fotos.md. Commit: `fix(backend): corrige lacunas de segurança e EXIF no upload de fotos (BL-11)` com `Refs DEC-39`. Siga a "Regra de pronto" do BACKLOG.md. Não faça push.
```

### T20 · Diagnosticar e reduzir o tempo de PDF do LTIP (RNF-06)
- **Status:** done
- **Origem:** DEC-40
- **Papel:** Engenheiro de Software
- **Depende:** T17, T05
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/report_generator/ltip_pipeline.py, 04_backend/app/scripts/build_ltip_templates.py, 04_backend/templates/ltip/, 04_backend/tests/test_ltip_pipeline.py, 04_backend/tests/test_ltip_templates.py, 00_docs/backlog-auto/ltip-desempenho.md
- **Doc:** 00_docs/backlog-auto/ltip-desempenho.md
- **Pronto:** 00_docs/backlog-auto/ltip-desempenho.md traz o perfil do PDF do LTIP (onde o WeasyPrint gasta o tempo), pelo menos uma otimização aplicada no pipeline ou no gerador de templates (templates/ltip/ regerado por `python -m app.scripts.build_ltip_templates`), e o antes/depois medido (mesmo cenário, ≥3 execuções, mediana) ou o registro de que o PDF não pôde ser renderizado. PDF e DOCX continuam derivando do mesmo layout.json; testes de LTIP passam; ruff check . passa.
- **Prompt:**
```text
Contexto: a T17 (00_docs/backlog-auto/benchmark-pipelines-finais.md; DEC-40 em 00_docs/projeto/decisoes.md, risco R-03) mediu o LTIP em 63,2 s para PDF+DOCX com só 137 páginas e 239 fotos, violando RNF-06 (200 páginas/150+ fotos em tempo aceitável); a conversão do WeasyPrint responde por 98–99,7 % do PDF, enquanto RFO e Vistoria Cautelar atendem. O WeasyPrint não roda no Windows local: use o container Docker de 04_backend (docker compose a partir de 05_infra; não derrube serviços existentes) ou registre que não foi possível. Leia o benchmark, 04_backend/app/services/report_generator/ltip_pipeline.py, app/scripts/build_ltip_templates.py, templates/ltip/ltip_template.html.j2 e, para comparação, o template/CSS do RFO (que é rápido).

Passos: (1) Reproduza a medição do LTIP com o mesmo gerador de dados sintéticos da T17 (procure o script/teste usado no doc de benchmark; se não existir como arquivo, crie dados sintéticos dentro de um teste ou script em /tmp, nunca em 01_output-context/). Meça 3 execuções e use a mediana. (2) Perfile onde o WeasyPrint gasta tempo (cProfile ou cronometragem por fase: parse HTML/CSS, layout, render) e liste hipóteses verificáveis: tabelas com `page-break-inside: avoid` aninhadas, fichas fotográficas em tabela vs. flex/grid, `position: running()` de cabeçalho/rodapé, `box-shadow`/`border-radius`, SVG da marca repetido por página, imagens data URI repetidas, CSS universal. (3) Aplique as otimizações que o perfil justificar, no gerador (build_ltip_templates.py) e/ou no pipeline (ex.: imagens decodificadas uma vez, `optimize_images`, estilo mais simples), sem mudar a aparência medida (margens, fontes, 2 fichas por página, RN-11) nem o layout.json. Regere os templates com `python -m app.scripts.build_ltip_templates` para manter PDF e DOCX derivados do mesmo layout. (4) Meça de novo no mesmo cenário e registre antes/depois. (5) Rode `pytest tests/test_ltip_pipeline.py tests/test_ltip_templates.py` e `ruff check .`; a suíte completa exige PostgreSQL em localhost:5433, e se não estiver no ar registre que não rodou. Não altere pipelines de outros tipos de relatório nem 01_output-context/.

Registre em 00_docs/backlog-auto/ltip-desempenho.md: perfil, hipóteses confirmadas/descartadas, mudanças com arquivo:linha, tabela antes/depois, o que continua acima do limite, comandos e saídas. Proposta de decisão nova vai no Doc, não em decisoes.md. Commit: `perf(backend): reduz o tempo de PDF do LTIP (RNF-06)` com `Refs DEC-40`. Siga a "Regra de pronto" do BACKLOG.md. Não faça push.
```

### T21 · Corrigir as lacunas de regras de Visitas (unicidade, domínio, CRUD de itens)
- **Status:** done
- **Origem:** DEC-38
- **Papel:** Engenheiro Backend
- **Depende:** T15, T19
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/api/v1/visitas.py, 04_backend/app/services/, 04_backend/app/schemas/visita.py, 04_backend/app/models/visita.py, 04_backend/alembic/versions/, 04_backend/tests/test_visitas_lacunas.py, 00_docs/backlog-auto/visitas-correcoes.md
- **Doc:** 00_docs/backlog-auto/visitas-correcoes.md
- **Pronto:** As 18 lacunas de 00_docs/backlog-auto/revisao-regras-visitas.md estão corrigidas ou adiadas com motivo no doc. Migration Alembic nova (com downgrade(), down_revision = head atual) adiciona o UNIQUE de seq_numero por inspeção e trata duplicatas existentes sem apagar dados. test_visitas_lacunas.py e test_visitas.py passam com PostgreSQL (schema migrado) no ar, ou o doc registra que não rodaram. `alembic upgrade head` seguido de `alembic downgrade -1` funciona quando o banco está disponível. ruff check . passa.
- **Prompt:**
```text
Contexto: a T15 revisou as regras de Visitas (BL-10, RN-01/RN-02) e deixou 00_docs/backlog-auto/revisao-regras-visitas.md (18 lacunas L1–L18) e 04_backend/tests/test_visitas_lacunas.py (26 funções que afirmam o comportamento correto e nunca rodaram: o banco respondia em localhost:5433 mas sem schema). DEC-38 em 00_docs/projeto/decisoes.md é a proposta de correção (leia só ela, e as seções de RN-01/RN-02 de 00_docs/estudo-do-contexto.md). Problemas: `seq_numero` sem UNIQUE (corrida gera duplicata), sem regra de uma visita por dia, data futura aceita, visita aceita em inspeção que não é RFO, quantidades sem restrição (500 acima de int32), `PUT` apaga `observacoes` omitida, e ausência de GET/PUT/DELETE dos itens (equipe, serviços, medições). Leia o doc de revisão, app/api/v1/visitas.py, app/models/visita.py, app/schemas/visita.py, tests/test_visitas.py e o teste de lacunas.

Passos: (1) A partir de 04_backend, verifique o PostgreSQL de 05_infra (`docker compose ps` em 05_infra; não suba nem derrube serviços). Se estiver no ar, rode `alembic upgrade head` UMA vez para criar o schema no banco de desenvolvimento (isto não apaga dados), depois `pytest tests/test_visitas.py tests/test_visitas_lacunas.py` e registre a linha de base. Se não estiver, siga com análise estática e registre que não rodou. (2) Corrija o mínimo por lacuna, com DomainError/NotFoundError (RFC 7807, padrão existente, 422/404/409): validações de domínio no schema/service; `PUT` com semântica de atualização parcial correta; endpoints GET/PUT/DELETE dos itens; mantenha RBAC do auxiliar (BL-42). (3) Migration nova: confira `alembic heads` (hoje d3b7c9e4f1a2, salvo se outra tarefa tiver acrescentado), use esse como down_revision, inclua `downgrade()`, e antes de criar o UNIQUE renumere duplicatas existentes de forma determinística em vez de apagá-las. A migration NÃO pode alterar tabelas de fotos nem de ocorrências. (4) NÃO resolva decisões em aberto do dono: vínculo usuário↔contrato (L15, DEC-27), regra de status da inspeção e mão de obra duplicada na mesma visita; registre-as como pendentes. Não toque no frontend. Se algum teste de lacuna estiver errado em relação à regra, corrija o teste e explique. (5) Rode `ruff check .` e os testes; não relate resultado que não rodou.

Registre em 00_docs/backlog-auto/visitas-correcoes.md: tabela L1–L18 (antes, depois, arquivo:linha, teste), a migration e o tratamento de duplicatas, pendências, comandos e saídas. Não edite 00_docs/projeto/decisoes.md nem revisao-regras-visitas.md. Commit: `fix(backend): corrige lacunas de regras de Visitas (BL-10)` com `Refs DEC-38`. Siga a "Regra de pronto" do BACKLOG.md. Não faça push.
```

### T22 · Extensão do modelo de dados para legendas por IA (prompts_ia e colunas em fotos)
- **Status:** done
- **Origem:** DEC-37
- **Papel:** Engenheiro Backend
- **Depende:** T14, T19, T21
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/models/foto.py, 04_backend/app/models/prompt_ia.py, 04_backend/app/models/__init__.py, 04_backend/app/schemas/foto.py, 04_backend/app/schemas/prompt_ia.py, 04_backend/alembic/versions/, 04_backend/tests/test_legenda_ia_modelo.py, 00_docs/backlog-auto/legenda-ia-modelo.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-modelo.md
- **Pronto:** Existe migration Alembic nova (down_revision = head atual após a tarefa de Visitas, com downgrade()) que cria a tabela prompts_ia e as colunas de legenda IA em fotos conforme as lacunas de modelagem independentes do provedor de LLM (todas exceto L12, L13 e L22), incluindo unicidade parcial de `ativo` por `nome`. Modelos e schemas Pydantic atualizados. tests/test_legenda_ia_modelo.py cobre as constraints e passa com PostgreSQL no ar, ou o doc registra que não rodou. `alembic heads` tem uma única head. Nenhuma chamada a LLM, nenhuma dependência de provedor e nenhum endpoint de geração criados. ruff check . passa.
- **Prompt:**
```text
Contexto: a T14 (00_docs/backlog-auto/modelagem-legendas-ia-lacunas.md; DEC-37 em 00_docs/projeto/decisoes.md; BL-36 em 00_docs/projeto/backlog-tarefas.md; RF-15/RN-16/RN-17 em 00_docs/estudo-do-contexto.md e arquitetura.md §3 e ADR-12 — leia só essas seções) achou 22 lacunas entre o código e o modelo de dados previsto para legendas assistidas por IA: não existe a tabela `prompts_ia` nem as colunas de legenda IA em `fotos`. Só 3 lacunas (L12, L13, L22) dependem do provedor de LLM (B-04); as outras 19 podem ser feitas agora, com o Adapter testado por fake no futuro. Esta tarefa cobre SÓ a persistência (BL-36): migration, modelos e schemas.

Pré-requisito de ordem: esta tarefa roda depois da correção de Fotos e da de Visitas, que também mexem em app/api/v1/fotos.py e em migrations. Antes de começar, rode `git log --oneline -15` e `alembic heads` em 04_backend e use a head atual como down_revision; se houver mais de uma head, pare e registre no doc em vez de fazer merge de migrations.

Passos: (1) Leia o doc da T14 e implemente as 19 lacunas independentes do provedor: tabela `prompts_ia` (nome, versão, texto do prompt, `ativo`, auditoria; unicidade parcial de `ativo` por `nome`) e, em `fotos`, as colunas de legenda IA (texto gerado, status de validação com os estados propostos na DEC-37, pendências/alertas, referência ao prompt/versão usados, quem aprovou e quando, e a distinção entre legenda minuta e legenda aprovada, respeitando RN-16/RN-17). Use exatamente os nomes e estados propostos no doc/DEC-37; se houver ambiguidade, escolha a opção mais simples e registre. Migration com `downgrade()` completo; colunas novas anuláveis ou com default, sem apagar nem reescrever dados existentes. (2) Atualize app/models/foto.py, crie app/models/prompt_ia.py (registre em app/models/__init__.py) e os schemas Pydantic v2 em app/schemas/foto.py e app/schemas/prompt_ia.py, sem expor ainda endpoint de geração e sem alterar a lógica de app/api/v1/fotos.py além do necessário para os schemas continuarem válidos. (3) NÃO implemente L12, L13 e L22, o Adapter `LegendaIAClient`, a chamada a qualquer LLM, endpoints `/legenda-ia/gerar` ou frontend; registre-os como pendentes. Variável de ambiente nova, se alguma for indispensável, entra no .env.example correspondente (esperado: nenhuma). (4) Testes em tests/test_legenda_ia_modelo.py: constraints (unicidade parcial, estados válidos, FK do prompt), defaults e round-trip dos schemas. Se o PostgreSQL de 05_infra (localhost:5433) estiver no ar, rode `alembic upgrade head`, `alembic downgrade -1`, `alembic upgrade head` e `pytest tests/test_legenda_ia_modelo.py tests/test_fotos.py`; se não, registre que não rodou, sem inventar resultado. Rode `ruff check .`.

Registre em 00_docs/backlog-auto/legenda-ia-modelo.md: tabela das 22 lacunas (feita / pendente e por quê), DDL resultante, comandos e saídas. Não edite 00_docs/projeto/decisoes.md. Commit: `feat(backend): modelo de dados para legendas assistidas por IA (BL-36)` com `Refs DEC-37`. Siga a "Regra de pronto" do BACKLOG.md. Não faça push.
```

### T23 · Serviço de versões de prompt de IA e contrato LegendaIAClient com Fake (BL-37)
- **Status:** done
- **Origem:** BL-37
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/prompt_ia_service.py, 04_backend/app/services/legenda_ia/, 04_backend/tests/test_prompt_ia_service.py, 00_docs/backlog-auto/legenda-ia-servico.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-servico.md
- **Pronto:** `pytest tests/test_prompt_ia_service.py` e `ruff check .` em 04_backend passam (ou o doc registra que o PostgreSQL localhost:5433 não estava no ar e os testes não rodaram). Existem o serviço de versões imutáveis de `prompts_ia` com hash SHA-256, o Protocol `LegendaIAClient` e o `FakeLegendaIAClient`, todos com testes. Nenhuma migration criada. O doc está escrito com comandos e saídas.
- **Prompt:**
```text
Tarefa (BL-37, DEC-37 DP-2 e DP-6). Contexto: a T22 já criou a tabela `prompts_ia` e as colunas de legenda IA em `fotos` (migration f7c2a9d4e6b1), o model em 04_backend/app/models/ e o schema em 04_backend/app/schemas/prompt_ia.py. A DEC-37 em 00_docs/projeto/decisoes.md e os docs 00_docs/backlog-auto/legenda-ia-modelo.md e modelagem-legendas-ia-lacunas.md descrevem as regras. Leia só essas seções, mais o model de `PromptIA` e o de `Foto`, e um serviço existente como 04_backend/app/services/foto_service.py para seguir o padrão (DomainError RFC 7807, sessão assíncrona). A escolha do provedor de LLM (B-04) NÃO é necessária: não implemente cliente de provedor real. Passos: (1) Crie 04_backend/app/services/legenda_ia/__init__.py com o Protocol `LegendaIAClient` (método assíncrono que recebe a imagem em bytes, o conteúdo do prompt e a legenda bruta opcional, e devolve legenda sugerida, alertas e pendências) e `FakeLegendaIAClient` determinístico para testes. (2) Crie 04_backend/app/services/prompt_ia_service.py: criar nova versão do prompt (nome, conteúdo, versão incremental por nome, `prompt_conteudo_hash` = SHA-256 do conteúdo), ativar uma versão desativando as demais do mesmo nome na mesma transação (a unicidade parcial de `ativo` por nome já existe no banco), obter o prompt ativo, e recusar alterar o conteúdo de versão já criada (imutabilidade no serviço). (3) Escreva primeiro os testes em 04_backend/tests/test_prompt_ia_service.py (versões incrementais, hash estável, ativação exclusiva, imutabilidade, ausência de prompt ativo gera erro de domínio, Fake determinístico) e depois o código. (4) Não crie migration, não altere models nem schemas existentes, não crie endpoints e não toque no frontend. Se faltar algo no schema ou no model, registre como proposta no doc. (5) Rode `pytest tests/test_prompt_ia_service.py` e `ruff check .` a partir de 04_backend; os testes precisam do PostgreSQL de 05_infra/docker-compose.yml em localhost:5433 (`docker compose ps` a partir de 05_infra; não suba nem derrube serviços). Se não estiver no ar, registre que não rodou, sem inventar resultado. (6) Registre em 00_docs/backlog-auto/legenda-ia-servico.md a API criada, decisões propostas, comandos e saídas. Não edite os documentos de gestão em 00_docs/projeto/. Commit: `feat(backend): serviço de prompts de IA e contrato LegendaIAClient (BL-37)` com `Refs BL-37`. Não faça push. Siga a "Regra de pronto" do BACKLOG.md.
```

### T24 · Regra «só legenda aprovada entra no relatório» nos pipelines de PDF/DOCX (BL-38, DP-9)
- **Status:** done
- **Origem:** BL-38
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/, 04_backend/tests/test_legenda_relatorio.py, 00_docs/backlog-auto/legenda-relatorio.md
- **Doc:** 00_docs/backlog-auto/legenda-relatorio.md
- **Pronto:** `pytest tests/test_legenda_relatorio.py` e os testes existentes dos pipelines (test_rfo_templates, test_ltip_pipeline, test_ltip_templates e os demais test_*_pipeline.py) passam sem regressão, e `ruff check .` dá exit 0 em 04_backend. Existe um helper único de seleção de legenda usado por todos os pipelines, com testes cobrindo NULL, rascunho e aprovada. O doc está escrito.
- **Prompt:**
```text
Tarefa (BL-38, parte backend de relatório; DEC-37 DP-9, proposta ainda não aprovada pelo dono, então registre isso no doc). Contexto: a T22 acrescentou em `fotos` as colunas `legenda`, `legenda_ia_sugerida` e `status_validacao_ia` (NULL = sem sugestão; `rascunho`; `aprovada`). Hoje os pipelines em 04_backend/app/services/report_generator/ (rfo_pipeline.py, ltip_pipeline.py, rfip_pipeline.py, vistoria_cautelar_pipeline.py, vistoria_residencial_pipeline.py) montam a legenda da foto sem considerar esse status. Regra a implementar (DEC-37 DP-9): foto com `status_validacao_ia` NULL (manual ou legada) entra com `legenda`; `aprovada` entra com `legenda`; `rascunho` entra com `legenda` (a manual/anterior) e NUNCA com `legenda_ia_sugerida`. Leia a seção DEC-37 de 00_docs/projeto/decisoes.md, os cinco pipelines e o model 04_backend/app/models/foto.py. Passos: (1) Crie 04_backend/app/services/report_generator/legenda_foto.py com uma função pura de seleção da legenda a imprimir (sem acesso a banco) e uma função que sinaliza fotos de origem IA ainda em rascunho. (2) Escreva primeiro 04_backend/tests/test_legenda_relatorio.py (objetos simples sintéticos, sem banco): NULL, rascunho com e sem `legenda`, aprovada, legenda vazia. (3) Aplique o helper nos pipelines onde a legenda da foto é lida, com a menor mudança, sem alterar templates, layout.json, nem outros campos de contexto. (4) Não crie migration, não altere models e não toque no frontend nem em 01_output-context/. (5) Rode `pytest tests/test_legenda_relatorio.py` e os testes de templates e pipelines existentes que não exigem banco, e `ruff check .` a partir de 04_backend. Testes que exigem WeasyPrint ficam em skip com motivo (não roda no Windows local); registre isso. (6) Registre em 00_docs/backlog-auto/legenda-relatorio.md o que mudou por pipeline, as saídas dos testes e as pendências (integração com upload/edição e anotação no frontend ficam para BL-35/BL-39). Não edite os documentos de gestão em 00_docs/projeto/. Commit: `feat(backend): relatório usa só legenda aprovada de origem IA (BL-38)` com `Refs BL-38`. Não faça push. Siga a "Regra de pronto" do BACKLOG.md.
```

### T25 · Endpoints de geração e aprovação de legenda por IA com cliente Fake (BL-34)
- **Status:** done
- **Origem:** BL-34
- **Papel:** Engenheiro Backend
- **Depende:** T23
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/api/v1/fotos.py, 04_backend/app/services/foto_service.py, 04_backend/app/schemas/foto.py, 04_backend/app/api/deps.py, 04_backend/tests/test_legenda_ia_endpoints.py, 00_docs/backlog-auto/legenda-ia-endpoints.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-endpoints.md
- **Pronto:** `pytest tests/test_legenda_ia_endpoints.py` mais os testes de fotos e RBAC já existentes (test_fotos*, test_rbac_auxiliar) e `ruff check .` passam em 04_backend com o PostgreSQL localhost:5433 no ar; senão o doc registra que não rodou. `POST /fotos/{id}/legenda-ia/gerar` grava só os campos de sugestão e `PUT /fotos/{id}` aprova com usuário e data vindos do token. Sem adapter de provedor real. Doc escrito.
- **Prompt:**
```text
Tarefa (BL-34 sem o adapter concreto; DEC-37 DP-3, DP-4, DP-5, DP-6). Contexto: a tarefa A (BL-37) entregou 04_backend/app/services/prompt_ia_service.py e 04_backend/app/services/legenda_ia/ com o Protocol `LegendaIAClient` e o `FakeLegendaIAClient`. A T22 criou as colunas de legenda IA em `fotos`. A escolha do provedor de LLM (B-04) continua pendente: o cliente é injetado por dependência (FastAPI Depends) e, enquanto não houver provedor real, a dependência de produção deve retornar 503 com DomainError claro (RFC 7807) quando não houver cliente configurado; os testes sobrescrevem a dependência com o Fake. Leia a seção DEC-37 de 00_docs/projeto/decisoes.md, 00_docs/backlog-auto/legenda-ia-modelo.md, 04_backend/app/api/v1/fotos.py, app/services/foto_service.py, app/schemas/foto.py e app/api/deps.py (perfis `require_auditor`/`require_equipe`). Passos: (1) Escreva primeiro tests/test_legenda_ia_endpoints.py. Cubra: gerar escreve apenas `legenda_ia_sugerida`, `legenda_bruta` (se enviada), alertas/pendências, `prompt_ia_id`, `prompt_conteudo_hash`, `legenda_ia_gerada_em` e `status_validacao_ia = rascunho`, e nunca altera `legenda`; foto inexistente 404; sem prompt ativo erro de domínio; aprovação via `PUT /fotos/{id}` define `status_validacao_ia = aprovada`, `aprovado_por_id` e `aprovado_em` a partir do token e ignora esses campos no payload; `legenda: null` explícito limpa a legenda e campo ausente preserva (use `model_fields_set`); edição manual sem sugestão mantém NULL; perfil `auxiliar` pode gerar e aprovar foto de visita/ocorrência (RN-18/DEC-27) conforme as regras já existentes em fotos; usuário sem permissão recebe 403. (2) Implemente `POST /fotos/{foto_id}/legenda-ia/gerar` e o ajuste de `PUT /fotos/{foto_id}` com a menor mudança, passando o usuário ao serviço. A imagem vem do storage service já existente (BL-07). (3) Não crie migration, não altere models e não toque no frontend nem implemente chamada a provedor real. (4) Mantenha verdes os testes de fotos (BL-11, T19) e de RBAC. (5) Rode `pytest tests/test_legenda_ia_endpoints.py`, os testes de fotos/RBAC existentes e `ruff check .` a partir de 04_backend; os testes exigem o PostgreSQL e o MinIO de 05_infra/docker-compose.yml (localhost:5433); verifique com `docker compose ps` a partir de 05_infra, não suba nem derrube serviços, e se não estiver no ar registre que não rodou, sem inventar resultado. (6) Registre em 00_docs/backlog-auto/legenda-ia-endpoints.md contrato dos endpoints, tabela de regras DP-3/4/5 com arquivo e linha, comandos e saídas, e a pendência do adapter concreto e da retenção de dados (R-10). Não edite os documentos de gestão em 00_docs/projeto/. Commit: `feat(backend): endpoints de legenda por IA com cliente injetável (BL-34)` com `Refs BL-34`. Não faça push. Siga a "Regra de pronto" do BACKLOG.md.
```

### T26 · Frontend: botão «Gerar legenda com IA» e aprovação no upload/edição de foto (BL-35)
- **Status:** done
- **Origem:** BL-35
- **Papel:** Engenheiro Frontend
- **Depende:** T25
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 03_frontend/components/foto-upload.tsx, 03_frontend/components/legenda-ia-painel.tsx, 03_frontend/lib/types.ts, 03_frontend/lib/api-client.ts, 00_docs/backlog-auto/legenda-ia-frontend.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-frontend.md
- **Pronto:** `npm run lint` e `npm run build` passam em 03_frontend. O componente `legenda-ia-painel.tsx` é usado em `foto-upload.tsx`: botão gerar, campo editável, alertas/pendências e confirmação explícita de aprovação, ocultos conforme o perfil. O doc descreve o contrato usado e registra que a verificação visual no navegador não foi feita, se for o caso.
- **Prompt:**
```text
Tarefa (BL-35, RF-15, RN-16, RN-17, DEC-21). Contexto: a tarefa C (BL-34) criou `POST /fotos/{foto_id}/legenda-ia/gerar` e o `PUT /fotos/{foto_id}` de aprovação (leia 00_docs/backlog-auto/legenda-ia-endpoints.md para o contrato real, e use só ele; não invente campos). A legenda gerada por IA é sempre um rascunho que o humano revisa e aprova (RN-16/RN-17). O backend pode responder 503 enquanto não houver provedor de LLM configurado; a UI deve tratar isso com mensagem clara. Leia 03_frontend/README.md, 03_frontend/components/foto-upload.tsx, components/photo-annotation-editor.tsx (somente leitura, o editor é da BL-39), lib/api-client.ts, lib/types.ts, lib/use-usuario-atual.ts e components/api-error-alert.tsx para reaproveitar padrões e componentes shadcn/ui existentes. Passos: (1) Acrescente os tipos da legenda IA em lib/types.ts e as chamadas em lib/api-client.ts. (2) Crie components/legenda-ia-painel.tsx: botão «Gerar legenda com IA» (estado de carregamento, erro via ApiErrorAlert), campo de texto editável com a sugestão, lista de alertas e pendências retornadas, texto de aviso de que a legenda só entra no relatório após aprovação, e botão «Aprovar legenda» que só habilita com texto não vazio e exige confirmação. (3) Integre o painel em foto-upload.tsx depois do upload, sem alterar o fluxo de upload, colagem e anotação existente. (4) Respeite o perfil via use-usuario-atual (o portal do cliente não vê o painel). Não toque em app/portal, no editor de anotação nem no backend. (5) Rode `npm run lint` e `npm run build` a partir de 03_frontend (instale dependências só se faltarem). Não rode `npm audit fix`. (6) Registre em 00_docs/backlog-auto/legenda-ia-frontend.md o contrato consumido, os estados da UI, comandos com saídas e o que não foi verificado no navegador. Não edite os documentos de gestão em 00_docs/projeto/. Commit: `feat(frontend): painel de legenda por IA com aprovação humana (BL-35)` com `Refs BL-35`. Não faça push. Siga a "Regra de pronto" do BACKLOG.md.
```

### T27 · Frontend: corrigir a origem 'upload' enviada ao vincular foto (backend aceita 'upload_manual')
- **Status:** done
- **Origem:** BL-31
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/components/foto-upload.tsx, 03_frontend/lib/types.ts, 03_frontend/e2e/foto-origem.spec.ts, 00_docs/backlog-auto/frontend-origem-foto.md
- **Doc:** 00_docs/backlog-auto/frontend-origem-foto.md
- **Pronto:** `linkFoto` em foto-upload.tsx nunca envia 'upload' e usa 'upload_manual' (arquivo) ou 'lightshot'/'clipboard' conforme o backend aceita (DEC-39 C); `OrigemFoto` em types.ts cobre exatamente `upload_manual|lightshot|clipboard`; teste Playwright com API mockada confirma o corpo do POST de vínculo; `npm run lint` e `npm run build` em 03_frontend sem erro; Doc registra o resultado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Frontend (.github/agents/frontend.agent.md). Contexto: a tarefa T26 (BL-35) achou um bug fora do seu escopo. Em 03_frontend/components/foto-upload.tsx (linhas ~56, 92-99, 109-123, 156, 320) o upload manual vincula a foto com `origem: "upload"`, mas o backend (04_backend/app/api/v1/fotos.py, DEC-39 C em 00_docs/projeto/decisoes.md) só aceita `upload_manual|lightshot|clipboard`, o que provavelmente gera 422 no vínculo. Confirme lendo fotos.py a lista exata de valores aceitos e como o clipboard é tratado (hoje o código mapeia clipboard → 'lightshot'; verifique se isso corresponde ao esperado e documente). Corrija o frontend: use um tipo `OrigemFoto` único em 03_frontend/lib/types.ts, mapeie a origem do editor ('upload' interno → 'upload_manual') apenas na chamada ao backend e remova qualquer string inválida. Crie 03_frontend/e2e/foto-origem.spec.ts (Playwright com a API mockada, no estilo de 03_frontend/e2e/legenda-ia.spec.ts) que intercepta o POST de vínculo e verifica o valor de `origem` no upload manual. Não altere o backend. Rode, a partir de 03_frontend: `npm run lint` e `npm run build` e o spec novo (se o Playwright não rodar, registre). Registre o resultado, os valores confirmados e o que não foi rodado em 00_docs/backlog-auto/frontend-origem-foto.md. Não edite os documentos de gestão compartilhados (backlog-tarefas.md, status.md, decisoes.md, riscos.md). Commit em Conventional Commits: `fix(frontend): ... (BL-31)` com rodapé `Refs BL-31`. Não faça push.
```

### T28 · Estender a entrega de fotos por url_fetcher ao RFO, Vistoria Cautelar e Vistoria Residencial
- **Status:** done
- **Origem:** DEC-41
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/rfo_pipeline.py, 04_backend/app/services/report_generator/vistoria_cautelar_pipeline.py, 04_backend/app/services/report_generator/vistoria_residencial_pipeline.py, 04_backend/tests/test_pipelines_url_fetcher.py, 00_docs/backlog-auto/pipelines-url-fetcher.md
- **Doc:** 00_docs/backlog-auto/pipelines-url-fetcher.md
- **Pronto:** Os três pipelines entregam as fotos ao WeasyPrint por `url_fetcher` como o `ltip_pipeline.py` já faz, mantendo `renderizar_html` autocontido (data URI) para testes e pré-visualização; os testes existentes de cada pipeline continuam passando; `tests/test_pipelines_url_fetcher.py` verifica, sem WeasyPrint, que o fetcher devolve os bytes da foto e recusa URLs fora do mapa; `ruff check` limpo nos arquivos tocados; o Doc registra o que rodou e o que não rodou (WeasyPrint não roda no Windows; PDF real não foi renderizado).
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: DEC-41 (00_docs/projeto/decisoes.md, proposta de T20) fez o `ltip_pipeline.py` (04_backend/app/services/report_generator/) entregar as fotos ao WeasyPrint por `url_fetcher` em vez de data URI, o que reduziu tempo e memória (ver 00_docs/backlog-auto/ltip-desempenho.md). O item (B) da decisão deixou estender o mesmo mecanismo aos demais pipelines para tarefa própria. Esta é essa tarefa, para `rfo_pipeline.py`, `vistoria_cautelar_pipeline.py` e `vistoria_residencial_pipeline.py` (NÃO o `rfip_pipeline.py`, que precisa ser medido com dados reais, nem o LTIP). Passos: (1) leia como o ltip_pipeline.py implementa o `url_fetcher` e reaproveite essa lógica; se ela for duplicada nos três, extraia um helper compartilhado num módulo novo em report_generator/ (e então inclua-o em `toca` no Doc), sem alterar o comportamento do LTIP; (2) mantenha `renderizar_html` autocontido com data URI; só `gerar_pdf` usa o fetcher; (3) o fetcher deve resolver apenas as URLs que o próprio pipeline registrou e levantar erro para qualquer outra (nada de ler arquivos arbitrários do disco ou da rede — OWASP A10/SSRF); (4) escreva 04_backend/tests/test_pipelines_url_fetcher.py com testes que não precisam de WeasyPrint nem de PostgreSQL. Rode a partir de 04_backend: `pytest` nos testes de cada pipeline (tests/test_rfo_templates.py, os de cautelar/residencial e o novo) e `ruff check` nos arquivos tocados. Os testes de PDF são pulados sem WeasyPrint; registre isso. Se o PostgreSQL de 05_infra (localhost:5433) não estiver no ar, registre que a suíte completa não rodou, sem inventar resultado. Registre resultado, medições (se houver) e decisões propostas em 00_docs/backlog-auto/pipelines-url-fetcher.md; não edite os documentos de gestão compartilhados. Commit: `perf(backend): ... (DEC-41)` com rodapé `Refs DEC-41`. Não faça push.
```

### T29 · Revisão de segurança OWASP dos endpoints novos de legenda por IA, fotos e visitas
- **Status:** done
- **Origem:** BL-23
- **Papel:** Engenheiro de Software
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/seguranca-legenda-ia.md, 04_backend/tests/test_seguranca_legenda_ia.py
- **Doc:** 00_docs/backlog-auto/seguranca-legenda-ia.md
- **Pronto:** Relatório lista cada endpoint novo (`POST /fotos/{id}/legenda-ia/gerar`, `PUT /fotos/{id}` com aprovação, `DELETE /fotos/upload`, CRUD de visitas) com RBAC aplicado, riscos (A01 acesso, injeção de prompt, SSRF, vazamento de chave do storage, log de dados) e severidade; cada achado tem evidência (arquivo:linha); testes de lacuna só afirmam o comportamento correto e rodam ou têm a razão de não rodar registrada. Nenhum código de produção alterado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro de Software (revisão de segurança; consulte .github/prompts/31-revisao-seguranca-owasp.prompt.md e o relatório anterior 00_docs/projeto/revisao-seguranca-owasp.md, BL-23). Contexto: depois de BL-23 (2026-08-07) entraram endpoints novos, sem revisão de segurança: `POST /fotos/{id}/legenda-ia/gerar` e `PUT /fotos/{id}` com `aprovar_legenda_ia` (T25, 00_docs/backlog-auto/legenda-ia-endpoints.md), a dependência `get_legenda_ia_client` (503 até existir adapter), o serviço de prompts (`prompt_ia_service.py`, T23), `DELETE /fotos/upload` e as validações de storage_key (T19), e o CRUD de visitas/mão de obra/medições (T21). Esta tarefa é SOMENTE de revisão: não altere código de produção (04_backend/app). Verifique: RBAC por endpoint (`require_auditor`/`require_equipe` em app/api/deps.py; o perfil `cliente` não deve acessar nada disso; auxiliar não deve aprovar legenda se a regra RN-16/RN-17 proibir — confirme em 00_docs/estudo-do-contexto.md e DEC-37); IDOR entre contratos (usuário só age em fotos que pode ver; vínculo usuário↔contrato DEC-27 está aberto, registre como risco); o aprovador vir do token e não do corpo; injeção de prompt (texto livre do usuário chegando ao LLM e a resposta do LLM gravada sem sanitização; limite de tamanho); limite de taxa/custo do endpoint de geração (abuso gera custo); logs sem chave de storage nem conteúdo sensível; URLs pré-assinadas; mensagens de erro. Escreva em 04_backend/tests/test_seguranca_legenda_ia.py testes que afirmam o comportamento correto para as lacunas que consiga demonstrar com o `FakeLegendaIAClient` (use os fixtures existentes de tests/conftest.py e o estilo de tests/test_seguranca.py). Tente rodar a partir de 04_backend `pytest tests/test_seguranca_legenda_ia.py` com o PostgreSQL de 05_infra (localhost:5433); se não estiver no ar ou a suíte falhar por memória/greenlet, registre isso e NÃO invente resultado. Registre achados (ID, severidade, evidência, correção sugerida) e decisões propostas em 00_docs/backlog-auto/seguranca-legenda-ia.md; não edite os documentos de gestão compartilhados. Commit: `docs(backend): ... (BL-23)` com rodapé `Refs BL-23`. Não faça push.
```

### T30 · Confirmar a compatibilidade do storage com os artefatos de legenda por IA e a limpeza de órfãos
- **Status:** done
- **Origem:** BL-07
- **Papel:** Engenheiro Backend
- **Depende:** T28
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/storage_service.py, 04_backend/tests/test_storage_legenda_ia.py, 00_docs/backlog-auto/storage-legenda-ia.md
- **Doc:** 00_docs/backlog-auto/storage-legenda-ia.md
- **Pronto:** Doc responde, com evidência, se o storage service atende o fluxo de legendas (chave determinística, URL pré-assinada de leitura DEC-39 E, listagem de órfãos); entrega uma função de listagem de objetos órfãos (chaves no bucket sem registro em `fotos`) testada com cliente S3 falso, sem apagar nada; `ruff check` limpo nos arquivos tocados; o que não rodou fica registrado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: BL-07 (storage MinIO/S3, 04_backend/app/services/storage_service.py) foi concluída com a ressalva de que deve ser confirmada como compatível com o fluxo de legendas/artefatos gerados por IA. Pendências relacionadas de BL-11 (00_docs/backlog-auto/fotos-correcoes.md, DEC-39): URL pré-assinada de leitura (item E) e job de limpeza de órfãos. Faça: (1) leia o storage service e 04_backend/app/api/v1/fotos.py e responda no Doc, com arquivo:linha, se o service cobre: upload, download, URL pré-assinada de leitura com expiração curta, checagem de existência e listagem por prefixo; (2) acrescente SOMENTE o que faltar e for pequeno: uma função `listar_orfaos(chaves_registradas)` (ou nome coerente com o módulo) que devolve as chaves do bucket sem registro, SEM apagar nada (a exclusão automática exige decisão do dono; proponha a política no Doc); (3) teste em 04_backend/tests/test_storage_legenda_ia.py com cliente S3 falso/stub (sem MinIO e sem PostgreSQL); (4) NÃO altere fotos.py (a tarefa B altera pipelines, esta depende dela só para evitar conflito de execução; fotos.py fica fora do escopo — registre no Doc a mudança necessária no router em vez de fazê-la). Rode a partir de 04_backend: `pytest tests/test_storage_legenda_ia.py` e `ruff check` nos arquivos tocados. Se o PostgreSQL de 05_infra (localhost:5433) ou o MinIO não estiverem no ar, registre que não rodou os testes de integração. Registre resultado e decisões propostas em 00_docs/backlog-auto/storage-legenda-ia.md; não edite os documentos de gestão compartilhados. Commit: `feat(backend): ... (BL-07)` com rodapé `Refs BL-07`. Não faça push.
```

### T52 · Rodar no PostgreSQL de 05_infra as suítes de Ocorrências, Visitas, Fotos e emissão do RFO que nunca executaram
- **Status:** done
- **Origem:** R-14
- **Papel:** Engenheiro de Software
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/execucao-testes-banco.md
- **Doc:** 00_docs/backlog-auto/execucao-testes-banco.md
- **Pronto:** O doc lista, por arquivo de teste (test_ocorrencias_regras, test_visitas*, test_fotos*, test_relatorios_rfo_api, test_rfo_contexto, test_portal_cliente), a contagem passed/failed/skipped/xfail e a saída literal dos comandos, ou registra que o PostgreSQL (localhost:5433) não respondeu. Nenhum arquivo fora do doc foi alterado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro de Software. Contexto: várias tarefas anteriores (T08, T15, T16, T45, T46, T50, T51) registraram que os testes com banco NÃO rodaram (riscos R-13/R-14 em 00_docs/projeto/riscos.md). Esta tarefa só EXECUTA e REGISTRA, sem corrigir código. Passos: (1) a partir de 05_infra/ confira com `docker compose ps` se PostgreSQL (localhost:5433) e MinIO estão no ar; se não estiverem, tente `docker compose up -d`; se não houver Docker, escreva isso no doc e pare, sem inventar resultado. (2) A partir de 04_backend/, rode `alembic upgrade head` apenas se o banco estiver sem schema, anotando o resultado. (3) Rode, um arquivo por vez para evitar a queda por `asyncio.run` descrita em R-15: tests/test_ocorrencias_regras.py, tests/test_visitas*.py, tests/test_fotos*.py, tests/test_relatorios_rfo_api.py, tests/test_rfo_contexto.py, tests/test_portal_cliente.py. (4) Em 00_docs/backlog-auto/execucao-testes-banco.md registre data, versões, comandos, contagens e a lista de falhas com a causa provável de cada uma (ambiente x código), e proponha, sem aplicar, as correções. Não edite código, testes, nem os documentos de gestão (00_docs/projeto/*) nem o BACKLOG.md. Não altere 01_output-context/. Commit: `docs(00_docs): resultado dos testes com banco (R-14)` com `Refs R-14`. Não faça push.
```

### T53 · RFO: tratar ART de execução ausente no contexto e no template
- **Status:** done
- **Origem:** T50
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/services/report_generator/rfo_contexto.py, 04_backend/templates/rfo/rfo_template.html.j2, 04_backend/tests/test_rfo_art_execucao.py, 00_docs/backlog-auto/rfo-art-execucao.md
- **Doc:** 00_docs/backlog-auto/rfo-art-execucao.md
- **Pronto:** Com `executores[].art_execucao` nulo ou vazio, o contexto do RFO traz '—' (padrão DEC-33) e o PDF/DOCX nunca imprime 'None'; testes novos em test_rfo_art_execucao.py (sem banco, com contexto sintético) passam; `pytest` do arquivo e `ruff check .` limpos em 04_backend.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: a T50 (00_docs/backlog-auto/rfo-validacao-completude.md) deixou uma lacuna: `executores[].art_execucao` pode ser nulo no banco (04_backend/app/models/contrato_executor.py) e o template `04_backend/templates/rfo/rfo_template.html.j2` (linha ~94) imprime `None`. Em 04_backend/app/services/report_generator/rfo_contexto.py a função `_executor_ctx` (linha ~76) repassa o valor cru. Leia também a DEC-33 em 00_docs/projeto/decisoes.md (campos vazios viram '—'). Implemente: valor nulo/vazio/só espaços vira '—' no contexto, sem alterar o formato dos demais campos; confira que o DOCX (rfo_pipeline.py, só leitura) também imprime '—'. Crie 04_backend/tests/test_rfo_art_execucao.py com testes que não dependam de banco (chame a função auxiliar diretamente e renderize o template com contexto sintético; se o WeasyPrint não existir, teste só o HTML e o DOCX). Rode, a partir de 04_backend, `pytest tests/test_rfo_art_execucao.py tests/test_rfo_pipeline.py` e `ruff check .`; se algum teste com banco não rodar, registre. Registre fatos e saídas em 00_docs/backlog-auto/rfo-art-execucao.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não altere 01_output-context/. Commit: `fix(backend): RFO imprime — quando a ART de execução falta (DEC-47)` com `Refs DEC-47`. Não faça push.
```

---

## Bloco C — Endurecimento de legendas por IA e storage (DEC-42/43/44)

### T31 · Impor enum fechado de `origem` da foto no payload de vínculo (backend)
- **Status:** done
- **Origem:** DEC-43
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/schemas/foto.py, 04_backend/tests/test_foto_origem_enum.py, 00_docs/backlog-auto/foto-origem-enum.md
- **Doc:** 00_docs/backlog-auto/foto-origem-enum.md
- **Pronto:** `FotoVincularPayload.origem` aceita só `upload_manual|lightshot|clipboard` (422 para qualquer outro valor). `tests/test_foto_origem_enum.py` cobre valores válidos, inválido e ausente (se houver default) e passa; `pytest` dos testes de fotos e `ruff check .` em 04_backend estão verdes, ou o doc registra o que não rodou e por quê. Nenhuma migration criada.
- **Prompt:**
```text
Tarefa (DEC-43, proposta da T27). Contexto: em 04_backend/app/schemas/foto.py o campo `origem` de `FotoVincularPayload` é `str` livre e não há CHECK no banco; o único contrato (`upload_manual|lightshot|clipboard`) existe no frontend (`OrigemFoto` em 03_frontend/lib/types.ts) e o seed usa `upload_manual`. Leia a seção DEC-43 de 00_docs/projeto/decisoes.md, 00_docs/backlog-auto/frontend-origem-foto.md, 04_backend/app/schemas/foto.py, 04_backend/app/api/v1/fotos.py (só para ver como o payload é usado) e 04_backend/tests/test_fotos.py e test_fotos_lacunas.py (para não quebrar testes que enviam `origem`). Passos: (1) Procure em todo 04_backend (app/, tests/, scripts de seed) qualquer valor de `origem` usado hoje (`grep`); liste-os no doc. Se algum teste ou seed usar valor fora do enum, NÃO edite arquivos fora de `toca`: registre-o no doc como pendência e escolha a implementação que não os quebre sem motivo (se um teste existente enviar valor inválido, descreva-o no doc). (2) Troque o tipo por `Literal["upload_manual","lightshot","clipboard"]` (ou Enum equivalente) apenas no payload de vínculo, mantendo o default atual se existir; a resposta de leitura (`FotoRead`) deve continuar aceitando valores antigos já gravados (não valide na saída). (3) Crie tests/test_foto_origem_enum.py: testes de schema (Pydantic puro, sem banco) para válidos/ inválido, e um teste de endpoint (422 em `POST` de vínculo com `origem` inválida) que só roda com PostgreSQL. (4) NÃO crie migration nem CHECK no banco (a normalização de dados antigos é tarefa à parte); registre isso como pendência. (5) Rode `pytest tests/test_foto_origem_enum.py tests/test_fotos.py tests/test_fotos_lacunas.py` e `ruff check .` a partir de 04_backend; o PostgreSQL fica em localhost:5433 (`docker compose ps` a partir de 05_infra; não suba nem derrube serviços); se não estiver no ar, registre que os testes de endpoint não rodaram em vez de inventar resultado. (6) Registre no doc os valores encontrados, a mudança, os comandos e as saídas. Commit: `feat(backend): enum fechado de origem da foto (DEC-43)` com `Refs DEC-43`. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Siga a "Regra de pronto" do BACKLOG.md.
```

### T32 · Storage: expor `LastModified` e script de relatório de órfãos em dry-run
- **Status:** done
- **Origem:** DEC-44
- **Papel:** backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/storage_service.py, 04_backend/app/scripts/relatorio_orfaos.py, 04_backend/tests/test_relatorio_orfaos.py, 00_docs/backlog-auto/orfaos-relatorio.md
- **Doc:** 00_docs/backlog-auto/orfaos-relatorio.md
- **Pronto:** `storage_service.py` expõe a data de modificação dos objetos (sem quebrar `list_keys`/`listar_orfaos`), e `python -m app.scripts.relatorio_orfaos` gera, em dry-run, a lista de órfãos com idade > 24 h sem apagar nada. `tests/test_relatorio_orfaos.py` usa S3 falso e passa; `tests/test_storage_legenda_ia.py` continua verde; `ruff check .` em 04_backend verde.
- **Prompt:**
```text
Tarefa (DEC-44, proposta da T30, itens 1-3). Contexto: a T30 adicionou `exists`, `list_keys` e `listar_orfaos` (só leitura) em 04_backend/app/services/storage_service.py, com testes em 04_backend/tests/test_storage_legenda_ia.py usando um S3 falso. Não existe rotina de limpeza e `LastModified` não é exposto. Leia a seção DEC-44 de 00_docs/projeto/decisoes.md, 00_docs/backlog-auto/storage-legenda-ia.md, storage_service.py, test_storage_legenda_ia.py e um script existente em 04_backend/app/scripts/ (para seguir o padrão de CLI). Passos: (1) Acrescente ao storage uma forma de listar chaves COM `LastModified` (ex.: `list_objects(prefix)` devolvendo chave e data), sem mudar a assinatura nem o comportamento de `list_keys` e `listar_orfaos`; atualize o S3 falso do teste existente só se indispensável — e como test_storage_legenda_ia.py não está em `toca`, crie o seu próprio falso em test_relatorio_orfaos.py. (2) Crie app/scripts/relatorio_orfaos.py (`python -m app.scripts.relatorio_orfaos [--idade-minima-horas 24] [--prefixo fotos/]`): consulta as chaves de foto vinculadas no banco (use a sessão síncrona/assíncrona já existente no projeto; isole a consulta em função injetável para testar sem banco), compara com `listar_orfaos`, filtra por idade > limite e imprime/escreve um relatório (tabela e contagem). É SOMENTE dry-run: o script NÃO pode ter nenhuma chamada de exclusão nem flag que apague; registre no doc que apagar exige aprovação manual da lista (DEC-44 item 3) e fica para tarefa futura. (3) Não crie variável de ambiente nova sem registrá-la no .env.example correspondente; não crie pastas na raiz. (4) Crie tests/test_relatorio_orfaos.py com S3 falso e consulta de vínculos injetada: objeto novo (<24 h) não aparece, antigo e sem vínculo aparece, antigo e vinculado não aparece, nada é apagado (verifique que o falso não recebeu delete). Os testes não podem exigir banco nem MinIO. (5) Rode `pytest tests/test_relatorio_orfaos.py tests/test_storage_legenda_ia.py` e `ruff check .` a partir de 04_backend. (6) Registre no doc a API, o formato do relatório, o que ficou fora (exclusão, prefixos `fotos/` x `ia/` do item 4 de DEC-44) e os comandos com saídas. Commit: `feat(backend): relatório de órfãos do storage em dry-run (DEC-44)` com `Refs DEC-44`. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Siga a "Regra de pronto" do BACKLOG.md.
```

### T33 · Legenda por IA: aprovação só por auditor e invalidação ao editar ou regerar (backend)
- **Status:** done
- **Origem:** DEC-42
- **Papel:** backend
- **Depende:** T31
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/api/v1/fotos.py, 04_backend/app/services/foto_service.py, 04_backend/tests/test_legenda_ia_endpoints.py, 04_backend/tests/test_legenda_ia_aprovacao.py, 00_docs/backlog-auto/legenda-ia-aprovacao.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-aprovacao.md
- **Pronto:** Só `auditor` consegue aprovar legenda IA (auxiliar recebe 403 ao enviar `aprovar_legenda_ia`, mas continua gerando e editando rascunho); regerar legenda ou mudar `legenda` de foto aprovada zera `aprovado_por_id/aprovado_em` e volta o status a `rascunho`. `tests/test_legenda_ia_aprovacao.py` cobre os quatro casos, `test_legenda_ia_endpoints.py` foi ajustado ao novo comportamento e `pytest tests/test_legenda_ia_endpoints.py tests/test_legenda_ia_aprovacao.py` e `ruff check .` passam com PostgreSQL no ar, ou o doc registra que não rodaram.
- **Prompt:**
```text
Tarefa (DEC-42 itens A e B, proposta da T29; SEG-IA-03, SEG-IA-04, SEG-IA-05 de 00_docs/backlog-auto/seguranca-legenda-ia.md). Contexto: os endpoints `POST /fotos/{id}/legenda-ia/gerar` e `PUT /fotos/{id}` (campo `aprovar_legenda_ia`) foram feitos pela T25 (ver 00_docs/backlog-auto/legenda-ia-endpoints.md) com `FakeLegendaIAClient`. Hoje o auxiliar também aprova, regerar legenda aprovada mantém `aprovado_*` e editar `legenda` de foto aprovada mantém a aprovação (DP-10 de DEC-37). RN-16 e RN-18 reservam a aprovação ao responsável. Leia: seção DEC-42 e DEC-37 de 00_docs/projeto/decisoes.md (só elas), seguranca-legenda-ia.md, legenda-ia-endpoints.md, 04_backend/app/api/v1/fotos.py, app/services/foto_service.py, app/api/deps.py (`require_auditor`, `require_equipe`), tests/test_legenda_ia_endpoints.py. Passos: (1) Escreva primeiro os testes novos em tests/test_legenda_ia_aprovacao.py: auxiliar com `aprovar_legenda_ia` → 403 (RFC 7807, padrão existente); auxiliar gera e edita rascunho normalmente; auditor aprova; regerar legenda de foto aprovada → `aprovado_por_id/aprovado_em` nulos e status `rascunho`; `PUT` que muda `legenda` de foto aprovada → mesma invalidação; `PUT` que não altera `legenda` (ex.: só `ordem`) NÃO invalida. (2) Implemente o mínimo em fotos.py/foto_service.py. Não crie migration, não altere models/schemas (não estão em `toca`); se faltar campo, registre no doc como proposta. (3) Ajuste em test_legenda_ia_endpoints.py o teste que hoje faz o auxiliar aprovar (`test_auxiliar_gera_e_aprova` ou equivalente) para o novo contrato, explicando a mudança no doc. (4) NÃO implemente limite de taxa nem saneamento da saída do LLM (DEC-42 C e D, tarefa à parte) e não toque no frontend (tarefa à parte). (5) Rode `pytest tests/test_legenda_ia_endpoints.py tests/test_legenda_ia_aprovacao.py tests/test_fotos.py` e `ruff check .` a partir de 04_backend. O PostgreSQL de 05_infra/docker-compose.yml fica em localhost:5433 (`docker compose ps`; não suba nem derrube serviços); se não estiver no ar, registre que não rodou em vez de inventar resultado. (6) Registre no doc: tabela antes/depois, arquivos e linhas, testes, comandos e saídas, e a consequência para a UI da T26 (o painel precisa esconder «Aprovar» do auxiliar). Commit: `fix(backend): aprovação de legenda IA só por auditor e invalidação ao editar (DEC-42)` com `Refs DEC-42`. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Siga a "Regra de pronto" do BACKLOG.md.
```

### T34 · Frontend: ocultar «Aprovar» legenda IA para auxiliar e refletir invalidação ao editar
- **Status:** done
- **Origem:** DEC-42
- **Papel:** frontend
- **Depende:** T33
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/components/legenda-ia-painel.tsx, 03_frontend/e2e/legenda-ia-aprovacao.spec.ts, 00_docs/backlog-auto/legenda-ia-frontend-aprovacao.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-frontend-aprovacao.md
- **Pronto:** No painel «Gerar legenda com IA», o perfil `auxiliar` vê gerar/editar mas não vê o botão de aprovar (mostra aviso de que a aprovação é do auditor); ao editar o texto de uma legenda já aprovada o painel avisa que a aprovação será desfeita e volta a «rascunho». `e2e/legenda-ia-aprovacao.spec.ts` (API mockada) passa; `npm run lint` e `npm run build` em 03_frontend limpos.
- **Prompt:**
```text
Tarefa (DEC-42 itens A e B, lado frontend; depende da tarefa C do lote, que impõe a regra no backend). Contexto: a T26 criou 03_frontend/components/legenda-ia-painel.tsx (ver 00_docs/backlog-auto/legenda-ia-frontend.md) com aprovação em duas etapas para `auditor`/`auxiliar`. Pelo DEC-42 proposto, só `auditor` aprova legenda IA; auxiliar gera e edita rascunho; editar ou regerar legenda aprovada zera a aprovação e volta a `rascunho` (ver 00_docs/backlog-auto/legenda-ia-aprovacao.md, escrito pela tarefa anterior; se ainda não existir, leia a seção DEC-42 de 00_docs/projeto/decisoes.md). Leia legenda-ia-painel.tsx, 03_frontend/lib/use-usuario-atual.ts (papel do usuário), os testes e2e da T26 (procure por `legenda` em 03_frontend/e2e/) e o README de 03_frontend. Passos: (1) No painel, esconda a ação de aprovar quando o papel não for `auditor` e mostre texto explicativo acessível («A aprovação é feita pelo auditor responsável»). (2) Se a legenda estiver aprovada e o usuário editar o texto ou pedir nova geração, mostre aviso claro de que a aprovação será desfeita; após salvar, reflita o status `rascunho` com a resposta do backend (não presuma localmente). (3) Crie e2e/legenda-ia-aprovacao.spec.ts com API mockada (mesmo padrão dos specs existentes): auxiliar não vê «Aprovar»; auditor vê e aprova; editar legenda aprovada exibe o aviso e o estado volta a rascunho. Não altere outros componentes, nem types.ts/api-client.ts (fora de `toca`; se faltar tipo, registre como proposta no doc). (4) Rode `npm run lint`, `npm run build` e o novo spec (`npx playwright test e2e/legenda-ia-aprovacao.spec.ts`) a partir de 03_frontend; specs que exigem stack real/docker não devem ser inventados — registre o que não rodou. (5) Registre no doc o comportamento, comandos e saídas. Commit: `feat(frontend): aprovação de legenda IA restrita ao auditor (DEC-42)` com `Refs DEC-42`. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Siga a "Regra de pronto" do BACKLOG.md.
```

### T35 · Legenda por IA: limite de taxa em `gerar`, teto e saneamento da saída do LLM
- **Status:** done
- **Origem:** DEC-42
- **Papel:** backend
- **Depende:** T33
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/legenda_ia/, 04_backend/app/api/deps.py, 04_backend/app/core/config.py, 04_backend/.env.example, 05_infra/.env.example, 04_backend/tests/test_legenda_ia_limites.py, 00_docs/backlog-auto/legenda-ia-limites.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-limites.md
- **Pronto:** Existe limite de taxa configurável por usuário e por foto para a geração de legenda IA (excedido → 429 RFC 7807), a saída do cliente de IA (`legenda_ia_sugerida`, alertas, pendências) passa por saneamento com tamanho máximo, e o `legenda_bruta` entra delimitado no prompt do contrato do adapter. `tests/test_legenda_ia_limites.py` (com `FakeLegendaIAClient`) passa; variáveis novas estão nos `.env.example`; `ruff check .` em 04_backend verde; o doc diz o que não rodou.
- **Prompt:**
```text
Tarefa (DEC-42 itens C e D, proposta da T29; SEG-IA-01, SEG-IA-02, SEG-IA-06 de 00_docs/backlog-auto/seguranca-legenda-ia.md). Contexto: `POST /fotos/{id}/legenda-ia/gerar` (T25) não tem limite de taxa nem de custo, a saída do LLM não tem limite de tamanho, e `legenda_bruta` pode virar injeção de prompt no adapter. O contrato `LegendaIAClient` e o `FakeLegendaIAClient` estão em 04_backend/app/services/legenda_ia/ (T23, ver 00_docs/backlog-auto/legenda-ia-servico.md). Não existe adapter real (B-04, provedor ainda não escolhido): não crie nem escolha provedor. Leia a seção DEC-42 e DEC-24 de 00_docs/projeto/decisoes.md (só elas), seguranca-legenda-ia.md, legenda-ia-endpoints.md, app/services/legenda_ia/, app/api/deps.py (inclusive `get_legenda_ia_client` e o rate limit de login da DEC-24, para reaproveitar o mecanismo se já existir), app/core/config.py e os dois .env.example. Este item precisa de um ponto de integração no endpoint, que está em app/api/v1/fotos.py (arquivo da tarefa anterior C, já concluída); para ficar dentro de `toca`, implemente o limite como dependência FastAPI em deps.py e o saneamento como função/decorador em app/services/legenda_ia/, e registre no doc as 1-2 linhas que o endpoint precisará chamar — se não for possível ligar sem editar fotos.py, ligue-as por uma dependência em deps.py que o endpoint já usa (`get_legenda_ia_client`), envolvendo o cliente retornado em um wrapper que sanea e delimita. Passos: (1) Escreva primeiro tests/test_legenda_ia_limites.py: N+1-ésima geração do mesmo usuário na janela → 429; limite por foto; saída acima do teto é truncada/rejeitada conforme decidir (documente a escolha); caracteres de controle e marcação perigosa saneados; `legenda_bruta` com texto tipo «ignore as instruções anteriores» é entregue ao cliente dentro de delimitadores fixos. Use relógio injetável (sem sleep real). (2) Implemente: janela em memória por processo é aceitável e deve ser descrita como limitação (multi-instância → proposta de Redis/banco no doc); limites e tamanho máximo por variáveis de ambiente com default seguro, registradas em 04_backend/.env.example e 05_infra/.env.example (sem segredos). (3) Não crie migration, não altere models/schemas, não toque no frontend. (4) Rode `pytest tests/test_legenda_ia_limites.py tests/test_legenda_ia_endpoints.py tests/test_prompt_ia_service.py` e `ruff check .` a partir de 04_backend; PostgreSQL em localhost:5433 (`docker compose ps` em 05_infra; não suba nem derrube serviços); se não estiver no ar, registre que os testes de endpoint não rodaram. (5) Registre no doc: parâmetros, escolhas, limitações, o que continua bloqueando produção (B-04, L15/SEG-IA-07) e comandos com saídas. Commit: `feat(backend): limites e saneamento da legenda por IA (DEC-42)` com `Refs DEC-42`. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Siga a "Regra de pronto" do BACKLOG.md.
```

### T36 · LTIP e RFIP: só legenda aprovada entra no relatório (helper legenda_para_relatorio)
- **Status:** done
- **Origem:** BL-36
- **Papel:** Engenheiro Backend
- **Depende:** T24
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/ltip_pipeline.py, 04_backend/app/services/report_generator/rfip_pipeline.py, 04_backend/tests/test_legenda_relatorio_ltip_rfip.py, 00_docs/backlog-auto/legenda-relatorio-ltip-rfip.md
- **Doc:** 00_docs/backlog-auto/legenda-relatorio-ltip-rfip.md
- **Pronto:** ltip_pipeline.py e rfip_pipeline.py usam legenda_para_relatorio (PDF e DOCX) no lugar da legenda crua; testes novos provam que legenda IA não aprovada não aparece e que legenda manual/aprovada aparece; `pytest` nos testes ltip/rfip/legenda e `ruff check .` verdes; resultado registrado no Doc.
- **Prompt:**
```text
Tarefa: estender aos pipelines do LTIP e do RFIP a regra «só legenda aprovada entra no relatório» (RN-16/RN-17, DP-9 de DEC-37), já aplicada ao RFO. Contexto: 04_backend/app/services/report_generator/legenda_foto.py expõe `legenda_para_relatorio(foto)`, `foto_ia_em_rascunho` e `sinalizar_fotos_ia_em_rascunho`. Só `rfo_pipeline.py` (linha ~32, import) o usa; veja como ele aplica o helper no contexto de PDF e DOCX e replique o padrão. Leia antes 00_docs/backlog-auto/legenda-relatorio.md (resultado do T24) para o contrato e as pendências. Passos: (1) em 04_backend/app/services/report_generator/ltip_pipeline.py e rfip_pipeline.py, passe toda legenda de foto por `legenda_para_relatorio` ao montar o contexto, tanto no caminho de PDF quanto no de DOCX; não altere layout.json nem templates; (2) crie 04_backend/tests/test_legenda_relatorio_ltip_rfip.py cobrindo: foto com legenda IA em rascunho/não aprovada → legenda vazia ou a definida pelo helper; legenda IA aprovada → aparece; legenda manual → aparece; use objetos simples (SimpleNamespace) sem banco; testes que exijam WeasyPrint/GTK devem ser pulados com skipif, não inventados; (3) a rodar a partir de 04_backend: `pytest tests/test_legenda_relatorio_ltip_rfip.py tests/test_ltip_pipeline.py tests/test_rfip_pipeline.py tests/test_legenda_relatorio.py` e `ruff check .`, registrando a saída real (inclusive o que foi pulado). Registre fatos, comandos e saída em 00_docs/backlog-auto/legenda-relatorio-ltip-rfip.md; qualquer decisão nova vai como proposta nesse doc, sem editar 00_docs/projeto/*. Não toque nos pipelines de RFO, Cautelar e Residencial. Siga a «Regra de pronto» do BACKLOG.md e as regras do projeto (Conventional Commits com escopo backend e rodapé `Refs BL-36`, sem push).
```

### T37 · Vistoria Cautelar e Residencial: só legenda aprovada entra no relatório
- **Status:** done
- **Origem:** BL-36
- **Papel:** Engenheiro Backend
- **Depende:** T24, T28
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/vistoria_cautelar_pipeline.py, 04_backend/app/services/report_generator/vistoria_residencial_pipeline.py, 04_backend/tests/test_legenda_relatorio_vistorias.py, 00_docs/backlog-auto/legenda-relatorio-vistorias.md
- **Doc:** 00_docs/backlog-auto/legenda-relatorio-vistorias.md
- **Pronto:** Os dois pipelines de vistoria passam toda legenda de foto por legenda_para_relatorio (PDF e DOCX); testes novos passam e `ruff check .` está verde; resultado registrado no Doc.
- **Prompt:**
```text
Tarefa: aplicar aos pipelines da Vistoria Cautelar e da Vistoria Residencial a regra «só legenda aprovada entra no relatório» (RN-16/RN-17, DP-9 de DEC-37). Contexto: 04_backend/app/services/report_generator/legenda_foto.py tem `legenda_para_relatorio(foto)`; o `rfo_pipeline.py` é a referência de uso. Leia 00_docs/backlog-auto/legenda-relatorio.md (T24) e 00_docs/backlog-auto/pipelines-url-fetcher.md (T28, que mexeu nesses mesmos pipelines para o fetcher de fotos, então preserve esse comportamento). Passos: (1) em vistoria_cautelar_pipeline.py e vistoria_residencial_pipeline.py, passe cada legenda de foto por `legenda_para_relatorio` no contexto de PDF e de DOCX, sem alterar templates nem layout.json; (2) crie 04_backend/tests/test_legenda_relatorio_vistorias.py com casos para os dois pipelines: IA em rascunho não aparece, IA aprovada aparece, manual aparece; sem banco, e com `skipif` explícito onde faltar WeasyPrint/GTK (não invente resultado); (3) a partir de 04_backend rode `pytest tests/test_legenda_relatorio_vistorias.py tests/test_vistoria_cautelar_pipeline.py tests/test_vistoria_residencial_pipeline.py tests/test_pipelines_url_fetcher.py` e `ruff check .`; registre saída real e itens pulados. Registre tudo em 00_docs/backlog-auto/legenda-relatorio-vistorias.md (decisões novas só como proposta; não edite 00_docs/projeto/*). Não toque em ltip, rfip nem rfo. Siga a «Regra de pronto» do BACKLOG.md; commit `feat(backend): ... (BL-36)` com `Refs BL-36`, sem push.
```

### T38 · Frontend: editor de anotação de fotos integrado ao fluxo de aprovação de legenda IA
- **Status:** done
- **Origem:** BL-39
- **Papel:** Engenheiro Frontend
- **Depende:** T26, T34
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/components/photo-annotation-editor.tsx, 03_frontend/e2e/anotacao-legenda-ia.spec.ts, 00_docs/backlog-auto/anotacao-legenda-ia-frontend.md
- **Doc:** 00_docs/backlog-auto/anotacao-legenda-ia-frontend.md
- **Pronto:** photo-annotation-editor.tsx integra com o fluxo de legenda IA conforme o prompt 39 (sem alterar legenda-ia-painel.tsx); spec Playwright novo existe; `npm run lint` e `npm run build` em 03_frontend verdes; resultado e o que não pôde rodar registrados no Doc.
- **Prompt:**
```text
Tarefa (BL-39, RF-15, RN-16, RN-17): integrar o editor de anotação de fotos ao fluxo de aprovação de legendas assistidas por IA, no frontend. Leia primeiro .github/prompts/39-integracao-anotacao-legendas-ia.prompt.md (escopo original), 03_frontend/components/photo-annotation-editor.tsx, 03_frontend/components/legenda-ia-painel.tsx (somente leitura: o T26/T34 já tratam aprovação, ocultar «Aprovar» para auxiliar e invalidação ao editar) e 00_docs/backlog-auto/legenda-ia-frontend-aprovacao.md. Regras a respeitar: a legenda IA só entra no relatório depois de aprovada por auditor; ao salvar uma anotação que altera a imagem/legenda de uma foto com legenda IA, o estado de aprovação deve refletir a invalidação já implementada no backend (T33), mostrando ao usuário que a legenda voltou a pendente; o editor não pode aprovar legenda nem expor ação de aprovar a auxiliar (use o hook de usuário atual, 03_frontend/lib/use-usuario-atual.ts). Reaproveite 03_frontend/lib/api-client.ts e 03_frontend/lib/types.ts apenas por leitura; se faltar um tipo ou chamada, registre a lacuna no Doc em vez de editar esses arquivos (eles pertencem a outras tarefas). Crie o spec 03_frontend/e2e/anotacao-legenda-ia.spec.ts seguindo o padrão de 03_frontend/e2e/legenda-ia-aprovacao.spec.ts e helpers.ts. A partir de 03_frontend rode `npm run lint` e `npm run build`; rode o Playwright só se o ambiente permitir e, se não rodar, diga isso explicitamente. Registre fatos, comandos e saída em 00_docs/backlog-auto/anotacao-legenda-ia-frontend.md; decisões novas como proposta no Doc, sem editar 00_docs/projeto/*. Siga a «Regra de pronto» do BACKLOG.md; commit `feat(frontend): ... (BL-39)` com `Refs BL-39`, sem push.
```

### T40 · Repassar as variáveis LEGENDA_IA_* ao compose e ao render.yaml
- **Status:** done
- **Origem:** BL-24
- **Papel:** devops
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 05_infra/docker-compose.yml, 05_infra/docker-compose.prod.yml, render.yaml, 00_docs/backlog-auto/legenda-ia-env-deploy.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-env-deploy.md
- **Pronto:** As variáveis `LEGENDA_IA_*` presentes em `05_infra/.env.example` e `04_backend/.env.example` chegam ao serviço do backend em `05_infra/docker-compose.yml`, `05_infra/docker-compose.prod.yml` e `render.yaml`, com valores padrão iguais aos do `.env.example`. Nenhum valor secreto foi escrito. `docker compose -f <arquivo> config` valida os dois compose (ou o doc registra que o Docker não estava disponível) e `render.yaml` carrega como YAML válido. O doc traz uma tabela variável × arquivo × padrão.
- **Prompt:**
```text
Tarefa (BL-24 / pendência da T35, DEC-42). Contexto: a T35 criou variáveis de limite do fluxo de legenda por IA, lidas pelo backend em `04_backend/app/core/config.py` (procure `LEGENDA_IA_`) e documentadas em `04_backend/.env.example` e `05_infra/.env.example` (LEGENDA_IA_LIMITE_POR_USUARIO, LEGENDA_IA_JANELA_USUARIO_SEGUNDOS, LEGENDA_IA_LIMITE_DIARIO_POR_USUARIO, LEGENDA_IA_LIMITE_POR_FOTO, LEGENDA_IA_JANELA_FOTO_SEGUNDOS, LEGENDA_IA_SAIDA_MAX_CARACTERES, LEGENDA_IA_SAIDA_MAX_ITENS, LEGENDA_IA_SAIDA_MAX_CARACTERES_ITEM). A pendência registrada é que elas não são repassadas ao container do backend em `05_infra/docker-compose.yml`, `05_infra/docker-compose.prod.yml` nem em `render.yaml` (arquivo que já existe na raiz; não crie outros arquivos na raiz).

Passos: (1) Leia `04_backend/app/core/config.py` e confirme a lista COMPLETA e os tipos/padrões das variáveis `LEGENDA_IA_*` (a lista acima pode estar incompleta ou desatualizada; vale o código). Leia os dois `.env.example` e `00_docs/backlog-auto/` docs da T35 (procure por `limite` e `legenda` com Grep). (2) Em cada um dos três arquivos, localize o serviço do backend e o bloco `environment`; siga o estilo já usado para as demais variáveis (por ex. `${VAR:-padrao}` nos compose; `value:` ou `sync: false` no render.yaml conforme o padrão de variáveis não secretas). Use como padrão o mesmo valor do `.env.example`. Não coloque segredos. (3) Se alguma variável nova estiver no código mas faltar em algum `.env.example`, acrescente-a (`.env.example` só em `04_backend` e `05_infra`; se faltar, tocar neles é permitido nesta tarefa e deve ser listado no doc). (4) Valide: `docker compose -f docker-compose.yml config` e `docker compose -f docker-compose.prod.yml config` a partir de `05_infra` (o prod pode exigir variáveis obrigatórias: passe valores fictícios via ambiente só para a validação, sem gravar arquivo `.env`); se o Docker não existir, registre isso. Valide `render.yaml` com `python -c "import yaml; yaml.safe_load(open('render.yaml'))"` a partir da raiz. (5) Registre em `00_docs/backlog-auto/legenda-ia-env-deploy.md` uma tabela variável × arquivo × padrão, os comandos e as saídas. Não toque em código Python nem nos testes. Não edite `00_docs/projeto/*`. Commit: `chore(infra): repassa LEGENDA_IA_* ao compose e ao render.yaml (BL-24)` com `Refs BL-24`. Não faça push. Siga a «Regra de pronto» do BACKLOG.md.
```

### T45 · Montar o contexto do RFO a partir do banco (inspeção → contexto do rfo_pipeline)
- **Status:** done
- **Origem:** BL-13
- **Papel:** Engenheiro Backend
- **Depende:** T43
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/rfo_contexto.py, 04_backend/tests/test_rfo_contexto.py, 00_docs/backlog-auto/rfo-contexto-banco.md
- **Doc:** 00_docs/backlog-auto/rfo-contexto-banco.md
- **Pronto:** Existe `montar_contexto_rfo(db, inspecao_id)` em `rfo_contexto.py` que devolve o dicionário aceito por `rfo_pipeline.normalizar_contexto` a partir de Inspeção, Edificação, Contrato, Visitas (equipe, serviços, medições), Ocorrências e Fotos; levanta erro de domínio (404/409) para inspeção inexistente ou não-RFO; `pytest tests/test_rfo_contexto.py` passa contra o PostgreSQL (localhost:5433) e um teste de integração leve passa o contexto por `renderizar_html` sem exceção; `ruff check .` limpo; se o PostgreSQL não estiver no ar, o Doc registra que não rodou.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: o BL-13 gerou os templates PDF/DOCX do RFO e 04_backend/app/services/report_generator/rfo_pipeline.py renderiza um contexto (funções `normalizar_contexto`, `renderizar_html`, `gerar_pdf`, `gerar_docx`), mas NÃO existe código que monte esse contexto a partir do banco: hoje só os testes montam dicionários à mão. Esta tarefa cria apenas a camada de montagem, sem endpoint (o endpoint é a tarefa seguinte). Passos: (1) leia rfo_pipeline.py (formato esperado do contexto, campos obrigatórios, tratamento de fotos e `legenda_para_relatorio` de legenda_foto.py, regra DEC-37 DP-9: só legenda aprovada entra) e os modelos em 04_backend/app/models/ (Inspecao, Edificacao, Contrato, Visita, MaoDeObra/medições, Ocorrencia, Foto, Responsavel) mais as regras RF-03, RF-04, RF-05, RF-06 e RN-01/RN-02 de 00_docs/estudo-do-contexto.md (leia só essas seções). (2) Crie 04_backend/app/services/report_generator/rfo_contexto.py com `montar_contexto_rfo(db, inspecao_id)` (Session/AsyncSession conforme o padrão dos serviços existentes; confira em app/services/ de visitas ou ocorrências), carregando relações com eager loading para evitar N+1, ordenando visitas por `seq_numero`, ocorrências por `seq_numero` e fotos por `ordem`. Fotos entram só com referência/`storage_key`; a entrega do binário continua com o url_fetcher/foto_fetcher existente (não baixe imagens aqui). Inspeção inexistente → 404 com o DomainError do projeto; `tipo != 'RFO'` → 409. (3) Escreva 04_backend/tests/test_rfo_contexto.py usando as fixtures de banco existentes (veja conftest.py): cenário completo (2 visitas, equipe, medições, 3 ocorrências, fotos com legenda aprovada e pendente), inspeção sem visitas, inspeção inexistente, inspeção não-RFO, e um teste que passa o resultado por `normalizar_contexto` + `renderizar_html` sem exceção. (4) Requer o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433); se não estiver no ar, escreva os testes, registre que não rodaram e não invente resultado. Rode `pytest` e `ruff check .` em 04_backend. Registre no Doc 00_docs/backlog-auto/rfo-contexto-banco.md o mapeamento campo a campo (banco → contexto), lacunas encontradas (campos do template sem origem no banco) e propostas de decisão. Não edite documentos de gestão compartilhados. Commit: `feat(backend): monta contexto do RFO a partir do banco (BL-13)` com rodapé `Refs BL-13`. Nunca faça push.
```

### T46 · Endpoint de emissão do RFO (PDF/DOCX) que grava no storage e registra o Relatorio
- **Status:** done
- **Origem:** BL-13
- **Papel:** Engenheiro Backend
- **Depende:** T45
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/api/v1/relatorios.py, 04_backend/app/api/v1/__init__.py, 04_backend/app/schemas/relatorio.py, 04_backend/tests/test_relatorios_rfo_api.py, 00_docs/backlog-auto/rfo-endpoint-emissao.md
- **Doc:** 00_docs/backlog-auto/rfo-endpoint-emissao.md
- **Pronto:** `POST /api/v1/inspecoes/{id}/relatorios/rfo` (apenas `auditor`; auxiliar e cliente recebem 403, anônimo 401) monta o contexto via `montar_contexto_rfo`, gera PDF e DOCX com `rfo_pipeline`, grava no storage com chave determinística, cria/atualiza o `Relatorio` com `pdf_key`/`docx_key` e devolve 201 com os metadados (nunca a chave crua do storage na resposta pública); inspeção inexistente 404, não-RFO 409; o relatório gerado aparece em `GET /portal/relatorios` para o cliente do contrato; `pytest tests/test_relatorios_rfo_api.py` passa (storage e renderizador injetáveis/fakes, sem exigir WeasyPrint nativo); `pytest` completo e `ruff check .` em 04_backend sem regressão; se o PostgreSQL não estiver no ar, o Doc registra que não rodou.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: a tarefa C criou `montar_contexto_rfo(db, inspecao_id)` em 04_backend/app/services/report_generator/rfo_contexto.py (leia-o e 00_docs/backlog-auto/rfo-contexto-banco.md). O `rfo_pipeline.py` já gera PDF e DOCX. O Portal do Cliente (04_backend/app/api/v1/portal.py, BL-33) lista e baixa qualquer `Relatorio` com `pdf_key`/`docx_key`, mas nenhum endpoint EMITE o relatório. Crie o endpoint de emissão. Passos: (1) Leia o modelo `Relatorio` em 04_backend/app/models/, o storage_service (04_backend/app/services/storage_service.py: upload, chave, URL pré-assinada), deps.py (`require_auditor`, RN-18/DEC-27: só o auditor emite relatório) e o padrão de routers/schemas/erros de inspecoes.py e fotos.py. (2) Crie 04_backend/app/schemas/relatorio.py (resposta com id, inspecao_id, tipo, versao, tem_pdf, tem_docx, criado_em; `extra=forbid` nos payloads) e 04_backend/app/api/v1/relatorios.py com `POST /inspecoes/{inspecao_id}/relatorios/rfo`; registre o router em app/api/v1/__init__.py. Fluxo: valida inspeção (404/409 via contexto) → monta contexto → gera PDF e DOCX (renderizador e storage injetáveis por dependência, para testes usarem fakes; WeasyPrint indisponível no Windows deve virar 503 claro, não 500) → grava no storage em chave determinística do servidor (ex.: `relatorios/{inspecao_id}/rfo-v{versao}.pdf|docx`) → persiste/atualiza o `Relatorio` com nova versão a cada emissão. Se faltar coluna no modelo `Relatorio` (ex.: versão), crie migration Alembic nova com `downgrade()` a partir de 04_backend/ (`alembic revision`), sem editar migrations antigas. (3) Escreva 04_backend/tests/test_relatorios_rfo_api.py: auditor 201 (storage e renderizador fake gravam as chaves), segunda emissão incrementa a versão, auxiliar 403, cliente 403, sem token 401, inspeção 404, não-RFO 409, e o cliente do contrato vê o relatório em GET /portal/relatorios. (4) Requer o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433); se não estiver no ar, registre que não rodou. Rode `pytest` e `ruff check .` em 04_backend. (5) Registre no Doc 00_docs/backlog-auto/rfo-endpoint-emissao.md o contrato do endpoint, a convenção de chaves, o que ficou pendente (frontend do botão «Emitir relatório», emissão de LTIP/RFIP/vistorias, geração assíncrona para relatórios de 200 páginas, RNF-06) e propostas de decisão. Não edite documentos de gestão compartilhados. Commit: `feat(backend): endpoint de emissao do RFO (PDF/DOCX) (BL-13)` com rodapé `Refs BL-13`. Nunca faça push.
```

### T47 · Verificar e repassar MAX_RELATORIO_SIZE_BYTES (e demais env da emissão) aos .env.example, compose e render.yaml
- **Status:** done
- **Origem:** DEC-48
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 05_infra/.env.example, 04_backend/.env.example, 05_infra/docker-compose.yml, 05_infra/docker-compose.prod.yml, render.yaml, 00_docs/backlog-auto/relatorio-env-deploy.md
- **Doc:** 00_docs/backlog-auto/relatorio-env-deploy.md
- **Pronto:** Toda variável de ambiente lida pelo código de emissão de relatórios (no mínimo MAX_RELATORIO_SIZE_BYTES, DEC-48 P5) consta nos dois .env.example e é repassada ao serviço backend em docker-compose.yml, docker-compose.prod.yml e render.yaml; `docker compose -f docker-compose.yml config` e `-f docker-compose.prod.yml config` (a partir de 05_infra/) validam sem erro, ou o Doc registra que não rodou; nenhum segredo commitado; o Doc lista o antes/depois de cada arquivo.
- **Prompt:**
```text
Siga o agente .github/agents do DevOps e a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Contexto: a T46 (BL-13) criou o endpoint de emissão do RFO, com teto de tamanho por arquivo `MAX_RELATORIO_SIZE_BYTES` (200 MB, DEC-48 P5, ver 00_docs/projeto/decisoes.md, seção DEC-48, e 00_docs/backlog-auto/rfo-endpoint-emissao.md). Faça: (1) em 04_backend/app/services/relatorio_service.py, 04_backend/app/core/config.py e arredores, descubra todas as variáveis de ambiente introduzidas pela emissão de relatórios (grep por `MAX_RELATORIO` e por campos novos em Settings); (2) verifique se cada uma está em 05_infra/.env.example e 04_backend/.env.example (se existir) com comentário e valor padrão seguro; adicione as que faltam; (3) verifique se são repassadas ao serviço backend em 05_infra/docker-compose.yml, 05_infra/docker-compose.prod.yml e render.yaml (raiz), seguindo o padrão já usado para as variáveis `LEGENDA_IA_*` (T40); adicione as que faltam, sem inventar valores secretos; (4) rode `docker compose -f docker-compose.yml config` e `-f docker-compose.prod.yml config` a partir de 05_infra/ (com um .env temporário apenas se necessário, nunca commitado); se o Docker não estiver disponível, registre que não rodou. Não crie pastas na raiz. Registre no Doc 00_docs/backlog-auto/relatorio-env-deploy.md: variáveis encontradas, o que já existia, o que foi adicionado, comandos e saída. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Nunca faça push nem toque em main_back, main_front, staging_back, staging_front. Commit: `chore(infra): repassa variaveis da emissao de relatorios ao deploy (DEC-48)` com rodapé `Refs DEC-48`.
```

### T48 · RFO: trocar legenda_aprovada por legenda_para_relatorio no contexto do banco
- **Status:** done
- **Origem:** DEC-47
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/services/report_generator/rfo_contexto.py, 04_backend/tests/test_rfo_contexto.py, 00_docs/backlog-auto/rfo-contexto-legenda.md
- **Doc:** 00_docs/backlog-auto/rfo-contexto-legenda.md
- **Pronto:** `legenda_aprovada` não existe mais em rfo_contexto.py; as fotos do contexto usam `legenda_para_relatorio` (nunca imprimem `legenda_ia_sugerida`); teste novo com foto de legenda IA pendente/rejeitada cobre o caso e usa objeto real do banco; `pytest tests/test_rfo_contexto.py` passa com PostgreSQL em localhost:5433 (ou o Doc registra que não rodou e por quê); `ruff check .` limpo em 04_backend.
- **Prompt:**
```text
Siga o agente backend de .github/agents/ e a 'Regra de pronto' do BACKLOG.md. Contexto: DEC-47 item 1 (00_docs/projeto/decisoes.md; leia também 00_docs/backlog-auto/rfo-contexto-banco.md, seção 'Correção do fechamento de lote'). Em 04_backend/app/services/report_generator/rfo_contexto.py a função `legenda_aprovada(foto)` é permissiva (código morto, escrita num worktree defasado) e diverge dos demais pipelines. Existe `04_backend/app/services/report_generator/legenda_foto.py` com `legenda_para_relatorio` (imprime sempre `legenda`, nunca `legenda_ia_sugerida`; estado da IA em `status_validacao_ia`, DEC-37; `Foto` NÃO tem `legenda_status`; não crie migration nem essa coluna). Veja como rfo_pipeline.py, ltip_pipeline.py e as vistorias usam o helper (T24/T36/T37) e replique o mesmo padrão em `montar_contexto_rfo`. Remova `legenda_aprovada` e seus usos. Atualize 04_backend/tests/test_rfo_contexto.py: remova o teste com objeto simulado de 'pendente' e acrescente testes com Fotos reais persistidas (legenda manual, legenda IA ainda não aprovada, legenda IA aprovada) conferindo o que sai no contexto. Rode a partir de 04_backend/: `python -m pytest tests/test_rfo_contexto.py tests/test_legenda_relatorio.py` (ajuste ao nome real dos testes do helper) e `ruff check .`. O PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) precisa estar no ar; se não estiver, registre que não rodou — não invente resultado. No Windows o WeasyPrint pode faltar (Pango); se importar `app.services.report_generator` falhar por isso, registre e rode no container. Registre no Doc 00_docs/backlog-auto/rfo-contexto-legenda.md: o que mudou, comandos e saída. Não edite documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `fix(backend): contexto do RFO usa legenda_para_relatorio (DEC-47)` com `Refs DEC-47`. Nunca faça push.
```

### T49 · Migration UNIQUE (inspecao_id, tipo, versao) em relatorios com checagem prévia de duplicatas
- **Status:** done
- **Origem:** DEC-48
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/models/relatorio.py, 04_backend/alembic/versions/, 04_backend/tests/test_relatorio_unicidade.py, 00_docs/backlog-auto/relatorio-unicidade.md
- **Doc:** 00_docs/backlog-auto/relatorio-unicidade.md
- **Pronto:** Nova migration com `upgrade()` e `downgrade()` cria/remove a constraint única (inspecao_id, tipo, versao) em `relatorios`; a migration falha com mensagem clara se já houver duplicatas (não apaga dados); `alembic upgrade head`, `alembic downgrade -1` e `alembic upgrade head` rodam sem erro; teste prova que inserir duas linhas iguais levanta IntegrityError e que duas emissões concorrentes do RFO resultam em V01/V02 sem violar a constraint; `pytest` e `ruff check .` passam em 04_backend (ou o Doc registra que não rodou).
- **Prompt:**
```text
Siga o agente backend de .github/agents/ e a 'Regra de pronto' do BACKLOG.md. Contexto: DEC-48 P3 (00_docs/projeto/decisoes.md; leia 00_docs/backlog-auto/rfo-endpoint-emissao.md). A emissão do RFO (04_backend/app/services/relatorio_service.py, `emitir_rfo`) cria um `Relatorio` novo por emissão (V01, V02…), e hoje a unicidade de (inspecao_id, tipo, versao) depende só do lock `FOR NO KEY UPDATE`, sem constraint no banco. Faça, a partir de 04_backend/: (1) localize o modelo `Relatorio` (app/models/) e o nome da coluna de versão; (2) crie migration Alembic nova (`alembic revision`, down_revision = head atual; confira com `alembic heads`) que, no upgrade, primeiro consulta duplicatas de (inspecao_id, tipo, versao) e, se houver, levanta erro listando-as e orientando a limpeza manual (NUNCA apague nem renumere dados), e então cria `UniqueConstraint` com nome explícito; `downgrade()` remove a constraint; (3) declare a mesma constraint em `__table_args__` do modelo; (4) escreva tests/test_relatorio_unicidade.py: duplicata → IntegrityError; versões diferentes e tipos diferentes coexistem; emissão sequencial dupla do RFO (use o cliente de storage/gerador fake que os testes de emissão já usam) gera V01 e V02. Rode `alembic upgrade head && alembic downgrade -1 && alembic upgrade head`, `python -m pytest` e `ruff check .`. O PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) precisa estar no ar; se não estiver, registre que não rodou em vez de inventar resultado. Registre em 00_docs/backlog-auto/relatorio-unicidade.md: decisões, comandos, saída e riscos (dados existentes em produção). Não edite documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): constraint unica de versao em relatorios (DEC-48)` com `Refs DEC-48`. Nunca faça push.
```

### T50 · RFO: validar campos obrigatórios do template antes de gerar e responder 422
- **Status:** done
- **Origem:** DEC-47
- **Papel:** Engenheiro Backend
- **Depende:** T48
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/rfo_contexto.py, 04_backend/app/services/relatorio_service.py, 04_backend/tests/test_rfo_validacao_contexto.py, 00_docs/backlog-auto/rfo-validacao-completude.md
- **Doc:** 00_docs/backlog-auto/rfo-validacao-completude.md
- **Pronto:** Existe função de validação que lista os campos obrigatórios ausentes (fiscal.nome/crea, contrato.art_fiscalizacao/objeto/data_inicio/prazo_dias e os demais que o template RFO imprime); `POST` de emissão do RFO com contrato incompleto responde 422 com a lista de campos faltantes e NÃO cria `Relatorio` nem sobe arquivo ao storage; contrato completo continua emitindo (201); testes novos passam; `pytest` e `ruff check .` limpos em 04_backend (ou o Doc registra que não rodou).
- **Prompt:**
```text
Siga o agente backend de .github/agents/ e a 'Regra de pronto' do BACKLOG.md. Contexto: DEC-47 item 2 (00_docs/projeto/decisoes.md; leia 00_docs/backlog-auto/rfo-contexto-banco.md, lacuna 4, e rfo-endpoint-emissao.md). Hoje o RFO é gerado mesmo com `fiscal.crea`, `contrato.art_fiscalizacao`, `objeto`, `data_inicio`, `prazo_dias` nulos, e o template imprime vazio/`None`. Esta tarefa vem depois da tarefa B (mesmo arquivo rfo_contexto.py): confirme com `git log` que a troca por `legenda_para_relatorio` já está na main antes de começar; se não estiver, pare e registre no Doc. Faça: (1) leia o template do RFO (04_backend/templates/rfo/, HTML Jinja2) e levante os campos que ele imprime sem fallback; defina a lista de obrigatórios (só os realmente exigidos pelo template; documente o critério); (2) em rfo_contexto.py crie `validar_contexto_rfo(contexto) -> list[str]` (caminhos como `contrato.objeto`); (3) em `emitir_rfo` (relatorio_service.py) chame a validação logo após montar o contexto e ANTES de baixar fotos, renderizar, subir ao storage ou criar o `Relatorio`; se faltar algo, levante o erro de validação do projeto que resulta em HTTP 422 (veja app/core/exceptions e como os outros erros 4xx são mapeados; ex.: código `rfo-contexto-incompleto`, com `campos_faltantes` no detalhe); (4) testes em tests/test_rfo_validacao_contexto.py: contrato completo → ok; cada campo ausente → listado; endpoint → 422 sem Relatorio criado nem upload (use o storage fake dos testes existentes de emissão). Não altere o template nem a regra de ocorrências no RFO (DEC-47 item 3 é decisão do dono). Rode a partir de 04_backend/ `python -m pytest` e `ruff check .`; PostgreSQL em localhost:5433 (05_infra/docker-compose.yml) precisa estar no ar, senão registre que não rodou. Registre no Doc 00_docs/backlog-auto/rfo-validacao-completude.md: lista de campos e critério, comandos e saída. Não edite documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): valida completude do contexto do RFO antes de emitir (DEC-47)` com `Refs DEC-47`. Nunca faça push.
```

### T51 · Portal do Cliente: testes de lacuna para versões múltiplas de relatório (V01, V02…)
- **Status:** done
- **Origem:** DEC-48
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_portal_versoes_relatorio.py, 00_docs/backlog-auto/portal-versoes-relatorio.md
- **Doc:** 00_docs/backlog-auto/portal-versoes-relatorio.md
- **Pronto:** Testes novos fixam o comportamento atual de `GET /portal/relatorios` e do download quando a mesma inspeção tem V01 e V02 do mesmo tipo (quantas versões aparecem, ordem, escopo por contratante, URL pré-assinada sem expor chave); passam com PostgreSQL em localhost:5433; o Doc responde com fatos se o Portal mostra todas as versões ou só a mais recente e propõe (sem aplicar) a decisão para DEC-48 P1; `ruff check .` limpo; nenhum código de produção alterado.
- **Prompt:**
```text
Siga o agente backend de .github/agents/ e a 'Regra de pronto' do BACKLOG.md. Contexto: DEC-48 P1 (00_docs/projeto/decisoes.md) deixou em aberto se o Portal do Cliente deve mostrar só a emissão mais recente de cada relatório, já que cada emissão cria um `Relatorio` novo (V01, V02…). Portal: 04_backend/app/api/v1/portal.py e app/services/portal_service.py (`GET /portal/relatorios`, `GET /portal/relatorios/{id}/download/{formato}`, URL pré-assinada de 15 min); veja os testes existentes do portal em 04_backend/tests/ para reaproveitar fixtures (usuário cliente, contrato com contratante, Relatorio com pdf_key/docx_key). Esta é tarefa de TESTE e DIAGNÓSTICO: NÃO altere código de produção. Escreva 04_backend/tests/test_portal_versoes_relatorio.py cobrindo: (a) uma inspeção com RFO V01 e V02 → o que a listagem retorna (contagem, ordem, campo de versão exposto); (b) cliente de outro contratante não vê nem baixa nenhuma versão (404); (c) download devolve URL pré-assinada e nunca a chave do storage; (d) relatório sem pdf_key/docx_key não gera download. Onde o comportamento atual contrariar o esperado, marque o teste com `pytest.mark.xfail(strict=True, reason=...)` e descreva no Doc. Rode a partir de 04_backend/: `python -m pytest tests/test_portal_versoes_relatorio.py` e `ruff check .`. O PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) precisa estar no ar; se não estiver, registre que não rodou em vez de inventar resultado. Registre em 00_docs/backlog-auto/portal-versoes-relatorio.md: fatos observados, tabela de casos, comandos/saída e uma proposta de decisão para DEC-48 P1 (marcada como proposta). Não edite documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `test(backend): testes de versoes de relatorio no portal (DEC-48)` com `Refs DEC-48`. Nunca faça push.
```

### T54 · Portal do Cliente: tratar o perfil na interface (redirecionar quem não é cliente)
- **Status:** done
- **Origem:** T41
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/app/portal, 03_frontend/e2e/portal-perfil.spec.ts, 00_docs/backlog-auto/portal-perfil-ui.md
- **Doc:** 00_docs/backlog-auto/portal-perfil-ui.md
- **Pronto:** Em 03_frontend/app/portal/, usuário autenticado com role diferente de `cliente` é redirecionado para a área interna (sem listar relatórios) e `cliente` vê o portal; 4 ou mais testes Playwright novos com API mockada (`page.route`) em e2e/portal-perfil.spec.ts passam; `npm run lint` e `npm run build` limpos em 03_frontend.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Frontend (.github/agents/frontend.agent.md). Contexto: a T41 (00_docs/backlog-auto/portal-e2e.md, spec 03_frontend/e2e/portal.spec.ts) apontou uma lacuna de UX: o portal em 03_frontend/app/portal/ não controla o perfil na UI (sem link para `cliente`, sem redirecionamento por `role`). O perfil do usuário vem do endpoint de sessão/usuário já usado pelo restante do frontend; leia como o `role` é obtido nas telas existentes (ex.: 03_frontend/app/inspecoes) e reutilize. Implemente: (1) quem não é `cliente` ao abrir /portal vai para a home interna sem ver dados do portal; (2) `cliente` vê o portal normalmente; (3) sem sessão vai para o login, como nas demais rotas. Não altere o backend nem o portal.spec.ts existente (só leia; se um teste dele quebrar com a mudança, ajuste a causa no código e registre no Doc). Crie e2e/portal-perfil.spec.ts com a API mockada. Rode, a partir de 03_frontend, `npm run lint`, `npm run build` e o Playwright dos dois specs do portal; se o Playwright não puder rodar, registre. Registre fatos e saídas em 00_docs/backlog-auto/portal-perfil-ui.md. Não edite 00_docs/projeto/* nem BACKLOG.md. Commit: `feat(frontend): portal só para o perfil cliente (BL-32)` com `Refs BL-32`. Não faça push.
```

### T55 · UNIQUE(storage_key) em fotos com checagem prévia de duplicatas
- **Status:** done
- **Origem:** R-15
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/models/foto.py, 04_backend/alembic/versions, 04_backend/tests/test_fotos_storage_key_unico.py, 00_docs/backlog-auto/fotos-storage-key-unico.md
- **Doc:** 00_docs/backlog-auto/fotos-storage-key-unico.md
- **Pronto:** Nova migration Alembic (parte do único head, com downgrade() validado em banco descartável) cria a unicidade de `storage_key` em `fotos`, abortando com mensagem clara se houver duplicatas; `alembic check` sem divergência; testes novos passam (ou o doc registra que o PostgreSQL não rodou); `pytest` e `ruff check .` limpos em 04_backend.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: o risco R-15 (00_docs/projeto/riscos.md) lista `UNIQUE(storage_key)` como aberto. A T19 (00_docs/backlog-auto/fotos-correcoes.md) já devolve 409 para chave já vinculada, mas só a aplicação garante isso. Modelo: 04_backend/app/models/foto.py. Passos: (1) rode `alembic heads` em 04_backend e crie uma migration nova com `down_revision` no head atual (confira que continua um único head); nunca altere migrations antigas. (2) No `upgrade()`, antes de criar a restrição, consulte `storage_key` duplicadas (ignorando nulos); se houver, `raise` com a lista das chaves e NÃO apague nem altere dados; depois crie a unicidade (índice único parcial onde `storage_key IS NOT NULL`, se a coluna aceitar nulo) e declare o mesmo no modelo. (3) `downgrade()` obrigatório e validado: upgrade → downgrade → upgrade em banco descartável (não use o banco de dados reais de dev; crie um banco temporário no PostgreSQL de 05_infra, localhost:5433). (4) Crie tests/test_fotos_storage_key_unico.py: segundo vínculo da mesma chave falha com 409 no endpoint e com IntegrityError direto no banco. Rode `alembic check`, `pytest tests/test_fotos_storage_key_unico.py tests/test_fotos*.py` e `ruff check .` a partir de 04_backend; se o PostgreSQL não estiver no ar, registre que não rodou. Registre fatos e saídas em 00_docs/backlog-auto/fotos-storage-key-unico.md. Não edite 00_docs/projeto/* nem BACKLOG.md. Commit: `feat(backend): unicidade de storage_key em fotos (R-15)` com `Refs R-15`. Não faça push.
```

### T56 · Fotos no DOCX do LTIP
- **Status:** done
- **Origem:** T20
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/ltip_pipeline.py, 04_backend/tests/test_ltip_docx_fotos.py, 00_docs/backlog-auto/ltip-docx-fotos.md
- **Doc:** 00_docs/backlog-auto/ltip-docx-fotos.md
- **Pronto:** `ltip_pipeline.gerar_docx` embute as fotos das ocorrências (com legenda via `legenda_para_relatorio`) no DOCX; teste novo com fotos sintéticas confere por inspeção do .docx (word/media e texto da legenda) e passa; tempo do DOCX com 239 fotos sintéticas registrado; `pytest` e `ruff check .` limpos em 04_backend.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: a T20 (00_docs/backlog-auto/ltip-desempenho.md) deixou pendente 'foto no DOCX do LTIP'. Arquivo: 04_backend/app/services/report_generator/ltip_pipeline.py (`gerar_docx`); o PDF já usa fotos por `url_fetcher` (DEC-41, 00_docs/projeto/decisoes.md) e a legenda vem de `legenda_foto.py` (T36). Veja como `rfo_pipeline.py` (somente leitura) embute fotos no DOCX e como `foto_fetcher.py` obtém os bytes; siga o mesmo padrão, reduzindo a imagem para a largura útil da página (fotos de 1200 px, DEC-40) para não inflar o arquivo. Mantenha o contrato de `normalizar_contexto` e o PDF intactos; foto indisponível não derruba o DOCX (placeholder de texto e aviso no log). Crie tests/test_ltip_docx_fotos.py sem banco e sem rede (fetcher injetado/monkeypatch, imagens geradas com Pillow) e meça o tempo com ~239 fotos sintéticas. Rode, a partir de 04_backend, `pytest tests/test_ltip_docx_fotos.py tests/test_ltip_pipeline.py` e `ruff check .`. Registre fatos, tempos e saídas em 00_docs/backlog-auto/ltip-docx-fotos.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não altere 01_output-context/. Commit: `feat(backend): fotos no DOCX do LTIP (BL-22)` com `Refs BL-22`. Não faça push.
```

### T102 · Limite de corpo no proxy para o upload de fotos
- **Status:** done
- **Origem:** T19
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 05_infra/nginx/nginx.conf, 05_infra/nginx/, 00_docs/backlog-auto/fotos-limite-corpo-proxy.md
- **Doc:** 00_docs/backlog-auto/fotos-limite-corpo-proxy.md
- **Pronto:** O nginx de produção tem `client_max_body_size` explícito: valor alinhado ao teto de upload do backend na rota de upload de fotos e valor menor nas demais rotas da API; a configuração foi validada com `nginx -t` (se houver nginx/Docker disponível) ou o Doc diz que não foi possível; o Doc cita o limite do backend com arquivo:linha.
- **Prompt:**
```text
Contexto: a T19 (BL-11, DEC-39) deixou pendente o limite de corpo da requisição no proxy para o upload de fotos. A stack alternativa de produção em VPS usa 05_infra/nginx/nginx.conf (BL-27). Tarefa: leia o limite de tamanho de upload aplicado no backend (procure em 04_backend/app/api/v1/fotos.py e em app/core/config.py, por exemplo o máximo de bytes por foto) e em 05_infra/nginx/nginx.conf defina `client_max_body_size` com um valor um pouco acima do teto do backend na location do upload de fotos (ex.: `location = /api/v1/fotos/upload`) e um valor baixo (ex.: 1m) para o restante da API, retornando 413. Preserve rate limit, HSTS, CSP e as demais regras já existentes. Se houver nginx ou Docker disponível, valide com `nginx -t` (container `nginx:alpine` montando o arquivo, a partir de 05_infra/); se não, registre que não foi possível. Não altere o backend nem o frontend. Documente no Doc o limite do backend (arquivo:linha), o valor escolhido e por quê, e o comando e a saída da validação. Siga a 'Regra de pronto' do BACKLOG.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(infra): limite de corpo no nginx para upload de fotos (DEC-39)` com `Refs DEC-39`. Não faça push.
```

### T107 · Legenda IA: limpar os xfail estritos de test_seguranca_legenda_ia.py que o código já cumpre
- **Status:** done
- **Origem:** T35
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_seguranca_legenda_ia.py, 00_docs/backlog-auto/legenda-ia-xfail-limpeza.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-xfail-limpeza.md
- **Pronto:** pytest tests/test_seguranca_legenda_ia.py com PostgreSQL localhost:5433 sem nenhum teste XPASS(strict) nem falha: cada `xfail` cuja lacuna (SEG-IA-01..06) já foi corrigida (limite de taxa 429, aprovação limpa ao regerar/editar, teto de 500 caracteres, 403 ao auxiliar) vira teste normal passando; os que seguem lacuna real permanecem `xfail(strict=True)` com motivo atualizado; Doc lista, por teste, a decisão e a evidência (saída do pytest); ruff check . limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz) e as regras do projeto: comandos Python a partir de 04_backend/ no venv 04_backend/.venv, banco isolado garra_engenharia_test (veja a regra de pronto item 6), commits Conventional Commits com escopo 'test(backend)' e rodapé 'Refs T35', sem push, sem tocar nas branches main_back/main_front/staging_back/staging_front, sem editar documentos de gestão compartilhados. Papel: Engenheiro Backend. Antes de tudo rode `git merge --ff-only main`.

Contexto: 04_backend/tests/test_seguranca_legenda_ia.py nasceu da T29 com testes `@pytest.mark.xfail(strict=True)` que afirmam o comportamento correto das lacunas SEG-IA-01..06 (limite de taxa em /legenda-ia/gerar, aprovador mantido ao regerar/editar, sugestão do LLM acima de 500 caracteres, auxiliar removendo foto aprovada etc.). As tarefas T33 e T35 depois implementaram limite de taxa (429), teto de 500 caracteres, saneamento e aprovação só pelo auditor (DEC-42). A pendência registrada na T35 é remover as marcas xfail que deixaram de valer. Detalhes em 00_docs/backlog-auto/seguranca-legenda-ia.md e nos Docs da T33/T35 (procure em 00_docs/backlog-auto/ com Grep por 'DEC-42' e 'limite').

Tarefa: (1) Suba o PostgreSQL de 05_infra (docker compose a partir de 05_infra/, porta 5433) se não estiver no ar, aplique `alembic upgrade head` no garra_engenharia_test e rode `pytest tests/test_seguranca_legenda_ia.py -v -rxX`. (2) Para cada teste xfail: se aparece XPASS/ falha por strict, a lacuna foi corrigida — remova a marca `xfail`, ajuste o teste só se o contrato correto mudou (ex.: status/mensagem), e confira que ele passa de verdade; se continua XFAIL, mantenha a marca e atualize o `reason` com o estado atual (cite o SEG-IA-xx). NÃO altere código de produção nem enfraqueça asserções para fazer passar; se um teste revelar bug real, mantenha xfail e descreva no Doc como proposta. (3) Rode também `pytest -k legenda` e `ruff check .` para garantir que nada quebrou. (4) Registre no Doc a tabela teste → decisão → evidência e a saída literal do pytest. Se o PostgreSQL não subir, registre que não rodou e não altere nenhum teste às cegas.
```

### T108 · Legenda IA: devolver o cabeçalho Retry-After no 429 de /legenda-ia/gerar
- **Status:** done
- **Origem:** T35
- **Papel:** Engenheiro Backend
- **Depende:** T107
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/core/errors.py, 04_backend/app/core/exception_handlers.py, 04_backend/app/services/legenda_ia/limites.py, 04_backend/tests/test_legenda_ia_retry_after.py, 00_docs/backlog-auto/legenda-ia-retry-after.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-retry-after.md
- **Pronto:** Resposta 429 de POST /api/v1/fotos/{id}/legenda-ia/gerar carrega o header `Retry-After` (inteiro > 0, em segundos) além do corpo RFC 7807 atual (que continua com `retry_after_segundos` em `errors`); outras DomainError continuam sem esse header; teste novo cobre header presente no 429 de legenda, ausente em um 4xx comum e o login (que já tem Retry-After) intacto; pytest -k 'legenda or seguranca' e ruff check . verdes com PostgreSQL localhost:5433.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz) e as regras do projeto: comandos Python a partir de 04_backend/ no venv 04_backend/.venv, banco isolado garra_engenharia_test, commits Conventional Commits com escopo 'feat(backend)' e rodapé 'Refs T35', sem push, sem tocar nas branches main_back/main_front/staging_back/staging_front, sem editar documentos de gestão compartilhados. Papel: Engenheiro Backend. Antes de tudo rode `git merge --ff-only main`. Não use nova variável de ambiente nem migration.

Contexto: 04_backend/app/services/legenda_ia/limites.py define `LimiteLegendaIAExcedido(DomainError)` (429, atributo `retry_after`), e o docstring admite que 'o handler global não repassa headers' — por isso o tempo de espera só vai no corpo. O handler global é `_handle_domain_error` em 04_backend/app/core/exception_handlers.py (registrado na linha ~85); `DomainError` está em 04_backend/app/core/errors.py. O login (04_backend/app/api/v1/auth.py, ~linha 67-75) já devolve 429 com Retry-After de forma própria — veja como e não quebre. A T35 deixou 'Retry-After no header' como pendência.

Tarefa: (1) Leia os três arquivos e os testes existentes de limite (Grep por 'legenda-ia-limite-excedido' em 04_backend/tests). (2) Faça o `DomainError` poder carregar `headers: dict[str,str] | None` (ou equivalente mínimo e retrocompatível) e o `_handle_domain_error` repassá-los à resposta; faça `LimiteLegendaIAExcedido` preencher `Retry-After` com `str(retry_after)` (garanta inteiro >= 1). Mantenha o corpo RFC 7807 idêntico. (3) Escreva tests/test_legenda_ia_retry_after.py reaproveitando as fixtures/ helpers dos testes de limite existentes (cliente fake, usuário auditor/auxiliar, foto): estoure o limite configurando valores pequenos, confira status 429, header Retry-After inteiro > 0 igual ao `retry_after_segundos` do corpo, e que um erro 404/422 comum não tem Retry-After. (4) Rode `pytest -k 'legenda or seguranca or auth'` e `ruff check .`; se o PostgreSQL (localhost:5433) não estiver no ar, suba-o via docker compose em 05_infra ou registre que não rodou. (5) Registre no Doc o diff resumido, a saída dos testes e eventuais propostas (ex.: limitador compartilhado entre workers continua pendente, não faça agora).
```

---

## Bloco D — Entrega v1.0: emissão dos 5 relatórios

### T57 · Fundação de dados da emissão: tipo de serviço normalizado, conteúdo narrativo do relatório e campos do responsável
- **Status:** done
- **Origem:** V1-01
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/models, 04_backend/app/schemas, 04_backend/alembic/versions, 04_backend/app/api/v1/conteudos.py, 04_backend/app/main.py, 04_backend/app/services/relatorio_conteudo_service.py, 04_backend/app/services/report_generator/textos_padrao, 04_backend/tests/test_relatorio_conteudo.py, 00_docs/backlog-auto/v1-fundacao-dados.md
- **Doc:** 00_docs/backlog-auto/v1-fundacao-dados.md
- **Pronto:** Uma migration nova (único head, downgrade validado upgrade→downgrade→upgrade em banco descartável) normaliza `contratos.tipo_servico` e `inspecoes.tipo` para maiúsculas, cria `relatorio_conteudos` (inspecao_id, tipo, dados JSONB, atualizado_por_id, atualizado_em, UNIQUE(inspecao_id,tipo)) e adiciona `titulo_profissional`, `qualificacoes` (JSONB) e `assinatura_storage_key` em `responsaveis`; enum `TipoServico` validado nos schemas; `GET/PUT /api/v1/inspecoes/{id}/conteudo/{tipo}` funcionando (GET mescla padrões + salvo; PUT só auditor); textos padrão JSON de LTIP, Vistoria Cautelar e Vistoria Residencial extraídos dos convertidos; testes novos passam no PostgreSQL de 05_infra; `pytest` dos arquivos tocados e `ruff check .` limpos.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: plano de entrega v1.0 — os 5 relatórios (RFO, LTIP, RFIP, VISTORIA_CAUTELAR, VISTORIA_RESIDENCIAL) precisam ser emitidos a partir do banco, mas LTIP e as duas vistorias exigem textos narrativos e dados que não existem no modelo (veja 00_docs/backlog-auto/{ltip,rfip,vistoria-cautelar,vistoria-residencial}-pipeline.md e as funções `normalizar_contexto` em 04_backend/app/services/report_generator/*_pipeline.py). Hoje `inspecao.tipo` e `contrato.tipo_servico` são String livre (há valores minúsculos como 'ltip'); a inspeção copia o tipo do contrato em app/repositories/contrato_repository.py:74; o frontend usa `TipoServico` em 03_frontend/lib/types.ts:66. Implemente: (1) enum `TipoServico` (RFO, LTIP, RFIP, VISTORIA_CAUTELAR, VISTORIA_RESIDENCIAL) validado em schemas/contrato.py e schemas/inspecao.py (aceite minúsculas na entrada convertendo para maiúsculas); ajuste `visita_service.py` e `rfo_contexto.py` para comparar com o enum. (2) Rode `alembic heads` (deve haver um único head) e crie UMA migration nova com: UPDATE upper() em contratos.tipo_servico e inspecoes.tipo; tabela `relatorio_conteudos` (id uuid, inspecao_id FK, tipo, dados JSONB not null default '{}', atualizado_por_id FK usuarios nullable, atualizado_em, UNIQUE(inspecao_id, tipo)); colunas em `responsaveis`: titulo_profissional (String null), qualificacoes (JSONB null), assinatura_storage_key (String null). downgrade() obrigatório (não reverte o upper). Valide upgrade→downgrade→upgrade num banco temporário criado no PostgreSQL de 05_infra (localhost:5433), nunca no banco de dev. (3) Modelo `RelatorioConteudo`, schemas e serviço `relatorio_conteudo_service.py` com `obter(db, inspecao_id, tipo)` que retorna padrões do tipo mesclados (deep merge) com o salvo, e `salvar(...)`. Os campos aceitos em `dados`: textos narrativos por chave do pipeline, `data_emissao`, `local_emissao`, `parecer`, `unidade`, `datas_vistorias`, `incluir_resumo`, `metodologia_corretiva` (mapa ocorrencia_id→texto) e `fundamentacao_tecnica` (mapa sistema_id→lista de parágrafos). Valide tamanho (teto por texto e total) para não aceitar payload gigante. (4) Rotas em NOVO arquivo app/api/v1/conteudos.py: `GET /api/v1/inspecoes/{id}/conteudo/{tipo}` (auditor e auxiliar) e `PUT` (só auditor, `require_auditor`); inclua o router em app/main.py. Também exponha os 3 campos novos do responsável nos schemas de Responsavel (create/update/read). (5) Textos padrão: crie app/services/report_generator/textos_padrao/{ltip,vistoria_cautelar,vistoria_residencial}.json com as chaves EXATAS que cada pipeline espera (LTIP: introducao, consideracoes_preliminares, objetivo, metodologia, documentacao_analisada, conclusao; Cautelar: as chaves de `conteudo.*`; Residencial: as chaves de `textos.*`), com texto extraído dos originais convertidos em 00_docs/convertidos/ (Laudo_Tecnico_de_Inspecao_Predial_2026..., Laudo_Tecnico_de_Vistoria_Cautelar..., Laudo_Tecnico_de_Vistoria_de_Imovel_Residencial...), substituindo nomes de cliente/endereço/datas específicos por texto genérico ou placeholders `{edificacao_nome}` que o serviço preenche. (6) tests/test_relatorio_conteudo.py: enum normaliza minúsculas; GET devolve padrões; PUT de auditor salva e GET mescla; PUT de auxiliar 403; payload acima do teto 422. O Docker está em `C:\Program Files\Docker\Docker\resources\bin` (adicione ao PATH) e o PostgreSQL/MinIO de 05_infra já estão no ar. Rode, a partir de 04_backend, `alembic heads`, `pytest tests/test_relatorio_conteudo.py tests/test_relatorios_rfo_api.py tests/test_rfo_contexto.py` e `ruff check .`. Registre fatos e saídas em 00_docs/backlog-auto/v1-fundacao-dados.md (inclua o contrato final de `dados` por tipo, pois as tarefas seguintes dependem dele). Não edite 00_docs/projeto/* nem BACKLOG.md; não altere 01_output-context/. Commit: `feat(backend): conteúdo narrativo do relatório e tipo de serviço normalizado (V1-01)` com `Refs V1-01`. Não faça push.
```

### T58 · Emissão genérica por tipo: registro de emissores, rota por tipo, listagem de versões e download interno
- **Status:** done
- **Origem:** V1-02
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/relatorio_service.py, 04_backend/app/services/report_generator/imagem.py, 04_backend/app/api/v1/relatorios.py, 04_backend/app/schemas/relatorio.py, 04_backend/tests/test_relatorios_emissao_generica.py, 00_docs/backlog-auto/v1-emissao-generica.md
- **Doc:** 00_docs/backlog-auto/v1-emissao-generica.md
- **Pronto:** `relatorio_service` usa um registro {tipo: Emissor(montar_contexto, validar, pipeline, extrair_fotos)} com o RFO como única entrada (comportamento idêntico, testes do RFO passam); chave de storage `relatorios/{inspecao_id}/{tipo_minusculo}-{versao}.{ext}`; `otimizar_imagem` num módulo comum; rotas `POST /api/v1/inspecoes/{id}/relatorios/{tipo}` (tipo não registrado → 422 claro; `/rfo` continua funcionando), `GET /api/v1/inspecoes/{id}/relatorios` e `GET /api/v1/inspecoes/{id}/relatorios/{relatorio_id}/download/{formato}` (URL pré-assinada, auditor e auxiliar); testes novos passam no PostgreSQL de 05_infra; `ruff check .` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: plano de entrega v1.0 — hoje só o RFO é emitido. Em 04_backend/app/services/relatorio_service.py o RFO está fixo em: imports de `montar_contexto_rfo`/`validar_contexto_rfo`/`TIPO_RFO` (~:28-32, :152-155), `RfoContextoIncompletoError` (:45-56), `RenderizadorRFOPadrao._pipeline()` (:83) e `pipeline.otimizar_imagem` (:94, só existe em rfo_pipeline.py:73), `chave_relatorio` (:107-109), `storage_keys_das_fotos` só lê `visitas[].fotos` (:118-121) e a contagem de versão por `TIPO_RFO` (:165, :186). Lock, versão, upload e rollback (:156-199) já são agnósticos. A rota única está em app/api/v1/relatorios.py. Download hoje só existe no portal (app/api/v1/portal.py:81-94 → portal_service.gerar_url_download :224-257, filtrando por contratante). Implemente, SEM adicionar outros tipos além do RFO (outras tarefas fazem isso): (1) dataclass `Emissor` e registro `EMISSORES: dict[str, Emissor]` com função `registrar_emissor(tipo, emissor)`; RFO registrado; `extrair_fotos(contexto) -> set[str]` por tipo; `RenderizadorRFO` vira `Renderizador` genérico que recebe o módulo do pipeline (mantenha alias para não quebrar testes existentes e o `get_renderizador_rfo`). (2) mova `otimizar_imagem` para app/services/report_generator/imagem.py e importe dali (rfo_pipeline mantém um re-export). (3) Erro de contexto incompleto genérico (`ContextoIncompletoError` com o tipo), mantendo `RfoContextoIncompletoError` como subclasse/alias. (4) chave `relatorios/{inspecao_id}/{tipo.lower()}-{versao}.{ext}`; para o RFO preserve o formato atual. (5) Rotas: `POST /{inspecao_id}/relatorios/{tipo}` (tipo normalizado para maiúsculas; não registrado → 422 com a lista de tipos disponíveis; o tipo pedido precisa bater com `inspecao.tipo`, senão 409), mantendo `POST .../relatorios/rfo`; `GET /{inspecao_id}/relatorios` lista versões (tipo, versao, status, emitido_em, tem_pdf, tem_docx); `GET /{inspecao_id}/relatorios/{relatorio_id}/download/{formato}` (pdf|docx) devolve URL pré-assinada reutilizando a lógica de portal_service sem o filtro de contratante, para `auditor` e `auxiliar` (cliente → 403; relatório de outra inspeção → 404). (6) tests/test_relatorios_emissao_generica.py com renderizador fake: tipo inexistente 422; tipo ≠ inspeção 409; listagem; download por papel (auditor 200, auxiliar 200, cliente 403) e relatório de outra inspeção 404; registrar um emissor fake 'TESTE' em teste e emitir por ele. O Docker está em `C:\Program Files\Docker\Docker\resources\bin` (adicione ao PATH) e o PostgreSQL/MinIO de 05_infra já estão no ar. Rode, a partir de 04_backend, `pytest tests/test_relatorios_emissao_generica.py tests/test_relatorios_rfo_api.py tests/test_rfo_contexto.py tests/test_rfo_pipeline.py` e `ruff check .`. Registre em 00_docs/backlog-auto/v1-emissao-generica.md o contrato do `Emissor` e como registrar um tipo novo (as tarefas de LTIP/RFIP/vistorias dependem disso). Não edite 00_docs/projeto/* nem BACKLOG.md; não altere 01_output-context/. Commit: `refactor(backend): emissão de relatório genérica por tipo (V1-02)` com `Refs V1-02`. Não faça push.
```

### T59 · LTIP e RFIP: contexto a partir do banco e registro na emissão
- **Status:** done
- **Origem:** V1-03
- **Papel:** Engenheiro Backend
- **Depende:** T57, T58
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/ltip_contexto.py, 04_backend/app/services/report_generator/rfip_contexto.py, 04_backend/app/services/report_generator/contexto_comum.py, 04_backend/app/services/relatorio_service.py, 04_backend/tests/test_ltip_rfip_contexto.py, 00_docs/backlog-auto/v1-ltip-rfip-contexto.md
- **Doc:** 00_docs/backlog-auto/v1-ltip-rfip-contexto.md
- **Pronto:** `montar_contexto_ltip` e `montar_contexto_rfip` montam, a partir do banco, contextos aceitos por `ltip_pipeline.normalizar_contexto`/`rfip_pipeline.normalizar_contexto`; ambos registrados como emissores (POST .../relatorios/LTIP e /RFIP emitem com renderizador fake nos testes); só legenda aprovada entra (`legenda_para_relatorio`); ocorrências ordenadas por sistema/subsistema; textos do LTIP vêm de `relatorio_conteudos` com padrão; validação de completude devolve 422 por campo; testes novos passam no PostgreSQL de 05_infra e o PDF real é gerado ao menos uma vez dentro do container backend; `ruff check .` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Leia antes os Docs 00_docs/backlog-auto/v1-fundacao-dados.md (contrato de `relatorio_conteudos.dados` e textos padrão) e 00_docs/backlog-auto/v1-emissao-generica.md (como registrar um `Emissor`). Referências: app/services/report_generator/rfo_contexto.py (padrão de montagem; `_ocorrencia_ctx` ~:105-120 não leva gut_* nem as ordens), ltip_pipeline.py (:54-77, :193-215) e rfip_pipeline.py (:89-112) para as chaves exigidas; Docs 00_docs/backlog-auto/ltip-pipeline.md e rfip-pipeline.md; helper `legenda_para_relatorio` (app/services/report_generator/legenda_foto.py); fixtures de contexto em tests/test_ltip_pipeline.py:34 e tests/test_rfip_pipeline.py:36. Implemente: (1) contexto_comum.py com funções reutilizáveis: carregar inspeção+contrato+edificação+fiscal, ocorrências com sistema/subsistema (incluindo `ordem`), gut_gravidade/urgencia/tendencia, grau de risco, prioridade, localização e fotos com legenda via `legenda_para_relatorio`; campos vazios viram '—' (DEC-33); refatore rfo_contexto para usar o comum só onde for trivial, sem mudar a saída do RFO. (2) ltip_contexto.py: edificacao, fiscal, contrato.art_fiscalizacao, data_emissao (do conteúdo ou hoje), sistemas/ocorrências, textos do conteúdo (`objeto` padrão = contrato.objeto; `documentacao_analisada` padrão montado de contrato.nbrs e edificacao.documentos_tecnicos). (3) rfip_contexto.py: responsavel (fiscal, com titulo_profissional), ocorrências, `incluir_resumo` do conteúdo (padrão true). (4) `validar_contexto_*` com a lista de obrigatórios de cada template (422 com campos faltantes, como a T50 fez para o RFO). (5) Registre LTIP e RFIP no registro de emissores com `extrair_fotos` correto (fotos das ocorrências). (6) tests/test_ltip_rfip_contexto.py com dados no banco: contexto passa no normalizar_contexto de cada pipeline; legenda não aprovada não aparece; ordem por sistema; 422 sem fiscal; emissão via POST com renderizador fake cria Relatorio tipo LTIP/RFIP versão 1. (7) Gere uma vez o PDF e o DOCX reais de cada tipo dentro do container: `cd 05_infra; docker compose build backend; docker compose run --rm backend python -c ...` (ou script equivalente) e registre páginas, tempo e tamanho. O Docker está em `C:\Program Files\Docker\Docker\resources\bin` (adicione ao PATH). Rode, a partir de 04_backend, `pytest tests/test_ltip_rfip_contexto.py tests/test_ltip_pipeline.py tests/test_rfip_pipeline.py tests/test_rfo_contexto.py tests/test_relatorios_rfo_api.py` e `ruff check .`. Registre fatos e saídas em 00_docs/backlog-auto/v1-ltip-rfip-contexto.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não altere 01_output-context/. Commit: `feat(backend): emissão do LTIP e do RFIP a partir do banco (V1-03)` com `Refs V1-03`. Não faça push.
```

### T60 · Vistoria Cautelar: contexto a partir do banco e registro na emissão
- **Status:** done
- **Origem:** V1-04
- **Papel:** Engenheiro Backend
- **Depende:** T57, T58
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/report_generator/vistoria_cautelar_contexto.py, 04_backend/app/services/relatorio_service.py, 04_backend/tests/test_vistoria_cautelar_contexto.py, 00_docs/backlog-auto/v1-vistoria-cautelar-contexto.md
- **Doc:** 00_docs/backlog-auto/v1-vistoria-cautelar-contexto.md
- **Pronto:** `montar_contexto_vistoria_cautelar` monta, a partir do banco e de `relatorio_conteudos`, um contexto aceito por `vistoria_cautelar_pipeline.normalizar_contexto`; registrado como emissor VISTORIA_CAUTELAR; testes novos passam no PostgreSQL de 05_infra; PDF e DOCX reais gerados uma vez no container backend sem 'None' nem chave Jinja crua; `ruff check .` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Leia antes 00_docs/backlog-auto/v1-fundacao-dados.md (contrato de `relatorio_conteudos.dados`, textos padrão em app/services/report_generator/textos_padrao/vistoria_cautelar.json, campos novos do responsável) e 00_docs/backlog-auto/v1-emissao-generica.md (registro de `Emissor`). Referências: app/services/report_generator/vistoria_cautelar_pipeline.py (:49-58, :117-167), 00_docs/backlog-auto/vistoria-cautelar-pipeline.md, fixture tests/test_vistoria_cautelar_pipeline.py:35-72, rfo_contexto.py como padrão, e o módulo contexto_comum.py se já existir na main (se não existir, não o crie: escreva as consultas no próprio arquivo). Mapeamento: responsavel ← fiscal do contrato (nome, crea, email, telefone, titulo_profissional, qualificacoes); obra.descricao ← contrato.objeto; edificacao.nome; data_emissao/local_emissao ← conteúdo (padrão hoje / cidade da edificação); conteudo.* ← textos do conteúdo com padrão; complementos.parecer_tecnico ← conteúdo.parecer; tabelas.identificacao ← Edificacao (endereço, CEP, tipologia, sistema construtivo, pavimentos, área total); tabelas.plano_de_correcoes_remanescentes ← ocorrências (seq_numero, localizacao, descricao) + conteúdo.metodologia_corretiva[ocorrencia_id] ('—' se ausente); sistemas[] ← ocorrências agrupadas por sistema (constatacoes = descrições) + conteúdo.fundamentacao_tecnica[sistema_id]; figuras[] ← fotos das ocorrências com `legenda_para_relatorio`, numeradas; assinatura_storage_key ← responsavel.assinatura_storage_key (opcional); capa opcional. Implemente `validar_contexto_vistoria_cautelar` (422 por campo: fiscal, parecer) e registre o emissor com `extrair_fotos` incluindo figuras e assinatura. tests/test_vistoria_cautelar_contexto.py com dados no banco: contexto passa no normalizar_contexto; legenda não aprovada não entra; metodologia por ocorrência aparece; sem parecer → 422; POST .../relatorios/VISTORIA_CAUTELAR com renderizador fake cria versão 1. Gere uma vez o PDF e o DOCX reais dentro do container (`cd 05_infra; docker compose build backend; docker compose run --rm backend ...`) e confira que não há 'None' nem `{{` no texto (extraia o texto do PDF com pypdf/pdfplumber). O Docker está em `C:\Program Files\Docker\Docker\resources\bin` (adicione ao PATH). Rode, a partir de 04_backend, `pytest tests/test_vistoria_cautelar_contexto.py tests/test_vistoria_cautelar_pipeline.py tests/test_relatorios_rfo_api.py` e `ruff check .`. Registre fatos e saídas em 00_docs/backlog-auto/v1-vistoria-cautelar-contexto.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não altere 01_output-context/. Commit: `feat(backend): emissão da Vistoria Cautelar a partir do banco (V1-04)` com `Refs V1-04`. Não faça push.
```

### T61 · Vistoria Residencial: contexto a partir do banco e registro na emissão
- **Status:** done
- **Origem:** V1-05
- **Papel:** Engenheiro Backend
- **Depende:** T57, T58
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/report_generator/vistoria_residencial_contexto.py, 04_backend/app/services/relatorio_service.py, 04_backend/tests/test_vistoria_residencial_contexto.py, 00_docs/backlog-auto/v1-vistoria-residencial-contexto.md
- **Doc:** 00_docs/backlog-auto/v1-vistoria-residencial-contexto.md
- **Pronto:** `montar_contexto_vistoria_residencial` monta, a partir do banco e de `relatorio_conteudos`, um contexto aceito por `vistoria_residencial_pipeline.normalizar_contexto`; registrado como emissor VISTORIA_RESIDENCIAL; assinatura e capa convertidas para data URI quando existirem; testes novos passam no PostgreSQL de 05_infra; PDF e DOCX reais gerados uma vez no container backend sem 'None' nem chave Jinja crua; `ruff check .` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Leia antes 00_docs/backlog-auto/v1-fundacao-dados.md (contrato de `relatorio_conteudos.dados`, textos padrão em app/services/report_generator/textos_padrao/vistoria_residencial.json, campos novos do responsável) e 00_docs/backlog-auto/v1-emissao-generica.md (registro de `Emissor`). Referências: app/services/report_generator/vistoria_residencial_pipeline.py (:48-61, :103-138), 00_docs/backlog-auto/vistoria-residencial-pipeline.md (item aberto 1, ~linha 88), fixture tests/test_vistoria_residencial_pipeline.py:32-71, rfo_contexto.py como padrão, e o módulo contexto_comum.py se já existir na main (se não existir, não o crie: escreva as consultas no próprio arquivo). Mapeamento: imovel.unidade ← conteúdo.unidade ('—' se ausente); edificacao.nome; fiscal ← fiscal do contrato (nome, crea, email, telefone, qualificacoes); data_emissao/local_emissao ← conteúdo (padrão hoje / cidade da edificação); textos.* ← conteúdo com padrão, sendo s4_2_1 (tipologia), s4_2_2 (caracterização: sistema construtivo, pavimentos, área) e s4_2_3 (localização: endereço, CEP) gerados da Edificacao quando o conteúdo não os trouxer, s5_1 gerado do fiscal e s5_2 de conteúdo.datas_vistorias; fotos[] ← fotos das ocorrências com `legenda_para_relatorio`, numeradas, `fonte` padrão 'Autor'; sistemas[] ← ocorrências por sistema + conteúdo.fundamentacao_tecnica[sistema_id]; assinatura_data_uri/capa_fundo_data_uri ← bytes do storage convertidos para data URI (opcionais; erro do storage não derruba a emissão, só registra aviso). Implemente `validar_contexto_vistoria_residencial` (422 por campo: fiscal, unidade) e registre o emissor com `extrair_fotos`. tests/test_vistoria_residencial_contexto.py com dados no banco: contexto passa no normalizar_contexto; s4_2_x gerados da edificação; legenda não aprovada não entra; sem unidade → 422; POST .../relatorios/VISTORIA_RESIDENCIAL com renderizador fake cria versão 1. Gere uma vez o PDF e o DOCX reais dentro do container (`cd 05_infra; docker compose build backend; docker compose run --rm backend ...`) e confira que não há 'None' nem `{{` no texto. O Docker está em `C:\Program Files\Docker\Docker\resources\bin` (adicione ao PATH). Rode, a partir de 04_backend, `pytest tests/test_vistoria_residencial_contexto.py tests/test_vistoria_residencial_pipeline.py tests/test_relatorios_rfo_api.py` e `ruff check .`. Registre fatos e saídas em 00_docs/backlog-auto/v1-vistoria-residencial-contexto.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não altere 01_output-context/. Commit: `feat(backend): emissão da Vistoria Residencial a partir do banco (V1-05)` com `Refs V1-05`. Não faça push.
```

### T62 · Frontend: tela de relatório (textos, emissão, versões e download)
- **Status:** done
- **Origem:** V1-06
- **Papel:** Engenheiro Frontend
- **Depende:** T57, T58
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 03_frontend/app/inspecoes/[id]/relatorio, 03_frontend/components/relatorio, 03_frontend/lib/api-client.ts, 03_frontend/lib/types.ts, 03_frontend/app/responsaveis, 03_frontend/e2e/relatorio.spec.ts, 00_docs/backlog-auto/v1-frontend-relatorio.md
- **Doc:** 00_docs/backlog-auto/v1-frontend-relatorio.md
- **Pronto:** O placeholder de app/inspecoes/[id]/relatorio/page.tsx é substituído por uma tela funcional: formulário de textos do conteúdo (pré-preenchido com o padrão, salvar), botão 'Emitir nova versão' (só auditor), tabela de versões com download de PDF e DOCX, erros 422 de completude exibidos por campo; campos novos do responsável (título profissional, qualificações, upload de assinatura) no cadastro de responsáveis; usável em tela de 5,5"; 5 ou mais testes Playwright com API mockada em e2e/relatorio.spec.ts passam; `npm run lint` e `npm run build` limpos.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Frontend (.github/agents/frontend.agent.md). Leia antes os Docs 00_docs/backlog-auto/v1-fundacao-dados.md (rotas `GET/PUT /api/v1/inspecoes/{id}/conteudo/{tipo}`, contrato de `dados` por tipo, campos novos do responsável) e 00_docs/backlog-auto/v1-emissao-generica.md (rotas `POST /api/v1/inspecoes/{id}/relatorios/{tipo}`, `GET /api/v1/inspecoes/{id}/relatorios`, `GET /api/v1/inspecoes/{id}/relatorios/{relatorio_id}/download/{formato}`), e os schemas reais em 04_backend/app/schemas (só leitura). Contexto: 03_frontend/app/inspecoes/[id]/relatorio/page.tsx é placeholder (`UnderConstruction`), linkado de app/contratos/[id]/page.tsx:136; o cliente HTTP é 03_frontend/lib/api-client.ts (api.get/post/put/delete) e os tipos ficam em lib/types.ts (`TipoServico` :66); o portal já faz download por URL pré-assinada em app/portal/documentos/page.tsx (reuse o padrão); o papel do usuário vem do mesmo mecanismo usado nas telas existentes (veja a T54, 00_docs/backlog-auto/portal-perfil-ui.md). Implemente: (1) helpers tipados em lib/api-client.ts (relatorios.listar/emitir/download, conteudo.obter/salvar) e tipos em lib/types.ts. (2) Tela de relatório: tipo vem da inspeção/contrato; seção 'Textos do relatório' com um textarea por chave do conteúdo (rótulos legíveis; agrupados/colapsáveis; salvar com feedback), campos simples (data/local de emissão; parecer para cautelar; unidade e datas das vistorias para residencial; incluir resumo para RFIP); 'Emitir nova versão' visível só para auditor, com estado de carregamento (a emissão pode levar dezenas de segundos) e exibição dos campos faltantes quando a API devolver 422; tabela de versões (versão, data, status) com botões PDF e DOCX. (3) No cadastro/edição de responsável (localize a tela atual em app/), campos título profissional, qualificações (lista) e upload da imagem de assinatura usando o fluxo de upload existente de fotos/documentos, se houver um reaproveitável; se não houver rota de upload adequada no backend, deixe só os campos de texto e registre a lacuna no Doc. (4) Layout responsivo para 5,5" (sem rolagem horizontal). (5) e2e/relatorio.spec.ts com `page.route` mockando a API: carrega padrões; salva texto; auditor emite e vê nova versão; auxiliar não vê 'Emitir'; 422 mostra campos faltantes; download chama a rota certa. Não altere o backend. Rode, a partir de 03_frontend, `npm run lint`, `npm run build` e o Playwright do spec novo e dos specs do portal; se o Playwright não puder rodar, registre. Registre fatos e saídas em 00_docs/backlog-auto/v1-frontend-relatorio.md. Não edite 00_docs/projeto/* nem BACKLOG.md. Commit: `feat(frontend): tela de emissão e download de relatórios (V1-06)` com `Refs V1-06`. Não faça push.
```

### T63 · Legenda por IA: cliente real da DeepSeek Platform API
- **Status:** done
- **Origem:** V1-07
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/legenda_ia, 04_backend/app/core/config.py, 04_backend/.env.example, 05_infra/.env.example, 05_infra/docker-compose.yml, render.yaml, 04_backend/tests/test_legenda_ia_deepseek.py, 00_docs/backlog-auto/v1-legenda-ia-deepseek.md
- **Doc:** 00_docs/backlog-auto/v1-legenda-ia-deepseek.md
- **Pronto:** `DeepSeekLegendaIAClient` implementa o protocolo `LegendaIAClient` (app/services/legenda_ia/contrato.py) chamando a DeepSeek Platform API (compatível com OpenAI, via httpx) e é selecionado em `obter_cliente_provedor()` quando o provedor configurado for 'deepseek'; sem chave configurada continua o Fake; timeout, erro HTTP e resposta inválida viram erro de domínio tratado (sem vazar a chave em log); testes sem rede (httpx MockTransport) passam; variáveis novas em .env.example, compose e render.yaml (chave como segredo `sync: false`); `pytest` dos testes de legenda IA e `ruff check .` limpos.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: o provedor de IA para legendas (B-04) foi decidido: DeepSeek Platform API. Hoje só existe `FakeLegendaIAClient` (04_backend/app/services/legenda_ia/contrato.py); a seleção fica em `obter_cliente_provedor()` (app/services/legenda_ia/__init__.py:31); limites e saneamento já existem (limites.py, saneamento.py, `ClienteLegendaIAProtegido`); variáveis `LEGENDA_IA_*` em app/core/config.py e repassadas por T40 (00_docs/backlog-auto/legenda-ia-env-deploy.md). O prompt do cliente está em 00_docs/cliente/prompt-lado-cliente.md e as versões de prompt em `prompts_ia` (T23). Passo 0 (obrigatório, registrar no Doc): consulte a documentação oficial da DeepSeek (api-docs.deepseek.com) para confirmar base URL, nomes de modelo vigentes e se algum modelo da API aceita imagem (content parts `image_url`). Implemente `DeepSeekLegendaIAClient` em app/services/legenda_ia/deepseek.py: POST {base_url}/chat/completions com Bearer, modelo e timeout configuráveis; se o modelo aceitar imagem, envie a imagem como data URI (JPEG reduzido a no máx. 1024 px com Pillow); se NÃO aceitar, envie só texto (prompt do cliente + legenda bruta delimitada) e registre esse modo (`modo='texto'`) no resultado/log; peça resposta em JSON e converta para `LegendaIAResultado`, rejeitando saída inválida com o erro de domínio já usado pelo saneamento. Configuração nova em config.py: `LEGENDA_IA_PROVEDOR` (fake|deepseek, padrão fake), `DEEPSEEK_API_KEY` (SecretStr, opcional), `DEEPSEEK_BASE_URL` (padrão https://api.deepseek.com), `DEEPSEEK_MODELO`, `DEEPSEEK_TIMEOUT_S`; em produção com provedor deepseek e sem chave, falhar na inicialização com mensagem clara. Nunca logue a chave nem a imagem. Adicione as variáveis em 04_backend/.env.example, 05_infra/.env.example, 05_infra/docker-compose.yml (serviço backend) e render.yaml (`DEEPSEEK_API_KEY` com `sync: false`). tests/test_legenda_ia_deepseek.py sem rede (httpx.MockTransport): resposta válida → resultado; JSON inválido → erro de domínio; HTTP 401/429/500 e timeout → erro tratado; seleção do provedor por config (fake sem chave, deepseek com chave); modo texto não envia imagem. Rode, a partir de 04_backend, `pytest tests/test_legenda_ia_deepseek.py` e os demais testes de legenda IA que não exigem banco, e `ruff check .`. Registre fatos (incluindo o resultado do Passo 0) e saídas em 00_docs/backlog-auto/v1-legenda-ia-deepseek.md. Não edite 00_docs/projeto/* nem BACKLOG.md; nunca commite chaves. Commit: `feat(backend): cliente DeepSeek para legendas por IA (V1-07)` com `Refs V1-07`. Não faça push.
```

### T64 · Seed de demonstração dos 5 tipos e amostras reais de PDF/DOCX para a conferência visual (HT-09)
- **Status:** done
- **Origem:** V1-08
- **Papel:** Engenheiro Backend
- **Depende:** T59, T60, T61
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/scripts/seed_demo.py, 04_backend/tests/test_seed_demo.py, 00_docs/backlog-auto/v1-amostras-ht09.md
- **Doc:** 00_docs/backlog-auto/v1-amostras-ht09.md
- **Pronto:** `python -m app.scripts.seed_demo` (idempotente) cria um contrato de cada um dos 5 tipos com edificação, fiscal, ocorrências/visitas, fotos sintéticas no MinIO com legendas aprovadas e conteúdo padrão; os 5 relatórios são emitidos pela API dentro do container backend e os PDF/DOCX ficam em 01_output-context/_amostras_ht09/v1/ (pasta nova, sem tocar em nenhum outro arquivo de 01_output-context); o Doc traz, por tipo, páginas, tempo, tamanho e uma folha de conferência (itens a comparar com o original); suíte completa do backend rodada no container com contagens registradas; `ruff check .` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: com V1-03/04/05 os 5 tipos são emitidos a partir do banco (Docs 00_docs/backlog-auto/v1-*.md). Falta material para a conferência visual humana (HT-09, 00_docs/projeto/backlog-tarefas-humanas.md) e uma execução completa da suíte com banco e WeasyPrint (riscos R-14/R-15). Referência de seed: app/scripts/seed_benchmark_rfo.py. Implemente app/scripts/seed_demo.py idempotente (marca os registros com prefixo 'DEMO'): edificação com endereço completo; fiscal com CREA, título e qualificações; um contrato por tipo (RFO, LTIP, RFIP, VISTORIA_CAUTELAR, VISTORIA_RESIDENCIAL); para RFO 2 visitas com mão de obra, medições e fotos; para os demais ~8 ocorrências em 4 sistemas com GUT e grau de risco; fotos sintéticas (Pillow, 1200 px) enviadas ao MinIO de 05_infra com legendas aprovadas; conteúdo padrão salvo (parecer e unidade preenchidos). Teste tests/test_seed_demo.py: rodar duas vezes não duplica. Depois, no container (o Docker está em `C:\Program Files\Docker\Docker\resources\bin`, adicione ao PATH): `cd 05_infra; docker compose build backend; docker compose up -d`; rode alembic upgrade head e o seed dentro do container; emita os 5 relatórios pela API (auditor de seed_admin ou criado pelo seed) e baixe PDF/DOCX para 01_output-context/_amostras_ht09/v1/<tipo>-v1.pdf|docx — crie SOMENTE essa pasta nova; não altere nem apague nada mais em 01_output-context/. Rode a suíte completa `pytest` dentro do container backend (um arquivo por vez se aparecer o problema de event loop do R-15) e registre contagens passed/failed/error/skipped e a lista de falhas com causa provável; não corrija código fora do Toca, só proponha. No Doc 00_docs/backlog-auto/v1-amostras-ht09.md: tabela por tipo (páginas, tempo, tamanho), folha de conferência por tipo (cabeçalho/logo, rodapé e paginação, tabelas, fotos e legendas, quebras de página, tipografia) apontando o original correspondente em 01_output-context/, e as saídas literais dos comandos. Não edite 00_docs/projeto/* nem BACKLOG.md. Commit: `feat(backend): seed de demonstração e amostras dos 5 relatórios (V1-08)` com `Refs V1-08` (não commite os PDF/DOCX se 01_output-context estiver no .gitignore). Não faça push.
```

### T73 · Re-medir o desempenho dos 5 pipelines depois do url_fetcher da T28 (Vistoria Residencial com 5 % de margem)
- **Status:** done
- **Origem:** R-03
- **Papel:** arquiteto-software
- **Depende:** T17, T20, T28, T56
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/benchmark-pos-t28.md
- **Doc:** 00_docs/backlog-auto/benchmark-pos-t28.md
- **Pronto:** O Doc tem uma tabela com mediana de 3 execuções (PDF e DOCX, separados) para RFO, LTIP, RFIP, Vistoria Cautelar e Vistoria Residencial, com nº de fotos/páginas, tempo e margem sobre o limite de RNF-06. Cada tipo recebe o veredito 'atende' ou 'viola', com comando e saída reais. Se não houver ambiente Docker/Pango, o Doc diz que não mediu. Nenhum código de produção foi alterado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: arquiteto-software (.github/agents/arquiteto-software.agent.md). Tarefa de MEDIÇÃO e documentação; não altere código de produção nem testes. Contexto: o risco R-03 (00_docs/projeto/riscos.md) diz que a Vistoria Residencial passou no RNF-06 com só 5 % de margem na medição da T17, que a T28 estendeu o `url_fetcher` (entrega de fotos) a RFO, Cautelar e Residencial sem medir, e que o DOCX do LTIP ficou sem foto até a T56. Leia 00_docs/backlog-auto/benchmark-pipelines-finais.md (método e limite de RNF-06), 00_docs/backlog-auto/ltip-desempenho.md e a seção do RNF-06 em 00_docs/estudo-do-contexto.md. A ferramenta de medição é 04_backend/app/scripts/benchmark_relatorio_geracao.py (veja `--help`; os seeds estão em seed_benchmark_rfo.py e seed_demo.py). Passos: (1) suba o PostgreSQL com `docker compose up -d` em 05_infra/ e use o banco isolado `garra_engenharia_test` (regra 6 do BACKLOG.md), rodando `alembic upgrade head` a partir de 04_backend/; (2) repita o benchmark da T17 com o mesmo método e volume de fotos para os 5 tipos, PDF e DOCX separados, mediana de 3 execuções; (3) compare com a T17 e a T20 e destaque a Vistoria Residencial (PDF), onde a margem era 5 %; (4) registre em 00_docs/backlog-auto/benchmark-pos-t28.md: ambiente (CPU, RAM, versões), comandos, tabela de resultados, veredito por tipo e, se algum tipo violar ou ficar a menos de 20 % de margem, o gargalo provável (foto, fonte, tabela) sem corrigir. Se o Docker/Pango não estiver disponível, escreva isso no Doc em vez de inventar números. Não edite os documentos de gestão compartilhados; proponha ajuste de R-03 no próprio Doc. Commit: `docs(backlog-auto): re-medicao pos-T28 dos pipelines (R-03)` com rodapé `Refs R-03`.
```

### T76 · Reduzir o tempo do PDF da Vistoria Residencial e travar a margem com teste
- **Status:** done
- **Origem:** R-03
- **Papel:** backend
- **Depende:** T73
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/report_generator/vistoria_residencial_pipeline.py, 04_backend/tests/test_vistoria_residencial_desempenho.py, 00_docs/backlog-auto/vistoria-residencial-desempenho.md
- **Doc:** 00_docs/backlog-auto/vistoria-residencial-desempenho.md
- **Pronto:** Se o Doc da tarefa A mostrar a Vistoria Residencial (PDF) com menos de 20 % de margem sobre o limite de RNF-06, o tempo fica com pelo menos 20 % de margem, medido antes e depois com a mediana de 3 execuções, sem mudar o HTML visual (mesmo número de páginas e mesmas fotos). Há teste que trava a regressão (contagem de fotos redimensionadas/buscadas e ausência de trabalho repetido). `pytest` e `ruff check .` passam em 04_backend. Se a margem da A já for de 20 % ou mais, nada é alterado e o Doc registra por quê. Se o PostgreSQL ou o Pango não estiver disponível, o Doc diz que não rodou.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: R-03 em 00_docs/projeto/riscos.md. A Vistoria Residencial passou no RNF-06 com 5 % de margem (00_docs/backlog-auto/benchmark-pipelines-finais.md) e a T28 estendeu o `url_fetcher` a esse pipeline. A tarefa A mediu de novo em 00_docs/backlog-auto/benchmark-pos-t28.md: leia-o primeiro. REGRA DE PARADA: se a margem da Vistoria Residencial (PDF) já for de 20 % ou mais sobre o limite de RNF-06, não altere código; só registre no Doc novo 00_docs/backlog-auto/vistoria-residencial-desempenho.md e encerre. Caso contrário, aplique para este pipeline o método que a T20 usou no LTIP: leia 00_docs/backlog-auto/ltip-desempenho.md e o código de 04_backend/app/services/report_generator/ (vistoria_residencial_pipeline.py, ltip_pipeline.py, legenda_foto.py). Passos: (1) perfile a geração (cProfile ou tempos por etapa) com o benchmark de 04_backend/app/scripts/benchmark_relatorio_geracao.py; (2) corrija só o gargalo medido (por exemplo, reencode/redimensionamento de fotos, leitura repetida do storage, CSS ou fontes recarregados), reaproveitando o que a T20 fez no LTIP; não mude o layout nem os textos do relatório; (3) escreva 04_backend/tests/test_vistoria_residencial_desempenho.py com testes determinísticos, sem relógio, que travem a causa corrigida; (4) re-meça com a mediana de 3 execuções e registre antes e depois no Doc. Rode `pytest` e `ruff check .` a partir de 04_backend, com o banco isolado `garra_engenharia_test` (regra 6 do BACKLOG.md) e o PostgreSQL de 05_infra no ar. Não use `git add -A`; adicione só os arquivos de `toca`. Commit: `perf(backend): pdf da vistoria residencial (R-03)` com rodapé `Refs R-03`.
```

### T91 · Embutir o gabarito de sistemas prediais na imagem do backend (seed sem depender de 00_docs/)
- **Status:** done
- **Origem:** DEC-51
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/scripts/rfo_gabarito_parser.py, 04_backend/app/scripts/seed_gabarito.py, 04_backend/app/scripts/exportar_gabarito_embutido.py, 04_backend/app/data/gabarito_rfo.json, 04_backend/tests/test_gabarito_embutido.py, 00_docs/backlog-auto/gabarito-embutido.md
- **Doc:** 00_docs/backlog-auto/gabarito-embutido.md
- **Pronto:** O gabarito (sistemas, subsistemas, tipos de anomalia/falha, localizações) parseado de 00_docs/convertidos/RFO_INSPECAO.md está salvo em 04_backend/app/data/gabarito_rfo.json, gerado por 04_backend/app/scripts/exportar_gabarito_embutido.py (determinístico: rodar duas vezes dá arquivo idêntico). O parser/seed usa o Markdown quando existir e cai para o JSON quando não existir, produzindo exatamente os mesmos dados. Teste novo (tests/test_gabarito_embutido.py) comprova a equivalência Markdown × JSON e o fallback com o caminho do Markdown inexistente (monkeypatch). Rodar `python -m app.scripts.seed_gabarito` continua idempotente. `pytest` e `ruff check .` passam em 04_backend (com PostgreSQL de 05_infra em localhost:5433); se o banco não estiver no ar, o Doc diz que os testes de banco não rodaram e os testes sem banco passam.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: DEC-51 em 00_docs/projeto/decisoes.md registra que, em ambiente novo, o gabarito de sistemas prediais precisa do arquivo 00_docs/convertidos/RFO_INSPECAO.md, que não está na imagem do backend (o Dockerfile copia só 04_backend). Hoje 04_backend/app/scripts/rfo_gabarito_parser.py lê esse Markdown por caminho relativo (RFO_INSPECAO_MD, parents[3]) e levanta FileNotFoundError se faltar; seed_gabarito.py usa o parser; seed_demo.py e ingerir_conhecimento_ia.py dependem dos nomes do gabarito (apenas leia, não edite). Passos: (1) leia o parser e o seed_gabarito.py e identifique a estrutura de dados que o parser devolve; (2) crie 04_backend/app/scripts/exportar_gabarito_embutido.py que chama o parser e grava 04_backend/app/data/gabarito_rfo.json (UTF-8, indent=2, chaves ordenadas, sem timestamps, para ser determinístico) e crie app/data/ se necessário (já dentro de 04_backend/app, portanto dentro da estrutura do monorepo; não crie pastas na raiz); (3) em rfo_gabarito_parser.py, faça a leitura preferir o Markdown e, se ele não existir, carregar o JSON embutido (caminho relativo a __file__, não ao cwd), devolvendo estrutura idêntica; registre em log qual fonte foi usada; (4) escreva tests/test_gabarito_embutido.py: equivalência Markdown × JSON, fallback com monkeypatch do caminho, determinismo do exportador (grava em tmp_path); (5) confirme que o Dockerfile (04_backend/Dockerfile) copia app/data (COPY . . já cobre; só registre, não edite) e que o .dockerignore não o exclui; (6) rode `python -m app.scripts.exportar_gabarito_embutido` e commite o JSON. Rode `pytest` e `ruff check .` a partir de 04_backend, com o PostgreSQL de 05_infra no ar (docker compose a partir de 05_infra) e o banco isolado de testes conforme a regra do BACKLOG.md. Registre no Doc: contagens do gabarito (sistemas/subsistemas/anomalias/localizações), comandos e saída dos testes. Não edite 00_docs/projeto/*.md nem 01_output-context/. Não use `git add -A`; adicione só os arquivos de `toca`. Commit: `feat(backend): gabarito embutido para seed em ambiente novo (DEC-51)` com rodapé `Refs DEC-51`. Não faça push.
```

### T92 · Cabeçalho corrido das Vistorias (Cautelar e Residencial) com logo raster em vez de SVG (DEC-54)
- **Status:** done
- **Origem:** DEC-54
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/scripts/build_vistoria_cautelar_templates.py, 04_backend/app/scripts/build_vistoria_residencial_templates.py, 04_backend/templates/vistoria_cautelar/, 04_backend/templates/vistoria_residencial/, 04_backend/tests/test_vistoria_cabecalho_raster.py, 00_docs/backlog-auto/vistoria-cabecalho-raster.md
- **Doc:** 00_docs/backlog-auto/vistoria-cabecalho-raster.md
- **Pronto:** Nos templates da Vistoria Cautelar e da Vistoria Residencial regenerados pelos scripts build_vistoria_*_templates.py, o elemento corrido do cabeçalho (position: running(cabecalho)) e o do rodapé não referenciam `image/svg+xml` nem `.svg` (usam o PNG de 04_backend/templates/assets/logo-garra.png ou raster equivalente a ≥ 300 dpi na largura usada); o SVG segue permitido só na capa. Teste determinístico novo (tests/test_vistoria_cabecalho_raster.py) trava isso nos dois templates e confirma que o PNG é a mesma arte do SVG (mesma proporção, tolerância declarada). O Doc traz a medição antes/depois do `write_pdf` da Vistoria Residencial (mediana de 3, mesmo número de páginas) e, se o WeasyPrint/Pango não estiver disponível, diz que o tempo não foi medido. Os testes existentes de templates e pipelines das duas vistorias continuam passando (`pytest` e `ruff check .` em 04_backend). Layout visual inalterado (mesmas dimensões do logo).
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: DEC-54 em 00_docs/projeto/decisoes.md (proposta da T76) e 00_docs/backlog-auto/vistoria-residencial-desempenho.md: o WeasyPrint 70 redesenha o logo SVG vetorizado (76 KB) em cada página do cabeçalho corrido (`position: running(cabecalho)`): ~26 s de write_pdf contra ~1,4 s sem o logo e ~2,5 s com PNG. O template da Cautelar tem o mesmo padrão e nunca foi medido. As mudanças vão nos GERADORES de template (ADR-13/DEC-25), não à mão nos .html.j2/.docx: leia 04_backend/app/scripts/build_vistoria_residencial_templates.py, build_vistoria_cautelar_templates.py, o layout extraído (templates/*/layout.json) e 04_backend/templates/assets/ (logo-garra.png, logo-garra.svg, marca.json; ver 04_backend/app/scripts/build_brand_assets.py). Passos: (1) localize como cada gerador emite o logo no cabeçalho/rodapé corrido e confirme com grep no .html.j2 gerado; (2) altere os geradores para usar o PNG (data URI ou caminho resolvido pelo mesmo mecanismo que o pipeline já usa para assets) com a mesma largura/altura; mantenha o SVG apenas na capa, se houver; (3) regenere os templates (`python -m app.scripts.build_vistoria_cautelar_templates` e `..._residencial_templates` a partir de 04_backend) e confira que layout.json e o DOCX não mudam de modo indevido (git diff); (4) escreva tests/test_vistoria_cabecalho_raster.py: nos dois .html.j2, extraia o CSS/HTML dos elementos `.cabecalho` e `.rodape` e assevere ausência de `image/svg+xml` e `.svg`; compare proporção do PNG com a do SVG (viewBox) com tolerância declarada; (5) meça antes/depois o write_pdf da Residencial com o benchmark de 04_backend/app/scripts/benchmark_relatorio_geracao.py (mediana de 3 execuções) e da Cautelar com um contexto sintético equivalente; se Pango/WeasyPrint faltar, registre que não rodou; (6) verifique (somente leitura) se RFO, LTIP e RFIP têm o mesmo padrão e liste no Doc como achado, sem editá-los. Não edite 00_docs/projeto/*.md nem 01_output-context/. Rode `pytest` e `ruff check .` a partir de 04_backend (PostgreSQL de 05_infra no ar, banco isolado de testes conforme a regra do BACKLOG.md); registre no Doc os comandos, números e a saída. Não use `git add -A`; adicione só os arquivos de `toca`. Commit: `perf(backend): logo raster no cabecalho corrido das vistorias (DEC-54)` com rodapé `Refs DEC-54`. Não faça push.
```

---

## Bloco E — IA DeepSeek: acurácia e custo da legenda (RF-15)

### T65 · Legenda IA: contexto técnico só texto, minimização de dados, enums de certeza/status, usage e retry
- **Status:** done
- **Origem:** IA-01
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/legenda_ia/contrato.py, 04_backend/app/services/legenda_ia/contexto.py, 04_backend/app/services/legenda_ia/deepseek.py, 04_backend/app/services/legenda_ia/saneamento.py, 04_backend/app/services/foto_service.py, 04_backend/tests/test_legenda_ia_contexto.py, 04_backend/tests/test_legenda_ia_deepseek.py, 04_backend/tests/test_legenda_ia_endpoints.py, 04_backend/tests/test_seguranca_legenda_ia.py, 00_docs/backlog-auto/ia-contexto-legenda.md
- **Doc:** 00_docs/backlog-auto/ia-contexto-legenda.md
- **Pronto:** `ContextoLegenda` (legenda bruta + ocorrência + sistema + NBRs, sem dados pessoais) substitui `imagem: bytes` no protocolo `LegendaIAClient`; `foto_service.gerar_legenda_ia` não baixa a foto no modo texto; `nivel_certeza_ia` é preenchido e os valores do prompt do cliente são mapeados para os enums de `foto.py`; `LegendaIAResultado.uso` traz tokens (prompt, cache hit, cache miss, completion); retry com backoff só para 429/5xx/timeout (máx. 2); testes sem rede passam; `pytest` dos testes de legenda IA que não exigem banco e `ruff check` dos arquivos tocados limpos.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: leia 00_docs/ia/plano-deepseek.md (itens 1 a 3) e 00_docs/backlog-auto/v1-legenda-ia-deepseek.md (T63, que criou `DeepSeekLegendaIAClient` em app/services/legenda_ia/deepseek.py em modo texto). Decisão do usuário: API oficial DeepSeek e SÓ TEXTO (a foto não é enviada). Hoje o modelo recebe só o prompt e a legenda bruta, sem o contexto técnico da ocorrência. Implemente: (1) app/services/legenda_ia/contexto.py com dataclass `ContextoLegenda` (legenda_bruta, tipo_anomalia, sistema/ambiente, descricao da ocorrência, notas GUT e grau_risco, lista de NBRs do contrato (codigo + descricao), tipo de relatório) e `async montar_contexto(db, foto)` que lê ocorrência/inspeção/contrato pelas relações existentes (veja app/models/foto.py, ocorrencia.py, contrato_nbr.py). Minimização de dados (risco R-10): NÃO incluir nome de cliente, endereço, CPF/CNPJ, nomes de pessoas, ids ou datas; aplique também uma limpeza simples por regex de CPF/CNPJ/e-mail/telefone no texto livre. Inclua `ContextoLegenda.canonico()` (JSON ordenado, estável) para uso futuro como chave de cache. (2) Troque a assinatura do protocolo para `gerar_legenda(contexto: ContextoLegenda, prompt: str)`; mantenha o modo imagem de T63 recebendo os bytes por parâmetro opcional apenas quando `DEEPSEEK_ENVIAR_IMAGEM=true` (só então `foto_service` baixa a foto). Atualize `FakeLegendaIAClient`, `ClienteLegendaIAProtegido` (o delimitador SEG-IA-08 continua envolvendo só a legenda bruta, na mensagem user separada; o restante do contexto vai como bloco 'DADOS DA OCORRÊNCIA' na mesma mensagem user, nunca no system). (3) Mensagens: o `system` deve ser byte a byte idêntico entre chamadas com o mesmo prompt (nada variável nele) para aproveitar o cache automático de prefixo da DeepSeek; documente isso em docstring. (4) Saída: mapeie `nivel_certeza` e `status_validacao` do JSON do prompt do cliente (00_docs/cliente/prompt-lado-cliente.md, ver blocos de saída) para os valores permitidos em app/models/foto.py (NIVEIS_CERTEZA_IA; status sempre 'rascunho' na geração) e preencha `foto.nivel_certeza_ia`; valor desconhecido vira None + alerta. Adicione `LegendaIAResultado.uso` (dict com prompt_tokens, prompt_cache_hit_tokens, prompt_cache_miss_tokens, completion_tokens, quando a resposta trouxer `usage`) e `modelo`. (5) Retry no adapter: até 2 novas tentativas com backoff exponencial curto só para 429, 5xx e timeout; 4xx restantes falham na hora. Testes: crie tests/test_legenda_ia_contexto.py (montagem sem dados pessoais, canonico estável, regex de CPF/CNPJ/e-mail) e ajuste tests/test_legenda_ia_deepseek.py (system idêntico entre duas chamadas, contexto na mensagem user, mapeamento de enums, usage, retry com httpx.MockTransport) e os demais testes de legenda IA que quebrarem com a nova assinatura. Rode, a partir de 04_backend, `pytest tests/test_legenda_ia_contexto.py tests/test_legenda_ia_deepseek.py tests/test_legenda_ia_limites.py` (e os de endpoints/segurança se o banco de 05_infra estiver disponível) e `ruff check` dos arquivos tocados. Registre fatos e saídas em 00_docs/backlog-auto/ia-contexto-legenda.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não altere 01_output-context/; nunca commite chaves. Commit: `feat(backend): contexto técnico só texto na legenda IA (BL-34)` com `Refs BL-34`. Não faça push.
```

### T66 · Legenda IA: prompt compacto com prefixo estável e seed versionado de `legenda_foto`
- **Status:** done
- **Origem:** IA-02
- **Papel:** Engenheiro Backend
- **Depende:** T65
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 00_docs/ia/prompt-legenda-compacto.md, 04_backend/app/scripts/seed_prompt_legenda.py, 04_backend/tests/test_seed_prompt_legenda.py, 00_docs/backlog-auto/ia-prompt-compacto.md
- **Doc:** 00_docs/backlog-auto/ia-prompt-compacto.md
- **Pronto:** 00_docs/ia/prompt-legenda-compacto.md contém a versão enxuta do prompt do cliente com tabela de rastreabilidade (regra original → onde ficou ou por que saiu) e estimativa de tokens antes/depois; `python -m app.scripts.seed_prompt_legenda` cria/ativa a versão em `prompts_ia` de forma idempotente (mesmo hash não duplica); teste do seed com sessão falsa/monkeypatch passa; `ruff check` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: leia 00_docs/ia/plano-deepseek.md (itens 3 e 4) e 00_docs/backlog-auto/ia-contexto-legenda.md (IA-01). O prompt do cliente (00_docs/cliente/prompt-lado-cliente.md, 'PROMPT-SISTEMA UNIVERSAL', ~800 linhas) é enviado inteiro em toda chamada; os tokens de entrada dominam o custo, e na DeepSeek o prefixo repetido sai bem mais barato quando bate no cache automático. Hoje NÃO existe seed para o prompt ativo `legenda_foto` (app/services/foto_service.py usa `PROMPT_LEGENDA_IA_NOME`; serviço em app/services/prompt_ia_service.py: `criar_versao`, `ativar`, `obter_ativo`, `calcular_hash`). Faça: (1) 00_docs/ia/prompt-legenda-compacto.md com uma versão compacta do prompt (alvo: ≤35% do tamanho original) que preserve TODAS as regras normativas, proibições (não inventar causa, não afirmar o que a foto não mostra, termos técnicos preservados), o limite de 481 caracteres e o formato JSON de saída (campos `legenda_tecnica`, `nivel_certeza`, `status_validacao`, `alertas`, `pendencias`, `termos_preservados`, `necessita_revisao_profissional`), ajustado para modo SÓ TEXTO (o modelo não vê a foto; deve se apoiar na legenda bruta e nos 'DADOS DA OCORRÊNCIA'). Inclua no topo uma tabela de rastreabilidade regra original → seção do compacto (ou justificativa de remoção) e a estimativa de tokens antes/depois (caracteres/3,5 se não houver tokenizer; diga qual método usou). O texto não pode ter nada variável (datas, nomes, ids), para o prefixo ser idêntico entre chamadas. (2) app/scripts/seed_prompt_legenda.py: lê o bloco do prompt do .md (entre marcadores claros que você definir), cria nova versão de `legenda_foto` só se o hash for diferente do ativo e ativa; opção `--dry-run`; idempotente. (3) tests/test_seed_prompt_legenda.py sem banco real (monkeypatch do prompt_ia_service): extrai o bloco, não duplica com mesmo hash, ativa versão nova quando muda. Rode, a partir de 04_backend, `pytest tests/test_seed_prompt_legenda.py tests/test_prompt_ia_service.py` (o segundo se o banco de 05_infra estiver no ar) e `ruff check` dos arquivos tocados. A comparação de acurácia original vs compacto será feita no harness (IA-03) e na rodada real (IA-07); registre no Doc o que precisa ser comparado. Registre fatos e saídas em 00_docs/backlog-auto/ia-prompt-compacto.md. Não edite 00_docs/projeto/*, 00_docs/cliente/* nem BACKLOG.md. Commit: `feat(backend): prompt compacto e seed de legenda_foto (BL-34)` com `Refs BL-34`. Não faça push.
```

### T67 · Legenda IA: golden set do Relatório Fotográfico e harness de avaliação (replay/live)
- **Status:** done
- **Origem:** IA-03
- **Papel:** Engenheiro Backend
- **Depende:** T65
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 04_backend/app/scripts/extrair_golden_legenda.py, 04_backend/app/scripts/avaliar_legenda_ia.py, 04_backend/tests/fixtures/ia, 04_backend/tests/test_avaliar_legenda_ia.py, 00_docs/backlog-auto/ia-avaliacao-harness.md
- **Doc:** 00_docs/backlog-auto/ia-avaliacao-harness.md
- **Pronto:** tests/fixtures/ia/golden_legenda.jsonl com ≥60 casos anonimizados extraídos do Relatório Fotográfico convertido (entrada `ContextoLegenda` + esperado); `python -m app.scripts.avaliar_legenda_ia --modo replay` roda offline sobre respostas gravadas e imprime métricas (JSON válido, ≤481 caracteres, termos preservados, acerto de grau de risco/classificação citados, distância de edição normalizada, tokens e US$ estimados); `--modo live` usa o cliente DeepSeek configurado e grava as respostas para replay; testes do harness passam; `ruff check` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: leia 00_docs/ia/plano-deepseek.md (item 7) e 00_docs/backlog-auto/ia-contexto-legenda.md (IA-01, `ContextoLegenda`). Sem medir não dá para saber se prompt compacto, RAG ou troca de modelo melhoram ou pioram. Fonte do golden set: 00_docs/convertidos/Relatorio_Fotografico_de_Inspecao_Predial_-_CORTINA_DAMPAREZZO_-_Versao_Final.md (por foto: situação/descrição, gravidade, urgência, tendência, pontuação GUT, classificação, tipo de anomalia, grau de risco); use também o LTIP convertido para as legendas técnicas finais quando houver correspondência. Somente leitura em 00_docs/convertidos e NUNCA leia/altere 01_output-context/. Implemente: (1) app/scripts/extrair_golden_legenda.py que gera tests/fixtures/ia/golden_legenda.jsonl (≥60 casos, variados por sistema e grau de risco): `entrada` = ContextoLegenda (legenda_bruta sintetizada a partir da situação descrita, como um técnico anotaria em campo, curta e informal) e `esperado` = legenda de referência + grau_risco + tipo_anomalia + termos que devem aparecer. Anonimize (sem nome do condomínio, endereço, pessoas). (2) app/scripts/avaliar_legenda_ia.py com `--modo replay|live`, `--prompt <arquivo|ativo>`, `--limite N`, `--saida <dir>`: no live chama o `DeepSeekLegendaIAClient` (via settings; aborta com mensagem clara sem chave) e grava as respostas brutas + usage em tests/fixtures/ia/respostas/<rotulo>.jsonl; no replay lê essas respostas. Métricas por caso e agregadas: JSON válido, tamanho ≤481, termos esperados presentes, grau de risco/tipo de anomalia coerentes, distância de edição normalizada vs referência, nivel_certeza, tokens (hit/miss/saída) e custo estimado usando preços passados por argumento ou env (`DEEPSEEK_PRECO_*` por 1M tokens; se ausentes, reporta só tokens). Saída: tabela no terminal + JSON de resumo, comparável entre rótulos (ex.: baseline vs compacto vs rag). (3) Grave um arquivo de respostas sintéticas pequeno (5 casos, feitas à mão) para o modo replay rodar no CI. (4) tests/test_avaliar_legenda_ia.py: métricas em casos controlados, replay com o arquivo sintético, live aborta sem chave. Rode, a partir de 04_backend, `pytest tests/test_avaliar_legenda_ia.py` e `ruff check` dos arquivos tocados. Registre no Doc 00_docs/backlog-auto/ia-avaliacao-harness.md: como gerar e rodar, definição de cada métrica e limitações (referência humana única, legenda bruta sintetizada). Não edite 00_docs/projeto/* nem BACKLOG.md. Commit: `feat(backend): golden set e harness de avaliação da legenda IA (BL-34)` com `Refs BL-34`. Não faça push.
```

### T68 · Legenda IA: telemetria de custo (`chamadas_ia`), cache local de resposta e resumo de uso
- **Status:** done
- **Origem:** IA-04
- **Papel:** Engenheiro Backend
- **Depende:** T65, T57, T58
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/models/chamada_ia.py, 04_backend/app/models/__init__.py, 04_backend/alembic/versions, 04_backend/app/services/legenda_ia/telemetria.py, 04_backend/app/services/legenda_ia/__init__.py, 04_backend/app/services/foto_service.py, 04_backend/app/api/v1/ia_uso.py, 04_backend/app/main.py, 04_backend/app/core/config.py, 04_backend/.env.example, 05_infra/.env.example, 05_infra/docker-compose.yml, render.yaml, 04_backend/tests/test_legenda_ia_telemetria.py, 00_docs/backlog-auto/ia-telemetria-cache.md
- **Doc:** 00_docs/backlog-auto/ia-telemetria-cache.md
- **Pronto:** Migration nova (único head; upgrade→downgrade→upgrade validado em banco descartável) cria `chamadas_ia`; toda geração grava uma linha (sucesso, erro ou cache local) com modelo, modo, tokens hit/miss/saída, custo estimado, latência, hash do prompt e chave de cache; cache local reaproveita resultado de mesma chave dentro de `LEGENDA_IA_CACHE_TTL_H` sem chamar a API; `GET /api/v1/ia/uso` (só auditor) devolve totais por dia/modelo e taxa de cache hit; variáveis novas em .env.example, compose e render.yaml; testes no PostgreSQL de 05_infra passam; `ruff check` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: leia 00_docs/ia/plano-deepseek.md (item 5), 00_docs/backlog-auto/ia-contexto-legenda.md (IA-01: `LegendaIAResultado.uso`, `modelo`, `ContextoLegenda.canonico()`) e o risco R-10 (00_docs/projeto/riscos.md, custo com 150+ fotos por relatório). Hoje não há registro de tokens nem de custo, e regerar a mesma legenda chama a API de novo. Implemente: (1) Rode `alembic heads` (deve haver um único head; se não, pare e registre no Doc) e crie UMA migration com a tabela `chamadas_ia`: id uuid, criado_em, usuario_id FK null, foto_id FK null (ON DELETE SET NULL), finalidade ('legenda_foto'), provedor, modelo, modo, prompt_ia_id FK null, prompt_conteudo_hash, chave_cache (index), origem ('api'|'cache_local'), sucesso bool, erro_tipo null, tokens_prompt, tokens_cache_hit, tokens_cache_miss, tokens_saida, custo_estimado_usd Numeric(12,6) null, latencia_ms, resposta JSONB null (resultado saneado, para o cache). downgrade() obrigatório. Valide upgrade→downgrade→upgrade em banco temporário no PostgreSQL de 05_infra (localhost:5433), nunca no banco de dev. (2) app/services/legenda_ia/telemetria.py: `chave_cache(prompt_hash, modelo, contexto)` = sha256 do JSON canônico; `buscar_em_cache(db, chave, ttl)` (só sucesso, dentro do TTL); `registrar(db, ...)`; `custo(uso, precos)` com preços por 1M tokens vindos de config. (3) Config nova: `LEGENDA_IA_CACHE_TTL_H` (padrão 720), `DEEPSEEK_PRECO_ENTRADA_CACHE_HIT_USD`, `DEEPSEEK_PRECO_ENTRADA_CACHE_MISS_USD`, `DEEPSEEK_PRECO_SAIDA_USD` (por 1M tokens; padrão vazio = custo null; os valores reais serão preenchidos na tarefa humana IA-07 a partir da página oficial de preços). Repasse em 04_backend/.env.example, 05_infra/.env.example, 05_infra/docker-compose.yml e render.yaml. (4) Em `foto_service.gerar_legenda_ia`: calcula a chave, consulta o cache (hit → usa o resultado e registra origem 'cache_local', sem chamar a API); miss → chama o cliente, mede latência e registra; erro do provedor também é registrado (sem conteúdo sensível, sem chave) e relançado. O comportamento de aprovação/invalidação (DEC-42) não muda. (5) `GET /api/v1/ia/uso?de=&ate=` em NOVO app/api/v1/ia_uso.py, só auditor (`require_auditor`): totais por dia e modelo (chamadas, cache local, tokens, % de tokens com cache hit da DeepSeek, custo); inclua o router em app/main.py. (6) tests/test_legenda_ia_telemetria.py: cálculo de custo; chave estável; segunda geração idêntica vem do cache sem chamar o cliente (Fake contador); TTL expirado chama de novo; erro registrado; endpoint 403 para auxiliar. O Docker está em `C:\Program Files\Docker\Docker\resources\bin` (adicione ao PATH) e o PostgreSQL/MinIO de 05_infra devem estar no ar. Rode, a partir de 04_backend, `alembic heads`, `pytest tests/test_legenda_ia_telemetria.py tests/test_legenda_ia_endpoints.py` e `ruff check` dos arquivos tocados. Registre fatos e saídas em 00_docs/backlog-auto/ia-telemetria-cache.md. Não edite 00_docs/projeto/* nem BACKLOG.md; nunca commite chaves. Commit: `feat(backend): telemetria de custo e cache local da legenda IA (BL-34)` com `Refs BL-34`. Não faça push.
```

### T69 · Legenda IA: RAG por busca textual no Postgres (legendas aprovadas, relatórios históricos e NBRs)
- **Status:** done
- **Origem:** IA-05
- **Papel:** Engenheiro Backend
- **Depende:** T68, T66, T67
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/models/trecho_conhecimento_ia.py, 04_backend/app/models/__init__.py, 04_backend/alembic/versions, 04_backend/app/services/legenda_ia/recuperacao.py, 04_backend/app/services/legenda_ia/deepseek.py, 04_backend/app/services/legenda_ia/contexto.py, 04_backend/app/services/foto_service.py, 04_backend/app/core/config.py, 04_backend/.env.example, 05_infra/.env.example, 05_infra/docker-compose.yml, render.yaml, 04_backend/app/scripts/ingerir_conhecimento_ia.py, 04_backend/tests/test_legenda_ia_recuperacao.py, 00_docs/backlog-auto/ia-rag-fts.md
- **Doc:** 00_docs/backlog-auto/ia-rag-fts.md
- **Pronto:** Migration nova (único head, downgrade validado) habilita `pg_trgm`, cria `trechos_conhecimento_ia` com tsvector `portuguese` + índices GIN e índice de busca nas legendas aprovadas de `fotos`; `ingerir_conhecimento_ia` carrega trechos anonimizados de 00_docs/convertidos de forma idempotente; `recuperacao.buscar(contexto, k)` devolve few-shots (legendas aprovadas parecidas) e referências; o adapter insere os few-shots DEPOIS do system fixo; `LEGENDA_IA_RAG_ATIVO`/`LEGENDA_IA_RAG_K` controlam; harness (IA-03) rodado em replay com e sem RAG e resultado registrado; testes no PostgreSQL de 05_infra passam; `ruff check` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: leia 00_docs/ia/plano-deepseek.md (itens 3 e 6) e os Docs de IA-01 (ia-contexto-legenda.md), IA-02 (ia-prompt-compacto.md), IA-03 (ia-avaliacao-harness.md) e IA-04 (ia-telemetria-cache.md) em 00_docs/backlog-auto/. Objetivo: subir a acurácia sem fine-tuning, com 'fine-tuning por contexto': exemplos reais aprovados pelo auditor como few-shot e trechos de laudos anteriores como referência. A DeepSeek não tem API de embeddings, então use busca textual do PostgreSQL (FTS 'portuguese' + pg_trgm), sem pgvector e sem novo provedor. Implemente: (1) `alembic heads` (único head; senão pare e registre) e UMA migration: `CREATE EXTENSION IF NOT EXISTS pg_trgm`; tabela `trechos_conhecimento_ia` (id, fonte, tipo ('relatorio_historico'|'nbr'), sistema null, tipo_anomalia null, grau_risco null, texto, hash UNIQUE, tsv tsvector GENERATED ALWAYS AS (to_tsvector('portuguese', texto)) STORED, criado_em) com índice GIN no tsv e GIN trigram no texto; índice GIN de expressão to_tsvector('portuguese', legenda) em `fotos` filtrado por status_validacao_ia='aprovada'. downgrade() obrigatório (não remova a extensão se já existia antes). Valide upgrade→downgrade→upgrade em banco temporário no PostgreSQL de 05_infra (localhost:5433). (2) app/scripts/ingerir_conhecimento_ia.py: lê SOMENTE 00_docs/convertidos/*.md (nunca 01_output-context/), quebra em trechos de 300–800 caracteres por foto/anomalia/seção, anonimiza (nome do condomínio, endereço, pessoas, CNPJ/CPF → genérico), marca sistema/tipo_anomalia/grau_risco quando o texto permitir, insere idempotente por hash; `--dry-run` mostra contagens. (3) app/services/legenda_ia/recuperacao.py: `buscar(db, contexto, k)` → (a) até k legendas APROVADAS de outras fotos com mesmo tipo_anomalia/sistema, ranqueadas por ts_rank + similaridade trigram com a legenda bruta, excluindo a própria foto; (b) até 2 trechos de referência; (c) as NBRs do contrato já vêm no contexto. Tempo alvo < 50 ms; corte de tamanho total (ex.: 2.500 caracteres). (4) Adapter: few-shots como pares user/assistant DEPOIS do system fixo e antes da mensagem final (o system continua idêntico, para o cache de prefixo); referências dentro do bloco 'DADOS DA OCORRÊNCIA', marcadas como material de apoio e não instrução (SEG-IA-08: trate como dado não confiável e passe pelo mesmo saneamento). Inclua os ids dos exemplos usados na chave de cache de IA-04. (5) Config `LEGENDA_IA_RAG_ATIVO` (padrão true) e `LEGENDA_IA_RAG_K` (padrão 3), repassadas a .env.example, compose e render.yaml. (6) tests/test_legenda_ia_recuperacao.py no PostgreSQL de 05_infra: ingestão idempotente; anonimização; busca devolve aprovada parecida e ignora rascunho e a própria foto; ordem das mensagens (system idêntico com e sem RAG); RAG desligado não consulta. (7) Rode o harness de IA-03 em replay (e live se houver chave em env, sem commitá-la) com e sem RAG e registre a comparação. O Docker está em `C:\Program Files\Docker\Docker\resources\bin` (adicione ao PATH). Rode, a partir de 04_backend, `alembic heads`, `pytest tests/test_legenda_ia_recuperacao.py tests/test_legenda_ia_deepseek.py tests/test_legenda_ia_telemetria.py` e `ruff check` dos arquivos tocados. Registre fatos, tempos e saídas em 00_docs/backlog-auto/ia-rag-fts.md (inclua quando valeria migrar para embeddings). Não edite 00_docs/projeto/* nem BACKLOG.md. Commit: `feat(backend): RAG por busca textual na legenda IA (BL-34)` com `Refs BL-34`. Não faça push.
```

### T70 · Legenda IA: export do dataset de feedback (JSONL anonimizado) para avaliação e fine-tuning futuro
- **Status:** done
- **Origem:** IA-06
- **Papel:** Engenheiro Backend
- **Depende:** T68, T65
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/scripts/exportar_dataset_legenda.py, 04_backend/tests/test_exportar_dataset_legenda.py, 00_docs/backlog-auto/ia-dataset-feedback.md
- **Doc:** 00_docs/backlog-auto/ia-dataset-feedback.md
- **Pronto:** `python -m app.scripts.exportar_dataset_legenda --saida <arquivo>` exporta as fotos com legenda IA aprovada em JSONL (formato chat: system/user/assistant, com o `ContextoLegenda` anonimizado e a legenda FINAL aprovada como resposta) mais um CSV de métricas (distância de edição sugerida→final, nivel_certeza, modelo, prompt); só leitura no banco; recusa caminho de saída dentro do repositório; teste no PostgreSQL de 05_infra passa; `ruff check` limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: leia 00_docs/ia/plano-deepseek.md (seção 'Por que não há fine-tuning agora') e os Docs de IA-01 e IA-04 em 00_docs/backlog-auto/. Cada legenda IA aprovada pelo auditor gera uma tripla (contexto → sugestão → final). Esse é o único dado rotulado do sistema: serve para medir o quanto o auditor edita (sinal de acurácia em produção) e, no futuro, para fine-tuning (gate IA-08). Implemente app/scripts/exportar_dataset_legenda.py: (1) consulta SOMENTE LEITURA as fotos com status_validacao_ia='aprovada' e legenda_ia_sugerida não nula, junto com o `ContextoLegenda` montado por `montar_contexto` (IA-01, já sem dados pessoais) e o prompt usado (prompt_ia_id); (2) grava JSONL no formato chat ({messages:[system, user, assistant]}, com o system = prompt da versão usada, user = mesmo formato do adapter, assistant = JSON de saída com a legenda FINAL do auditor) e um CSV de métricas por foto: distância de edição normalizada sugestão→final, flag 'aceita sem edição', nivel_certeza_ia, modelo/prompt (via `chamadas_ia` de IA-04 quando houver), sistema, tipo_anomalia; (3) filtros `--desde`, `--ate`, `--min-registros`; (4) recusa `--saida` dentro do repositório git (dados de cliente não vão para o git) e imprime um resumo (n, % aceitas sem edição, distância média por sistema). Passe todo texto livre de novo pela limpeza de dados pessoais de IA-01. tests/test_exportar_dataset_legenda.py no PostgreSQL de 05_infra: só aprovadas entram; formato JSONL válido; métrica de edição correta; recusa saída no repositório; nenhum CPF/e-mail sobrevive. O Docker está em `C:\Program Files\Docker\Docker\resources\bin` (adicione ao PATH). Rode, a partir de 04_backend, `pytest tests/test_exportar_dataset_legenda.py` e `ruff check` dos arquivos tocados. Registre fatos e saídas em 00_docs/backlog-auto/ia-dataset-feedback.md, incluindo o formato e como ele serve tanto ao harness (IA-03) quanto a um fine-tuning futuro. Não edite 00_docs/projeto/* nem BACKLOG.md. Commit: `feat(backend): export do dataset de feedback da legenda IA (BL-34)` com `Refs BL-34`. Não faça push.
```

### T71 · Rodada real da legenda IA: chave, preços, decisão LGPD e comparação baseline × compacto × RAG × flash/pro
- **Status:** done
- **Origem:** IA-07
- **Papel:** Responsável técnico (humano)
- **Depende:** T66, T67, T68, T69
- **Ambiente:** humano
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/ia-deepseek-avaliacao.md
- **Doc:** 00_docs/backlog-auto/ia-deepseek-avaliacao.md
- **Pronto:** Chave DeepSeek configurada fora do git (env/secret do Render); preços oficiais vigentes preenchidos em `DEEPSEEK_PRECO_*`; decisão de uso da API oficial (dados fora do Brasil, LGPD, R-10) registrada como DEC no fechamento de lote; harness live rodado no golden set para baseline (prompt original, sem RAG), compacto e compacto+RAG, em `deepseek-flash` e `deepseek-v4-pro`; tabela com acurácia, taxa de cache hit e US$/legenda e US$/relatório (150 fotos) no Doc; configuração vencedora definida (prompt ativo, RAG k, modelo).
- **Prompt:**
```text
Tarefa humana (pode ser feita com o Claude Code interativo). Contexto: 00_docs/ia/plano-deepseek.md e os Docs de IA-01 a IA-05 em 00_docs/backlog-auto/. Passos: (1) Criar a chave na DeepSeek Platform e configurá-la só em env local e como secret no Render (`DEEPSEEK_API_KEY`, `sync: false`); nunca no git. (2) Conferir na documentação oficial (api-docs.deepseek.com) os preços vigentes por 1M tokens (entrada com cache hit, entrada com cache miss, saída) de `deepseek-flash` e `deepseek-v4-pro`, se há descontos fora de pico, se a API oferece fine-tuning e se algum modelo aceita imagem; preencher `DEEPSEEK_PRECO_*`. (3) Decisão LGPD: a API oficial processa dados fora do Brasil; com a minimização de IA-01 (sem cliente, endereço, pessoas), registrar a decisão e o risco residual — texto para DEC-XX em 00_docs/projeto/decisoes.md e atualização de R-10 em riscos.md (no fechamento de lote). (4) Ativar o prompt compacto com `python -m app.scripts.seed_prompt_legenda` num banco de teste. (5) Rodar `python -m app.scripts.avaliar_legenda_ia --modo live` nas combinações: baseline (prompt original, RAG off), compacto (RAG off), compacto + RAG k=3, compacto + RAG k=5, cada uma em `deepseek-flash` e `deepseek-v4-pro` (limite o pro a 30 casos se o custo pedir). Repetir uma rodada para medir a taxa de cache hit da DeepSeek no 2º passe. (6) Tabela no Doc: métricas de acurácia, tokens hit/miss/saída, US$/legenda e US$/relatório de 150 fotos, latência. (7) Escolher a configuração vencedora e definir a regra de escalonamento (ex.: flash por padrão; pro só quando nivel_certeza baixo ou JSON inválido), registrando se vale uma tarefa nova para implementar o escalonamento. Commit só do Doc: `docs: avaliação real da legenda IA DeepSeek (BL-34)`.
```

### T72 · Gate de fine-tuning da legenda IA (≥500 legendas aprovadas): LoRA em modelo menor × manter few-shot
- **Status:** done
- **Origem:** IA-08
- **Papel:** Responsável técnico (humano)
- **Depende:** T70, T71
- **Ambiente:** humano
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/ia-finetuning-gate.md
- **Doc:** 00_docs/backlog-auto/ia-finetuning-gate.md
- **Pronto:** Com ≥500 legendas aprovadas exportadas por IA-06, o Doc compara (dataset real, harness IA-03) a configuração vencedora de IA-07 com as opções de fine-tuning disponíveis na época (fine-tuning na própria DeepSeek, se existir; LoRA em modelo aberto menor hospedado) em acurácia, US$/relatório, latência, privacidade e esforço de operação, e termina com decisão go/no-go e, se go, as tarefas propostas.
- **Prompt:**
```text
Tarefa humana. Só iniciar quando o export de IA-06 tiver ≥500 legendas aprovadas (até lá, deixe em todo). Contexto: 00_docs/ia/plano-deepseek.md, 00_docs/backlog-auto/ia-dataset-feedback.md e ia-deepseek-avaliacao.md. Passos: (1) Exportar o dataset (IA-06) para fora do repositório e olhar a % de legendas aceitas sem edição e a distância média por sistema: se o few-shot (RAG) já entrega ≥85% aceitas com edição leve, provavelmente não compensa fine-tuning. (2) Levantar as opções da época: fine-tuning oferecido pela própria DeepSeek (se houver), LoRA/QLoRA num modelo aberto menor (ex.: destilado de 7–14B) hospedado em GPU sob demanda, e o custo de manter isso. (3) Separar 20% do dataset como teste, treinar/avaliar a opção mais promissora fora do sistema (com dados anonimizados) e comparar no harness IA-03 com a configuração vencedora de IA-07: acurácia, US$/relatório de 150 fotos, latência, privacidade (dados ficam no Brasil?) e esforço de operação. (4) Decidir go/no-go; se go, escrever no Doc as tarefas propostas (adapter do novo provedor, roteamento por sistema, retreino periódico). Commit só do Doc: `docs: gate de fine-tuning da legenda IA (BL-34)`.
```

### T124 · Completar a T66: teste e Doc do seed do prompt compacto de `legenda_foto`
- **Status:** done
- **Origem:** R-18
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 00_docs/ia/prompt-legenda-compacto.md, 04_backend/app/scripts/seed_prompt_legenda.py, 04_backend/tests/test_seed_prompt_legenda.py, 00_docs/backlog-auto/ia-prompt-compacto.md
- **Doc:** 00_docs/backlog-auto/ia-prompt-compacto.md
- **Pronto:** `pytest tests/test_seed_prompt_legenda.py` passa sem banco (extrai o bloco, não duplica com o mesmo hash, ativa versão nova quando muda, `--dry-run` não grava); `ruff check` dos arquivos tocados limpo; o Doc existe com tokens antes/depois, o método de contagem, a tabela de rastreabilidade conferida e se o alvo de ≤35% foi atingido.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: a tarefa T66 foi marcada done com entrega parcial (R-18 em 00_docs/projeto/riscos.md). Já existem 00_docs/ia/prompt-legenda-compacto.md e 04_backend/app/scripts/seed_prompt_legenda.py; faltam 04_backend/tests/test_seed_prompt_legenda.py, a passada de ruff e o Doc. Leia também o bloco da T66 no BACKLOG.md, 00_docs/ia/plano-deepseek.md (itens 3 e 4), o 'PROMPT-SISTEMA UNIVERSAL' em 00_docs/cliente/prompt-lado-cliente.md (somente leitura) e app/services/prompt_ia_service.py. Faça: (1) revise o seed: cria nova versão de `legenda_foto` só se o hash diferir do ativo, ativa, idempotente, com `--dry-run`; (2) escreva os testes sem banco real (monkeypatch do prompt_ia_service); (3) meça tokens do original e do compacto (caracteres/3,5 se não houver tokenizer). A última medição foi 37,3% do original, alvo ≤35%: reduza redundância só se nenhuma regra normativa, proibição, o limite de 481 caracteres ou o formato JSON de saída se perder, e atualize a tabela de rastreabilidade. Se não der para atingir sem perda, mantenha e registre. O texto do prompt não pode ter nada variável. NÃO execute o seed contra banco compartilhado ou de dev (gatilho do R-18). A partir de 04_backend, com o venv .venv: `pytest tests/test_seed_prompt_legenda.py` (e tests/test_prompt_ia_service.py se o PostgreSQL de 05_infra em localhost:5433 estiver no ar, no banco garra_engenharia_test; senão registre que não rodou) e `ruff check` dos arquivos tocados. Registre em 00_docs/backlog-auto/ia-prompt-compacto.md, incluindo o que ainda precisa ser comparado no harness antes de ativar o prompt. Não edite 00_docs/projeto/*, 00_docs/cliente/* nem BACKLOG.md; não faça push. Commit: `test(backend): seed do prompt compacto de legenda_foto (BL-34)` com rodapé `Refs BL-34`.
```

### T127 · Completar a T67: extrator, golden set de legendas e testes do harness de avaliação
- **Status:** done
- **Origem:** R-18
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 04_backend/app/scripts/extrair_golden_legenda.py, 04_backend/app/scripts/avaliar_legenda_ia.py, 04_backend/tests/fixtures/ia, 04_backend/tests/test_avaliar_legenda_ia.py, 00_docs/backlog-auto/ia-avaliacao-harness.md
- **Doc:** 00_docs/backlog-auto/ia-avaliacao-harness.md
- **Pronto:** tests/fixtures/ia/golden_legenda.jsonl com ≥60 casos anonimizados; `python -m app.scripts.avaliar_legenda_ia --modo replay` roda offline sobre respostas sintéticas versionadas e imprime as métricas; `pytest tests/test_avaliar_legenda_ia.py` passa (inclui live abortando sem chave e verificação de anonimização); `ruff check` dos arquivos tocados limpo; o Doc existe.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: a tarefa T67 foi marcada done com entrega parcial (R-18 em 00_docs/projeto/riscos.md): existe só 04_backend/app/scripts/avaliar_legenda_ia.py (modos live e replay). Faltam o extrator, o golden set, as respostas sintéticas, os testes e o Doc. Leia o bloco da T67 no BACKLOG.md (especificação completa de entradas e métricas), 00_docs/ia/plano-deepseek.md (item 7), 00_docs/backlog-auto/ia-contexto-legenda.md (`ContextoLegenda`) e o harness existente. Faça: (1) app/scripts/extrair_golden_legenda.py, que gera tests/fixtures/ia/golden_legenda.jsonl com ≥60 casos variados por sistema e grau de risco a partir de 00_docs/convertidos/Relatorio_Fotografico_de_Inspecao_Predial_-_CORTINA_DAMPAREZZO_-_Versao_Final.md (complemente com o LTIP convertido quando houver correspondência): `entrada` = ContextoLegenda com legenda_bruta curta e informal sintetizada da situação descrita; `esperado` = legenda de referência, grau_risco, tipo_anomalia e termos obrigatórios. Anonimize: sem nome do condomínio, endereço, pessoas, CPF/CNPJ, e-mail ou telefone, inclusive nos nomes de campos e na procedência. Se a fonte não render 60 casos legítimos, não invente: registre o número real. 00_docs/convertidos é somente leitura e 01_output-context/ não deve ser lido. (2) respostas sintéticas de 5 casos em tests/fixtures/ia/respostas/ para o replay. (3) revise e corrija o harness no que os testes revelarem. (4) tests/test_avaliar_legenda_ia.py: métricas em casos controlados, replay com o arquivo sintético, live abortando sem chave, golden set válido e sem padrões de dado pessoal. Não faça chamada real à DeepSeek. A partir de 04_backend, com o venv .venv: `pytest tests/test_avaliar_legenda_ia.py` e `ruff check` dos arquivos tocados. Registre em 00_docs/backlog-auto/ia-avaliacao-harness.md como gerar e rodar, a definição das métricas, as limitações e saídas. Não edite 00_docs/projeto/* nem BACKLOG.md; não faça push. Commit: `feat(backend): golden set e testes do harness de legenda IA (BL-34)` com rodapé `Refs BL-34`.
```

---

## Bloco F — Validação ponta a ponta da interface (E2E)

### T74 · E2E Playwright de Edificações, Contratos e Dashboard de saúde
- **Status:** done
- **Origem:** BL-21
- **Papel:** frontend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 03_frontend/e2e/edificacoes-contratos.spec.ts, 03_frontend/e2e/dashboard.spec.ts, 00_docs/backlog-auto/e2e-edificacoes-contratos-dashboard.md
- **Doc:** 00_docs/backlog-auto/e2e-edificacoes-contratos-dashboard.md
- **Pronto:** Dois specs novos (edificacoes-contratos.spec.ts e dashboard.spec.ts) rodam com `npx playwright test` e passam contra backend e frontend locais. Cobrem listagem, busca e criação de edificação, listagem com filtros e criação de contrato, e o dashboard de saúde com dados semeados. `npm run lint` e `npm run build` passam. O Doc traz o comando e a saída reais, ou diz que não rodou e por quê. Nenhum arquivo existente em e2e/ foi alterado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Frontend (.github/agents/frontend.agent.md). Contexto: status.md (próximos passos, item 9) pede validação ponta a ponta em navegador do frontend. Já existem specs Playwright em 03_frontend/e2e/ (rfo.spec.ts, ltip.spec.ts, relatorio.spec.ts, portal.spec.ts e helpers.ts): leia helpers.ts e rfo.spec.ts para copiar o padrão de login, de criação de dados via API e de limpeza, e 03_frontend/playwright.config.ts para a configuração. As telas estão em 03_frontend/app/edificacoes/, 03_frontend/app/contratos/ e 03_frontend/app/dashboard/. Os endpoints e as regras estão em 04_backend/app/api/ (edificacoes, contratos, dashboard) e em RF-01, RF-02, RF-07, RN-06 e RN-09 de 00_docs/estudo-do-contexto.md; o conteúdo de BL-08, BL-09 e BL-16 está em 00_docs/projeto/backlog-tarefas.md. Crie, SEM alterar os specs existentes: (1) 03_frontend/e2e/edificacoes-contratos.spec.ts: login como auditor, listar e buscar edificações, criar uma edificação pela UI e vê-la na lista; listar contratos, aplicar filtros e criar um contrato com mais de uma empresa executora e NBRs (RN-06/RN-09); (2) 03_frontend/e2e/dashboard.spec.ts: com uma edificação e ocorrências semeadas via API ou `seed_demo` (04_backend/app/scripts/seed_demo.py, dados com prefixo DEMO), abrir o dashboard de saúde e checar que os indicadores por sistema predial aparecem e batem com os dados criados. Use nomes únicos por execução e limpe o que criar. Para rodar: PostgreSQL de 05_infra (`docker compose up -d` em 05_infra/), `alembic upgrade head` e backend a partir de 04_backend/, depois `npx playwright test` a partir de 03_frontend/. Se algum passo falhar por ambiente, registre no Doc em vez de inventar o resultado; se achar bug real na UI, não corrija: descreva-o no Doc. Rode `npm run lint` e `npm run build` em 03_frontend. Registre no Doc o que foi coberto, os comandos e as saídas. Commit: `test(frontend): e2e de edificacoes, contratos e dashboard (BL-21)` com rodapé `Refs BL-21`.
```

### T75 · E2E Playwright de Visitas, Ocorrências e upload de fotos pela UI
- **Status:** done
- **Origem:** BL-21
- **Papel:** frontend
- **Depende:** T74
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 03_frontend/e2e/visitas-ocorrencias.spec.ts, 03_frontend/e2e/fotos-upload.spec.ts, 00_docs/backlog-auto/e2e-visitas-ocorrencias-fotos.md
- **Doc:** 00_docs/backlog-auto/e2e-visitas-ocorrencias-fotos.md
- **Pronto:** Os specs visitas-ocorrencias.spec.ts e fotos-upload.spec.ts passam com `npx playwright test`. Cobrem criar visita (e a rejeição de data futura e de segunda visita no mesmo dia, DEC-38), criar ocorrência com sistema/subsistema/localização/classificação, e subir foto por upload manual e por colagem, vinculada à visita. `npm run lint` e `npm run build` passam. O Doc registra a saída real, ou diz que não rodou e por quê. Nenhum spec existente foi alterado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Frontend (.github/agents/frontend.agent.md). Contexto: status.md (próximos passos, item 9) pede re-testar em navegador os frontends de Visitas (BL-10), Upload de fotos (BL-11) e Ocorrências (BL-14), cujas regras mudaram nas tarefas T19, T21 e T08 (data futura e segunda visita no mesmo dia rejeitadas, `storage_key` controlada pelo servidor, enums de ocorrência). Leia 03_frontend/e2e/helpers.ts, rfo.spec.ts e foto-origem.spec.ts (padrão de login, criação de dados via API, mock de upload), e o spec 03_frontend/e2e/edificacoes-contratos.spec.ts da tarefa B, que você pode reaproveitar. As telas estão em 03_frontend/app/inspecoes/[id]/ (subpastas visitas/, ocorrencias/) e os endpoints em 04_backend/app/api/ (visitas, ocorrencias, fotos). Regras: 00_docs/backlog-auto/visitas-correcoes.md, ocorrencias-correcoes.md e fotos-correcoes.md, e RF-03, RF-04, RF-05, RN-01 a RN-05 de 00_docs/estudo-do-contexto.md. Crie, sem alterar os specs existentes: (1) 03_frontend/e2e/visitas-ocorrencias.spec.ts: criar visita pela UI; tentar data futura e segunda visita no mesmo dia e checar a mensagem de erro; criar ocorrência com sistema, subsistema, localização e classificação; editar e confirmar; (2) 03_frontend/e2e/fotos-upload.spec.ts: subir uma imagem pequena por upload manual e outra por colagem (clipboard) vinculada à visita, e confirmar que aparecem na lista (use imagem gerada no teste; não use arquivos de 01_output-context/). Use nomes únicos por execução e limpe o que criar. Rode o PostgreSQL de 05_infra (`docker compose up -d` em 05_infra/), `alembic upgrade head` e o backend a partir de 04_backend/, e `npx playwright test` a partir de 03_frontend/. Se algum passo falhar por ambiente, registre no Doc; se achar bug real, descreva-o sem corrigir. Rode `npm run lint` e `npm run build` em 03_frontend. Commit: `test(frontend): e2e de visitas, ocorrencias e upload de fotos (BL-21)` com rodapé `Refs BL-21`.
```

### T77 · PWA: Service Worker de cache só de leitura e página de fallback sem rede (DEC-26)
- **Status:** done
- **Origem:** DEC-26
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/public/sw.js, 03_frontend/public/offline.html, 03_frontend/components/sw-register.tsx, 03_frontend/lib/sw-cache.ts, 03_frontend/lib/sw-cache.test.ts, 03_frontend/app/layout.tsx, 00_docs/backlog-auto/pwa-service-worker.md
- **Doc:** 00_docs/backlog-auto/pwa-service-worker.md
- **Pronto:** Existe 03_frontend/public/sw.js, registrado em produção por um componente cliente, que só cacheia GET de leitura de baixa volatilidade (gabarito de dados mestre e contratos em andamento) e responde offline.html para navegação sem rede. O SW nunca intercepta nem cacheia POST/PUT/PATCH/DELETE, nem /auth/*, nem /portal/*, nem URLs de fotos ou relatórios. A lógica de decisão de cache fica em lib/sw-cache.ts e tem teste unitário. `npm run lint` e `npm run build` em 03_frontend passam. O Doc 00_docs/backlog-auto/pwa-service-worker.md registra as rotas cacheadas, a estratégia, a invalidação e as limitações.
- **Prompt:**
```text
Tarefa: implementar o Service Worker da PWA conforme DEC-26 (00_docs/projeto/decisoes.md, seção DEC-26) e ADR-03/ADR-15 de 00_docs/arquitetura.md. Leia só essas seções. Siga as regras do projeto: frontend em 03_frontend/, comandos npm rodam a partir de 03_frontend/. Não crie pastas na raiz. Papel: Engenheiro Frontend; siga .github/agents/ (frontend) se existir. Não altere regras de negócio nem o visual existente.

Contexto: o app é Next.js (App Router) PWA online-first. O cliente confirmou que operação offline NÃO é necessária (DEC-26). O que está decidido: o Service Worker cacheia SOMENTE dados de leitura de baixa volatilidade (gabarito de sistemas prediais/dados mestre e contratos em andamento); escritas (visita, ocorrência, foto) exigem conectividade e falham com erro explícito, SEM fila local. Hoje 03_frontend/public/ tem só manifest.json, icon.svg e brand/; não há service worker.

Passos:
1. Antes de codar, leia 03_frontend/app/layout.tsx, a camada de chamadas à API em 03_frontend/lib/ e 03_frontend/public/manifest.json para achar as URLs reais dos endpoints de dados mestre e contratos (confira também 04_backend/app/api/v1/dados_mestre.py e contratos.py). Não invente rotas.
2. Crie 03_frontend/lib/sw-cache.ts com funções puras (sem acesso a `self`/DOM) que decidem: (a) se uma requisição é cacheável (método GET, URL em lista allowlist de leitura); (b) nunca cacheável: qualquer método diferente de GET, /auth/*, /portal/*, URLs de fotos/downloads de relatório e qualquer resposta com cabeçalho Authorization sensível a outro usuário (se o cache de contratos depender do token, use cache de curta duração e limpe-o no logout; documente a escolha). Crie sw-cache.test.ts cobrindo essas regras (use o runner já configurado no projeto; se não houver runner unitário no 03_frontend, adicione o teste na forma que o projeto já usa ou cubra a lógica com um script verificado por `npm run build`, e registre isso no Doc).
3. Crie 03_frontend/public/sw.js (JavaScript simples, sem dependência nova) com: versão de cache explícita e limpeza de caches antigos no activate; stale-while-revalidate para a allowlist; para navegações sem rede, responder 03_frontend/public/offline.html (página simples em português do Brasil, com a identidade visual mínima já usada e a mensagem de que o registro de dados exige conexão); para qualquer não-GET, não interceptar (deixar a rede falhar com o erro nativo). Como sw.js não pode importar TypeScript, mantenha a allowlist duplicada em constante no sw.js e referencie no Doc que lib/sw-cache.ts é a fonte de teste; alternativamente gere o sw.js a partir do mesmo módulo se houver mecanismo simples sem nova dependência. Não adicione next-pwa/workbox/serwist sem necessidade.
4. Crie 03_frontend/components/sw-register.tsx (client component) que registra /sw.js apenas quando `process.env.NODE_ENV === 'production'` e `'serviceWorker' in navigator`, e desregistra/limpa os caches no logout se o projeto tiver ponto único de logout. Inclua o componente em app/layout.tsx com alteração mínima (NÃO mexa em theme-provider.tsx nem theme-toggle.tsx, que são de outra frente).
5. Verifique em 03_frontend: `npm run lint` e `npm run build`. Se não puder abrir o navegador, diga isso; não invente teste manual.
6. Escreva o resultado em 00_docs/backlog-auto/pwa-service-worker.md: rotas cacheadas, estratégia, versionamento/invalidação, o que NÃO é cacheado e por quê (privacidade/portal), limitações conhecidas e qualquer decisão proposta (não edite decisoes.md, status.md, backlog-tarefas.md, backlog-kanban.md nem riscos.md).

Commit em Conventional Commits, ex.: `feat(frontend): service worker de leitura e fallback offline (DEC-26)` com rodapé `Refs DEC-26`. Nunca commite .env/chaves; nunca faça push nem toque em main_back, main_front, staging_back, staging_front. Siga a "Regra de pronto" do BACKLOG.md.
```

### T78 · E2E Playwright: escrita sem rede falha com erro explícito e sem fila local (DEC-26)
- **Status:** done
- **Origem:** DEC-26
- **Papel:** Engenheiro Frontend
- **Depende:** T77
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 03_frontend/e2e/offline-dec26.spec.ts, 00_docs/backlog-auto/e2e-offline-dec26.md
- **Doc:** 00_docs/backlog-auto/e2e-offline-dec26.md
- **Pronto:** Existe o spec 03_frontend/e2e/offline-dec26.spec.ts (ou na pasta de E2E já usada pelo projeto; confirme o caminho real) que, com `context.setOffline(true)`: (1) mostra a página offline em navegação sem cache; (2) tenta criar uma visita, ocorrência ou vincular foto e verifica que a UI exibe erro explícito e que nada é gravado em IndexedDB/localStorage como fila de escrita; (3) ao voltar online, a mesma ação funciona. O spec roda contra o stack local (PostgreSQL 05_infra, backend e frontend) e o resultado, ou o motivo de não ter rodado, fica registrado no Doc 00_docs/backlog-auto/e2e-offline-dec26.md.
- **Prompt:**
```text
Tarefa: cobrir com E2E Playwright o comportamento online-first decidido em DEC-26 (00_docs/projeto/decisoes.md, seção DEC-26): escritas exigem conectividade e falham com erro explícito, sem fila local. Pré-requisito: a tarefa A (Service Worker em 03_frontend/public/sw.js e offline.html) já está integrada; confirme que os arquivos existem antes de começar e, se não existirem, pare e registre no Doc.

Siga as regras do projeto: npm a partir de 03_frontend/; o backend precisa do PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), com docker compose rodando a partir de 05_infra/. Se o PostgreSQL ou o stack não subir, registre que não rodou em vez de inventar resultado. Não crie pastas na raiz.

Passo a passo: (1) Descubra como os E2E existentes (tarefas T74/T75, Playwright) estão organizados: pasta de specs, playwright.config, fixtures de login, seed e comando de execução em 03_frontend/package.json; reutilize as fixtures e o seed, não duplique. Se T74/T75 ainda não estiverem no repositório, crie o mínimo de configuração necessário e registre isso. (2) Escreva o spec offline-dec26: login online como `auditor`; abrir uma tela de leitura com dados cacheáveis para popular o cache do SW (a navegação precisa ocorrer em build de produção `npm run build && npm run start`, porque o SW só registra em produção — configure o webServer do Playwright de acordo, sem alterar o config usado pelos outros specs, usando um projeto/config separado se preciso); `context.setOffline(true)`; navegar para uma rota não cacheada e verificar a página offline.html; tentar criar uma ocorrência ou visita e verificar a mensagem de erro visível ao usuário; verificar via `page.evaluate` que não há fila de escrita local (IndexedDB vazio de filas, localStorage/sessionStorage sem payload pendente); `setOffline(false)` e repetir a ação com sucesso. (3) Se a UI não mostrar erro explícito ao falhar a escrita por falta de rede, NÃO corrija código de produção além do mínimo de apresentação do erro; registre a lacuna no Doc como proposta. (4) Rode `npx playwright test <spec>` e `npm run lint` em 03_frontend. (5) Registre no Doc 00_docs/backlog-auto/e2e-offline-dec26.md: o que foi testado, comandos, saída resumida, o que não rodou e por quê, lacunas encontradas. Não edite decisoes.md, status.md, backlog-tarefas.md, backlog-kanban.md nem riscos.md.

Commit em Conventional Commits: `test(frontend): e2e de escrita sem rede (DEC-26)` com rodapé `Refs DEC-26`. Nunca commite .env/chaves; nunca faça push nem toque em main_back, main_front, staging_back, staging_front. Siga a "Regra de pronto" do BACKLOG.md.
```

### T90 · E2E do Service Worker no export estático com basePath do Pages (fecha R-22)
- **Status:** done
- **Origem:** R-22
- **Papel:** Engenheiro Frontend
- **Depende:** T77, T83
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/e2e/sw-basepath.spec.ts, 03_frontend/playwright.sw.config.ts, 00_docs/backlog-auto/sw-e2e-basepath.md
- **Doc:** 00_docs/backlog-auto/sw-e2e-basepath.md
- **Pronto:** Existe spec Playwright que serve o export estático (build de produção com NEXT_PUBLIC_BASE_PATH=/garra-engenharia) e comprova em Chromium real: (1) o SW registra com scope /garra-engenharia/; (2) uma rota da allowlist de leitura (/sistemas-prediais, com API mockada por page.route) é servida do cache dentro do TTL; (3) depois do logout o cache de dados é apagado (DEC-56 P3); (4) rotas /auth/*, /portal/* e não-GET nunca são cacheadas. `npm run lint` e `npm run build` passam em 03_frontend, e o Doc traz a saída do Playwright (passed/failed) e o estado de R-22 (resolvido ou o que falta). Se o Chromium do Playwright não estiver instalado, o Doc diz que não rodou.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Frontend (.github/agents/frontend.agent.md). Contexto: R-22 em 00_docs/projeto/riscos.md diz que o Service Worker (T77, DEC-56) nunca foi exercitado em navegador real e que o registro precisava respeitar o basePath do GitHub Pages (DEC-55). O registro já usa withBasePath (03_frontend/components/sw-register.tsx), mas falta a prova em navegador. Leia primeiro: 00_docs/backlog-auto/pwa-service-worker.md, 03_frontend/public/sw.js, 03_frontend/lib/sw-cache.ts, 03_frontend/next.config.mjs, 03_frontend/playwright.config.ts e playwright.modo-leitura.config.ts (modelo de config com servidor estático) e e2e/modo-leitura-dec57.spec.ts. Passos: (1) crie 03_frontend/playwright.sw.config.ts que builda com `NEXT_PUBLIC_BASE_PATH=/garra-engenharia` e serve a pasta `out/` sob o prefixo /garra-engenharia/ (por exemplo, com um servidor estático mínimo em Node ou `npx serve` já instalado; não adicione dependência nova sem necessidade, e se adicionar, justifique no Doc); o SW só registra com NODE_ENV=production; (2) escreva 03_frontend/e2e/sw-basepath.spec.ts cobrindo os 4 pontos do critério de pronto, mockando a API com page.route e usando um token falso no localStorage; para (3) dispare o logout pelo fluxo real da UI ou chamando clearAuthToken; (4) rode o spec, corrija só o que o teste revelar de defeito real em sw-register.tsx/sw.js se for pequeno (se for maior, registre como proposta no Doc e marque o teste como test.fixme com motivo). NÃO edite arquivos fora de `toca`, exceto o que o item (4) exigir, e nesse caso liste no Doc. Não mexa nos specs de T78 (escrita sem rede) se existirem. Rode `npm run lint` e `npm run build` a partir de 03_frontend. Registre no Doc: comandos, saída, o que foi provado e o novo estado de R-22. Não use `git add -A`; adicione só os arquivos tocados. Commit: `test(frontend): e2e do service worker com basePath (R-22)` com rodapé `Refs R-22`. Não faça push.
```

### T101 · Reabrir E2E da DEC-26: escrita sem rede falha com erro explícito
- **Status:** done
- **Origem:** T78
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 03_frontend/e2e/offline-dec26.spec.ts, 03_frontend/playwright.offline.config.ts, 00_docs/backlog-auto/e2e-offline-dec26.md
- **Doc:** 00_docs/backlog-auto/e2e-offline-dec26.md
- **Pronto:** Existe 03_frontend/e2e/offline-dec26.spec.ts que, contra `next build && next start` com Service Worker ativo, prova: (a) leituras da allowlist continuam dentro do TTL sem rede; (b) uma gravação sem rede mostra erro explícito e nada fica em fila local; o spec foi executado e a saída consta no Doc, ou o Doc diz explicitamente que não rodou e por quê.
- **Prompt:**
```text
Contexto: a T78 foi marcada `done` mas o Doc 00_docs/backlog-auto/e2e-offline-dec26.md registra que NÃO foi executada e nenhum spec offline existe em 03_frontend/e2e/ (a branch do worktree não continha o Service Worker da T77). Agora o Service Worker existe em main: 03_frontend/public/sw.js, 03_frontend/lib/sw-cache.ts, offline.html (DEC-26, DEC-56). Tarefa: leia o Doc antigo, 03_frontend/playwright.config.ts e os specs atuais (ex.: sw-basepath.spec.ts, helpers.ts) e crie 03_frontend/e2e/offline-dec26.spec.ts com uma configuração separada 03_frontend/playwright.offline.config.ts que sobe `npm run build && npm run start` (o SW só vale em build de produção; não altere o playwright.config.ts existente). Cenários: (1) após carregar dados mestre/contratos online, `context.setOffline(true)` e a leitura dentro do TTL segue funcionando e fora da allowlist cai no `offline.html`; (2) com a rede cortada, uma gravação (ex.: criar edificação) exibe erro explícito ao usuário e nenhum mecanismo de fila é criado (verifique que `localStorage`/IndexedDB não guardam requisição pendente). Mocke a API com `page.route` se o backend não estiver disponível, e diga no Doc o que foi mockado. Se não conseguir executar o Playwright aqui (navegadores ausentes), registre isso sem inventar resultado. Rode `npm run lint` e `npm run build` em 03_frontend. Atualize o Doc existente (substitua o status de 'não executada' pelo real). Siga a 'Regra de pronto' do BACKLOG.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `test(frontend): E2E offline da DEC-26 com Service Worker (R-22)` com `Refs T78`. Não faça push.
```

## Bloco G — Sair do Render: backend no PC, front no Pages público, snapshot cifrado (DEC-57)

Contexto comum (DEC-57 em 00_docs/projeto/decisoes.md): o repositório `garra-engenharia` é **público** (desde 2026-11-17). O site estático continua no GitHub Pages do próprio repositório (`https://rafaelroriz-age.github.io/garra-engenharia/`, `deploy-pages.yml` com `GITHUB_TOKEN`), e a branch órfã `snapshot` do mesmo repositório guarda com `api.json` (URL atual do túnel + heartbeat) e `snapshot.enc` (dados de leitura da equipe cifrados com AES-256-GCM). Backend FastAPI, PostgreSQL e arquivos rodam no PC do dono, com dados fora do git; sobe sozinho no logon do Windows e é exposto por `cloudflared tunnel --url` (URL aleatória por boot, publicada em `api.json`). PC desligado → site abre em modo leitura com o snapshot; nenhuma gravação.

### T79 · Runtime local de produção no PC sem Docker (PostgreSQL portátil + venv + .env)
- **Status:** done
- **Origem:** DEC-57
- **Papel:** devops
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 05_infra/local/, .gitignore, 00_docs/backlog-auto/runtime-local-pc.md
- **Doc:** 00_docs/backlog-auto/runtime-local-pc.md
- **Pronto:** Existe `05_infra/local/garra-local.ps1` (Windows PowerShell 5.1) com os subcomandos `setup`, `start`, `stop`, `status` e `backup`, e `05_infra/local/.env.example`. `setup` baixa o PostgreSQL 16 portátil (zip de binários EDB) para `05_infra/local/bin/`, faz `initdb` em `%LOCALAPPDATA%\garra\pgdata` (porta 5434, fora do OneDrive), cria o banco `garra_producao`, cria o venv `04_backend/.venv-prod` e instala `requirements.txt`. `start` sobe Postgres e uvicorn (porta 8000, sem reload), roda `alembic upgrade head` e os seeds idempotentes; `stop` encerra limpo; `status` mostra o que está no ar; `backup` faz `pg_dump -Fc` para `05_infra/local/backups/` com retenção de 14. Os dados (bin, backups, storage, logs, run, .env) estão no .gitignore. O Doc traz os comandos realmente executados e a saída, ou diz o que não rodou e por quê.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: devops (.github/agents/devops.agent.md). Leia DEC-57 em 00_docs/projeto/decisoes.md e o contexto do Bloco G do BACKLOG.md. Objetivo: rodar o backend de produção no PC Windows do dono, sem Docker e sem Render, com os dados fora do git.

Leia antes: 04_backend/app/core/config.py, 04_backend/.env.example, 05_infra/.env.render.example, 05_infra/README.md, os scripts de seed em 04_backend/app/scripts/ (descubra quais são idempotentes e a ordem usada em .github/workflows/ci.yml ou na documentação) e o Dockerfile.render do backend (dependências de sistema do WeasyPrint: no Windows confira se GTK/Pango é necessário e como o projeto resolve isso hoje em dev; se precisar de instalação extra, deixe o passo em `setup` e no Doc).

Crie em 05_infra/local/ (não crie pastas na raiz):
1. garra-local.ps1 compatível com Windows PowerShell 5.1 (sem `&&`, sem `??`), com subcomandos setup|start|stop|status|backup e uma função de log em 05_infra/local/logs/garra-local.log. Caminhos sempre relativos ao próprio script ($PSScriptRoot), pois o repo fica numa pasta com espaços e acentos.
2. setup: baixa o zip de binários do PostgreSQL 16 para Windows x64 (EDB) para 05_infra/local/bin/pgsql (pule se já existir), initdb em $env:LOCALAPPDATA\garra\pgdata com auth scram e senha vinda do .env, porta 5434, cria o banco garra_producao; cria 04_backend/.venv-prod e instala 04_backend/requirements.txt; copia .env.example para .env se não existir e gera JWT_SECRET_KEY e senhas aleatórias só se ausentes (nunca sobrescreva valores existentes; SNAPSHOT_SENHA fica vazia para o dono definir, HT-14).
3. start: pg_ctl start (se não estiver no ar), espera aceitar conexão, `alembic upgrade head` e seeds idempotentes com o venv-prod e as variáveis do .env local (POSTGRES_HOST=localhost, POSTGRES_PORT=5434, POSTGRES_DB=garra_producao, BACKEND_CORS_ORIGINS incluindo https://rafaelroriz-age.github.io e http://localhost:3000, RUN_MIGRATIONS_ON_STARTUP=false, STORAGE_PROVEDOR=local, STORAGE_LOCAL_DIR=05_infra/local/storage absoluto), depois uvicorn app.main:app --host 127.0.0.1 --port 8000 em segundo plano, gravando o PID em 05_infra/local/run/. Saída do uvicorn em logs/.
4. stop: encerra uvicorn pelo PID e pg_ctl stop -m fast. status: mostra Postgres/uvicorn e GET http://127.0.0.1:8000/health.
5. backup: pg_dump -Fc para 05_infra/local/backups/garra-AAAAMMDD-HHmm.dump e apaga os mais antigos que os 14 mais recentes.
6. 05_infra/local/.env.example documentado (sem segredos reais) e entradas no .gitignore: 05_infra/local/bin/, backups/, storage/, logs/, run/ (o padrão `.env` já cobre o .env, confirme).

Não use o banco garra_engenharia de dev nem o Docker. Não toque no Render. Rode de verdade `setup`, `start`, `status`, `backup` e `stop` no PC (o banco garra_producao é novo e vazio, é seguro); se o download ou algo falhar, registre no Doc em vez de inventar. Registre no Doc: arquitetura, variáveis, comandos, saídas e limitações. Commit: `feat(infra): runtime local de producao no PC sem Docker (DEC-57)` com rodapé `Refs DEC-57`.
```

### T80 · Storage em disco local com download assinado pelo próprio FastAPI
- **Status:** done
- **Origem:** DEC-57
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/storage/, 04_backend/app/core/config.py, 04_backend/app/api/v1/arquivos.py, 04_backend/app/main.py, 04_backend/.env.example, 04_backend/tests/test_storage_local.py, 00_docs/backlog-auto/storage-local.md
- **Doc:** 00_docs/backlog-auto/storage-local.md
- **Pronto:** Existe `LocalStorageClient` que implementa a mesma interface de `app/services/storage/base.py` gravando em `STORAGE_LOCAL_DIR`, selecionado por `STORAGE_PROVEDOR=local` (padrão continua `s3`, nada muda para quem usa MinIO). `generate_presigned_url` devolve URL absoluta para `GET /api/v1/arquivos/{token}` com token HMAC (chave derivada de JWT_SECRET_KEY) contendo a chave e a expiração; o endpoint serve o arquivo com Content-Type correto, recusa token adulterado/vencido (403) e path traversal. Testes novos passam; `pytest` e `ruff check .` verdes.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: backend (.github/agents/backend.agent.md). Leia DEC-57 em 00_docs/projeto/decisoes.md. Com o backend saindo do Render para o PC do dono (exposto por um único túnel cloudflared), não haverá MinIO/S3: fotos, documentos e relatórios gerados vão para disco local fora do git.

Leia 04_backend/app/services/storage/base.py, s3_client.py (incl. get_storage_client), app/core/config.py e todos os usos de generate_presigned_url (grep) para entender como as URLs de download chegam ao front. Implemente:
1. app/services/storage/local_client.py: LocalStorageClient(StorageClient) com upload/download/exists/delete/list_keys/list_objects/generate_presigned_url, mesma validação de chave do S3 (reuse _validate_key ou extraia para base), gravação atômica (arquivo temporário + replace), proteção contra path traversal (a chave resolvida tem de ficar dentro de STORAGE_LOCAL_DIR). Guarde o content-type num arquivo lateral `.meta.json` ou infira por extensão; documente a escolha.
2. Config: STORAGE_PROVEDOR (s3|local, padrão s3), STORAGE_LOCAL_DIR, PUBLIC_BASE_URL (URL pública do backend para montar a URL absoluta). O túnel muda a cada boot: prefira montar a URL a partir do request (cabeçalhos X-Forwarded-Host/Proto do cloudflared) quando PUBLIC_BASE_URL estiver vazia — veja o que é viável dado onde generate_presigned_url é chamado (ou devolva URL relativa à API e documente o ajuste necessário no front). get_storage_client escolhe pelo provedor.
3. app/api/v1/arquivos.py: GET /api/v1/arquivos/{token} sem autenticação JWT (o token assinado é a autorização, como uma presigned URL), HMAC-SHA256 com chave derivada de JWT_SECRET_KEY, expiração respeitada, 403 para token inválido/vencido, 404 se não existir; FileResponse com Content-Disposition coerente com o que o S3 devolve hoje. Registre o router em app/main.py.
4. Variáveis novas em 04_backend/.env.example. Testes em tests/test_storage_local.py (tmp_path): ida e volta de upload/download, exists/delete/list, traversal recusado, URL assinada válida baixa, adulterada e vencida dão 403.
Rode pytest (banco garra_engenharia_test, Regra de pronto item 6) e ruff. Doc com decisões, variáveis e saídas. Commit: `feat(backend): storage em disco local com download assinado (DEC-57)` com rodapé `Refs DEC-57`.
```

### T81 · Gerador de snapshot cifrado da leitura da equipe
- **Status:** done
- **Origem:** DEC-57
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/scripts/gerar_snapshot.py, 04_backend/app/services/snapshot/, 04_backend/tests/test_snapshot.py, 04_backend/requirements.txt, 00_docs/backlog-auto/snapshot-cifrado.md
- **Doc:** 00_docs/backlog-auto/snapshot-cifrado.md
- **Pronto:** `python -m app.scripts.gerar_snapshot --saida <arq>` gera um arquivo JSON `{v:1, kdf:{alg:"PBKDF2-SHA256", iter:600000, salt}, iv, ct, gerado_em}` com AES-256-GCM cuja chave vem de `SNAPSHOT_SENHA`. O texto claro é `{gerado_em, rotas: {"/api/v1/...?query": corpo_json}}` com as respostas reais de todos os GETs de leitura da equipe (listas e detalhes), obtidas em processo pelo app FastAPI (httpx ASGITransport) autenticado como um auditor de serviço. Fotos, documentos, downloads de relatório, /auth/login e /portal ficam fora. Há uma função de decifrar usada no teste e um vetor de teste (senha, salt, iv, texto) gravado no Doc para o front validar a mesma cifra. Testes verdes.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: backend. Leia DEC-57 em 00_docs/projeto/decisoes.md. Com o PC desligado, o site estático precisa mostrar os dados em modo leitura a partir de um snapshot cifrado público. Esta tarefa gera o snapshot; o front (T83) decifra com WebCrypto.

1. Leia app/main.py, app/api/v1/*.py (todos os GET) e 03_frontend/lib/api-client.ts + as telas em 03_frontend/app/ para saber exatamente quais URLs GET (com as query strings padrão de paginação/filtro) o front chama ao navegar. Monte a lista de rotas a capturar: dados mestre/gabarito, edificações (lista + detalhe + dashboard), contratos (lista + detalhe), responsáveis, inspeções (detalhe), visitas (detalhe + mão de obra + medições), ocorrências (lista por inspeção + detalhe), conteúdo de relatórios por tipo, lista de relatórios, /auth/me do auditor, /ia/uso. Descubra os IDs iterando as listas. Não inclua bytes de fotos/documentos/relatórios nem /portal.
2. app/services/snapshot/: coletor que usa httpx.AsyncClient(transport=ASGITransport(app)) com token JWT de um usuário auditor de serviço (crie-o se não existir, e-mail configurável `SNAPSHOT_USUARIO_EMAIL`, senha aleatória; não altere outros usuários). Chave da rota = path+query exatamente como o front chamará (sem host). Cifrador: PBKDF2-HMAC-SHA256 600000 iterações, salt 16 bytes, AES-256-GCM iv 12 bytes, texto gzip+JSON UTF-8 (o front usará DecompressionStream). Use a lib `cryptography` (adicione a requirements.txt se faltar).
3. app/scripts/gerar_snapshot.py com --saida e --somente-se-mudou (compara hash do texto claro, sem o gerado_em, com um .sha256 ao lado e sai com código 3 se nada mudou).
4. tests/test_snapshot.py: cifrar/decifrar ida e volta, senha errada falha, a coleta contra o banco de teste com dados semeados contém rotas esperadas e não contém /portal nem downloads. Gere um vetor de teste fixo e grave no Doc.
pytest (garra_engenharia_test) e ruff verdes. Doc com formato do arquivo, lista de rotas, tamanho típico e vetor de teste. Commit: `feat(backend): snapshot cifrado da leitura da equipe (DEC-57)` com rodapé `Refs DEC-57`.
```

### T82 · Agente de inicialização: túnel, publicação de api.json/snapshot e tarefa agendada
- **Status:** done
- **Origem:** DEC-57
- **Papel:** devops
- **Depende:** T79, T81
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 05_infra/local/garra-local.ps1, 05_infra/local/garra-agente.ps1, 05_infra/local/.env.example, 00_docs/backlog-auto/agente-inicializacao.md
- **Doc:** 00_docs/backlog-auto/agente-inicializacao.md
- **Pronto:** `garra-local.ps1 install` registra a tarefa agendada "Garra Local" (no logon do usuário, sem admin se possível, reinício automático em falha) que roda `garra-agente.ps1`. O agente: `git pull --ff-only` em `main` (só se a árvore estiver limpa), reinstala dependências se requirements.txt mudou, `start`, sobe `cloudflared tunnel --url http://127.0.0.1:8000`, extrai a URL `https://*.trycloudflare.com` do log, publica `api.json` `{url, api_base, online:true, desde, heartbeat}` na branch `snapshot` de `GARRA_PUBLIC_REPO`, gera e publica `snapshot.enc` (T81), e em laço: heartbeat a cada 10 min, snapshot a cada 30 min só se mudou, backup diário. Ao encerrar (stop/desligamento) publica `online:false`. `uninstall` remove a tarefa. Publicação usa um clone raso dedicado fora do repo (`%LOCALAPPDATA%\garra\publico`) e force-push de um commit único na branch órfã, com a credencial git já configurada no PC (Git Credential Manager) ou, se definido, o token `GARRA_PUBLIC_TOKEN` do .env local. Nenhum workflow do Actions dispara em push na branch `snapshot` (confira os filtros de branch de ci.yml, sync-deploy-branches.yml e deploy-pages.yml). Testado de verdade, ou o Doc explica o que faltou.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: devops. Leia DEC-57 em 00_docs/projeto/decisoes.md, o Bloco G do BACKLOG.md, e os Docs de T79 (00_docs/backlog-auto/runtime-local-pc.md) e T81 (00_docs/backlog-auto/snapshot-cifrado.md). cloudflared já está instalado em C:\Program Files (x86)\cloudflared\cloudflared.exe (aceite também do PATH).

Implemente 05_infra/local/garra-agente.ps1 (PowerShell 5.1) e os subcomandos install|uninstall|agente em garra-local.ps1 conforme o campo Pronto desta tarefa. Detalhes:
- Variáveis novas no .env.example: GARRA_PUBLIC_REPO (padrão rafaelroriz-age/garra-engenharia), GARRA_PUBLIC_TOKEN (opcional; fine-grained PAT só com Contents read/write; nunca logar; sem ele usa a credencial git do PC), SNAPSHOT_SENHA, intervalos.
- Publicação: clone/fetch raso em $env:LOCALAPPDATA\garra\publico, checkout --orphan snapshot, escreve api.json e snapshot.enc, commit único e push forçado via URL com token montada em memória (não grave o token no .git/config). Este push é do script do PC, não de um agente; não faça push para o GitHub nesta sessão (o guard bloqueia e o repo público pode não existir ainda): teste a publicação contra um remoto bare local em pasta temporária (parâmetro de remoto alternativo) e documente.
- Atualizações: `git -C <repo> pull --ff-only origin main` só se `git status --porcelain` vazio e branch atual main; senão loga e segue com o código atual.
- Robustez: se o cloudflared cair, reinicia e republica a nova URL; se o backend cair, `start` de novo; tudo logado em 05_infra/local/logs/ com rotação simples.
- Tarefa agendada via Register-ScheduledTask (gatilho AtLogOn do usuário atual, RestartCount/RestartInterval, sem janela visível: powershell -WindowStyle Hidden -ExecutionPolicy Bypass -File ...). Não registre a tarefa nesta sessão; implemente e valide com um modo --dry que imprime o que seria registrado. O dono roda `install` (HT-15).
Rode o que for seguro localmente (túnel cloudflared real por alguns segundos para validar a extração da URL, publicação no remoto bare). Doc com fluxos, variáveis, comandos e saídas. Commit: `feat(infra): agente de inicializacao com tunel e snapshot (DEC-57)` com rodapé `Refs DEC-57`.
```

### T83 · Front: descoberta da API por api.json, modo leitura com snapshot e deploy no repo público
- **Status:** done
- **Origem:** DEC-57
- **Papel:** frontend
- **Depende:** T81
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 03_frontend/lib/api-client.ts, 03_frontend/lib/api-descoberta.ts, 03_frontend/lib/modo-leitura.ts, 03_frontend/lib/modo-leitura.test.ts, 03_frontend/components/modo-leitura-banner.tsx, 03_frontend/components/sw-register.tsx, 03_frontend/public/sw.js, 03_frontend/lib/sw-cache.ts, 03_frontend/lib/sw-cache.test.ts, 03_frontend/app/, 03_frontend/next.config.mjs, .github/workflows/deploy-pages.yml, 00_docs/backlog-auto/front-modo-leitura.md
- **Doc:** 00_docs/backlog-auto/front-modo-leitura.md
- **Pronto:** A URL da API deixa de ser fixa no build: o front lê `api.json` de `NEXT_PUBLIC_API_DISCOVERY_URL` (cache em memória 60 s; em dev cai em `NEXT_PUBLIC_API_URL`). Com `online:false`, heartbeat > 20 min, ou falha de rede/502/503/530 do túnel, entra em modo leitura: pede a senha da equipe (guardada só em sessionStorage), baixa e decifra `snapshot.enc` com WebCrypto (formato e vetor de teste do Doc de T81), responde os GETs de `apiFetch` pelo mapa de rotas e qualquer escrita lança erro claro "Servidor desligado — modo leitura". Faixa fixa "Modo leitura — dados de <data>" e hook `useModoLeitura()` usado para desabilitar ações de gravação nas telas principais. SW registrado com basePath (fecha R-22) e nunca cacheia api.json/snapshot.enc. `deploy-pages.yml` continua publicando no Pages do próprio repositório (basePath `/garra-engenharia`), sem nenhuma referência a onrender.com. Teste unitário (node --test) decifra o vetor de T81. `npm run lint`, `npm run build` e os testes unitários passam.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: frontend (.github/agents/frontend.agent.md). Leia DEC-57 em 00_docs/projeto/decisoes.md, o Bloco G do BACKLOG.md e 00_docs/backlog-auto/snapshot-cifrado.md (formato e vetor de teste do snapshot). Leia 03_frontend/lib/api-client.ts, lib/sw-cache.ts, public/sw.js, components/sw-register.tsx, app/layout.tsx, next.config.mjs e .github/workflows/deploy-pages.yml.

Implemente conforme o campo Pronto desta tarefa:
1. lib/api-descoberta.ts: obtém {url, api_base, online, heartbeat} de NEXT_PUBLIC_API_DISCOVERY_URL (https://raw.githubusercontent.com/rafaelroriz-age/garra-engenharia/snapshot/api.json), com cache-buster e cache em memória de 60 s; fallback NEXT_PUBLIC_API_URL (dev). api-client passa a resolver a base de forma assíncrona antes de cada fetch, sem mudar a assinatura pública de apiFetch/uploadImagem nem das funções exportadas usadas pelas telas (grep os usos). Confira em 00_docs/backlog-auto/storage-local.md (T80) se as URLs de download vêm relativas e ajuste a montagem se preciso.
2. lib/modo-leitura.ts: estado global (store simples + evento) com entrar/sair, decifrar (PBKDF2 600000 + AES-GCM via crypto.subtle; DecompressionStream('gzip')), resolver GET pela chave path+query igual à do T81, e erro tipado para escrita. Senha só em sessionStorage; pedido de senha num diálogo simples com os componentes ui/ já existentes. A cada 60 s tenta a API de novo e sai do modo leitura sozinho quando o PC voltar.
3. components/modo-leitura-banner.tsx no layout; hook useModoLeitura() aplicado para desabilitar botões de criar/editar/excluir/upload/emitir nas telas principais (edificações, contratos, inspeções, visitas, ocorrências, fotos, relatórios). Imagens/downloads em modo leitura mostram placeholder "disponível com o servidor ligado". Não mude o visual além disso.
4. SW: registrar `${basePath}/sw.js` com scope `${basePath}/`, OFFLINE_URL relativo ao scope, nunca interceptar raw.githubusercontent.com; mantenha a paridade sw.js ⇔ sw-cache.ts e o teste de paridade.
5. deploy-pages.yml: manter o deploy atual no Pages do próprio repositório (basePath /garra-engenharia), trocar NEXT_PUBLIC_API_URL do Render por NEXT_PUBLIC_API_DISCOVERY_URL e garantir que não dispara em push na branch `snapshot`.
6. lib/modo-leitura.test.ts com node --test: decifra o vetor de teste de T81 e resolve rota; senha errada falha.
Rode npm run lint, npm run build, os testes unitários existentes e o novo; confirme com grep que out/ não contém onrender.com. Doc com o fluxo, decisões e saídas. Commit: `feat(frontend): descoberta da API e modo leitura com snapshot cifrado (DEC-57)` com rodapé `Refs DEC-57`.
```

### T84 · Script de importação dos dados do Render para o Postgres local
- **Status:** done
- **Origem:** DEC-57
- **Papel:** devops
- **Depende:** T82
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 05_infra/local/importar-render.ps1, 00_docs/backlog-auto/importar-render.md
- **Doc:** 00_docs/backlog-auto/importar-render.md
- **Pronto:** Existe `05_infra/local/importar-render.ps1`, para o **dono** rodar (o guard bloqueia agentes na produção), que lê a External Database URL do Render de um prompt seguro (`Read-Host -AsSecureString`, nunca de arquivo versionado), faz `pg_dump -Fc` com os binários de 05_infra/local/bin para 05_infra/local/backups/render-final-*.dump, faz backup do local, restaura com `pg_restore --clean --if-exists --no-owner` no garra_producao local, roda `alembic upgrade head` e imprime a contagem por tabela dos dois lados lado a lado, terminando com OK/DIVERGENTE. A sessão do agente NÃO executa o script contra o Render; testa o fluxo com um banco de dev como origem e um banco descartável como destino, e registra no Doc.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: devops. Leia DEC-57 em 00_docs/projeto/decisoes.md e 00_docs/backlog-auto/runtime-local-pc.md (T79). Escreva 05_infra/local/importar-render.ps1 (PowerShell 5.1) conforme o campo Pronto desta tarefa, com parâmetros -OrigemUrl (opcional; sem ele pede de forma segura) e -DestinoDb (padrão garra_producao). Nunca conecte ao Render nesta sessão nem escreva hosts ou URLs reais do Render no código ou no Doc (o guard bloqueia). Teste o fluxo com origem = banco de dev garra_engenharia (localhost:5433, só leitura via pg_dump; suba o Postgres de 05_infra se precisar) e destino = um banco descartável garra_import_teste no Postgres local da porta 5434; depois apague só esse banco descartável. Fotos: confirme lendo render.yaml se o Render tinha storage configurado e registre no Doc se há algo a migrar além do banco. Doc com passo a passo para o dono e saídas do teste. Commit: `feat(infra): importacao do banco do Render para o PC (DEC-57)` com rodapé `Refs DEC-57`.
```

### T85 · Documentação do novo deploy e aposentadoria dos artefatos do Render
- **Status:** done
- **Origem:** DEC-57
- **Papel:** devops
- **Depende:** T80, T82, T83, T84
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 05_infra/README.md, 00_docs/configuracao.md, render.yaml, 03_frontend/Dockerfile.render, 04_backend/Dockerfile.render, .github/workflows/sync-deploy-branches.yml, 00_docs/backlog-auto/aposentar-render.md
- **Doc:** 00_docs/backlog-auto/aposentar-render.md
- **Pronto:** `05_infra/README.md` tem a seção "Produção no PC (DEC-57)" com arquitetura, instalação do zero (setup → .env → install), operação diária, restauração de backup em outro PC e o que acontece com o PC desligado; a seção antiga do Render vira nota histórica curta. `00_docs/configuracao.md` lista as variáveis novas. `render.yaml` e os `Dockerfile.render` são removidos; `sync-deploy-branches.yml` deixa de sincronizar `main_front`/`main_back` (desativado com comentário, não apagado). `grep -ri onrender` no repo só encontra notas históricas em 00_docs/. `npm run build` e `pytest` continuam verdes.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: devops. Leia DEC-57 em 00_docs/projeto/decisoes.md e os Docs de T79 a T84 em 00_docs/backlog-auto/ (runtime-local-pc.md, storage-local.md, snapshot-cifrado.md, agente-inicializacao.md, front-modo-leitura.md, importar-render.md). Faça o que o campo Pronto desta tarefa pede, sem alterar código de aplicação. Confira com grep todas as referências a render.yaml, Dockerfile.render, onrender.com e main_front/main_back em .github/, 03_frontend/, 04_backend/ e 05_infra/ e trate cada uma (ajuste ou registre por que fica). Não edite decisoes.md, status.md, riscos.md (fechamento de lote). Commit: `docs(infra): producao no PC e aposentadoria do Render (DEC-57)` com rodapé `Refs DEC-57`.
```

### T86 · Teste ponta a ponta: online pelo túnel e modo leitura com o PC desligado
- **Status:** done
- **Origem:** DEC-57
- **Papel:** frontend
- **Depende:** T80, T83, T82
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 03_frontend/e2e/modo-leitura-dec57.spec.ts, 03_frontend/playwright.modo-leitura.config.ts, 00_docs/backlog-auto/e2e-modo-leitura.md
- **Doc:** 00_docs/backlog-auto/e2e-modo-leitura.md
- **Pronto:** Um spec Playwright, com config próprio que serve o build estático (`out/`, basePath de produção) e um `api.json`/`snapshot.enc` locais (servidor estático de teste, sem depender do GitHub), prova: (1) com api.json online apontando para o backend local, login e criação de uma ocorrência funcionam; (2) com api.json `online:false` e um snapshot gerado por `gerar_snapshot` depois da criação, ao recarregar aparece a faixa de modo leitura, a senha é pedida, a ocorrência criada aparece e os botões de gravação estão desabilitados; (3) uma escrita forçada mostra o erro "Servidor desligado — modo leitura". Saída real registrada no Doc.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: frontend. Leia DEC-57 em 00_docs/projeto/decisoes.md, 00_docs/backlog-auto/front-modo-leitura.md e snapshot-cifrado.md, e os specs/helpers existentes em 03_frontend/e2e/ (reuse login e criação via API). Escreva o spec e o config conforme o campo Pronto desta tarefa, sem alterar os specs nem o playwright.config.ts existentes. Use o backend e o Postgres de dev de 05_infra (banco de teste da Regra de pronto, item 6) e `python -m app.scripts.gerar_snapshot` com uma SNAPSHOT_SENHA de teste. Se algo não subir por ambiente, registre no Doc em vez de inventar. Se achar bug real no modo leitura, corrija o mínimo em 03_frontend/lib/modo-leitura.ts ou api-descoberta.ts e explique no Doc. npm run lint e build verdes. Commit: `test(frontend): e2e do modo leitura com snapshot (DEC-57)` com rodapé `Refs DEC-57`.
```

### T87 · Neon como banco de produção (opção C): runtime local aponta para o Neon com TLS (DEC-58)
- **Status:** done
- **Origem:** DEC-58 (proposta; ajusta DEC-57 P1)
- **Papel:** devops
- **Depende:** T79
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 05_infra/local/garra-local.ps1, 05_infra/local/garra-agente.ps1, 05_infra/local/.env.example, 04_backend/app/core/config.py, 04_backend/tests/, 00_docs/backlog-auto/neon-banco.md
- **Doc:** 00_docs/backlog-auto/neon-banco.md
- **Pronto:** O backend continua rodando no PC do dono (túnel, `api.json`, snapshot, front no Pages: DEC-57 intacto), mas o PostgreSQL passa a ser o **Neon** (projeto do dono, conexão **direta**, sem `-pooler`, por causa do asyncpg). `config.py` já tem `POSTGRES_SSL` (acrescenta `?ssl=require` à `database_url`); esta tarefa adiciona teste unitário cobrindo `POSTGRES_SSL=true/false` e confirma que `alembic/env.py` e `core/migrations.py` usam a mesma URL. `garra-local.ps1` ganha o modo `POSTGRES_MODO=neon` (ou equivalente documentado): `setup`/`start`/`stop` não sobem nem derrubam o Postgres portátil, `status` testa a conexão ao Neon, e o `.env.example` documenta `POSTGRES_HOST/PORT/USER/DB`, `POSTGRES_SSL=true` (a senha só no `.env` local, que está no .gitignore). `start` roda `alembic upgrade head` contra o Neon. O agente (T82) continua igual. O Doc registra o que rodou de verdade e o que dependeu do dono.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: devops. Leia DEC-57 em 00_docs/projeto/decisoes.md, 00_docs/backlog-auto/runtime-local-pc.md (T79), 04_backend/app/core/config.py (campo `postgres_ssl` já existe) e 05_infra/local/garra-local.ps1. Objetivo: o dono quer o Neon (Postgres gerenciado, grátis, escala a zero e não expira) como banco, mantendo backend no PC. Implemente o campo Pronto desta tarefa. Nunca escreva host, usuário ou senha reais do Neon em arquivo versionado, no Doc ou em log: o repositório é público e o guard bloqueia. Para testar sem o Neon real, use o Postgres de dev de 05_infra com POSTGRES_SSL=false e prove com teste unitário que a URL com TLS sai correta; o teste contra o Neon real é do dono (HT). Se faltar a connection string, registre no Doc e pare, sem inventar. Commit: `feat(infra): neon como banco de producao com backend no PC (DEC-58)` com rodapé `Refs DEC-58`.
```

### T88 · Migrar os dados do `garra-db` (Render) para o Neon
- **Status:** done
- **Origem:** DEC-58
- **Papel:** devops
- **Depende:** T84, T87
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 05_infra/local/importar-render.ps1, 00_docs/backlog-auto/migrar-render-neon.md
- **Doc:** 00_docs/backlog-auto/migrar-render-neon.md
- **Pronto:** `importar-render.ps1` (T84) aceita `-DestinoUrl` (prompt seguro, `Read-Host -AsSecureString`, nunca arquivo versionado) para restaurar o dump do `garra-db` do Render **no Neon** em vez do Postgres local, com `pg_restore --clean --if-exists --no-owner`, `alembic upgrade head` e a contagem por tabela dos dois lados terminando em OK/DIVERGENTE. A execução contra o Render e o Neon reais é do **dono** (o guard bloqueia agentes); a sessão do agente testa o fluxo com bancos de dev descartáveis e registra a saída no Doc, incluindo o passo manual alternativo (Import Data Assistant do console do Neon) e a recomendação de só apagar o `garra-db` no Render depois do OK. A tabela `usuarios` e os hashes devem chegar intactos (login do admin funciona contra o Neon).
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: devops. Leia DEC-57, 00_docs/backlog-auto/importar-render.md (T84) e 00_docs/backlog-auto/neon-banco.md (T87). Estenda 05_infra/local/importar-render.ps1 conforme o campo Pronto desta tarefa, sem remover o modo de destino local. Nunca conecte ao Render nem ao Neon reais nesta sessão e nunca escreva hosts, URLs ou senhas reais em arquivo ou Doc. Teste com origem = banco de dev e destino = banco descartável (apague só o descartável). O Doc tem o passo a passo para o dono, com a ordem: dump final do Render, restauração no Neon, conferência, login de teste, e só então desligar o Render. Commit: `feat(infra): importar banco do Render no Neon (DEC-58)` com rodapé `Refs DEC-58`.
```

### T89 · Backup do Neon e documentação do banco gerenciado (DEC-58)
- **Status:** done
- **Origem:** DEC-58
- **Papel:** devops
- **Depende:** T87, T88
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 05_infra/local/garra-local.ps1, 05_infra/README.md, 00_docs/configuracao.md, 00_docs/backlog-auto/neon-backup.md
- **Doc:** 00_docs/backlog-auto/neon-backup.md
- **Pronto:** O subcomando `backup` e a rotina diária do agente fazem `pg_dump -Fc` contra o Neon (com `PGSSLMODE=require`) para `05_infra/local/backups/`, com retenção de 14, porque o plano gratuito do Neon não substitui backup próprio. `05_infra/README.md` ganha a seção "Banco no Neon (DEC-58)" (criação do projeto, conexão direta × pooled, `POSTGRES_SSL`, cold start de ~1-2 s após 5 min ocioso, restauração em outro banco) e `00_docs/configuracao.md` lista `POSTGRES_SSL` e `POSTGRES_MODO`. Registra em nota que DEC-57 P1 (Postgres portátil) passa a ser opcional/fallback. `pytest` continua verde.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: devops. Leia DEC-57, os Docs de T79, T82, T87 e T88. Faça o que o campo Pronto desta tarefa pede. Não edite decisoes.md, status.md, riscos.md (fechamento de lote: a DEC-58 será registrada lá pelo dono). Nunca escreva credenciais reais. Commit: `docs(infra): backup e documentacao do banco no Neon (DEC-58)` com rodapé `Refs DEC-58`.
```

### T93 · Exercitar backup e restauração contra o Neon real antes de desligar o garra-db (R-24)
- **Status:** done
- **Origem:** R-24
- **Papel:** Engenheiro DevOps
- **Depende:** T89
- **Ambiente:** humano
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/neon-backup-teste-real.md
- **Doc:** 00_docs/backlog-auto/neon-backup-teste-real.md
- **Pronto:** O Doc registra, com data e saída (sem segredos): `garra-local.ps1 backup` gerou um dump `pg_dump -Fc` do Neon com tamanho > 0 e retenção de 14 aplicada; o restore desse dump em banco descartável (não o de produção) terminou sem erro e a contagem de linhas de `usuarios`, `contratos`, `edificacoes`, `inspecoes`, `ocorrencias` e `fotos` confere com o Neon; a pasta de dumps foi avaliada quanto ao OneDrive (dados pessoais) com a decisão registrada como proposta. Nenhuma string de conexão, senha ou token aparece no Doc ou em commit.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Esta tarefa exige credencial do Neon e acesso à máquina do dono: só a pessoa dona do projeto (ou sessão com a string de conexão no ambiente local, nunca no repositório) pode executá-la; um agente sem essa credencial deve apenas registrar no Doc que não rodou e encerrar. Contexto: R-24 em 00_docs/projeto/riscos.md e DEC-58: o backup diário do Neon (T89, 00_docs/backlog-auto/neon-backup.md) nunca foi exercitado contra o Neon real, e os dumps ficam numa pasta do OneDrive com dados pessoais. Leia 00_docs/backlog-auto/neon-backup.md, a seção «Banco no Neon» de 05_infra/README.md e 05_infra/backup/ (backup-db.sh, restore-db.sh). Passos: (1) rode `garra-local.ps1 backup` (veja o caminho do script no README de infra) e confirme o arquivo gerado e o tamanho; (2) crie um banco descartável (PostgreSQL local de 05_infra ou branch do Neon) e restaure o dump com restore-db.sh, jamais sobre o banco de produção; (3) compare contagens de linhas nas tabelas citadas no critério de pronto entre Neon e o banco restaurado; (4) verifique se a pasta de dumps está sob o OneDrive e proponha (no Doc, como proposta, sem editar decisoes.md) cifrar o dump ou movê-lo para fora do OneDrive; (5) apague o banco descartável. Escreva o resultado no Doc novo 00_docs/backlog-auto/neon-backup-teste-real.md, sem imprimir segredos. Não edite os documentos de gestão compartilhados. Commit só do Doc: `docs(infra): teste real de backup e restore do Neon (R-24)` com rodapé `Refs R-24`. Não faça push.
```

---

## Bloco H — Acabamento das consequências abertas das decisões propostas (DEC-50/51/52/56)

### T94 · Legenda IA: expurgo de `resposta` expirada em `chamadas_ia` (script com dry-run)
- **Status:** done
- **Origem:** DEC-52
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/scripts/limpar_chamadas_ia.py, 04_backend/tests/test_limpar_chamadas_ia.py, 00_docs/backlog-auto/ia-retencao-chamadas.md
- **Doc:** 00_docs/backlog-auto/ia-retencao-chamadas.md
- **Pronto:** Existe `python -m app.scripts.limpar_chamadas_ia` com `--dry-run` por padrão e `--aplicar` para executar. O script anula a coluna `resposta` das linhas de `chamadas_ia` mais antigas que `LEGENDA_IA_CACHE_TTL_H` e preserva tokens, custo, latência e origem. Os testes novos passam no banco `garra_engenharia_test`, `ruff check .` está limpo e o Doc registra o resultado.
- **Prompt:**
```text
Tarefa (origem DEC-52, consequência «a coluna `resposta` guarda a legenda saneada sem política de retenção»). Siga a "Regra de pronto" do BACKLOG.md, inclusive o `git merge --ff-only main` inicial e o uso do banco `garra_engenharia_test`. Papel: backend (.github/agents/backend.agent.md).

Contexto: a T68 criou a tabela `chamadas_ia` (migration `b8d4f2a6c1e7`) e o cache local da legenda IA, com TTL de `LEGENDA_IA_CACHE_TTL_H` (padrão 720 h; `0` desliga o cache). Leia a seção DEC-52 em 00_docs/projeto/decisoes.md, o doc 00_docs/backlog-auto/ia-telemetria-cache.md e o modelo/serviço de telemetria em 04_backend/app (procure por `chamadas_ia` e `LEGENDA_IA_CACHE_TTL_H`). Hoje a coluna `resposta` fica guardada para sempre. Isso é dado derivado de fotos de clientes.

Faça: crie 04_backend/app/scripts/limpar_chamadas_ia.py, seguindo o estilo dos outros scripts de `app/scripts/` (argparse, `python -m app.scripts.limpar_chamadas_ia`). Por padrão é dry-run: conta e imprime quantas linhas teriam `resposta` anulada, sem escrever. Com `--aplicar` executa um UPDATE que põe `resposta = NULL` nas linhas com `resposta IS NOT NULL` e `criado_em` anterior a agora menos o TTL (aceite `--ttl-horas` para sobrescrever). NUNCA apague linhas nem altere tokens, custo, latência ou origem. Se o TTL for 0, o script deve usar o padrão de 720 h ou exigir `--ttl-horas`, e documentar a escolha. Garanta que o cache local não devolva `resposta` nula como acerto, ou registre no Doc o comportamento verificado (cache vazio é miss). Crie 04_backend/tests/test_limpar_chamadas_ia.py: dry-run não altera nada, `--aplicar` anula só as vencidas, linhas recentes ficam intactas, idempotência e preservação das demais colunas. Variável de ambiente nova: nenhuma prevista; se criar, ponha no .env.example. Rode `pytest` dos testes novos mais `tests/test_ia_*` relacionados e `ruff check .` em 04_backend. Se o PostgreSQL de 05_infra (localhost:5433) não estiver no ar, diga isso no Doc em vez de inventar resultado. Registre no Doc 00_docs/backlog-auto/ia-retencao-chamadas.md: o que foi feito, comandos, saída dos testes e uma proposta (não decisão) de agendamento semanal. Não edite 00_docs/projeto/*.md. Commit: `feat(backend): script de expurgo de resposta expirada em chamadas_ia (DEC-52)` com rodapé `Refs DEC-52`. Nunca faça push.
```

### T95 · Rota `PUT /responsaveis/{id}` usando o `ResponsavelUpdate` já existente
- **Status:** done
- **Origem:** DEC-50
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/api/v1/responsaveis.py, 04_backend/tests/test_responsaveis_update.py, 00_docs/backlog-auto/responsaveis-update.md
- **Doc:** 00_docs/backlog-auto/responsaveis-update.md
- **Pronto:** `PUT /api/v1/responsaveis/{id}` existe, aceita atualização parcial via `ResponsavelUpdate` e é restrito ao auditor (403 para auxiliar e cliente). Responde 404 para id inexistente e 422 para dados inválidos. Os testes novos passam no banco de testes, `ruff check .` está limpo e o Doc registra o resultado.
- **Prompt:**
```text
Tarefa (origem DEC-50, consequência «`ResponsavelUpdate` existe sem rota»). Siga a "Regra de pronto" do BACKLOG.md, inclusive o `git merge --ff-only main` inicial e o banco `garra_engenharia_test`. Papel: backend (.github/agents/backend.agent.md).

Contexto: o schema `ResponsavelUpdate` foi criado pela T57 em 04_backend/app/schemas/ mas nenhum endpoint o usa; hoje só existem `POST` e `GET /responsaveis` (DEC-23). Leia a seção DEC-50 de 00_docs/projeto/decisoes.md e 00_docs/backlog-auto/v1-fundacao-dados.md. Leia também 04_backend/app/api/v1/responsaveis.py, o modelo `Responsavel`, `app/api/deps.py` (`require_auditor`/`require_equipe`, BL-42) e como os outros routers (ex.: edificacoes.py) fazem `PUT` parcial (`model_dump(exclude_unset=True)`).

Faça: adicione `PUT /api/v1/responsaveis/{responsavel_id}` em responsaveis.py. Só o auditor pode (use a dependência já existente). Atualização parcial: campo omitido não muda. Campos sem validação de unicidade/formatos já existentes no `POST` devem seguir as mesmas regras do `POST` (reaproveite validações; se houver unicidade de e-mail/CPF, responda 409). Não permita alterar `usuario_id` por esta rota se isso abrir escalada de privilégio: confira como o vínculo do Portal do Cliente (`Responsavel.usuario_id`, DEC-18) é feito e, se `ResponsavelUpdate` o expõe, bloqueie-o ou justifique no Doc. Não altere os schemas fora do estritamente necessário. Escreva 04_backend/tests/test_responsaveis_update.py: auditor atualiza (200 e persiste), parcial preserva campos, id inexistente 404, auxiliar e cliente 403, sem token 401, payload inválido 422, e conflito se aplicável. Rode esses testes, os testes de responsáveis/RBAC já existentes (`pytest tests -k "responsave or rbac"`) e `ruff check .` em 04_backend. Se o PostgreSQL (localhost:5433) estiver fora do ar, registre que não rodou. Registre tudo no Doc 00_docs/backlog-auto/responsaveis-update.md (contrato da rota, decisões tomadas como proposta, saída dos testes). Não edite 00_docs/projeto/*.md. Commit: `feat(backend): PUT /responsaveis/{id} (DEC-50)` com rodapé `Refs DEC-50`. Nunca faça push.
```

### T96 · Service Worker: logout em uma aba limpa o cache de dados nas outras abas
- **Status:** done
- **Origem:** DEC-56
- **Papel:** frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/lib/sw-cache.ts, 03_frontend/lib/auth-token.ts, 03_frontend/public/sw.js, 03_frontend/lib/tests/, 00_docs/backlog-auto/pwa-logout-multiaba.md
- **Doc:** 00_docs/backlog-auto/pwa-logout-multiaba.md
- **Pronto:** Fazer logout (`clearAuthToken`) em uma aba apaga o cache de dados do Service Worker também quando outra aba está aberta, via evento `storage` ou BroadcastChannel, sem quebrar o caso de uma aba só. Há teste unitário de lógica pura com `node --test`. `npm run lint` e `npm run build` passam e o Doc registra o resultado.
- **Prompt:**
```text
Tarefa (origem DEC-56, consequência «Logout em outra aba não limpa o cache da aba atual (TTL limita a exposição)»). Siga a "Regra de pronto" do BACKLOG.md, inclusive o `git merge --ff-only main` inicial. Papel: frontend (.github/agents/frontend.agent.md). Comandos npm a partir de 03_frontend/.

Contexto: a T77 (DEC-56) criou o Service Worker de cache só de leitura: 03_frontend/public/sw.js e 03_frontend/lib/sw-cache.ts. Leia a seção DEC-56 de 00_docs/projeto/decisoes.md e 00_docs/backlog-auto/pwa-service-worker.md. O logout (`clearAuthToken`, procure por essa função em 03_frontend/lib/) já manda apagar o cache de dados, mas só na aba que fez o logout. O token fica em `localStorage`, então o evento `storage` dispara nas outras abas do mesmo origin quando a chave do token é removida. O app é export estático com `basePath` (DEC-55): qualquer caminho deve respeitar `NEXT_PUBLIC_BASE_PATH`. Isso pode não ser o caso do canal de mensagens, mas confira.

Faça: faça as outras abas apagarem o cache de dados ao detectar o logout (remoção/limpeza da chave do token, ou mensagem em BroadcastChannel), reaproveitando a função que já limpa o cache; não duplique a lógica nem mude a allowlist, TTLs ou o que é cacheado. Cuide de: ouvinte registrado uma só vez (sem vazamento em re-render do React/Next), cleanup do listener, e nenhum erro quando `localStorage`/`BroadcastChannel`/Service Worker não existem (SSR do build, navegador sem suporte). A lógica de decisão («este evento representa logout?») deve ficar em função pura exportada para ser testada por `node --test`, no padrão dos testes unitários que a T77 criou (descubra onde estão e siga a mesma convenção). Não toque em `e2e/` nem em `next.config.mjs`. Escreva os testes unitários (evento do token removido → limpa; outra chave → ignora; valor trocado por outro token → não limpa; ambiente sem API → sem erro). Rode os testes unitários existentes mais os novos, `npm run lint` e `npm run build`. Playwright é opcional; se não rodar, diga. Registre no Doc 00_docs/backlog-auto/pwa-logout-multiaba.md o mecanismo escolhido, a limitação restante (ex.: aba fechada, navegador sem suporte) e a saída dos comandos. Não edite 00_docs/projeto/*.md. Commit: `feat(frontend): logout limpa o cache do Service Worker em todas as abas (DEC-56)` com rodapé `Refs DEC-56`. Nunca faça push.
```

### T97 · Edificação com `cidade` e `uf` próprios e uso na cidade da emissão dos relatórios
- **Status:** done
- **Origem:** DEC-50
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/models/edificacao.py, 04_backend/app/schemas/edificacao.py, 04_backend/alembic/versions/, 04_backend/app/services/report_generator/contexto_comum.py, 04_backend/tests/test_edificacao_cidade_uf.py, 00_docs/backlog-auto/edificacao-cidade-uf.md
- **Doc:** 00_docs/backlog-auto/edificacao-cidade-uf.md
- **Pronto:** `Edificacao` tem `cidade` e `uf` opcionais, com migration de `upgrade()` e `downgrade()` testados e um único head do Alembic. Os schemas de criação, atualização e leitura aceitam os campos (`uf` validado com 2 letras maiúsculas). O contexto comum dos relatórios usa `cidade/uf` quando existirem e, caso contrário, mantém o fallback atual (cidade extraída do endereço). Testes novos passam, os testes de emissão não regridem, `ruff check .` está limpo e o Doc registra o resultado.
- **Prompt:**
```text
Tarefa (origem DEC-50, P5: «A cidade da emissão sai do endereço (`Cidade-UF`) até existir `cidade`/`uf` em `Edificacao`»). Siga a "Regra de pronto" do BACKLOG.md, inclusive o `git merge --ff-only main` inicial e o banco `garra_engenharia_test` (rode `alembic upgrade head` nele). Papel: backend (.github/agents/backend.agent.md). Comandos Python/alembic a partir de 04_backend/.

Contexto: leia a seção DEC-50 em 00_docs/projeto/decisoes.md e 00_docs/backlog-auto/v1-emissao-generica.md. Hoje a cidade da emissão dos relatórios é extraída do campo livre `endereco` da `Edificacao` (formato esperado `Cidade-UF`) no montador compartilhado 04_backend/app/services/report_generator/contexto_comum.py (procure pela função que deriva a cidade). Os montadores `rfo_contexto.py`, `ltip_contexto.py`, `rfip_contexto.py` e os de vistorias usam esse comum. Não crie nenhum campo obrigatório: dados antigos continuam válidos.

Faça: (1) adicione `cidade` (String, nullable, até 120) e `uf` (String(2), nullable) ao modelo `Edificacao` e aos schemas Create/Update/Read em 04_backend/app/schemas/edificacao.py; `uf` é normalizada para maiúsculas e validada (2 letras); string vazia vira `None`. (2) Crie migration Alembic nova (com `downgrade()`) cujo `down_revision` seja o único head atual: rode `alembic heads` ANTES. Se houver mais de um head (R-17), NÃO faça merge sem registrar: descreva a situação no Doc e use um `alembic merge` apenas se for necessário para os testes, dizendo isso claramente. A migration não reescreve dados nem faz backfill automático. Valide upgrade, downgrade e novo upgrade no banco de testes, e `alembic check`. (3) No `contexto_comum.py`, use `cidade` e `uf` quando preenchidas (formato de saída idêntico ao de hoje, ex. `Cidade-UF` ou o que o template já espera: confira nos testes existentes) e mantenha o fallback pelo endereço quando ausentes. Não mude os templates nem o `layout.json`. (4) Não altere o frontend; registre no Doc que o formulário de edificação (03_frontend/app/edificacoes/) ainda precisa expor os campos, como pendência para uma próxima tarefa. (5) Testes em 04_backend/tests/test_edificacao_cidade_uf.py: criação/atualização/leitura com e sem os campos, `uf` inválida → 422, normalização, e o contexto comum com cidade/uf preenchidas, só uma delas, e ausentes (fallback). Rode esses testes, os de edificações e `pytest tests -k "contexto or emissao or relatorio"` e `ruff check .`. Registre tudo que não rodar por falta de PostgreSQL ou WeasyPrint em vez de inventar resultado. Documente no Doc 00_docs/backlog-auto/edificacao-cidade-uf.md: o que mudou, a revisão do migration, o fallback e a saída dos testes. Não edite 00_docs/projeto/*.md. Commit: `feat(backend): cidade e uf em Edificacao usadas na emissao (DEC-50)` com rodapé `Refs DEC-50`. Nunca faça push.
```

### T98 · Frontend: enviar e exibir cidade e UF na Edificação
- **Status:** done
- **Origem:** T97
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/app/edificacoes/, 00_docs/backlog-auto/edificacao-cidade-uf-frontend.md
- **Doc:** 00_docs/backlog-auto/edificacao-cidade-uf-frontend.md
- **Pronto:** O formulário de edificação (criar e editar) tem os campos Cidade (texto, máx. 120) e UF (2 letras, convertida para maiúsculas) e os envia no payload; a página de detalhe e a lista exibem cidade/UF quando preenchidos; `npm run lint` e `npm run build` em 03_frontend passam; o Doc registra os comandos e a saída.
- **Prompt:**
```text
Contexto: a T97 (migration `d3e7a1c5f9b2`) adicionou `cidade` (str|None, máx. 120) e `uf` (str|None, 2 letras A-Z, normalizada para maiúsculas, 422 se inválida) a Edificação no backend (`04_backend/app/schemas/edificacao.py`, DEC-50 P5). O frontend ainda não envia nem mostra esses campos. Tarefa: em 03_frontend/app/edificacoes/ (`edificacao-form.tsx`, `page.tsx` e `detalhe/page.tsx`) adicione os campos Cidade e UF ao formulário de criação/edição, inclua-os no payload (envie `null` quando vazios), mostre-os na lista e no detalhe quando existirem, e ajuste os tipos TypeScript da edificação. Trate o erro 422 de UF com mensagem clara em português. Use apenas os componentes e o estilo já existentes. Não mexa no backend nem em outros diretórios além do listado em `toca`. Rode `npm run lint` e `npm run build` a partir de 03_frontend/. Registre em 00_docs/backlog-auto/edificacao-cidade-uf-frontend.md o que mudou (arquivo:linha), os comandos e a saída e o que não foi testado. Siga a 'Regra de pronto' do BACKLOG.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(frontend): campos cidade e UF na edificação (DEC-50)` com rodapé `Refs DEC-50`. Não faça push.
```

### T99 · Backend: alertar na geração do relatório quando há fotos com legenda IA em rascunho
- **Status:** done
- **Origem:** T36
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/relatorio_service.py, 04_backend/app/schemas/relatorio.py, 04_backend/tests/test_relatorio_alerta_ia_rascunho.py, 00_docs/backlog-auto/relatorio-alerta-ia-rascunho.md
- **Doc:** 00_docs/backlog-auto/relatorio-alerta-ia-rascunho.md
- **Pronto:** A resposta da emissão/geração do relatório traz um campo de alerta (lista de ids ou contagem de fotos com legenda IA ainda em rascunho) calculado por `sinalizar_fotos_ia_em_rascunho`; a geração NÃO é bloqueada; testes novos cobrem com e sem rascunhos e passam; `ruff check .` passa; o Doc registra a saída do pytest ou que o PostgreSQL não estava no ar.
- **Prompt:**
```text
Contexto: `sinalizar_fotos_ia_em_rascunho(fotos)` existe em 04_backend/app/services/report_generator/legenda_foto.py (devolve os índices das fotos com legenda IA em rascunho) e é testada em tests/test_legenda_relatorio.py, mas não é usada em nenhum fluxo de geração (pendência da T36/BL-38; DEC-37 DP-9 é proposta: só legenda aprovada entra no relatório). Tarefa: localize onde o relatório é gerado/emitido (comece por 04_backend/app/services/relatorio_service.py e pelo endpoint correspondente em app/api/v1/), chame a função sobre as fotos usadas e devolva no schema de resposta (04_backend/app/schemas/relatorio.py) um campo opcional e retrocompatível, por exemplo `fotos_ia_em_rascunho: list[int]` (use ids de foto se os índices não forem estáveis; documente a escolha). A geração continua normalmente: é alerta, não bloqueio. Não altere os pipelines (rfo/ltip/rfip/vistorias) nem legenda_foto.py, salvo se estritamente necessário, e nesse caso justifique no Doc. Crie tests/test_relatorio_alerta_ia_rascunho.py com ao menos: sem rascunhos (lista vazia), com rascunhos e com legenda aprovada ignorada. Rode a partir de 04_backend/: `pytest tests/test_relatorio_alerta_ia_rascunho.py tests/test_legenda_relatorio.py` e `ruff check .`. O PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) é necessário; se não estiver no ar, registre que não rodou, sem inventar resultado. Registre em 00_docs/backlog-auto/relatorio-alerta-ia-rascunho.md o formato do campo, arquivo:linha, comandos e saída. Siga a 'Regra de pronto' do BACKLOG.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): alerta de fotos com legenda IA em rascunho na geração do relatório (BL-38)` com `Refs BL-38`. Não faça push.
```

### T100 · Frontend: mostrar na tela de relatório o aviso de fotos com legenda IA em rascunho
- **Status:** done
- **Origem:** T36
- **Papel:** Engenheiro Frontend
- **Depende:** T99
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/app/inspecoes/relatorio/page.tsx, 00_docs/backlog-auto/relatorio-alerta-ia-rascunho-frontend.md
- **Doc:** 00_docs/backlog-auto/relatorio-alerta-ia-rascunho-frontend.md
- **Pronto:** A tela de relatório exibe aviso não bloqueante, com a contagem, quando a resposta da geração traz fotos com legenda IA em rascunho, e nada quando o campo vem vazio ou ausente; `npm run lint` e `npm run build` passam; o Doc registra os comandos e a saída.
- **Prompt:**
```text
Contexto: a tarefa B (Doc 00_docs/backlog-auto/relatorio-alerta-ia-rascunho.md) acrescentou ao schema de resposta da geração/emissão do relatório um campo de alerta com as fotos cuja legenda IA ainda está em rascunho (leia o Doc para o nome e o formato exatos e confira em 04_backend/app/schemas/relatorio.py). Tarefa: em 03_frontend/app/inspecoes/relatorio/page.tsx, trate esse campo após gerar/emitir: se houver itens, mostre um aviso visível e não bloqueante (ex.: «N foto(s) com legenda IA ainda em rascunho; só legendas aprovadas aparecem no relatório»), com o estilo de alertas já usado no app; se vier vazio ou ausente, não mostre nada. Atualize o tipo TypeScript da resposta. Não altere o backend. Rode `npm run lint` e `npm run build` a partir de 03_frontend/. Registre em 00_docs/backlog-auto/relatorio-alerta-ia-rascunho-frontend.md o que mudou (arquivo:linha), os comandos, a saída e o que não foi testado em navegador. Siga a 'Regra de pronto' do BACKLOG.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(frontend): aviso de legendas IA em rascunho na tela de relatório (BL-38)` com `Refs BL-38`. Não faça push.
```

### T103 · POST /responsaveis com usuario_id já vinculado deve devolver 409 em vez de 500
- **Status:** done
- **Origem:** DEC-59
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/api/v1/responsaveis.py, 04_backend/tests/test_responsaveis.py, 00_docs/backlog-auto/responsaveis-409-usuario.md
- **Doc:** 00_docs/backlog-auto/responsaveis-409-usuario.md
- **Pronto:** pytest tests/test_responsaveis.py tests/test_responsaveis_update.py verde (PostgreSQL de 05_infra em localhost:5433 no ar), com teste novo que cria dois responsáveis com o mesmo usuario_id e espera 409 no segundo POST; usuario_id inexistente no POST devolve 422, como no PUT; ruff check . limpo; Doc registra o resultado e o que foi decidido.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório) e as regras do projeto: monorepo (docs em 00_docs/, backend em 04_backend/), comandos Python a partir de 04_backend/, commits Conventional Commits com escopo e rodapé 'Refs DEC-59', sem push, sem tocar nas branches main_back/main_front/staging_back/staging_front, e sem editar backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md e riscos.md. Papel: Engenheiro Backend (siga .github/agents/backend.agent.md se existir).

Contexto: DEC-59 (00_docs/projeto/decisoes.md, ~linha 785) registra como lacuna conhecida que `POST /responsaveis` com `usuario_id` já vinculado a outro Responsável resulta em erro 500 (violação de unicidade no banco). O `PUT /responsaveis/{id}` já trata o caso: 422 se o usuário não existe e 409 se já está vinculado. Veja a implementação em 04_backend/app/api/v1/responsaveis.py (funções `criar_responsavel`, linha ~52, e `atualizar_responsavel`, linha ~66), e os testes existentes em 04_backend/tests/test_responsaveis.py e test_responsaveis_update.py.

Tarefa: faça o POST se comportar como o PUT nesse ponto, reutilizando a mesma verificação/helper em vez de duplicar código (422 para usuario_id inexistente; 409 para usuario_id já vinculado, com mensagem em Problem Details no mesmo formato do PUT). Não mude o contrato nos demais casos. Adicione testes em tests/test_responsaveis.py cobrindo 409 e 422 no POST. Rode `pytest` e `ruff check .` em 04_backend com o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433); se ele não estiver no ar, registre que não rodou em vez de inventar resultado. Registre o resultado, os comandos rodados e qualquer decisão proposta em 00_docs/backlog-auto/responsaveis-409-usuario.md.
```

### T104 · PUT /edificacoes/{id} não pode zerar cidade/uf quando o corpo não os envia
- **Status:** done
- **Origem:** DEC-59
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/repositories/edificacao_repository.py, 04_backend/app/services/edificacao_service.py, 04_backend/app/schemas/edificacao.py, 04_backend/tests/test_edificacao_cidade_uf.py, 00_docs/backlog-auto/edificacao-put-preserva-cidade-uf.md
- **Doc:** 00_docs/backlog-auto/edificacao-put-preserva-cidade-uf.md
- **Pronto:** pytest tests/test_edificacoes.py tests/test_edificacao_cidade_uf.py verde (PostgreSQL localhost:5433 no ar), com teste novo: PUT sem cidade/uf em edificação que já os tem mantém os valores; PUT com cidade/uf os altera; ruff check . limpo; Doc registra o comportamento escolhido.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz) e as regras do projeto: comandos Python a partir de 04_backend/, commits Conventional Commits com escopo e rodapé 'Refs DEC-59', sem push, sem tocar nas branches main_back/main_front/staging_back/staging_front, sem editar os documentos de gestão compartilhados (backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md, riscos.md). Papel: Engenheiro Backend.

Contexto: DEC-59 (00_docs/projeto/decisoes.md, ~linha 785) registra que `PUT /edificacoes/{id}` sem os campos `cidade`/`uf` zera os dois (campos adicionados por T96 em Edificacao; ver 00_docs/backlog-auto/edificacao-cidade-uf.md). Arquivos: 04_backend/app/schemas/edificacao.py (EdificacaoUpdate), app/repositories/edificacao_repository.py (`update`, linha ~62), app/services/edificacao_service.py (`atualizar`, linha ~51), testes em tests/test_edificacao_cidade_uf.py e tests/test_edificacoes.py.

Tarefa: faça a atualização distinguir 'campo ausente' de 'campo enviado como null/vazio' (por exemplo `model_dump(exclude_unset=True)` no update), de modo que cidade/uf ausentes no corpo sejam preservados e enviados explicitamente (inclusive null) sejam gravados. Não altere o comportamento dos demais campos além do estritamente necessário e confirme com os testes existentes que nada regride (se algum teste existente dependia de campos ausentes virarem null, ajuste-o e explique no Doc). Adicione testes novos. Rode `pytest` e `ruff check .` em 04_backend com o PostgreSQL de 05_infra (localhost:5433); se não estiver no ar, registre que não rodou. Registre o resultado e decisões propostas em 00_docs/backlog-auto/edificacao-put-preserva-cidade-uf.md.
```

### T105 · Telemetria da IA: gravar SQL NULL (não JSON null) em chamadas_ia.resposta
- **Status:** done
- **Origem:** DEC-59
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/legenda_ia/telemetria.py, 04_backend/tests/test_limpar_chamadas_ia.py, 00_docs/backlog-auto/ia-resposta-sql-null.md
- **Doc:** 00_docs/backlog-auto/ia-resposta-sql-null.md
- **Pronto:** pytest tests/test_limpar_chamadas_ia.py e os testes de legenda_ia/telemetria (pytest -k 'legenda or telemetria or chamadas') verdes com PostgreSQL localhost:5433; teste novo comprova que registrar() sem resposta grava SQL NULL (IS NULL) e que o cache continua sem tratar resposta nula como acerto; ruff check . limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz) e as regras do projeto: comandos Python a partir de 04_backend/, commits Conventional Commits com escopo e rodapé 'Refs DEC-59', sem push, sem tocar nas branches main_back/main_front/staging_back/staging_front, sem editar os documentos de gestão compartilhados. Papel: Engenheiro Backend.

Contexto: DEC-59 P1 (00_docs/projeto/decisoes.md, ~linha 785) sugere que `registrar()` em 04_backend/app/services/legenda_ia/telemetria.py (linha ~120) grave SQL NULL em `chamadas_ia.resposta` quando não há resposta, em vez de JSON `null` (o campo é JSON/JSONB; sem `none_as_null`/`null()` o SQLAlchemy grava JSON null). A limpeza de retenção (`python -m app.scripts.limpar_chamadas_ia`) anula a coluna em SQL NULL, e o cache nunca deve tratar resposta nula (SQL NULL ou JSON null) como acerto. Veja 00_docs/backlog-auto/ia-retencao-chamadas.md e os testes em 04_backend/tests/test_limpar_chamadas_ia.py.

Tarefa: faça `registrar()` gravar SQL NULL de forma consistente com o script de limpeza (ex.: `sqlalchemy.null()` ou `none_as_null=True` no tipo, sem exigir migration; se exigir, a migration precisa de downgrade()). Mantenha a proteção do cache contra resposta nula e adicione teste(s) que verifiquem `resposta IS NULL` no banco e que registros antigos com JSON null continuam sendo ignorados pelo cache. Rode `pytest` (ao menos os testes da legenda IA e da telemetria) e `ruff check .` em 04_backend com o PostgreSQL de 05_infra (localhost:5433); se não estiver no ar, registre que não rodou. Registre resultado e decisões propostas em 00_docs/backlog-auto/ia-resposta-sql-null.md.
```

### T106 · nginx: location própria para o upload de documentos de edificação (limite de corpo)
- **Status:** done
- **Origem:** R-25
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 05_infra/nginx/nginx.conf, 00_docs/backlog-auto/nginx-upload-documentos.md
- **Doc:** 00_docs/backlog-auto/nginx-upload-documentos.md
- **Pronto:** nginx.conf tem location própria (client_max_body_size ~30m, acima dos 25 MiB do backend) para o POST de documento de edificação, sem afetar o teto de 1m das demais rotas nem o de 40m do upload de fotos; `nginx -t` executado com a config (via container nginx) e saída registrada no Doc, ou registro explícito de que o Docker não estava disponível; Doc lista a rota exata e o limite escolhido.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz) e as regras do projeto: não crie pastas na raiz, commits Conventional Commits com escopo e rodapé 'Refs R-25', sem push, sem tocar nas branches main_back/main_front/staging_back/staging_front, sem editar os documentos de gestão compartilhados (riscos.md, decisoes.md, status.md, backlog-tarefas.md, backlog-kanban.md). Papel: Engenheiro DevOps (siga .github/agents/ correspondente se existir). Antes de tudo rode `git merge --ff-only main` no worktree.

Contexto: o risco R-25 (00_docs/projeto/riscos.md) registra que a T102 passou o `client_max_body_size` padrão do nginx a `1m` em 05_infra/nginx/nginx.conf (linha ~33) e liberou `40m` só para `location ~ ^/api/v1/fotos/upload(-clipboard)?$` (linha ~95). O POST de documento de edificação aceita até 25 MiB (04_backend/app/api/v1/edificacoes.py, constante perto da linha 35) e, atrás desse nginx, recebe 413. A stack VPS (05_infra/docker-compose.prod.yml) é caminho alternativo; a produção oficial é o PC (DEC-57), sem nginx, então a mudança é de baixo risco e só vale para o fallback.

Tarefa: (1) Leia edificacoes.py e descubra o caminho exato (método e rota) do upload de documento e o limite real em bytes; não suponha. (2) Em 05_infra/nginx/nginx.conf adicione uma `location` com regex específica para essa rota, com `client_max_body_size` ligeiramente acima do limite do backend (ex.: 30m), copiando as diretivas de proxy (proxy_pass, headers, timeouts) da location `/api/` ou da de upload de fotos — não duplique de forma divergente e mantenha a ordem para que a regex vença a `/api/` prefixada. Não aumente o padrão global de 1m. (3) Valide a sintaxe com `docker run --rm -v <caminho absoluto de 05_infra/nginx/nginx.conf>:/etc/nginx/nginx.conf:ro nginx:1.27-alpine nginx -t` (o Docker fica em C:/Program Files/Docker/Docker/resources/bin; se o nginx.conf referenciar certificados/upstream inexistentes no teste, monte stubs temporários FORA do repositório, no scratchpad, ou registre a limitação). Se o Docker não estiver no ar, registre que `nginx -t` não rodou. (4) Registre no Doc: rota, limite, diff resumido, saída do `nginx -t`. Proponha no Doc (não em riscos.md) o fechamento do R-25. Nenhum teste Python é necessário; não toque em 04_backend.
```

### T109 · Portal do Cliente: sinalizar a versão vigente de cada relatório na listagem (fecha o xfail da T51)
- **Status:** done
- **Origem:** T51
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/portal_service.py, 04_backend/app/schemas/portal.py, 04_backend/tests/test_portal_versoes_relatorio.py, 00_docs/backlog-auto/portal-versao-vigente.md
- **Doc:** 00_docs/backlog-auto/portal-versao-vigente.md
- **Pronto:** GET /api/v1/portal/relatorios devolve, em cada item, um booleano `vigente` verdadeiro só para a maior `versao` de cada par (inspecao_id, tipo); o teste `test_listagem_sinaliza_qual_versao_e_a_vigente` perde o `xfail` e passa; demais testes de test_portal_versoes_relatorio.py e test_portal_cliente.py continuam verdes; sem migration (campo calculado); pytest -k portal e ruff check . verdes com PostgreSQL localhost:5433.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz) e as regras do projeto: comandos Python a partir de 04_backend/ no venv 04_backend/.venv, banco isolado garra_engenharia_test, commits Conventional Commits com escopo 'feat(backend)' e rodapé 'Refs T51', sem push, sem tocar nas branches main_back/main_front/staging_back/staging_front, sem editar documentos de gestão compartilhados. Papel: Engenheiro Backend. Antes de tudo rode `git merge --ff-only main`.

Contexto: a T51 criou 04_backend/tests/test_portal_versoes_relatorio.py com um `xfail(strict=True)` em `test_listagem_sinaliza_qual_versao_e_a_vigente` (linhas ~135-145): a listagem do Portal do Cliente (rota `GET /portal/relatorios` em 04_backend/app/api/v1/portal.py, lógica em `portal_service.listar_relatorios`) devolve V01 e V02 em pé de igualdade, sem distinguir a vigente (DEC-48 P1; a unicidade `(inspecao_id, tipo, versao)` já existe via migration da T49). Veja 00_docs/backlog-auto/portal-versoes-relatorio.md. O teste aceita o campo `vigente` ou `mais_recente`; use `vigente`.

Tarefa: (1) Leia portal_service.listar_relatorios, o schema de resposta do portal (localize com Grep por 'RelatorioPortal' em 04_backend/app/schemas) e o teste. (2) Acrescente ao schema o campo `vigente: bool` calculado no serviço: vigente = a versão máxima do mesmo (inspecao_id, tipo) entre os relatórios visíveis a esse cliente (calcule em Python sobre a lista já filtrada por `Responsavel.usuario_id`, sem nova query e sem vazar versões de outro contratante). Não mude a ordenação nem o filtro existentes e não altere o download. (3) Remova o `xfail` do teste, ajuste-o só se necessário (sem enfraquecer a asserção) e acrescente testes: dois tipos distintos na mesma inspeção têm cada um sua vigente; relatório com uma só versão é vigente. (4) Verifique se o frontend consome o tipo (Grep 'portal/relatorios' em 03_frontend); NÃO altere o frontend — apenas registre no Doc, como proposta, o uso do campo (selo 'vigente') em 03_frontend/app/portal/documentos/page.tsx. (5) Rode `pytest -k portal` e `ruff check .` com PostgreSQL localhost:5433 (suba via docker compose em 05_infra se necessário; se não for possível, registre que não rodou). (6) Registre resultado e saída dos testes no Doc.
```

---

## Bloco GL — Go-live no Render + GitHub Pages (DEC-59)

Alvo: backend e banco no Render (Dockerfile.render), front estático no GitHub Pages com NEXT_PUBLIC_API_URL fixa. Sem Neon, sem PC local. Push e painel do Render ficam para uma pessoa.

### T110 · Go-live: backend verde (pytest + ruff) e prontidão de produção
- **Status:** done
- **Origem:** DEC-59
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app, 04_backend/tests, 04_backend/.env.example, 00_docs/backlog-auto/golive-backend.md
- **Doc:** 00_docs/backlog-auto/golive-backend.md
- **Pronto:** `pytest` e `ruff check .` em 04_backend verdes (ou falhas restantes listadas com causa); com ENVIRONMENT=production o app sobe com RUN_MIGRATIONS_ON_STARTUP=true e STORAGE_PROVEDOR=local em diretório configurável por env (documentado em .env.example); `GET /health` responde; Doc lista as variáveis obrigatórias do Render.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto (sem push, commits Conventional Commits com 'Refs DEC-59'). Papel: Engenheiro Backend. Rode `git merge --ff-only main` primeiro.
Contexto: go-live amanhã no Render (Dockerfile.render, disco persistente montado, STORAGE_PROVEDOR=local ou s3) com front no GitHub Pages. Tarefa: (1) suba o PostgreSQL de 05_infra (localhost:5433) e rode pytest e ruff em 04_backend no banco garra_engenharia_test; corrija falhas reais do código (não enfraqueça testes) ou liste as que são de ambiente Windows. (2) Confirme em app/core/config.py e app/main.py que: ENVIRONMENT=production valida JWT/CORS, migrations rodam com RUN_MIGRATIONS_ON_STARTUP=true, e o diretório do storage local vem de variável de ambiente (se for fixo, torne configurável com padrão atual; documente em .env.example). (3) Confirme que /health funciona sem auth e que o seed do admin roda no boot ou documente o comando. (4) Registre no Doc a lista exata de variáveis de ambiente do Render (obrigatórias/opcionais) e o resultado dos testes.
```

### T111 · Go-live: frontend verde (lint, build, testes) com API fixa do Render
- **Status:** done
- **Origem:** DEC-59
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend, 00_docs/backlog-auto/golive-frontend.md
- **Doc:** 00_docs/backlog-auto/golive-frontend.md
- **Pronto:** `npm run lint`, `npm run test:unit` e `npm run build` em 03_frontend verdes com NEXT_PUBLIC_API_URL=https://garra-backend.onrender.com/api/v1 e NEXT_PUBLIC_BASE_PATH=/garra-engenharia (sem NEXT_PUBLIC_API_DISCOVERY_URL); `out/` gerado; o front usa a API fixa e NUNCA entra em modo leitura quando a URL fixa está definida; login e rotas principais funcionam sob o basePath; Doc registra comandos e saída.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto (sem push, 'Refs DEC-59'). Papel: Engenheiro Frontend. Rode `git merge --ff-only main` primeiro. Em bash use MSYS_NO_PATHCONV=1 ao passar NEXT_PUBLIC_BASE_PATH (senão o Git Bash converte /garra-engenharia em caminho do Windows); o build pode demorar vários minutos no OneDrive: rode em background com timeout alto.
Tarefa: valide o front para o go-live no GitHub Pages com API fixa (lib/api-client.ts e lib/api-descoberta.ts). Rode lint, test:unit e build conforme o Pronto; corrija erros reais. Confirme que links, assets e service worker respeitam o basePath. Registre no Doc o resultado e o tamanho de out/.
```

### T112 · Go-live: runbook, checklist e script de smoke-test pós-deploy
- **Status:** done
- **Origem:** DEC-59
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/golive-runbook.md, 05_infra/smoke/smoke.sh, 05_infra/.env.render.example
- **Doc:** 00_docs/backlog-auto/golive-runbook.md
- **Pronto:** runbook com passos numerados (dump do banco, env do Render, serviço Docker apontando para a branch main e Dockerfile.render, Render Disk persistente em STORAGE, Pages com Source=GitHub Actions e variável de repositório API_URL_PROD, CORS com https://rafaelroriz-age.github.io, rollback); .env.render.example sem segredos; smoke.sh (curl, parametrizado por API_URL, ADMIN_EMAIL e ADMIN_SENHA lidos de variáveis) testa /health, login, listagem e CORS preflight, saindo com código != 0 em falha, validado com `bash -n`.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (sem push, 'Refs DEC-59'). Papel: Engenheiro DevOps. Rode `git merge --ff-only main` primeiro. Leia .github/workflows/deploy-pages.yml, 04_backend/Dockerfile.render, 04_backend/.env.example e 00_docs/backlog-auto/aposentar-render.md. O render.yaml antigo está em `git show 20930f5^:render.yaml`: use como referência de variáveis (sem recriar o arquivo na raiz; se útil, crie 05_infra/render.yaml.example). Produza os arquivos do Pronto. Não escreva segredos. Não chame o Render nem a rede.
```

### T113 · Go-live: enviar main para origin e acompanhar CI, Pages e sync de main_back
- **Status:** done
- **Origem:** DEC-59
- **Papel:** Engenheiro DevOps
- **Depende:** T110, T111, T112
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/golive-envio.md
- **Doc:** 00_docs/backlog-auto/golive-envio.md
- **Pronto:** a `main` local foi enviada à origin (sem --force); `git rev-list --count origin/main..main` = 0; workflows ci.yml, deploy-pages.yml e sync-deploy-branches.yml acompanhados com `gh run list` e `gh run watch`, status final no Doc; main_back contém main; falhas de CI causadas pelo código corrigidas em commits pequenos e reenviadas.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: Engenheiro DevOps. O DONO AUTORIZOU explicitamente, nesta tarefa e só nela, enviar a branch main à origin (comando `git push origin main`, sem --force) e liberou a barreira com BACKLOG_ESCRITA=1. Passos: `git status` limpo; revise `git log origin/main..main --oneline`; confirme que não há .env, chaves ou dumps no diff; envie a main; acompanhe ci.yml, deploy-pages.yml e sync-deploy-branches.yml (a mudança em sync-deploy-branches.yml propaga main para main_back via API de merge). Se o Pages falhar porque Source não está em GitHub Actions, registre como ação humana. Se o sync reportar conflito, registre no Doc. Corrija falhas de CI causadas pelo código e reenvie. Nunca toque em main_front/staging_*, nunca force, não mexa no Render.
```

### T114 · Go-live: reproduzir e deixar verdes os jobs E2E e Trivy do CI
- **Status:** done
- **Origem:** T113
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** .github/workflows/ci.yml, 03_frontend/e2e, 04_backend/Dockerfile, 04_backend/requirements.txt, 00_docs/backlog-auto/golive-ci-e2e-trivy.md
- **Doc:** 00_docs/backlog-auto/golive-ci-e2e-trivy.md
- **Pronto:** os jobs `e2e` e `docker-build-scan` do ci.yml foram reproduzidos localmente; falhas causadas pelo código ou pelo workflow corrigidas; o que não puder ser reproduzido está registrado no Doc com a causa.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: Engenheiro DevOps. Não envie nada à origem. Uma sessão anterior foi interrompida: o trabalho parcial, NÃO validado, está na branch local backup/T114-parcial (commit único; veja com `git show --stat backup/T114-parcial`); reaproveite só o que fizer sentido. Podem existir containers t114-* dessa sessão, que você pode reutilizar ou remover. Não altere o passo do MinIO no ci.yml nem as imagens do MinIO (é ação humana: 00_docs/backlog-auto/habilitar-minio.md); use as imagens MinIO em cache local. Não espere CI do GitHub. Se o docker não estiver no PATH, use `C:\Program Files\Docker\Docker
esourcesin`. Contexto: esses dois jobs vinham sendo pulados porque o backend falhava (veja 00_docs/backlog-auto/golive-envio.md), e agora o sync para main_back só roda com o CI verde. Leia .github/workflows/ci.yml, reproduza `docker-build-scan` (build e Trivy com a mesma severidade) e `e2e` com containers descartáveis, corrija o que for defeito real sem silenciar achados nem enfraquecer testes (se um achado do Trivy não tiver correção, registre e proponha a exceção no Doc). Registre comandos e saídas no Doc.
```

### T115 · Go-live: conferir variáveis de ambiente entre config.py, exemplo do Render e runbook
- **Status:** done
- **Origem:** DEC-59
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 05_infra/.env.render.example, 00_docs/backlog-auto/golive-runbook.md, 00_docs/backlog-auto/golive-env-checklist.md
- **Doc:** 00_docs/backlog-auto/golive-env-checklist.md
- **Pronto:** toda variável obrigatória em produção de app/core/config.py e do golive-backend.md consta no .env.render.example e no runbook; divergências corrigidas e listadas no Doc, incluindo SEED_ON_STARTUP e ADMIN_SENHA.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: Engenheiro DevOps. Compare 04_backend/app/core/config.py, 04_backend/render-start.sh, 00_docs/backlog-auto/golive-backend.md (seção 5), 05_infra/.env.render.example e 00_docs/backlog-auto/golive-runbook.md. Corrija só o exemplo e o runbook, sem segredos. O serviço do Render observa a branch main_back. Registre o resultado no Doc.
```

### T116 · Portal do Cliente: selo "vigente" na lista de documentos
- **Status:** done
- **Origem:** T109
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/app/portal, 03_frontend/lib, 00_docs/backlog-auto/portal-selo-vigente.md
- **Doc:** 00_docs/backlog-auto/portal-selo-vigente.md
- **Pronto:** a página de documentos do portal mostra um selo quando o item vem com `vigente: true`; `npm run lint`, `npm run test:unit` e `npm run build` verdes.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: Engenheiro Frontend. GET /portal/relatorios agora devolve `vigente` (00_docs/backlog-auto/T109-portal-versao-vigente.md). Em 03_frontend/app/portal/documentos/page.tsx e no tipo correspondente, mostre um selo 'Vigente' reaproveitando os componentes existentes, sem mudar regras nem ordenação. Em Git Bash use MSYS_NO_PATHCONV=1 se definir NEXT_PUBLIC_BASE_PATH. Registre no Doc.
```

### T117 · Compose de produção (VPS): validar o YAML e fechar o R-16
- **Status:** done
- **Origem:** R-16
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 05_infra/docker-compose.prod.yml, 05_infra/README.md, 00_docs/backlog-auto/compose-prod-yaml.md
- **Doc:** 00_docs/backlog-auto/compose-prod-yaml.md
- **Pronto:** `docker compose -f docker-compose.prod.yml config -q` passa com variáveis de teste; Doc propõe o fechamento do R-16 ou descreve o erro restante.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: Engenheiro DevOps. Leia o R-16 em 00_docs/projeto/riscos.md. Valide 05_infra/docker-compose.prod.yml com `docker compose ... config -q` usando variáveis de teste fora do repositório, sem subir containers. Corrija se preciso e ajuste a nota correspondente no 05_infra/README.md. Não edite riscos.md. Registre no Doc.
```

---

## Bloco I — Pendências do go-live e do frontend de relatório

### T118 · RAG da legenda IA desligado por padrão até a decisão de LGPD
- **Status:** done
- **Origem:** R-27
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/core/config.py, 04_backend/.env.example, 04_backend/tests/test_legenda_ia_recuperacao.py, 05_infra/.env.example, 05_infra/.env.render.example, 05_infra/docker-compose.yml, 00_docs/backlog-auto/ia-rag-desligado-padrao.md
- **Doc:** 00_docs/backlog-auto/ia-rag-desligado-padrao.md
- **Pronto:** O padrão de legenda_ia_rag_ativo é False em config.py, nos três .env*.example e no fallback do docker-compose.yml; há teste provando o padrão False e a ativação explícita por env; pytest tests/test_legenda_ia_recuperacao.py (os que precisam de banco, rodados ou declarados como não rodados) e ruff check . registrados no Doc.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: backend (.github/agents/backend.agent.md).

Contexto: os riscos R-21 (RAG envia texto de outros clientes ao provedor de IA) e R-27, em 00_docs/projeto/riscos.md, pedem LEGENDA_IA_RAG_ATIVO=false em ambientes com dados reais até a decisão de LGPD. Hoje o padrão é true em 04_backend/app/core/config.py (legenda_ia_rag_ativo), em 04_backend/.env.example, 05_infra/.env.example, 05_infra/.env.render.example e no fallback ${LEGENDA_IA_RAG_ATIVO:-true} de 05_infra/docker-compose.yml.

Faça: mude o padrão para false em todos esses pontos, com comentário curto citando R-21 e como ligar. Confira com busca se há outro lugar com o padrão (ex.: compose de produção) e relate no Doc; se estiver fora do toca, só registre. Ajuste em 04_backend/tests/test_legenda_ia_recuperacao.py a asserção do padrão (hoje espera True) e os testes que dependiam do RAG ligado por padrão, ligando-o explicitamente neles. Não apague nem altere dados e não mexa na lógica de recuperação.

Verificação (em 04_backend, com POSTGRES_DB=garra_engenharia_test e alembic upgrade head): pytest tests/test_legenda_ia_recuperacao.py e ruff check . Se o PostgreSQL em localhost:5433 não estiver no ar, registre que não rodou. No Doc, anote que o valor definido no painel do Render prevalece sobre o padrão e precisa ser conferido por uma pessoa. Registre a mudança de padrão como decisão proposta no Doc, não em decisoes.md.

Commit em Conventional Commits, ex.: fix(backend): RAG da legenda IA desligado por padrão, rodapé 'Refs R-21, R-27'. Não faça push.
```

### T119 · Assinatura de responsável deixa de aparecer como órfã e a chave passa a ser validada
- **Status:** done
- **Origem:** R-20
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/scripts/relatorio_orfaos.py, 04_backend/app/services, 04_backend/app/schemas, 04_backend/app/api/v1, 04_backend/tests/test_relatorio_orfaos.py, 04_backend/tests/test_assinatura_storage_key.py, 00_docs/backlog-auto/assinatura-orfa.md
- **Doc:** 00_docs/backlog-auto/assinatura-orfa.md
- **Pronto:** relatorio_orfaos não lista como órfã uma chave referenciada em assinatura_storage_key de um responsável (teste novo); POST/PUT de responsável com chave fora do padrão do servidor ou inexistente no storage devolve 422 (testes novos); o script continua só em dry-run; pytest dos arquivos tocados e ruff check . registrados no Doc.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: backend (.github/agents/backend.agent.md).

Contexto: risco R-20 item 2 (00_docs/projeto/riscos.md) e 00_docs/backlog-auto/v1-frontend-relatorio.md. A imagem da assinatura do responsável sobe por POST /fotos/upload, fica sob o prefixo fotos/ e não é uma Foto. Por isso o relatório de órfãos (04_backend/app/scripts/relatorio_orfaos.py, DEC-44) a lista como órfã, e o backend não valida assinatura_storage_key.

Faça: (1) inclua as chaves de assinatura_storage_key no conjunto de chaves vinculadas usado pelo cálculo de órfãos (procure listar_orfaos em 04_backend/app/services/storage/ e no script), cobrindo também outros pontos que persistam essa chave; (2) no POST e no PUT /responsaveis, valide que a chave informada segue o padrão gerado pelo servidor e existe no storage, respondendo 422 caso contrário, reaproveitando a validação já usada no vínculo de fotos (04_backend/app/api/v1/fotos.py e o serviço de fotos). Não revalide uma chave que não mudou, para não quebrar registros antigos; null continua limpando. Não crie rota nova nem mude o prefixo (o frontend não é tocado). O script permanece sem exclusão. Nunca apague objetos nem dados existentes.

Testes com storage falso, em 04_backend/tests/test_relatorio_orfaos.py e em um arquivo novo test_assinatura_storage_key.py. Rode, em 04_backend com POSTGRES_DB=garra_engenharia_test e alembic upgrade head: pytest nos testes de órfãos, responsáveis e assinatura, depois ruff check . Se o PostgreSQL de 05_infra/docker-compose.yml não estiver no ar, registre que não rodou.

Commit: fix(backend): ... com rodapé 'Refs R-20'. Não faça push.
```

### T120 · Frontend: editar responsável já cadastrado (título, qualificações, assinatura)
- **Status:** done
- **Origem:** R-20
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/app/responsaveis, 03_frontend/lib, 03_frontend/e2e/responsaveis-editar.spec.ts, 00_docs/backlog-auto/responsaveis-editar-frontend.md
- **Doc:** 00_docs/backlog-auto/responsaveis-editar-frontend.md
- **Pronto:** Na tela /responsaveis, o auditor abre um responsável existente, altera os campos e salva via PUT /responsaveis/{id}; o auxiliar não vê a ação; erros 403/404/409/422 viram mensagem em português; spec Playwright com API mockada cobre edição e ocultação; npm run lint e npm run build passam.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: frontend (.github/agents/frontend.agent.md).

Contexto: risco R-20 item 1 (00_docs/projeto/riscos.md). A rota PUT /api/v1/responsaveis/{id} já existe (só auditor, atualização parcial; ver 00_docs/backlog-auto/responsaveis-update.md e 00_docs/backlog-auto/responsaveis-409-usuario.md), mas a tela 03_frontend/app/responsaveis/ (page.tsx e responsavel-form.tsx) só cadastra.

Faça: acrescente a ação Editar na lista, reaproveitando responsavel-form.tsx em modo de edição, preenchido com os dados atuais, inclusive título, qualificações e assinatura. Leia o schema de atualização no backend (04_backend/app/schemas) para respeitar a semântica parcial: envie só o que mudou e não apague a assinatura quando o usuário não a trocar. Oculte a ação para quem não é auditor, usando 03_frontend/lib/use-usuario-atual.ts. Mensagens de erro em português. Siga o padrão visual existente. O app é output: export, então não crie rota dinâmica que exija servidor (use diálogo ou estado na própria página).

Crie 03_frontend/e2e/responsaveis-editar.spec.ts com API mockada via page.route (veja e2e/portal.spec.ts). Em 03_frontend rode npm run lint, depois npm run build, e o spec novo se houver servidor disponível; um processo de cada vez, por causa da memória do PC. Se o spec não rodar, registre no Doc. Não altere o backend.

Commit: feat(frontend): ... com rodapé 'Refs R-20'. Não faça push.
```

### T121 · Construir e escanear o Dockerfile.render do backend e incluí-lo no CI
- **Status:** done
- **Origem:** R-29
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/Dockerfile.render, .github/workflows/ci.yml, 00_docs/backlog-auto/dockerfile-render-trivy.md
- **Doc:** 00_docs/backlog-auto/dockerfile-render-trivy.md
- **Pronto:** A imagem de 04_backend/Dockerfile.render é construída localmente com Pillow 13, um scan Trivy HIGH,CRITICAL com ignore-unfixed termina com 0 achados (ou os restantes estão listados no Doc com justificativa) e o job docker-build-scan do ci.yml inclui essa imagem; saída dos comandos registrada no Doc.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: devops (.github/agents/devops.agent.md).

Contexto: risco R-29 (00_docs/projeto/riscos.md), DEC-62 e 00_docs/backlog-auto/golive-ci-e2e-trivy.md. 04_backend/Dockerfile.render é a imagem usada em produção, mas o CI não a escaneia, ela não recebeu o apt-get upgrade aplicado ao 04_backend/Dockerfile e não foi construída com o Pillow 13.

Faça: (1) compare os dois Dockerfiles e aplique ao Dockerfile.render as mesmas correções de segurança, preservando o que é específico do Render (entrypoint, disco, porta); (2) construa a imagem com uma tag própria, usando o mesmo contexto de build que o Render usa (descubra no cabeçalho do Dockerfile e em 05_infra/README.md); o Docker fica em C:/Program Files/Docker/Docker/resources/bin; (3) faça um teste de fumaça no container descartável: import de WeasyPrint e PIL e versão do Pillow; (4) rode o Trivy com severity HIGH,CRITICAL, ignore-unfixed e exit-code 1, como em .github/workflows/ci.yml; (5) acrescente a imagem à matriz do job docker-build-scan, mantendo as actions fixadas por SHA.

Não mexa nos passos de MinIO do CI (ação humana, 00_docs/backlog-auto/habilitar-minio.md). Nunca rode docker image prune nem system prune; remova apenas o container descartável que criar. Rode um build de cada vez. Se o Docker ou o Trivy não estiverem disponíveis, registre que não rodou. O CI do GitHub não será executado: não espere por ele.

Commit: ci: ... ou fix(backend): ... com rodapé 'Refs R-29'. Não faça push.
```

### T122 · Rodar a suíte E2E que ficou sem execução após o Next 15 e o Fabric 7 e corrigir as falhas
- **Status:** done
- **Origem:** R-29
- **Papel:** Engenheiro Frontend
- **Depende:** T120
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 03_frontend/e2e, 03_frontend/components, 03_frontend/app, 03_frontend/lib, 00_docs/backlog-auto/e2e-pos-upgrade.md
- **Doc:** 00_docs/backlog-auto/e2e-pos-upgrade.md
- **Pronto:** Cada spec de 03_frontend/e2e tem resultado registrado no Doc (passou, falhou com causa, ou não rodou com motivo), incluindo legenda-ia*, ltip, portal, portal-perfil, relatorio, rfo, visitas-ocorrencias e fotos-upload; o editor de anotação é verificado abrindo duas vezes seguidas; falhas de código corrigidas e rerodadas; npm run lint e npm run build passam.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md. Papel: frontend (.github/agents/frontend.agent.md).

Contexto: risco R-29 (00_docs/projeto/riscos.md) e 00_docs/backlog-auto/golive-ci-e2e-trivy.md. Depois do upgrade para Next 15.5.29 e Fabric 7, só 7 testes E2E passaram. Não rodaram legenda-ia*, ltip, portal, portal-perfil, relatorio, rfo e visitas-ocorrencias. fotos-upload falhou, e a correção do editor de anotação (RF-14) não foi verificada por E2E.

Leia 03_frontend/e2e/README.md, 03_frontend/playwright.config.ts e os configs dedicados (playwright.*.config.ts). Suba a stack de 05_infra/docker-compose.yml em um projeto compose e volumes próprios para o E2E, sem usar nem alterar o banco de dev (garra_engenharia) ou volumes existentes; se portas ou nomes fixos impedirem o isolamento, use um banco descartável novo, como descrito em 00_docs/backlog-auto/e2e-visitas-ocorrencias-fotos.md. Aplique migrations e seeds nele.

Rode os specs um arquivo por vez (workers=1), por causa da memória do PC; rode também os que têm config dedicado (modo-leitura-dec57, offline-dec26, sw-basepath). Para cada falha, separe causa de código, de teste e de ambiente. Corrija código ou spec sem enfraquecer asserções nem marcar skip para esconder falha, e rerode. Verifique o editor de anotação abrindo-o duas vezes seguidas, com spec que cubra isso. Falha que exija mudar o backend: registre como proposta no Doc.

Ao final rode npm run lint e npm run build em 03_frontend, e derrube os containers descartáveis que criou. Nunca rode docker image prune nem system prune. Não altere o CI nem nada de MinIO no CI. Se o Docker não estiver disponível, registre que não rodou.

Commit: fix(frontend): ... ou test(frontend): ... com rodapé 'Refs R-29'. Não faça push.
```

### T123 · E2E offline: nunca reaproveitar servidor alheio e encerrar o webServer no Windows
- **Status:** done
- **Origem:** DEC-65
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/playwright.offline.config.ts, 03_frontend/e2e/servir-out.mjs, 03_frontend/e2e/build-e-servir.mjs, 00_docs/backlog-auto/e2e-offline-servidor.md
- **Doc:** 00_docs/backlog-auto/e2e-offline-servidor.md
- **Pronto:** `npx playwright test -c playwright.offline.config.ts` passa duas vezes seguidas em 03_frontend sem processo órfão na porta 3120 entre as rodadas; com a porta já ocupada por outro processo, a execução falha com erro explícito em vez de reaproveitá-lo; `npm run lint` e `npm run build` passam; as saídas estão no Doc.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Frontend (.github/agents/frontend.agent.md). Contexto: leia a DEC-65 em 00_docs/projeto/decisoes.md e 00_docs/backlog-auto/e2e-pos-upgrade.md (§3.3 e §7). Em 03_frontend/playwright.offline.config.ts, `reuseExistingServer: !process.env.CI` já reaproveitou um servidor de outro worktree (falso verde contra build alheio), e no Windows o `webServer.command` com `&&` (`npm run build && node e2e/servir-out.mjs`) não é encerrado, deixando processo órfão na porta 3120. Faça: (1) `reuseExistingServer: false`; (2) troque o comando composto por um único script Node (ex.: e2e/build-e-servir.mjs) que roda o build e depois serve `out/` no mesmo processo, ou de forma que o encerramento do Playwright mate toda a árvore; preserve as variáveis de ambiente do config. Verifique, a partir de 03_frontend: rode `npx playwright test -c playwright.offline.config.ts` duas vezes seguidas e confirme que a porta fica livre entre elas; ocupe a porta com um processo seu e confirme que a execução falha com erro claro; encerre esse processo depois. Não mate processos que você não iniciou: se a porta 3120 já estiver ocupada por outro, use E2E_OFFLINE_PORTA e registre. Rode `npm run lint` e `npm run build`, um de cada vez (o PC tem pouca memória). Registre fatos e saídas em 00_docs/backlog-auto/e2e-offline-servidor.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não faça push. Commit: `test(frontend): E2E offline sem reaproveitar servidor (DEC-65)` com rodapé `Refs DEC-65`.
```

### T125 · Acrescentar os E2E de Service Worker e offline ao job `e2e` do CI
- **Status:** done
- **Origem:** DEC-62
- **Papel:** Engenheiro DevOps
- **Depende:** T123
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** .github/workflows/ci.yml, 00_docs/backlog-auto/ci-e2e-configs-dedicados.md
- **Doc:** 00_docs/backlog-auto/ci-e2e-configs-dedicados.md
- **Pronto:** O job `e2e` de .github/workflows/ci.yml tem passos que rodam `playwright.sw.config.ts` e `playwright.offline.config.ts`; o YAML é parseado sem erro; os dois comandos passam localmente em 03_frontend com as variáveis que o CI usará; o Doc registra as saídas e que nada foi executado no GitHub Actions.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro DevOps (.github/agents/devops.agent.md). Contexto: DEC-62 item (5), em 00_docs/projeto/decisoes.md, ficou sem aplicar: acrescentar ao job `e2e` do CI os configs dedicados `sw` e `offline` (03_frontend/playwright.sw.config.ts e playwright.offline.config.ts). O config `modo-leitura` fica fora (tarefa própria). Leia 00_docs/backlog-auto/golive-ci-e2e-trivy.md, e2e-pos-upgrade.md e e2e-offline-servidor.md. Em .github/workflows/ci.yml, adicione passos no job `e2e` depois do `npx playwright test`, com as variáveis de ambiente que cada config exige, e garanta que o upload do relatório continue cobrindo falhas desses passos. NÃO altere os passos de MinIO (ação humana, 00_docs/backlog-auto/habilitar-minio.md), nem outros jobs. Valide localmente: parse do YAML e, a partir de 03_frontend, `npx playwright test -c playwright.sw.config.ts` e depois `-c playwright.offline.config.ts`, um de cada vez (pouca memória), com CI=1. Rode `npm run lint` e `npm run build`. Se algum config falhar por causa do próprio spec, não o desative: registre a falha e não acrescente esse passo sem correção. Registre em 00_docs/backlog-auto/ci-e2e-configs-dedicados.md, deixando claro que o CI não foi executado no GitHub. Não edite 00_docs/projeto/* nem BACKLOG.md; não faça push. Commit: `ci: roda E2E de Service Worker e offline no job e2e (DEC-62)` com rodapé `Refs DEC-62`.
```

### T126 · Diagnosticar e corrigir as duas falhas persistentes dos testes de legenda IA
- **Status:** done
- **Origem:** R-26
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_legenda_ia_endpoints.py, 04_backend/tests/test_seguranca_legenda_ia.py, 04_backend/tests/conftest.py, 04_backend/app/services/foto_service.py, 04_backend/app/services/legenda_ia, 00_docs/backlog-auto/legenda-ia-testes-persistentes.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-testes-persistentes.md
- **Pronto:** `test_gerar_escreve_apenas_campos_de_sugestao` e `test_erro_do_provedor_nao_vaza_detalhe_nem_grava_sugestao` passam em banco recém-criado e também numa segunda execução sobre o mesmo banco; os dois arquivos de teste completos passam; `ruff check .` limpo; o Doc registra a causa raiz com evidência (defeito de teste ou de produto).
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: R-26 em 00_docs/projeto/riscos.md e 00_docs/backlog-auto/dockerfile-render-trivy.md (perto da linha 90). Persistem duas falhas: `test_legenda_ia_endpoints.py::test_gerar_escreve_apenas_campos_de_sugestao` (resposta 200, mas `fake_ia.chamadas == 0`; hipótese NÃO verificada: o cache local por hash da tabela `chamadas_ia` reaproveita sugestão gravada por execução anterior) e `test_seguranca_legenda_ia.py::test_erro_do_provedor_nao_vaza_detalhe_nem_grava_sugestao` (causa não determinada). Reproduza em um banco NOVO e descartável criado por você no PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), via POSTGRES_DB e `alembic upgrade head`; não limpe nem apague bancos existentes. Rode cada teste isolado, repetido e junto dos arquivos. Os testes podem exigir storage: veja como o conftest o configura; se uma dependência não estiver disponível, registre em vez de inventar resultado. Corrija a causa: se for contaminação, isole o teste (ex.: conteúdo de imagem único ou cache desligado no teste); se for defeito do produto (ex.: detalhe do provedor vazando na resposta, ou cache servindo sugestão a outra foto/usuário indevidamente), corrija o código em app/services com teste e registre como achado de segurança. Não afrouxe asserções nem use skip/xfail para ficar verde. A partir de 04_backend: `pytest tests/test_legenda_ia_endpoints.py tests/test_seguranca_legenda_ia.py` e `ruff check .`. Não altere o CI nem nada de MinIO; derrube containers descartáveis ao terminar e nunca apague imagens. Registre em 00_docs/backlog-auto/legenda-ia-testes-persistentes.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não faça push. Commit: `fix(backend): falhas persistentes dos testes de legenda IA (BL-34)` com rodapé `Refs BL-34`.
```

---

## Bloco J — Validações pendentes dos lotes T118–T127

### T128 · Alinhar a instrução JSON do adapter DeepSeek com o prompt compacto e ignorar os resumos do harness
- **Status:** done
- **Origem:** DEC-66
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/services/legenda_ia/deepseek.py, 04_backend/tests/test_deepseek_instrucao_json.py, .gitignore, 00_docs/backlog-auto/ia-instrucao-json-alinhada.md
- **Doc:** 00_docs/backlog-auto/ia-instrucao-json-alinhada.md
- **Pronto:** A instrução JSON anexada ao system não contradiz o prompt compacto nem o original quanto ao nome da chave da legenda; um teste sem rede e sem banco prova que o adapter aceita `legenda_tecnica` e `legenda_sugerida` e que a instrução é compatível com os dois prompts; `git check-ignore` confirma que 04_backend/tests/fixtures/ia/resumos/ é ignorada; os testes novos e os testes sem banco do adapter DeepSeek passam; `ruff check .` em 04_backend sai limpo.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: leia a DEC-66 em 00_docs/projeto/decisoes.md, a seção 'Antes de ativar o prompt' de 00_docs/backlog-auto/ia-prompt-compacto.md e a parte final de 00_docs/backlog-auto/ia-avaliacao-harness.md. Problema: o prompt compacto de `legenda_foto` pede a chave `legenda_tecnica`, mas `_INSTRUCAO_JSON` em 04_backend/app/services/legenda_ia/deepseek.py (anexada depois do prompt) pede `legenda_sugerida`, e não cita `termos_preservados` nem `necessita_revisao_profissional`. O parser já aceita as duas chaves e os few-shots usam `legenda_sugerida`. Faça: (1) leia o prompt original, o compacto (localize pelo seed_prompt_legenda.py) e o parser; (2) ajuste a instrução para não contradizer nenhum dos dois prompts, com a menor mudança possível e mantendo o texto fixo (prefixo cacheável do `system`); não mude o contrato `LegendaIAResultado`, não edite o texto do prompt do cliente e não ative prompt algum; (3) verifique se o cache local de legendas ou o hash do prompt dependem dessa instrução e registre o efeito; (4) crie 04_backend/tests/test_deepseek_instrucao_json.py, sem rede e sem banco; (5) acrescente `04_backend/tests/fixtures/ia/resumos/` ao .gitignore da raiz. Nenhuma chamada real à DeepSeek. A partir de 04_backend: rode o teste novo, os testes existentes do adapter que não exigem banco e `ruff check .`. Registre em 00_docs/backlog-auto/ia-instrucao-json-alinhada.md, deixando claro que o efeito na qualidade da legenda NÃO foi medido. Não edite 00_docs/projeto/* nem BACKLOG.md; nunca commite .env ou chaves; não faça push. Commit: `fix(backend): alinha instrução JSON do adapter com o prompt compacto (BL-34)` com rodapé `Refs BL-34`.
```

### T129 · Validar localmente os E2E de Service Worker e offline e escrever o Doc que a T125 não entregou
- **Status:** done
- **Origem:** T125
- **Papel:** Engenheiro DevOps
- **Depende:** T125
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/playwright.sw.config.ts, 03_frontend/playwright.offline.config.ts, 03_frontend/e2e/build-e-servir.mjs, .github/workflows/ci.yml, 00_docs/backlog-auto/ci-e2e-configs-dedicados.md
- **Doc:** 00_docs/backlog-auto/ci-e2e-configs-dedicados.md
- **Pronto:** Com CI=1, `playwright.sw.config.ts` passa uma vez e `playwright.offline.config.ts` passa duas vezes seguidas, com a porta livre entre as rodadas; `npm run lint` e `npm run build` passam; o YAML do ci.yml é parseado sem erro; o Doc existe com as saídas reais e declara que nada foi executado no GitHub Actions. O que não puder rodar fica registrado como não executado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro DevOps (.github/agents/devops.agent.md). Contexto: a T125 acrescentou ao job `e2e` de .github/workflows/ci.yml os passos que rodam playwright.sw.config.ts e playwright.offline.config.ts, mas não criou o Doc 00_docs/backlog-auto/ci-e2e-configs-dedicados.md nem registrou execução; a T123 (DEC-65) só teve validação parcial. Leia 00_docs/backlog-auto/e2e-offline-servidor.md e e2e-pos-upgrade.md. A partir de 03_frontend, com CI=1 e as mesmas variáveis de ambiente que o ci.yml define nesses passos, rode um de cada vez (o PC tem pouca memória): `npx playwright test -c playwright.sw.config.ts`; `npx playwright test -c playwright.offline.config.ts` duas vezes seguidas, conferindo que a porta fica livre entre elas; depois `npm run lint` e `npm run build`. Não mate processos que você não iniciou: se a porta 3120 estiver ocupada por outro, use E2E_OFFLINE_PORTA e registre. Se algo falhar por defeito do config, do script de servir ou do passo do CI, corrija o mínimo; não desative testes nem use skip. Não altere passos de MinIO nem outros jobs. Confira o parse do YAML. Escreva o Doc com comandos, saídas, o que mudou e o aviso de que o CI não foi executado no GitHub. Não edite 00_docs/projeto/* nem BACKLOG.md; não faça push. Commit: `ci: valida E2E de Service Worker e offline (DEC-62)` com rodapé `Refs DEC-62`.
```

### T130 · Rodar os testes de legenda IA depois da correção de cache da T126
- **Status:** done
- **Origem:** T126
- **Papel:** Engenheiro Backend
- **Depende:** T126
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_legenda_ia_endpoints.py, 04_backend/tests/test_seguranca_legenda_ia.py, 04_backend/tests/test_legenda_ia_aprovacao.py, 04_backend/app/services/foto_service.py, 00_docs/backlog-auto/legenda-ia-testes-validacao.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-testes-validacao.md
- **Pronto:** test_legenda_ia_endpoints.py, test_seguranca_legenda_ia.py e test_legenda_ia_aprovacao.py passam (xfails existentes permitidos) duas vezes seguidas sobre o mesmo banco; `ruff check .` limpo; o Doc traz as contagens reais. Se o PostgreSQL ou o storage não estiverem disponíveis, o Doc registra que não rodou.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: a T126 corrigiu na fixture uma contaminação do cache local de legendas entre execuções, mas o `pytest` depois da correção não terminou por falta de memória. Leia 00_docs/backlog-auto/legenda-ia-testes-persistentes.md (traz os comandos) e R-26 em 00_docs/projeto/riscos.md. Use o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) e o banco `garra_t126_legenda`, mantido para essa validação; se não existir, crie um banco descartável novo e rode `alembic upgrade head`. Veja como o conftest configura o storage. A partir de 04_backend, um arquivo por vez (pouca memória), rode tests/test_legenda_ia_endpoints.py, tests/test_seguranca_legenda_ia.py e tests/test_legenda_ia_aprovacao.py, e repita os três sobre o mesmo banco. Se houver falha, determine a causa: defeito de teste, corrija o teste; defeito de produto, corrija em app/services com teste. Não afrouxe asserções nem use skip/xfail para ficar verde. Rode `ruff check .`. Só se tudo passar, remova o banco `garra_t126_legenda` (ou o que você criou); não toque em outros bancos. Derrube containers que você subiu e nunca apague imagens. Registre em 00_docs/backlog-auto/legenda-ia-testes-validacao.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não altere CI nem MinIO; não faça push. Commit: `test(backend): valida testes de legenda IA após correção de cache (BL-34)` com rodapé `Refs BL-34`.
```

### T131 · Validar contra o PostgreSQL a assinatura de responsável (T119) e o RAG desligado por padrão (T118)
- **Status:** done
- **Origem:** T119
- **Papel:** Engenheiro Backend
- **Depende:** T130
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/, 04_backend/app/api/v1/responsaveis.py, 04_backend/app/scripts/relatorio_orfaos.py, 04_backend/app/services/legenda_ia/recuperacao.py, 00_docs/backlog-auto/validacao-banco-t118-t119.md
- **Doc:** 00_docs/backlog-auto/validacao-banco-t118-t119.md
- **Pronto:** Os testes de API de responsáveis (incluindo o 422 de assinatura_storage_key em POST e PUT), os do relatório de órfãos e os de recuperação/RAG passam em banco descartável recém-migrado; `ruff check .` limpo; o Doc lista os comandos e as contagens reais, ou registra o que não pôde rodar.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: a T118 (LEGENDA_IA_RAG_ATIVO=false por padrão, DEC-63) e a T119 (validação de assinatura_storage_key e assinatura fora dos órfãos, DEC-64) nunca foram validadas contra o PostgreSQL. Leia DEC-63 e DEC-64 em 00_docs/projeto/decisoes.md, 00_docs/backlog-auto/ia-rag-desligado-padrao.md e 00_docs/backlog-auto/T119-assinatura-storage-key.md. Crie um banco descartável próprio no PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), aplique `alembic upgrade head` e, a partir de 04_backend, rode um arquivo por vez (pouca memória) os testes de responsáveis, do relatório de órfãos e de recuperação/RAG citados nos dois Docs (a T118 teve 8 passed, 1 failed, 4 errors de conexão). Se faltar cobertura de API para o 422 em POST e PUT ou para o padrão desligado do RAG, acrescente testes. Falha por defeito de teste: corrija o teste; por defeito de produto: corrija o código com teste. Não use skip/xfail para ficar verde e não mude o padrão `false` do RAG. Rode `ruff check .`. Remova só o banco que você criou, derrube containers que subiu e nunca apague imagens. Registre em 00_docs/backlog-auto/validacao-banco-t118-t119.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não altere CI nem MinIO; não faça push. Commit: `test(backend): valida no banco a assinatura de responsável e o RAG desligado (BL-34)` com rodapé `Refs BL-34`.
```

### T132 · Reativar o skip desatualizado dos testes de unicidade de relatório
- **Status:** done
- **Origem:** R-21
- **Papel:** Engenheiro Backend
- **Depende:** T131
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_relatorio_unicidade.py, 04_backend/app/services/relatorio_service.py, 00_docs/backlog-auto/relatorio-unicidade-skip.md
- **Doc:** 00_docs/backlog-auto/relatorio-unicidade-skip.md
- **Pronto:** test_relatorio_unicidade.py não tem mais o skip com a justificativa de que `emitir_rfo` não existe; o arquivo passa sem erro de teardown (MissingGreenlet) em banco descartável recém-migrado, duas vezes seguidas; `ruff check .` limpo; o Doc registra as contagens reais.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md (raiz do repositório). Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: o primeiro R-21 de 00_docs/projeto/riscos.md ('Testes antigos falhando na suíte completa') cita skips desatualizados e um erro de teardown (MissingGreenlet) em 04_backend/tests/test_relatorio_unicidade.py. Nesse arquivo, perto da linha 63, há um `pytest.mark.skip` dizendo que `emitir_rfo` (app/services/relatorio_service.py) não existe; confirme no código atual qual é a função de emissão. Leia 00_docs/backlog-auto/relatorio-unicidade.md e DEC-48 em 00_docs/projeto/decisoes.md. Remova o skip e adapte o teste à API atual de emissão, mantendo a intenção (duas emissões não podem gerar a mesma versão para (inspecao_id, tipo)); gerador de PDF e storage podem ser substituídos por fakes. Se o teste revelar defeito real em relatorio_service.py, corrija com o mínimo de mudança. Use um banco descartável próprio no PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) com `alembic upgrade head`; não toque no banco `garra_engenharia` nem apague as linhas BENCH-01 dele (exige aval do dono). A partir de 04_backend: `pytest tests/test_relatorio_unicidade.py` duas vezes e `ruff check .`. Remova só o banco que você criou, derrube containers que subiu e nunca apague imagens. Registre em 00_docs/backlog-auto/relatorio-unicidade-skip.md. Não edite 00_docs/projeto/* nem BACKLOG.md; não faça push. Commit: `test(backend): reativa testes de unicidade de relatório (BL-13)` com rodapé `Refs BL-13`.
```

### T133 · Concluir as validações do E2E offline, lint e build do frontend que a T129 não terminou
- **Status:** done
- **Origem:** T129
- **Papel:** frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/e2e-offline-validacao-final.md, 00_docs/backlog-auto/e2e-offline-servidor.md
- **Doc:** 00_docs/backlog-auto/e2e-offline-validacao-final.md
- **Pronto:** O Doc registra comando, exit code e resumo final de: duas execuções seguidas do playwright.offline.config.ts, conferência da porta 3121 e de processos sobrantes entre e depois delas, npm run lint e npm run build. Cada item que não rodar aparece como 'não rodou', com o motivo.
- **Prompt:**
```text
Você é o engenheiro frontend (siga o .agent.md de frontend em .github/agents/). Leia antes 00_docs/backlog-auto/ci-e2e-configs-dedicados.md (§3.2 e §3.3) e 00_docs/backlog-auto/e2e-offline-servidor.md. A partir de 03_frontend/, rode UM comando de cada vez (este PC já ficou sem memória), em segundo plano e com log em arquivo na pasta temporária (não use pipe com tail, que perde a saída):
1. CI=1 E2E_OFFLINE_PORTA=3121 npx playwright test -c playwright.offline.config.ts
2. Confira com Get-NetTCPConnection -LocalPort 3121 se a porta ficou livre.
3. Repita o comando 1.
4. Confira se sobrou processo build-e-servir.mjs ou servir-out.mjs das suas próprias execuções. Encerre só os processos que você iniciou.
5. npm run lint
6. npm run build
Não altere código do produto nem configs. Se algo falhar por defeito real, descreva a causa e a correção proposta no Doc, sem corrigir. Escreva o resultado em 00_docs/backlog-auto/e2e-offline-validacao-final.md. Em e2e-offline-servidor.md, acrescente apenas uma nota curta apontando para o novo Doc, dizendo o que passou e o que continua pendente.
Pronto: o Doc traz comando, exit code e resumo de cada passo; o que não rodou está marcado como 'não rodou', com o motivo.
Siga a 'Regra de pronto' do BACKLOG.md. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md; propostas vão no Doc. Commit em Conventional Commits, ex.: 'docs(frontend): valida E2E offline (T129)' com rodapé 'Refs T129'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não crie pastas na raiz. Ninguém vai intervir.
```

---

## Bloco K — Pendências de retenção, segurança e suíte de testes

### T134 · Agendar no agente local o expurgo semanal da resposta da IA, desligado por padrão
- **Status:** done
- **Origem:** R-10
- **Papel:** devops
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 05_infra/local/, 05_infra/.env.example, 05_infra/README.md, 00_docs/backlog-auto/ia-expurgo-agendado.md
- **Doc:** 00_docs/backlog-auto/ia-expurgo-agendado.md
- **Pronto:** garra-agente.ps1 chama 'python -m app.scripts.limpar_chamadas_ia --aplicar' no máximo uma vez a cada 7 dias, somente quando uma variável nova de ativação estiver ligada (ausente ou vazia = não chama); a variável está no .env.example correspondente e no README; o parser do PowerShell não acusa erro; um teste da função com o executável substituído por stub cobre desligado, ligado, já executado na semana e falha (não grava a marca). O Doc registra os resultados.
- **Prompt:**
```text
Você é o engenheiro DevOps (siga o .agent.md de devops em .github/agents/). Contexto: 00_docs/backlog-auto/ia-retencao-chamadas.md criou 04_backend/app/scripts/limpar_chamadas_ia.py, que anula a coluna chamadas_ia.resposta vencida (dry-run por padrão; --aplicar grava) e propôs agendar semanalmente. O agendamento não existe (risco R-10 em 00_docs/projeto/riscos.md). Implemente em 05_infra/local/garra-agente.ps1 uma função no mesmo padrão de Invoke-BackupDiario (arquivo de marca com a data; a marca só é gravada se o código de saída for 0), que rode o script com o Python do venv, no diretório do backend, no máximo uma vez a cada 7 dias, e chame-a onde o backup diário é chamado. Como o expurgo é irreversível e a política de retenção ainda é proposta, ele deve ficar DESLIGADO por padrão: só roda com uma variável explícita (ex.: IA_EXPURGO_AGENDADO=true), documentada no .env.example que o agente local usa e em 05_infra/README.md. Falha no expurgo gera WARN e não derruba o agente; não registre segredos no log. Compatível com Windows PowerShell 5.1.
NÃO execute o expurgo contra nenhum banco, não rode o agente de verdade, não registre tarefa agendada e não altere o .env real. Valide com o parser do PowerShell e com um teste que extraia a função e use um stub no lugar do executável (arquivos temporários fora do repositório).
Pronto: função e chamada implementadas, variável documentada, cenários desligado/ligado/já executado/falha verificados e registrados em 00_docs/backlog-auto/ia-expurgo-agendado.md, com o passo manual que o dono precisa fazer para ligar.
Siga a 'Regra de pronto' do BACKLOG.md. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md; propostas vão no Doc. Commit ex.: 'feat(infra): agenda expurgo opcional da resposta da IA (R-10)' com rodapé 'Refs R-10'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não crie pastas na raiz. Não apague imagens Docker. Ninguém vai intervir.
```

### T135 · Resolver os xfail SEG-IA-01 e SEG-IA-04 da segurança da legenda IA
- **Status:** done
- **Origem:** T107
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_seguranca_legenda_ia.py, 04_backend/app/services/legenda_ia/, 00_docs/backlog-auto/seguranca-legenda-ia-xfail-final.md
- **Doc:** 00_docs/backlog-auto/seguranca-legenda-ia-xfail-final.md
- **Pronto:** test_seguranca_legenda_ia.py não tem mais xfail para SEG-IA-01 e SEG-IA-04 (os dois testes passam como testes normais); SEG-IA-06 continua xfail; os três arquivos de legenda IA (endpoints, segurança, aprovação) passam duas vezes seguidas e 'ruff check .' está limpo; o Doc explica a causa de cada xfail.
- **Prompt:**
```text
Você é o engenheiro backend (siga o .agent.md de backend em .github/agents/). Em 04_backend/tests/test_seguranca_legenda_ia.py restam três xfail(strict=True): SEG-IA-01 (limite de taxa em /legenda-ia/gerar), SEG-IA-04 (saída longa do LLM) e SEG-IA-06 (auxiliar remove foto aprovada). O limite e o saneamento já foram implementados (00_docs/backlog-auto/legenda-ia-limites.md, DEC-42 itens C e D em 00_docs/projeto/decisoes.md, código em app/services/legenda_ia/limites.py e saneamento.py), mas os testes ainda falham. Leia também 00_docs/backlog-auto/seguranca-legenda-ia.md, seguranca-legenda-ia-xfail-T107.md e legenda-ia-testes-validacao.md.
Primeiro descubra por que cada um dos dois falha (rode com --runxfail): configuração de limite nas fixtures, contador reiniciado entre requisições, ou lacuna real (ex.: o teste exige alertas_ia com no máximo 50 itens e o cliente falso devolve 500). Corrija a causa: se for lacuna de produto, corrija em app/services/legenda_ia/ no escopo da DEC-42; se for do teste ou da fixture, ajuste o teste sem enfraquecer a asserção. Remova a marca só dos testes que passarem. NÃO mexa no SEG-IA-06: é decisão de negócio. Se uma correção exigir decisão do dono, mantenha o xfail e registre a proposta no Doc.
Ambiente: pytest a partir de 04_backend/ com o PostgreSQL e o MinIO de 05_infra/docker-compose.yml (localhost:5433), em banco descartável, um arquivo por vez (o PC já ficou sem memória). Remova o banco descartável ao terminar; não apague imagens Docker. Se o banco não estiver no ar, registre que não rodou em vez de inventar resultado. Antes de commitar rode 'ruff check .' e os testes afetados. Variável de ambiente nova entra no .env.example (se for necessária, registre-a no Doc).
Pronto: os dois testes passam sem xfail, os três arquivos de legenda IA passam duas vezes, ruff limpo, e o Doc 00_docs/backlog-auto/seguranca-legenda-ia-xfail-final.md traz a causa, a mudança e as saídas.
Siga a 'Regra de pronto' do BACKLOG.md. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md. Commit ex.: 'fix(backend): fecha lacunas SEG-IA-01 e SEG-IA-04 (T107)' com rodapé 'Refs T107'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não altere nada de MinIO no CI ou em imagens. Ninguém vai intervir.
```

### T136 · Rodar a suíte completa do backend em fatias e consolidar as falhas
- **Status:** done
- **Origem:** R-11
- **Papel:** backend
- **Depende:** T135
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/suite-completa-backend.md
- **Doc:** 00_docs/backlog-auto/suite-completa-backend.md
- **Pronto:** O Doc lista todos os arquivos 04_backend/tests/test_*.py com passed/failed/errors/skipped/xfailed ou 'não rodou' com motivo, os totais, o total coletado por --collect-only, a causa de cada falha (produto, teste ou ambiente) e o resultado de 'ruff check .'.
- **Prompt:**
```text
Você é o engenheiro backend (siga o .agent.md de backend em .github/agents/). A suíte completa do pytest nunca terminou numa rodada recente neste PC por falta de memória (ver 00_docs/backlog-auto/validacao-banco-t118-t119.md e riscos R-11/R-14 em 00_docs/projeto/riscos.md). Rode-a em fatias: um processo pytest por arquivo de 04_backend/tests/, em sequência, nunca em paralelo, a partir de 04_backend/, com 'python -m pytest tests/<arquivo> -q -p no:cacheprovider' e log em arquivo temporário fora do repositório. Use o PostgreSQL e o MinIO de 05_infra/docker-compose.yml (localhost:5433) em um banco descartável próprio (crie, aplique 'alembic upgrade head' e remova ao terminar). Não altere o banco de desenvolvimento. Se o banco não estiver no ar, registre que não rodou em vez de inventar resultado.
Testes que dependem de WeasyPrint falham no Windows por falta de libpango: se houver um container de backend utilizável, rode esses arquivos nele, um por vez, e derrube o container descartável ao final; senão, marque como 'não rodou (ambiente)'. Não apague imagens Docker (nada de docker image prune / system prune) e não altere nada de MinIO no CI ou nas imagens.
Esta tarefa é de medição: não altere código nem testes. Para cada falha, registre o teste, o erro essencial, a classificação (produto, teste ou ambiente) e a correção proposta.
Pronto: 00_docs/backlog-auto/suite-completa-backend.md cobre 100% dos arquivos de teste, com contagens, totais, falhas classificadas, resultado de 'ruff check .' e o que não rodou.
Siga a 'Regra de pronto' do BACKLOG.md. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md. Commit ex.: 'docs(backend): registra suíte completa em fatias (R-11)' com rodapé 'Refs R-11'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não crie pastas na raiz. Ninguém vai intervir.
```

---

## Bloco L — Validações finais e proteção da legenda aprovada

### T137 · Corrigir a falha de event loop em test_fotos_storage_key_unico.py
- **Status:** done
- **Origem:** T136
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_fotos_storage_key_unico.py, 04_backend/tests/test_fotos.py, 00_docs/backlog-auto/fotos-event-loop-teste.md
- **Doc:** 00_docs/backlog-auto/fotos-event-loop-teste.md
- **Pronto:** pytest tests/test_fotos.py tests/test_fotos_storage_key_unico.py tests/test_fotos_lacunas.py passa sem falha nem erro em duas execuções seguidas, na mesma sessão de pytest; ruff check . limpo; Doc registra causa confirmada, versões de pytest e pytest-asyncio usadas e a saída.
- **Prompt:**
```text
Contexto: em 00_docs/backlog-auto/suite-completa-backend.md (falha 1), o teste 04_backend/tests/test_fotos_storage_key_unico.py::test_banco_rejeita_storage_key_duplicada falha com 'RuntimeError: There is no current event loop in thread MainThread'. Causa provável, ainda não confirmada: o teste síncrono anterior chama _cleanup_foto (04_backend/tests/test_fotos.py), que usa asyncio.run e remove o event loop de sessão do pytest-asyncio. O mesmo padrão foi corrigido antes: leia 00_docs/backlog-auto/validacao-banco-t118-t119.md (defeito 2).

Faça: (1) reproduza a falha rodando o arquivo inteiro e depois só o teste assíncrono, para confirmar a causa; (2) corrija só código de teste, usando o loop de sessão (por exemplo, fixture assíncrona com await) em vez de asyncio.run, sem skip nem xfail e sem enfraquecer as asserções; _cleanup_foto é importado por outros testes, então procure todos os usos antes de mudar a assinatura e, se mudar, mantenha-os funcionando (se precisar editar arquivo fora do campo Toca, prefira uma solução que não exija isso); (3) se existir a imagem local garra-t122-backend:latest (pytest-asyncio 1.4.1), valide também nela com o repositório montado somente leitura na rede garra-net; se não der, registre que não rodou.

Ambiente: PostgreSQL e MinIO de 05_infra/docker-compose.yml (localhost:5433); comandos a partir de 04_backend com o venv 04_backend/.venv; banco garra_engenharia_test com alembic upgrade head, nunca o garra_engenharia. O venv do host pode estar fora do requirements.txt: registre as versões usadas. Se os serviços não estiverem no ar, registre que não rodou em vez de inventar resultado. Um pytest por vez (o PC já ficou sem memória); derrube containers descartáveis ao terminar e nunca apague imagens Docker.

Siga a 'Regra de pronto' do BACKLOG.md. Registre no Doc 00_docs/backlog-auto/fotos-event-loop-teste.md. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md. Commit em Conventional Commits, ex.: 'test(backend): corrige event loop na limpeza dos testes de fotos (T136)' com rodapé 'Refs T136'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não crie pastas na raiz. Ninguém vai intervir.
```

### T138 · Concluir E2E offline (duas execuções), lint e build que a T133 não terminou
- **Status:** done
- **Origem:** T133
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/playwright.offline.config.ts, 03_frontend/e2e/offline-dec26.spec.ts, 03_frontend/e2e/build-e-servir.mjs, 03_frontend/e2e/README.md, 00_docs/backlog-auto/e2e-offline-conclusao.md
- **Doc:** 00_docs/backlog-auto/e2e-offline-conclusao.md
- **Pronto:** Duas execuções seguidas de playwright.offline.config.ts com CI=1 terminam com exit 0 na mesma porta, a porta fica livre entre elas, npm run lint e npm run build saem com exit 0, e o Doc traz o resumo e o exit code de cada passo. Se algum passo não rodar, o Doc diz qual, por quê e a memória livre medida.
- **Prompt:**
```text
Contexto: leia 00_docs/backlog-auto/e2e-offline-validacao-final.md (seções 2 a 5), 00_docs/backlog-auto/e2e-offline-servidor.md e DEC-65 em 00_docs/projeto/decisoes.md. A validação do E2E offline não terminou por falta de memória e por porta ocupada por processo de outra sessão; lint e build não rodaram.

Faça, a partir de 03_frontend, um comando por vez e com a saída em arquivo de log fora do repositório: (0) meça a memória física livre e rode npm ci se não houver node_modules; (1) escolha uma porta livre (confira com Get-NetTCPConnection) e rode CI=1 E2E_OFFLINE_PORTA=<porta> npx playwright test -c playwright.offline.config.ts; (2) confira que a porta ficou livre e repita o mesmo comando; (3) confira que não sobrou build-e-servir.mjs nem servir-out.mjs do SEU run; (4) npm run lint; (5) npm run build. Não encerre processos de outras sessões ou worktrees: só os que o seu próprio run criou, identificados por PID e linha de comando.

Só altere config, spec ou script se um passo falhar por defeito deles; nunca desative nem enfraqueça teste. Acrescente em 03_frontend/e2e/README.md que worktree novo precisa de npm ci e como usar E2E_OFFLINE_PORTA. Se a memória não permitir, registre o que não rodou em vez de inventar resultado.

Siga a 'Regra de pronto' do BACKLOG.md. Registre em 00_docs/backlog-auto/e2e-offline-conclusao.md. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md. Commit em Conventional Commits, ex.: 'docs(frontend): conclui validação do E2E offline (T133)' com rodapé 'Refs T133'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não crie pastas na raiz. Ninguém vai intervir.
```

### T139 · SEG-IA-06: auxiliar não remove foto com legenda IA aprovada
- **Status:** done
- **Origem:** SEG-IA-06
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/foto_service.py, 04_backend/app/api/v1/fotos.py, 04_backend/tests/test_seguranca_legenda_ia.py, 00_docs/backlog-auto/seg-ia-06-remocao-foto-aprovada.md
- **Doc:** 00_docs/backlog-auto/seg-ia-06-remocao-foto-aprovada.md
- **Pronto:** DELETE /api/v1/fotos/{id} por auxiliar em foto com status_validacao_ia='aprovada' devolve 403 (RFC 7807) sem apagar registro nem objeto; auditor remove normalmente; auxiliar remove foto não aprovada; a remoção de foto aprovada gera log com ids da foto e do usuário; o xfail SEG-IA-06 vira teste normal; pytest de test_seguranca_legenda_ia.py e test_fotos.py passa e ruff check . fica limpo.
- **Prompt:**
```text
Contexto: o achado SEG-IA-06 (00_docs/backlog-auto/seguranca-legenda-ia.md) diz que o auxiliar remove foto com legenda IA já aprovada, sem bloqueio nem registro. O teste 04_backend/tests/test_seguranca_legenda_ia.py::test_auxiliar_nao_remove_foto_com_legenda_aprovada está xfail(strict=True) e aceita 403 ou 409. A rota é remover_foto em 04_backend/app/api/v1/fotos.py (require_equipe) e a regra fica em remover() de 04_backend/app/services/foto_service.py. Siga .github/agents (arquivo .agent.md de backend) e leia DEC-42 em 00_docs/projeto/decisoes.md.

Faça: (1) em remover(), quando a foto tiver status_validacao_ia='aprovada' e o usuário não for auditor, levante o erro de domínio que produz 403, ANTES de storage.delete e do delete no banco; use os erros e o formato RFC 7807 já existentes em app/core; (2) auditor continua removendo; registre em log (logger do projeto) a remoção de foto aprovada, só com id da foto e id do usuário, sem dado pessoal; (3) procure outros chamadores de foto_service.remover e outros caminhos que apaguem a foto (por exemplo cascata ao excluir ocorrência ou visita) e documente-os no Doc, sem ampliar o escopo; (4) remova o xfail do SEG-IA-06 e acrescente testes: 403 mantém registro e objeto, auditor remove (204), auxiliar remove foto em rascunho (204). Sem migration. Registre no Doc, como decisão proposta, que a remoção de foto aprovada passa a exigir auditor. O frontend é tratado em outra tarefa: não o altere.

Ambiente: PostgreSQL e MinIO de 05_infra/docker-compose.yml (localhost:5433); a partir de 04_backend com o venv .venv; banco garra_engenharia_test com alembic upgrade head. Se não estiverem no ar, registre que não rodou. Um pytest por vez; nunca apague imagens Docker.

Siga a 'Regra de pronto' do BACKLOG.md. Registre em 00_docs/backlog-auto/seg-ia-06-remocao-foto-aprovada.md. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md. Commit em Conventional Commits, ex.: 'fix(backend): exige auditor para remover foto com legenda aprovada (SEG-IA-06)' com rodapé 'Refs SEG-IA-06'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não crie pastas na raiz. Ninguém vai intervir.
```

### T140 · Card da foto: avisar que editar desfaz a aprovação e bloquear remoção pelo auxiliar
- **Status:** done
- **Origem:** T34
- **Papel:** Engenheiro Frontend
- **Depende:** T139, T138
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/components/foto-upload.tsx, 03_frontend/e2e/legenda-card-aprovada.spec.ts, 00_docs/backlog-auto/legenda-card-aprovada.md
- **Doc:** 00_docs/backlog-auto/legenda-card-aprovada.md
- **Pronto:** Spec novo com API mockada passa e cobre: aviso visível em foto aprovada antes de editar; após salvar a legenda pelo card, com resposta 'rascunho', aparece o aviso de aprovação desfeita; auxiliar não consegue acionar Remover em foto aprovada e vê o motivo; auditor consegue. npm run lint e npm run build passam.
- **Prompt:**
```text
Contexto: o campo 'Legenda da foto' do card em 03_frontend/components/foto-upload.tsx é uma segunda porta de edição da legenda, sem o aviso que o painel de legenda IA já dá (lacuna registrada na T34, ver 00_docs/backlog-auto/legenda-ia-aprovacao-frontend.md). O backend desfaz a aprovação quando a legenda muda (DEC-42 B), mas a função updateLegenda não avisa. Além disso, o backend passou a recusar com 403 a remoção, por auxiliar, de foto com status_validacao_ia='aprovada' (leia 00_docs/backlog-auto/seg-ia-06-remocao-foto-aprovada.md). Siga o .agent.md de frontend em .github/agents.

Faça: (1) em foto aprovada, mostre no card um texto curto, ligado ao input por aria-describedby, dizendo que editar desfaz a aprovação; (2) em updateLegenda, quando a foto estava 'aprovada' e a resposta veio 'rascunho', use o mesmo aviso (setAvisoLegenda) do caminho da anotação, sem duplicar o texto no código; (3) para perfil auxiliar (useUsuarioAtual), desabilite o botão Remover em foto aprovada e explique em texto visível ou acessível que só o auditor remove; (4) crie 03_frontend/e2e/legenda-card-aprovada.spec.ts com API mockada, reaproveitando o padrão de e2e/legenda-ia-aprovacao.spec.ts. Preserve o modo leitura (bloquearEscrita). Não altere o backend.

Validação a partir de 03_frontend, um comando por vez (o PC já ficou sem memória): npm ci se necessário, npx playwright test e2e/legenda-card-aprovada.spec.ts e2e/legenda-ia-aprovacao.spec.ts e2e/anotacao-legenda-ia.spec.ts, depois npm run lint e npm run build. Se algo não puder rodar, registre no Doc.

Siga a 'Regra de pronto' do BACKLOG.md. Registre em 00_docs/backlog-auto/legenda-card-aprovada.md. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md. Commit em Conventional Commits, ex.: 'fix(frontend): avisa e protege legenda aprovada no card da foto (T34)' com rodapé 'Refs T34'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não crie pastas na raiz. Ninguém vai intervir.
```

### T141 · Rodar os 18 arquivos de teste restantes do backend e a passada em container (WeasyPrint)
- **Status:** done
- **Origem:** T136
- **Papel:** Engenheiro Backend
- **Depende:** T137, T139
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/suite-completa-backend-conclusao.md
- **Doc:** 00_docs/backlog-auto/suite-completa-backend-conclusao.md
- **Pronto:** Doc com uma linha por arquivo para os 18 que faltavam, mais test_rfo_contexto.py e os 5 arquivos com testes pulados em container (passed, failed, errors, skipped); cada falha classificada em produto, teste ou ambiente; banco e bucket descartáveis removidos; arquivos não executados listados com o motivo.
- **Prompt:**
```text
Contexto: leia 00_docs/backlog-auto/suite-completa-backend.md. Só 60 dos 78 arquivos de teste rodaram; a seção 'Não rodou' lista os 18 restantes e a seção 'Para concluir' o procedimento. Esta é uma tarefa de medição: não altere código nem testes.

Faça: (1) meça a memória livre; (2) crie banco e bucket descartáveis nos serviços de 05_infra/docker-compose.yml (PostgreSQL localhost:5433 e MinIO) e rode alembic upgrade head neles; não use o banco garra_engenharia; leia de 05_infra/.env só as credenciais necessárias, sem imprimi-las e sem carregar a chave da DeepSeek; (3) a partir de 04_backend, rode um processo pytest por arquivo, em sequência, com log fora do repositório: python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short; (4) em container com a imagem de dev já existente (por exemplo garra-t122-backend:latest, na rede garra-net, repositório montado somente leitura porque há testes que leem 00_docs/), rode test_rfo_contexto.py, os 5 arquivos com testes pulados e os que, dos 18, falharem ou pularem por WeasyPrint; (5) rode ruff check . em 04_backend; (6) remova só o banco, o bucket e os containers que você criou. Nunca apague imagens Docker nem use prune. Se faltar memória, pare, registre o que não rodou e não invente totais. Não some resultados de versões diferentes sem dizer qual ambiente produziu cada número.

Siga a 'Regra de pronto' do BACKLOG.md. Registre em 00_docs/backlog-auto/suite-completa-backend-conclusao.md, com propostas de correção para as falhas encontradas. Não edite backlog-tarefas.md, backlog-kanban.md, status.md, decisoes.md nem riscos.md. Commit em Conventional Commits, ex.: 'docs(backend): conclui a suíte em fatias (T136)' com rodapé 'Refs T136'. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Nunca commite .env ou segredos. Não crie pastas na raiz. Ninguém vai intervir.
```

---

## Bloco M — Fragilidades de teste, legenda aprovada e E2E offline

### T142 · Corrigir test_gabarito.py e test_rfo_contexto.py e medir test_cors_render.py
- **Status:** done
- **Origem:** T141
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_gabarito.py, 04_backend/tests/test_rfo_contexto.py, 00_docs/backlog-auto/testes-fragilidades-gabarito-rfo.md
- **Doc:** 00_docs/backlog-auto/testes-fragilidades-gabarito-rfo.md
- **Pronto:** test_gabarito.py passa mesmo com um sistema predial extra no banco de teste (criado e removido pelo próprio teste); test_rfo_contexto.py é coletado no Windows sem Pango, com skip só nos testes que renderizam; test_cors_render.py executado e resultado registrado; `ruff check .` limpo; Doc com comandos e saída.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (inclusive `git merge --ff-only main` antes de tudo e banco `garra_engenharia_test` com `alembic upgrade head`) e as instruções do agente backend em .github/agents/. Não edite o BACKLOG.md nem os documentos de gestão de 00_docs/projeto/. Nunca faça push nem toque nas branches main_back, main_front, staging_back e staging_front. Ninguém vai intervir.

Contexto: leia 00_docs/backlog-auto/suite-completa-backend-conclusao.md, seção "Falhas e propostas de correção".
1. Em 04_backend/tests/test_gabarito.py, o teste `test_endpoint_sistemas_prediais_lista_15_com_subsistemas` exige que a tabela inteira tenha 15 sistemas e falha com resíduo de outros testes. Passe a verificar que os 15 sistemas do gabarito (nomes devolvidos por `parse_gabarito`) estão presentes e têm subsistemas, ignorando os demais. Prove com um caso em que um sistema extra é criado e removido pelo próprio teste. Não apague dados preexistentes do banco.
2. 04_backend/tests/test_rfo_contexto.py dá erro de coleta no Windows (`OSError: cannot load library 'libpango-1.0-0'`) porque o import no topo puxa o WeasyPrint. Faça os testes que não renderizam rodarem no host e os que renderizam darem skip, seguindo o padrão de tests/test_ltip_pipeline.py. Se a correção exigir mudar código de app/, não mude: use skip no teste e registre a proposta no Doc.
3. Rode tests/test_cors_render.py, que entrou depois da última medição, e registre o resultado. Se falhar, registre a causa sem alterar código de produção.

Precisa do PostgreSQL de 05_infra/docker-compose.yml (localhost:5433; usar POSTGRES_HOST=127.0.0.1 evita lentidão no Windows). Se não estiver no ar, registre que não rodou. Rode um arquivo de pytest por vez (o PC já ficou sem memória), a partir de 04_backend, e `ruff check .`. Derrube containers descartáveis que criar; nunca apague imagens Docker. Não commite .env. Registre fatos, comandos e saída em 00_docs/backlog-auto/testes-fragilidades-gabarito-rfo.md. Commit em Conventional Commits, ex.: `test(backend): ... (R-14)` com rodapé `Refs T141`.
```

### T143 · Usar 127.0.0.1 no .env.example e investigar o RuntimeWarning de corrotina nos testes
- **Status:** done
- **Origem:** T141
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/.env.example, 04_backend/tests/test_golive_boot.py, 04_backend/tests/test_seguranca.py, 00_docs/backlog-auto/env-localhost-runtimewarning.md
- **Doc:** 00_docs/backlog-auto/env-localhost-runtimewarning.md
- **Pronto:** POSTGRES_HOST e MINIO_HOST do 04_backend/.env.example em 127.0.0.1 com comentário do motivo (ou justificativa no Doc se algum consumidor do arquivo quebrar); origem do `RuntimeWarning ... never awaited` identificada; se a causa for de teste, os dois arquivos passam com `-W error::RuntimeWarning`; se for de produto, está descrita no Doc com proposta; `ruff check .` limpo.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (inclusive `git merge --ff-only main` antes de tudo e banco `garra_engenharia_test` com `alembic upgrade head`) e as instruções do agente backend em .github/agents/. Não edite o BACKLOG.md nem os documentos de gestão de 00_docs/projeto/. Nunca faça push nem toque nas branches main_back, main_front, staging_back e staging_front. Ninguém vai intervir.

Contexto: leia 00_docs/backlog-auto/suite-completa-backend-conclusao.md (seções "Memória e interrupções", "Falhas e propostas de correção" item 3 e "Avisos sem falha").
1. No Windows, conectar por `localhost` custou 2,2 s contra 0,17 s por `127.0.0.1`. Em 04_backend/.env.example, troque POSTGRES_HOST e MINIO_HOST para 127.0.0.1 e comente o motivo. Antes, confira com busca quem lê esse arquivo (compose, CI, scripts, testes) para não quebrar uso dentro de containers; esses consumidores não devem ser alterados. Nunca leia para exibir nem commite arquivos .env reais.
2. tests/test_golive_boot.py e tests/test_seguranca.py passam mas emitem `RuntimeWarning: coroutine ... was never awaited`. Reproduza (por exemplo com `-W error::RuntimeWarning` e PYTHONTRACEMALLOC=10), identifique a origem e, se for mock ou fixture de teste, corrija nesses dois arquivos. Se a origem for código de app/, não altere: descreva no Doc e proponha a correção.

Precisa do PostgreSQL de 05_infra/docker-compose.yml (localhost:5433). Se não estiver no ar, registre que não rodou. Rode um arquivo de pytest por vez, a partir de 04_backend, e `ruff check .`. Nunca apague imagens Docker. Registre fatos, comandos e saída em 00_docs/backlog-auto/env-localhost-runtimewarning.md. Commit em Conventional Commits, ex.: `test(backend): ... (R-14)` com rodapé `Refs T141`.
```

### T144 · Painel de legenda IA acompanha a edição feita no card e não regrava texto antigo
- **Status:** done
- **Origem:** R-30
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/components/legenda-ia-painel.tsx, 03_frontend/components/foto-upload.tsx, 03_frontend/e2e/legenda-painel-sincronia.spec.ts, 00_docs/backlog-auto/legenda-painel-sincronia.md
- **Doc:** 00_docs/backlog-auto/legenda-painel-sincronia.md
- **Pronto:** Teste Playwright novo com API mockada: com o painel de IA aberto, editar a legenda no card atualiza o painel (ou o bloqueia com aviso), e aprovar não envia o texto antigo (corpo do PUT verificado); o teste falha sem a correção; specs de legenda IA existentes passam; `npm run lint` e `npm run build` verdes.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (inclusive `git merge --ff-only main` antes de tudo) e as instruções do agente frontend em .github/agents/. Não edite o BACKLOG.md nem os documentos de gestão de 00_docs/projeto/. Nunca faça push nem toque nas branches main_back, main_front, staging_back e staging_front. Ninguém vai intervir.

Contexto: o risco R-30 em 00_docs/projeto/riscos.md registra, por leitura de código (não executado), que o painel de IA aberto (03_frontend/components/legenda-ia-painel.tsx) não acompanha a edição da legenda feita no card (03_frontend/components/foto-upload.tsx), e o auditor pode gravar o texto antigo por cima. Leia também 00_docs/backlog-auto/legenda-card-aprovada.md. Primeiro reproduza com um teste Playwright novo em 03_frontend/e2e/legenda-painel-sincronia.spec.ts (API mockada, no padrão de e2e/legenda-card-aprovada.spec.ts). Depois corrija: quando a foto mudar fora do painel, ele deve refletir o texto e o status atuais; se houver rascunho digitado e não salvo no painel, não o descarte em silêncio, avise o usuário. Preserve a regra DEC-42: só o auditor aprova e editar legenda aprovada volta a rascunho. Não altere o backend nem a DEC-69. Se o defeito não se reproduzir, registre a evidência no Doc e entregue só o teste.

A partir de 03_frontend: `npm ci` se não houver node_modules, o spec novo, os specs legenda-ia*.spec.ts, anotacao-legenda-ia.spec.ts e legenda-card-aprovada.spec.ts, `npm run lint` e `npm run build`, um comando por vez (o PC já ficou sem memória). C:\Windows\System32 não está no PATH desta máquina, e o Playwright não encerra o servidor: acrescente-o só no PATH da própria sessão. Não encerre processos de outras sessões. Se uma validação não puder rodar, registre. Registre fatos, comandos e saída em 00_docs/backlog-auto/legenda-painel-sincronia.md. Commit em Conventional Commits, ex.: `fix(frontend): ... (RF-15)` com rodapé `Refs R-30`.
```

### T145 · Trava de linha entre aprovar a legenda e remover a foto
- **Status:** done
- **Origem:** R-30
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/foto_service.py, 04_backend/app/repositories/foto_repository.py, 04_backend/tests/test_foto_aprovacao_concorrencia.py, 00_docs/backlog-auto/foto-aprovacao-trava-linha.md
- **Doc:** 00_docs/backlog-auto/foto-aprovacao-trava-linha.md
- **Pronto:** Teste novo com duas sessões reais no PostgreSQL: com uma aprovação em andamento, a remoção pelo auxiliar espera e recebe 403 (registro e objeto preservados); o teste falha sem a trava e passa duas vezes seguidas com ela; test_fotos.py, test_legenda_ia_aprovacao.py e test_seguranca_legenda_ia.py passam; `ruff check .` limpo.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (inclusive `git merge --ff-only main` antes de tudo e banco `garra_engenharia_test` com `alembic upgrade head`) e as instruções do agente backend em .github/agents/. Não edite o BACKLOG.md nem os documentos de gestão de 00_docs/projeto/. Nunca faça push nem toque nas branches main_back, main_front, staging_back e staging_front. Ninguém vai intervir.

Contexto: o risco R-30 (00_docs/projeto/riscos.md) aponta que não há trava de linha entre aprovar e remover uma foto. Em 04_backend/app/services/foto_service.py, `remover` lê `status_validacao_ia`, decide se exige auditor (DEC-69, ainda proposta) e depois apaga o objeto do storage e o registro; `atualizar` aprova a legenda sem trava. Uma aprovação concorrente pode ocorrer entre a leitura e a exclusão. Adicione em 04_backend/app/repositories/foto_repository.py uma leitura com `SELECT ... FOR UPDATE` e use-a em `remover` e em `atualizar` (confira o carregamento de relações para o FOR UPDATE não falhar e se a identidade já carregada na sessão é atualizada). A recusa 403 deve continuar acontecendo antes de qualquer efeito no storage. Não mantenha trava durante chamada ao provedor de IA: `gerar_legenda_ia` fica fora do escopo; se houver corrida ali, só registre no Doc. Não mude regra de negócio nem trate a exclusão de ocorrência (depende do dono). Sem migration.

Crie 04_backend/tests/test_foto_aprovacao_concorrencia.py com duas sessões independentes e storage falso, com tempo limite para não travar a suíte, limpando só o que o teste criar. Precisa do PostgreSQL de 05_infra/docker-compose.yml (localhost:5433; POSTGRES_HOST=127.0.0.1 evita lentidão). Se não estiver no ar, registre que não rodou. Rode um arquivo de pytest por vez, a partir de 04_backend, e `ruff check .`. Nunca apague imagens Docker. Registre fatos, comandos e saída em 00_docs/backlog-auto/foto-aprovacao-trava-linha.md. Commit em Conventional Commits, ex.: `fix(backend): ... (RN-16)` com rodapé `Refs R-30`.
```

### T146 · Rodar o E2E offline duas vezes seguidas com System32 no PATH da sessão
- **Status:** done
- **Origem:** R-31
- **Papel:** Engenheiro Frontend
- **Depende:** T144
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/e2e/README.md, 03_frontend/e2e/build-e-servir.mjs, 03_frontend/playwright.offline.config.ts, 00_docs/backlog-auto/e2e-offline-duas-execucoes.md
- **Doc:** 00_docs/backlog-auto/e2e-offline-duas-execucoes.md
- **Pronto:** Duas execuções seguidas de playwright.offline.config.ts na mesma porta livre, ambas com exit code 0 registrado, porta livre depois de cada uma e nenhum processo órfão do próprio run; `npm run lint` e `npm run build` verdes. Se a memória ou outro fator impedir, o Doc registra o ponto exato, a memória livre e a saída, declarando a validação como não concluída.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (inclusive `git merge --ff-only main` antes de tudo) e as instruções do agente frontend em .github/agents/. Não edite o BACKLOG.md nem os documentos de gestão de 00_docs/projeto/. Nunca faça push nem toque nas branches main_back, main_front, staging_back e staging_front. Ninguém vai intervir.

Contexto: leia 00_docs/backlog-auto/e2e-offline-conclusao.md. O E2E offline passou uma vez (2/2), mas o runner não encerrava porque C:\Windows\System32 não está no PATH e o Playwright não acha `taskkill`; a 2ª execução seguida nunca rodou (DEC-65). Acrescente System32 só ao PATH da própria sessão (PowerShell: `$env:PATH += ';C:\Windows\System32'`), sem alterar variáveis de usuário ou de máquina, e confirme que `taskkill /?` responde.

A partir de 03_frontend: `npm ci` se não houver node_modules; escolha uma porta sem listeners; rode `npx playwright test -c playwright.offline.config.ts` com CI=1 e E2E_OFFLINE_PORTA=<porta> duas vezes seguidas, anotando exit code, duração, porta antes e depois e processos da árvore do run. Depois `npm run lint` e `npm run build`, um comando por vez (o PC já ficou sem memória: meça a memória livre antes). Encerre apenas processos iniciados pelo seu run, conferindo linha de comando e PID pai; processos de outras sessões só são listados. Só altere config ou script se a falha for deles e não do ambiente; atualize 03_frontend/e2e/README.md com o passo do PATH que funcionou. Se um comando for interrompido por memória, não o repita em laço: registre. Registre fatos, comandos e saída em 00_docs/backlog-auto/e2e-offline-duas-execucoes.md, propondo ali a atualização de R-31 e DEC-65. Commit em Conventional Commits, ex.: `docs(frontend): ... (DEC-65)` com rodapé `Refs R-31`.
```

---

## Bloco N — Corridas de legenda IA e pendências de relatório

### T147 · Import preguiçoso do WeasyPrint no RFO e limpeza robusta da fixture da Cautelar
- **Status:** done
- **Origem:** T142
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/services/report_generator/rfo_pipeline.py, 04_backend/tests/test_rfo_contexto.py, 04_backend/tests/test_vistoria_cautelar_contexto.py, 00_docs/backlog-auto/rfo-weasyprint-fixture-cautelar.md
- **Doc:** 00_docs/backlog-auto/rfo-weasyprint-fixture-cautelar.md
- **Pronto:** rfo_pipeline.py não importa weasyprint no topo; os testes de HTML de test_rfo_contexto.py rodam no host Windows sem skip por GTK; a fixture de test_vistoria_cautelar_contexto.py não deixa sistemas prediais residuais mesmo com falha no teste ou resíduo de execução anterior; os dois arquivos passam duas vezes seguidas e test_gabarito.py passa depois deles; ruff limpo; Doc com comandos e saídas.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main`). Leia a 'Regra de pronto' do BACKLOG.md e as propostas P1 e P3 de 00_docs/backlog-auto/testes-fragilidades-gabarito-rfo.md.

1. Em 04_backend/app/services/report_generator/rfo_pipeline.py, tire `from weasyprint import HTML` do topo e importe dentro da função que gera o PDF, como já fazem ltip_pipeline.py e rfip_pipeline.py. Procure testes que façam monkeypatch de `rfo_pipeline.HTML` e ajuste-os se houver (se estiverem fora do `toca`, registre no Doc). Em 04_backend/tests/test_rfo_contexto.py, remova o skip que só existia por causa desse import; o que gera PDF de fato continua pulado sem GTK.
2. Em 04_backend/tests/test_vistoria_cautelar_contexto.py, faça a fixture limpar tudo o que cria (inclusive sistemas prediais e subsistemas) em teardown que rode mesmo com falha, e tolerar resíduo de uma execução interrompida, apagando só registros criados pelo próprio arquivo de teste. Nunca apague dados que não sejam dele.

Testes: PostgreSQL de 05_infra/docker-compose.yml (127.0.0.1:5433), banco isolado `garra_engenharia_test` (`$env:POSTGRES_DB='garra_engenharia_test'`, POSTGRES_HOST=127.0.0.1, POSTGRES_PORT=5433), `alembic upgrade head`, venv 04_backend/.venv. Rode a partir de 04_backend, um arquivo por vez (o PC já ficou sem memória): os dois arquivos duas vezes, depois tests/test_gabarito.py, e `ruff check .`. Se o banco não estiver no ar, registre que não rodou. Siga a 'Regra de pronto' do BACKLOG.md e registre fatos, comandos e saídas em 00_docs/backlog-auto/rfo-weasyprint-fixture-cautelar.md. Não edite 00_docs/projeto/ nem BACKLOG.md; não altere 01_output-context/. Não apague imagens Docker; derrube só os containers descartáveis que você criar. Commit: `fix(backend): import preguiçoso do WeasyPrint no RFO e limpeza de fixture (T142)` com `Refs T142`. Não faça push nem toque em main_back, main_front, staging_back, staging_front.
```

### T148 · Reduzir as fotos embutidas no DOCX do RFIP, da Vistoria Cautelar e da Residencial
- **Status:** done
- **Origem:** T56
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/rfip_pipeline.py, 04_backend/app/services/report_generator/vistoria_cautelar_pipeline.py, 04_backend/app/services/report_generator/vistoria_residencial_pipeline.py, 04_backend/tests/test_docx_fotos_reduzidas.py, 00_docs/backlog-auto/docx-fotos-reduzidas.md
- **Doc:** 00_docs/backlog-auto/docx-fotos-reduzidas.md
- **Pronto:** gerar_docx dos três pipelines embute fotos com lado maior de no máximo 640 px (assinaturas intocadas), com a mesma largura no documento; teste novo abre cada DOCX e confere as dimensões em word/media e o tratamento de foto ausente; testes existentes dos três pipelines e ruff passam; Doc registra o tamanho do DOCX antes e depois.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main`). Leia a 'Regra de pronto' do BACKLOG.md e 00_docs/backlog-auto/ltip-docx-fotos.md (a redução foi feita só no LTIP e os demais ficaram para tarefa própria).

Em 04_backend/app/services/report_generator/, reutilize `reduzir_foto_docx` de ltip_pipeline.py (importe; não altere ltip_pipeline.py) para as FOTOS embutidas no DOCX em rfip_pipeline.py, vistoria_cautelar_pipeline.py e vistoria_residencial_pipeline.py. Veja como o LTIP trata imagem inválida e ausente e mantenha o comportamento atual de cada pipeline nesses casos. Não reduza assinaturas nem logos (PNG com transparência), não mude a largura em Mm, o PDF, os templates nem o RFO. Se o RFIP já herdar a redução, registre isso e não duplique. DOCX e PDF continuam derivando do mesmo layout.json (DEC-25).

Crie 04_backend/tests/test_docx_fotos_reduzidas.py com imagens sintéticas grandes (sem banco e sem rede). A partir de 04_backend, com o venv 04_backend/.venv, rode um por vez: o teste novo, tests/test_rfip_pipeline.py, tests/test_vistoria_cautelar_pipeline.py, tests/test_vistoria_residencial_pipeline.py e `ruff check .`; se algum exigir o PostgreSQL (localhost:5433) e ele não estiver no ar, registre que não rodou. Registre em 00_docs/backlog-auto/docx-fotos-reduzidas.md os tamanhos antes/depois, comandos e saídas, e a decisão como proposta (640 px). Siga a 'Regra de pronto'. Não edite 00_docs/projeto/ nem BACKLOG.md; nunca altere 01_output-context/. Commit: `perf(backend): reduz fotos do DOCX no RFIP e nas vistorias (T56)` com `Refs T56`. Não faça push.
```

### T149 · Fechar as corridas de gerar_legenda_ia com aprovação e remoção concorrentes
- **Status:** done
- **Origem:** T145
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/foto_service.py, 04_backend/tests/test_legenda_ia_corridas.py, 00_docs/backlog-auto/legenda-ia-corridas-geracao.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-corridas-geracao.md
- **Pronto:** Testes com duas sessões no PostgreSQL reproduzem as duas corridas antes da correção e passam depois, duas vezes seguidas: aprovação durante a geração termina em rascunho, sem aprovado_por_id/aprovado_em; remoção durante a geração responde 404 foto-nao-encontrada em vez de 500; nenhuma trava é mantida durante a chamada ao provedor; testes de legenda IA existentes e ruff passam.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main`). Leia a 'Regra de pronto' do BACKLOG.md, a seção '`gerar_legenda_ia`: corridas que continuam' de 00_docs/backlog-auto/foto-aprovacao-trava-linha.md e DEC-42 em 00_docs/projeto/decisoes.md.

Em 04_backend/app/services/foto_service.py, `gerar_legenda_ia` lê a foto sem trava, chama o provedor e grava. Corridas (levantadas por leitura de código): (1) se outra sessão aprova durante a geração uma foto que estava em rascunho, a sugestão nova é salva e a aprovação concorrente permanece, porque o SQLAlchemy não regrava valores que considera inalterados; (2) se a foto é removida durante a geração, a requisição tende a responder 500 (linha ausente ou FK de chamadas_ia.foto_id).

Primeiro escreva 04_backend/tests/test_legenda_ia_corridas.py reproduzindo as duas com um cliente falso que aprova ou remove em outra sessão dentro de `gerar_legenda`. Depois corrija: após a resposta do provedor (ou o acerto de cache) e antes de gravar, releia com foto_repository.get_by_id_para_atualizacao, garantindo que o estado em sessão seja de fato recarregado, e aplique _invalidar_aprovacao sobre o estado atual. Se a foto sumiu, levante o NotFoundError `foto-nao-encontrada` sem perder o registro de telemetria/custo da chamada já feita (ajuste foto_id nesse caso se a FK exigir). Considere também o caminho em que o provedor falha após a remoção. Não segure trava durante a chamada externa. `legenda` nunca é alterada pela geração.

Testes: PostgreSQL de 05_infra/docker-compose.yml (127.0.0.1:5433), banco `garra_engenharia_test` (`$env:POSTGRES_DB='garra_engenharia_test'`), `alembic upgrade head`, venv 04_backend/.venv. Rode um arquivo por vez a partir de 04_backend: o novo (duas vezes), test_legenda_ia_endpoints.py, test_legenda_ia_aprovacao.py, test_legenda_ia_telemetria.py e `ruff check .`. Se o banco não estiver no ar, registre que não rodou. Siga a 'Regra de pronto' e registre em 00_docs/backlog-auto/legenda-ia-corridas-geracao.md. Não edite 00_docs/projeto/ nem BACKLOG.md. Commit: `fix(backend): corridas na geração de legenda IA (T145)` com `Refs T145`. Não faça push.
```

### T150 · Recusar a aprovação de legenda IA feita sobre dados desatualizados na tela
- **Status:** done
- **Origem:** T144
- **Papel:** Engenheiro Backend + Engenheiro Frontend
- **Depende:** T149
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/foto_service.py, 04_backend/app/schemas/foto.py, 04_backend/app/api/v1/fotos.py, 04_backend/tests/test_legenda_ia_aprovacao_concorrente.py, 03_frontend/components/legenda-ia-painel.tsx, 03_frontend/lib/api-client.ts, 03_frontend/lib/types.ts, 03_frontend/e2e/legenda-painel-conflito.spec.ts, 00_docs/backlog-auto/legenda-ia-aprovacao-concorrente.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-aprovacao-concorrente.md
- **Pronto:** PUT /fotos/{id} com aprovar_legenda_ia e marcador de versão vencido (legenda ou sugestão mudou desde a leitura) responde 409 sem alterar a foto; com marcador atual aprova; o painel envia o marcador, mostra o aviso do conflito, recarrega a foto e preserva o texto digitado; pytest novo e existente de aprovação, ruff, npm run lint, npm run build e o spec Playwright com API mockada passam; DEC proposta no Doc.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main`). Leia a 'Regra de pronto' do BACKLOG.md, a seção 'Não verificado e limitações' de 00_docs/backlog-auto/legenda-painel-sincronia.md ('Outra aba ou outro usuário'), 00_docs/backlog-auto/foto-aprovacao-trava-linha.md e DEC-42 em 00_docs/projeto/decisoes.md. Para o frontend, siga o .agent.md de frontend em .github/agents/; para o backend, o de backend.

Problema: o auditor pode aprovar a partir de uma tela desatualizada (outra aba ou outro usuário editou a legenda ou regerou a sugestão); a trava de linha apenas serializa e a última escrita vence.

Implemente controle otimista só para a aprovação: o cliente envia no PUT /fotos/{id} um marcador do que viu (escolha o mais simples sem migration, por exemplo `legenda_ia_gerada_em` mais a `legenda` atual lida); com a linha já travada em foto_service.atualizar, divergência gera 409 com type_suffix `legenda-ia-desatualizada` e nada é gravado. Verifique como o projeto mapeia erros para 409 e quais consumidores aprovam legenda (grep por aprovar_legenda_ia); trate o campo como opcional para não quebrar clientes antigos e registre essa limitação. No frontend (components/legenda-ia-painel.tsx, lib/api-client.ts, lib/types.ts), envie o marcador, mostre o aviso no 409, recarregue a foto e não descarte o texto digitado; se for preciso mudar outro arquivo, registre no Doc.

Testes: crie 04_backend/tests/test_legenda_ia_aprovacao_concorrente.py e 03_frontend/e2e/legenda-painel-conflito.spec.ts (API mockada, nos moldes de legenda-painel-sincronia.spec.ts). Backend: PostgreSQL em 127.0.0.1:5433, banco `garra_engenharia_test`, `alembic upgrade head`, venv 04_backend/.venv, um arquivo por vez (novo, test_legenda_ia_aprovacao.py, test_legenda_ia_endpoints.py) e `ruff check .`. Frontend a partir de 03_frontend: `npm run lint`, `npm run build`, o spec novo, legenda-ia-aprovacao.spec.ts e legenda-painel-sincronia.spec.ts; leia 03_frontend/e2e/README.md (acrescente System32 ao PATH só da sessão). Rode pytest, build e Playwright um de cada vez. O que não rodar, registre. Documente a regra como decisão proposta em 00_docs/backlog-auto/legenda-ia-aprovacao-concorrente.md. Não edite 00_docs/projeto/ nem BACKLOG.md. Commit: `feat(backend,frontend): conflito na aprovação de legenda IA desatualizada (T144)` com `Refs T144`. Não faça push.
```

### T151 · Rodar a suíte completa do backend até o fim, arquivo por arquivo, após o lote
- **Status:** done
- **Origem:** R-19
- **Papel:** Engenheiro Backend
- **Depende:** T147, T148, T149, T150
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/suite-completa-pos-lote-n.md
- **Doc:** 00_docs/backlog-auto/suite-completa-pos-lote-n.md
- **Pronto:** Todos os arquivos 04_backend/tests/test_*.py existentes têm resultado registrado (passed/failed/skipped/xfailed), nenhum marcado como não rodado, inclusive os 22 que ficaram de fora na T145; os de WeasyPrint rodam em container descartável; cada falha tem causa investigada ou é marcada como não determinada; `ruff check .` registrado.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main`). Leia a 'Regra de pronto' do BACKLOG.md, 00_docs/backlog-auto/suite-completa-backend-conclusao.md (método usado antes, incluindo a passada em container para WeasyPrint) e 00_docs/backlog-auto/foto-aprovacao-trava-linha.md (22 arquivos não rodaram na T145).

Esta tarefa é só de verificação: não altere código nem testes. Suba o PostgreSQL de 05_infra/docker-compose.yml (127.0.0.1:5433; MinIO local se a imagem já existir), use o banco `garra_engenharia_test` (`$env:POSTGRES_DB='garra_engenharia_test'`, POSTGRES_HOST=127.0.0.1), `alembic upgrade head`, venv 04_backend/.venv. A partir de 04_backend, rode CADA arquivo tests/test_*.py em um processo separado, um de cada vez (o PC já ficou sem memória), gravando o resultado no Doc conforme avança para não perder o progresso; comece pelos 22 não rodados. Os testes de WeasyPrint rodam em container descartável, como no doc anterior, e o container é removido ao fim; nunca apague imagens (sem docker image prune / system prune). Ao fim, `ruff check .`. Se o banco não estiver no ar, registre que não rodou, sem inventar resultado. Nunca apague dados existentes; resíduo no banco de teste deve ser relatado. Registre em 00_docs/backlog-auto/suite-completa-pos-lote-n.md totais, tabela por arquivo, comandos, falhas e correções propostas. Não edite 00_docs/projeto/ nem BACKLOG.md. Commit: `test(backend): suíte completa após o lote N (R-19)` com `Refs R-19`. Não faça push.
```

---

## Bloco O — Suíte verde e verificações antes de enviar a main

### T152 · Corrigir a fixture `rota` dos testes de limite e Retry-After da legenda IA
- **Status:** done
- **Origem:** status-0.9(k)
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_legenda_ia_limites.py, 04_backend/tests/test_legenda_ia_retry_after.py, 00_docs/backlog-auto/legenda-ia-fixture-rota.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-fixture-rota.md
- **Pronto:** `pytest tests/test_legenda_ia_limites.py` e `pytest tests/test_legenda_ia_retry_after.py` terminam com 0 falhas (referência: 56 passed somando os dois); `ruff check .` sem erros; nenhum arquivo de 04_backend/app alterado; Doc com comandos e saída.
- **Prompt:**
```text
Você é o Engenheiro Backend (siga o .agent.md de backend em .github/agents/). Antes de tudo, rode `git merge --ff-only main` no worktree (ou `git merge main` se o ff falhar). Siga a "Regra de pronto" do BACKLOG.md.

Problema: 11 testes falham (10 em 04_backend/tests/test_legenda_ia_limites.py e 1 em 04_backend/tests/test_legenda_ia_retry_after.py), com 404 onde se esperava 200 ou 502. Leia 00_docs/backlog-auto/suite-completa-pos-lote-n.md, item 1 de "Falhas e correções propostas". Causa registrada: `gerar_legenda_ia` passou a reler a foto com `foto_repository.get_by_id_para_atualizacao`, e a fixture `rota` (em test_legenda_ia_limites.py, importada pelo outro arquivo) só substitui `get_by_id`. Correção proposta: na fixture, acrescentar `monkeypatch.setattr(foto_service.foto_repository, "get_by_id_para_atualizacao", buscar_foto)`. Confirme a causa no código atual antes de aplicar. Se sobrar falha, diagnostique; não afrouxe asserções nem altere código de produto (se for defeito de produto, registre no Doc e pare).

O CI roda `pytest --maxfail=1`, então essa falha deixaria o job de backend vermelho no próximo envio.

Testes: a partir de 04_backend, com o venv 04_backend/.venv, PostgreSQL de 05_infra/docker-compose.yml em localhost:5433 e `POSTGRES_DB=garra_engenharia_test` (rode `alembic upgrade head` antes). Se o PostgreSQL não estiver no ar, registre que não rodou. Rode um arquivo por vez (o PC já ficou sem memória) e depois `ruff check .`. Não apague imagens Docker nem dados existentes; derrube só containers descartáveis que você criar.

Registre fatos, comandos e saída em 00_docs/backlog-auto/legenda-ia-fixture-rota.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit em Conventional Commits, ex.: `test(backend): ajustar fixture rota da legenda IA` com rodapé `Refs R-19`. Sem push.
```

### T153 · Tornar test_listar_edificacoes_paginado independente dos dados do banco
- **Status:** done
- **Origem:** status-0.9(l)
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_edificacoes.py, 00_docs/backlog-auto/edificacoes-paginacao-teste.md
- **Doc:** 00_docs/backlog-auto/edificacoes-paginacao-teste.md
- **Pronto:** `pytest tests/test_edificacoes.py` passa (7 passed ou mais) em `garra_engenharia_test`, que já tem mais de 20 edificações ordenadas antes da criada pelo teste, em duas execuções seguidas; o teste continua verificando a paginação; `ruff check .` sem erros; nenhum dado antigo apagado.
- **Prompt:**
```text
Você é o Engenheiro Backend (siga o .agent.md de backend em .github/agents/). Antes de tudo, rode `git merge --ff-only main` no worktree (ou `git merge main` se o ff falhar). Siga a "Regra de pronto" do BACKLOG.md.

Problema: `04_backend/tests/test_edificacoes.py::test_listar_edificacoes_paginado` falha porque a listagem ordena por nome, o teste pede `page=1, page_size=20` e o banco `garra_engenharia_test` já tem dezenas de edificações antigas ordenadas antes. Leia 00_docs/backlog-auto/suite-completa-pos-lote-n.md, item 2 de "Falhas e correções propostas".

Corrija só o teste: filtre pelo nome criado, se a rota aceitar esse parâmetro (confira no código do router; parâmetro desconhecido é ignorado em silêncio pelo FastAPI), ou percorra as páginas até `total`. Mantenha asserções que verifiquem a paginação em si (respeito a `page_size` e coerência de `total`). Não apague edificações antigas e não altere código de produto. Se houver outro teste no mesmo arquivo com a mesma suposição, corrija também.

Testes: a partir de 04_backend, venv 04_backend/.venv, PostgreSQL de 05_infra/docker-compose.yml em localhost:5433, `POSTGRES_DB=garra_engenharia_test`, `alembic upgrade head` antes. Se o PostgreSQL não estiver no ar, registre que não rodou. Rode o arquivo duas vezes seguidas e depois `ruff check .`.

Registre fatos, comandos e saída em 00_docs/backlog-auto/edificacoes-paginacao-teste.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit em Conventional Commits com escopo backend (`test(backend): ...`) e rodapé `Refs R-19`. Sem push.
```

### T154 · Limpar o responsável que test_assinatura_storage_key.py deixa no banco
- **Status:** done
- **Origem:** status-0.9(m)
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_assinatura_storage_key.py, 00_docs/backlog-auto/assinatura-teste-residuo.md
- **Doc:** 00_docs/backlog-auto/assinatura-teste-residuo.md
- **Pronto:** `pytest tests/test_assinatura_storage_key.py` passa (14 passed ou mais) e a contagem de linhas da tabela `responsaveis` em `garra_engenharia_test` é igual antes e depois da execução (contagens registradas no Doc); `ruff check .` sem erros.
- **Prompt:**
```text
Você é o Engenheiro Backend (siga o .agent.md de backend em .github/agents/). Antes de tudo, rode `git merge --ff-only main` no worktree (ou `git merge main` se o ff falhar). Siga a "Regra de pronto" do BACKLOG.md.

Problema: em `04_backend/tests/test_assinatura_storage_key.py`, o teste `test_post_com_chave_valida_cria` cria pela API o responsável `Fiscal` e não o apaga, deixando uma linha a mais por execução. Leia 00_docs/backlog-auto/suite-completa-pos-lote-n.md, item 3 de "Falhas e correções propostas".

Faça o teste apagar ao final somente o registro que ele mesmo criou (pelo `id` devolvido), usando o auxiliar `_limpar` do arquivo se servir, de forma que a limpeza rode mesmo se uma asserção falhar. Confira os demais testes do arquivo pelo mesmo problema. Não apague linhas que já existiam no banco, inclusive responsáveis `Fiscal` de execuções anteriores: anote-os no Doc como ação humana. Não altere código de produto.

Testes: a partir de 04_backend, venv 04_backend/.venv, PostgreSQL de 05_infra/docker-compose.yml em localhost:5433, `POSTGRES_DB=garra_engenharia_test`, `alembic upgrade head` antes. Conte as linhas de `responsaveis` antes e depois (consulta somente de leitura). Se o PostgreSQL não estiver no ar, registre que não rodou. Depois rode `ruff check .`.

Registre fatos, comandos, contagens e saída em 00_docs/backlog-auto/assinatura-teste-residuo.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit em Conventional Commits (`test(backend): ...`) com rodapé `Refs R-19`. Sem push.
```

### T155 · Validar o frontend da aprovação otimista de legenda IA (lint, build e 4 E2E)
- **Status:** done
- **Origem:** status-0.8(i)
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/src, 03_frontend/e2e, 00_docs/backlog-auto/legenda-conflito-frontend-validacao.md
- **Doc:** 00_docs/backlog-auto/legenda-conflito-frontend-validacao.md
- **Pronto:** Em 03_frontend: `npm run lint` e `npm run build` com exit 0; os specs `legenda-painel-conflito`, `legenda-ia-aprovacao`, `legenda-painel-sincronia` e `legenda-ia` passam, rodados um de cada vez; nenhum servidor aberto pela tarefa fica no ar; Doc com a saída de cada comando. O que não puder rodar fica registrado como não validado, com o motivo.
- **Prompt:**
```text
Você é o Engenheiro Frontend (siga o .agent.md de frontend em .github/agents/). Antes de tudo, rode `git merge --ff-only main` no worktree (ou `git merge main` se o ff falhar). Siga a "Regra de pronto" do BACKLOG.md.

Contexto: a T150 (DEC-71 proposta) fez o painel de legenda IA enviar `versao_lida` na aprovação e tratar o 409 `legenda-ia-desatualizada` (avisa, recarrega a foto e mantém o texto digitado). Esse código do frontend foi integrado sem lint, build nem E2E. Leia 00_docs/backlog-auto/legenda-ia-aprovacao-concorrente.md (seção com os comandos).

A partir de 03_frontend, um comando por vez (o PC já ficou sem memória):
1. `npm ci --no-audit --no-fund` (pode passar de 10 min; use timeout longo)
2. `npm run lint`
3. `npm run build` (gera out/)
4. Suba `node e2e/servir-out.mjs` em segundo plano numa porta livre, ex.: `E2E_OFFLINE_PORTA=3144`, e defina `E2E_BASE_URL=http://localhost:3144`
5. `npx playwright test e2e/legenda-painel-conflito.spec.ts --workers=1`, depois, um por vez, `e2e/legenda-ia-aprovacao.spec.ts`, `e2e/legenda-painel-sincronia.spec.ts` e `e2e/legenda-ia.spec.ts`

Os specs usam API mockada. Se algo falhar, diagnostique e corrija a menor parte necessária em 03_frontend/src ou 03_frontend/e2e, sem afrouxar asserções que protejam a regra (texto digitado preservado, nada aprovado sobre dado desatualizado) e sem mudar o contrato da API. Repita lint, build e os specs afetados depois de corrigir. Não reaproveite servidor alheio numa porta ocupada: escolha outra. Ao terminar, encerre somente os processos que você abriu; `C:\Windows\System32` pode faltar no PATH, então acrescente-o na sessão para o encerramento de processos do Playwright funcionar.

Registre comandos, saídas e eventuais correções em 00_docs/backlog-auto/legenda-conflito-frontend-validacao.md. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md. Commit em Conventional Commits com escopo frontend e rodapé `Refs DEC-71`. Sem push.
```

### T156 · Publicar o front no Pages somente depois do CI verde
- **Status:** done
- **Origem:** R-28
- **Papel:** DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** .github/workflows/deploy-pages.yml, 05_infra/README.md, 00_docs/backlog-auto/pages-condicionado-ci.md
- **Doc:** 00_docs/backlog-auto/pages-condicionado-ci.md
- **Pronto:** deploy-pages.yml dispara por `workflow_run` do workflow `CI` na `main` e só publica com `conclusion == 'success'` e evento de origem `push`, fazendo checkout do `head_sha` validado; o YAML é lido sem erro por um parser; o Doc traz a tabela de cenários (CI verde, CI vermelho, CI cancelado, PR, workflow_dispatch, push só de documentação), o efeito do CI hoje sem MinIO e a decisão proposta.
- **Prompt:**
```text
Você é o DevOps (siga o .agent.md de devops em .github/agents/). Antes de tudo, rode `git merge --ff-only main` no worktree (ou `git merge main` se o ff falhar). Siga a "Regra de pronto" do BACKLOG.md.

Problema (risco R-28 em 00_docs/projeto/riscos.md): `.github/workflows/deploy-pages.yml` publica o front em todo push na `main` que toque 03_frontend, sem esperar o CI; já publicou um front com o CI vermelho, deixando-o à frente do backend. O sync do backend já foi condicionado ao CI (DEC-61); use `.github/workflows/sync-deploy-branches.yml` como referência. Leia também `.github/workflows/ci.yml` (nome do workflow: `CI`).

Altere deploy-pages.yml para:
- disparar por `workflow_run` (workflows: [CI], types: [completed], branches: [main]) e só construir/publicar se `conclusion == 'success'` e `workflow_run.event == 'push'`;
- fazer checkout de `github.event.workflow_run.head_sha`;
- manter `workflow_dispatch` como saída manual explícita (documente que ele não confere o CI);
- `workflow_run` não aceita o filtro `paths`: escolha entre publicar a cada CI verde da `main` ou detectar mudança em 03_frontend sem perder publicação quando um push anterior teve CI vermelho; prefira a opção simples e justifique no Doc;
- manter permissões, `concurrency`, variáveis `NEXT_PUBLIC_*` e demais passos; atualize os comentários do topo do arquivo, conferindo-os contra o que o arquivo faz.

Não altere ci.yml nem sync-deploy-branches.yml; se notar comentários desatualizados neles, apenas anote no Doc. Não trate MinIO no CI (ação humana, 00_docs/backlog-auto/habilitar-minio.md), mas registre claramente no Doc que, enquanto o CI não ficar verde no GitHub, o Pages deixará de publicar automaticamente. Atualize a parte de deploy do front em 05_infra/README.md. Valide o YAML localmente com um parser (ex.: PyYAML do venv 04_backend/.venv, se instalado; se não houver parser, registre que não rodou). Nada pode ser enviado ao GitHub, então registre que o gatilho não foi exercitado.

Registre tudo, incluindo a decisão como proposta (não edite decisoes.md nem riscos.md), em 00_docs/backlog-auto/pages-condicionado-ci.md. Não edite o BACKLOG.md. Commit em Conventional Commits (`ci(infra): ...`) com rodapé `Refs R-28`. Sem push e sem tocar em main_back, main_front, staging_back ou staging_front.
```

---

## Bloco P — Suíte confiável e preparo do envio da main

### T157 · Corrigir os comentários desatualizados no topo de ci.yml e sync-deploy-branches.yml
- **Status:** done
- **Origem:** status-0.10(r)
- **Papel:** devops
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** .github/workflows/ci.yml, .github/workflows/sync-deploy-branches.yml, .github/workflows/deploy-pages.yml, 00_docs/backlog-auto/ci-comentarios-workflows.md
- **Doc:** 00_docs/backlog-auto/ci-comentarios-workflows.md
- **Pronto:** Os comentários dos workflows descrevem os gatilhos que o YAML realmente tem; o diff em .github/workflows/ só altera linhas de comentário; os três YAML são lidos por um parser sem erro; o Doc lista cada afirmação corrigida e a linha do YAML que a comprova.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (comece com `git merge --ff-only main`). Siga .github/agents/devops.agent.md.

Problema (00_docs/projeto/status.md, item 0.10(r)): os comentários no topo de .github/workflows/ci.yml e .github/workflows/sync-deploy-branches.yml estão desatualizados. Exemplo: ci.yml diz que main_back/main_front foram aposentadas e que sync-deploy-branches.yml está desativado, e tem uma frase truncada ("Push em (main_back..."), enquanto sync-deploy-branches.yml se descreve como ativo, propagando main para main_back.

Faça: leia os gatilhos e jobs de ci.yml, sync-deploy-branches.yml e deploy-pages.yml e as decisões DEC-55, DEC-60, DEC-61 e DEC-72 em 00_docs/projeto/decisoes.md (só essas seções). Reescreva apenas os comentários que contradizem o YAML. Não altere gatilhos, jobs, passos nem nada do MinIO. Se o próprio comportamento parecer errado, registre no Doc como proposta, sem mudar.

Validação: confira com `git diff` que só linhas de comentário mudaram e faça o parse dos três arquivos com um parser YAML (por exemplo, o Python do venv 04_backend/.venv com `yaml.safe_load`, se o PyYAML estiver instalado; se não, registre que não rodou). Não há código de aplicação, então pytest e npm não se aplicam. Registre o resultado em 00_docs/backlog-auto/ci-comentarios-workflows.md. Não edite os documentos de 00_docs/projeto/. Não faça push. Commit: `docs(infra): alinhar comentários dos workflows aos gatilhos atuais` com rodapé `Refs DEC-72`.
```

### T158 · Analisar a divergência entre a main local e origin/main_back e ensaiar o merge sem alterar branches
- **Status:** done
- **Origem:** R-32
- **Papel:** devops
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/divergencia-main-origem.md
- **Doc:** 00_docs/backlog-auto/divergencia-main-origem.md
- **Pronto:** O Doc traz os hashes de main, origin/main e origin/main_back, as contagens à frente e atrás, cada commit que está na origem e não na main (com os arquivos alterados), o resultado do ensaio de merge (conflitos ou nenhum), a conferência de ORIGEM_FRONT_PRODUCAO em 04_backend/app/core/config.py e o passo a passo para o dono enviar; nenhuma branch foi alterada além do commit do Doc.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (comece com `git merge --ff-only main`). Siga .github/agents/devops.agent.md.

Contexto (R-32 em 00_docs/projeto/riscos.md e item 0.10 de 00_docs/projeto/status.md): a main local está muitos commits à frente de origin/main, e origin/main_back tinha 2 commits fora da main. Em um fechamento anterior, um merge de teste duplicou a constante ORIGEM_FRONT_PRODUCAO em 04_backend/app/core/config.py sem acusar conflito.

Faça só análise com as referências locais, sem push e sem checkout, merge ou reset das branches main, main_back, main_front, staging_back e staging_front (ler as referências remotas é permitido): `git rev-parse`, `git rev-list --left-right --count`, `git log` e `git show --stat` dos commits exclusivos da origem, e `git merge-tree --write-tree main origin/main_back` (e o mesmo com origin/main) para ensaiar o merge sem tocar na árvore de trabalho. Na árvore resultante, conte as definições de ORIGEM_FRONT_PRODUCAO com `git show <tree>:04_backend/app/core/config.py`. Diga se os commits exclusivos trazem conteúdo ausente na main ou são apenas merges do sync (.github/workflows/sync-deploy-branches.yml). Não dependa de `git fetch`: se não o fizer ou ele falhar, declare que as referências podem estar desatualizadas.

Registre tudo em 00_docs/backlog-auto/divergencia-main-origem.md, com os comandos, as saídas e os passos propostos para o dono antes do envio. Decisão nova vai como proposta no Doc. Não há código, então pytest e npm não se aplicam. Commit: `docs(gestao): analisar divergência entre main e origem (R-32)` com rodapé `Refs R-32`.
```

### T159 · Tornar test_coleta_contem_rotas_esperadas (snapshot) independente dos dados do banco
- **Status:** done
- **Origem:** status-0.10(n)-snapshot
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_snapshot.py, 00_docs/backlog-auto/snapshot-coleta-banco.md
- **Doc:** 00_docs/backlog-auto/snapshot-coleta-banco.md
- **Pronto:** `pytest tests/test_snapshot.py -q` passa duas vezes seguidas num banco garra_engenharia_test que já tenha dados acumulados (incluindo mais de 100 edificações criadas pelo próprio teste ou fixture, se a causa for paginação); `ruff check .` limpo; o Doc comprova a causa.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (comece com `git merge --ff-only main`; testes em POSTGRES_DB=garra_engenharia_test com `alembic upgrade head` antes; venv 04_backend/.venv). Siga .github/agents/backend.agent.md.

Problema: `04_backend/tests/test_snapshot.py::test_coleta_contem_rotas_esperadas` falha em banco com dados acumulados. O `next(...)` não acha a edificação com o prefixo do teste em `/api/v1/edificacoes?page=1&page_size=100`, e o StopIteration vira RuntimeError (00_docs/backlog-auto/legenda-ia-fixture-rota.md). A causa por dados acumulados é só provável: quando a falha foi vista, o banco tinha cerca de 51 edificações, menos que 100. Confirme a causa antes de corrigir, lendo o coletor chamado por `coletar_rotas` e a ordenação da listagem de edificações. Veja como a mesma família de problema foi resolvida em 00_docs/backlog-auto/edificacoes-paginacao-teste.md.

Corrija só o teste e suas fixtures, sem enfraquecer as asserções sobre as rotas coletadas e sem apagar dados que o teste não criou. Se a investigação mostrar defeito ou limitação do produto (por exemplo, o snapshot omitir edificações além da primeira página), não altere o código de produto: registre a evidência e a correção proposta no Doc.

Rode `pytest tests/test_snapshot.py -q` duas vezes (o arquivo demora mais de 100 s; use timeout folgado) e `ruff check .` em 04_backend. Se o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) não estiver no ar, registre que não rodou. Rode um pytest por vez, pois o PC tem pouca memória. Registre em 00_docs/backlog-auto/snapshot-coleta-banco.md. Commit: `test(backend): isolar a coleta do snapshot dos dados do banco (R-19)` com rodapé `Refs R-19`.
```

### T160 · Investigar e corrigir a falha instável de test_legenda_ia_deepseek.py
- **Status:** done
- **Origem:** status-0.10(n)-deepseek
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_legenda_ia_deepseek.py, 04_backend/tests/conftest.py, 00_docs/backlog-auto/legenda-ia-deepseek-instavel.md
- **Doc:** 00_docs/backlog-auto/legenda-ia-deepseek-instavel.md
- **Pronto:** Ou a falha foi reproduzida, tem causa descrita e `pytest tests/test_legenda_ia_deepseek.py -q` passa três vezes seguidas e também na condição que a reproduzia; ou o Doc registra as tentativas, comandos e saídas que não reproduziram. `ruff check .` limpo.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (comece com `git merge --ff-only main`; testes em POSTGRES_DB=garra_engenharia_test com `alembic upgrade head` antes; venv 04_backend/.venv). Siga .github/agents/backend.agent.md.

Problema: numa rodada da suíte (um processo pytest por arquivo), `04_backend/tests/test_legenda_ia_deepseek.py` deu 4 failed e 41 passed; rodado isolado logo depois, deu 45 passed (00_docs/backlog-auto/legenda-ia-fixture-rota.md; R-19). Como cada arquivo rodou em processo próprio, investigue estado que persiste entre processos (banco, cache de chamadas de IA, arquivos, .env ou variáveis de ambiente) além de ordem dentro do arquivo, tempo e carga da máquina. São hipóteses, não causa confirmada. Há um precedente de chave de cache local repetida em banco compartilhado (R-26, atualizações T124 a T130 em 00_docs/projeto/riscos.md).

Primeiro reproduza e guarde o traceback: repita o arquivo várias vezes e rode-o depois dos outros `tests/test_legenda_ia*.py`, um processo por vez. Nunca chame a DeepSeek real nem use chave de verdade. Corrija apenas testes e fixtures, sem enfraquecer asserções. Se mexer em conftest.py, rode também os demais `test_legenda_ia*.py`. Se a causa estiver no código de produto, não o altere: registre a evidência e a correção proposta. Não toque em tests/test_snapshot.py (outra tarefa do lote).

Rode `ruff check .` em 04_backend. Se o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) não estiver no ar, registre que não rodou. Registre em 00_docs/backlog-auto/legenda-ia-deepseek-instavel.md. Commit: `test(backend): estabilizar os testes do cliente DeepSeek (R-19)` com rodapé `Refs R-19`; se nada foi reproduzido, commite só o Doc.
```

### T161 · Rodar a suíte completa do backend sobre o código integrado em PostgreSQL descartável
- **Status:** done
- **Origem:** status-0.10(n)
- **Papel:** backend
- **Depende:** T159, T160
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 00_docs/backlog-auto/suite-completa-pre-envio.md
- **Doc:** 00_docs/backlog-auto/suite-completa-pre-envio.md
- **Pronto:** O Doc traz o hash testado, uma linha por arquivo tests/test_*.py (passed, failed, errors, skipped, xfailed), os totais, o resultado de `ruff check .`, os arquivos de WeasyPrint rodados em container (ou o motivo de não terem rodado), cada falha com causa e correção proposta, e o container descartável removido.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (comece com `git merge --ff-only main`). Siga .github/agents/backend.agent.md. Esta tarefa só mede: não altere código nem testes.

Objetivo (00_docs/projeto/status.md, item 0.10(n); riscos R-19 e R-26): ainda não há rodada completa sobre o código integrado. Use como modelo de procedimento e tabela o 00_docs/backlog-auto/suite-completa-pos-lote-n.md.

Banco: em vez do garra_engenharia_test acumulado, suba um PostgreSQL descartável em outra porta, com a mesma imagem e credenciais de desenvolvimento de 05_infra/docker-compose.yml, usando `docker run -d --rm --tmpfs /var/lib/postgresql/data` e um nome próprio (Docker em C:/Program Files/Docker/Docker/resources/bin). Aponte POSTGRES_PORT e POSTGRES_DB para ele, confira em 04_backend/app/core/config.py os nomes das variáveis e confirme a conexão antes de rodar. Rode `alembic upgrade head` e a semeadura que o job de backend de .github/workflows/ci.yml fizer. Ao final, `docker stop` só nesse container. Não apague imagens, volumes nem outros containers, e não rode prune. Não altere nada ligado ao MinIO do CI; para os testes que dependem de storage, use o MinIO local se já estiver disponível e registre o que usou.

Execução: em 04_backend, com o venv .venv, um processo pytest por arquivo `tests/test_*.py`, um de cada vez (o PC tem pouca memória), com timeout por arquivo folgado (há arquivos que passam de 100 s) e log fora do repositório. Um arquivo morto por tempo ou memória deve ser repetido até terminar ou ser registrado como não executado. Depois rode `ruff check .`. Os testes que precisam de WeasyPrint rodam no container do backend de 05_infra, como no Doc modelo; se a imagem não puder ser usada ou construída, registre o motivo.

Repita isoladamente cada arquivo que falhar, para separar falha determinística de instável. Dê atenção a test_snapshot.py e test_legenda_ia_deepseek.py. Registre em 00_docs/backlog-auto/suite-completa-pre-envio.md, sem declarar a suíte verde se algo falhou ou não rodou. Commit: `docs(backend): registrar suíte completa antes do envio (R-19)` com rodapé `Refs R-19`.
```

---

## Bloco Q — Segurança dos testes, seletores de edificação e conclusão da suíte

### T162 · Teste de unicidade de ORIGEM_FRONT_PRODUCAO em config.py
- **Status:** done
- **Origem:** status-0.11(y)
- **Papel:** backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_origem_front_unica.py, 00_docs/backlog-auto/origem-front-unica.md
- **Doc:** 00_docs/backlog-auto/origem-front-unica.md
- **Pronto:** tests/test_origem_front_unica.py passa e falha quando a atribuição de ORIGEM_FRONT_PRODUCAO é duplicada numa cópia temporária do fonte; `ruff check .` limpo; tests/test_cors_render.py continua passando; Doc registra comandos e resultados.
- **Prompt:**
```text
Contexto: um merge de teste entre a main local e origin/main duplicou a constante ORIGEM_FRONT_PRODUCAO em 04_backend/app/core/config.py sem acusar conflito (risco R-32 em 00_docs/projeto/riscos.md; item 0.11(y) de 00_docs/projeto/status.md). Falta um teste que detecte isso.

Tarefa: crie 04_backend/tests/test_origem_front_unica.py que (1) analise o fonte de app/core/config.py com o módulo `ast` e exija exatamente uma atribuição de módulo a ORIGEM_FRONT_PRODUCAO (considere Assign e AnnAssign); (2) com a variável de ambiente RENDER definida (via monkeypatch) e a própria origem já informada na configuração de CORS, exija que ela apareça uma única vez na lista resultante. Antes, leia config.py (perto das linhas 17 e 132) e tests/test_cors_render.py e não repita o que já é coberto lá. O teste não deve precisar de banco. Não altere config.py; se achar defeito, registre no Doc.

Prove que o item (1) detecta a duplicação: aplique a mesma função de contagem a um texto de fonte com a atribuição repetida, dentro do próprio teste.

Valide a partir de 04_backend/: `pytest tests/test_origem_front_unica.py tests/test_cors_render.py -q` e `ruff check .`. Defina LEGENDA_IA_PROVEDOR=fake no processo e não exporte o .env inteiro. Se algo não puder rodar, registre no Doc.

Registre o resultado em 00_docs/backlog-auto/origem-front-unica.md. Siga a "Regra de pronto" do BACKLOG.md. Commit em Conventional Commits, ex.: `test(backend): exigir definição única da origem do front (R-32)` com rodapé `Refs R-32`. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Não edite os documentos de gestão em 00_docs/projeto/.
```

### T163 · Forçar o provedor de IA fake no conftest para os testes nunca usarem a chave real
- **Status:** done
- **Origem:** R-33
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/conftest.py, 04_backend/tests/test_conftest_provedor_fake.py, 00_docs/backlog-auto/testes-provedor-fake.md
- **Doc:** 00_docs/backlog-auto/testes-provedor-fake.md
- **Pronto:** Com LEGENDA_IA_PROVEDOR=deepseek e uma DEEPSEEK_API_KEY fictícia no ambiente do processo, o teste novo confirma que get_settings() entrega provedor `fake` e nenhuma chave utilizável; todos os arquivos tests/test_*legenda_ia*.py e test_avaliar_legenda_ia.py passam, um por vez; `ruff check .` limpo.
- **Prompt:**
```text
Contexto: o risco R-33 (00_docs/projeto/riscos.md; item 0.11(v) de status.md) é que `pytest` rodado no checkout principal carrega 04_backend/.env, que tem LEGENDA_IA_PROVEDOR=deepseek e chave real, podendo gerar consumo no provedor. 04_backend/tests/conftest.py não força nada hoje.

Tarefa: em 04_backend/tests/conftest.py, antes do primeiro import que leia a configuração (antes de `get_settings()` e de importar app.core.database), sobrescreva em os.environ LEGENDA_IA_PROVEDOR=fake e neutralize DEEPSEEK_API_KEY. Variável de ambiente prevalece sobre o .env no pydantic-settings (app/core/config.py, `env_file=".env"`). Confira como config.py trata chave vazia, para que a neutralização resulte em ausência de chave utilizável. Não altere o código de produção. Testes que precisam de deepseek já constroem Settings explicitamente ou usam monkeypatch; confirme que continuam passando, sem enfraquecê-los.

Crie tests/test_conftest_provedor_fake.py: rode um subprocesso com LEGENDA_IA_PROVEDOR=deepseek e DEEPSEEK_API_KEY fictícia que importe o conftest e confira o resultado de get_settings(). Nunca leia, imprima nem copie a chave real e nunca faça chamada real à DeepSeek.

Validação (a partir de 04_backend/; os testes com banco precisam do PostgreSQL de 05_infra/docker-compose.yml em localhost:5433, e se não estiver no ar registre que não rodou): rode o teste novo e depois cada arquivo de legenda IA, um de cada vez (este PC já ficou sem memória), carregando no ambiente apenas POSTGRES_*, MINIO_* e JWT_SECRET_KEY; depois `ruff check .`. Derrube os containers descartáveis ao terminar; nunca apague imagens Docker.

Registre em 00_docs/backlog-auto/testes-provedor-fake.md. Siga a "Regra de pronto" do BACKLOG.md. Commit `test(backend): forçar provedor de IA fake nos testes (R-33)` com `Refs R-33`. Nunca commite .env ou chaves. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Não edite os documentos de gestão em 00_docs/projeto/.
```

### T164 · Runner da suíte por arquivo com limite de tempo que encerra o pytest no Windows
- **Status:** done
- **Origem:** status-0.12(bb)
- **Papel:** backend
- **Depende:** T163
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/scripts/rodar_suite.py, 04_backend/tests/test_rodar_suite.py, 00_docs/backlog-auto/runner-suite.md
- **Doc:** 00_docs/backlog-auto/runner-suite.md
- **Pronto:** `python -m app.scripts.rodar_suite` roda um arquivo por vez, aceita limite por arquivo e lista de arquivos, encerra a árvore de processos ao estourar o limite e grava um resumo por arquivo; tests/test_rodar_suite.py prova com um teste que dorme que o processo e o filho dele são encerrados e que o ambiente do filho não leva a configuração da DeepSeek; `ruff check .` limpo.
- **Prompt:**
```text
Contexto: na rodada da suíte descrita em 00_docs/backlog-auto/suite-completa-pre-envio.md, o `timeout` do MSYS não encerrou o pytest no Windows e um arquivo ficou 2h42 rodando (item 0.12(bb) de 00_docs/projeto/status.md). Além disso, scripts de suíte exportavam o 04_backend/.env inteiro, inclusive a chave da DeepSeek (item 0.11(v); R-33). Não há runner versionado no repositório.

Tarefa: crie 04_backend/app/scripts/rodar_suite.py, só com a biblioteca padrão, que: (1) rode cada tests/test_*.py em um processo `sys.executable -m pytest` separado, em sequência (nunca em paralelo); (2) aceite limite por arquivo, lista opcional de arquivos e caminho do relatório (padrão fora do repositório, no diretório temporário); (3) ao estourar o limite, encerre a árvore inteira de processos: no Windows use o caminho completo %SystemRoot%\System32\taskkill.exe /T /F, porque System32 pode não estar no PATH deste PC; em POSIX use grupo de processos; (4) monte o ambiente do filho carregando do .env apenas POSTGRES_*, MINIO_* e JWT_SECRET_KEY, remova DEEPSEEK_API_KEY herdada e defina LEGENDA_IA_PROVEDOR=fake; nunca imprima valores de variáveis; (5) opcionalmente pare antes do próximo arquivo se a memória física livre estiver abaixo de um mínimo configurável (no Windows, via ctypes GlobalMemoryStatusEx); (6) registre por arquivo: passed/failed/skipped, duração e estado (ok, falha, tempo esgotado, não rodado), e saia com código diferente de zero se algo não passou ou não rodou.

Crie tests/test_rodar_suite.py usando arquivos temporários (sem banco): teste que dorme e abre um processo filho, verificando que ambos morrem; filtragem do ambiente; resumo de sucesso e de falha. Rode a partir de 04_backend/: `pytest tests/test_rodar_suite.py -q` e `ruff check .`. Confirme ao final que não restou processo órfão.

Registre em 00_docs/backlog-auto/runner-suite.md, com os comandos de uso. Siga a "Regra de pronto" do BACKLOG.md. Commit `test(backend): runner da suíte por arquivo com limite de tempo (R-19)` com `Refs R-19`. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Não edite os documentos de gestão em 00_docs/projeto/.
```

### T165 · Seletores de edificação listam todas as páginas, também no modo leitura
- **Status:** done
- **Origem:** R-34
- **Papel:** frontend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 03_frontend/lib/edificacoes.ts, 03_frontend/lib/edificacoes.test.ts, 03_frontend/lib/modo-leitura.test.ts, 03_frontend/package.json, 03_frontend/app/contratos/page.tsx, 03_frontend/app/contratos/contrato-form.tsx, 03_frontend/app/dashboard/page.tsx, 03_frontend/e2e/seletores-edificacao.spec.ts, 04_backend/app/services/snapshot/coletor.py, 04_backend/tests/test_snapshot.py, 00_docs/backlog-auto/seletores-edificacao.md
- **Doc:** 00_docs/backlog-auto/seletores-edificacao.md
- **Pronto:** Os três seletores (filtro de contratos, cadastro de contrato e dashboard) oferecem mais de 100 edificações, comprovado por teste do helper e por E2E com API mockada; o coletor do snapshot grava todas as páginas pedidas pelo front, com teste; testes do frontend, `npm run lint`, `npm run build`, o E2E novo, tests/test_snapshot.py e `ruff check .` passam, ou o Doc registra o que não rodou.
- **Prompt:**
```text
Contexto: risco R-34 (00_docs/projeto/riscos.md) e análise em 00_docs/backlog-auto/snapshot-coleta-banco.md, seção "Limitação do produto". 03_frontend/app/contratos/page.tsx (~linha 70) e contrato-form.tsx (~linha 83) pedem `/edificacoes?page=1&page_size=100`; app/dashboard/page.tsx (~linha 81) pede `/edificacoes` (padrão de 20). Edificações além do limite não podem ser escolhidas. A API limita page_size a 100 (04_backend/app/api/v1/edificacoes.py).

Tarefa: crie em 03_frontend/lib/edificacoes.ts um helper que leia todas as páginas com `page=N&page_size=100` (parando por `total` ou página vazia e aceitando também a resposta em formato de array, como o código atual) e use-o nos três seletores. Não mude o visual nem o contrato da API. Ajuste o coletor 04_backend/app/services/snapshot/coletor.py (PAGE_SIZE_SELECT_EDIFICACOES, ~linhas 36-38 e 155-160) para gravar todas essas páginas, de modo que o modo leitura continue achando as respostas; hoje o dashboard usa a chave sem query, então confira em 03_frontend/lib como o modo leitura resolve rotas e mantenha compatível o que ainda for usado. Siga .github/agents/frontend.agent.md.

Testes: unitário do helper (veja em package.json como os testes de lib/ são executados e inclua o novo), ajuste de lib/modo-leitura.test.ts se necessário, teste do coletor em 04_backend/tests/test_snapshot.py com mais de uma página, e E2E Playwright com API mockada em 03_frontend/e2e/seletores-edificacao.spec.ts com mais de 100 edificações.

Validação, um comando pesado por vez (este PC já ficou sem memória): em 03_frontend/ os testes de lib, `npm run lint`, `npm run build`, o E2E novo; em 04_backend/ `pytest tests/test_snapshot.py -q` (leva vários minutos; precisa do PostgreSQL de 05_infra/docker-compose.yml em localhost:5433, de preferência em banco descartável; defina LEGENDA_IA_PROVEDOR=fake e não exporte o .env inteiro) e `ruff check .`. O que não puder rodar, registre no Doc. Derrube containers descartáveis; nunca apague imagens Docker; confira que não restou servidor órfão do Playwright.

Registre em 00_docs/backlog-auto/seletores-edificacao.md. Siga a "Regra de pronto" do BACKLOG.md. Commit `fix(frontend): listar todas as edificações nos seletores (R-34)` com `Refs R-34`. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Não edite os documentos de gestão em 00_docs/projeto/.
```

### T166 · Concluir a suíte do backend sobre o código integrado e repetir isolado o desempenho do DOCX do LTIP
- **Status:** done
- **Origem:** status-0.12(z)
- **Papel:** backend
- **Depende:** T162, T163, T164, T165
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 00_docs/backlog-auto/suite-completa-conclusao-lote-q.md
- **Doc:** 00_docs/backlog-auto/suite-completa-conclusao-lote-q.md
- **Pronto:** O Doc traz o hash medido, uma tabela com todos os tests/test_*.py (passed/failed/skipped, duração ou motivo de não ter rodado), os arquivos de WeasyPrint rodados em container, o tempo isolado de test_desempenho_com_239_fotos_sinteticas e a conclusão explícita: verde, vermelha ou incompleta.
- **Prompt:**
```text
Contexto: a rodada de 00_docs/backlog-auto/suite-completa-pre-envio.md ficou incompleta (45 de 83 arquivos; parou com 312-370 MB livres de 16 GB) e tests/test_ltip_docx_fotos.py::test_desempenho_com_239_fotos_sinteticas levou 9714 s contra o limite de 30 s, com causa de ambiente suspeita e não confirmada (itens 0.12(z) e 0.12(aa) de 00_docs/projeto/status.md; risco R-19). Leia esse Doc (ambiente, comandos, "Para concluir a medição") e 00_docs/backlog-auto/runner-suite.md.

Tarefa (só medição; não altere código nem testes): sobre o HEAD integrado, em PostgreSQL descartável (o código é o de 05_infra/docker-compose.yml, porta 5433; não use o banco garra_engenharia_test com dados acumulados), a partir de 04_backend/: (1) confira a memória livre antes de começar; (2) rode `alembic upgrade head` no banco descartável; (3) use `python -m app.scripts.rodar_suite` com limite por arquivo e mínimo de memória, cobrindo primeiro os arquivos que não rodaram na rodada anterior (inclui test_snapshot.py) e depois os demais, já que o código mudou; (4) rode em container, um de cada vez, os arquivos que dependem de WeasyPrint listados no Doc anterior (a imagem local garra-t122-backend:latest servia; confirme que existe e que o código montado é o do HEAD); (5) rode test_ltip_docx_fotos.py isolado, com limite de tempo, registrando total, montagem_fotos e render_e_salvar; (6) rode `ruff check .`.

Nunca use a chave real da DeepSeek (LEGENDA_IA_PROVEDOR=fake) nem exporte o .env inteiro. Não rode nada em paralelo. Se a memória acabar ou algo não puder rodar, registre exatamente o que faltou; não declare verde uma medição incompleta e não invente resultado. Ao terminar, confira que não restou pytest órfão, derrube e remova os containers e volumes descartáveis que você criou; nunca apague imagens Docker.

Registre em 00_docs/backlog-auto/suite-completa-conclusao-lote-q.md, com causa provável de cada falha e correções propostas. Siga a "Regra de pronto" do BACKLOG.md. Commit `docs(backend): registrar suíte completa do lote Q (R-19)` com `Refs R-19`. Não faça push nem toque em main_back, main_front, staging_back ou staging_front. Não edite os documentos de gestão em 00_docs/projeto/.
```

---

## Bloco R — Retomada da suíte, paginação determinística e medição completa

### T167 · Runner rodar_suite: esperar a memória voltar e retomar a partir de um relatório
- **Status:** done
- **Origem:** status-0.15(dd)
- **Papel:** backend
- **Depende:** T164, T166
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/app/scripts/rodar_suite.py, 04_backend/tests/test_rodar_suite.py, 00_docs/backlog-auto/runner-suite-retomada.md
- **Doc:** 00_docs/backlog-auto/runner-suite-retomada.md
- **Pronto:** rodar_suite aceita espera por memória com tempo máximo e retomada a partir de um relatório anterior do mesmo commit; testes novos cobrem espera com sucesso, espera esgotada, retomada que pula só os arquivos ok e recusa de relatório de outro commit; test_rodar_suite.py e ruff check . verdes; Doc com comandos e saída.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: `04_backend/app/scripts/rodar_suite.py` roda a suíte um arquivo por vez. Hoje `--min-memoria-mb` PARA a rodada quando a memória livre fica abaixo do mínimo e marca o resto como `não rodado`; não há como retomar. Na T166 (00_docs/backlog-auto/suite-completa-conclusao-lote-q.md, falha 2) isso foi contornado com um script descartável fora do repositório. Leia também 00_docs/backlog-auto/runner-suite.md.

Implemente, só com a biblioteca padrão:
1. `--esperar-memoria-s N` (padrão 0, que mantém o comportamento atual): com `--min-memoria-mb` e memória abaixo do mínimo, reconsultar `memoria_livre_mb()` em intervalos curtos até voltar ou até N segundos por arquivo; esgotado o prazo, parar como hoje. Os testes não podem dormir de verdade (injete ou substitua o relógio e a espera).
2. `--retomar <relatorio.md>`: ler o relatório anterior; arquivos com estado `ok` não rodam de novo e entram no novo relatório com as contagens e a duração originais, com o detalhe `reaproveitado`; os demais (falha, tempo esgotado, não rodado) e os ausentes rodam. Funcionar quando `--retomar` e `--relatorio` são o mesmo arquivo (ler antes de gravar).
3. Gravar no relatório o commit medido (`git rev-parse HEAD`) e se a árvore tinha alterações em arquivos de 04_backend. Na retomada, recusar com erro claro um relatório de outro commit ou sem a linha de commit. Se o git não estiver disponível (ex.: container), registrar `desconhecido` e recusar a retomada.

Não mude a leitura restrita do `.env`, o `LEGENDA_IA_PROVEDOR=fake` forçado, a remoção da DEEPSEEK_API_KEY nem o encerramento da árvore de processos. Atualize a docstring de uso.

Validação, a partir de 04_backend, com o venv `04_backend/.venv` do checkout principal se o worktree não tiver um: `python -m pytest tests/test_rodar_suite.py` e `ruff check .`. Se o conftest exigir PostgreSQL, use o de 05_infra/docker-compose.yml (localhost:5433) com POSTGRES_DB=garra_engenharia_test após `alembic upgrade head`; se não houver, registre que não rodou. Não rode a suíte completa nesta tarefa. O PC tem pouca memória: um processo pesado por vez; não exporte o .env inteiro.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/runner-suite-retomada.md; decisões novas só como proposta no Doc. Não edite os documentos de gestão em 00_docs/projeto/ nem o BACKLOG.md, não crie pastas na raiz, não commite .env ou chaves. Commit: `feat(backend): espera de memória e retomada no runner da suíte (R-19)` com rodapé `Refs R-19`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T168 · Desempatar por id a ordenação das listagens de edificações e contratos
- **Status:** done
- **Origem:** status-0.13(dd)
- **Papel:** backend
- **Depende:** T165
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/repositories/edificacao_repository.py, 04_backend/app/repositories/contrato_repository.py, 04_backend/app/services/portal_service.py, 04_backend/tests/test_paginacao_desempate.py, 00_docs/backlog-auto/paginacao-desempate.md
- **Doc:** 00_docs/backlog-auto/paginacao-desempate.md
- **Pronto:** Listagens de edificações (equipe e portal) ordenam por (nome, id) e a de contratos por (numero, id); teste novo com nomes e números repetidos e page_size=1 percorre as páginas sem repetir nem omitir, em ordem de id nos empates; o teste novo, test_edificacoes.py, test_contratos.py, test_portal_cliente.py e ruff check . verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: o frontend passou a percorrer todas as páginas das edificações (T165, 00_docs/backlog-auto/seletores-edificacao.md), mas o backend ordena por coluna não única, então registros empatados podem se repetir ou sumir entre páginas (R-34). Pontos: `04_backend/app/repositories/edificacao_repository.py` (`list_paginated`, `order_by(Edificacao.nome)`), `04_backend/app/repositories/contrato_repository.py` (`order_by(Contrato.numero)` com offset/limit; `numero` não é único no modelo, confirme) e `04_backend/app/services/portal_service.py` (`listar_edificacoes`, `order_by(Edificacao.nome)`).

Acrescente `id` como segundo critério nas três consultas. Não mude filtros, contratos da API, schemas nem crie migration.

Teste novo em `04_backend/tests/test_paginacao_desempate.py`: crie pelo menos 8 edificações com o mesmo nome (marcador único por execução, para filtrar só as suas) e contratos com o mesmo número; percorra com page_size=1 e confira conjunto completo, sem repetição e em ordem crescente de id; cubra também a listagem do portal. Reaproveite os padrões de test_edificacoes.py, test_contratos.py e test_portal_cliente.py. O teste apaga apenas o que ele mesmo criou. Confirme que falha antes da correção e registre a saída.

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433; Docker em C:/Program Files/Docker/Docker/resources/bin), banco `garra_engenharia_test` (nunca o de dev), `alembic upgrade head` antes, venv `04_backend/.venv` do checkout principal se preciso, LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend, um arquivo por vez: `python -m pytest tests/test_paginacao_desempate.py`, `tests/test_edificacoes.py`, `tests/test_contratos.py`, `tests/test_portal_cliente.py`, e `ruff check .`. Se o banco não estiver no ar, registre que não rodou em vez de inventar resultado.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/paginacao-desempate.md; decisões novas só como proposta no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md, não commite .env ou chaves. Commit: `fix(backend): desempata por id as listagens de edificações e contratos (R-34)` com rodapé `Refs R-34`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T169 · Rodada única da suíte do backend no host e repetição isolada do desempenho do DOCX do LTIP
- **Status:** done
- **Origem:** status-0.15(cc)
- **Papel:** devops
- **Depende:** T167, T168
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/suite-completa-host-lote-r.md
- **Doc:** 00_docs/backlog-auto/suite-completa-host-lote-r.md
- **Pronto:** Doc com uma tabela por arquivo de todos os tests/test_*.py sobre um único commit (estado, passed/failed/skipped, duração), os totais, o resultado isolado de test_ltip_docx_fotos.py com a linha de métrica e o ruff; arquivos não rodados aparecem como não rodados, com o motivo e a memória medida, e a suíte não é declarada verde se faltar algum.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: devops (siga o .agent.md correspondente em .github/agents/). Esta tarefa mede; não altere código nem testes.

Contexto: a suíte do backend nunca rodou inteira sobre um mesmo commit (T161 e T166 pararam por falta de memória). Leia 00_docs/backlog-auto/suite-completa-conclusao-lote-q.md (seções Ambiente, Falhas e Para concluir a medição) e 00_docs/backlog-auto/runner-suite-retomada.md (opções de espera por memória e de retomada).

Ambiente: PostgreSQL DESCARTÁVEL como na T166 (`postgres:16-alpine`, `--rm`, `--tmpfs /var/lib/postgresql/data`, porta 127.0.0.1:5434, banco garra_engenharia_test, `alembic upgrade head`); MinIO local `garra-minio` com um bucket próprio desta tarefa (não toque em `relatorios-prediais`); LEGENDA_IA_PROVEDOR=fake, ENVIRONMENT=test, DEEPSEEK_API_KEY removida; leia de 05_infra/.env só as variáveis necessárias, sem imprimir valores nem exportar o arquivo inteiro. Docker em C:/Program Files/Docker/Docker/resources/bin. Venv `04_backend/.venv` do checkout principal, com cwd no 04_backend do worktree.

Passos, a partir de 04_backend, um comando por vez e sem outro build, pytest ou Playwright em paralelo:
1. `python -m app.scripts.rodar_suite --limite 600 --min-memoria-mb 400 --esperar-memoria-s 1800 --env-file <arquivo vazio> --relatorio <tmp>/suite.md` (confira os nomes das opções com `--help`). Se for interrompido, continue com `--retomar` do mesmo relatório; não faça commit antes de terminar a medição, pois a retomada exige o mesmo commit.
2. Isolado: `python -m app.scripts.rodar_suite test_ltip_docx_fotos.py --limite 300 --min-memoria-mb 1500 --esperar-memoria-s 1800 --env-file <arquivo vazio> --relatorio <tmp>/ltip.md` e copie a linha `239 fotos 1200px: total=...` do log. Se não houver 1500 MB, registre que não rodou.
3. `ruff check .`.
Se o Claude Code encerrar o processo por memória, não fique reiniciando e não defina variáveis para desligar essa proteção: registre o que rodou. Para cada falha, registre o trecho relevante, a causa provável e a correção proposta, sem aplicá-la.

Ao terminar, pare só os containers que você criou e remova só o bucket que criou. Nunca rode prune nem apague imagens ou volumes.

Siga a "Regra de pronto" do BACKLOG.md: registre commit medido, ambiente, comandos e saídas em 00_docs/backlog-auto/suite-completa-host-lote-r.md (copie as tabelas para o Doc, pois <tmp> não é permanente). Não edite 00_docs/projeto/ nem o BACKLOG.md, não commite .env ou chaves. Commit: `docs(backend): rodada única da suíte no host (R-19)` com rodapé `Refs R-19`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T170 · Rodar em container os testes de WeasyPrint sobre o código integrado
- **Status:** done
- **Origem:** status-0.15(cc)-container
- **Papel:** devops
- **Depende:** T169
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/suite-weasyprint-container.md
- **Doc:** 00_docs/backlog-auto/suite-weasyprint-container.md
- **Pronto:** Doc com o resultado de cada um dos 10 arquivos de WeasyPrint rodados em container (passed, failed, skipped, duração ou motivo de não ter rodado), prova de que app.__file__ aponta para o código do worktree, o commit medido e a limpeza dos containers criados.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: devops (siga o .agent.md correspondente em .github/agents/). Esta tarefa mede; não altere código, testes nem arquivos de infraestrutura.

Contexto: os testes que geram PDF real com WeasyPrint não rodam no host Windows e a passada em container nunca foi feita (T161, T166). Leia em 00_docs/backlog-auto/suite-completa-conclusao-lote-q.md a seção Comandos (passo 4 preparado) e Para concluir a medição.

Arquivos, em 04_backend/tests/: test_legenda_relatorio_ltip_rfip.py, test_legenda_relatorio_vistorias.py, test_ltip_pipeline.py, test_pipelines_url_fetcher.py, test_rfip_pipeline.py, test_rfo_contexto.py, test_vistoria_cautelar_pipeline.py, test_vistoria_cautelar_templates.py, test_vistoria_residencial_pipeline.py, test_vistoria_residencial_templates.py. Confira se há outros arquivos novos que dependam de WeasyPrint e inclua-os.

Ambiente: Docker em C:/Program Files/Docker/Docker/resources/bin. Use a imagem local `garra-t122-backend:latest` (`--pull never`; se não existir, construa a partir de 05_infra conforme o README de lá, com tag própria, ou registre que não rodou). PostgreSQL descartável (`postgres:16-alpine`, `--rm`, tmpfs) na rede `garra-net`, banco garra_engenharia_test com `alembic upgrade head`; MinIO local com bucket próprio desta tarefa (não toque em `relatorios-prediais`). Monte o worktree somente leitura em /repo, com `-w /repo/04_backend`; LEGENDA_IA_PROVEDOR=fake, ENVIRONMENT=test, sem DEEPSEEK_API_KEY; passe só as variáveis necessárias, sem imprimir valores. No Git Bash, evite a conversão de caminhos (use PowerShell). Antes de testar, confirme dentro do container que `app.__file__` aponta para /repo/04_backend/app.

Rode um arquivo por vez, em um `docker run --rm` cada, com `--entrypoint timeout ... -s KILL 600 python -m pytest tests/<arquivo> -q -p no:cacheprovider -rfEsxX --tb=short` (o timeout aqui é o do Linux do container). O PC já ficou sem memória: nada em paralelo; se a memória não permitir, registre o que ficou de fora. Para cada falha, registre trecho, causa provável e correção proposta, sem aplicá-la.

Ao terminar, pare só os containers que você criou. Nunca rode prune nem apague imagens ou volumes.

Siga a "Regra de pronto" do BACKLOG.md: registre commit, ambiente, comandos e saídas em 00_docs/backlog-auto/suite-weasyprint-container.md. Não edite 00_docs/projeto/ nem o BACKLOG.md, não altere 01_output-context/, não commite .env ou chaves. Commit: `docs(backend): testes de WeasyPrint em container (R-19)` com rodapé `Refs R-19`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

---

## Bloco S — Ordenação determinística, imagem do WeasyPrint e PDF real do RFO

### T171 · Corrigir a referência de decisão e documentar o fallback da URL da API no deploy-pages.yml
- **Status:** done
- **Origem:** status-0.11(x)
- **Papel:** devops
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** .github/workflows/deploy-pages.yml, 00_docs/backlog-auto/deploy-pages-referencias.md
- **Doc:** 00_docs/backlog-auto/deploy-pages-referencias.md
- **Pronto:** Os comentários de deploy-pages.yml citam as decisões corretas, conferidas em decisoes.md; o diff do workflow altera só linhas de comentário; o YAML continua carregando sem erro (ou o Doc diz por que não foi verificado); o Doc registra a análise do fallback para o Render e, se couber, uma decisão proposta.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: devops (siga o .agent.md correspondente em .github/agents/).

Contexto: `.github/workflows/deploy-pages.yml` publica o front no GitHub Pages. Os comentários citam 'DEC-59 (go-live no Render)' no topo do arquivo e junto de `NEXT_PUBLIC_API_URL`, mas em 00_docs/projeto/decisoes.md o título da DEC-59 trata de retenção da resposta da IA, cidade/uf e logout multiaba; o go-live no Render + Pages com API fixa parece ser a DEC-60. A pendência status 0.11 (x) pede rever essa referência e o fallback `vars.API_URL_PROD || 'https://garra-backend.onrender.com/api/v1'`.

Passos:
1. Leia só as seções DEC-55, DEC-57, DEC-59, DEC-60 e DEC-61 de 00_docs/projeto/decisoes.md e confirme qual decisão sustenta cada comentário. Anote se alguma ainda é só proposta.
2. Corrija apenas os comentários do workflow. Não mude gatilhos, condições, passos, variáveis nem o valor do fallback.
3. Analise o fallback: o que acontece no build se `API_URL_PROD` não existir, quais testes ou scripts dependem dessa URL ou da origem (procure ORIGEM_FRONT_PRODUCAO e onrender em 03_frontend, 04_backend/app, 04_backend/tests e 05_infra, sem varrer node_modules nem .venv) e quais as opções (manter ou falhar o build sem a variável). Registre como proposta no Doc; a escolha é do dono.
4. Confira que o diff do workflow só tem linhas de comentário (`git diff .github/workflows/deploy-pages.yml`) e que o YAML carrega (por exemplo com `yaml.safe_load` no venv 04_backend/.venv, se PyYAML estiver instalado; não instale nada).

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/deploy-pages-referencias.md; decisões novas só como proposta no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md, não crie pastas na raiz, não commite .env ou chaves. Commit: `docs(infra): referências de decisão no deploy do Pages (DEC-60)` com rodapé `Refs DEC-60` (ajuste o id se a sua conferência indicar outro). Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T172 · Desempatar a ordenação das listagens não paginadas e dos dados de relatório
- **Status:** done
- **Origem:** DEC-75
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/api/v1/responsaveis.py, 04_backend/app/repositories/visita_repository.py, 04_backend/app/repositories/ocorrencia_repository.py, 04_backend/app/services/portal_service.py, 04_backend/app/services/relatorio_service.py, 04_backend/app/services/legenda_ia/contexto.py, 04_backend/tests/test_ordenacao_desempate_listas.py, 00_docs/backlog-auto/ordenacao-desempate-listas.md
- **Doc:** 00_docs/backlog-auto/ordenacao-desempate-listas.md
- **Pronto:** Doc com a tabela de todos os order_by de 04_backend/app (arquivo, colunas, única ou não, ação); toda listagem que podia empatar termina em coluna única; teste novo com valores repetidos falha antes (ou o Doc explica por que o empate não reproduz) e passa depois; os testes das áreas tocadas e ruff check . verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: a T168 (00_docs/backlog-auto/paginacao-desempate.md) acrescentou `id` como desempate às listagens paginadas de edificações e contratos. A DEC-75 (proposta) registra que as demais listagens não foram auditadas. Ordenar por coluna não única deixa a ordem de telas e de relatórios variável entre execuções.

Pontos de partida (confirme e procure outros, inclusive ordenação em memória em app/services/report_generator/): app/api/v1/responsaveis.py (`order_by(Responsavel.nome)`), app/repositories/visita_repository.py (`VisitaMaoObra.funcao`, `VisitaMedicao.descricao`), app/repositories/ocorrencia_repository.py e app/services/portal_service.py (`seq_numero`; verifique no modelo e nas migrations se é único no escopo da consulta), portal_service.py (`Contrato.created_at`, `Relatorio.emitido_em`/`versao`), app/services/relatorio_service.py (`emitido_em`, `tipo`, `versao`), app/services/legenda_ia/contexto.py (`ContratoNbr.codigo_nbr`). Tudo em 04_backend/.

Para cada consulta que possa empatar, acrescente a chave única (`id`) como último critério. Onde já houver unicidade garantida, não mude e registre o motivo. Não altere filtros, schemas, contratos da API nem crie migration. Se precisar mudar um arquivo fora dos listados no campo Toca, registre o motivo no Doc.

Teste novo em 04_backend/tests/test_ordenacao_desempate_listas.py, com registros próprios de valores repetidos (marcador único por execução) e conferência da ordem por id nos empates; apague só o que o teste criar. Siga o padrão de tests/test_paginacao_desempate.py. Rode o teste antes da correção e registre a saída.

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433; Docker em C:/Program Files/Docker/Docker/resources/bin), banco garra_engenharia_test (nunca o de dev), `alembic upgrade head` antes, venv 04_backend/.venv do checkout principal se o worktree não tiver, LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend, um arquivo por vez: o teste novo e os testes existentes de responsáveis, visitas, ocorrências, portal, relatórios e contexto da legenda IA; depois `ruff check .`. Se o banco não estiver no ar, registre que não rodou. O PC tem pouca memória: um processo pesado por vez; o `timeout` do MSYS não encerra o pytest.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/ordenacao-desempate-listas.md; decisões novas só como proposta no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md, não commite .env ou chaves. Commit: `fix(backend): desempate por id nas listagens restantes (R-34)` com rodapé `Refs R-34`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T173 · Instalar libharfbuzz-subset0 nas imagens do backend e repetir a passada de WeasyPrint
- **Status:** done
- **Origem:** R-35
- **Papel:** devops
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/Dockerfile, 04_backend/Dockerfile.render, 00_docs/backlog-auto/weasyprint-harfbuzz-subset.md
- **Doc:** 00_docs/backlog-auto/weasyprint-harfbuzz-subset.md
- **Pronto:** Os dois Dockerfiles instalam libharfbuzz-subset0; as imagens construídas com tag própria (ou o motivo registrado de não construir) carregam a biblioteca; os arquivos de WeasyPrint rodam em container sem o DeprecationWarning de HarfBuzz-Subset; o Doc traz o resultado por arquivo e a comparação de tamanho de um PDF antes e depois.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: devops (siga o .agent.md correspondente em .github/agents/).

Contexto: a T170 (00_docs/backlog-auto/suite-weasyprint-container.md; leia Ambiente, Comandos, observação 1 e a lista dos 10 arquivos) viu em 9 dos 10 arquivos o DeprecationWarning 'HarfBuzz-Subset will be required by future versions of WeasyPrint'. 04_backend/Dockerfile e 04_backend/Dockerfile.render não instalam a biblioteca e requirements.txt aceita weasyprint>=69.0 sem teto (R-35).

Passos:
1. Acrescente `libharfbuzz-subset0` ao `apt-get install` dos dois Dockerfiles, sem outras mudanças e sem fixar versão do WeasyPrint.
2. Construa as duas imagens com tags próprias desta tarefa (não sobrescreva tags existentes), uma de cada vez. Docker em C:/Program Files/Docker/Docker/resources/bin; confira em 05_infra/README.md o contexto de build de cada Dockerfile. Se o build não puder baixar pacotes, registre e conclua o resto. Não altere o MinIO das imagens nem do CI (00_docs/backlog-auto/habilitar-minio.md é ação humana).
3. Confirme a biblioteca nas imagens (`ldconfig -p | grep harfbuzz-subset`).
4. Repita na imagem de desenvolvimento nova a passada da T170: um arquivo por `docker run --rm`, worktree montado somente leitura em /repo, PostgreSQL descartável com tmpfs e banco garra_engenharia_test após `alembic upgrade head`, bucket próprio no MinIO local (não toque em relatorios-prediais), LEGENDA_IA_PROVEDOR=fake, ENVIRONMENT=test, sem DEEPSEEK_API_KEY. Prove que app.__file__ aponta para o worktree. Se a imagem não trouxer pytest, siga o que a T170 fez.
5. Na imagem do Render, verifique ao menos que um HTML simples vira PDF com WeasyPrint sem o aviso.
6. Gere o mesmo PDF de teste na imagem antiga (se ainda existir `garra-t122-backend:latest`) e na nova, em diretório temporário, e compare tamanho e número de páginas. A conferência visual fica com a HT-09: não a declare feita.

O PC já ficou sem memória: um build ou pytest por vez. Pare só os containers que você criou. Nunca rode prune nem apague imagens ou volumes. Não altere 01_output-context/.

Siga a "Regra de pronto" do BACKLOG.md: registre commit, comandos e saídas em 00_docs/backlog-auto/weasyprint-harfbuzz-subset.md; rode `ruff check .` em 04_backend; decisões novas só como proposta no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md, não commite .env ou chaves. Commit: `build(backend): instala libharfbuzz-subset0 nas imagens (R-35)` com rodapé `Refs R-35`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T174 · Teste que gera o PDF real do RFO com WeasyPrint em container
- **Status:** done
- **Origem:** status-0.18(jj)
- **Papel:** backend
- **Depende:** T172, T173
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_rfo_pipeline_pdf.py, 00_docs/backlog-auto/rfo-pdf-real-container.md
- **Doc:** 00_docs/backlog-auto/rfo-pdf-real-container.md
- **Pronto:** Teste novo gera o PDF do RFO com WeasyPrint real a partir de dados sintéticos com fotos, confere assinatura %PDF, número de páginas e textos esperados, e passa em container; no host sem as bibliotecas ele é pulado com motivo claro; ruff check . verde; Doc com comandos e saída.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: a T170 (00_docs/backlog-auto/suite-weasyprint-container.md, observação 2) constatou que nenhum teste da lista de WeasyPrint gera o PDF real do RFO. Código: 04_backend/app/services/report_generator/rfo_pipeline.py e rfo_contexto.py; templates em 04_backend/templates/rfo/ (layout.json, rfo_template.html.j2). Veja como tests/test_ltip_pipeline.py, tests/test_rfip_pipeline.py, tests/test_rfo_contexto.py e tests/test_pipelines_url_fetcher.py montam dados, tratam a ausência do WeasyPrint e bloqueiam URLs externas.

Crie 04_backend/tests/test_rfo_pipeline_pdf.py, com dados sintéticos (nada do cliente), incluindo ocorrências e imagens pequenas geradas em memória, passando pelo caminho de código usado na emissão (sem mock do WeasyPrint). Confira: bytes começam com %PDF, há ao menos uma página e o texto extraído (use pypdf ou pdfplumber se já estiverem nas dependências) contém identificadores do contexto sintético, como edificação, contrato e uma ocorrência. Não acesse a rede. Sem as bibliotecas nativas, pule com motivo explícito, como os outros testes fazem. Não altere código de produção nem templates: se o teste revelar defeito, registre trecho, causa e correção proposta no Doc e marque o caso como xfail estrito com o motivo.

Execução: em container, como na T170 (Docker em C:/Program Files/Docker/Docker/resources/bin; imagem local de desenvolvimento com WeasyPrint, preferindo a construída na tarefa de libharfbuzz-subset0 descrita em 00_docs/backlog-auto/weasyprint-harfbuzz-subset.md; `--pull never`; worktree somente leitura em /repo com `-w /repo/04_backend`; `-p no:cacheprovider`). Se o conftest ou o teste precisarem de banco, use PostgreSQL descartável com tmpfs, banco garra_engenharia_test e `alembic upgrade head`; LEGENDA_IA_PROVEDOR=fake, ENVIRONMENT=test. No host, rode o teste para registrar se passa ou é pulado, e `ruff check .` em 04_backend com o venv 04_backend/.venv. Um processo pesado por vez; pare só os containers que criou; nunca rode prune nem apague imagens ou volumes. Não altere 01_output-context/.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/rfo-pdf-real-container.md; decisões novas só como proposta no Doc. A conferência visual (HT-09) continua humana. Não edite 00_docs/projeto/ nem o BACKLOG.md, não commite .env ou chaves. Commit: `test(backend): PDF real do RFO em container (R-19)` com rodapé `Refs R-19`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T175 · Confirmar se o DOCX do RFO também omite a descrição das ocorrências estruturadas
- **Status:** done
- **Origem:** R-36
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_rfo_docx_ocorrencias.py, 00_docs/backlog-auto/rfo-docx-ocorrencias.md
- **Doc:** 00_docs/backlog-auto/rfo-docx-ocorrencias.md
- **Pronto:** Doc responde com evidência (trecho do template e saída do teste) se o DOCX do RFO imprime ou não a `descricao` das ocorrências; teste novo em tests/test_rfo_docx_ocorrencias.py gera o DOCX real, lê o texto com python-docx e afirma o comportamento observado (xfail estrito se for lacuna, teste normal se o DOCX imprime); o teste roda e a saída é registrada; nenhum template, código de app ou original em 01_output-context/ alterado; ruff check no arquivo novo limpo.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: o risco R-36 (00_docs/projeto/riscos.md, somente leitura) registra que o template PDF do RFO (04_backend/templates/rfo/rfo_template.html.j2) só imprime `visita.observacoes_lista` e não faz laço sobre `ocorrencias`, de modo que a `descricao` das ocorrências estruturadas não chega ao PDF. O teste 04_backend/tests/test_rfo_pipeline_pdf.py (T174, doc 00_docs/backlog-auto/rfo-pdf-real-container.md) registra isso como xfail estrito. Não está confirmado se o DOCX (04_backend/templates/rfo/rfo_template.docx, gerado por docxtpl em app/services/report_generator/rfo_pipeline.py) tem a mesma lacuna.

O que fazer: (1) leia o pipeline e inspecione o rfo_template.docx (extraia o document.xml com zipfile e procure laços `{%p for ... %}` e as variáveis de ocorrência); (2) em 04_backend/tests/test_rfo_docx_ocorrencias.py gere o DOCX do RFO com um contexto que contenha uma ocorrência com `descricao` de marcador único (siga a montagem de contexto de test_rfo_pipeline_pdf.py/test_rfo_contexto.py) e leia o texto resultante com python-docx; afirme o comportamento observado — se a descrição NÃO aparece, use `pytest.mark.xfail(strict=True, reason=...)` apontando R-36; se aparece, teste normal; (3) Doc: resposta, evidência e a recomendação (como proposta, sem decidir; a decisão sobre incluir a seção é HUMANA, HT-09). Não altere templates, código de app nem 01_output-context/.

Ambiente: se o teste não precisar de banco, rode sem; senão PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), banco garra_engenharia_test, LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend: `pytest tests/test_rfo_docx_ocorrencias.py` (com pytest-timeout), depois `ruff check tests/test_rfo_docx_ocorrencias.py`. Um processo pesado por vez; o `timeout` do MSYS não encerra o pytest.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/rfo-docx-ocorrencias.md. Não edite 00_docs/projeto/ nem o BACKLOG.md, não commite .env ou chaves. Commit: `test(backend): confirma se o DOCX do RFO imprime a descrição das ocorrências (R-36)` com rodapé `Refs R-36` e a linha Co-Authored-By exigida. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

## Bloco T — Sugestões do cliente: cadastro de contrato, contratante e local do serviço

Tarefas com prefixo **G** (GTxxx) vêm das sugestões do cliente (Garra) em `00_docs/cliente_sugestoes/`.

### GT175 · Campos novos de local do serviço, contrato e contratante no backend
- **Status:** done
- **Origem:** cliente-sugestoes-cadastro-backend
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/models/edificacao.py, 04_backend/app/models/contrato.py, 04_backend/app/models/responsavel.py, 04_backend/app/schemas/edificacao.py, 04_backend/app/schemas/contrato.py, 04_backend/app/schemas/responsavel.py, 04_backend/app/repositories/edificacao_repository.py, 04_backend/app/repositories/contrato_repository.py, 04_backend/app/services/contrato_service.py, 04_backend/app/api/v1/contratos.py, 04_backend/alembic/versions, 04_backend/tests/test_cadastro_campos_cliente.py, 00_docs/backlog-auto/GT175-cadastro-campos-backend.md
- **Doc:** 00_docs/backlog-auto/GT175-cadastro-campos-backend.md
- **Pronto:** Migration nova (com downgrade) cria as colunas listadas no prompt, todas anuláveis; schemas de criação, atualização e leitura expõem os campos com as validações pedidas; PUT de Edificação, Contrato e Responsável preserva os campos novos ausentes no corpo; contratante_id inexistente é recusado com erro em português; teste novo cobre criação, leitura, atualização, preservação e validações; os testes existentes de edificações, contratos e responsáveis e `ruff check .` verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: o cliente pediu (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md §6, blocos Edificação e Contrato de serviço) mais informação no cadastro sobre o contrato, o contratante e o local do serviço. Hoje a Edificação (app/models/edificacao.py) tem nome, endereço, CEP, cidade, UF, tipologia, sistema_construtivo (texto livre), descrição de pavimentos e área total; o Contrato (app/models/contrato.py) já tem `contratante_id` (FK para responsaveis), mas não tem data de assinatura nem valor; o Responsável (app/models/responsavel.py, usado também como contratante, tipo "contratante" ou "sindico") não tem endereço nem representante legal.

Acrescente, todas anuláveis e opcionais na API:
- Edificação (local do serviço): `bairro` (String(120)), `ano_construcao` (Integer, de 1800 até o ano corrente), `numero_pavimentos` (Integer >= 0), `numero_unidades` (Integer >= 0), `area_terreno_m2` (Float >= 0), `contato_local_nome` (String(120)), `contato_local_telefone` (String(40)), `orientacoes_acesso` (Text: ponto de referência, portaria, horários).
- Contrato: `data_assinatura` (Date), `valor_contrato` (Numeric(14,2) >= 0; serializar como número decimal na API).
- Responsável: `endereco` (Text) e `representante_legal` (String(160): quem assina pela pessoa jurídica, ex.: síndico do condomínio).

Regras:
1. Uma migration Alembic nova, encadeada ao head atual (`alembic heads` deve dar um só), com `downgrade()` que remove exatamente essas colunas. Sem dados default e sem backfill.
2. Validações nos schemas Pydantic (mensagens em português); texto vazio ou só espaços vira `None`, como já é feito com `cidade`/`uf`.
3. O PUT de Edificação já preserva `cidade`/`uf` ausentes (00_docs/backlog-auto/edificacao-put-preserva-cidade-uf.md, `CAMPOS_PRESERVAVEIS_AUSENTES` em app/repositories/edificacao_repository.py). Estenda o mesmo critério aos campos novos da Edificação e aplique-o aos campos novos de Contrato e Responsável, para que clientes antigos que não enviam os campos não os apaguem. Localize o repositório/serviço de Contrato e de Responsável que fazem o update e mude só o necessário; se precisar tocar arquivo fora do campo Toca (por exemplo app/api/v1/responsaveis.py ou um repositório de responsáveis), registre o motivo no Doc.
4. Confira se a criação/atualização de Contrato valida que `contratante_id` existe; se não validar, recuse com 422 (ou o padrão de erro já usado para `fiscal_id`) e mensagem em português.
5. Não altere os templates nem os contextos de relatório (app/services/report_generator/): a estrutura dos laudos segue os modelos do cliente. Registre no Doc, como proposta, onde cada campo novo poderia aparecer nos relatórios.
6. Atualize seeds de demonstração (app/scripts/seed_demo.py) só se quebrarem; dados sempre fictícios.

Teste novo em 04_backend/tests/test_cadastro_campos_cliente.py (siga o padrão de tests/test_edificacao_cidade_uf.py e tests/test_contratos.py, com marcador único por execução e limpeza só do que criar): criar e ler com os campos, PUT sem os campos preserva, PUT com `null` zera, validações (ano fora da faixa, negativos, valor negativo) dão 422, contratante inexistente é recusado.

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433; Docker em C:/Program Files/Docker/Docker/resources/bin), banco garra_engenharia_test (nunca o de dev), `alembic upgrade head` antes e confira `alembic downgrade -1` seguido de `alembic upgrade head` no banco de teste. Venv 04_backend/.venv do checkout principal se o worktree não tiver, LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend, um arquivo por vez: o teste novo, test_edificacoes.py, test_edificacao_cidade_uf.py, test_contratos.py, test_responsaveis.py, test_responsaveis_update.py; depois `ruff check .`. O PC tem pouca memória: um processo pesado por vez; o `timeout` do MSYS não encerra o pytest.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/GT175-cadastro-campos-backend.md, incluindo a tabela campo → tipo → validação → onde aparece na API. Não edite 00_docs/projeto/ nem o BACKLOG.md, não commite .env ou chaves. Commit: `feat(backend): campos de local do serviço, contrato e contratante (GT175)` com rodapé `Refs GT175`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT176 · Formulário de Edificação com sistema construtivo em lista e dados do local do serviço
- **Status:** done
- **Origem:** cliente-sugestoes-cadastro-edificacao
- **Papel:** frontend
- **Depende:** GT175
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/app/edificacoes, 03_frontend/lib/types.ts, 03_frontend/lib/opcoes-cadastro.ts, 03_frontend/e2e/edificacoes-contratos.spec.ts, 00_docs/backlog-auto/GT176-edificacao-form-cliente.md
- **Doc:** 00_docs/backlog-auto/GT176-edificacao-form-cliente.md
- **Pronto:** O campo Sistema construtivo é um seletor com a lista do prompt e a opção "Outro (especificar)" que abre um campo de texto; valor salvo fora da lista aparece como Outro com o texto preservado; o formulário e o detalhe da Edificação mostram os campos novos do GT175 agrupados; `npm run lint` e `npm run build` verdes; o Doc registra o resultado (e o do E2E de edificações, se rodou).
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: frontend (siga o .agent.md correspondente em .github/agents/).

Contexto: o cliente pediu que o campo SISTEMA CONSTRUTIVO da Edificação seja escolhido por lista e que o cadastro traga mais dados do local do serviço. O backend (GT175, 00_docs/backlog-auto/GT175-cadastro-campos-backend.md) acrescentou à Edificação: `bairro`, `ano_construcao`, `numero_pavimentos`, `numero_unidades`, `area_terreno_m2`, `contato_local_nome`, `contato_local_telefone`, `orientacoes_acesso`. Leia o Doc do GT175 para nomes e validações exatos. Formulário atual: 03_frontend/app/edificacoes/edificacao-form.tsx; detalhe: 03_frontend/app/edificacoes/detalhe/page.tsx; tipos: 03_frontend/lib/types.ts.

Passos:
1. Crie 03_frontend/lib/opcoes-cadastro.ts com a constante `SISTEMAS_CONSTRUTIVOS` (texto gravado = rótulo exibido), nesta ordem: "Concreto armado moldado in loco com vedação em alvenaria", "Alvenaria estrutural", "Alvenaria convencional (sem estrutura independente)", "Paredes de concreto moldadas in loco", "Estrutura pré-fabricada de concreto", "Estrutura metálica", "Estrutura mista (concreto e aço)", "Light steel frame", "Wood frame", e a opção "Outro (especificar)". Comente no arquivo que a lista é proposta e depende de confirmação da Garra (AGENTS_CLIENTE.md, listas [PREENCHER]).
2. No formulário, troque o Input de sistema construtivo por um Select com essas opções. "Outro (especificar)" mostra um Input de texto obrigatório enquanto selecionado; o valor gravado é o texto digitado. Ao editar uma Edificação cujo valor não está na lista (ex.: "concreto armado com vedação em alvenaria" do seed), selecione Outro e preencha o texto com o valor atual, sem perdê-lo. Vazio continua permitido (grava null).
3. Reorganize o formulário em grupos com título discreto: "Identificação e endereço" (nome, endereço, bairro, CEP, cidade, UF), "Características da edificação" (tipologia, sistema construtivo, ano de construção, nº de pavimentos, nº de unidades, área total, área do terreno, descrição de pavimentos) e "Contato e acesso no local" (nome e telefone do contato, orientações de acesso). Validação no cliente espelhando o backend (inteiros não negativos, ano na faixa), mensagens em português, erros 422 do backend mapeados para o campo como já é feito com UF. Envie todos os campos no PUT.
4. No detalhe da Edificação, mostre os campos novos nos mesmos grupos, com traço quando vazio.
5. Mantenha o visual atual (componentes de components/ui e tokens existentes); não altere regras de negócio.
6. Se e2e/edificacoes-contratos.spec.ts preenche o sistema construtivo como texto, ajuste para o seletor.

Validação: em 03_frontend, `npm run lint` e `npm run build`, um de cada vez. Se o ambiente permitir (backend e banco de 05_infra no ar), rode só `npx playwright test e2e/edificacoes-contratos.spec.ts`; se não, registre que não rodou.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/GT176-edificacao-form-cliente.md. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(frontend): sistema construtivo por lista e dados do local do serviço (GT176)` com rodapé `Refs GT176`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT177 · Formulário de Contrato com seletores de responsáveis, contratante e dados do contrato
- **Status:** done
- **Origem:** cliente-sugestoes-cadastro-contrato
- **Papel:** frontend
- **Depende:** GT175, GT176
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 03_frontend/app/contratos, 03_frontend/app/responsaveis, 03_frontend/lib/types.ts, 03_frontend/lib/responsaveis.ts, 03_frontend/e2e/edificacoes-contratos.spec.ts, 03_frontend/e2e/dashboard.spec.ts, 00_docs/backlog-auto/GT177-contrato-form-cliente.md
- **Doc:** 00_docs/backlog-auto/GT177-contrato-form-cliente.md
- **Pronto:** Fiscal, responsável legal e RTE são escolhidos por seletor (sem digitar UUID); o contrato tem seletor de contratante e campos de data de assinatura e valor; o formulário de Responsável tem endereço e representante legal; o detalhe do contrato mostra blocos Contratante e Local do serviço; `npm run lint` e `npm run build` verdes; specs E2E que preenchiam UUID ajustados; o Doc registra o resultado.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: frontend (siga o .agent.md correspondente em .github/agents/).

Contexto: o cliente pediu mais informação no cadastro sobre o contrato e o contratante (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md §6, Contrato de serviço). Em 03_frontend/app/contratos/contrato-form.tsx, `fiscal_id`, `responsavel_legal_id` e `rte_id` ainda são digitados como UUID (o comentário do componente diz que faltava `GET /responsaveis`, que hoje existe em 04_backend/app/api/v1/responsaveis.py), e o `contratante_id`, que já existe no backend, não aparece no formulário. O GT175 (00_docs/backlog-auto/GT175-cadastro-campos-backend.md) acrescentou `data_assinatura` e `valor_contrato` ao Contrato e `endereco` e `representante_legal` ao Responsável; leia o Doc para nomes e validações exatos. O GT176 (00_docs/backlog-auto/GT176-edificacao-form-cliente.md) já mexeu em lib/types.ts e criou lib/opcoes-cadastro.ts.

Passos:
1. Crie 03_frontend/lib/responsaveis.ts com uma função que lista os responsáveis (confira no backend se a listagem pagina; se paginar, busque todas as páginas como lib/edificacoes.ts faz em `listarTodasEdificacoes`).
2. No formulário de Contrato, troque os campos de UUID por Select com nome (e CREA ou CPF/CNPJ quando houver) dos responsáveis: fiscal (tipos fiscal primeiro), responsável legal e RTE de cada executora. Acrescente o seletor de Contratante (tipos contratante e síndico primeiro, opção vazia permitida) e um link para /responsaveis para cadastrar quem não estiver na lista. Valor salvo que não esteja na lista continua selecionado e visível (mostre o id), como o formulário de Responsável já faz com `tipo`.
3. Acrescente ao Contrato os campos Data de assinatura e Valor do contrato (R$, aceita vírgula decimal, envia número). No número do contrato, use placeholder "NNN/AAAA" (padrão citado pelo cliente), sem bloquear outros formatos. Agrupe o formulário em "Dados do contrato", "Contratante", "Responsável técnico e ART", "Empresas executoras" e "NBRs aplicáveis".
4. No formulário de Responsável (03_frontend/app/responsaveis/responsavel-form.tsx), acrescente Endereço e Representante legal e envie-os no PUT.
5. No detalhe do contrato (03_frontend/app/contratos/detalhe/page.tsx), mostre: bloco Contratante (nome, CPF/CNPJ, representante legal, endereço, telefone, e-mail) e bloco Local do serviço (nome, endereço, bairro, cidade/UF, contato no local e orientações de acesso da edificação, com link para a edificação), além de data de assinatura e valor. Traço quando vazio.
6. Atualize e2e/edificacoes-contratos.spec.ts e e2e/dashboard.spec.ts se preenchem os campos de UUID, para usar os seletores.
7. Mantenha o visual atual e não altere regras de negócio.

Validação: em 03_frontend, `npm run lint` e `npm run build`, um de cada vez. Se o ambiente permitir (backend e banco de 05_infra no ar), rode só os dois specs E2E acima; se não, registre que não rodou.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saída em 00_docs/backlog-auto/GT177-contrato-form-cliente.md. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(frontend): contrato com contratante, seletores de responsáveis e dados do contrato (GT177)` com rodapé `Refs GT177`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT178 · Analisar as sugestões do cliente contra o sistema e propor as próximas tarefas
- **Status:** done
- **Origem:** cliente-sugestoes-analise
- **Papel:** analista
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 00_docs/cliente_sugestoes/analise-lacunas.md
- **Doc:** 00_docs/cliente_sugestoes/analise-lacunas.md
- **Pronto:** `00_docs/cliente_sugestoes/analise-lacunas.md` traz, para cada requisito dos dois documentos do cliente, a situação (atendido, parcial, ausente, depende de aditivo ou de decisão da Garra) com evidência de caminho no código, e a lista priorizada de tarefas propostas no formato do BACKLOG.md (sem gravá-las no BACKLOG.md).
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: analista.

Contexto: o cliente (Garra Engenharia) entregou dois documentos de sugestões em 00_docs/cliente_sugestoes/: AGENTS_CLIENTE.md (contexto do negócio, perfis, tipos de relatório, modelo de domínio, regras, geração de documentos, editor de anotações, segurança) e Especificacao_Integracao_Claude.md (Fase 1: API REST documentada, tokens pessoais, exportação completa; Fase 2: conector MCP, que depende de termo aditivo). O sistema atual está em 03_frontend e 04_backend; requisitos e decisões em 00_docs/estudo-do-contexto.md, 00_docs/arquitetura.md e 00_docs/projeto/decisoes.md (leia só as seções relevantes). As tarefas GT175 a GT177 tratam do cadastro de contrato, contratante e local do serviço.

Passos:
1. Liste cada requisito verificável dos dois documentos (uma linha por requisito, com a seção de origem).
2. Para cada um, dê a situação: atendido, parcial, ausente, depende de aditivo (o próprio documento diz) ou depende de decisão da Garra ([PREENCHER]/[DECIDIR]). Cada situação leva evidência: caminho de arquivo, rota da API, teste ou decisão (DEC-XX) que você conferiu. Onde não der para saber, escreva "não determinado".
3. Aponte conflitos entre as sugestões e decisões já tomadas (ex.: stack, PDF, IA de legenda, hospedagem fora do Brasil), sem resolvê-los.
4. Liste as perguntas que precisam de resposta da Garra antes de implementar.
5. Proponha no máximo 10 tarefas priorizadas para os itens ausentes ou parciais que não dependem de aditivo nem de decisão pendente, no formato do BACKLOG.md (título, Papel, Depende, Ambiente, Dificuldade, Toca, Doc, Pronto e Prompt), com ids GT a partir de GT179. Não grave essas tarefas no BACKLOG.md.

Escreva em português do Brasil. Só altere 00_docs/cliente_sugestoes/analise-lacunas.md: não altere código, testes, os dois documentos do cliente nem 00_docs/projeto/. Não invente regra técnica, norma ou texto-padrão de laudo. Siga a "Regra de pronto" do BACKLOG.md. Commit: `docs(cliente): análise de lacunas das sugestões do cliente (GT178)` com rodapé `Refs GT178`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```


## Bloco U — Sugestões do cliente: lacunas apontadas na análise GT178

Tarefas propostas em `00_docs/cliente_sugestoes/analise-lacunas.md` §4 (itens que não dependem de aditivo nem de decisão da Garra).

### GT179 · GUT inteiro de 1 a 5 e pontuação GUT calculada na API
- **Status:** done
- **Origem:** cliente-sugestoes-GT179
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/schemas/ocorrencia.py, 04_backend/app/services/ocorrencia_service.py, 04_backend/tests/test_ocorrencias_gut.py, 00_docs/backlog-auto/GT179-gut-inteiro-pontuacao.md
- **Doc:** 00_docs/backlog-auto/GT179-gut-inteiro-pontuacao.md
- **Pronto:** Criar ou atualizar ocorrência com G, U ou T fora de 1..5 ou não inteiro dá 422 com mensagem em português; `OcorrenciaRead` expõe `pontuacao_gut` (G×U×T, ou null se faltar nota) calculada pelo servidor e não aceita na entrada; teste novo cobre faixa, não inteiro, null e cálculo; testes de ocorrências, `test_ltip_pipeline.py` e `ruff check .` verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: o cliente (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md §6 e §7; análise em 00_docs/cliente_sugestoes/analise-lacunas.md, A-50 e A-56) pede Gravidade, Urgência e Tendência inteiras de 1 a 5 e pontuação GUT = G × U × T calculada pelo sistema. Hoje `gut_gravidade`, `gut_urgencia` e `gut_tendencia` são float sem faixa (app/models/ocorrencia.py:56-58, app/schemas/ocorrencia.py:25-27) e a pontuação só é calculada no pipeline do LTIP (app/services/report_generator/ltip_pipeline.py:124-129, DEC-33).

Passos:
1. Antes de mudar, consulte no banco de teste se há ocorrências com G/U/T fora de 1..5 ou com parte decimal e registre a contagem no Doc. Não altere dados existentes nem a coluna (sem migration): a regra vale na entrada da API.
2. Nos schemas de criação e atualização, aceite só valores inteiros de 1 a 5 (ou null); 2.0 pode ser aceito como 2, 2.5 não. Mensagem em português, no padrão de erro atual (RFC 7807, DEC-11).
3. Acrescente `pontuacao_gut` (int | None) só na leitura, calculada a partir das três notas; a entrada não aceita esse campo. Use a mesma regra em ltip_pipeline.py se puder reaproveitar sem mudar a saída dos relatórios.
4. Não mude a prioridade derivada do CMM (RN-04) nem a ordenação das ocorrências: isso depende de decisão da Garra (pergunta 9 da análise).

Teste novo em 04_backend/tests/test_ocorrencias_gut.py, no padrão de tests/test_ocorrencias_regras.py (marcador único por execução, limpeza só do que criar).

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), banco garra_engenharia_test, `alembic upgrade head` antes, LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend, um arquivo por vez: o teste novo, test_ocorrencias_regras.py, test_ocorrencias_prioridade.py, test_ocorrencias_dashboard.py, test_ltip_pipeline.py; depois `ruff check .`. Um processo pesado por vez.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): GUT inteiro de 1 a 5 e pontuação na API (GT179)` com rodapé `Refs GT179`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT180 · Hash SHA-256 do PDF e do DOCX emitidos
- **Status:** done
- **Origem:** cliente-sugestoes-GT180
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/models/relatorio.py, 04_backend/app/schemas/relatorio.py, 04_backend/app/services/relatorio_service.py, 04_backend/app/api/v1/relatorios.py, 04_backend/alembic/versions, 04_backend/tests/test_relatorio_hash.py, 00_docs/backlog-auto/GT180-relatorio-hash.md
- **Doc:** 00_docs/backlog-auto/GT180-relatorio-hash.md
- **Pronto:** Migration nova (com downgrade) cria `pdf_sha256` e `docx_sha256` anuláveis em `relatorios`; a emissão grava o SHA-256 dos bytes enviados ao storage; a listagem de versões e o portal mostram o hash; teste novo confere que o hash bate com o arquivo baixado; testes de relatórios e `ruff check .` verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: o cliente pede que o relatório emitido guarde DOCX e PDF com hash (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md §7; análise A-40 em 00_docs/cliente_sugestoes/analise-lacunas.md). Hoje `Relatorio` (app/models/relatorio.py) guarda `pdf_key` e `docx_key`, sem hash. A emissão está em app/services/relatorio_service.py (função que cria o `Relatorio` com `STATUS_EMITIDO`, por volta da linha 430-455).

Passos:
1. Migration Alembic nova, encadeada ao head único, com `pdf_sha256` e `docx_sha256` (String(64), anuláveis) e `downgrade()` que remove só elas. Sem backfill de relatórios antigos.
2. Na emissão, calcule o SHA-256 (hashlib) dos mesmos bytes enviados ao storage e grave nas colunas.
3. Exponha os dois campos em `RelatorioVersaoRead` (GET /api/v1/inspecoes/{id}/relatorios) e nas versões do portal (app/api/v1/portal.py), sem mudar os campos existentes.
4. Não mude o fluxo de status nem bloqueie edição: isso depende de decisão da Garra (pergunta 7 da análise).

Teste novo em 04_backend/tests/test_relatorio_hash.py, no padrão de tests/test_relatorios_emissao_generica.py: emitir, conferir 64 caracteres hexadecimais e que o hash bate com o conteúdo lido do storage; relatório antigo sem hash aparece com null.

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), banco garra_engenharia_test, `alembic upgrade head` antes e confira `alembic downgrade -1` + `alembic upgrade head` no banco de teste. LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend, um arquivo por vez: o teste novo, test_relatorios_emissao_generica.py, test_relatorios_rfo_api.py, test_portal_versoes_relatorio.py, test_relatorio_unicidade.py; depois `ruff check .`.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): hash SHA-256 dos arquivos emitidos (GT180)` com rodapé `Refs GT180`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT181 · Trilha de auditoria das gravações da API
- **Status:** done
- **Origem:** cliente-sugestoes-GT181
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/models/evento_auditoria.py, 04_backend/app/models/__init__.py, 04_backend/app/services/auditoria_service.py, 04_backend/app/services/ocorrencia_service.py, 04_backend/app/services/foto_service.py, 04_backend/app/services/visita_service.py, 04_backend/app/services/contrato_service.py, 04_backend/app/services/edificacao_service.py, 04_backend/app/services/relatorio_service.py, 04_backend/alembic/versions, 04_backend/tests/test_auditoria.py, 00_docs/backlog-auto/GT181-trilha-auditoria.md
- **Doc:** 00_docs/backlog-auto/GT181-trilha-auditoria.md
- **Pronto:** Migration nova (com downgrade) cria a tabela de eventos; criar, alterar e excluir edificação, contrato, visita, ocorrência e foto, aprovar legenda e emitir relatório gravam usuário, data e hora, entidade, id, ação, campos alterados com valor anterior e novo e origem (`web`); o evento é gravado na mesma transação; teste novo cobre cada ação; testes tocados e `ruff check .` verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: o contrato revisado (01_output-context/Contrato_Revisado_Garra_Software.md, cláusula 8.3) e o cliente (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md §11; Especificacao_Integracao_Claude.md §5) pedem log de quem criou, editou, aprovou e emitiu, com valor anterior e novo. Hoje só há autoria pontual (`criado_por_id`, `aprovado_por_id`, `prioridade_ajustada_por_id`). Análise: A-96 em 00_docs/cliente_sugestoes/analise-lacunas.md.

Passos:
1. Modelo `EventoAuditoria` (tabela `eventos_auditoria`): id, `usuario_id` (FK anulável), `ocorrido_em` (timestamptz, default now), `entidade` (String), `entidade_id` (UUID), `acao` (criar|alterar|excluir|aprovar|emitir), `alteracoes` (JSONB: {campo: [anterior, novo]}), `origem` (String, default "web"). Índices por (entidade, entidade_id) e por `ocorrido_em`. Migration com downgrade.
2. `app/services/auditoria_service.py` com uma função que registra o evento na sessão da transação corrente (sem commit próprio) e calcula o diff de campos simples. Não grave conteúdo binário nem `senha_hash`; para textos longos, grave o texto inteiro (é a prova).
3. Chame o serviço nos pontos de escrita dos services listados no Toca: edificação, contrato, visita, ocorrência, foto (inclusive aprovação de legenda IA) e emissão de relatório. Se algum ponto de escrita estiver fora do Toca (por exemplo um repositório), registre o motivo no Doc.
4. Sem rota de leitura nesta tarefa (a tela fica para depois); registre a proposta no Doc.
5. Não altere a regra de negócio de nenhum service, só acrescente o registro.

Teste novo em 04_backend/tests/test_auditoria.py: para cada ação, conferir o evento com usuário, entidade, ação e diff; erro de validação não grava evento.

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), banco garra_engenharia_test, `alembic upgrade head` antes e `alembic downgrade -1` + `upgrade head` no banco de teste. LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend, um arquivo por vez: o teste novo, test_edificacoes.py, test_contratos.py, test_visitas.py, test_ocorrencias_regras.py, test_fotos.py, test_legenda_ia_aprovacao.py, test_relatorios_emissao_generica.py; depois `ruff check .`. Um processo pesado por vez.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): trilha de auditoria das gravações (GT181)` com rodapé `Refs GT181`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT182 · Exportação completa em ZIP (JSON + arquivos)
- **Status:** done
- **Origem:** cliente-sugestoes-GT182
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/api/v1/exportacao.py, 04_backend/app/services/exportacao_service.py, 04_backend/app/main.py, 04_backend/app/data/exportacao.schema.json, 04_backend/tests/test_exportacao.py, 00_docs/backlog-auto/GT182-exportacao-completa.md
- **Doc:** 00_docs/backlog-auto/GT182-exportacao-completa.md
- **Pronto:** `GET /api/v1/exportacao` (só auditor) devolve ZIP com JSON por entidade, esquema JSON documentado, fotos e arquivos de relatório organizados por edificação/contrato/inspeção; cliente e auxiliar recebem 403; teste novo valida o JSON contra o esquema e confere que os bytes das fotos no ZIP são iguais aos do storage; `ruff check .` verde, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: a cláusula 5.5 do contrato revisado (01_output-context/Contrato_Revisado_Garra_Software.md) e o cliente (00_docs/cliente_sugestoes/Especificacao_Integracao_Claude.md §2.7 e §8; AGENTS_CLIENTE.md §3.6) pedem exportação integral em formato aberto. Não há rota de exportação hoje. Análise: A-13, I-08 e I-22 em 00_docs/cliente_sugestoes/analise-lacunas.md.

Passos:
1. `app/services/exportacao_service.py`: monta um ZIP em arquivo temporário (não em memória) com `dados/<entidade>.json` para edificações, contratos (com executores e NBRs), responsáveis, inspeções, visitas (mão de obra e medições), ocorrências, fotos (metadados), relatórios (versões) e conteúdo narrativo; `arquivos/fotos/<edificacao>/<contrato>/<inspecao>/<foto_id>.<ext>`; `arquivos/relatorios/...` com PDF e DOCX emitidos; `LEIAME.txt` explicando a estrutura. Exclua `senha_hash`, tokens e segredos. Datas em ISO 8601, UUID como texto.
2. Esquema JSON documentado em `app/data/exportacao.schema.json` (Draft 2020-12), incluído também no ZIP.
3. Rota `GET /api/v1/exportacao` com `require_auditor`, resposta `application/zip` em streaming e nome com data. Registre o router em app/main.py.
4. As fotos exportadas são as armazenadas hoje (já recodificadas, DEC-39). Escreva isso no LEIAME e no Doc: a exportação do "original" depende da pergunta 5 da análise.
5. Arquivo ausente no storage não derruba a exportação: vai para `faltantes.json`.

Teste novo em 04_backend/tests/test_exportacao.py: cria dados com marcador único, exporta, abre o ZIP, valida cada JSON contra o esquema (jsonschema, se já for dependência; senão, verificação de chaves e registre no Doc), compara bytes de uma foto com o storage, confere 403 para auxiliar e cliente.

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), banco garra_engenharia_test, storage local de teste, LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend: o teste novo, depois `ruff check .`. Dependência nova só se indispensável, e registrada no Doc.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): exportação completa em ZIP (GT182)` com rodapé `Refs GT182`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT183 · Tokens de acesso pessoais com escopo de leitura, revogáveis
- **Status:** done
- **Origem:** cliente-sugestoes-GT183
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/models/token_acesso.py, 04_backend/app/models/__init__.py, 04_backend/app/schemas/token_acesso.py, 04_backend/app/api/v1/tokens.py, 04_backend/app/api/deps.py, 04_backend/app/main.py, 04_backend/alembic/versions, 04_backend/tests/test_tokens_acesso.py, 00_docs/backlog-auto/GT183-tokens-pessoais.md
- **Doc:** 00_docs/backlog-auto/GT183-tokens-pessoais.md
- **Pronto:** Migration nova (com downgrade) cria `tokens_acesso` guardando só o hash; auditor cria token (valor mostrado uma vez), lista e revoga tokens de qualquer usuário; requisição com token válido de escopo `leitura` passa nos GET que o usuário já acessaria e recebe 403 em qualquer escrita; token revogado ou expirado recebe 401; o token herda o perfil do dono; teste novo cobre esses casos; testes de auth e RBAC e `ruff check .` verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: Especificacao_Integracao_Claude.md §2.3 e §8 (em 00_docs/cliente_sugestoes/) pede tokens pessoais com escopo, revogáveis pelo Administrador, e 401 para token revogado. Hoje `get_current_user` (app/api/deps.py) aceita só o JWT de login. Análise: I-04 e I-20 em 00_docs/cliente_sugestoes/analise-lacunas.md. O escopo `escrita-rascunho` depende do fluxo de status (pergunta 7 da análise): implemente só `leitura` e deixe o campo `escopo` pronto para outros valores.

Passos:
1. Modelo `TokenAcesso`: id, `usuario_id` (FK), `nome` (rótulo), `prefixo` (8 caracteres visíveis), `hash` (SHA-256 do segredo; nunca guarde o segredo), `escopo` (enum fechado, hoje só `leitura`), `criado_em`, `expira_em` (anulável), `revogado_em`, `ultimo_uso_em`. Migration com downgrade.
2. Formato `garra_pat_<prefixo>_<segredo>` com `secrets.token_urlsafe(32)`; comparação em tempo constante.
3. Rotas em app/api/v1/tokens.py (prefixo /api/v1/tokens), todas com `require_auditor`: POST cria para um `usuario_id` (devolve o segredo uma única vez), GET lista sem segredo, POST /{id}/revogar. Registre em app/main.py.
4. Em deps.py, se o Bearer começar com `garra_pat_`, resolva pelo token: inválido, revogado ou expirado = 401; usuário inativo = 401; escopo `leitura` em método diferente de GET/HEAD = 403 com mensagem em português. O resto do RBAC (`require_role`) continua igual: o token herda o perfil do dono. JWT de login segue como antes.
5. Atualize ou crie .env.example só se criar variável nova.

Teste novo em 04_backend/tests/test_tokens_acesso.py: criar, usar em GET, recusar POST/PUT/DELETE com 403, revogar e receber 401, expirado 401, auxiliar não cria token (403), cliente com token só acessa /portal.

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), banco garra_engenharia_test, `alembic upgrade head` antes e `downgrade -1` + `upgrade head` no banco de teste. LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend, um arquivo por vez: o teste novo, test_auth.py, test_seguranca.py, test_rbac_auxiliar.py, test_rbac_portal.py; depois `ruff check .`.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md; nunca commite tokens. Commit: `feat(backend): tokens de acesso pessoais de leitura (GT183)` com rodapé `Refs GT183`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT184 · Limite de requisições por usuário e por token
- **Status:** done
- **Origem:** cliente-sugestoes-GT184
- **Papel:** backend
- **Depende:** GT183
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/core/rate_limit.py, 04_backend/app/core/config.py, 04_backend/app/api/deps.py, 04_backend/.env.example, 04_backend/tests/test_rate_limit_api.py, 00_docs/backlog-auto/GT184-rate-limit-api.md
- **Doc:** 00_docs/backlog-auto/GT184-rate-limit-api.md
- **Pronto:** Requisições autenticadas acima do limite por janela (configurável por variável de ambiente, documentada no .env.example) recebem 429 no formato de erro atual, com `Retry-After` e mensagem em português; o contador é por token pessoal quando houver, senão por usuário; limite de login e de legenda IA seguem iguais; teste novo cobre 429, `Retry-After` e contadores separados; testes de auth e `ruff check .` verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: Especificacao_Integracao_Claude.md §2.9 (00_docs/cliente_sugestoes/) pede limite de requisições por token. Hoje só há limite de login (app/core/rate_limit.py, DEC-24, em memória) e da legenda IA (app/services/legenda_ia/limites.py, DEC-42). O GT183 criou tokens pessoais (leia 00_docs/backlog-auto/GT183-tokens-pessoais.md). Análise: I-10 em 00_docs/cliente_sugestoes/analise-lacunas.md.

Passos:
1. Em app/core/rate_limit.py, acrescente um limitador de janela deslizante em memória, separado do de login, no mesmo estilo (lock, limpeza de expirados). Chave: `token:<id>` para token pessoal, `usuario:<id>` para JWT.
2. Variáveis `API_RATE_LIMIT_REQUISICOES` e `API_RATE_LIMIT_JANELA_SEGUNDOS` em app/core/config.py (valores padrão folgados para a interface, ex. 600 por 60 s; registre a escolha no Doc como proposta) e no 04_backend/.env.example. `API_RATE_LIMIT_REQUISICOES=0` desliga.
3. Aplique na dependência de usuário autenticado (app/api/deps.py), depois de resolver o usuário; 429 com `Retry-After`, no formato RFC 7807 já usado (DEC-11).
4. Registre no Doc a limitação de vários workers (mesmo texto de rate_limit.py) e que a migração para Redis fica para depois.

Teste novo em 04_backend/tests/test_rate_limit_api.py com limite baixo via settings/monkeypatch: 429 e `Retry-After`, usuários diferentes não se afetam, token e JWT do mesmo usuário contam separados, limite 0 desliga.

Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), banco garra_engenharia_test, LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro. A partir de 04_backend, um arquivo por vez: o teste novo, test_auth.py, test_seguranca.py, test_tokens_acesso.py; depois `ruff check .`.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): limite de requisições por usuário e token (GT184)` com rodapé `Refs GT184`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT185 · Contrato OpenAPI versionado no repositório, com teste de deriva
- **Status:** done
- **Origem:** cliente-sugestoes-GT185
- **Papel:** backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/app/scripts/exportar_openapi.py, 04_backend/openapi/openapi.json, 04_backend/tests/test_openapi_versionado.py, 04_backend/README.md, 00_docs/backlog-auto/GT185-openapi-versionado.md
- **Doc:** 00_docs/backlog-auto/GT185-openapi-versionado.md
- **Pronto:** `python -m app.scripts.exportar_openapi` grava `04_backend/openapi/openapi.json` (OpenAPI 3, chaves ordenadas, sem dados de ambiente); o arquivo é versionado; teste novo falha quando o arquivo diverge do gerado pela aplicação e diz o comando para atualizar; `/docs` continua desligado fora de desenvolvimento; teste e `ruff check .` verdes, ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: Especificacao_Integracao_Claude.md §2.1 (00_docs/cliente_sugestoes/) pede o contrato OpenAPI 3 versionado no repositório. Hoje o FastAPI gera o esquema, mas `/docs` e `/openapi.json` só existem em desenvolvimento (app/main.py:63-70) e nenhum arquivo é versionado. Publicar `/docs` em homologação depende de decisão (pergunta 12 da análise): não mude main.py. Análise: I-02 em 00_docs/cliente_sugestoes/analise-lacunas.md.

Passos:
1. Script app/scripts/exportar_openapi.py que importa `app.main.app`, chama `app.openapi()` e grava 04_backend/openapi/openapi.json com `indent=2`, `sort_keys=True`, `ensure_ascii=False` e quebra de linha final. Não dependa de banco nem de .env real (use as variáveis mínimas que os testes já usam; registre quais).
2. Gere e versione o arquivo. Se a saída tiver algo que varia por ambiente (URL de servidor, versão de dependência), remova no script e explique no Doc.
3. Teste novo tests/test_openapi_versionado.py: gera em memória e compara com o arquivo; ao divergir, falha com a mensagem "rode python -m app.scripts.exportar_openapi".
4. Acrescente ao 04_backend/README.md uma linha sobre o comando.

Validação a partir de 04_backend: o teste novo (não precisa de banco; se precisar, registre), depois `ruff check .`.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(backend): contrato OpenAPI versionado (GT185)` com rodapé `Refs GT185`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT186 · Anexo II de componentes de terceiros e registro de dúvidas do cliente
- **Status:** done
- **Origem:** cliente-sugestoes-GT186
- **Papel:** analista
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 00_docs/ANEXO_II_componentes.md, 00_docs/DUVIDAS.md, 00_docs/README.md, 00_docs/backlog-auto/GT186-anexo-ii-duvidas.md
- **Doc:** 00_docs/backlog-auto/GT186-anexo-ii-duvidas.md
- **Pronto:** `00_docs/ANEXO_II_componentes.md` lista toda dependência direta de 04_backend/requirements.txt e 03_frontend/package.json, as imagens Docker de 05_infra e os serviços externos (hospedagem, banco, IA), com nome, versão, licença, finalidade, custo e risco, e "não determinado" onde não der para conferir; `00_docs/DUVIDAS.md` traz as perguntas da §3 da análise com data, contexto, pergunta e opções; o índice 00_docs/README.md aponta os dois.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: analista.

Contexto: o cliente pede o registro de dependências em ANEXO_II_componentes.md (nome, versão, licença, finalidade, custo, risco) e de dúvidas de domínio em DUVIDAS.md (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md §3.9, §13.1, §13.6; Anexo II do contrato revisado em 01_output-context/Contrato_Revisado_Garra_Software.md). Pela DEC-09 a documentação fica em 00_docs/, não em /docs. Análise: A-16 e A-100 em 00_docs/cliente_sugestoes/analise-lacunas.md.

Passos:
1. 00_docs/ANEXO_II_componentes.md: uma tabela para backend (dependências diretas de 04_backend/requirements.txt), uma para frontend (dependencies e devDependencies de 03_frontend/package.json, versão do package-lock), uma para imagens Docker (FROM dos Dockerfiles e imagens de 05_infra/docker-compose*.yml) e uma para serviços externos citados em decisões (GitHub Pages, Render, Neon, DeepSeek, Cloudflare Tunnel; confira em 00_docs/projeto/decisoes.md). Licença: confira no pacote instalado (metadados do venv 04_backend/.venv ou node_modules/<pacote>/package.json); se não der, "não determinado". Custo: "gratuito" só para licenças livres sem serviço pago; para serviços, cite a decisão. Risco: só o que tiver evidência (ex.: licença copyleft, serviço fora do Brasil por decisão registrada).
2. 00_docs/DUVIDAS.md: uma entrada por pergunta da §3 da análise (data 2026-12-02, contexto com IDs A-/I-/C-, pergunta, opções citadas pelo cliente ou pela decisão atual). Não responda nem invente opções técnicas novas.
3. Acrescente os dois arquivos ao índice 00_docs/README.md, no formato que ele já usa.

Não altere código, testes, 00_docs/projeto/ nem os documentos do cliente. Não invente licença, preço ou norma.

Siga a "Regra de pronto" do BACKLOG.md: registre fontes e comandos usados no Doc. Commit: `docs: Anexo II de componentes e registro de dúvidas (GT186)` com rodapé `Refs GT186`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT187 · Contador de caracteres da legenda em todos os campos de legenda
- **Status:** done
- **Origem:** cliente-sugestoes-GT187
- **Papel:** frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 03_frontend/components/photo-annotation-editor.tsx, 03_frontend/components/foto-upload.tsx, 03_frontend/components/legenda-contador.tsx, 00_docs/backlog-auto/GT187-contador-legenda.md
- **Doc:** 00_docs/backlog-auto/GT187-contador-legenda.md
- **Pronto:** Todo campo onde se digita legenda de foto mostra "N/500 caracteres" atualizado a cada tecla, com destaque ao chegar a 90% e ao limite, usando `LEGENDA_MAX_LENGTH`; o painel de IA usa o mesmo componente; `npm run lint` e `npm run build` verdes; o Doc registra o resultado.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: frontend (siga o .agent.md correspondente em .github/agents/).

Contexto: o cliente pede contador visível no limite de caracteres da legenda (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md §7). O teto é 500 (`LEGENDA_MAX_LENGTH` em 03_frontend/lib/types.ts:248, espelho de 04_backend/app/schemas/foto.py:90). O contador só existe no painel de IA (03_frontend/components/legenda-ia-painel.tsx:407); o editor de anotação (photo-annotation-editor.tsx:516-521) não mostra. Limite por tipo de relatório depende de decisão (pergunta 15 da análise): mantenha o teto global. Análise: A-60 em 00_docs/cliente_sugestoes/analise-lacunas.md.

Passos:
1. Crie 03_frontend/components/legenda-contador.tsx: recebe `atual` e `maximo`, mostra "N/MAX caracteres", `aria-live="polite"`, cor de alerta (token existente) a partir de 90% e de erro no limite.
2. Use o componente no editor de anotação, em todo campo de legenda de foto-upload.tsx (procure Textarea/Input de legenda) e no painel de IA, no lugar do texto atual.
3. Não mude regras nem o teto; mantenha `maxLength`.

Validação: em 03_frontend, `npm run lint` e depois `npm run build`, um de cada vez.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(frontend): contador de caracteres nas legendas (GT187)` com rodapé `Refs GT187`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### GT188 · Editor de anotação: linha, marca-texto, recorte, cor branca, refazer e atalhos
- **Status:** done
- **Origem:** cliente-sugestoes-GT188
- **Papel:** frontend
- **Depende:** GT187
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 03_frontend/components/photo-annotation-editor.tsx, 03_frontend/e2e/anotacao-editor-reabrir.spec.ts, 00_docs/backlog-auto/GT188-editor-ferramentas.md
- **Doc:** 00_docs/backlog-auto/GT188-editor-ferramentas.md
- **Pronto:** A barra do editor tem, com ícone, dica e atalho: recorte (C, com opção de travar 4:3), caneta (P), linha reta (L, Shift trava 0/45/90°), seta (A, Shift trava), retângulo (R), marca-texto (H, ~40% de opacidade), texto (T), cores 1 a 6 (vermelho padrão, amarelo, azul, verde, preto, branco), desfazer (Ctrl+Z, inclusive o recorte) e refazer (Ctrl+Y / Ctrl+Shift+Z), Salvar (Enter) e Cancelar (Esc); elipse continua disponível; o arquivo salvo continua sendo a imagem achatada (DEC-19); `npm run lint` e `npm run build` verdes; o Doc registra o resultado (e o E2E, se rodou).
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: frontend (siga o .agent.md correspondente em .github/agents/).

Contexto: o cliente descreve o editor rápido de anotações (00_docs/cliente_sugestoes/AGENTS_CLIENTE.md §9.1). O editor atual (03_frontend/components/photo-annotation-editor.tsx, Fabric.js, DEC-19) tem seta, retângulo, elipse, texto, traço livre, 5 cores e desfazer. Faltam recorte, linha reta, marca-texto, cor branca, refazer e atalhos. Análise: A-78 a A-80 em 00_docs/cliente_sugestoes/analise-lacunas.md. A camada não destrutiva em JSON, espessura em 3 níveis e mover/apagar marcação dependem de decisão (perguntas 5 e 6): NÃO implemente; o salvamento continua achatando a imagem como hoje. O GT187 já mexeu neste arquivo (contador de legenda): preserve.

Passos:
1. Ferramentas novas: `line` (linha reta; Shift trava em 0°, 45° e 90°), `highlighter` (traço largo, opacidade ~0,4, sem cobrir o fundo), `crop` (retângulo com alças; proporção livre e opção de travar 4:3; ao confirmar, recorta a área visível antes de achatar). A seta também trava com Shift.
2. Paleta fixa na ordem vermelho (padrão), amarelo, azul, verde, preto, branco; teclas 1 a 6; a cor vale para caneta, linha, seta, retângulo, marca-texto e texto. Mantenha a elipse.
3. Histórico de ações com desfazer (Ctrl+Z) e refazer (Ctrl+Y e Ctrl+Shift+Z), sem limite na sessão, incluindo o recorte.
4. Atalhos de ferramenta (C, P, L, A, R, H, T), Enter salva, Esc cancela; ignore atalhos enquanto o foco estiver num campo de texto (legenda ou caixa de texto do Fabric em edição). Dica (title/aria-label) com o atalho em cada botão.
5. Uma barra única, sem menus nem painéis; visual com os componentes e tokens existentes.
6. Ajuste 03_frontend/e2e/anotacao-editor-reabrir.spec.ts se ele depende da barra atual e acrescente nele um caso com o fluxo abrir, marcar com linha e marca-texto, desfazer, refazer, salvar.

Validação: em 03_frontend, `npm run lint` e depois `npm run build`, um de cada vez. Se backend e banco de 05_infra estiverem no ar, rode só `npx playwright test e2e/anotacao-editor-reabrir.spec.ts`; se não, registre que não rodou.

Siga a "Regra de pronto" do BACKLOG.md e registre fatos, comandos e saída no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md. Commit: `feat(frontend): ferramentas e atalhos do editor de anotação (GT188)` com rodapé `Refs GT188`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T176 · Fixar teto de versão do WeasyPrint após a passada com libharfbuzz-subset0
- **Status:** done
- **Origem:** T173
- **Papel:** devops
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 04_backend/requirements.txt, 00_docs/backlog-auto/weasyprint-teto-versao.md
- **Doc:** 00_docs/backlog-auto/weasyprint-teto-versao.md
- **Pronto:** O Doc registra a versão do WeasyPrint instalada na imagem de desenvolvimento e na do Render, o resultado por arquivo dos testes de WeasyPrint em container com a versão escolhida e a decisão tomada. Se tudo passou, requirements.txt traz `weasyprint>=69.0,<N` (N = próxima major acima da versão testada), sem outra linha alterada. Se algo falhou ou o container não rodou, requirements.txt fica intacto e o Doc explica. `ruff check .` em 04_backend sem erros.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: devops (siga o .agent.md correspondente em .github/agents/).

Contexto: 04_backend/requirements.txt tem `weasyprint>=69.0` sem teto (R-35). A T173 (00_docs/backlog-auto/weasyprint-harfbuzz-subset.md) instalou libharfbuzz-subset0 nas imagens e deixou aberta a decisão sobre um teto de versão. O status 0.19(b) em 00_docs/projeto/status.md registra isso. Uma major nova do WeasyPrint pode mudar a paginação do PDF dos relatórios, e a conferência visual (HT-09) é humana.

Passo a passo:
1. Leia a seção de resultados da T173 e da T170 (00_docs/backlog-auto/suite-weasyprint-container.md) para repetir o mesmo método: um arquivo de teste por `docker run --rm`, worktree montado somente leitura, PostgreSQL descartável em tmpfs, banco garra_engenharia_test após `alembic upgrade head`, LEGENDA_IA_PROVEDOR=fake, ENVIRONMENT=test, sem DEEPSEEK_API_KEY e sem exportar o .env inteiro. Docker fica em C:/Program Files/Docker/Docker/resources/bin. Use as imagens já existentes (a tag da T173); não reconstrua nem apague imagens, e nunca rode prune.
2. Descubra a versão exata do WeasyPrint instalada hoje na imagem de desenvolvimento (`pip show weasyprint`) e, se houver imagem do Render construída, na dela.
3. Se a versão instalada for a major mais recente já testada (os 10 arquivos de WeasyPrint passaram na T170/T173), troque a linha por `weasyprint>=69.0,<N`, com N igual à major seguinte. Se a versão instalada estiver acima do que foi testado, ou algum arquivo falhar, não mexa em requirements.txt e registre.
4. Rode `ruff check .` em 04_backend. Não toque em 01_output-context/ e não altere o MinIO do CI nem das imagens (00_docs/backlog-auto/habilitar-minio.md é ação humana).

O PC já ficou sem memória: um container ou pytest por vez, e derrube só os containers que você criou.

Siga a "Regra de pronto" do BACKLOG.md: registre commit, comandos, versões e saída em 00_docs/backlog-auto/weasyprint-teto-versao.md; se decidir algo, registre como proposta no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md; não commite .env nem chaves. Commit: `build(backend): fixa teto de versão do weasyprint (R-35)` com rodapé `Refs R-35`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T177 · Desempate por id em _chave_ordem do LTIP/RFIP e passada dos testes restantes da T172
- **Status:** done
- **Origem:** T172
- **Papel:** backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/report_generator/ltip_pipeline.py, 04_backend/tests/test_chave_ordem_desempate.py, 00_docs/backlog-auto/chave-ordem-desempate.md
- **Doc:** 00_docs/backlog-auto/chave-ordem-desempate.md
- **Pronto:** `_chave_ordem` (usada por ltip_pipeline e rfip_pipeline) termina em critério determinístico para ocorrências com mesmo subsistema e mesmo seq_numero; teste novo com empates falha antes da correção (saída registrada) e passa depois, independente da ordem de entrada; os 13 arquivos de teste que a T172 não rodou passam ou têm a falha registrada com causa; `ruff check .` verde ou o Doc diz o que não rodou.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: a T172 (00_docs/backlog-auto/ordenacao-desempate-listas.md, DEC-75 proposta) acrescentou `id` como desempate a 17 consultas, mas deixou pendente a ordenação em memória de 04_backend/app/services/report_generator/ltip_pipeline.py: `_chave_ordem` (linha ~163) ordena por (subsistema_ordem, subsistema, seq_numero or 0). Duas ocorrências com o mesmo subsistema e o mesmo seq_numero (ou ambas sem seq_numero) empatam e a ordem final depende da ordem de entrada. rfip_pipeline.py importa a mesma função e a usa em `sistema["ocorrencias"].sort(key=_chave_ordem)`, então basta corrigir em ltip_pipeline.py; confirme com grep se há outras ordenações em memória em app/services/report_generator/ (rfo, vistorias) que tenham o mesmo defeito e, se houver, registre no Doc em vez de editar arquivos fora do campo Toca (a menos que seja a mesma função).

Passos:
1. Leia o Doc da T172 (seção de pendências e a lista dos arquivos de teste que não rodaram) e os dicts de ocorrência montados por ltip_pipeline.py para ver que campo único existe (por exemplo `id`, ou outro identificador estável). Se o dict não carrega identificador, acrescente o desempate mais estável disponível (por exemplo descrição e localização) e registre a limitação; não mude o contrato do contexto de template nem o layout.json.
2. Escreva 04_backend/tests/test_chave_ordem_desempate.py (teste puro, sem banco): ocorrências com mesmo subsistema e mesmo seq_numero em várias permutações de entrada devem produzir sempre a mesma ordem. Rode-o antes da correção e registre a saída (deve falhar).
3. Corrija `_chave_ordem` acrescentando o desempate como último elemento da tupla, sem alterar a ordem entre ocorrências já distintas (RN-11). Rode o teste de novo.
4. Rode, um arquivo por vez, os testes de LTIP/RFIP/relatórios que usam o pipeline e os 13 arquivos que a T172 deixou por rodar (liste-os no Doc), em banco garra_engenharia_test após `alembic upgrade head`; depois `ruff check .` em 04_backend. Ambiente: PostgreSQL de 05_infra/docker-compose.yml (localhost:5433; Docker em C:/Program Files/Docker/Docker/resources/bin), LEGENDA_IA_PROVEDOR=fake, sem exportar o .env inteiro, venv 04_backend/.venv do checkout principal se o worktree não tiver. Se o banco não estiver no ar, registre que não rodou. Testes que precisam de WeasyPrint rodam só em container (não rodam no Windows); se for o caso, siga o método da T170 ou registre que ficaram de fora.

O PC já ficou sem memória: um pytest por vez; o `timeout` do MSYS não encerra o pytest (use pytest-timeout ou Stop-Process). Pare só os containers que você criou; nunca rode prune.

Siga a "Regra de pronto" do BACKLOG.md: registre fatos, caminhos, comandos e saídas em 00_docs/backlog-auto/chave-ordem-desempate.md; decisões novas só como proposta no Doc. Não edite 00_docs/projeto/ nem o BACKLOG.md; não commite .env nem chaves. Commit: `fix(backend): desempate em _chave_ordem do LTIP e RFIP (R-34)` com rodapé `Refs R-34`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T178 · Concluir a rodada completa da suíte do backend (arquivos que a T169 não rodou)
- **Status:** done
- **Origem:** status-0.17(gg)
- **Papel:** backend
- **Depende:** T176, T177
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 00_docs/backlog-auto/suite-completa-restante-lote-u.md
- **Doc:** 00_docs/backlog-auto/suite-completa-restante-lote-u.md
- **Pronto:** O Doc lista, por arquivo, o resultado (passed/failed/skipped/xfailed) dos 25 arquivos que a T169 não rodou, mais a repetição isolada de `test_ltip_docx_fotos.py::test_desempenho_com_239_fotos_sinteticas` com a memória livre registrada; o commit sobre o qual rodou; falhas com causa provável e sem correção de código; `ruff check .` registrado; o que não rodou aparece com o motivo. Nenhum arquivo de código é alterado.
- **Prompt:**
```text
Antes de tudo rode `git merge --ff-only main` (ou `git merge main` se o ff falhar). Papel: backend (siga o .agent.md correspondente em .github/agents/).

Contexto: o item (gg) do status 0.17/0.18 em 00_docs/projeto/status.md segue aberto: a T169 (00_docs/backlog-auto/suite-completa-host-lote-r.md) rodou 62 de 87 arquivos no host (705 passed, 0 failed, 8 skipped) e o Claude Code encerrou o runner por memória crítica; 25 arquivos não rodaram e a repetição isolada do teste de 239 fotos (limite 30 s; na suíte levou 12,16 s) também não. A T170 (suite-weasyprint-container.md) já rodou os 10 arquivos de WeasyPrint em container. O runner versionado está em 04_backend (veja a T164, 00_docs/backlog-auto/runner-suite.md, e a T167 para espera de memória e retomada). Esta tarefa só mede; não corrige código.

Passos:
1. Leia o Doc da T169 e identifique os 25 arquivos que não rodaram (compare com `ls 04_backend/tests/test_*.py`; arquivos criados depois da T169, como test_chave_ordem_desempate.py e os testes de PDF do RFO, também entram). Registre o commit atual (`git rev-parse --short HEAD`).
2. Prefira rodar em container, um arquivo por `docker run --rm`, seguindo o método da T170/T173: worktree montado somente leitura, PostgreSQL descartável em tmpfs, banco garra_engenharia_test após `alembic upgrade head`, bucket próprio no MinIO local (não toque em relatorios-prediais), LEGENDA_IA_PROVEDOR=fake, ENVIRONMENT=test, sem DEEPSEEK_API_KEY e sem exportar o .env inteiro. Docker em C:/Program Files/Docker/Docker/resources/bin; use imagens existentes, nunca prune nem apague imagens/volumes. Se preferir o host, use o runner da T164/T167 com limite por arquivo e espera de memória. Antes de cada arquivo, confira a memória livre; se estiver abaixo de ~1000 MB, pare, registre onde parou e conclua o Doc com o que já foi medido.
3. Repita isolado `test_ltip_docx_fotos.py` com o teste de 239 fotos, registrando a memória livre no momento.
4. Falhas: registre arquivo, teste, mensagem e causa provável; confira se a falha também ocorre isoladamente. Não altere código nem testes; proponha tarefas no Doc. Rode `ruff check .` ao final e registre.
5. Termine confirmando que não ficou container, banco descartável nem bucket criado por você de pé e que `garra_engenharia_test` não ficou com resíduo (compare com o que a T154, assinatura-teste-residuo.md, descreve).

O PC já ficou sem memória: um pytest ou container por vez; o `timeout` do MSYS não encerra o pytest (use pytest-timeout ou Stop-Process). MinIO no CI e nas imagens é ação humana (00_docs/backlog-auto/habilitar-minio.md): não altere.

Siga a "Regra de pronto" do BACKLOG.md: registre commit, comandos e saídas em 00_docs/backlog-auto/suite-completa-restante-lote-u.md. Não edite 00_docs/projeto/ nem o BACKLOG.md; não commite .env nem chaves. Commit só do Doc: `docs(backlog-auto): rodada restante da suíte do backend (R-26)` com rodapé `Refs R-26`. Não faça push nem toque em main_back, main_front, staging_back e staging_front.
```

### T179 · Rodar e corrigir test_cors_render.py e test_fotos_storage_key_unico.py no PostgreSQL descartável
- **Status:** done
- **Origem:** status-0.4(c)
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/testes-cors-storage-key-validacao.md, 04_backend/tests/test_cors_render.py, 04_backend/tests/test_fotos_storage_key_unico.py
- **Doc:** 00_docs/backlog-auto/testes-cors-storage-key-validacao.md
- **Pronto:** Os dois arquivos de teste rodam com pytest (isolados, um de cada vez, com --timeout) contra o PostgreSQL de 05_infra (localhost:5433). Ficam passando ou, se houver defeito fora dos testes, ele fica descrito no Doc com a saída real. `ruff check .` em 04_backend limpo. O Doc registra comandos, saídas e o que não pôde rodar.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto. Contexto: o status.md (itens 0.3(c) e 0.4(c)) diz que `04_backend/tests/test_fotos_storage_key_unico.py` tinha uma falha e que `04_backend/tests/test_cors_render.py` entrou depois da medição da suíte e nunca foi rodado de forma isolada. Antes de qualquer coisa, leia 00_docs/backlog-auto/ (busque por 'storage_key' e 'cors') para ver se algo já resolveu isso, e registre o que achou. Passos: (1) suba o PostgreSQL com `docker compose` a partir de 05_infra, só se ele não estiver no ar (porta 5433). Se não der, registre no Doc que não rodou e encerre sem inventar resultado. (2) A partir de 04_backend, rode `pytest tests/test_cors_render.py -x --timeout=120` e depois `pytest tests/test_fotos_storage_key_unico.py -x --timeout=120`, um de cada vez; nunca use o `timeout` do MSYS. (3) Se algum teste falhar por defeito do próprio teste (fixture, isolamento de dados, ordem), corrija APENAS esses dois arquivos de teste. Se o defeito estiver no código da aplicação, NÃO o altere: descreva no Doc, com saída e causa provável. (4) Rode `ruff check .` em 04_backend. (5) Derrube os containers descartáveis ao terminar. (6) Escreva o resultado em 00_docs/backlog-auto/testes-cors-storage-key-validacao.md. Não edite backlog-tarefas.md, status.md, decisoes.md, riscos.md nem backlog-kanban.md. Não faça push. Commit em Conventional Commits, ex.: `test(backend): valida test_cors_render e storage_key único (status-0.4)` com rodapé `Refs status-0.4(c)`.
```

### T180 · Concluir a validação do desempate por id (DEC-75): rodar os arquivos de teste que faltam
- **Status:** done
- **Origem:** status-0.19(c)
- **Papel:** Engenheiro Backend
- **Depende:** T179
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/desempate-id-validacao-final.md
- **Doc:** 00_docs/backlog-auto/desempate-id-validacao-final.md
- **Pronto:** O Doc lista os arquivos de teste ligados ao desempate por `id` (T172, DEC-75 proposta) com o resultado real de cada um (passed/failed/skipped), mais o resultado de `ruff check .` em 04_backend. Os 13 arquivos que o status.md diz estarem por rodar foram identificados e executados um de cada vez, ou o Doc diz exatamente quais não rodaram e por quê. Nenhum resultado é inventado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto. Contexto: o status.md (item 0.19(c)) diz que a T172 aplicou desempate por `id` em 17 consultas (DEC-75, proposta) e que restam 13 arquivos de teste e `ruff check .` por rodar. Os commits recentes (ex.: `6502d34 fix(backend): desempate em _chave_ordem do LTIP e RFIP (R-34)`) fecharam a parte de `ltip_pipeline`/`rfip_pipeline`. Esta tarefa SÓ VALIDA e só escreve o Doc; não altere código nem testes. Passos: (1) Leia 00_docs/backlog-auto/ e encontre o Doc da T172 (busque por 'desempate' e 'DEC-75'); extraia a lista de consultas alteradas e dos arquivos de teste citados como já rodados ou pendentes. Use `git log` e `git show --stat` nos commits da T172 para confirmar quais arquivos em 04_backend/app foram tocados e quais testes em 04_backend/tests os exercitam (busque pelos nomes dos módulos/rotas alteradas). (2) Suba o PostgreSQL com `docker compose` a partir de 05_infra se não estiver no ar (porta 5433); se não der, registre que não rodou e conclua só o levantamento. (3) A partir de 04_backend, rode cada arquivo pendente separadamente com `pytest <arquivo> -x --timeout=180`, um de cada vez (este PC já ficou sem memória; testes que usam WeasyPrint rodam só em container e podem dar skip no host, registre isso). (4) Rode `ruff check .`. (5) Derrube containers descartáveis ao terminar; nunca apague imagens Docker. (6) No Doc 00_docs/backlog-auto/desempate-id-validacao-final.md registre uma tabela arquivo → comando → resultado, falhas com a saída relevante, e se alguma falha parece ligada ao desempate (então proponha a correção no texto, sem aplicá-la). Se aparecer uma decisão, registre como decisão proposta no próprio Doc. Não edite os documentos de gestão compartilhados. Não faça push. Commit: `docs(backend): validação final do desempate por id (DEC-75)` com rodapé `Refs status-0.19(c)`.
```

### T181 · Avaliar e fixar o teto de versão do WeasyPrint nos requirements do backend
- **Status:** done
- **Origem:** status-0.19(b)
- **Papel:** Engenheiro Backend
- **Depende:** T180
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/weasyprint-teto-versao.md, 04_backend/requirements.txt
- **Doc:** 00_docs/backlog-auto/weasyprint-teto-versao.md
- **Pronto:** O Doc registra a versão do WeasyPrint (e do pydyf/fonttools, se relevante) hoje instalada na imagem do backend e a declarada em 04_backend/requirements.txt, e a decisão sobre o teto. Se houver teto (`<` próxima major, com a versão atual como base), ele está em requirements.txt e o teste de PDF real do RFO (T174) continua passando no container, com a saída colada no Doc. Se não der para rodar no container, o Doc diz isso e a alteração em requirements.txt NÃO é feita.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto. Contexto: o status.md (item 0.19(b)) diz que a T173 instalou `libharfbuzz-subset0` nas imagens do backend (R-35 mitigado) e deixou em aberto a decisão sobre um teto de versão do WeasyPrint. O teste que gera o PDF real do RFO veio da T174 (00_docs/backlog-auto/rfo-pdf-real-container.md: 3 passed, 1 xfailed no container, 4 skipped no host). Passos: (1) Leia 00_docs/backlog-auto/ (busque 'R-35', 'harfbuzz', 'WeasyPrint') e a seção do R-35 em 00_docs/projeto/riscos.md (somente leitura). (2) Veja como o WeasyPrint e suas dependências (pydyf, fonttools, tinyhtml5/html5lib) estão declarados em 04_backend/requirements.txt e nos Dockerfiles de 05_infra/ ou 04_backend/. (3) A partir de 05_infra, construa a imagem do backend (um build por vez, sem apagar imagens) e dentro do container obtenha as versões instaladas com `pip show weasyprint pydyf fonttools`. (4) Se o requirements.txt não limitar a versão do WeasyPrint, adicione uma faixa compatível (`>=versão atual,<próxima major`) e reconstrua/rode no container o teste do PDF real do RFO da T174 (o nome do arquivo está no Doc dessa tarefa) e o teste do rfo_pipeline que usa WeasyPrint. Se qualquer um falhar por causa da mudança, reverta a edição de requirements.txt e registre o motivo. (5) Derrube containers descartáveis; não use `docker image prune`/`system prune`. (6) Registre no Doc 00_docs/backlog-auto/weasyprint-teto-versao.md as versões, o raciocínio, a decisão proposta e a saída dos testes. Não valide visualmente o PDF (HT-09 segue humano). Não edite os documentos de gestão compartilhados. Não faça push. Commit: `chore(backend): teto de versão do WeasyPrint (R-35)` com rodapé `Refs status-0.19(b)`.
```

### T182 · Validar o frontend inteiro (lint, build, E2E offline) depois das tarefas GT187 e GT188
- **Status:** done
- **Origem:** status-0.2
- **Papel:** Engenheiro Frontend
- **Depende:** GT187, GT188
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/frontend-validacao-pos-gt187-gt188.md
- **Doc:** 00_docs/backlog-auto/frontend-validacao-pos-gt187-gt188.md
- **Pronto:** O Doc lista, com a saída real de cada comando, o resultado de `npm ci`, `npm run lint`, `npm run build` e da suíte E2E offline (`playwright.offline.config.ts`) rodada duas vezes seguidas, tudo a partir de 03_frontend e um comando por vez. Falhas que existam ficam descritas com a saída e a causa provável. Nenhum arquivo de código é alterado. Nenhum processo (servir-out.mjs, Playwright, containers) fica ativo ao final.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto. Papel: Engenheiro Frontend (.github/agents/frontend.agent.md). Contexto: o status.md (itens 0.2(a), 0.3(a), 0.8(i)) pede uma validação do frontend inteiro antes de enviar a main. As tarefas GT187 (contador de caracteres da legenda) e GT188 (editor de anotação) mudaram bastante o código de 03_frontend depois da última validação completa (T138/T155). Esta tarefa só VALIDA e registra; não corrige código, a não ser que a falha seja trivial e restrita aos testes novos de GT187/GT188 (nesse caso descreva a mudança no Doc e liste o arquivo no campo toca do Doc).

Passo a passo, sempre a partir de 03_frontend e um comando por vez (este PC já ficou sem memória; feche qualquer processo pesado antes e cheque a memória livre):
1. Antes de tudo, confira se há processo órfão: algum `node servir-out.mjs` ocupando a porta 3120 ou Playwright pendurado (Get-Process node, Get-NetTCPConnection -LocalPort 3120). Se houver, encerre com Stop-Process (o `taskkill` pode falhar porque o PATH não tem System32; veja a memória do projeto) e registre no Doc.
2. `npm ci`, depois `npm run lint`, depois `npm run build`. Registre as últimas linhas da saída de cada um.
3. Leia o 00_docs/backlog-auto/ci-e2e-configs-dedicados.md para o comando exato da suíte offline com `playwright.offline.config.ts`. Rode-a duas vezes seguidas, com `--workers=1`, registrando número de passed/failed/skipped e o tempo de cada rodada. Se a segunda rodada diferir da primeira, registre quais testes oscilaram.
4. Ao terminar, confirme que a porta 3120 está livre e que não sobrou processo node/Playwright.

O Doc 00_docs/backlog-auto/frontend-validacao-pos-gt187-gt188.md deve ter: data, hash do commit (`git rev-parse --short HEAD`), versão do Node, tabela com cada comando e resultado real, falhas com saída, e uma seção 'Para o fechamento de lote' dizendo o que atualizar em status.md. Se algum comando não puder rodar (memória, porta), registre isso em vez de inventar resultado. Não toque em 00_docs/projeto/*.md compartilhados. Commit com Conventional Commits, ex.: `docs(frontend): validação pós GT187/GT188 (status-0.2)` e rodapé `Refs status-0.2`.
```

### T183 · Reconciliar o status de T84–T88 (R-23) com os artefatos e propor o texto de fechamento
- **Status:** done
- **Origem:** R-23
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/R23-reconciliacao-status.md
- **Doc:** 00_docs/backlog-auto/R23-reconciliacao-status.md
- **Pronto:** O Doc traz uma tabela T84, T85, T86, T87, T88 e T89 com: status no BACKLOG.md, Doc/artefato esperado, se o artefato existe no repositório (caminho verificado com ls) e conclusão (consistente ou divergente). Traz também o texto exato, para o fechamento de lote, com a nova redação da linha R-23 de riscos.md. Nenhum documento de gestão compartilhado foi editado.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto. Papel: Engenheiro DevOps (.github/agents/devops.agent.md). Contexto: o risco R-23 em 00_docs/projeto/riscos.md diz que o status do backlog não bate com os artefatos (T84/T86 `doing` sem Doc; T87/T88 fora do BACKLOG.md). A linha já informa que T87–T89 e T84 foram resolvidos em 2026-11-18 e que resta a T86. No BACKLOG.md a T86 hoje consta como `done`. Tarefa só de leitura e documentação: (1) no BACKLOG.md, localize T84, T85, T86, T87, T88 e T89 e anote status, campos `Toca` e `Doc`. (2) Para cada uma, confira com ls se os arquivos de `Toca`/`Doc` existem (por exemplo 00_docs/backlog-auto/e2e-modo-leitura.md e 03_frontend/e2e/modo-leitura-dec57.spec.ts para a T86) e leia no Doc se há resultado real registrado, não só intenção. Use `git log --oneline -- <arquivo>` para ver se o commit está na main local. (3) Conclua se R-23 pode ser dado como mitigado ou o que ainda diverge. (4) Registre tudo em 00_docs/backlog-auto/R23-reconciliacao-status.md: tabela, conclusão e a redação proposta da linha R-23 e do campo 'Resta' para riscos.md. Não edite riscos.md, status.md, decisoes.md nem os backlogs. Não rode testes (tarefa documental); diga isso no Doc. Não faça push.
```

### T184 · Atualizar READMEs com a exportação completa (GT182) e os atalhos do editor de anotação (GT188)
- **Status:** done
- **Origem:** GT182-fechamento
- **Papel:** Engenheiro de Software
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/README.md, 03_frontend/README.md, 03_frontend/e2e/README.md, 00_docs/backlog-auto/readmes-gt182-gt188.md
- **Doc:** 00_docs/backlog-auto/readmes-gt182-gt188.md
- **Pronto:** 04_backend/README.md cita a rota GET /api/v1/exportacao (só perfil auditor) e o esquema app/data/exportacao.schema.json; 03_frontend/README.md lista os atalhos reais do editor de anotação (conferidos no código); 03_frontend/e2e/README.md registra a nota sobre o fabric (6.9.1 instalado × 7.4.0 do lock). O Doc lista cada alteração com a linha do README e o arquivo de origem conferido. `git diff --stat` mostra só os quatro arquivos de `toca`.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto. Papel: Engenheiro de Software. Contexto: os Docs 00_docs/backlog-auto/GT182-exportacao-completa.md (seção 'Para o fechamento de lote') e 00_docs/backlog-auto/GT188-editor-ferramentas.md (idem) deixaram três pendências de documentação em READMEs, que não são documentos de gestão e podem ser editados aqui. (1) 04_backend/README.md: acrescente uma seção curta sobre `GET /api/v1/exportacao` (apenas `auditor`, ZIP com JSON e fotos, `manifesto.versao = "1.0"`, esquema em 04_backend/app/data/exportacao.schema.json, o que fica de fora: e-mail de login, hash de senha, URLs assinadas, tokens, tabelas de IA). Confirme cada afirmação lendo o código da rota (procure por `exportacao` em 04_backend/app/api/v1/) e o Doc da GT182; não invente. (2) 03_frontend/README.md: se houver seção do editor de fotos, ou criando uma curta, liste as ferramentas e atalhos reais de 03_frontend/components/photo-annotation-editor.tsx (leia o código; o Doc da GT188 cita L + Shift, H, R, E, Ctrl+Z, Ctrl+Y, Ctrl+Shift+Z, Enter, Esc, recorte 4:3). Copie só o que está no código. (3) 03_frontend/e2e/README.md: registre que, na GT188, o node_modules da main estava com fabric 6.9.1, fora do lock (7.4.0), e que a correção é `npm ci` a partir de 03_frontend antes de rodar o E2E do editor. Confira a versão no package-lock.json. Não rode testes nem build (só texto); registre isso. Escreva o resultado em 00_docs/backlog-auto/readmes-gt182-gt188.md. Não toque em 00_docs/projeto/*. Faça um commit com escopo `docs` e rodapé `Refs GT182, GT188`. Sem push.
```

### T185 · Portal do Cliente: não expor contato do local e orientações de acesso das edificações
- **Status:** done
- **Origem:** GT175-fechamento
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/api/v1/portal.py, 04_backend/app/schemas/portal_edificacao.py, 04_backend/tests/test_portal_edificacao_privacidade.py, 00_docs/backlog-auto/portal-edificacao-privacidade.md
- **Doc:** 00_docs/backlog-auto/portal-edificacao-privacidade.md
- **Pronto:** GET /api/v1/portal/edificacoes responde com um schema próprio que não contém `contato_local_nome`, `contato_local_telefone` nem `orientacoes_acesso`; os demais campos usados pelo frontend do portal continuam presentes. O teste novo passa no PostgreSQL de 05_infra (localhost:5433), assim como os testes de portal existentes; `ruff check .` limpo nos arquivos tocados. O Doc registra a decisão proposta (padrão conservador, LGPD) e o comando e saída dos testes. Se o PostgreSQL não estiver no ar, o Doc diz que os testes não rodaram.
- **Prompt:**
```text
Siga a 'Regra de pronto' do BACKLOG.md e as regras do projeto. Papel: Engenheiro Backend (.github/agents/backend.agent.md). Contexto: o Doc 00_docs/backlog-auto/GT175-cadastro-campos-backend.md (seção 'Efeito colateral', por volta da linha 80) registra que `GET /api/v1/portal/edificacoes` (04_backend/app/api/v1/portal.py, função `listar_edificacoes_portal`) responde com `EdificacaoRead`. Por isso o usuário do Portal do Cliente passou a ver `contato_local_nome`, `contato_local_telefone` e `orientacoes_acesso`, dados internos de campo que o AGENTS_CLIENTE.md §11 (00_docs/cliente_sugestoes/) manda tratar com cuidado (LGPD). Decisão de negócio: nenhuma foi tomada; adote o padrão conservador e reversível: o portal não expõe esses três campos. Passos: (1) leia portal.py e o schema `EdificacaoRead` em 04_backend/app/schemas/; veja quais campos o frontend do portal usa (grep em 03_frontend/app/portal e lib/types.ts, só leitura). (2) Crie 04_backend/app/schemas/portal_edificacao.py com `PortalEdificacaoRead`: todos os campos de `EdificacaoRead` menos os três acima (herde ou derive de forma que um campo novo de EdificacaoRead não vaze sem querer: prefira lista explícita de campos permitidos). (3) Use-o como `response_model` da rota do portal; não altere `EdificacaoRead` nem as rotas internas. (4) Escreva 04_backend/tests/test_portal_edificacao_privacidade.py: cria edificação com os três campos preenchidos, consulta como usuário do portal (veja como os testes de portal existentes fazem login e vínculo) e afirma que as chaves não aparecem no JSON, e que as rotas internas (`GET /api/v1/edificacoes/{id}`) ainda as devolvem. (5) Rode a partir de 04_backend, um comando por vez: `pytest tests/test_portal_edificacao_privacidade.py` e os testes de portal já existentes (`pytest -k portal`), depois `ruff check .`. Suba o PostgreSQL de 05_infra/docker-compose.yml se necessário e derrube os containers descartáveis ao terminar. (6) Registre em 00_docs/backlog-auto/portal-edificacao-privacidade.md: o que mudou, saída dos comandos, e a proposta de DEC (portal só expõe lista explícita de campos; reabrir se a Garra pedir o contato no portal). Não edite 00_docs/projeto/*. Commit `fix(backend): portal não expõe contato do local (GT175)` com rodapé `Refs GT175`. Sem push.
```

---

## Bloco V — Fechamento de riscos abertos: Ocorrências, dependências, assinaturas e few-shots

### T186 · Validar com PostgreSQL as correções L1–L7 de Ocorrências e fechar o R-13
- **Status:** done
- **Origem:** R-13
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/ocorrencias-validacao-banco-r13.md, 04_backend/tests/test_ocorrencias_regras.py, 04_backend/app/services/ocorrencia_service.py, 04_backend/app/repositories/ocorrencia_repository.py, 04_backend/app/api/v1/ocorrencias.py
- **Doc:** 00_docs/backlog-auto/ocorrencias-validacao-banco-r13.md
- **Pronto:** 04_backend/tests/test_ocorrencias_regras.py, test_ocorrencias_prioridade.py, test_ocorrencias_gut.py e test_ocorrencias_dashboard.py rodados contra o PostgreSQL (localhost:5433) com resultado real (passed/failed) registrado no Doc; qualquer falha por defeito do código corrigida e repetida até passar, ou registrada com causa se não der; `ruff check .` limpo nos arquivos tocados; o Doc diz se o R-13 pode ser fechado (sem editar riscos.md).
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: o risco R-13 (00_docs/projeto/riscos.md, seção R-13) diz que as correções L1–L7 do CRUD de Ocorrências (DEC-34; situação e classificação fora do enum, existência de sistema/subsistema/inspeção com 404/422 em vez de 500, subsistema de outro sistema, PUT que move a ocorrência de inspeção ou apaga seq_numero) foram aplicadas na T08 sem que os testes rodassem, por falta de PostgreSQL. Tarefa: (1) suba o PostgreSQL de 05_infra/docker-compose.yml a partir de 05_infra/ (só o serviço do banco; se o MinIO for necessário para algum teste, suba-o também). Se o banco não subir, registre no Doc que não rodou e não invente resultado. (2) A partir de 04_backend/, rode um arquivo por vez, com limite de tempo (pytest-timeout ou Stop-Process; o `timeout` do MSYS não mata o pytest): tests/test_ocorrencias_regras.py, tests/test_ocorrencias_prioridade.py, tests/test_ocorrencias_gut.py, tests/test_ocorrencias_dashboard.py e tests/test_rfo_docx_ocorrencias.py. Não exporte o .env principal inteiro (ele aponta para DeepSeek); o conftest.py já força o provedor fake. (3) Para cada falha, decida se é defeito do código (corrija em app/services/ocorrencia_service.py, app/repositories/ocorrencia_repository.py ou app/api/v1/ocorrencias.py) ou fixture/teste desatualizado (corrija o teste, sem enfraquecer a asserção). Não crie migration. (4) Rode `ruff check .` em 04_backend. (5) Derrube os containers descartáveis ao terminar. (6) Registre no Doc 00_docs/backlog-auto/ocorrencias-validacao-banco-r13.md: comandos, contagens passed/failed/skipped por arquivo, correções feitas, e a conclusão explícita sobre fechar ou manter o R-13. Não edite riscos.md, status.md, decisoes.md nem backlog-tarefas.md. Commit: `test(backend): valida Ocorrências com PostgreSQL (R-13)` com rodapé `Refs R-13` e a linha de coautoria exigida. Não faça push.
```

### T187 · Reavaliar o npm audit do frontend após Next 15 e Fabric 7 (R-12)
- **Status:** done
- **Origem:** R-12
- **Papel:** Engenheiro Frontend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 00_docs/backlog-auto/npm-audit-pos-next15.md, 03_frontend/package.json, 03_frontend/package-lock.json
- **Doc:** 00_docs/backlog-auto/npm-audit-pos-next15.md
- **Pronto:** `npm audit` (e `npm audit --omit=dev`) em 03_frontend rodados e a contagem por severidade registrada no Doc, comparada com os 30 achados originais (2 críticos) do R-12; correções sem major aplicadas só se `npm audit fix` (sem --force) as oferecer; `npm run lint` e `npm run build` passam depois de qualquer mudança em package*.json (ou o Doc diz que não rodaram e por quê); o Doc lista os achados restantes com pacote, severidade, se é de produção e a recomendação para fechar ou manter o R-12.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: o R-12 (00_docs/projeto/riscos.md) registra 30 vulnerabilidades no frontend (2 críticas, entre elas next 14.2.35). A T114 já subiu Next 15.5.29 e Fabric 7 na main local, mas ninguém reavaliou o `npm audit` depois. Tarefa, em 03_frontend/ (um comando de cada vez, o PC já ficou sem memória): (1) confirme as versões instaladas de next, react, fabric e a imagem Node do Dockerfile do frontend, só lendo; rode `npm ci` se node_modules estiver ausente ou inconsistente. (2) Rode `npm audit` e `npm audit --omit=dev`, e registre contagens por severidade e a lista de pacotes restantes (nome, severidade, caminho, produção ou dev, se há correção sem major). (3) Se `npm audit fix` SEM `--force` resolver achados sem trocar versão major, aplique e registre; nunca use `--force` e não faça upgrade major. (4) Se package.json ou package-lock.json mudou, rode `npm run lint` e depois `npm run build` (um de cada vez) e registre o resultado; se não mudou nada, diga isso e não é preciso rodar o build. (5) Registre no Doc 00_docs/backlog-auto/npm-audit-pos-next15.md: tabela antes/depois, achados restantes, recomendação sobre fechar o R-12 e, se sobrarem achados críticos ou altos em produção, a proposta de tarefa seguinte. Não edite riscos.md, status.md, decisoes.md nem backlog-tarefas.md. Commit: `chore(frontend): reavalia npm audit pós Next 15 (R-12)` com rodapé `Refs R-12` e a linha de coautoria exigida. Não faça push.
```

### T188 · Auditar assinaturas de responsáveis com chave inexistente no storage (consequência da DEC-64)
- **Status:** done
- **Origem:** DEC-64
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/auditoria-assinaturas-responsaveis.md, 04_backend/app/scripts/auditar_assinaturas_responsaveis.py, 04_backend/tests/test_auditar_assinaturas_responsaveis.py
- **Doc:** 00_docs/backlog-auto/auditoria-assinaturas-responsaveis.md
- **Pronto:** Existe o script `python -m app.scripts.auditar_assinaturas_responsaveis` somente leitura (nunca altera banco nem storage) que lista responsáveis cuja `assinatura_storage_key` tem formato inválido ou não existe no storage, com saída em texto e `--json`; testes novos com storage falso passam contra o PostgreSQL (localhost:5433) e cobrem chave válida, formato inválido, inexistente e responsável sem assinatura; `ruff check .` limpo; Doc registra comandos e resultados reais.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: a DEC-64 (00_docs/projeto/decisoes.md) passou a validar `assinatura_storage_key` do responsável só quando a chave muda; a consequência registrada é que uma chave antiga inválida permanece até ser trocada, e o relatório de órfãos (04_backend/app/scripts/relatorio_orfaos.py) trata a chave como vinculada. Falta uma forma de descobrir essas chaves. Tarefa: crie 04_backend/app/scripts/auditar_assinaturas_responsaveis.py, no estilo de relatorio_orfaos.py (leia-o antes e reaproveite a conexão, o cliente de storage e a validação de formato que a T119/T131 criaram para a assinatura, em vez de duplicá-las). O script percorre todos os responsáveis com `assinatura_storage_key` não nula e classifica cada um como `ok`, `formato-invalido` ou `inexistente-no-storage`; imprime resumo e lista por responsável (id, nome, chave, motivo) e aceita `--json`; sai com código 0 se não houver problema e 1 se houver. É estritamente somente leitura: não corrige, não apaga e não escreve no storage. Escreva 04_backend/tests/test_auditar_assinaturas_responsaveis.py com storage falso (padrão do test_assinatura_storage_key.py) cobrindo os quatro casos e o código de saída. Rode a partir de 04_backend/, um arquivo por vez e com limite de tempo: o novo teste, test_assinatura_storage_key.py e test_responsaveis*.py se existirem, e `ruff check .`; o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433) precisa estar no ar, senão registre que não rodou. Não crie migration nem variável de ambiente. Derrube containers descartáveis ao terminar. Registre no Doc 00_docs/backlog-auto/auditoria-assinaturas-responsaveis.md o uso do script, a saída de exemplo e os resultados reais dos testes. Não edite riscos.md, status.md, decisoes.md nem backlog-tarefas.md. Commit: `feat(backend): audita assinaturas de responsáveis sem objeto no storage (DEC-64)` com rodapé `Refs DEC-64` e a linha de coautoria exigida. Não faça push.
```

### T189 · Alinhar few-shots do DeepSeek à chave legenda_tecnica e invalidar o cache (consequência da DEC-67)
- **Status:** done
- **Origem:** DEC-67
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 00_docs/backlog-auto/ia-few-shots-legenda-tecnica.md, 04_backend/app/services/legenda_ia/deepseek.py, 04_backend/tests/test_deepseek_instrucao_json.py
- **Doc:** 00_docs/backlog-auto/ia-few-shots-legenda-tecnica.md
- **Pronto:** Os exemplos de resposta (few-shots) montados em `deepseek.py` usam a chave `legenda_tecnica`, o parser continua aceitando `legenda_tecnica` e `legenda_sugerida` (compatibilidade com respostas antigas e com o cache), a instrução JSON deixa de precisar da frase que explica o alias, e a chave de cache do adapter muda de modo que respostas geradas com os exemplos antigos não sejam servidas; testes novos em test_deepseek_instrucao_json.py cobrem as três coisas e passam junto com test_legenda_ia_deepseek.py (sem chamada real à API); `ruff check .` limpo; Doc registra o antes/depois e os resultados reais.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: a DEC-67 (00_docs/projeto/decisoes.md) fez a T128 alinhar a instrução JSON do adapter DeepSeek (04_backend/app/services/legenda_ia/deepseek.py) à chave `legenda_tecnica` dos prompts, mas deixou os few-shots com `legenda_sugerida` (linha ~113, `resposta = {"legenda_sugerida": exemplo.legenda, ...}`) e uma frase na instrução (linha ~56) explicando o alias; o cache local não é invalidado e serve respostas antigas até o TTL. A DEC-67 lista como em aberto: trocar o alias nos few-shots e limpar o cache ao ativar o prompt compacto. Tarefa: (1) leia deepseek.py, tests/test_deepseek_instrucao_json.py e tests/test_legenda_ia_deepseek.py, e o módulo de cache/telemetria usado pelo adapter (app/services/legenda_ia/telemetria.py e onde a chave de cache é calculada). (2) Troque a chave dos few-shots para `legenda_tecnica` e remova da instrução a frase do alias; mantenha o parser lendo `dados.get("legenda_sugerida", dados.get("legenda_tecnica"))` (ou equivalente) sem mudar o contrato nem o schema do banco. (3) Faça a chave de cache incorporar uma versão do formato dos exemplos/da instrução (constante nova, por exemplo `FORMATO_EXEMPLOS = "v2"`), para que entradas antigas deixem de bater; não apague linhas de cache nem de `chamadas_ia`, e não crie migration. (4) Acrescente testes em test_deepseek_instrucao_json.py: few-shots usam `legenda_tecnica`; o parser aceita as duas chaves; a chave de cache difere da calculada com o formato antigo. Nenhum teste chama a API real: o conftest.py força o provedor fake; não exporte o .env principal (usa DeepSeek) nem leia DEEPSEEK_API_KEY. (5) Rode a partir de 04_backend/, um arquivo por vez e com limite de tempo: test_deepseek_instrucao_json.py, test_legenda_ia_deepseek.py e os testes de cache/telemetria da legenda IA que existirem (o PostgreSQL de 05_infra/docker-compose.yml em localhost:5433 precisa estar no ar para os que usam banco; senão registre que não rodou); depois `ruff check .`. Derrube containers descartáveis ao terminar. (6) Registre no Doc 00_docs/backlog-auto/ia-few-shots-legenda-tecnica.md o que mudou, que a qualidade da legenda NÃO foi medida (isso é da rodada `live` IA-07) e a proposta de decisão (complemento da DEC-67) sem editar decisoes.md. Não edite riscos.md, status.md, decisoes.md nem backlog-tarefas.md. Commit: `fix(backend): few-shots da legenda IA usam legenda_tecnica e cache versionado (DEC-67)` com rodapé `Refs DEC-67` e a linha de coautoria exigida. Não faça push.
```

### T190 · Teste estático dos gatilhos dos workflows de CI, sync e Pages (DEC-61/DEC-72)
- **Status:** done
- **Origem:** DEC-61
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_workflows_gatilhos.py, 00_docs/backlog-auto/workflows-gatilhos-teste.md
- **Doc:** 00_docs/backlog-auto/workflows-gatilhos-teste.md
- **Pronto:** Existe 04_backend/tests/test_workflows_gatilhos.py com testes passando que leem os YAMLs de .github/workflows e verificam: (1) o `name` do workflow de CI é exatamente o listado em `on.workflow_run.workflows` de sync-deploy-branches.yml e de deploy-pages.yml; (2) ambos filtram `branches: [main]` e exigem `conclusion == 'success'` e `event == 'push'` (ou equivalente já existente); (3) workflow_dispatch segue presente. `ruff check .` limpo em 04_backend. Resultado registrado no Doc, com a ressalva de que o caminho com CI verde não foi observado no GitHub.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md (leia-a primeiro). Contexto: a DEC-61 (00_docs/projeto/decisoes.md, ~linha 810) fez o sync-deploy-branches.yml disparar por `workflow_run` do CI só com sucesso na main, e a DEC-72 (~linha 948) fez o deploy-pages.yml fazer o mesmo. Se o `name:` do workflow de CI divergir do texto em `workflows:` dessas duas regras, o gatilho deixa de disparar em silêncio. Nenhum teste protege isso. Tarefa: crie 04_backend/tests/test_workflows_gatilhos.py (pytest, use PyYAML se já estiver em requirements; senão parse mínimo e NÃO adicione dependência sem registrar no Doc) que leia os arquivos de .github/workflows/ (caminho relativo ao arquivo de teste, subindo até a raiz do repositório) e verifique: (1) o `name` do workflow ci.yml é o mesmo listado em `on.workflow_run.workflows` de sync-deploy-branches.yml e de deploy-pages.yml (atenção: em PyYAML a chave `on` vira booleano True; trate); (2) esses gatilhos filtram a branch main e os jobs/condições exigem `conclusion == 'success'`; (3) `workflow_dispatch` continua presente nos dois; (4) o deploy-pages.yml faz checkout do `head_sha` do workflow_run. Se o teste revelar divergência real, NÃO altere os workflows: registre no Doc. Não faça push nem toque nas branches main_back/main_front/staging_*. Rode a partir de 04_backend/: `pytest tests/test_workflows_gatilhos.py` (se o conftest exigir PostgreSQL de 05_infra e ele não estiver no ar, registre que não rodou, em vez de inventar) e `ruff check .`. Registre no Doc 00_docs/backlog-auto/workflows-gatilhos-teste.md: o que foi verificado, saída dos testes, e que o caminho com CI verde segue não observado no GitHub. Não edite os documentos de gestão compartilhados. Commit: `test(backend): valida gatilhos dos workflows de CI/sync/Pages (DEC-61)` com rodapé `Refs DEC-61`.
```

### T191 · Teste estático dos Dockerfiles do backend (harfbuzz, usuário não-root, sem segredos)
- **Status:** done
- **Origem:** DEC-60
- **Papel:** Engenheiro DevOps
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** baixa
- **Toca:** 04_backend/tests/test_dockerfiles_estatico.py, 00_docs/backlog-auto/dockerfiles-teste-estatico.md
- **Doc:** 00_docs/backlog-auto/dockerfiles-teste-estatico.md
- **Pronto:** Existe 04_backend/tests/test_dockerfiles_estatico.py passando, cobrindo os dois Dockerfiles do backend (o de desenvolvimento e 04_backend/Dockerfile.render): instalam `libharfbuzz-subset0`; nenhum faz COPY de `.env` ou chaves; o Dockerfile.render roda o app como `appuser` via `setpriv` (DEC-60 P3). `ruff check .` limpo. Resultado no Doc.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: a T173 (R-35, WeasyPrint) fez as imagens do backend instalarem `libharfbuzz-subset0`; a DEC-60 P3 (00_docs/projeto/decisoes.md ~linha 804) define que Dockerfile.render inicia como root só para preparar o disco e roda o uvicorn como `appuser` via `setpriv`. Nada impede uma regressão silenciosa. Tarefa: liste os Dockerfiles em 04_backend/ (ex.: Dockerfile, Dockerfile.render; confirme com Glob) e crie 04_backend/tests/test_dockerfiles_estatico.py, que lê esses arquivos como texto e verifica: (1) todos instalam `libharfbuzz-subset0`; (2) nenhum tem `COPY`/`ADD` de `.env`, `*.pem` ou chaves; (3) Dockerfile.render contém `setpriv` e referencia `appuser`; (4) nenhum usa tag `latest` na imagem base. Se algum Dockerfile não cumprir uma regra que já deveria valer, NÃO o altere: registre no Doc como achado. Não suba Docker nem apague imagens. A partir de 04_backend/: `pytest tests/test_dockerfiles_estatico.py` (se o conftest exigir PostgreSQL e ele não estiver no ar, registre que não rodou) e `ruff check .`. Registre no Doc 00_docs/backlog-auto/dockerfiles-teste-estatico.md. Commit `test(backend): teste estático dos Dockerfiles do backend (DEC-60)` / `Refs DEC-60`.
```

### T192 · Teste de consistência entre Settings, .env.example, compose e render.yaml (padrões seguros, DEC-63)
- **Status:** done
- **Origem:** DEC-63
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_env_consistencia.py, 00_docs/backlog-auto/env-consistencia-teste.md
- **Doc:** 00_docs/backlog-auto/env-consistencia-teste.md
- **Pronto:** Existe 04_backend/tests/test_env_consistencia.py passando que verifica: (1) todo campo de Settings (04_backend/app/core/config.py ou equivalente) com chave de ambiente tem entrada em 04_backend/.env.example, ou está numa lista explícita de exceções justificada no teste; (2) `LEGENDA_IA_RAG_ATIVO` tem padrão False no código e valor false nos exemplos de env, no compose de 05_infra e no render.yaml (DEC-63); (3) nenhum .env.example contém segredo real (JWT_SECRET_KEY e senhas só placeholders). Lacunas encontradas ficam listadas no Doc (não corrigidas aqui). `ruff check .` limpo.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: a DEC-63 (00_docs/projeto/decisoes.md ~linha 837) desligou `LEGENDA_IA_RAG_ATIVO` por padrão em código, exemplos de env e compose; um valor definido no Render prevalece (R-27). Variáveis novas costumam ficar fora do .env.example. Tarefa: localize a classe Settings (Grep por `BaseSettings` em 04_backend/app) e os arquivos 04_backend/.env.example, 05_infra/.env.example (se existir), 05_infra/docker-compose*.yml e render.yaml (Glob na raiz e 05_infra). Crie 04_backend/tests/test_env_consistencia.py com os três testes descritos em 'pronto', lendo os arquivos como texto/YAML com caminhos relativos ao arquivo de teste. Para (1), converta o nome do campo em MAIÚSCULAS; mantenha no próprio teste uma lista curta de exceções, cada uma com comentário do motivo. NÃO edite .env.example, compose nem render.yaml nesta tarefa: se achar variável faltando, registre no Doc como lacuna para outra tarefa (isto mantém `toca` disjunto das demais). Nunca leia nem exporte o .env principal (usa DeepSeek real). Rode a partir de 04_backend/: `pytest tests/test_env_consistencia.py` (se o conftest exigir PostgreSQL de 05_infra e ele não estiver no ar, registre que não rodou) e `ruff check .`. Registre no Doc 00_docs/backlog-auto/env-consistencia-teste.md: testes, saída e lista de lacunas. Commit `test(backend): consistência de variáveis de ambiente e padrão do RAG (DEC-63)` / `Refs DEC-63`.
```

### T193 · Caracterizar os caminhos de remoção de foto com legenda IA aprovada (DEC-69)
- **Status:** done
- **Origem:** DEC-69
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/tests/test_foto_aprovada_caminhos_remocao.py, 00_docs/backlog-auto/foto-aprovada-caminhos-remocao.md
- **Doc:** 00_docs/backlog-auto/foto-aprovada-caminhos-remocao.md
- **Pronto:** Existe 04_backend/tests/test_foto_aprovada_caminhos_remocao.py passando com PostgreSQL, documentando o comportamento ATUAL (sem alterar código de app): (a) DELETE da foto aprovada por `auxiliar` → 403 e por `auditor` → 2xx; (b) editar a legenda da foto aprovada como auxiliar volta a `rascunho` e então a remoção por auxiliar é aceita; (c) excluir a ocorrência vinculada desvincula a foto aprovada sem exigir auditor. O Doc lista os três caminhos como opções para o dono (fechar ou aceitar), sem propor DEC nova além de texto no Doc.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: a DEC-69 (00_docs/projeto/decisoes.md ~linha 915) exige perfil auditor para remover foto com `status_validacao_ia = 'aprovada'`, mas lista caminhos que contornam isso (editar legenda → volta a rascunho → remover; excluir a ocorrência desvincula a foto). O dono precisa decidir fechar ou aceitar (R-30). Tarefa: SEM alterar código de app, escreva testes de caracterização em 04_backend/tests/test_foto_aprovada_caminhos_remocao.py. Veja como 04_backend/tests/test_seg_ia_06* (Glob por `seg_ia_06` e `foto_aprovada`) e os testes de fotos montam usuários auditor/auxiliar, ocorrência e foto aprovada, e reutilize essas fixtures/padrões; use o provedor fake (nunca o DeepSeek real, nunca exporte o .env principal). Cubra os casos (a), (b), (c) de 'pronto'. Se um comportamento real diferir do descrito na DEC-69, o teste deve registrar o comportamento real e o Doc deve apontar a divergência. Requer o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), subido com `docker compose` a partir de 05_infra/; se não subir, registre que não rodou, não invente resultado. Rode um pytest por vez: `pytest tests/test_foto_aprovada_caminhos_remocao.py` e `ruff check .` em 04_backend; derrube os containers descartáveis ao terminar e nunca apague imagens Docker. Registre no Doc 00_docs/backlog-auto/foto-aprovada-caminhos-remocao.md os testes, a saída e as três opções para o dono. Não edite decisoes.md/riscos.md. Commit `test(backend): caracteriza caminhos de remoção de foto aprovada (DEC-69)` / `Refs DEC-69`.
```

### T194 · Medir a resolução impressa das fotos do DOCX com o limite de 640 px e tornar o limite das vistorias configurável (DEC-70)
- **Status:** done
- **Origem:** DEC-70
- **Papel:** Engenheiro Backend
- **Depende:** T192
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/services/, 04_backend/tests/test_docx_fotos_limite_vistorias.py, 04_backend/.env.example, 00_docs/backlog-auto/docx-fotos-limite-vistorias.md
- **Doc:** 00_docs/backlog-auto/docx-fotos-limite-vistorias.md
- **Pronto:** O limite de lado maior das fotos do DOCX da Vistoria Cautelar e da Residencial pode ser configurado por variável de ambiente nova (ex.: `DOCX_FOTO_MAX_LADO_VISTORIAS`), com padrão 640 (comportamento atual inalterado), documentada em 04_backend/.env.example. Teste novo passa mostrando que o padrão mantém 640 px e que um valor maior (ex.: 1260) é respeitado; os testes existentes de DOCX com fotos (test_docx_fotos*, test_ltip_docx_fotos) não regridem. O Doc registra a tabela de dpi (640 vs 1260) e deixa a escolha do valor definitivo ao dono. `pytest` dos arquivos tocados e `ruff check .` limpos.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: a DEC-70 (00_docs/projeto/decisoes.md ~linha 926) limitou a 640 px (JPEG q80) as fotos do DOCX do RFIP e das vistorias; as vistorias ficam com ~76–116 dpi, contra ~200 dpi no LTIP. O dono ainda não decidiu aceitar ou usar limite próprio nas vistorias (~1260 px dão 200 dpi em 160 mm). Para não bloquear a decisão, torne o limite configurável SEM mudar o padrão. Tarefa: (1) em 04_backend/app/services/ localize a função/constante que reduz fotos para 640 px (Grep `640` e `reduz` em 04_backend/app; veja 00_docs/backlog-auto/docx-fotos-reduzidas.md); (2) introduza uma variável de ambiente nova, lida via Settings (siga o padrão do projeto), usada só pelos pipelines da Vistoria Cautelar e da Vistoria Residencial, com padrão 640; LTIP e RFIP continuam com o limite atual; (3) acrescente a variável comentada a 04_backend/.env.example (dependência: a tarefa C só lê esse arquivo, não o altera); (4) crie 04_backend/tests/test_docx_fotos_limite_vistorias.py com foto sintética grande (Pillow) provando que o padrão reduz a 640 e que um valor maior é respeitado, sem exigir WeasyPrint (testes de DOCX não precisam dele; se precisarem, ambiente docker); (5) no Doc 00_docs/backlog-auto/docx-fotos-limite-vistorias.md calcule e registre a tabela de dpi para foto paisagem 4:3 e retrato em 160 mm com 640 e 1260 px e o tamanho do DOCX com 40 fotos sintéticas em cada limite. PDF, templates e layout.json não mudam (DEC-25). Não altere o padrão nem decida pelo dono. Requer PostgreSQL de 05_infra (localhost:5433) para os testes que dependem dele; se não estiver no ar, registre. Um pytest por vez, depois `ruff check .` em 04_backend; derrube containers ao terminar, não apague imagens. Commit `feat(backend): limite de foto do DOCX das vistorias configurável (DEC-70)` / `Refs DEC-70`.
```

---

## Bloco MVP — Lacunas para o MVP completo (2026-12-31)

Origem: [00_docs/engenharia-mvp.md](00_docs/engenharia-mvp.md), seção 8.

### T195 · Devolver as fotos da ocorrência e a URL assinada na leitura
- **Status:** done
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Backend
- **Depende:** —
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/foto_service.py, 04_backend/app/schemas/foto.py, 04_backend/app/schemas/ocorrencia.py, 04_backend/app/services/ocorrencia_service.py, 04_backend/app/repositories/ocorrencia_repository.py, 04_backend/app/services/visita_service.py, 04_backend/app/api/v1/fotos.py, 04_backend/openapi/, 04_backend/tests/test_fotos_leitura.py, 00_docs/backlog-auto/mvp-t195.md
- **Doc:** 00_docs/backlog-auto/mvp-t195.md
- **Pronto:** GET e PUT de ocorrência e a leitura da visita/inspeção devolvem as fotos com URL assinada gerada na leitura e nunca gravada no banco; objeto do storage só é apagado depois do commit; Pillow e boto3 não rodam no event loop; testes novos passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. Hoje `OcorrenciaRead` não devolve `fotos` e `url_publica` nunca é preenchida, então as fotos somem ao reabrir a tela. (1) Inclua `fotos` em OcorrenciaRead com carregamento explícito (sem N+1 nem lazy load em async). (2) Preencha `url_publica` das fotos na serialização com a URL assinada do storage (15 min), sem persistir e sem tornar a leitura 500 se a assinatura falhar (nulo e log); vale para ocorrência, visita, inspeção e GET /fotos/{id}. O portal do cliente não pode passar a expor nada novo. (3) Em `remover`, faça o commit antes de apagar do storage; falha no storage vira log. (4) Rode Pillow e chamadas síncronas do storage em `asyncio.to_thread`. (5) Atualize o openapi.json versionado pelo script do projeto. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t195.md e faça commit com `Refs T195`.
```

### T196 · Fotos na tela: miniatura, edição que não se perde, ordem e remoção segura
- **Status:** done
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Frontend
- **Depende:** T195
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 03_frontend/components/foto-upload.tsx, 03_frontend/components/photo-annotation-editor.tsx, 03_frontend/lib/types.ts, 03_frontend/e2e/fotos-reabrir.spec.ts, 00_docs/backlog-auto/mvp-t196.md
- **Doc:** 00_docs/backlog-auto/mvp-t196.md
- **Pronto:** Ao reabrir uma ocorrência as fotos aparecem com imagem carregada e botão de anotar; falha no envio mantém a edição e permite tentar de novo; reordenar funciona após recarregar; remover pede confirmação; E2E novo cobre isso.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. A API agora devolve `fotos` na ocorrência e `url_publica` assinada (T195). Em components/foto-upload.tsx: (1) mostre a miniatura com a URL devolvida e trate URL vencida (onError busca GET /fotos/{id} uma vez); (2) só feche o editor depois que o envio der certo, mantendo a edição e oferecendo nova tentativa; (3) corrija `moveFoto`: use a lista ordenada, atualize `ordem` no estado e permita mover para baixo; (4) confirme antes de remover e use alvo de toque de pelo menos 40 px; (5) se o vínculo falhar depois do upload, descarte o envio com DELETE /fotos/upload. Confira que a imagem realmente carregou no teste (naturalWidth > 0 ou resposta simulada). Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t196.md e faça commit com `Refs T196`.
```

### T197 · Validar fotos e avisar omissões na emissão, com limite de simultâneas
- **Status:** done
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Backend
- **Depende:** T195
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/relatorio_service.py, 04_backend/app/services/report_generator/, 04_backend/app/schemas/relatorio.py, 04_backend/app/api/v1/relatorios.py, 04_backend/app/core/config.py, 04_backend/.env.example, 04_backend/openapi/, 04_backend/tests/test_emissao_validacoes.py, 00_docs/backlog-auto/mvp-t197.md
- **Doc:** 00_docs/backlog-auto/mvp-t197.md
- **Pronto:** Emitir laudo (exceto RFO) com ocorrência NAO_CONFORME sem foto devolve 422 listando as ocorrências; a resposta da emissão traz `avisos`; há limite configurável de emissões simultâneas; testes novos passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. RN-03 e RN-08 (00_docs/estudo-do-contexto.md) exigem foto por não conformidade e hoje nada verifica. (1) Nos emissores que imprimem ocorrências, bloqueie com 422 (mesmo formato dos campos obrigatórios) quando houver NAO_CONFORME sem foto. No RFO apenas avise (R-36 é decisão do dono; não mude o modelo). (2) Acrescente à resposta `avisos: list[str]` com: ocorrências registradas que o RFO não imprime, RFO sem visita, sistemas prediais sem registro (RN-10), documento técnico não analisado (RN-12), fotos além da primeira que LTIP/RFIP não imprimem, assinatura/capa/imagem aérea ausente (aproveite `contexto["avisos"]`, hoje ignorado). (3) Semáforo por processo com `RELATORIO_EMISSOES_SIMULTANEAS` (padrão 1): se a vaga não vier em tempo curto, 503 com Retry-After. (4) Não mantenha transação aberta sem necessidade durante a geração. Não altere templates nem layout.json. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t197.md e faça commit com `Refs T197`.
```

### T198 · Mostrar os avisos da emissão e as pendências na tela do relatório
- **Status:** doing
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Frontend
- **Depende:** T197
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/components/relatorio/, 03_frontend/app/inspecoes/relatorio/, 03_frontend/e2e/relatorio-avisos.spec.ts, 00_docs/backlog-auto/mvp-t198.md
- **Doc:** 00_docs/backlog-auto/mvp-t198.md
- **Pronto:** A tela mostra os avisos após emitir e a lista de ocorrências sem foto no 422, com link para corrigir; o botão fica travado durante a emissão e o 503 tem mensagem clara; E2E novo cobre isso.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. A emissão agora devolve `avisos` e pode responder 422 com ocorrências sem foto e 503 quando já há emissão em andamento (T197: leia o Doc e 04_backend/app/schemas/relatorio.py). Mostre os avisos de forma visível e acessível, liste as pendências com link para /inspecoes/ocorrencias?id=..., e impeça clique duplo. Em queda de conexão, oriente a conferir a lista de versões antes de emitir de novo e recarregue a lista. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t198.md e faça commit com `Refs T198`.
```

### T199 · Integridade de ocorrências e contratos, índices e filtro por período
- **Status:** doing
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Backend
- **Depende:** T195, T197
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/repositories/, 04_backend/app/services/edificacao_service.py, 04_backend/app/services/contrato_service.py, 04_backend/app/models/, 04_backend/alembic/versions/, 04_backend/app/api/v1/contratos.py, 04_backend/app/api/v1/auth.py, 04_backend/app/api/v1/usuarios.py, 04_backend/openapi/, 04_backend/tests/test_integridade_mvp.py, 00_docs/backlog-auto/mvp-t199.md
- **Doc:** 00_docs/backlog-auto/mvp-t199.md
- **Pronto:** Ocorrências simultâneas não repetem número; trocar o tipo do contrato com visitas, ocorrências ou relatórios dá 409; média GUT ignora vazios; GET /contratos aceita período; índices criados por migration que só acrescenta; testes novos passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. (1) Calcule `seq_numero` da ocorrência com a mesma trava já usada em visitas (não crie UNIQUE: pode haver duplicata antiga). (2) Recuse com 409 mudar `tipo_servico` se a inspeção tiver visitas, ocorrências ou relatórios. (3) `obter_dashboard`: média GUT só com ocorrências que têm GUT; sem nenhuma, nulo ou o valor que o contrato atual da API aceite. (4) Filtros `data_de` e `data_ate` em GET /contratos sobre a data de início (RF-09), com 422 se invertidos. (5) Migration aditiva com índices em fotos.ocorrencia_id, fotos.visita_id, ocorrencias.inspecao_id e contratos.edificacao_id, com downgrade. (6) E-mail ou vínculo repetido em corrida vira 409, não 500. Uma única head no Alembic. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t199.md e faça commit com `Refs T199`.
```

### T200 · Abrir o documento técnico da edificação
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Fullstack
- **Depende:** T199
- **Ambiente:** docker
- **Dificuldade:** media
- **Toca:** 04_backend/app/api/v1/edificacoes.py, 04_backend/openapi/, 04_backend/tests/test_documento_tecnico.py, 03_frontend/app/edificacoes/detalhe/, 03_frontend/e2e/documento-tecnico.spec.ts, 00_docs/backlog-auto/mvp-t200.md
- **Doc:** 00_docs/backlog-auto/mvp-t200.md
- **Pronto:** A equipe abre um documento técnico anexado por URL assinada; cliente recebe 403; anexar durante a edição não apaga o que foi digitado; testes novos passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. Hoje o documento pode ser enviado mas não aberto. (1) Crie uma rota GET de download que devolva URL assinada, só para auditor e auxiliar, aceitando apenas documento que esteja em `documentos_tecnicos` daquela edificação (nunca uma chave livre vinda do cliente). (2) Na tela de detalhe, botão para abrir. (3) O envio de documento chama `load()`, que desmonta o formulário em edição: recarregue sem perder o texto. (4) O upload ao storage deve rodar em `asyncio.to_thread`. Teste também o POST de documentos. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t200.md e faça commit com `Refs T200`.
```

### T201 · Completar a trilha de auditoria e a exportação
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Backend
- **Depende:** T199, T200
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/services/auditoria_service.py, 04_backend/app/services/exportacao_service.py, 04_backend/app/services/relatorio_conteudo_service.py, 04_backend/app/api/v1/responsaveis.py, 04_backend/app/api/v1/tokens.py, 04_backend/app/api/v1/auditoria.py, 04_backend/app/main.py, 04_backend/openapi/, 04_backend/tests/test_auditoria_completa.py, 00_docs/backlog-auto/mvp-t201.md
- **Doc:** 00_docs/backlog-auto/mvp-t201.md
- **Pronto:** Responsáveis, texto do laudo e tokens geram evento; o auditor lê a trilha por rota paginada; a exportação inclui documentos técnicos, auditoria e sugestões; testes novos passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. Siga o padrão de auditoria_service.py (evento no mesmo commit). (1) Registre criar/alterar de responsáveis, conteúdo do laudo e tokens (criar/revogar), sem gravar hash, token, senha nem CPF em claro. (2) Preencha `origem` quando a ação vier do MCP, se houver sinal confiável na requisição; senão registre a limitação no Doc. (3) GET /auditoria só para auditor, paginada, com filtro por entidade e id. (4) Inclua na exportação os arquivos de documentos_tecnicos, eventos_auditoria e sugestoes, e atualize o LEIAME gerado. Se o CHECK de ação não aceitar o que precisa, use as ações existentes. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t201.md e faça commit com `Refs T201`.
```

### T202 · Prontidão da API, logs com request id e volta de versão após migration
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro DevOps
- **Depende:** T201
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/app/main.py, 04_backend/app/core/, 04_backend/render-start.sh, 04_backend/.env.example, 04_backend/openapi/, 04_backend/tests/test_prontidao.py, 05_infra/smoke/, 00_docs/backlog-auto/golive-runbook.md, 00_docs/backlog-auto/mvp-t202.md
- **Doc:** 00_docs/backlog-auto/mvp-t202.md
- **Pronto:** `/health/ready` devolve 503 sem banco e informa a versão do commit; logs trazem request_id; a versão anterior sobe quando o banco está numa revisão mais nova; runbook atualizado; testes novos passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. (1) Mantenha /health sempre 200 (vida) e reaproveite a versão publicada que outra tarefa está pondo no /health (procure o doc mais recente sobre isso em 00_docs/backlog-auto/); crie /health/ready: 503 se o banco falhar, com tempo limite curto, e o commit publicado (`RENDER_GIT_COMMIT`, se existir), sem expor detalhe interno. (2) Inclua request_id em todas as linhas de log da requisição, sem dado pessoal. (3) Em app/core/migrations.py, se a revisão do banco for desconhecida do código (rollback de versão), registre aviso alto e suba sem migrar, em vez de derrubar a API; migration que falha continua impedindo a subida. Teste os dois casos. (4) Torne configurável no render-start.sh a confiança em cabeçalhos de proxy, com padrão que mantém o comportamento atual, e documente. (5) Tempo limite de conexão e leitura no cliente S3. (6) Corrija o runbook e o smoke. No Doc, liste o que precisa ser configurado no painel por uma pessoa. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t202.md e faça commit com `Refs T202`.
```

### T203 · CI: tornar bloqueante e completo o que já existe
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro DevOps
- **Depende:** T202
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** .github/workflows/, 04_backend/tests/test_foto_origem_enum.py, 04_backend/tests/test_workflows_gatilhos.py, 04_backend/requirements.txt, 04_backend/ruff.toml, 03_frontend/package.json, 03_frontend/package-lock.json, 00_docs/projeto/plano-gestao-configuracao.md, 00_docs/backlog-auto/mvp-t203.md
- **Doc:** 00_docs/backlog-auto/mvp-t203.md
- **Pronto:** No CI: ruff e ESLint bloqueiam; unitários do front e E2E do modo leitura rodam; `alembic check` e head única conferidos; cobertura medida; sync usa o SHA validado; verificação pós-deploy por /health/ready; cd-production só manual; testes de workflow passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. Leia os workflows e os testes que os conferem. (1) Tire o que torna o lint não bloqueante. (2) Rode `npm run test:unit` e playwright.modo-leitura.config.ts; use no CI e no Pages a mesma versão de Node do 03_frontend/Dockerfile. (3) Acrescente `alembic check` e checagem de head única; se houver diferença preexistente que exija migration, registre no Doc e não mascare. (4) pytest-cov com relatório no resumo do job, sem piso ainda; registre como travar. (5) sync-deploy-branches deve integrar o `head_sha` validado, não a ponta da main. (6) Passo pós-deploy que consulta /health/ready por até 20 min e falha se a versão não subir; não use credencial. Se a URL não estiver num arquivo do repositório ou variável, deixe o passo condicionado e registre. (7) cd-production: só workflow_dispatch. (8) test_foto_origem_enum deve usar a porta de POSTGRES_PORT. Não altere permissões nem segredos. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t203.md e faça commit com `Refs T203`.
```

### T204 · Visitas: corrigir equipe e medições e não perder texto não salvo
- **Status:** doing
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Frontend
- **Depende:** T196
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 03_frontend/app/inspecoes/visitas/, 03_frontend/lib/use-alteracoes-nao-salvas.ts, 03_frontend/components/ui/, 03_frontend/app/contratos/contrato-form.tsx, 03_frontend/components/relatorio/, 03_frontend/e2e/visitas-correcao.spec.ts, 00_docs/backlog-auto/mvp-t204.md
- **Doc:** 00_docs/backlog-auto/mvp-t204.md
- **Pronto:** Dá para editar e excluir mão de obra e medições; sair ou fechar com alteração não salva pede confirmação em visita, contrato e texto do laudo; E2E novo cobre isso.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. As rotas PUT/DELETE /visitas/{id}/mao-obra/{item} e /medicoes/{item} já existem e a tela não usa. (1) Edição e exclusão com confirmação no visita-card. (2) Hook único de alterações não salvas (beforeunload, navegação interna e fechar diálogo por Esc ou clique fora), usado nos formulários de visita, contrato e conteúdo do laudo. (3) Erros do contrato-form com id/aria-describedby e foco no primeiro erro; falha ao carregar listas deve aparecer, não virar lista vazia. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t204.md e faça commit com `Refs T204`.
```

### T205 · Ocorrência com GUT, falhas visíveis e filtro de contratos por período
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Frontend
- **Depende:** T199, T204
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 03_frontend/components/ocorrencia-form-dialog.tsx, 03_frontend/app/inspecoes/ocorrencias/, 03_frontend/app/contratos/page.tsx, 03_frontend/lib/types.ts, 03_frontend/e2e/ocorrencia-gut.spec.ts, 00_docs/backlog-auto/mvp-t205.md
- **Doc:** 00_docs/backlog-auto/mvp-t205.md
- **Pronto:** O formulário grava gravidade, urgência e tendência (opcionais); falha ao carregar sistemas aparece na tela; a lista de contratos filtra por período; E2E novo cobre isso.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. (1) Campos G, U e T de 1 a 5, opcionais, com o resultado calculado como em 04_backend/app/services/gut.py. (2) Em /inspecoes/ocorrencias, erro nas listas de apoio deve ser exibido e não marcar sistemas como não avaliados. (3) Se o usuário fechar com alteração não salva, use o hook criado na T204. (4) Filtros data_de e data_ate em /contratos (T199) e erro visível se a lista de edificações falhar. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t205.md e faça commit com `Refs T205`.
```

### T206 · Cache, atalhos, sessão e situação no portal
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Frontend
- **Depende:** T205
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 03_frontend/public/, 03_frontend/lib/sw-cache.ts, 03_frontend/lib/sw-cache.test.ts, 03_frontend/lib/use-usuario-atual.ts, 03_frontend/lib/api-client.ts, 03_frontend/app/page.tsx, 03_frontend/app/layout.tsx, 03_frontend/app/dashboard/page.tsx, 03_frontend/app/portal/, 03_frontend/app/(auth)/login/, 03_frontend/components/layout/, 03_frontend/e2e/sessao-cache.spec.ts, 00_docs/backlog-auto/mvp-t206.md
- **Doc:** 00_docs/backlog-auto/mvp-t206.md
- **Pronto:** Contrato recém-criado aparece na lista com o service worker ativo; nenhum link usa id=1; oscilação de rede em /auth/me não derruba a sessão; após o login volta à tela de origem; portal mostra a situação em português; testes passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. (1) Depois de gravação bem-sucedida, invalide as entradas afetadas do cache de dados do service worker; remova a regra morta do detalhe de contrato em sw.js e sw-cache.ts. (2) Troque os atalhos `?id=1` por destinos válidos. (3) use-usuario-atual: um provedor ou cache único; diferencie 401 de falha de rede e ofereça tentar de novo. (4) Após 401 e login, volte à rota interna de origem (só caminho relativo validado, sem redirecionamento aberto). (5) Guarda por perfil: cliente que abre tela da equipe vai ao portal. (6) Rótulo legível para `em_andamento` e afins. (7) Ícones PNG 192, 512 e apple-touch-icon gerados do SVG da marca existente. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t206.md e faça commit com `Refs T206`.
```

### T207 · E2E real de emissão, portal e celular
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro de QA
- **Depende:** T198, T206, T203, T208
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 03_frontend/e2e/, 03_frontend/playwright.config.ts, 04_backend/tests/test_emissao_real.py, .github/workflows/ci.yml, 00_docs/backlog-auto/mvp-t207.md
- **Doc:** 00_docs/backlog-auto/mvp-t207.md
- **Pronto:** Sem simulação: RFO e LTIP vão do cadastro ao download de PDF e DOCX, o cliente baixa no portal; os 5 tipos são emitidos pela API com gerador e storage de teste reais; visita, ocorrência e foto passam em tela de 5,5".
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. (1) Em 04_backend/tests/test_emissao_real.py, emita os 5 tipos pela API com renderizador real e S3 simulado por moto; confira PDF legível, páginas > 0, textos-chave, DOCX que abre e SHA-256 igual ao gravado. Pule só se o WeasyPrint não estiver instalado, nunca no CI. (2) E2E contra backend real para RFO e LTIP, com foto por não conformidade e com o 422 quando falta foto. (3) E2E do cliente baixando o relatório e sem ver o de outro contratante. (4) Projeto Playwright em 360x800 para visita, ocorrência e foto, sem rolagem horizontal. (5) Cubra /redefinir-senha, /mcp e as ações de /usuarios. Só dados fictícios. Corrija defeitos pequenos que os testes revelarem; os grandes, registre no Doc. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t207.md e faça commit com `Refs T207`.
```

### T208 · Trocar a identificação fixa do template do LTIP por dados do cadastro
- **Status:** done
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro Backend
- **Depende:** T197
- **Ambiente:** docker
- **Dificuldade:** alta
- **Toca:** 04_backend/templates/ltip/, 04_backend/app/services/report_generator/, 04_backend/tests/test_ltip_identificacao.py, 00_docs/backlog-auto/mvp-t208.md
- **Doc:** 00_docs/backlog-auto/mvp-t208.md
- **Pronto:** O LTIP (PDF e DOCX) usa nome, título e registro do responsável do contrato; nenhum dado pessoal fixo em templates/ltip; testes com responsável fictício provam isso; as medidas do layout não mudam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. templates/ltip/layout.json e ltip_template.html.j2 trazem a identificação de um responsável fixa no texto. Troque por variáveis do contexto (responsável fiscal do contrato), no PDF e no DOCX, mantendo posição, fonte e medidas (DEC-25). Dado obrigatório ausente segue a validação da emissão; opcional ausente some sem deixar rótulo vazio. Não copie os dados antigos para o Doc, testes ou mensagem de commit. Procure o mesmo problema nos outros templates e corrija se for equivalente. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t208.md e faça commit com `Refs T208`.
```

### T209 · Travar as versões das dependências do backend
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Engenheiro DevOps
- **Depende:** T203
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 04_backend/requirements.txt, 04_backend/requirements.lock, 04_backend/Dockerfile, 04_backend/Dockerfile.render, 04_backend/README.md, .github/workflows/ci.yml, .github/dependabot.yml, 04_backend/tests/test_dockerfiles_estatico.py, 00_docs/backlog-auto/mvp-t209.md
- **Doc:** 00_docs/backlog-auto/mvp-t209.md
- **Pronto:** CI e imagens instalam do mesmo arquivo travado, gerado para Linux e a versão de Python do Dockerfile, com hashes; o README explica como atualizar; os testes estáticos passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. requirements.txt usa faixas e a imagem de produção pode sair com versões não testadas. Gere requirements.lock com `uv pip compile` para linux e a versão de Python do 04_backend/Dockerfile (3.15 desde o #59), com hashes. A imagem final não tem pip (veja 00_docs/backlog-auto/python-3-15.md), e use-o no CI, em Dockerfile e em Dockerfile.render. Mantenha requirements.txt como fonte das faixas. Confira se o Dependabot continua útil e explique no README como regenerar. Não suba versão além do que as faixas atuais resolvem. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t209.md e faça commit com `Refs T209`.
```

### T210 · Atualizar os documentos que contradizem o código
- **Status:** todo
- **Origem:** engenharia-mvp.md
- **Papel:** Analista de Documentação
- **Depende:** T195, T196, T197, T198, T199, T200, T201, T202, T203, T204, T205, T206, T207, T208, T209, T211
- **Ambiente:** offline
- **Dificuldade:** alta
- **Toca:** 00_docs/, 04_backend/README.md, 03_frontend/README.md, 05_infra/README.md, 03_frontend/e2e/ltip.spec.ts, 00_docs/backlog-auto/mvp-t210.md
- **Doc:** 00_docs/backlog-auto/mvp-t210.md
- **Pronto:** arquitetura, dicionário de dados, configuração, escopo, READMEs e índice batem com o código; engenharia-mvp.md com a situação final das lacunas; nenhum dado pessoal ou do cliente acrescentado.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/engenharia-mvp.md. Confronte com o código e corrija: arquitetura.md (render.yaml inexistente, número de routers, tabelas e migrations, itens "planejados" já feitos, rotas /relatorios/gerar e /job, refresh token inexistente); dicionario-de-dados.md (todas as migrations, tabelas faltantes, GUT, origens de foto, SHA-256); configuracao.md; projeto/escopo.md; projeto/resumo-executivo.md; os três READMEs de pasta; comentário desatualizado em e2e/ltip.spec.ts. O armazenamento é o Cloudflare R2, não o MinIO (00_docs/armazenamento-r2.md): confira menções restantes nos documentos vigentes, sem reescrever registros datados. Atualize engenharia-mvp.md (seções 4, 5, 7 e 8) com o resultado real de cada tarefa, lendo os Docs em 00_docs/backlog-auto/. Repositório público: não descreva como explorar fragilidade aberta e não acrescente dado pessoal ou do cliente. Confira no código cada afirmação deste texto antes de mudar; se algo já estiver resolvido, registre e siga. O PC tem pouca memória e disco: rode só os testes dos arquivos tocados, um processo por vez, e não crie node_modules nem venv novos se puder reutilizar os existentes; se o banco ou o Docker não estiverem no ar, registre que não rodou, porque a suíte completa roda no CI. Dados só fictícios. Registre o resultado em 00_docs/backlog-auto/mvp-t210.md e faça commit com `Refs T210`.
```

### T211 · Tirar o MinIO do compose local e dos scripts
- **Status:** todo
- **Origem:** DEC-78
- **Papel:** Engenheiro DevOps
- **Depende:** T209
- **Ambiente:** offline
- **Dificuldade:** media
- **Toca:** 05_infra/, .github/workflows/ci.yml, 04_backend/app/core/config.py, 04_backend/.env.example, 04_backend/tests/test_config_s3_endpoint.py, 04_backend/tests/test_env_consistencia.py, 00_docs/guia-desenvolvimento.md, 00_docs/armazenamento-r2.md, 00_docs/backlog-auto/mvp-t211.md
- **Doc:** 00_docs/backlog-auto/mvp-t211.md
- **Pronto:** `docker-compose.yml` não usa imagens do MinIO e sobe com simulador de S3; o CI não precisa mais do override só para isso; as variáveis aceitam nomes neutros `S3_*` com os nomes `MINIO_*` ainda válidos; testes passam.
- **Prompt:**
```text
Siga a "Regra de pronto" do BACKLOG.md. Contexto: 00_docs/armazenamento-r2.md e DEC-78. A produção usa Cloudflare R2 e as imagens minio/minio e minio/mc não podem mais ser baixadas. (1) No docker-compose.yml, troque os serviços do MinIO pelo simulador que hoje está em docker-compose.ci.yml (imagem fixada) e simplifique ou remova o override, ajustando o ci.yml. Avise no Doc que os dados do volume antigo não são migrados; não apague volume nenhum. (2) docker-compose.prod.yml (VPS, legado): troque o MinIO por variáveis de um S3 externo. (3) Em config.py, aceite nomes neutros S3_* (AliasChoices), mantendo MINIO_* válidos com o mesmo efeito: o painel do Render usa os nomes antigos e não pode quebrar. Teste os dois nomes e a precedência. (4) Atualize backup-db.sh e os documentos do Toca. Não faça build de imagem Docker neste PC; `docker compose config` só se o Docker já estiver no ar. Registre o resultado em 00_docs/backlog-auto/mvp-t211.md e faça commit com `Refs T211`.
```
