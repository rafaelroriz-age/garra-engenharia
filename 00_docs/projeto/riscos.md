---
title: Registro de Riscos — Sistema de Automação de Relatórios Prediais
type: gestao
status: ativo
owner: Garra Engenharia
last_updated: 2026-11-26
---

# Registro de Riscos

> Legenda: **Probabilidade** (A=Alta, M=Média, B=Baixa) | **Impacto** (A=Alto, M=Médio, B=Baixo) | **Prioridade** = Prob × Impacto

---

## Riscos Técnicos

### R-01 — Fidelidade visual do PDF não atinge o padrão do cliente

| Campo | Valor |
|---|---|
| **Probabilidade** | M |
| **Impacto** | A |
| **Prioridade** | Alta |
| **Descrição** | O template HTML/CSS gerado pelo WeasyPrint pode ter diferenças sutis de tipografia, espaçamento ou paginação em relação ao documento Word original. |
| **Mitigação** | Criar protótipo do template HTML antes de implementar CRUD completo. Validar com o cliente em ciclos curtos (sprint 1 do frontend). |
| **Gatilho de escalada** | Diferença visual percebida pelo cliente em revisão formal do template. |
| **Responsável** | Engenheiro Backend + revisão do cliente |

---

### R-02 — Clipboard API não funciona em todos os contextos de uso

| Campo | Valor |
|---|---|
| **Probabilidade** | M |
| **Impacto** | M |
| **Prioridade** | Média |
| **Descrição** | `navigator.clipboard.read()` exige HTTPS e permissão explícita do browser. Em campo, o engenheiro pode estar em rede sem HTTPS configurado ou em browser que não suporta. |
| **Mitigação** | Implementar upload manual como fallback obrigatório (Opção B). Deploy sempre em HTTPS. Testar em Chrome Android (browser mais usado em campo). |
| **Gatilho de escalada** | Testes de usabilidade em campo mostrarem que o paste não funciona. |
| **Responsável** | Engenheiro Frontend |

---

### R-03 — Performance de geração de PDF com laudos de 200 páginas e 150+ fotos

| Campo | Valor |
|---|---|
| **Probabilidade** | M |
| **Impacto** | M |
| **Prioridade** | Média |
| **Descrição** | WeasyPrint pode ser lento para documentos grandes. O RNF-06 exige geração em menos de 60 segundos. |
| **Mitigação** | Processamento assíncrono via Celery ou FastAPI BackgroundTasks (ADR-06, ainda não implementado). Compressão de imagens (Pillow) antes de inserir no PDF/DOCX. |
| **Benchmark realizado (BL-22, 2026-08-05)** | Medição real com pipeline mínimo de fidelidade aproximada (ver [relatorio-benchmark-geracao-pdf-docx.md](relatorio-benchmark-geracao-pdf-docx.md)), 191 páginas / 570 fotos (pior caso ≥ RNF-06). Job único gerando PDF+DOCX (dual-pass, ADR-06 Seção 5): **sem otimização de imagem, 112,8s** (viola RNF-06, arquivos de 280 MB/138 MB); **otimizando a imagem a cada geração, 83,2s** (ainda viola RNF-06); **com as fotos já redimensionadas no upload (fix aplicado em BL-11, `MAX_LADO_ARMAZENADO_PX=2000`) + compressão adicional no embed do relatório, 44,2s** — dentro do limite, ~26% de margem. Risco rebaixado de "ação necessária" para **mitigado sob a condição de que BL-12/BL-13 reaproveitem o padrão de fotos já otimizadas no upload**, não a de recomprimir tudo a cada geração. |
| **Re-medição com pipelines finais (T17, 2026-11-04)** | Job PDF+DOCX em sequência, 1 execução por combinação: RFO 21,1 s (201 p., 150 fotos) e Vistoria Cautelar 34,2 s (200 p., 350 fotos) atendem RNF-06; Vistoria Residencial 56,7 s (200 p., 358 fotos) com 5 % de margem; **LTIP 63,2 s com só 137 p. (239 fotos) viola**. Gargalo: conversão do WeasyPrint (98–99,7 % do PDF); no LTIP, o container flex único de fichas (0,455 s/página, 3 a 5 vezes os demais). Medição incompleta (sem 3 execuções, sem cenário de 2000 px, sem LTIP de ~200 páginas) e sem leitura no MinIO nem upload. Ver [benchmark-pipelines-finais.md](../backlog-auto/benchmark-pipelines-finais.md) e DEC-40. **Gatilho de escalada atingido** para o LTIP. |
| **Otimização do LTIP (T20, 2026-11-04)** | Causa: o container `display: flex` único que atravessava as páginas tinha custo quadrático no WeasyPrint 70. Com linhas de fichas e fotos entregues por `url_fetcher`: 239 fotos 72,1 → **11,6 s** (129 p., 286 MB); 382 fotos (~200 p.) 154,5 → **19,3 s** (201 p., 411 MB). Mediana de 3 execuções, só PDF. **O LTIP passa a atender RNF-06 com folga**; o gatilho de escalada fica desarmado para ele. Falta o DOCX com foto (lacuna de BL-17) e a Vistoria Residencial (5 % de margem) seguem. Ver [ltip-desempenho.md](../backlog-auto/ltip-desempenho.md) e DEC-41 (proposta). |
| **Risco residual** | (1) Medição feita com pipeline aproximado, síncrono, sem Celery/Redis — a versão final (BL-12/BL-13, ADR-06) precisa ser re-medida quando implementada; (2) variação observada entre execuções locais (`tempo_registro_final_storage_e_db_s` variou de 1,7s a 9,2s) por contenção de I/O no ambiente de desenvolvimento — recomenda-se nova medição em ambiente de produção/staging dedicado antes do sign-off final de RNF-06. |
| **Gatilho de escalada** | Tempo de geração > 60s em teste de carga da implementação final (BL-12/BL-13) com laudo de 200 páginas. |
| **Responsável** | Engenheiro Backend |

---

### R-04 — Complexidade do modelo de dados para diferentes tipos de serviço

| Campo | Valor |
|---|---|
| **Probabilidade** | B |
| **Impacto** | A |
| **Prioridade** | Média |
| **Descrição** | RFO e LTIP têm estruturas diferentes (Visitas vs. Ocorrências). O modelo unificado pode se tornar complexo de manter, especialmente nas regras de validação por tipo. |
| **Mitigação** | Modelo ER definido em `arquitetura.md` separa claramente as entidades. Usar discriminated unions no Pydantic para schemas de tipo. Testes de validação por tipo de serviço. |
| **Gatilho de escalada** | Bugs de validação cruzando dados de RFO com LTIP. |
| **Responsável** | Arquiteto de Software + Engenheiro Backend |

---

### R-05 — Template do cliente não fornecido ou desatualizado

| Campo | Valor |
|---|---|
| **Probabilidade** | B |
| **Impacto** | B |
| **Prioridade** | Baixa |
| **Descrição** | O risco original assumia que a estratégia docxtpl exigia um `.docx` do cliente que nunca foi entregue. **Revisado em 2026-08-12 (DEC-25/ADR-13):** os originais existem em `01_output-context/` — `.xlsx`/`.xlsm` para RFO e RFIP, PDF final para LTIP e as duas vistorias — e passam a ser a base da derivação dos templates. O risco residual é apenas o cliente estar trabalhando com uma revisão mais recente do que a arquivada, gerando divergência de layout após a entrega. |
| **Mitigação** | Confirmar com o cliente que os arquivos arquivados são a versão vigente (HT-02/BL-19) antes do sign-off de fidelidade (HT-09). Manter o `layout.json` como camada intermediária versionada: uma revisão nova do original exige apenas reexecutar o script de extração, não reescrever os templates à mão. |
| **Gatilho de escalada** | Cliente informar que o modelo em uso difere do arquivado, ou reprovação de fidelidade em HT-09. |
| **Responsável** | Gestor de Projeto |

---

## Riscos de Negócio / Requisitos

### R-06 — Lacunas [A ESCLARECER] não resolvidas antes da implementação — **ENCERRADO (2026-09-17)**

| Campo | Valor |
|---|---|
| **Probabilidade** | — |
| **Impacto** | — |
| **Prioridade** | Encerrado |
| **Descrição** | O risco cobria o retrabalho decorrente de implementar sobre requisitos ambíguos. **Não se materializou:** as três lacunas de maior impacto arquitetural (offline #3, multiusuário #2 e assinatura digital #9) foram resolvidas com o cliente em 2026-09-10 (DEC-26/27/28) e as seis restantes (#1, #4, #5, #7, #8, #10) foram fechadas em 2026-09-17 por [DEC-29](decisoes.md#dec-29--fechamento-das-lacunas-remanescentes-blocos-2-e-3-encerramento-do-bloqueio-b-01), adotando em cada caso a posição de menor impacto sobre o que já estava entregue — nenhuma exigiu refazer código. O bloqueio **B-01 foi encerrado**. |
| **Mitigação** | Encerrada. Permanece aberta apenas a escolha do provedor de IA (lacuna #13), tratada em **R-10/B-04**, e o destino externo do backup (RNF-08), que é escolha operacional. Se o cliente revisar alguma das posições de DEC-29, o impacto é localizado: só #10 gerou campos novos (BL-15). |
| **Gatilho de escalada** | — |
| **Responsável** | — |

---

### R-07 — Requisito de offline completo descoberto tardiamente — **ENCERRADO (2026-09-10)**

| Campo | Valor |
|---|---|
| **Probabilidade** | — |
| **Impacto** | — |
| **Prioridade** | Encerrado |
| **Descrição** | O risco cobria a possibilidade de o cliente exigir registro sem internet, o que obrigaria a reescrever a camada de dados do frontend (Service Worker de escrita + IndexedDB + fila de sincronização). **Não se materializou:** o cliente confirmou em 2026-09-10 (lacuna #3) que há cobertura 4G/Wi-Fi em todas as edificações inspecionadas. |
| **Mitigação** | Encerrada. A posição online-first virou decisão definitiva da v1.0 (DEC-26/ADR-15, Seção 10.8 de `arquitetura.md`). Uma eventual necessidade futura entra como incremento arquitetural dedicado, com replanejamento de escopo e cronograma. |
| **Gatilho de escalada** | — |
| **Responsável** | — |

---

### R-08 — Escopo de tipos de documento cresce durante desenvolvimento

| Campo | Valor |
|---|---|
| **Probabilidade** | M |
| **Impacto** | M |
| **Prioridade** | Média |
| **Descrição** | O cliente pode solicitar novos tipos de relatório (ex.: Relatório de Patologias, Orçamento Técnico) não previstos no escopo inicial. |
| **Mitigação** | Congelar escopo da v1.0 formalmente. Novos tipos entram como v1.1 com estimativa separada. |
| **Responsável** | Gestor de Projeto |

---

## Riscos de Infraestrutura / Deploy

### R-09 — Preferência de hospedagem não definida

| Campo | Valor |
|---|---|
| **Probabilidade** | B |
| **Impacto** | M |
| **Prioridade** | Baixa |
| **Descrição** | [A ESCLARECER] O cliente ainda não definiu se quer o sistema local (notebook) ou em nuvem. Docker Compose é suficiente para local; nuvem requer Railway/Render ou VPS. |
| **Mitigação** | Resolver na reunião de kickoff. O Docker Compose produzido funciona em ambos os cenários sem mudança de código. |
| **Responsável** | Gestor de Projeto + Engenheiro de Software |

---

### R-10 — Envio de dados a provedor externo de IA para geração de legendas técnicas (RF-15)

| Campo | Valor |
|---|---|
| **Atualização (T134, T135, 2026-11-25)** | O expurgo semanal existe no agente local, mas está **desligado** (`IA_EXPURGO_AGENDADO=false`) e nunca rodou contra um banco: o risco de retenção segue aberto até a política ser aprovada e a chave ligada (DEC-68 proposta, [ia-expurgo-agendado.md](../backlog-auto/ia-expurgo-agendado.md)). Limite de taxa e saída do LLM agora têm teste de regressão na rota ([seguranca-legenda-ia-xfail-final.md](../backlog-auto/seguranca-legenda-ia-xfail-final.md)); orçamento global e contador entre workers seguem pendentes (DEC-42). |
| **Probabilidade** | M |
| **Impacto** | M |
| **Prioridade** | Média |
| **Descrição** | A geração assistida de legendas (RF-15, DEC-21) envia fotos/descrições de imóveis de clientes a um provedor de IA (LLM) externo. Isso levanta questões de privacidade/LGPD (retenção e uso dos dados pelo provedor), custo recorrente por chamada e risco de a legenda sugerida conter erro factual ("alucinação") caso seja aceita sem revisão criteriosa. |
| **Mitigação** | RN-16/RN-17 exigem que toda legenda gerada por IA seja sempre uma minuta revisável, nunca incluída automaticamente no relatório; escolher provedor com política de retenção/privacidade adequada e, se possível, sem uso dos dados para treinamento (lacuna #13); prompt-sistema já instrui a IA a não inventar dados e a sinalizar incerteza (`necessita_revisao_profissional`). |
| **Gatilho de escalada** | Provedor de LLM não oferecer garantias contratuais de privacidade, ou custo por chamada inviabilizar o uso em volume (150+ fotos por laudo). |
| **Responsável** | Gestor de Projeto + Engenheiro Backend |

---

## Resumo de Prioridades

| Risco | Prioridade | Status |
|---|---|---|
| R-06 — Lacunas não resolvidas | — | **Encerrado (2026-09-17)** — todas as lacunas de requisito fechadas (DEC-26/27/28 e DEC-29) |
| R-07 — Offline descoberto tarde | — | **Encerrado (2026-09-10)** — cliente confirmou cobertura 4G/Wi-Fi (DEC-26) |
| R-01 — Fidelidade visual PDF | Alta | Mitigado (protótipo antecipado) |
| R-02 — Clipboard API | Média | Mitigado (fallback upload manual) |
| R-03 — Performance PDF | Alta | **Reduzido (2026-11-04, T20)** — o LTIP caiu para 11,6 s (239 fotos) e 19,3 s (~200 páginas); a Vistoria Residencial, re-medida pela T76 (2026-11-12) após a T28 (`url_fetcher`), gera 200 páginas/358 fotos em 24,2 s (margem de 59,7 %; PDF+DOCX 30,8 s, ~30 % com I/O ilustrativo); nenhum tipo medido fica a menos de 20 % no pipeline (resta o logo SVG do cabeçalho, DEC-54 proposta), o DOCX do LTIP sem foto e a medição em host dedicado. Histórico: **reaberto** pela re-medição T17 com os pipelines finais: LTIP viola RNF-06 (63,2 s com 137 páginas) e a Vistoria Residencial passa por 5 %; RFO e Cautelar atendem. Ver [benchmark-pipelines-finais.md](../backlog-auto/benchmark-pipelines-finais.md) e DEC-40 |
| R-04 — Complexidade modelo | Média | Mitigado (modelo ER definido) |
| R-05 — Original do cliente desatualizado | Baixa | Mitigado (templates e marca derivados dos originais arquivados — DEC-25/DEC-30); resta confirmar versão vigente (HT-02) |
| R-08 — Escopo crescente | Média | Mitigado (congelamento v1.0) |
| R-09 — Hospedagem indefinida | Baixa | Mitigado (Docker Compose agnóstico) |
| R-10 — Dados enviados a IA externa (RF-15) (T94, 2026-11-18: script de expurgo de `resposta` expirada disponível, ainda não agendado) | Média | Ação necessária (escolher provedor — lacuna #13, B-04; T29 (2026-11-05) soma como bloqueio de produção: sem limite de taxa/custo e sem limite da saída do LLM, DEC-42). Em 2026-11-04 (T23) o contrato `LegendaIAClient` e o Fake isolam o provedor, mas nenhum cliente real existe **Atualização (T63/T65, 2026-11-11, DEC-49 proposta):** cliente DeepSeek implementado, só texto e contexto minimizado (regex para CPF, CNPJ, e-mail e telefone, sem nome de pessoa); política de retenção do provedor ainda indefinida e nenhuma chamada real feita **Atualização (T68, 2026-11-12, DEC-52 proposta):** custo agora medido por `chamadas_ia` e `GET /ia/uso`, e o cache local evita regeração; preços reais pendentes (IA-07) e a coluna `resposta` sem política de retenção **Atualização (T134, 2026-11-25):** expurgo agendável no agente local, desligado por padrão (DEC-68 proposta). |
| R-11 — Ambiente de desenvolvimento não reproduzível (pytest × pytest-asyncio, ruff, Docker, Python 3.12) | Média → Baixa | Parcialmente mitigado (T02 e T04); restam o ruff na CI e a suíte de integração (DEC-31) **Atualização (T141, 2026-11-25):** venv do host ainda fora do `requirements.txt`; `localhost` no Windows custa 2,2 s por conexão (0,17 s em `127.0.0.1`). |
| R-12 — Vulnerabilidades de dependências do frontend (Next.js 14.2.35 crítico em produção) | Alta | Ação necessária (DEC-32 proposta; T03) |
| R-13 — Lacunas de validação no CRUD de Ocorrências (enums, existência, `PUT`) | Média | Em mitigação: correção aplicada na T08, testes ainda não executados (DEC-34 proposta) |
| R-14 — PDF dos templates e pipelines nunca renderizado de verdade; suíte completa sem PostgreSQL | Média | Ação necessária (rodar no container de `05_infra/`) T45 (2026-11-10): `test_rfo_contexto.py` também não rodou (sem PostgreSQL e sem Pango no Windows); T46 (2026-11-10): os 9 testes de integração de `test_relatorios_rfo_api.py` também não rodaram e a coleta da suíte completa cai em `test_rfo_contexto.py` (import de WeasyPrint no topo); T47–T51 (2026-11-11): testes de banco/endpoint de T48, T49 e T50 também não rodaram **Atualização (T64, 2026-11-12):** primeira suíte completa no container: 697 passed, 15 failed, 14 errors, 3 skipped, 5 xfailed; PDFs reais dos 5 tipos gerados, **conferência visual (HT-09) ainda pendente** **Atualização (T137, T141, 2026-11-25):** os 78 arquivos rodaram em fatias (não como um único `pytest`); sobram `test_gabarito.py` sensível a resíduo e `test_rfo_contexto.py` sem Pango no host; HT-09 segue pendente. (T142/T143, 2026-11-25: falhas conhecidas de teste corrigidas; suíte inteira ainda não rodada sobre o código integrado) |
| R-15 — Lacunas de regra e segurança em Visitas e Fotos | Média | **Reduzido (2026-11-04, T19/T21)** — correções aplicadas e testadas; abertos: L15 (vínculo usuário↔contrato), `UNIQUE(storage_key)`, URL pré-assinada, limite de corpo, suíte completa numa só execução (T22: 34 falhas anteriores, 14 delas testes de banco que falham por `asyncio.run` derrubar o event loop em 7 arquivos; proposta: helper único em `tests/conftest.py`); DEC-38/DEC-39 ainda propostas. T25 (2026-11-05) confirmou a falha de `asyncio.run` em `test_fotos.py` e `test_rbac_auxiliar.py` (22 falhas ao rodar junto dos testes `async`, que passam isolados) e que a suíte completa estoura a memória neste Windows **Atualização (T64, 2026-11-12):** na suíte única do container, 6 dos 29 itens com falha passam isolados (efeito R-15) e 23 persistem em testes antigos (ver R-21) |
| R-21 — RAG da legenda IA: texto de outros clientes e ganho não medido | Média | Aberto (T69, 2026-11-12): decidir LGPD/escopo na IA-07 e medir com o harness (T66/T67) antes de ligar com dados reais; padrão `false` desde a T118, validado no banco pela T131 |
| R-22 — Service Worker (T77) sem teste em navegador e sem `basePath` do GitHub Pages | Média | Aberto (T77, 2026-11-13; T96 em 2026-11-18 limpou o cache entre abas por evento `storage`, também sem teste em navegador real; **T101 em 2026-11-18** exercitou o SW em Chromium com build de produção e API mockada, 2 cenários passam, mas ainda sem backend real nem `basePath`): `sw-register.tsx` registra `/sw.js` sem `withBasePath` e o SW não foi exercitado em navegador real; ajustar registro/escopo ao adotar DEC-55 e validar manualmente (ou via Playwright, T78) |
| R-23 — Lote de backlog-auto com status divergente do entregue (T84/T86 `doing` sem Doc; T87/T88 fora do `BACKLOG.md`) — **T87–T89 e T84 resolvidos em 2026-11-18 (DEC-58 registrada)**; resta T86; T78 resolvido pela T101 em 2026-11-18 | Média | Aberto (2026-11-17): o status do backlog não bate com os artefatos; DEC-57 depende de T84–T86 para aposentar o Render (`render.yaml`, seção Render do `05_infra/README.md`). Mitigação: integrar `2cdea2f` (T86), cadastrar T87/T88 e a DEC-58 antes de executar. Responsável: Engenheiro DevOps. |
| R-24 — Backup do Neon (T89) nunca exercitado contra o Neon real; dumps com dados pessoais na pasta do OneDrive | Média | Aberto (2026-11-18): rodar `garra-local.ps1 backup` e um teste de restauração em banco descartável antes de desligar o `garra-db` no Render (HT do dono); avaliar cifrar/mover `05_infra/local/backups/`. Responsável: Engenheiro DevOps. |
| R-25 — Limite de corpo de `1m` no nginx (T102) derruba o upload de documentos de edificação em produção VPS | Média | **Mitigado (2026-11-24, T106)** — `location ~ ^/api/v1/edificacoes/[^/]+/documentos$` com `client_max_body_size 30m` em `nginx.conf`; `nginx -t` OK (Docker, `nginx:1.27-alpine`); sem teste de tráfego real ([nginx-limite-corpo-documentos.md](../backlog-auto/nginx-limite-corpo-documentos.md)). Fecha de vez quando a stack VPS for confirmada como não usada em produção (DEC-57). Histórico — Aberto (2026-11-18): `05_infra/nginx/nginx.conf` passou o padrão a `1m` e liberou `40m` só para `/api/v1/fotos/upload(-clipboard)?`; `POST` de documento de edificação (até 25 MiB, `edificacoes.py:35`) recebe 413. `nginx -t` também não rodou (sem Docker). Mitigação: `location` própria (~30m) para a rota de documentos ou subir o padrão, e rodar `nginx -t`. Só vale se a stack VPS (`docker-compose.prod.yml`) for usada; a produção oficial é o PC (DEC-57), sem nginx. Responsável: Engenheiro DevOps. |

### R-11 — Ambiente de desenvolvimento não reproduzível

| Campo | Valor |
|---|---|
| **Origem** | Diagnóstico T01 (2026-11-04), em [00_docs/backlog-auto/diagnostico.md](../backlog-auto/diagnostico.md) |
| **Descrição** | `requirements.txt` aceita `pytest>=9.1.1,<10` com `pytest-asyncio>=0.23,<1.0`; a combinação resolvida (pytest 9.2.0 + pytest-asyncio 0.23.3) falha na coleta (`INTERNALERROR`, 0 testes executados — causa provável, não isolada). `ruff check .` acusa 214 achados (B008 87, F821 38, I001 36…), sem configuração de ruff encontrada; a CI instala o ruff sem fixar versão. Python 3.14 do sistema não instala as dependências (Pillow); exige 3.12. Docker ausente na máquina diagnosticada, então PostgreSQL/MinIO e a suíte de integração não rodam. |
| **Atualização (T136, 2026-11-25)** | O venv do host está fora do `requirements.txt` (Python 3.14.6, pytest 8.4.2, pytest-asyncio 0.26.0). Os resultados locais não valem necessariamente para a imagem nem para o CI. Proposta: recriar com Python 3.12 ([suite-completa-backend.md](../backlog-auto/suite-completa-backend.md)). |
| **Atualização (T151, 2026-11-26)** | O venv do host segue fora do `requirements.txt` (Python 3.14.6, pytest 8.4.2, pytest-asyncio 0.26.0), com pytest mais antigo que o da imagem de dev ([T151](../backlog-auto/suite-completa-pos-lote-n.md)). |
| **Atualização (T161, 2026-11-26)** | Sem mudança: o venv do host segue com Python 3.14.6, pytest 8.4.2 e pytest-asyncio 0.26.0, fora do `requirements.txt` ([T161](../backlog-auto/suite-completa-pre-envio.md)). |
| **Probabilidade / Impacto** | Média / Média — a CI (`ci.yml`) pode divergir do que roda localmente |
| **Mitigação** | **Feito:** T02 alinhou `pytest-asyncio>=1.4.1,<1.5` (coleta: 0 para 139 testes); T04 versionou `04_backend/ruff.toml` e zerou os 214 achados (os F821 eram falsos positivos). **Pendente:** remover `continue-on-error` do ruff e fixar a versão no `ci.yml` (arquivo `.yml`, tarefa de código); instalar Docker e rodar a suíte de integração (as 2 falhas e 85 erros das duas tarefas vinham de banco sem schema, não de código); usar venv Python 3.12. Ver DEC-31. |

### R-12 — Vulnerabilidades de dependências do frontend

| Campo | Valor |
|---|---|
| **Origem** | Tarefa T03 (2026-11-04), em [00_docs/backlog-auto/npm-audit.md](../backlog-auto/npm-audit.md) |
| **Descrição** | `npm audit` em `03_frontend`: 30 pacotes vulneráveis (2 críticos, 11 altos, 17 moderados); 13 em produção. O crítico relevante é `next` 14.2.35 (RCE em Image Optimization, DoS em Server Components, SSRF, cache poisoning), exposto no container `node:20-alpine`; a correção está só em 15.5.x/16.x (major, possível React 19). `fabric` 6.9.1 (XSS em exportação SVG) e a cadeia `canvas`/`tar` têm exposição baixa/média. Se `/_next/image` fica acessível: não determinado sem teste. |
| **Probabilidade / Impacto** | Média / Alta |
| **Atualização (T07, 2026-11-04)** | Item 1 da DEC-32 aplicado: achados 30 → 26 (produção 13 → 10), mas Next 14.2.35 crítico, fabric e `brace-expansion` 1.1.16 permanecem. Risco continua aberto. |
| **Atualização (T114, 2026-11-25)** | Upgrade para Next 15.5.29 e Fabric 7 feito na `main` local, ainda não publicado (R-29). |
| **Mitigação** | DEC-32 (proposta): `npm audit fix` sem `--force` nos 5 pacotes sem major; upgrade do Next antes do próximo deploy; fabric 7 com teste do editor (RF-14); nunca `--force`. |

### R-13 — Lacunas de validação no CRUD de Ocorrências

| Campo | Valor |
|---|---|
| **Origem** | Tarefa T06 (2026-11-04), em [revisao-regras-ocorrencias.md](revisao-regras-ocorrencias.md) |
| **Descrição** | O backend aceita situação e classificação fora do enum (RN-05), não verifica a existência de sistema, subsistema e inspeção (erro 500 em vez de 404/422), aceita subsistema de outro sistema e deixa o `PUT` mover a ocorrência para outra inspeção ou apagar o `seq_numero`. Os testes que cobrem as lacunas ainda não rodaram por falta de PostgreSQL. |
| **Probabilidade / Impacto** | Média / Média — dados inconsistentes e relatórios (LTIP) agrupados de forma errada |
| **Mitigação** | DEC-34 (proposta). **Feito (T08, 2026-11-04):** correções L1–L7 no service, repositório e endpoint. **Pendente:** rodar `test_ocorrencias_regras.py` e a suíte de Ocorrências com PostgreSQL no ar (nenhum teste foi executado na T08); só então fechar o risco. |

### R-14 — PDF nunca renderizado de verdade; suíte completa não executada nos lotes recentes

| Campo | Valor |
|---|---|
| **Origem** | Lote T05–T13 (2026-11-04), em [vistoria-cautelar-pipeline.md](../backlog-auto/vistoria-cautelar-pipeline.md), [vistoria-residencial-pipeline.md](../backlog-auto/vistoria-residencial-pipeline.md) e [rfip-templates.md](../backlog-auto/rfip-templates.md) |
| **Descrição** | Os templates e pipelines de LTIP, Vistoria Cautelar, Vistoria Residencial e RFIP foram testados só em HTML (Jinja2) e DOCX. O teste de PDF é pulado porque o WeasyPrint não roda no Windows (sem Pango/GTK) e não há Docker nem PostgreSQL (`localhost:5433`) nas máquinas dos jobs. Por isso a conferência visual (HT-09) não aconteceu e a suíte completa não foi validada: T12 relatou 6 falhas e 104 erros e T13 6 falhas e 91 erros, todos em testes que dependem de banco (e de um `greenlet` funcional no venv local); nenhum foi diagnosticado um a um. Pontos específicos do RFIP: logo reduzida para caber na margem e escala de impressão não aplicada às fontes (2,6% de diferença). |
| **Atualização (T136, 2026-11-25)** | Suíte em fatias parou em 60 de 78 arquivos por falta de memória; a passada em container não começou. HT-09 continua pendente ([suite-completa-backend.md](../backlog-auto/suite-completa-backend.md)). |
| **Atualização (T142, T143, T145; 2026-11-25)** | T142 corrigiu `test_gabarito.py` (7 passed, mesmo com resíduo de sistemas no banco) e o erro de coleta de `test_rfo_contexto.py` (5 passed, 2 skipped sem WeasyPrint no host); `test_cors_render.py` passou (2). T143 eliminou o `RuntimeWarning` de corrotina em `test_golive_boot.py` e `test_seguranca.py` e pôs `127.0.0.1` no `.env.example`. A suíte **não** rodou inteira sobre o código integrado: a da T145 (base sem a T142) parou em 58 de 80 arquivos (692 passed, 2 failed, 8 skipped); `test_edificacoes.py::test_listar_edificacoes_paginado` falhou sem causa investigada, e a outra falha é a do gabarito ([T145](../backlog-auto/foto-aprovacao-trava-linha.md)). HT-09 continua pendente. |
| **Atualização (T147, T148; 2026-11-25)** | O import do WeasyPrint no RFO passou para dentro de `gerar_pdf`; `test_rfo_contexto.py` passou 7 de 7 no host, sem skips, e `test_vistoria_cautelar_contexto.py` 13 de 13 ([T147](../backlog-auto/rfo-weasyprint-fixture-cautelar.md)). Nenhum teste automatizado no host chama a geração de PDF do RFO. Na T148 o `alembic upgrade head` no banco de teste caiu com `ConnectionDoesNotExistError` (causa não determinada), os testes com banco das áreas tocadas não rodaram e os de PDF foram pulados ([T148](../backlog-auto/docx-fotos-reduzidas.md)). Suíte completa na T151. |
| **Atualização (T151, 2026-11-26)** | Os 83 arquivos de teste rodaram no host e os 10 de WeasyPrint em container (131 passed), o que encerra a parte «suíte não executada», com 12 falhas no host (R-19). Não houve conferência visual: HT-09 segue pendente ([T151](../backlog-auto/suite-completa-pos-lote-n.md)). |
| **Probabilidade / Impacto** | Alta / Média — defeitos de layout só apareceriam na entrega ao cliente |
| **Atualização T17 (2026-11-04)** | O benchmark de T17 renderizou PDFs reais dos 4 pipelines em container Docker (WeasyPrint), o que mostra que a conversão roda e fornece tempos, mas **não houve conferência visual** contra os originais nem `pytest` completo; o risco continua aberto para fidelidade. |
| **Mitigação** | Subir `05_infra/docker-compose.yml`, rodar o `pytest` completo e os testes de PDF no container e fazer a conferência visual lado a lado com os originais (HT-09). Só então fechar o risco. |

### R-15 — Lacunas de regra e segurança em Visitas e Fotos; testes de lacuna não executados

| Campo | Valor |
|---|---|
| **Origem** | Lote T14–T17 (2026-11-04), em [revisao-regras-visitas.md](../backlog-auto/revisao-regras-visitas.md) e [revisao-regras-fotos.md](../backlog-auto/revisao-regras-fotos.md) |
| **Descrição** | A revisão de BL-10 achou 18 lacunas (RN-01/RN-02: sem unicidade de `seq_numero` nem de visita por dia, data futura, tipo de inspeção, quantidades) e a de BL-11 achou 9, entre elas uma de segurança: o vínculo de foto aceita `storage_key` do cliente, permitindo apontar para objeto de outro contrato e apagá-lo (A01), e a foto de celular em pé sai deitada no relatório (sem `exif_transpose`). Os testes de lacuna (`test_visitas_lacunas.py`, `test_fotos_lacunas.py`) afirmam o comportamento correto, foram só coletados e **nunca executados**: a coluna "falha hoje" dos Docs é análise estática. |
| **Probabilidade / Impacto** | Alta / Média (Alta para a falha de segurança de fotos) |
| **Mitigação** | Subir `05_infra/docker-compose.yml`, aplicar `alembic upgrade head`, rodar os dois arquivos e confirmar quais falham; corrigir conforme DEC-38 e DEC-39 (a falha de `storage_key` primeiro). Confirmar com o dono as interpretações de RN-01/RF-03 (data futura, só RFO) antes de corrigir. |
| **Atualização (T19/T21, 2026-11-04)** | T19 corrigiu 8 das 9 lacunas de fotos, inclusive a de segurança: `storage_key` só no padrão `fotos/<uuid>.<ext>`, existente no bucket e ainda não vinculada (422/409), mais `exif_transpose` e `DELETE /fotos/upload`; testes `test_fotos*`/`test_rbac_auxiliar`: 44 passed, 1 skipped. T21 corrigiu as 18 lacunas de Visitas exceto L15 (`xfail`), com migration `e5a1c3f7b9d2` (aborta se houver data duplicada, renumera `seq_numero` duplicado). **Resta:** `UNIQUE(storage_key)` (hoje só na aplicação, com janela de corrida), vínculo usuário↔contrato (DEC-27, qualquer membro da equipe ainda edita foto/visita de qualquer contrato), URL pré-assinada, limite de corpo no proxy, teste do teto de 50 Mpx, aplicar a migration em produção e rodar a suíte completa (36 falhas/18 erros reportados pela T19 vêm de event loop e dependências ausentes, sem relação com fotos, mas sem linha de base). Docs: [fotos-correcoes.md](../backlog-auto/fotos-correcoes.md), [visitas-correcoes.md](../backlog-auto/visitas-correcoes.md). |
| **Atualização (T26, 2026-11-05)** | O frontend (`foto-upload.tsx`, `OrigemFoto` em `lib/types.ts`) vincula upload manual com `origem: "upload"`, mas o backend aceita só `upload_manual`, `lightshot` e `clipboard` (DEC-39 C). Pela leitura do código, o vínculo de upload por arquivo recebe 422; não testado contra a API. Corrigir no frontend e cobrir com o spec de stack real |
| **Atualização (T27/T29, 2026-11-05)** | T27 corrigiu o frontend para `upload_manual` e constatou que o backend **não valida** `origem` (sem 422; a leitura da T26 estava errada; DEC-43). T29 confirmou L15 como IDOR entre contratos (SEG-IA-07): qualquer membro da equipe lê, edita, aprova e remove fotos de qualquer contrato, e agora também dispara IA paga. 9 achados novos de segurança em legenda IA (DEC-42), nenhum corrigido; 9 testes da T29 não rodaram sem MinIO |
| **Atualização (T30, 2026-11-05)** | O storage foi confirmado compatível com artefatos de IA e ganhou `exists`/`list_keys`/`listar_orfaos` (só leitura). Uploads sem vínculo ainda se acumulam: não há job de limpeza (política proposta em DEC-44). Testes de integração com MinIO não foram executados. |
| **Atualização (T31/T32, 2026-11-06)** | `origem` do vínculo agora é enum fechado no backend (422), mas registros antigos fora do enum continuam sem normalização nem CHECK (DEC-43). O relatório de órfãos em dry-run existe (`app.scripts.relatorio_orfaos`, idade > 24 h), porém ninguém o agenda nem o executou contra o storage real; nada é apagado e uploads sem vínculo ainda se acumulam (DEC-44). Testes de endpoint do T31 pularam sem PostgreSQL |
| **Atualização (T33–T35, 2026-11-06)** | Legenda IA: o `auxiliar` não aprova mais (403) e editar/regerar legenda aprovada invalida a aprovação (T33/T34); `gerar` tem limite de taxa e a saída do LLM é truncada e saneada (T35). **Riscos que ficam:** (1) o limite é por usuário e em memória por processo, então com vários workers o teto efetivo é multiplicado e não há orçamento global de custo; (2) os testes com banco real e MinIO desses pontos não rodaram; (3) SEG-IA-06 e L15/SEG-IA-07 seguem abertos; (4) o campo «Legenda da foto» no card é uma segunda porta de edição sem o aviso de invalidação. |
| **Atualização (T37/T38, 2026-11-07)** | Cautelar e Residencial não imprimem mais sugestão de IA (T37). **Riscos que ficam:** (1) LTIP e RFIP ainda sem a regra (T36 bloqueada); (2) nenhum pipeline avisa ao gerar relatório com fotos IA em rascunho; (3) o caminho PDF dos testes novos não rodou (sem WeasyPrint/GTK no Windows); (4) a anotação cria foto nova e a invalidação da aprovação só reage a mudança de `legenda`, não de imagem; (5) CORS do bucket para `toDataURL` não verificado em MinIO real. |
| **Gatilho de escalada** | Qualquer uso de BL-10/BL-11 com dados reais antes de aplicar a migration e conferir os dados duplicados de produção. |
| **Responsável** | Engenheiro Backend |

### R-17 — Alembic com duas heads (T49 × T36) — **mitigado, migration ainda não aplicada**

| Campo | Valor |
|---|---|
| **Origem** | Lote T47–T51 (2026-11-11), em [relatorio-unicidade.md](../backlog-auto/relatorio-unicidade.md); confirmado com `alembic heads` na `main` mesclada |
| **Descrição** | `e5a1f0c2b7d4` (UNIQUE de `relatorios`, T49) e `f7c2a9d4e6b1` (legendas IA, T36, via `e5a1c3f7b9d2`) partem da mesma base `d3b7c9e4f1a2`. `alembic upgrade head` falha com múltiplas heads. A migration da T49 também nunca rodou upgrade/downgrade/upgrade e aborta se houver duplicatas em `relatorios` |
| **Probabilidade / Impacto** | Alta / Alta (deploy e CI com banco bloqueados) |
| **Mitigação** | Criar migration de merge (`alembic merge`) ou religar `down_revision` da T49 a `f7c2a9d4e6b1`; depois testar upgrade/downgrade/upgrade num banco limpo e conferir duplicatas antes de aplicar em produção |
| **Gatilho de escalada** | Qualquer `alembic upgrade head` em ambiente compartilhado ou deploy. |
| **Atualização (2026-11-11)** | A migration de merge `e5a1c7d9b3f4` (T55) unificou as duas; com a `a9c3e5f7b1d2` (T57) a head é única (`alembic upgrade`/`downgrade`/`check` limpos num banco descartável). Falta aplicar em dev: o banco de `05_infra` segue em `f7c2a9d4e6b1` e a UNIQUE de `relatorios` não existe nele. |
| **Responsável** | Engenheiro Backend |

### R-16 — Deploy por VPS e rotina de backup com falhas conhecidas

| Campo | Valor |
|---|---|
| **Origem** | Lote T39–T42 (2026-11-07), em [legenda-ia-env-deploy.md](../backlog-auto/legenda-ia-env-deploy.md), [backup-verificacao.md](../backlog-auto/backup-verificacao.md) e [ci-lint-bloqueante.md](../backlog-auto/ci-lint-bloqueante.md) |
| **Descrição** | (1) `05_infra/docker-compose.prod.yml` linha 89 (`image:` do backend, `${IMAGE_TAG:?… ex.: …}`) não é YAML válido; o compose de produção por VPS não sobe até corrigir (o Render não é afetado). (2) O script de restore segue para o `pg_restore --clean` mesmo se o dump `pre-restore` falhar (DEC-45). (3) O lint do backend não bloqueia o CI (`continue-on-error: true`); os erros foram zerados em 2026-11-10 pela T43, falta a aprovação da DEC-46 para torná-lo bloqueante. (4) `docker compose config` e `shellcheck` não rodaram por falta de Docker/ferramenta; as 8 variáveis `LEGENDA_IA_*` talvez precisem ser definidas à mão no serviço real do Render. |
| **Atualização (T117, 2026-11-24)** | Item (1) resolvido: `image:` entre aspas, `docker compose config -q` exit 0 (sem puxar imagem nem subir containers). Item (4) parcial: `config` rodou; `shellcheck` e as variáveis no Render seguem pendentes. Item (3) segue: `ci.yml` mantém `continue-on-error: true` no ruff. Item (2) não foi tratado. Risco aberto. |
| **Probabilidade / Impacto** | Média / Alta (restore sem rede de segurança); Média / Média (demais) |
| **Mitigação** | Pôr a `image:` entre aspas e validar com `docker compose config`; aprovar DEC-45 antes de qualquer uso real do restore; tarefa de limpeza do ruff e DEC-46; conferir as variáveis no Dashboard do Render. |
| **Gatilho de escalada** | Primeiro restore em produção, ou primeiro deploy por VPS, sem as correções acima. |
| **Responsável** | Engenheiro DevOps |

### R-20 — Lacunas do frontend de relatório: responsável sem edição e assinatura órfã

| Campo | Valor |
|---|---|
| **Origem** | T62, em [v1-frontend-relatorio.md](../backlog-auto/v1-frontend-relatorio.md) |
| **Descrição** | (1) Não há `PUT/PATCH /responsaveis/{id}`: a tela só cadastra, então título, qualificações e assinatura não podem ser acrescentados a um responsável existente. (2) A imagem da assinatura sobe por `POST /fotos/upload`, fica sob o prefixo `fotos/` e não é uma `Foto`: o relatório de órfãos (DEC-44) a lista como órfã, e o backend não valida `assinatura_storage_key`. (3) O frontend envia o conteúdo completo (PUT substitui), o que congela os textos padrão no primeiro salvamento. (4) `window.open` após `await` pode ser bloqueado no iOS/Safari. (5) O teste `(e)` de `portal.spec.ts` espera o comportamento anterior à T54. |
| **Atualização (T119, T120, T122; 2026-11-25)** | Item (1) resolvido: rota pela T95 e tela pela T120. Item (2) mitigado no código pela T119 (órfãos e validação; testes com banco não rodados, DEC-64). Item (5): `portal.spec.ts` passou inteiro na T122. Abertos: (3) e (4). A edição não remove assinatura, só substitui. A exclusão real de órfãos segue sem aprovação (DEC-44). |
| **Atualização (T131, 2026-11-25)** | Item (2) validado no PostgreSQL (storage falso, sem MinIO real). Corrigido: `POST`/`PUT /responsaveis` dava 500 sem storage mesmo sem assinatura. |
| **Probabilidade / Impacto** | Média / Baixa |
| **Mitigação** | Criar a rota de edição de responsável (auditor); rota própria de assinatura com prefixo `assinaturas/` ou incluí-la no conjunto de chaves vinculadas do script de órfãos; testar o download no celular e, se preciso, trocar por `window.location.assign`; reescrever o teste `(e)`. |
| **Gatilho de escalada** | Limpeza de órfãos real (sem dry-run) ou o cliente pedir assinatura em responsável já cadastrado |
| **Responsável** | Engenheiro Backend + Engenheiro Frontend |

### R-21 — Testes antigos falhando na suíte completa e migration que falha no banco de desenvolvimento

| Campo | Valor |
|---|---|
| **Origem** | T64, em [v1-amostras-ht09.md](../backlog-auto/v1-amostras-ht09.md); reconfirmado pela T75 ([e2e-visitas-ocorrencias-fotos.md](../backlog-auto/e2e-visitas-ocorrencias-fotos.md): `alembic upgrade head` aborta no grupo duplicado `BENCH-01`; o E2E rodou em banco descartável) |
| **Descrição** | 23 itens persistem isolados, todos em testes ou comportamento já existentes: `test_ocorrencias_prioridade.py` (5; `headers=auth["Authorization"]` não serve ao `httpx` 0.28), `test_ocorrencias_regras.py` (13 erros; o fixture cria 2 inspeções para o mesmo contrato, mas `inspecoes.contrato_id` é UNIQUE), `test_seguranca_legenda_ia.py` (4; causa só analisada em um), `test_relatorio_unicidade.py` (1 erro de teardown, `MissingGreenlet`). Há 2 skips desatualizados. Além disso a migration `e5a1f0c2b7d4` falha no banco `garra_engenharia` (2 linhas `BENCH-01` duplicadas em `relatorios`, inspeção `22db6dc2-...`), que está em `f7c2a9d4e6b1`. |
| **Atualização (T127, 2026-11-25)** | O golden set agora existe, mas o ganho do RAG segue sem medição: falta a rodada `live` com chave. |
| **Atualização (T132, 2026-11-25)** | `test_relatorio_unicidade.py` sai da lista: o erro de teardown não se reproduz e o skip foi removido (4 passed). Ficou o banco temporário `garra_t132_tmp`, a remover por pessoa. Os demais itens, inclusive a migration no dev (`BENCH-01`), não foram reavaliados. |
| **Probabilidade / Impacto** | Alta / Média (a suíte não pode ser porta de qualidade enquanto falhar, e o dev não sobe de revisão) |
| **Mitigação** | Corrigir os fixtures e os testes citados; analisar os 3 testes de `seguranca_legenda_ia` restantes; remover ou renumerar as 2 linhas `BENCH-01` com aval do dono e rodar `alembic upgrade head` no dev; remover os bancos temporários `garra_bl34_tmp2`, `garra_tmp_v105` e `garra_demo_v1` quando não forem mais necessários. |
| **Gatilho de escalada** | Primeiro deploy ou primeira exigência de CI com a suíte completa |
| **Responsável** | Engenheiro Backend |

### R-18 — T66 e T67 marcadas `done` com entrega parcial; golden set inexistente

| Campo | Valor |
|---|---|
| **Origem** | Fechamento do lote T57–T67 (2026-11-11). As integrações de T66 e T67 trouxeram só os commits `wip(backend)` |
| **Descrição** | T66: prompt compacto em 37,3% do original (alvo ≤ 35%) e seed sem teste nem Doc. T67: só o harness `avaliar_legenda_ia.py` (597 linhas), sem extrator, sem `golden_legenda.jsonl`, sem teste nem Doc. T68 (telemetria e cache) foi entregue (2026-11-12) sem depender delas na prática; T69 ainda depende. Sem golden set não há como medir se prompt compacto, RAG ou troca de modelo melhora ou piora a legenda |
| **Atualização (T124, T127; 2026-11-25)** | A entrega parcial foi sanada: testes do seed, extrator, golden set de 80 casos, testes do harness e Docs. **Aberto só o risco residual:** o prompt compacto (38,1%, DEC-66 proposta) não foi comparado com o original e pede `legenda_tecnica` enquanto o adapter pede `legenda_sugerida`; não ativar antes da rodada `live` (IA-07). O golden set vem de um único laudo. |
| **Atualização (T128, 2026-11-25)** | A divergência de chaves foi resolvida: o adapter pede `legenda_tecnica` (DEC-67 proposta). Segue aberto: nenhuma comparação com chamada real, e o cache local pode servir respostas da instrução antiga até o TTL. |
| **Probabilidade / Impacto** | Alta / Média (o prompt compacto pode ir ao seed sem avaliação, com risco de regressão na qualidade técnica da legenda) |
| **Mitigação** | Reabrir T66 e T67 (o BACKLOG é do integrador) e concluir: testes do seed, ruff, Doc, extrator, golden set ≥ 60 casos anonimizados e teste do replay. Não ativar o prompt compacto em produção antes disso |
| **Gatilho de escalada** | Qualquer execução do seed em ambiente compartilhado, ou o início de T68/T69 sobre T66/T67 |
| **Responsável** | Engenheiro Backend |

### R-19 — Testes de legenda IA e emissão sem execução completa no ambiente Windows

| Campo | Valor |
|---|---|
| **Origem** | Lote T57–T67, em [ia-contexto-legenda.md](../backlog-auto/ia-contexto-legenda.md), [v1-legenda-ia-deepseek.md](../backlog-auto/v1-legenda-ia-deepseek.md) e [v1-emissao-generica.md](../backlog-auto/v1-emissao-generica.md) |
| **Descrição** | No Python do Windows, `passlib`×`bcrypt` quebra as fixtures de usuário (`password cannot be longer than 72 bytes`), então de 32 a 38 testes de endpoint de legenda IA (`endpoints`, `aprovacao`, parte de `seguranca`, `fotos`) deram erro de *setup* em T63 e T65 e não rodaram. WeasyPrint sem `libpango` impede coletar `test_rfo_contexto.py`. T57, T58 e T60 rodaram em container descartável da imagem `05_infra-backend`; a tag é compartilhada entre worktrees e a imagem não traz `pytest-asyncio` compatível. Na `main`, a T58 viu 12 falhas e 19 erros pré-existentes na suíte completa. Sem chave, a DeepSeek nunca foi chamada de verdade |
| **Atualização (T151, 2026-11-26)** | Suíte completa executada em fatias sobre o código de `5148b12`: host 993 passed, **12 failed**, 13 skipped, 1 xfailed; container (só WeasyPrint) 131 passed; `ruff` limpo. Falhas: 11 em `test_legenda_ia_limites.py` e `test_legenda_ia_retry_after.py` (fixture não substitui `get_by_id_para_atualizacao`, introduzida na T149) e 1 em `test_edificacoes.py` (dados antigos no banco); nenhuma apontou defeito de produto. Correções propostas, não aplicadas. Não foi testada como um único processo `pytest`. O risco segue **aberto**: o gatilho (suíte verde) não foi atendido e o `pytest --maxfail=1` do CI deve falhar nas 11 (inferência; CI não executado) ([T151](../backlog-auto/suite-completa-pos-lote-n.md)). |
| **Atualização (T152–T154, 2026-11-26)** | Corrigidas as três causas apontadas pela T151: fixture `rota` (54 e 2 passed), paginação de edificações (7 passed, duas vezes) e resíduo de `responsaveis` (14 passed) ([T152](../backlog-auto/legenda-ia-fixture-rota.md), [T153](../backlog-auto/edificacoes-paginacao-teste.md), [T154](../backlog-auto/assinatura-teste-residuo.md)). A suíte da T152 (um processo por arquivo, base sem as correções de T153 e T154) deu **999 passed, 6 failed**: 1 de edificações (tratada na T153), 1 em `test_snapshot.py::test_coleta_contem_rotas_esperadas` (causa provável: dados acumulados no banco; **sem correção nem tarefa**) e 4 em `test_legenda_ia_deepseek.py` (instáveis: o arquivo passou isolado, 45). Não há rodada completa sobre o código integrado. Risco **aberto**. |
| **Atualização (T159, T160, 2026-11-26)** | Tratadas as duas causas que restavam da rodada da T152, só em testes: a edificação semeada pelo teste do snapshot passa a ordenar na primeira página (11 passed, duas vezes, com 152 edificações) e os testes do cliente DeepSeek ignoram ambiente e `.env` (46 passed) ([T159](../backlog-auto/snapshot-coleta-banco.md), [T160](../backlog-auto/legenda-ia-deepseek-instavel.md)). Não foi explicada a falha do snapshot vista com ~51 edificações; duas execuções simultâneas no mesmo banco continuam sem proteção. Risco **aberto** até a suíte completa sobre o código integrado (T161). |
| **Atualização (T161, 2026-11-26)** | Rodada sobre o código integrado (`688f0fc`) **incompleta**: 45 de 83 arquivos no host, 543 passed, 1 failed, 6 skipped; os 38 restantes (inclui `test_snapshot.py`) e o container de WeasyPrint não rodaram; `ruff` limpo. A falha é o teste de desempenho de `test_ltip_docx_fotos.py` (9714 s contra o limite de 30 s), atribuída por suspeita à memória crítica do PC e não repetida. `test_legenda_ia_deepseek.py` (46), `test_legenda_ia_limites.py` (54), `test_legenda_ia_retry_after.py` (2) e `test_edificacoes.py` (7) passaram. O `timeout` do MSYS não encerrou o `pytest` no Windows (um arquivo levou 2h42). Risco **aberto** ([T161](../backlog-auto/suite-completa-pre-envio.md)). |
| **Atualização (T164, 2026-11-26)** | Há um runner por arquivo com limite de tempo que encerra a árvore de processos no Windows (`python -m app.scripts.rodar_suite`, [T164](../backlog-auto/runner-suite.md)). A suíte completa **não foi rodada**; segue na T166. Residual: se o próprio runner for morto à força, o `pytest` em andamento pode continuar. |
| **Atualização (T166, 2026-11-26)** | Rodada sobre `84c8e10` **de novo incompleta**: 49 de 86 arquivos no host, 575 passed, 0 failed, 8 skipped, 1 xfailed; `ruff` limpo ([T166](../backlog-auto/suite-completa-conclusao-lote-q.md)). Somadas a T161 e a T166, os 83 arquivos antigos rodaram no host ao menos uma vez e só o teste de desempenho de `test_ltip_docx_fotos.py` falhou (na T161); a soma não vale como rodada única, porque o código mudou entre as duas. `test_origem_front_unica.py`, `test_rodar_suite.py`, o container de WeasyPrint e a repetição do teste de 239 fotos não rodaram. O PC (16 GB) chegou a 120 MB disponíveis com aplicativos do usuário abertos. Segue aberto. |
| **Atualização (T167, 2026-11-26)** | O runner passou a esperar a memória voltar (`--esperar-memoria-s`) e a retomar de um relatório do mesmo commit (`--retomar`) ([T167](../backlog-auto/runner-suite-retomada.md), DEC-74 proposta). Teste do runner 26 passed; a espera com memória realmente baixa e a suíte completa **não** foram exercitadas; segue na T169 e na T170. |
| **Atualização (T169, 2026-11-26)** | Rodada única sobre `014a3a0` **incompleta**: 62 de 87 arquivos no host, 705 passed, 0 failed, 8 skipped (WeasyPrint/GTK ausente no Windows), 25 não rodados; `ruff` limpo ([T169](../backlog-auto/suite-completa-host-lote-r.md)). Não somar com a T166: o código mudou entre as duas. 239 fotos em 12,16 s dentro da suíte (limite 30 s). Pendentes a repetição isolada com 1500 MB e o container de WeasyPrint (T170). Segue aberto. |
| **Atualização (T170, 2026-11-26)** | Os 10 arquivos de WeasyPrint passaram em container sobre `ac0b7a0` (131 passed, 0 skipped), incluídos os 7 testes que o host pulava na T166 ([T170](../backlog-auto/suite-weasyprint-container.md)). Imagem de desenvolvimento não reconstruída; a do Render não foi testada. Nenhum teste chama o PDF real do RFO (`rfo_pipeline.gerar_pdf`), conforme busca da tarefa. A rodada completa no host segue pendente. Segue aberto. |
| **Atualização (T174, 2026-12-02)** | Primeiro teste do PDF real do RFO ([T174](../backlog-auto/rfo-pdf-real-container.md)): em container 3 passed e 1 xfailed; no host 4 skipped. Sem conferência visual (HT-09). O xfail virou o R-36. |
| **Probabilidade / Impacto** | Alta / Média |
| **Mitigação** | Rodar a suíte completa em container com `bcrypt<4.1` e `pytest-asyncio` (`docker compose build backend`; uma tag por worktree); reexecutar os testes de endpoint de legenda IA; um teste manual com chave real antes de ligar `deepseek` fora de desenvolvimento. `ruff check .` ainda acusa 10 erros em `e5a1f0c2b7d4_*`, `test_fotos_storage_key_unico.py`, `test_portal_versoes_relatorio.py` e `test_relatorio_unicidade.py` (DEC-46 pede zero antes do CI bloquear) |
| **Gatilho de escalada** | Deploy de legenda IA ou de emissão em produção sem a suíte completa verde |
| **Responsável** | Engenheiro DevOps |

### R-21 — RAG da legenda IA envia texto de outros clientes e não teve ganho medido

| Campo | Valor |
|---|---|
| **Origem** | T69 (2026-11-12), em [ia-rag-fts.md](../backlog-auto/ia-rag-fts.md); agrava R-10 |
| **Descrição** | Os few-shots usam legendas aprovadas de qualquer cliente e as referências vêm de laudos históricos; a anonimização é por regex (0 nome real encontrado em 1.056 trechos após 4 rodadas, sem garantia). Esse texto segue junto com a chamada de outro cliente ao provedor fora do Brasil (LGPD). O ganho de acurácia não foi medido: o golden set da T67 não existe (R-18) e não havia chave DeepSeek. A base de dev precisa de `alembic upgrade head` e da ingestão manual. |
| **Atualização (T118, 2026-11-25)** | O padrão passou a `false` em código, exemplos e compose (DEC-63 proposta), só na `main` local e sem validação contra o banco. Variável já definida no ambiente prevalece. A decisão de LGPD segue aberta. |
| **Atualização (T131, 2026-11-25)** | O padrão desligado foi validado contra o PostgreSQL (sem a variável, o serviço não consulta o RAG). A decisão de LGPD e a conferência do painel do Render seguem abertas. |
| **Probabilidade / Impacto** | Média / Alta |
| **Mitigação** | Decidir na IA-07 (DEC-53 e LGPD) entre manter a anonimização ou restringir a busca ao mesmo contrato/cliente; revisar `--dry-run --amostras` antes de ingerir em produção; concluir T66/T67 e rodar o harness live com `--rag 3` contra o baseline; manter `LEGENDA_IA_RAG_ATIVO=false` em ambientes com dados reais até lá. |
| **Gatilho de escalada** | Ligar o RAG em produção sem decisão de LGPD, ou achar nome de cliente em trecho ou few-shot |
| **Responsável** | Engenheiro Backend / Arquiteto |

### R-26 — Suíte completa do backend não está verde no go-live

| Campo | Valor |
|---|---|
| **Origem** | T110 e T108 (2026-11-24), em [golive-backend.md](../backlog-auto/golive-backend.md) |
| **Descrição** | Última rodada completa em banco limpo: 865 passed, 24 failed, 7 skipped, 4 xfailed. Houve correções depois e a suíte não foi rodada inteira de novo (falta de memória); esperam-se cerca de 19 falhas (16 de ordem/event loop, 2 do volume do container, 1 de versão do zlib). O CI usa `--maxfail=1` e pode parar na primeira. `garra_engenharia_test` está poluído. |
| **Atualização (T113, 2026-11-24)** | Causas do CI vermelho corrigidas na `main` local (migrations e MinIO no job, `NullPool`, vetor de snapshot, foto truncada). Reprodução do CI em Linux: 897 passed, 3 skipped, 4 xfailed, 0 falhas; substitui os números acima. Segue aberto: nada rodou no GitHub Actions, e `docker-build-scan` (Trivy) e `e2e` não foram verificados. |
| **Atualização (fechamento, 2026-11-25)** | **Gatilho atingido:** a `main` foi enviada e o CI de `4855e52` falhou no job de backend, passo «Subir MinIO e criar o bucket»; os testes não chegaram a rodar no Actions; E2E e Trivy foram pulados. MinIO é ação humana (`00_docs/backlog-auto/habilitar-minio.md`). T114 em andamento. |
| **Atualização (T114, 2026-11-25)** | `docker-build-scan` reproduzido (0 achados após as correções); `e2e` só em parte (7 ok, 1 falha corrigida sem rerodar). `pytest` com Pillow 13 em banco compartilhado: 881 passed, 10 failed, 3 errors, falhas atribuídas ao ambiente; a rodada em banco limpo foi morta por falta de memória. Nada do T114 está na origem: em 2026-11-25 `origin/main` segue em `4855e52` e `origin/main_back` em `e2fe2e5`. Com o passo do MinIO falhando no job de backend, `docker-build-scan` e `e2e` continuam sem rodar no GitHub Actions. |
| **Atualização (T121, 2026-11-25)** | `pytest` dentro da imagem do `Dockerfile.render`: 889 passed, 6 failed, 3 errors, 3 skipped, 4 xfailed; na repetição 4 persistem, também na imagem da T114: 2 atribuídos a dados acumulados no banco compartilhado (`16 == 15`), `test_erro_do_provedor_nao_vaza_detalhe_nem_grava_sugestao` e `test_gerar_escreve_apenas_campos_de_sugestao` (causa não determinada). A branch saiu antes da integração de T118 e T119, cujos testes com banco não foram validados. |
| **Atualização (T124, T126, T127; 2026-11-25)** | As 2 falhas de legenda IA têm causa reproduzida: a chave do cache local se repetia entre execuções no banco compartilhado. A correção está só na fixture e **não foi validada por `pytest`**; manter aberto. Nenhuma suíte completa terminou: a coleta falha sem `libpango` neste PC, a rodada parcial da T124 (cerca de 15%) mostrou várias falhas não investigadas, e as demais foram interrompidas por memória. Proposta: rodar a suíte em banco descartável. |
| **Atualização (T130, T131, 2026-11-25)** | As 2 falhas de legenda IA estão resolvidas (T130) e os arquivos de T118/T119 passaram no banco (T131). **Continua aberto:** nenhuma suíte completa terminou (a coleta da T131 achou 971 testes e 1 erro, `libpango` ausente em `test_rfo_contexto.py`) e não há CI verde no GitHub. |
| **Atualização (T135, T136, 2026-11-25)** | **Continua aberto.** 60 de 78 arquivos: 718 passed, 1 failed (`test_fotos_storage_key_unico.py`, causa provável de teste, não confirmada), 1 erro de coleta (`test_rfo_contexto.py`, WeasyPrint no Windows), 9 skipped. Dos 18 que faltaram, `test_seguranca_legenda_ia.py` passou na T135 (16 passed, 1 xfailed). [suite-completa-backend.md](../backlog-auto/suite-completa-backend.md) |
| **Atualização (T152, 2026-11-26)** | Suíte em fatias: 999 passed, 6 failed (detalhe no R-19); ainda não está verde e não há CI verde no GitHub ([T152](../backlog-auto/legenda-ia-fixture-rota.md)). |
| **Atualização (T159, T160, 2026-11-26)** | Corrigidos os testes das 5 falhas restantes (snapshot e DeepSeek); só os arquivos afetados foram rodados. Faltam a rodada completa (T161) e CI verde no GitHub. |
| **Atualização (T161, 2026-11-26)** | **Continua aberto.** Só 45 de 83 arquivos rodaram (543 passed, 1 failed, 6 skipped). Com cerca de 300 MB de memória física livre, o PC não sustentou a suíte; a próxima rodada depende de liberar memória, de outra máquina ou do CI ([T161](../backlog-auto/suite-completa-pre-envio.md)). |
| **Probabilidade / Impacto** | Alta / Média |
| **Mitigação** | Corrigir o event loop entre módulos (engine por loop ou `NullPool` nos testes), comparar o texto decifrado no vetor de `test_snapshot`, recriar o banco de teste e acompanhar o CI na T113. |
| **Gatilho de escalada** | CI vermelho após o envio da `main` |
| **Responsável** | Engenheiro Backend |
| **Atualização (T166, 2026-11-26)** | A suíte **continua sem rodada completa verde** sobre o código integrado: 49 de 86 arquivos, sem falhas, interrompida por falta de memória no PC ([T166](../backlog-auto/suite-completa-conclusao-lote-q.md)). Concluir com os aplicativos pesados fechados, em outra máquina ou no CI. |
| **Atualização (T168, 2026-11-26)** | Ainda sem rodada completa. Em `test_portal_cliente.py`, 5 passed e **2 failed** nos testes de download (403 do MinIO no `HeadBucket`); a relação com o ambiente é inferência, não comparada com o código anterior ([T168](../backlog-auto/paginacao-desempate.md)). Conferir na T169. |
| **Atualização (T169, 2026-11-26)** | **Continua aberto.** Terceira medição neste PC interrompida por memória (T161, T166 e esta): 62 de 87 arquivos, sem falhas, 330 MB disponíveis na última espera ([T169](../backlog-auto/suite-completa-host-lote-r.md)). `test_portal_cliente.py` deu 7 passed (o 403 da T168 não se repetiu; causa não investigada). Próxima rodada no CI ou em terminal fora do Claude Code (DEC-76, proposta). |
| **Atualização (T170, 2026-11-26)** | WeasyPrint em container verde (131 passed) sobre `ac0b7a0` ([T170](../backlog-auto/suite-weasyprint-container.md)); só esses 10 arquivos rodaram, então a suíte completa **continua sem rodada verde**. |

### R-27 — Go-live não validado no ambiente real e checklist de env incompleto

| Campo | Valor |
|---|---|
| **Origem** | T110, T111, T112 (2026-11-24) |
| **Descrição** | Permissão do Render Disk testada só com volume Docker; `smoke.sh` validado só com `bash -n`; login e rotas sob o basePath conferidos só no build estático. `05_infra/.env.render.example` não lista `SEED_ON_STARTUP`/`ADMIN_SENHA`, trata o seed como comando manual e traz `LEGENDA_IA_RAG_ATIVO=true` (também o padrão do código), contra a mitigação do R-21. |
| **Atualização (T115, 2026-11-24)** | `.env.render.example` agora lista `SEED_ON_STARTUP`, `ADMIN_SENHA` e `ADMIN_EMAIL`. Segue aberto: o exemplo ainda traz `LEGENDA_IA_RAG_ATIVO=true`; nada validado no Render real. |
| **Atualização (T118, 2026-11-25)** | `.env.render.example` e o padrão do código agora são `false`. Segue aberto: conferir o painel do Render, onde um `true` já definido prevalece; nada validado no Render real. |
| **Probabilidade / Impacto** | Média / Alta |
| **Mitigação** | No Render, definir `LEGENDA_IA_RAG_ATIVO=false` até a decisão de LGPD; seguir a §5 de `golive-backend.md` para as variáveis; corrigir o `.env.render.example` em tarefa própria; conferir `GET /health` com `storage: ok` e rodar o smoke-test após o deploy. |
| **Gatilho de escalada** | `storage: unavailable`, smoke-test com falha ou dados reais com RAG ligado |
| **Responsável** | Engenheiro DevOps |

### R-28 — Push na `main` publica o backend sem esperar o CI

| Campo | Valor |
|---|---|
| **Origem** | T113 (2026-11-24), em [golive-envio.md](../backlog-auto/golive-envio.md) |
| **Descrição** | `sync-deploy-branches.yml` dispara em todo push na `main` e propaga para `main_back`, observada pelo Render, sem depender do `ci.yml`. Código com CI vermelho pode ser publicado. Além disso, o backlog-auto marca a T113 como `done` sem nada ter sido enviado (mesmo padrão do R-23). |
| **Atualização (2026-11-25)** | Parte do sync **mitigada** (`3893dad`, DEC-61): com CI vermelho o sync foi pulado. Resta: `workflow_dispatch` não confere o CI; o `deploy-pages.yml` publicou o front de `4855e52` apesar do CI vermelho, enquanto `main_back` está em `e2fe2e5`, então o front público pode estar à frente do backend (a versão em execução no Render não foi conferida). |
| **Atualização (T156, 2026-11-26)** | Parte do Pages **mitigada** na `main` local (DEC-72 proposta); só o YAML foi validado, o gatilho não foi exercitado. Restam: `workflow_dispatch` não confere o CI; o front não espera o merge em `main_back` nem o build no Render; pela leitura do `ci.yml`, `skip-backend` na mensagem do commit tende a deixar o run verde só com o front; Re-run de CI antigo republica commit antigo; um terceiro run no grupo `concurrency` pode cancelar a publicação na fila ([T156](../backlog-auto/pages-condicionado-ci.md)). Os três últimos não foram verificados em execução. |
| **Probabilidade / Impacto** | Média / Alta |
| **Mitigação** | Disparar o sync só após CI verde (`workflow_run`, DEC-61 proposta). Até lá, conferir o CI e o `GET /health` logo após o envio. Não tratar a T113 como concluída até `origin/main_back` conter a `main`. |
| **Gatilho de escalada** | CI vermelho num commit já presente em `main_back` |
| **Responsável** | Engenheiro DevOps |

### R-29 — Upgrade do frontend e imagens validado só em parte

| Campo | Valor |
|---|---|
| **Origem** | T114 (2026-11-25), em [golive-ci-e2e-trivy.md](../backlog-auto/golive-ci-e2e-trivy.md) |
| **Descrição** | Next 14 → 15.5.29 e Fabric 6 → 7 passaram em lint, build, 23 unitários e 7 E2E. Não rodaram: `legenda-ia*`, `ltip`, `portal`, `portal-perfil`, `relatorio`, `rfo`, `visitas-ocorrencias`. `fotos-upload` falhou e a correção do editor (RF-14) não foi verificada por E2E. `Dockerfile.render`, usado em produção, não é escaneado pelo CI, não recebeu o `apt-get upgrade` e não foi construído com o Pillow 13. O `deploy-pages.yml` não espera o CI (R-28). |
| **Atualização (T121, T122; 2026-11-25)** | **Mitigado localmente:** o `Dockerfile.render` recebeu o `apt-get upgrade`, foi construído com Pillow 13, escaneado (0 achados) e incluído no CI; todos os specs E2E e os 3 configs dedicados passaram, e o editor tem spec de reabertura. A maior parte da suíte rodou contra o export estático, não `next dev` como no CI. Aberto: nada rodou no GitHub Actions (MinIO) e o `deploy-pages.yml` não espera o CI (R-28). |
| **Atualização (T123, T125; 2026-11-25)** | Os E2E de Service Worker e offline entraram no job `e2e`, sem registro de execução (T125 sem Doc; só o parse do YAML conferido no fechamento). O E2E offline não reaproveita mais servidor alheio (DEC-65), com validação parcial. Se um dos passos novos falhar no runner, o CI fica vermelho. Segue sem execução no GitHub Actions. |
| **Atualização (T129, 2026-11-25)** | O E2E de Service Worker passou localmente com `CI=1` (1/1). O offline não foi concluído (memória); `lint` e `build` não rodaram. Nada rodou no GitHub Actions. |
| **Atualização (T133, 2026-11-25)** | E2E offline **segue sem passar**: run morto por memória e porta 3121 ocupada por outra sessão; `lint` e `build` não rodaram. Com o runner morto, o servidor do E2E fica órfão ([e2e-offline-validacao-final.md](../backlog-auto/e2e-offline-validacao-final.md)). |
| **Atualização (T138, T140, 2026-11-25)** | E2E offline passou uma vez (2/2), sem a 2ª execução seguida; `lint` e `build` verdes. O runner não encerrava por falta do `System32` no `PATH` (R-31). Segue sem execução no GitHub Actions. |
| **Atualização (T144, T146; 2026-11-25)** | O E2E offline passou duas vezes seguidas localmente (2/2, exit 0, sem órfãos), com `lint` e `build` verdes ([T146](../backlog-auto/e2e-offline-duas-execucoes.md)). 22 E2E de legenda passaram contra o export estático com API mockada (T144). Nada rodou no GitHub Actions. |
| **Probabilidade / Impacto** | Média / Alta |
| **Mitigação** | Rodar a suíte E2E completa antes de enviar a `main`; testar o editor de fotos abrindo duas vezes seguidas; construir e escanear `Dockerfile.render` em tarefa própria. |
| **Gatilho de escalada** | Falha no job `e2e`, erro ao salvar marcação em foto ou build do Render quebrado |
| **Responsável** | Engenheiro Frontend + DevOps |

### R-30 — Legenda aprovada ainda pode ser perdida por caminhos indiretos

| Campo | Valor |
|---|---|
| **Origem** | T139, T140 (2026-11-25) |
| **Descrição** | O `auxiliar` edita a legenda e depois remove a foto; excluir a ocorrência desvincula a foto aprovada (leitura de código, não executado); não há trava de linha entre aprovar e remover. O painel de IA aberto não acompanha a edição feita no card, e o auditor pode gravar o texto antigo por cima (leitura de código). |
| **Atualização (T144, T145; 2026-11-25)** | **Mitigado em parte.** O painel de IA agora acompanha a edição feita no card (reproduzido com `6 failed` antes da correção) e aprovar e remover usam trava de linha (4 testes de concorrência). Abertos: (a) e (b) o `auxiliar` editar e depois remover, e excluir a ocorrência; (c) duas corridas em `gerar_legenda_ia` (leitura de código, não executadas): aprovação durante a geração pode deixar foto `aprovada` com sugestão que ninguém aprovou, e remoção durante a geração tende a dar 500; (d) outra aba ou usuário ainda aprova com dado desatualizado; (e) o painel reaberto inicia pela sugestão da IA, protegido só pelo aviso na confirmação ([T144](../backlog-auto/legenda-painel-sincronia.md), [T145](../backlog-auto/foto-aprovacao-trava-linha.md)). |
| **Atualização (T149, 2026-11-25)** | O item (c) foi reproduzido (`5 failed, 1 passed`) e corrigido: aprovação durante a geração volta a `rascunho` e remoção durante a geração responde 404, com a chamada registrada ([T149](../backlog-auto/legenda-ia-corridas-geracao.md)). Seguem abertos (a), (b) e (d), este na T150. Por leitura de código: a aprovação feita durante a geração é desfeita sem aviso ao auditor, que recebe sucesso; no modo imagem, a remoção antes do download tende a responder 422 em vez de 404. |
| **Atualização (T150, 2026-11-26)** | Item (d) **tratado em parte**: a aprovação com `versao_lida` sobre versão antiga responde 409 (DEC-71 proposta; 11 testes, incluindo concorrência real). Seguem (a), (b) e (e), a edição comum e os clientes sem `versao_lida`. A parte do painel não passou por `lint`, `build` nem E2E ([T150](../backlog-auto/legenda-ia-aprovacao-concorrente.md)). |
| **Atualização (T155, 2026-11-26)** | O painel da T150 passou `lint`, `build` e 18 E2E com API mockada ([T155](../backlog-auto/legenda-conflito-frontend-validacao.md)); sem teste contra o backend real. Seguem (a), (b) e (e), a edição comum e os clientes sem `versao_lida`. |
| **Probabilidade / Impacto** | Média / Média |
| **Mitigação** | Dono decidir sobre DEC-69 e DEC-71; avaliar aviso ao auditor quando a geração desfaz a aprovação. |
| **Gatilho de escalada** | Foto aprovada sumindo ou legenda revertida |
| **Responsável** | Dono do produto + Engenheiro Backend |

### R-31 — `PATH` sem `System32` deixa processos órfãos nas execuções automáticas

| Campo | Valor |
|---|---|
| **Origem** | T138 (2026-11-25), em [e2e-offline-conclusao.md](../backlog-auto/e2e-offline-conclusao.md) |
| **Descrição** | O Playwright não acha `taskkill` e não encerra o `webServer`: runner parado, porta presa e memória consumida. A T138 listou processos de outras sessões nas portas 3120–3122 e 3131. |
| **Atualização (T146, 2026-11-25)** | Confirmado: com `System32` acrescentado ao `PATH` da sessão, o runner encerra sozinho e não deixa órfão (duas execuções). O `Path` da máquina continua sem `System32`. Processos de outras sessões seguiam nas portas 3001, 3120, 3121, 3122 e 3131 ([T146](../backlog-auto/e2e-offline-duas-execucoes.md) §6). |
| **Probabilidade / Impacto** | Alta / Média |
| **Mitigação** | Em execução automática, acrescentar `System32` ao `PATH` da sessão (`03_frontend/e2e/README.md`). Ação humana: corrigir o `Path` da máquina e encerrar os órfãos. |
| **Gatilho de escalada** | E2E que não termina ou porta ocupada |
| **Responsável** | Dono da máquina |

### R-32 — `main` local e `origin/main` divergentes

| Campo | Valor |
|---|---|
| **Origem** | Fechamento do lote T137–T141 (2026-11-25), pelas referências locais, sem `fetch` |
| **Descrição** | A `main` local tinha 112 commits que a `origin/main` não tem, e a `origin/main` tinha 2 que a local não tem (`0e60a3d`, `55c2c88`). Um merge de teste das duas duplicou a constante `ORIGEM_FRONT_PRODUCAO` em `04_backend/app/core/config.py` sem acusar conflito; na branch de fechamento ficou a versão da `main` local. |
| **Atualização (fechamento T142–T146, 2026-11-25)** | Pelas referências locais, sem `fetch`: `origin/main` (`55c2c88`) já está contida na `main` local, que está 135 commits à frente, e `config.py` tem uma só definição de `ORIGEM_FRONT_PRODUCAO`. Resta que `origin/main_back` (`d9625b2`) tem 2 commits fora da `main`. |
| **Atualização (T158, 2026-11-26)** | Sem `fetch`. `origin/main` está contida na `main` (merge sem efeito). Os 2 commits de `origin/main_back` (`449d735`, `d9625b2`) não trazem conteúdo ausente na `main`, mas o ensaio `main` + `origin/main_back` **conflita em `config.py`**; resolver pelo lado da origem reverteria proteções (T110, `postgres_ssl`, R-21). Pela leitura do workflow, o próximo sync deve falhar e abrir issue (não observado). Passos na [T158](../backlog-auto/divergencia-main-origem.md) §4; DEC-73 proposta. |
| **Atualização (T162, 2026-11-26)** | `tests/test_origem_front_unica.py` barra uma segunda atribuição da constante ([T162](../backlog-auto/origem-front-unica.md)). Não resolve o conflito com `origin/main_back`. Observado, sem ação: qualquer valor não vazio de `RENDER`, até `false`, liga a inclusão da origem no CORS. |
| **Probabilidade / Impacto** | Alta / Média |
| **Mitigação** | Antes do push, integrar `origin/main` e conferir o diff de `config.py`; evitar commits diretos na origem. |
| **Gatilho de escalada** | Push recusado ou duplicação em `config.py` |
| **Responsável** | Engenheiro DevOps |

### R-33 — Testes podem usar a chave real da DeepSeek

| Campo | Valor |
|---|---|
| **Origem** | T160 e T159 (2026-11-26) |
| **Descrição** | O `04_backend/.env` do checkout principal tem `LEGENDA_IA_PROVEDOR=deepseek` e chave preenchida, e `pytest` rodado ali o carrega. A T159 exportou o arquivo inteiro para os testes do snapshot, que não geram legenda. Que a suíte da T152 fez o mesmo é inferência não confirmada; não se sabe se algum teste chamou a DeepSeek. A T160 isola só `test_legenda_ia_deepseek.py` ([T160](../backlog-auto/legenda-ia-deepseek-instavel.md)). |
| **Atualização (T163, 2026-11-26)** | **Mitigado no `pytest`:** o `conftest.py` força o provedor `fake` e esvazia a chave antes de ler a configuração ([T163](../backlog-auto/testes-provedor-fake.md)). Scripts fora do `pytest` não são cobertos. Testes de legenda IA com banco não validados com a mudança. Resta a conferência humana do consumo no painel do provedor. |
| **Atualização (T164, 2026-11-26)** | O runner `app/scripts/rodar_suite.py` importa do `.env` só `POSTGRES_*`, `MINIO_*` e `JWT_SECRET_KEY` (`POSTGRES_DB` nunca vem do arquivo), remove a chave herdada e define o provedor `fake` ([T164](../backlog-auto/runner-suite.md)). Dentro da aplicação, as demais variáveis do `04_backend/.env` continuam sendo lidas. Outros scripts fora do `pytest` seguem sem essa proteção. |
| **Probabilidade / Impacto** | Média / Média |
| **Mitigação** | Carregar só `POSTGRES_*`, `MINIO_*` e `JWT_SECRET_KEY` e definir `LEGENDA_IA_PROVEDOR=fake`; avaliar o mesmo padrão no `conftest.py`; conferir o consumo no painel do provedor. |
| **Gatilho de escalada** | Consumo inesperado na conta da DeepSeek |
| **Responsável** | Engenheiro Backend |

### R-34 — Seletores de edificação mostram só a primeira página

| Campo | Valor |
|---|---|
| **Origem** | T159 (2026-11-26), por leitura de código; telas não exercitadas |
| **Descrição** | O filtro e o cadastro de contratos pedem `page_size=100`; o seletor do dashboard usa o padrão de 20. Edificações além do limite não podem ser escolhidas ([T159](../backlog-auto/snapshot-coleta-banco.md)). |
| **Atualização (T165, 2026-11-26)** | **Resolvido no código, não publicado:** os três seletores e o coletor do snapshot leem todas as páginas ([T165](../backlog-auto/seletores-edificacao.md)); E2E com API mockada, 2 passed; modo leitura ponta a ponta não rodado. Residual: a API ordena só por `nome`, e nomes iguais na divisa de páginas podem omitir uma edificação. A descrição acima é a situação anterior. |
| **Atualização (T168, 2026-11-26)** | **Residual de ordenação resolvido no código, não publicado:** edificações, contratos e a listagem do portal desempatam por `id` ([T168](../backlog-auto/paginacao-desempate.md), DEC-75 proposta). O teste novo falhava antes em edificações e contratos; o caso do portal não reproduziu o defeito. Outras listagens paginadas não foram auditadas. |
| **Atualização (T172, 2026-12-02)** | **Auditoria das demais listagens feita no código, não publicada:** responsáveis, mão de obra, medições, ocorrências, portal, relatórios emitidos, NBRs e dados de relatório desempatam por `id` ([T172](../backlog-auto/ordenacao-desempate-listas.md), DEC-75). Testes: 54 passed em 5 arquivos; 13 arquivos e `ruff check .` não rodaram por memória. Pendente: `ltip_pipeline`/`rfip_pipeline` (`_chave_ordem`). |
| **Probabilidade / Impacto** | Média / Média |
| **Mitigação** | Buscar por `nome` ou ler todas as páginas, ajustando junto as chaves que o coletor do snapshot grava. |
| **Gatilho de escalada** | Mais de 20 edificações cadastradas |
| **Responsável** | Engenheiro Frontend |

### R-35 — Versão futura do WeasyPrint pode exigir HarfBuzz-Subset, ausente das imagens

| Campo | Valor |
|---|---|
| **Origem** | [T170](../backlog-auto/suite-weasyprint-container.md) (2026-11-26) |
| **Descrição** | A imagem de teste (WeasyPrint 70.0) emite `DeprecationWarning`: HarfBuzz-Subset será obrigatório em versões futuras. `Dockerfile` e `Dockerfile.render` do backend não o citam e `requirements.txt` aceita `weasyprint>=69.0` sem teto. Um rebuild com versão nova pode quebrar a geração de PDF (inferência a partir do aviso). |
| **Atualização (T173, 2026-12-02)** | **Causa corrigida no código, não publicada:** `libharfbuzz-subset0` entrou nos dois Dockerfiles ([T173](../backlog-auto/weasyprint-harfbuzz-subset.md)); aviso ausente e 131 passed nos 10 arquivos de WeasyPrint. Resta: `weasyprint>=69.0` sem teto em `requirements.txt`; a imagem do deploy só muda após reconstruir; conferir um PDF real (HT-09). A mitigação abaixo foi aplicada. |
| **Probabilidade / Impacto** | Média / Alto |
| **Mitigação** | Acrescentar `libharfbuzz-subset0` ao `apt-get install` dos dois Dockerfiles, reconstruir, repetir os testes de WeasyPrint e conferir tamanho e fidelidade do PDF. Não aplicado; ainda sem tarefa. |
| **Gatilho de escalada** | Rebuild que traga uma versão nova do WeasyPrint |
| **Responsável** | Engenheiro DevOps |

### R-36 — PDF do RFO não traz a descrição das ocorrências estruturadas

| Campo | Valor |
|---|---|
| **Origem** | [T174](../backlog-auto/rfo-pdf-real-container.md) (2026-12-02) |
| **Descrição** | `04_backend/templates/rfo/rfo_template.html.j2` só imprime `visita.observacoes_lista` em "Ocorrências / Não Conformidades"; não há laço sobre `ocorrencias` do contexto. A `descricao` das ocorrências cadastradas não chega ao PDF emitido. Registrado como xfail estrito em `04_backend/tests/test_rfo_pipeline_pdf.py` (não confirmado se o DOCX tem a mesma lacuna). |
| **Probabilidade / Impacto** | Alta / Médio |
| **Mitigação** | Decidir com o cliente (HT-09) se o layout prevê a seção; se sim, acrescentar ao template um laço sobre `ocorrencias` e remover o `xfail`; se não, trocar o xfail por teste que afirme a ausência. Não aplicado. |
| **Gatilho de escalada** | Cliente reclamar de ocorrência ausente no RFO emitido |
| **Responsável** | Engenheiro de Software |

### R-37 — Suporte ao React 18 acaba no Next.js 17

| Campo | Valor |
|---|---|
| **Origem** | [next-16.md](../backlog-auto/next-16.md) (2026-12-27) |
| **Atualização (2026-12-31)** | **Resolvido:** o frontend passou para o React 19.3 ([react-19.md](../backlog-auto/react-19.md)). Os campos abaixo descrevem a situação anterior. |
| **Descrição** | O frontend usa Next 16.5.3 com React 18. O build avisa: "React 18 support is deprecated in Next.js 16 and will be removed in Next.js 17" ([aviso do Next](https://nextjs.org/docs/messages/react-version)). Hoje tudo funciona, mas a ida para o Next 17 exige antes o React 19. |
| **Probabilidade / Impacto** | Alta / Baixo (sem efeito enquanto o projeto ficar no Next 16) |
| **Mitigação** | Atualizar `react`, `react-dom` e os `@types` para a versão 19 em tarefa própria, com a suíte E2E, antes de adotar o Next 17. Sem tarefa aberta. |
| **Gatilho de escalada** | PR do Dependabot para o Next 17, ou correção de segurança que só saia nele |
| **Responsável** | Engenheiro Frontend |
