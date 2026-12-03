# Análise de lacunas: sugestões do cliente × sistema atual (GT178)

Data: 2026-12-02 · Papel: analista · Base: `main` em `fadbacc` (após `git merge --ff-only main`).

Documentos analisados (não alterados):

- `00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` (citado como **AG §n**)
- `00_docs/cliente_sugestoes/Especificacao_Integracao_Claude.md` (citado como **IC §n**)

Legenda de situação:

| Situação | Significado |
|---|---|
| **atendido** | o código atual cumpre o requisito; evidência citada |
| **parcial** | existe parte; a evidência diz o que falta |
| **ausente** | nada no código cumpre o requisito |
| **aditivo** | o próprio documento do cliente diz que depende de termo aditivo |
| **decisão Garra** | o documento marca [PREENCHER], [DECIDIR] ou [CONFIRMAR] |
| **não determinado** | não deu para verificar só com o repositório |

Quando o requisito tem situação técnica *e* depende de decisão, a coluna mostra as duas (ex.: "parcial / decisão Garra").
Caminhos de código são relativos à raiz do repositório. "GT175–GT177" são as tarefas já criadas para contrato, contratante e local do serviço (status em `BACKLOG.md`: GT175 doing; GT176 e GT177 todo); itens cobertos por elas aparecem como "parcial (GT175–177)".

---

## 1. Requisitos e situação

### 1.1 AGENTS_CLIENTE.md

#### Negócio, perfis e princípios (AG §1–§3)

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| A-01 | Suportar laudos de 80 a 150 fotos e 30 a 120 páginas | AG §1 | parcial | RNF-06 (`00_docs/estudo-do-contexto.md` §7) pede 150+ fotos em < 60 s; DEC-40 mede por tipo; emissão é síncrona (DEC-48). Desempenho no volume máximo para todos os tipos: não determinado |
| A-02 | Perfil Administrador (RT): tudo, inclusive tipos de relatório, templates, usuários e identidade visual | AG §2 | parcial | `04_backend/app/api/deps.py:90` (`require_auditor`); `auditor` faz tudo que existe, mas não há cadastro de tipos, templates nem identidade visual (ver A-07, A-62) |
| A-03 | Perfil Engenheiro separado do Administrador (cria/edita, envia para aprovação, não aprova) | AG §2 | ausente | `Usuario.role` aceita só `auditor`/`auxiliar`/`cliente` (`04_backend/app/models/usuario.py:31`; DEC-18, DEC-27). Não há fluxo "enviar para aprovação" (ver A-40) |
| A-04 | Perfil Auxiliar: fotos, legendas e campos; não aprova nem emite | AG §2 | atendido | DEC-27, DEC-42 (aprovação de legenda só auditor); `04_backend/tests/test_rbac_auxiliar.py`; `require_equipe` em `deps.py:91` |
| A-05 | Perfil Cliente (leitura) só dos relatórios emitidos da própria edificação | AG §2 | atendido / decisão Garra | [DECIDIR] no documento, mas já decidido em DEC-18 e implementado: `04_backend/app/api/v1/portal.py`, `04_backend/app/services/portal_service.py:45`, `04_backend/tests/test_rbac_portal.py`, `test_portal_cliente.py` |
| A-06 | Nenhum usuário acessa cliente/edificação/processo fora do escopo, com teste automatizado | AG §2 | parcial | Cliente: escopo por `contratante_id` testado (`test_rbac_portal.py:142`). Equipe interna (`auxiliar`): enxerga todos os contratos; vínculo usuário↔contrato (L15) pendente segundo DEC-42 "Consequências" |
| A-08 | Todo o código no repositório da Garra, commits frequentes | AG §3.1 | não determinado | O repositório existe e é público (DEC-57). Quem é titular da conta GitHub: não determinado |
| A-09 | Contas e recursos (domínio, hospedagem, banco, storage, e-mail) em nome da Garra | AG §3.2 | não determinado | Render (DEC-60), GitHub Pages (DEC-55), Neon (DEC-58): titularidade das contas não aparece no repositório |
| A-10 | Proibido usar dados reais em dev, testes, seeds, fixtures, prompts | AG §3.3 | parcial | Seeds com prefixo `DEMO` (DEC-51, `04_backend/app/scripts/seed_demo.py`). Os gabaritos anonimizados de `/docs/dominio/gabaritos/` não existem no repositório; os originais em `01_output-context/` são fonte dos templates (DEC-25). Se contêm dados reais: não determinado |
| A-11 | A IA não recebe dados de clientes; uso de IA só para código e documentação | AG §3.4 | **conflito** | Legenda por IA envia texto do campo a provedor externo (DEC-21, DEC-49; `04_backend/app/services/legenda_ia/deepseek.py`), com minimização (`anonimizacao.py`) e RAG desligado (DEC-63). Ver C-04 |
| A-12 | Sem backdoor, kill switch ou bloqueio remoto | AG §3.5 | não determinado | Nenhum achado nas buscas feitas; não houve auditoria completa |
| A-13 | Exportar tudo (dados e arquivos originais) em formato aberto | AG §3.6 | ausente | Não há rota de exportação em `04_backend/app/api/v1/` (busca por `zipfile`/`export` só acha scripts de build em `app/scripts/`). Ver I-08 |
| A-14 | Hospedagem preferencial no Brasil; dados fora do país só com autorização escrita | AG §3.7 | **conflito** / não determinado | Frontend no GitHub Pages (DEC-55), backend e banco no Render (DEC-60) ou Neon (DEC-58), IA na DeepSeek (DEC-49). Região de cada serviço não está no repositório. Ver C-05 |
| A-15 | Nenhum deploy sem backup prévio e plano de reversão | AG §3.8 | parcial | Scripts `05_infra/backup/backup-db.sh` e `restore-db.sh`; DEC-45 (dump `pre-restore`). Backup obrigatório antes do deploy no workflow: não determinado |
| A-16 | Registrar cada dependência em `/docs/ANEXO_II_componentes.md` (nome, versão, licença, finalidade, custo, risco) | AG §3.9 | ausente | Arquivo não existe (`ls 00_docs`). Dependências só em `04_backend/requirements.txt` e `03_frontend/package.json`. Tarefa proposta GT186 |

#### Stack (AG §4, marcada [CONFIRMAR com o desenvolvedor])

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| A-17 | Frontend Next.js PWA | AG §4 | atendido | DEC-03, DEC-06; `03_frontend/public/manifest.json`, `sw.js` |
| A-18 | Backend FastAPI | AG §4 | atendido | DEC-05; `04_backend/app/main.py` |
| A-19 | PostgreSQL com Alembic aplicado automaticamente antes de subir o backend | AG §4 | parcial | DEC-07; `04_backend/app/core/migrations.py` só roda com `RUN_MIGRATIONS_ON_STARTUP=true` (desligado por padrão) |
| A-20 | Storage compatível com S3 (MinIO) | AG §4 | parcial | DEC-02; `04_backend/app/services/storage/s3_client.py` existe, mas produção usa `local` em disco (DEC-60 P2); MinIO no CI/imagens é ação humana (`00_docs/backlog-auto/habilitar-minio.md`) |
| A-21 | Redis + Celery para gerar documentos e processar fotos fora da requisição | AG §4 | parcial | DEC-10 aprovou, mas a emissão é síncrona (DEC-48 "Consequências"; `04_backend/app/api/v1/relatorios.py:65-100`) e o processamento de foto é síncrono (`foto_service.py`) |
| A-22 | DOCX por `docxtpl`, preservando a formatação do template | AG §4 | atendido | DEC-04; templates em `04_backend/templates/*/` |
| A-23 | PDF por WeasyPrint ou conversão do DOCX; PDF visualmente equivalente ao DOCX | AG §4 | decisão Garra / **conflito** | [DECIDIR]. Hoje WeasyPrint + HTML (DEC-01, DEC-41), com DOCX e PDF derivados do mesmo `layout.json` (DEC-25, DEC-35). Ver C-02 |
| A-24 | JWT + bcrypt | AG §4 | atendido | `04_backend/app/core/security.py:16` (bcrypt), `:32` (JWT) |
| A-25 | 2FA para o Administrador | AG §4 | ausente / decisão Garra | Nenhuma ocorrência de TOTP/2FA em `04_backend/app`. Seção marcada [CONFIRMAR] |
| A-26 | Ambientes separados: desenvolvimento, homologação e produção; Docker Compose local | AG §4 | parcial | Compose local em `05_infra/docker-compose.yml`; homologação (staging) removida por DEC-22. Ver C-09 |

#### Tipos de relatório configuráveis (AG §5)

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| A-07 | Motor genérico: `TipoDeRelatorio` como cadastro (template DOCX versionado, blocos, campos extras, capítulos, regras de numeração/legenda); Admin cria tipo sem alterar código | AG §5 | ausente / **conflito** | Tipos são `Emissor` registrados em código (`04_backend/app/services/relatorio_service.py:242-317`) e `TipoServico` é enum fixo de 5 valores (`04_backend/app/models/tipo_servico.py:11`); DEC-50. Ver C-03 |
| A-27 | Tipo RFIP cadastrado | AG §5 | atendido | `relatorio_service.py` registra RFIP; `04_backend/templates/rfip/`; `tests/test_rfip_pipeline.py` |
| A-28 | Tipo LTIP cadastrado | AG §5 | atendido | `templates/ltip/`; `tests/test_ltip_pipeline.py` |
| A-29 | Tipo VCR (Vistoria Cautelar de Recebimento) com confronto previsto × executado | AG §5, §6 | parcial | `VISTORIA_CAUTELAR` existe (`templates/vistoria_cautelar/`); bloco "confronto previsto × executado" não existe como dado estruturado (busca por `previsto`/`confronto` só acha texto padrão em `report_generator/textos_padrao/vistoria_cautelar.json`) |
| A-30 | Tipo VIR (Vistoria de Imóvel Residencial) com ambientes × sistemas | AG §5 | parcial | `VISTORIA_RESIDENCIAL` existe (`templates/vistoria_residencial/`); ambiente é texto livre `Ocorrencia.localizacao` (`models/ocorrencia.py:41`) e gabarito de localizações (`GET /api/v1/gabarito/localizacoes`), sem entidade "ambiente/cômodo" |
| A-31 | Tipo RFO | AG §5 | atendido | `templates/rfo/`; `POST /api/v1/inspecoes/{id}/relatorios/rfo`; `tests/test_relatorios_rfo_api.py` |
| A-32 | Tipo LPJ (Laudo Pericial Judicial) | AG §5 | ausente | Sem processo, quesitos nem ensaios (ver A-36 a A-38); não está em `TipoServico` |
| A-33 | Tipo PAT (Parecer de Assistente Técnico) | AG §5 | ausente | Idem A-32 |
| A-34 | Tipo LDE (Diagnóstico Estrutural/Patologias) | AG §5 | ausente | Idem; sem elementos estruturais nem ensaios |
| A-35 | Estrutura de capítulos segue exatamente os templates de `/docs/dominio/templates/`; sem inventar capítulos | AG §5 | parcial | Templates atuais derivam dos originais em `01_output-context/` (DEC-25); a pasta `/docs/dominio/` não foi entregue. Ver C-08 |

#### Modelo de domínio (AG §6)

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| A-41 | Cliente: pessoa física ou jurídica, contatos | AG §6 | parcial (GT175–177) | `Responsavel` tipo `contratante`/`sindico` com `cpf_cnpj`, e-mail, telefone (`models/responsavel.py:26-37`); endereço e representante legal em GT175 |
| A-42 | Edificação: endereço, tipologia, idade, nº de pavimentos e unidades, áreas | AG §6 | parcial (GT175–177) | `models/edificacao.py:25-34` tem endereço, CEP, cidade, UF, tipologia, área total; idade, pavimentos, unidades, terreno entram em GT175/GT176 |
| A-43 | Edificação: documentos técnicos (projetos, memorial, habite-se, manuais) | AG §6 | atendido | `Edificacao.documentos_tecnicos` JSONB (`models/edificacao.py:35`); `POST /api/v1/edificacoes/{id}/documentos` (DEC-16) |
| A-44 | Edificação: sistemas prediais cadastrados por edificação; lista padrão configurável | AG §6 | parcial / decisão Garra | Gabarito global `GET /api/v1/sistemas-prediais` (RF-10, DEC-13), não por edificação; lista [PREENCHER] |
| A-45 | Contrato: número `NNN/AAAA`, contratante, RT (nome, CREA), nº da ART, equipe, datas; alimentam capa e cabeçalho | AG §6 | parcial (GT175–177) | `models/contrato.py:29-60` (`numero`, `contratante_id`, `fiscal_id`, `art_fiscalizacao`, `data_inicio`, `prazo_dias`, executores); formato `NNN/AAAA` não validado (GT177 só põe placeholder); data de assinatura em GT175 |
| A-36 | Processo judicial: nº CNJ validado (`NNNNNNN-DD.AAAA.J.TR.OOOO`), comarca, vara/UPJ, partes, advogados, papel da Garra, nomeação, prazos, eventos | AG §6 | ausente | Busca por `cnj`/`processo` em `04_backend/app` sem resultado |
| A-37 | Quesitos: origem, número, texto, resposta; remissão "vide quesito X" que se atualiza com a renumeração | AG §6 | ausente | Busca por `quesito` sem resultado |
| A-46 | Vistoria/Diligência: data, hora, participantes, clima, equipamentos, limitações | AG §6 | parcial | `models/visita.py:32-41` tem só `data`, `servicos_executados`, `observacoes` |
| A-47 | Ocorrência: sistema, ambiente/local, elemento | AG §6 | parcial | `sistema_id`, `subsistema_id`, `localizacao` (`models/ocorrencia.py:35-41`); "elemento" não existe como campo |
| A-48 | Ocorrência: classificação anomalia (endógena, exógena, natural, funcional) / falha (planejamento, execução, operacional, gerencial) com definições oficiais | AG §6 | parcial / decisão Garra | `classificacao`, `tipo_anomalia`, `tipo_falha` validados (`services/ocorrencia_service.py:103-110`) com gabarito (`GET /api/v1/gabarito/tipos-anomalia`, `tipos-falha`; DEC-13); definições oficiais [PREENCHER] |
| A-49 | Ocorrência: grau de risco CMM obrigatório | AG §6 | atendido | `ocorrencia_service.py:111` recusa fora de `MINIMO/MEDIO/CRITICO`; `tests/test_ocorrencias_regras.py:170` |
| A-50 | Ocorrência: G, U e T inteiros de 1 a 5 | AG §6 | parcial | `gut_*` são `float` sem faixa (`models/ocorrencia.py:56-58`, `schemas/ocorrencia.py:25-27`). Tarefa GT179 |
| A-51 | Ocorrência: três textos padrão (legenda técnica, descrição diagnóstica, fundamentação normativa) + recomendação/terapia + fotos | AG §6 | parcial | Descrição em `Ocorrencia.descricao`; fundamentação e metodologia corretiva por ocorrência em `RelatorioConteudo.dados` (`schemas/relatorio_conteudo.py:57-58`); legenda está na foto, não na ocorrência; não há os três campos no próprio registro da ocorrência |
| A-38 | Ensaio/Medição: ponto, tipo, leitura, unidade, observação, foto | AG §6 | parcial | Só `VisitaMedicao` do RFO (`descricao`, `quantidade`, `unidade`; `models/visita_medicao.py:20-26`), sem ponto, tipo de ensaio nem foto |
| A-52 | Confronto previsto × executado: documento de referência, item, previsto, aferido, divergência absoluta e %, situação | AG §6 | ausente | Ver A-29 |
| A-53 | RFO: visitas, efetivo por função, serviços, medições, pendências | AG §6 | parcial | Visitas, mão de obra e medições em `api/v1/visitas.py`; "pendências" como entidade: ausente |
| A-54 | Fotografia: original preservado, versão otimizada, data EXIF, ordem, legenda, vínculo | AG §6 | parcial / **conflito** | `ordem`, `legenda`, vínculo com ocorrência ou visita (`models/foto.py:65-77`). O original é recodificado, redimensionado a 2000 px e perde o EXIF (`services/image_processing.py:6-9, 32, 89-97`; DEC-39); só o recodificado é guardado. Ver C-06 |
| A-55 | Relatório: tipo, versão R00/R01, status, autor, revisor, aprovador, histórico | AG §6 | parcial / **conflito** | `models/relatorio.py:24-33`: tipo, versão `V01…` (`relatorio_service.py:342-344`), status único `emitido`; sem autor/revisor/aprovador. Ver C-07 |

#### Regras de negócio (AG §7)

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| A-56 | Pontuação GUT = G × U × T (1 a 125), calculada pelo sistema | AG §7 | parcial | Calculada só no pipeline do LTIP (`services/report_generator/ltip_pipeline.py:124-129`, DEC-33; `tests/test_ltip_pipeline.py:148`); não aparece na API. Tarefa GT179 |
| A-57 | Ordenar prioridade por GUT decrescente, com desempate | AG §7 | ausente / decisão Garra | Ocorrências saem por `seq_numero` (`report_generator/contexto_comum.py:183`); desempate [DECIDIR]; prioridade hoje deriva do CMM (RN-04, `ocorrencia_service.py:133-143`). Ver C-10 |
| A-58 | Tabela GUT gerada automaticamente e numerada no relatório | AG §7 | parcial | LTIP mostra pontuação por ocorrência (`ltip_pipeline.py:71, 153`); tabela ordenada e numerada: não determinado nos templates |
| A-59 | "Figura N" sequencial com padrão de legenda | AG §7 | parcial / decisão Garra | Numeração por `ordem` (`contexto_comum.py:45`); padrão de legenda [PREENCHER] |
| A-60 | Limite de caracteres da legenda configurável por tipo, com contador visível | AG §7 | parcial | Teto global de 500 (`04_backend/app/schemas/foto.py:90`, `03_frontend/lib/types.ts:248`); contador só no painel de IA (`03_frontend/components/legenda-ia-painel.tsx:407`), não no editor (`photo-annotation-editor.tsx:516-521`); não é por tipo. Tarefa GT187 (contador) |
| A-61 | Reordenar/excluir foto renumera tudo, inclusive citações "conforme Figura N" | AG §7 | parcial | Ordem recalculada a cada emissão (`contexto_comum.py:45`); citações no texto não são campos; DOCX sem campo SEQ (ver A-64) |
| A-39 | Fluxo `Rascunho → Em revisão → Aprovado (RT) → Emitido` | AG §7 | ausente | Só `STATUS_EMITIDO` (`relatorio_service.py:76`); cada emissão cria versão nova (DEC-48 P1). Ver C-07 |
| A-40 | "Emitido" bloqueia edição e guarda DOCX e PDF com hash | AG §7 | parcial | DOCX e PDF guardados (`pdf_key`, `docx_key`); sem hash; dados da inspeção seguem editáveis após a emissão (nenhuma checagem de `emitido` em `ocorrencia_service.py`, `foto_service.py`, `visita_service.py`). Tarefa GT180 (hash); bloqueio depende de C-07 |
| A-62 | Alteração após emissão gera revisão R01, R02 mantendo a anterior | AG §7 | parcial / **conflito** | Versões `V01, V02…` sem sobrescrever (DEC-48 P1; `tests/test_relatorio_unicidade.py`); nomenclatura diferente (C-07) |
| A-63 | Inspeções da mesma edificação versionadas e comparáveis (ocorrência nova, persistente ou sanada) | AG §7 | parcial | Histórico por edificação (RF-08, `GET /api/v1/edificacoes/{id}/dashboard`); comparação entre inspeções: ausente; também `inspecoes.contrato_id` é UNIQUE (DEC-50 "Consequências") |

#### Geração de documentos (AG §8)

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| A-64 | DOCX a partir do template da Garra, preservando estilos, capa, cabeçalho, rodapé, margens e fontes | AG §8 | parcial / **conflito** | Templates construídos por script a partir dos originais (`04_backend/app/scripts/build_*_templates.py`, DEC-25/DEC-35); não há template DOCX entregue pela Garra (pedido em `00_docs/cliente/solicitacao-templates-docx.md`). Ver C-08 |
| A-65 | Legendas com campo SEQ e sumário com campo TOC, atualizáveis com F9 | AG §8 | parcial | TOC só na Vistoria Cautelar (`build_vistoria_cautelar_templates.py:746`); nenhum template tem `SEQ` (conferido descompactando `word/document.xml` dos `.docx` em `04_backend/templates/`); RFIP só tem campo `PAGE` (`build_rfip_templates.py:462`) |
| A-66 | Usar estilos nomeados; proibido formatar parágrafo a parágrafo | AG §8 | não determinado | Exige inspeção dos `.docx` gerados |
| A-67 | DOCX abre no Word sem aviso de reparo | AG §8 | não determinado | Sem teste com Word no repositório |
| A-68 | Imagens redimensionadas sem distorção, resolução adequada à impressão | AG §8 | parcial | DOCX do RFIP e vistorias com fotos de 640 px (DEC-70); adequação à impressão não medida |
| A-69 | 150 fotos em até [PREENCHER] min; tamanho máximo [PREENCHER] MB | AG §8 | decisão Garra | Valores em aberto; referência atual é RNF-06 (< 60 s) |
| A-70 | PDF com opção de compressão para o limite do tribunal | AG §8 | ausente / decisão Garra | Limite [PREENCHER]; nenhuma opção de compressão em `api/v1/relatorios.py` |
| A-71 | Planilha de estimativa de materiais em `.xlsx` com cabeçalho padrão | AG §8 | ausente | `openpyxl` só nos extratores de layout (`app/scripts/*_layout_extractor.py`); não há entidade de estimativa de materiais |
| A-72 | Teste de regressão documental contra gabaritos anonimizados por tipo | AG §8 | parcial | Testes de template por tipo (`tests/test_*_templates.py`, `test_*_pipeline.py`), mas sem gabaritos anonimizados da Garra (`/docs/dominio/gabaritos/` não entregue) |

#### Fotos, campo e editor (AG §9, §9.1)

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| A-73 | Upload em lote (≥ 150 arquivos de até 12 MB), Ctrl+V e arrastar e soltar | AG §9 | parcial | Teto por arquivo 25 MB (`services/storage/s3_client.py:27`); `multiple`, `onDrop` em `03_frontend/components/foto-upload.tsx:338, 364`; `POST /api/v1/fotos/upload-clipboard` (`api/v1/fotos.py:59`). Lote de 150 × 12 MB: não determinado |
| A-74 | Preservar o original; versão otimizada em segundo plano; ler data e orientação EXIF | AG §9 | parcial / **conflito** | Orientação EXIF aplicada (`image_processing.py:89`); original não é guardado e a data EXIF é descartada; processamento síncrono. Ver C-06 |
| A-75 | Reordenar arrastando; vincular foto a ocorrência em poucos cliques | AG §9 | parcial | Reordenação por botões "mover para cima/baixo" (`foto-upload.tsx:467`), não por arrasto; vínculo por `ocorrencia_id` no upload |
| A-76 | PWA utilizável em celular (modelos mínimos) | AG §9 | parcial / decisão Garra | RNF-01, DEC-03; modelos [PREENCHER] |
| A-77 | Modo offline com sincronização | AG §9 | decisão Garra / **conflito** | [DECIDIR]; DEC-26 já tirou do escopo da v1.0 (resposta do cliente em 2026-09-10). Ver C-11 |
| A-78 | Editor com 9 ferramentas em barra única (recorte, caneta, linha, seta, retângulo, marca-texto, texto, cor, desfazer/refazer), dica e atalho | AG §9.1 | parcial | `03_frontend/components/photo-annotation-editor.tsx:34, 82-88`: seta, retângulo, elipse, texto, traço livre e desfazer (`:462`). Faltam recorte, linha reta, marca-texto, refazer e atalhos de teclado. Tarefa GT188 |
| A-79 | Paleta fixa vermelho, amarelo, azul, verde, preto e branco | AG §9.1 | parcial | `COLOR_OPTIONS` (`photo-annotation-editor.tsx:96`) tem 5 cores, sem branco. Tarefa GT188 |
| A-80 | Salvar (Enter) e Cancelar (Esc) | AG §9.1 | parcial | Botões existem; atalhos Enter/Esc no canvas: não encontrados por busca. Tarefa GT188 |
| A-81 | Espessura em 3 níveis; selecionar/mover/apagar marcação | AG §9.1 | decisão Garra | [DECIDIR] |
| A-82 | Edição não destrutiva: original intacto, marcações em JSON com coordenadas normalizadas 0–1 | AG §9.1 | ausente / **conflito** | DEC-19 e RN-15: a imagem achatada substitui a foto, sem camada de marcações. Ver C-06 |
| A-83 | Reabrir com marcações editáveis; voltar ao original | AG §9.1 | ausente | Consequência de DEC-19 (sem JSON de marcações) |
| A-84 | Versão achatada gerada em segundo plano e usada no DOCX/PDF | AG §9.1 | parcial | A versão achatada é a própria foto (DEC-19), gerada no navegador (`canvas.toBlob`) |
| A-85 | Hash do original, vínculo anotada↔original, quem anotou e quando | AG §9.1 | ausente | `Foto` tem `criado_por_id` (`models/foto.py:80`), sem hash nem vínculo com original |
| A-86 | Relatório emitido bloqueia o editor | AG §9.1 | ausente | Depende de A-39/A-40 |
| A-87 | Ícone de "foto anotada" na miniatura; sufixo na legenda | AG §9.1 | ausente / decisão Garra | Sem indicador no modelo; sufixo [DECIDIR] |
| A-88 | Toque, caneta e pinça para zoom no celular | AG §9.1 | não determinado | Fabric.js trata ponteiro; pinça para zoom não encontrada por busca |
| A-89 | Abrir foto de 12 MB em até 2 s | AG §9.1 | não determinado | Sem medição registrada |
| A-90 | Navegar anterior/próxima foto dentro do editor | AG §9.1 | ausente | Props do editor recebem uma imagem só (`photo-annotation-editor.tsx:25-32`) |
| A-91 | Biblioteca de canvas madura (Konva ou Fabric), registrada no Anexo II | AG §9.1 | parcial | Fabric.js (DEC-19); Anexo II não existe (A-16) |

#### Identidade, segurança e forma de trabalho (AG §10–§15)

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| A-92 | Logo, cores, razão social, CNPJ e endereço configuráveis pelo Administrador, nada fixo no código | AG §10 | ausente | Marca gerada por script e versionada (`04_backend/templates/assets/marca.json`, `logo-garra.*`; DEC-30); sem rota de configuração |
| A-93 | Interface sóbria, azul-marinho, fundo claro | AG §10 | atendido | Paleta `#0c5276` em `marca.json`; tokens em `03_frontend/tailwind.config.ts` |
| A-94 | Textos da interface e documentos em pt-BR | AG §10 | atendido | Mensagens de erro em português (`services/ocorrencia_service.py:100-115`); interface em `03_frontend/app` |
| A-95 | bcrypt, HTTPS, validação de entrada, controle de sessão | AG §11 | atendido | `core/security.py`; Pydantic em `schemas/`; DEC-24 (rate limit de login, fail-closed); HTTPS pelo provedor (DEC-60) |
| A-96 | Log de ações relevantes (quem criou, editou, aprovou, emitiu) | AG §11; contrato revisado 8.3 | parcial | Autoria pontual: `criado_por_id` em ocorrência, visita e foto; `aprovado_por_id` da legenda; `prioridade_ajustada_por_id`. Sem trilha geral (valor anterior/novo, emissão). Tarefa GT181 |
| A-97 | Backup automático com frequência e retenção; cópia segregada; teste de restauração documentado | AG §11 | parcial / decisão Garra | `05_infra/backup/` com teste `tests/test_backup_scripts.sh`; DEC-45, DEC-58 P3; frequência e retenção [PREENCHER] |
| A-98 | Comunicar incidente em até 24 h | AG §11 | não determinado | Processo operacional, fora do código |
| A-99 | Toda regra da §7 com teste automatizado (GUT, numeração, remissão, bloqueio, isolamento) | AG §13.3 | parcial | GUT: `test_ltip_pipeline.py:148`; isolamento cliente: `test_rbac_portal.py`; numeração, remissão de quesitos e bloqueio após emissão: sem teste (funções inexistentes) |
| A-100 | Dúvidas de domínio em `/docs/DUVIDAS.md` | AG §13.1 | ausente | Arquivo não existe; este documento faz esse papel até a decisão (ver §4). Tarefa GT186 |
| A-101 | Entregas referenciam o item do Anexo I/marco | AG §13.2 | parcial | Commits referenciam `BL-xx`/`Txx`/`GTxx` (`00_docs/projeto/plano-gestao-configuracao.md` §1.2), não o Anexo I |
| A-102 | Fora do escopo sem aditivo: NBR 14653, propostas comerciais | AG §14 | atendido | Nada implementado |
| A-103 | ICP-Brasil e integração com PJe/PROJUDI | AG §14 | decisão Garra | [DECIDIR]; DEC-28 já decidiu "sem ICP-Brasil na v1.0" |
| A-104 | Geração de texto técnico por IA dentro do sistema | AG §14 | decisão Garra / **conflito** | [DECIDIR]; legenda IA já implementada (DEC-21). Ver C-04 |
| A-105 | Materiais `/docs/dominio/` (templates, gabaritos, listas CSV, `regras.md`) e `/docs/ANEXO_I.md` | AG §15 | ausente | Não entregues; equivalentes parciais em `01_output-context/` e `00_docs/cliente/` |

### 1.2 Especificacao_Integracao_Claude.md

| ID | Requisito verificável | Origem | Situação | Evidência |
|---|---|---|---|---|
| I-01 | Toda regra e permissão na API REST; nada só no frontend ou só no MCP | IC §1 | parcial | Regras de ocorrência, foto e emissão no backend (`services/`); conferência de atalhos só no frontend: não determinado |
| I-02 | OpenAPI 3 gerado, publicado em `/docs` na homologação e versionado no repositório | IC §2.1 | parcial | FastAPI gera; `/docs` e `/openapi.json` só em desenvolvimento (`04_backend/app/main.py:63-70`); nenhum `openapi.json` versionado. Tarefa GT185 (versionar); publicação em homologação: ver C-09 |
| I-03 | Versionamento por caminho `/api/v1` | IC §2.2 | atendido | Prefixos `APIRouter(prefix="/api/v1/...")` em todos os arquivos de `04_backend/app/api/v1/` |
| I-04 | Tokens de acesso pessoais com escopo (`leitura`, `escrita-rascunho`) revogáveis pelo Admin | IC §2.3 | ausente | `get_current_user` aceita só JWT de login (`api/deps.py:30-40`). Tarefa GT183 (escopo `leitura`); `escrita-rascunho` depende de A-39 |
| I-05 | API nunca devolve dado que o usuário não veria na tela | IC §2.4 | parcial | Mesmas rotas para interface e API; escopo da equipe interna ver A-06 |
| I-06 | Recursos expostos: edificações, contratos, processos, quesitos, vistorias, ocorrências, ensaios, fotos (metadados + URL assinada), relatórios, tipos | IC §2.5 | parcial | Existem: edificações, contratos, visitas, ocorrências, fotos (URL assinada `services/storage/local_client.py:167`), versões de relatório por inspeção (`GET /api/v1/inspecoes/{id}/relatorios`). Faltam processos, quesitos, ensaios e tipos de relatório |
| I-07 | Paginação e filtros por edificação, relatório, sistema, grau de risco e status | IC §2.6 | parcial | Edificações e contratos paginados (`api/v1/edificacoes.py:38-43`, `contratos.py:31-40`); ocorrências filtram por sistema e grau mas não paginam de fato (`api/v1/ocorrencias.py:27-43` devolve tudo com `page=1`) |
| I-08 | Exportação completa: ZIP com JSON (esquema documentado) e fotos originais por relatório | IC §2.7; contrato revisado 5.5 | ausente | Ver A-13. Tarefa GT182 (com as fotos armazenadas; "originais" depende de C-06) |
| I-09 | Erros JSON com `code`, `message`, `details`, em português | IC §2.8 | parcial / **conflito** | RFC 7807 com `type`, `title`, `status`, `detail` (`core/exception_handlers.py:25-45`; DEC-11), em português. Ver C-12 |
| I-10 | Limite de requisições por token | IC §2.9 | parcial | Só login (`core/rate_limit.py`, DEC-24) e legenda IA (`services/legenda_ia/limites.py`, DEC-42). Tarefa GT184 |
| I-11 | Servidor MCP remoto, OAuth 2.1, Streamable HTTP, URL HTTPS sem porta, callback `claude.ai`, SDK oficial, homologação e produção | IC §3 | aditivo | IC §1 (tabela de fases) |
| I-12 | 14 ferramentas MCP (9 leitura, 4 escrita em rascunho, `gerar_docx`), nomes em português, anotações `readOnlyHint`/`destructiveHint`, máx. 50 itens, recusas explícitas | IC §4 | aditivo | IC §1 |
| I-13 | Escrita via MCP só em Rascunho; bloqueio por status | IC §5 | aditivo | Também depende de A-39 |
| I-14 | Escopo OAuth por usuário (padrão só leitura); Admin desliga conector e revoga tokens sem deploy | IC §5 | aditivo | IC §1 |
| I-15 | Trilha de auditoria com origem `claude-mcp`, selo "editado via Claude" e desfazer pelo histórico | IC §5 | aditivo | Base (trilha geral) em GT181 |
| I-16 | URLs de arquivo assinadas que expiram em até 1 h; bucket nunca público | IC §5 | parcial | URL assinada com expiração (`services/storage/base.py:78`, `local_client.py:76`); prazo padrão vs. 1 h: não determinado |
| I-17 | Minimização: CPF, RG, telefone e e-mail fora das respostas MCP | IC §6 | aditivo | IC §1 |
| I-18 | Chamadas à API da Anthropic dentro do sistema (sugerir legenda etc.), chave em nome da Garra, prompts em `/prompts`, teto de custo, modelo por env | IC §7 | aditivo / decisão Garra / **conflito** | IC §1 e §7 ("não implementar sem decisão escrita"). Já existe legenda IA com DeepSeek (DEC-49), prompts versionados no banco (`models/prompt_ia.py`, DEC-21), teto de custo (DEC-42, `GET /api/v1/ia/uso`). Ver C-04 |
| I-19 | Critério: OpenAPI acessível em homologação cobrindo os recursos da §2 | IC §8 | parcial | Ver I-02 e I-06 |
| I-20 | Critério: token revogado recebe 401 | IC §8 | ausente | Ver I-04; GT183 |
| I-21 | Critério: usuário sem permissão recebe **403** ao pedir dados de outra edificação (teste automatizado) | IC §8 | parcial / **conflito** | O portal devolve **404** de propósito para não revelar existência (`services/portal_service.py:45-48`; `tests/test_rbac_portal.py`). Ver C-13 |
| I-22 | Critério: ZIP aberto e conferido, JSON válido pelo esquema, fotos íntegras | IC §8 | ausente | Ver I-08 |

---

## 2. Conflitos entre as sugestões e decisões já tomadas

Registrados para decisão; não foram resolvidos aqui.

| # | Tema | Sugestão do cliente | Decisão ou fato atual |
|---|---|---|---|
| C-01 | Contrato de referência | AG e IC citam cláusulas 5.3, 5.5, 8.2 e 8.3 e os Anexos I e II | Essas cláusulas batem com `01_output-context/Contrato_Revisado_Garra_Software.md` (linhas 65, 69, 103, 105, 229, 273). Em `00_docs/contrato-prestacao-servicos-desenvolvimento.md` a numeração é outra (8.2 = sigilo de 5 anos). Qual contrato vale: não determinado |
| C-02 | PDF | WeasyPrint **ou** conversão do DOCX, PDF visualmente equivalente ao DOCX [DECIDIR] (AG §4) | DEC-01 (WeasyPrint + HTML; LibreOffice rejeitado como "instável, lento"), DEC-25/DEC-35 (PDF e DOCX derivam do mesmo `layout.json`, mas por motores diferentes) |
| C-03 | Tipos de relatório | Motor genérico com tipos cadastrados pelo Admin, sem código (AG §5), 8 tipos | DEC-50: cada tipo é um `Emissor` em código; `TipoServico` com 5 valores; um contrato tem uma inspeção só |
| C-04 | IA dentro do sistema | "A IA não deve receber dados de clientes" (AG §3.4); texto por IA [DECIDIR] (AG §14); API da Anthropic só com decisão escrita (IC §7) | DEC-21 (legenda IA aprovada), DEC-49 (DeepSeek, contexto minimizado, proposta), DEC-52, DEC-63 (RAG desligado), DEC-42 (teto de custo). O provedor atual não é o citado pelo cliente |
| C-05 | Hospedagem e dados fora do Brasil | Preferir região Brasil; fora do país só com autorização escrita (AG §3.7; contrato revisado 8.2) | DEC-55 (GitHub Pages), DEC-57 (repositório público e snapshot cifrado dos dados publicado no Pages), DEC-58 (Neon), DEC-60 (Render), DEC-49 (DeepSeek). Regiões não registradas no repositório |
| C-06 | Foto original e anotação | Original preservado com hash; anotação não destrutiva em JSON; exportação traz original, achatada e JSON (AG §6, §9, §9.1) | DEC-19 e RN-15: a imagem anotada substitui a foto; DEC-39 e `image_processing.py`: recodifica, tira EXIF e reduz a 2000 px por segurança (OWASP A08); o original não é guardado |
| C-07 | Fluxo e versão do relatório | `Rascunho → Em revisão → Aprovado → Emitido`, bloqueio após emissão, revisões `R00, R01…` (AG §6, §7) | RF-11 e DEC-48: cada emissão cria `V01, V02…` com status `emitido`; sem etapas de revisão/aprovação; dados seguem editáveis |
| C-08 | Origem dos templates | Template DOCX da Garra por tipo em `/docs/dominio/templates/` (AG §5, §8) | DEC-25/DEC-35: templates gerados por script a partir dos originais `.xlsx`/PDF em `01_output-context/` (que não podem ser alterados) |
| C-09 | Ambientes e documentação da API | Dev, homologação e produção; OpenAPI publicado em homologação (AG §4; IC §2.1) | DEC-22 removeu staging; `main.py:63-70` desliga `/docs` fora de desenvolvimento |
| C-10 | Prioridade | Prioridade pela pontuação GUT decrescente (AG §7) | RN-04 e DEC-29: prioridade sugerida vem do CMM (Crítico=5, Médio=3, Mínimo=1), ajustável pelo engenheiro |
| C-11 | Offline | [DECIDIR] se entra (AG §9) | DEC-26: fora da v1.0, por resposta do próprio cliente (2026-09-10) |
| C-12 | Formato de erro | `code`, `message`, `details` (IC §2.8) | DEC-11: RFC 7807 (`type`, `title`, `status`, `detail`), com parser único no frontend |
| C-13 | Acesso fora do escopo | 403 (IC §8) | Portal responde 404 para não revelar a existência do recurso (`portal_service.py:48`) |
| C-14 | Perfis | Administrador (RT), Engenheiro, Auxiliar, Cliente (AG §2) | DEC-18/DEC-27: `auditor`, `auxiliar`, `cliente`; não existe Engenheiro sem poder de emissão |
| C-15 | Assinatura digital | ICP-Brasil [DECIDIR] (AG §14) | DEC-28: sem ICP-Brasil na v1.0 (resposta do cliente) |
| C-16 | Pastas do repositório | `/docs/...`, `/docs/decisoes/`, `/prompts` (AG §13, §15; IC §7) | DEC-09: documentação em `00_docs/`, decisões em `00_docs/projeto/decisoes.md`, sem pastas novas na raiz; prompts versionados no banco (DEC-21) |
| C-17 | Processamento assíncrono | Celery + Redis para documentos e fotos (AG §4) | DEC-10 aprovou, mas DEC-48 registra emissão síncrona |

---

## 3. Perguntas para a Garra antes de implementar

1. **Contrato vigente (C-01):** qual contrato e qual Anexo I valem: `01_output-context/Contrato_Revisado_Garra_Software.md` ou `00_docs/contrato-prestacao-servicos-desenvolvimento.md`? Os tipos LPJ, PAT e LDE, o processo judicial, os quesitos, os ensaios, o confronto previsto × executado e a planilha `.xlsx` de materiais (A-32 a A-38, A-52, A-71) estão no escopo atual ou exigem aditivo? (AG §13.7 manda sinalizar aumento de escopo antes.)
2. **Tipos configuráveis (C-03):** o motor genérico com tipos cadastrados pelo Administrador é obrigatório nesta fase ou basta registrar os tipos novos em código, como hoje?
3. **PDF (C-02):** o PDF deve ser idêntico ao DOCX (conversão do DOCX) ou continua o PDF próprio por WeasyPrint?
4. **Templates (C-08):** a Garra vai entregar os templates `.docx` aprovados e os gabaritos anonimizados de `/docs/dominio/`? Até lá os templates derivados dos originais continuam valendo?
5. **Fotos originais (C-06):** guardar o arquivo original (com EXIF, sem recodificar) além da versão tratada? Quem pode baixá-lo? Isso muda o custo de armazenamento.
6. **Anotação não destrutiva (C-06):** substituir DEC-19 pela camada de marcações em JSON? Espessura em 3 níveis e selecionar/mover/apagar marcação entram? Sufixo "(com marcações do responsável técnico)" na legenda?
7. **Fluxo de status (C-07):** adotar `Rascunho → Em revisão → Aprovado → Emitido` com bloqueio de edição? A versão passa a `R00, R01…` (e o que fazer com as versões `V01…` já emitidas)?
8. **Perfis (C-14):** criar o perfil Engenheiro separado do RT? Auxiliar e Engenheiro devem ver só os contratos a que estão vinculados?
9. **Prioridade (C-10):** a ordem do relatório passa a ser pela pontuação GUT? Qual desempate (o documento sugere grau de risco → G → U)? A prioridade 1–5 derivada do CMM continua?
10. **IA (C-04, I-18):** a legenda por IA atual (DeepSeek) continua, é trocada pela API da Anthropic ou é desligada? Há autorização escrita para processamento fora do Brasil?
11. **Hospedagem (C-05, A-09):** em nome de quem estão as contas do GitHub, Render, Neon e domínio, e em que região? O repositório público com snapshot cifrado (DEC-57) é aceitável?
12. **Homologação (C-09):** haverá ambiente de homologação com `/docs` publicado? Onde?
13. **Formato de erro e 403 (C-12, C-13):** aceitam RFC 7807 e 404 para recurso fora do escopo, ou o formato `code/message/details` e o 403 são obrigatórios?
14. **2FA (A-25):** 2FA para o Administrador entra agora? Qual método (TOTP em aplicativo)?
15. **Listas e regras [PREENCHER]:** lista padrão de sistemas prediais, definições oficiais de anomalia/falha, padrão de legenda "Figura N – …", limite de caracteres por tipo, modelos mínimos de celular.
16. **Metas [PREENCHER]:** tempo máximo para 150 fotos, tamanho máximo do arquivo, limite de upload do tribunal para a compressão do PDF.
17. **Backup [PREENCHER]:** frequência, retenção e destino da cópia segregada.
18. **Offline e ICP-Brasil (C-11, C-15):** confirmam DEC-26 e DEC-28 ou reabrem?
19. **Cliente (A-05):** o portal atual (DEC-18) atende ao perfil Cliente pedido?
20. **Histórico (A-63):** como identificar que uma ocorrência é "a mesma" entre duas inspeções (para nova, persistente ou sanada)? E um contrato pode ter mais de uma inspeção?

---

## 4. Tarefas propostas (não gravadas no BACKLOG.md)

Critério: itens **ausentes ou parciais** que não dependem de aditivo nem das perguntas da §3. Ordem = prioridade (contrato e segurança primeiro, depois API da Fase 1, depois interface).

Ficaram de fora pelo limite de 10, sem depender de decisão: campos de vistoria/diligência (A-46), campo SEQ nas legendas do DOCX (A-65), paginação real de ocorrências (I-07), navegação anterior/próxima no editor (A-90) e reordenação por arrasto (A-75).

### GT179 · GUT inteiro de 1 a 5 e pontuação GUT calculada na API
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

---

## 5. Resultado da tarefa (Regra de pronto)

- Tarefa só de documentação: nenhum código, teste ou dado foi alterado; só este arquivo foi criado.
- `pytest`, `ruff check .`, `npm run lint` e `npm run build` **não foram rodados**, porque a tarefa não toca `04_backend` nem `03_frontend` (checklist de `.github/pull_request_template.md` só se aplica à parte tocada). Nenhum container foi iniciado.
- Comandos usados para levantar as evidências: `git merge --ff-only main` (duas vezes: "Already up to date" e depois avanço para `fadbacc`), leitura dos dois documentos do cliente, `grep` por rotas (`@router.*` em `04_backend/app/api/v1/`), por campos `Mapped[` em `04_backend/app/models/`, por palavras-chave (`totp`, `quesito`, `cnj`, `ensaio`, `zipfile`, `auditoria`, `SEQ`, `fabric` etc.) em `04_backend/app` e `03_frontend/{app,components,lib}`, títulos das DEC em `00_docs/projeto/decisoes.md` e `unzip -p <template>.docx word/document.xml | grep SEQ\|TOC` nos templates de `04_backend/templates/`.
- Limitações: situação "atendido" significa que o código e, quando citado, o teste existem; os testes não foram executados nesta tarefa. Regiões de hospedagem, titularidade de contas, desempenho com 150 fotos e abertura no Word ficaram como "não determinado".
- Decisões propostas: nenhuma. Os conflitos da §2 e as perguntas da §3 ficam para o fechamento de lote e para a Garra.
