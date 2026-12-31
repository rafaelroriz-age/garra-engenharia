---
title: Engenharia do MVP
type: knowledge
status: ativo
owner: Garra Engenharia
related:
  - 00_docs/arquitetura.md
  - 00_docs/estudo-do-contexto.md
  - BACKLOG.md
tags: [mvp, engenharia, diagramas, testes, rastreabilidade]
last_updated: 2026-12-31
---

# Engenharia do MVP

O que o sistema faz hoje, até onde vai o MVP, o que falta e como provar que está pronto. Levantado por leitura do código em 2026-12-31. Para detalhes de implementação, veja [arquitetura.md](arquitetura.md); para o texto dos requisitos (RF, RNF, RN), [estudo-do-contexto.md](estudo-do-contexto.md).

"Feito" significa que existe código na `main`. Não significa homologado pelo cliente. O ambiente de produção (variáveis, banco e armazenamento) não foi inspecionado.

## 1. Processos de negócio

```mermaid
flowchart TD
  A[Administração: usuários, responsáveis, dados mestre] --> B[Cadastro: edificação, contrato, inspeção]
  B --> C{Tipo de serviço}
  C -->|RFO| D[Campo: visitas, equipe, serviços, medições]
  C -->|LTIP, RFIP, vistorias| E[Campo: ocorrências por sistema]
  D --> F[Fotos: upload e anotação]
  E --> F
  F --> G[Legenda e classificação CMM/GUT]
  G --> H{Legenda por IA?}
  H -->|sim| I[Rascunho da IA] --> J[Auditor aprova ou edita]
  H -->|não| K[Conteúdo e revisão do relatório]
  J --> K
  K --> L{Campos obrigatórios completos?}
  L -->|não| K
  L -->|sim| M[Emissão PDF e DOCX, versão Vnn e SHA-256]
  M --> N[Portal do cliente: consulta e download]
  M -->|correção| K
```

| Processo | Quem faz | Resultado | Regras |
|---|---|---|---|
| Administração | auditor | contas, responsáveis e assinaturas | RN-14, RN-18 |
| Cadastro | auditor | edificação, contrato e a inspeção, que nasce com o contrato | RF-01, RF-02 |
| Campo | auditor, auxiliar | visitas (RFO), ocorrências por sistema e fotos | RN-01, RN-03, RN-05, RN-10, RN-15 |
| Legenda e classificação | equipe registra; auditor aprova a IA | legenda e classificação CMM/GUT finais | RN-04, RN-16, RN-17 |
| Revisão e emissão | auditor | PDF e DOCX com versão e SHA-256 | RN-08, RN-12, RN-18 |
| Entrega | cliente | consulta e download no portal | RN-14 |

## 2. Diagramas

### 2.1 Contexto

```mermaid
flowchart LR
  A([Auditor]) --> S
  X([Auxiliar de campo]) --> S
  C([Cliente contratante]) -->|portal, só leitura| S
  I([Assistente de IA externo]) -->|MCP com token pessoal| S
  S[Sistema Garra: inspeções, laudos e portal]
  S --> R[(Cloudflare R2)]
  S -.->|opcional| L[Provedor de IA para legendas]
  S -.->|desligado por padrão| E[Servidor de e-mail]
  S --> G[Google Maps]
```

### 2.2 Contêineres

```mermaid
flowchart TB
  A([Auditor / Auxiliar]) --> W
  C([Cliente]) --> W
  I([Cliente MCP]) -->|token pessoal| B
  subgraph S[Produção]
    W[Front PWA: Next.js estático + Service Worker]
    B[API FastAPI + MCP em /mcp + geração PDF/DOCX no mesmo processo]
    D[(PostgreSQL)]
    O[(Objetos S3: fotos, documentos, relatórios)]
  end
  W -->|JSON + JWT| B
  B --> D
  B --> O
  B -.->|opcional| IA[DeepSeek: legenda]
  B -.->|desligado por padrão| SMTP[SMTP]
  W -->|iframe com o endereço| MAPA[Google Maps]
```

Não há fila nem worker: a emissão roda dentro da requisição.

### 2.3 Componentes do backend

```mermaid
flowchart TB
  WEB[Front Next.js] --> MW
  ASSIST[Assistente de IA externo] --> MCP["mcp_garra (/mcp)"]
  MCP -->|ASGI em processo| MW
  MW[Middlewares e CORS] --> API[api/v1]
  API --> DEPS[api/deps: autenticação, RBAC, limites]
  DEPS --> SEC[core: security, tokens_acesso, rate_limit]
  API --> CONTA[conta_service]
  API --> CAD[edificacao, contrato, inspecao, visita, ocorrencia]
  API --> FOTO[foto_service]
  API --> REL[relatorio_service]
  API --> CONT[relatorio_conteudo_service]
  API --> PORTAL[portal_service]
  API --> EXP[exportacao_service]
  API --> MAIL[email]
  CAD --> REPO[repositories]
  FOTO --> REPO
  FOTO --> IMG[image_processing]
  FOTO --> IA[legenda_ia]
  FOTO --> PROMPT[prompt_ia_service]
  FOTO --> STO[storage: S3 ou local]
  PORTAL --> CAD
  PORTAL --> STO
  REL --> PORTAL
  REL --> GER[report_generator: contextos e pipelines]
  REL --> STO
  GER --> CONT
  EXP --> STO
  CAD --> AUDIT[auditoria_service]
  FOTO --> AUDIT
  REL --> AUDIT
  API --> AUDIT
  REPO --> DB[(PostgreSQL)]
  API --> DB
  AUDIT --> DB
  REL --> DB
  STO --> OBJ[(Cloudflare R2; simulador ou disco em teste)]
  IA --> LLM[API DeepSeek]
  MAIL --> SMTP[Servidor SMTP]
```

### 2.4 Componentes do frontend

```mermaid
flowchart LR
  subgraph Telas
    Aut[login / senha / conta]
    Cad[edificações / contratos / responsáveis]
    Ins[visitas / ocorrências / relatório]
    Adm[usuários / mcp / sugestões]
    Por[portal]
  end
  Shell[AppShell] --> Telas
  Ins --> Foto[FotoUpload]
  Foto --> Ed[PhotoAnnotationEditor]
  Foto --> IA[LegendaIAPainel]
  Ins --> Rel[ConteudoForm / EmissaoVersoes]
  Telas --> Perfil[useUsuarioAtual]
  Telas --> Api[api-client]
  Foto --> Api
  IA --> Api
  Rel --> Api
  Perfil --> Api
  Api --> Desc[api-descoberta]
  Api --> ML[modo-leitura]
  ML --> Banner[ModoLeituraBanner]
  Api --> SW[Service Worker]
  SW --> BE[(API FastAPI)]
  Desc -.-> Json[(api.json / snapshot.enc)]
```

### 2.5 Dados

26 tabelas; só os campos-chave aparecem. Coluna a coluna: [dicionario-de-dados.md](dicionario-de-dados.md).

```mermaid
erDiagram
  usuarios |o--o| responsaveis : "acesso ao portal"
  usuarios ||--o{ tokens_acesso : possui
  usuarios ||--o{ tokens_senha : redefine
  usuarios |o--o{ eventos_auditoria : pratica
  usuarios |o--o{ sugestoes : registra
  usuarios |o--o{ chamadas_ia : solicita
  usuarios |o--o{ prompts_ia : cria
  usuarios |o--o{ visitas : cria
  usuarios |o--o{ ocorrencias : "cria ou ajusta prioridade"
  usuarios |o--o{ fotos : "cria ou aprova"
  usuarios |o--o{ relatorio_conteudos : atualiza
  edificacoes ||--o{ contratos : tem
  responsaveis ||--o{ contratos : fiscal
  responsaveis |o--o{ contratos : contratante
  contratos ||--o{ contrato_executores : tem
  responsaveis ||--o{ contrato_executores : "responsavel legal"
  responsaveis |o--o{ contrato_executores : rte
  contratos ||--o{ contrato_nbrs : cita
  contratos ||--o| inspecoes : origina
  inspecoes ||--o{ visitas : tem
  inspecoes ||--o{ ocorrencias : tem
  inspecoes ||--o{ relatorios : emite
  inspecoes ||--o{ relatorio_conteudos : tem
  visitas ||--o{ visita_mao_obras : tem
  visitas ||--o{ visita_medicoes : tem
  visitas |o--o{ fotos : tem
  ocorrencias |o--o{ fotos : tem
  sistemas_prediais ||--o{ subsistemas : tem
  sistemas_prediais ||--o{ ocorrencias : classifica
  subsistemas |o--o{ ocorrencias : classifica
  prompts_ia |o--o{ fotos : "gerou sugestao"
  prompts_ia |o--o{ chamadas_ia : usado
  fotos |o--o{ chamadas_ia : origina

  usuarios {
    uuid id PK
    string email UK
    string role
    bool ativo
    int versao_sessao
    bool trocar_senha
  }
  responsaveis {
    uuid id PK
    uuid usuario_id FK
    string tipo
    string crea
    string assinatura_storage_key
  }
  edificacoes {
    uuid id PK
    string nome
    jsonb documentos_tecnicos
  }
  contratos {
    uuid id PK
    uuid edificacao_id FK
    uuid fiscal_id FK
    uuid contratante_id FK
    string numero
    string tipo_servico
    string status
    string art_fiscalizacao
  }
  contrato_executores {
    uuid id PK
    uuid contrato_id FK
    uuid responsavel_legal_id FK
    uuid rte_id FK
    string art_execucao
  }
  contrato_nbrs {
    uuid id PK
    uuid contrato_id FK
    string codigo_nbr
  }
  inspecoes {
    uuid id PK
    uuid contrato_id FK
    string tipo
    string status
  }
  visitas {
    uuid id PK
    uuid inspecao_id FK
    date data
    int seq_numero
  }
  visita_mao_obras {
    uuid id PK
    uuid visita_id FK
    int quantidade
  }
  visita_medicoes {
    uuid id PK
    uuid visita_id FK
    float quantidade
  }
  ocorrencias {
    uuid id PK
    uuid inspecao_id FK
    uuid sistema_id FK
    uuid subsistema_id FK
    int seq_numero
    string situacao
    string grau_risco
    int prioridade
  }
  fotos {
    uuid id PK
    uuid ocorrencia_id FK
    uuid visita_id FK
    string storage_key UK
    string legenda
    string status_validacao_ia
    uuid aprovado_por_id FK
  }
  relatorios {
    uuid id PK
    uuid inspecao_id FK
    string tipo
    string versao
    string status
    string pdf_sha256
    string docx_sha256
  }
  relatorio_conteudos {
    uuid id PK
    uuid inspecao_id FK
    string tipo
    jsonb dados
  }
  sistemas_prediais {
    uuid id PK
    string nome
    int ordem
  }
  subsistemas {
    uuid id PK
    uuid sistema_id FK
    string nome
  }
  tipos_anomalia {
    uuid id PK
  }
  tipos_falha {
    uuid id PK
  }
  localizacoes {
    uuid id PK
    string nome UK
  }
  prompts_ia {
    uuid id PK
    string nome
    string versao
    bool ativo
  }
  chamadas_ia {
    uuid id PK
    uuid foto_id FK
    string chave_cache
    string origem
    bool sucesso
  }
  trechos_conhecimento_ia {
    uuid id PK
    string tipo
    string hash UK
  }
  tokens_acesso {
    uuid id PK
    uuid usuario_id FK
    string prefixo UK
    string escopo
    timestamptz revogado_em
  }
  tokens_senha {
    uuid id PK
    uuid usuario_id FK
    string hash UK
    timestamptz usado_em
  }
  eventos_auditoria {
    uuid id PK
    uuid usuario_id FK
    string entidade
    uuid entidade_id
    string acao
    jsonb alteracoes
  }
  sugestoes {
    uuid id PK
    uuid autor_id FK
    string categoria
    string status
  }
```

### 2.6 Estados

**Relatório.** Nasce `emitido` e não muda; "vigente" é a maior versão do mesmo tipo e inspeção. Rascunho e aprovação persistidos dependem de decisão (D-07).

```mermaid
stateDiagram-v2
  [*] --> emitido : auditor emite
  emitido --> [*]
  note right of emitido
    Cada nova emissão cria outro registro (V01, V02...).
    As versões anteriores não mudam.
  end note
```

**Legenda sugerida por IA.**

```mermaid
stateDiagram-v2
  [*] --> sem_sugestao : foto vinculada
  sem_sugestao --> rascunho : gerar (equipe)
  rascunho --> rascunho : gerar de novo (equipe)
  rascunho --> aprovada : aprovar (auditor)
  aprovada --> aprovada : aprovar de novo (auditor)
  aprovada --> rascunho : mudar a legenda ou gerar de novo (equipe)
  sem_sugestao --> [*] : remover (equipe)
  rascunho --> [*] : remover (equipe)
  aprovada --> [*] : remover (auditor)
```

O `status` de contrato e de inspeção ainda não tem transições definidas (D-07).

### 2.7 Sequências principais

**Login e sessão**

```mermaid
sequenceDiagram
  actor U as Usuário
  participant A as API
  participant L as Limite em memória
  participant D as PostgreSQL
  U->>A: POST /auth/login
  A->>L: bloqueado para IP e e-mail?
  alt 5 falhas em 15 min
    A-->>U: 429 com Retry-After
  else liberado
    A->>D: busca usuário por e-mail
    alt inválido ou inativo
      A->>L: registra falha
      A-->>U: 401
    else válido
      A->>L: zera falhas
      A-->>U: JWT (sub, ver, exp)
    end
  end
  U->>A: requisição com Bearer
  A->>D: carrega usuário e compara versao_sessao
  alt vencido, revogado ou inativo
    A-->>U: 401 (novo login)
  else senha provisória
    A-->>U: 403 até trocar a senha
  else válido
    A-->>U: resposta
  end
  U->>A: POST /auth/trocar-senha
  A->>D: novo hash e versao_sessao + 1
  A-->>U: JWT novo (os anteriores caem)
```

**Envio de foto**

```mermaid
sequenceDiagram
  actor E as Equipe
  participant A as API
  participant F as foto_service
  participant I as Pillow
  participant S as Storage
  participant D as PostgreSQL
  E->>A: POST /fotos/upload (ou base64)
  A->>F: bytes, até 25 MB
  F->>I: valida, corrige orientação, reduz a 2000 px, remove EXIF
  F->>S: grava fotos/{uuid}.{ext}
  F-->>E: storage_key e URL de 15 min
  E->>A: POST /ocorrencias/{id}/fotos ou /visitas/{id}/fotos
  F->>D: ocorrência ou visita existe?
  F->>S: objeto existe?
  F->>D: chave livre? grava foto e auditoria no mesmo commit
  F-->>E: 201, ou 409 se já vinculada
```

**Legenda por IA**

```mermaid
sequenceDiagram
  actor E as Equipe
  actor R as Auditor
  participant A as API
  participant F as foto_service
  participant D as PostgreSQL
  participant P as DeepSeek
  E->>A: POST /fotos/{id}/legenda-ia/gerar
  A->>A: perfil, provedor (503) e cota (429)
  A->>F: gerar
  F->>D: foto, prompt ativo, contexto sem identificação
  F->>D: busca em cache (chamadas_ia)
  alt sem cache
    F->>P: prompt e contexto delimitado (até 3 tentativas)
    P-->>F: JSON
    F->>F: saneia a saída
  end
  F->>D: trava a foto, registra a chamada, grava sugestão em rascunho
  F-->>E: sugestão, alertas e pendências
  R->>A: PUT /fotos/{id} com aprovar_legenda_ia e versao_lida
  A->>F: aprovar (só auditor)
  F->>D: trava a foto e compara a versão
  alt mudou
    F-->>R: 409
  else igual
    F->>D: legenda, aprovador, instante e auditoria
    F-->>R: aprovada
  end
```

**Emissão do relatório**

```mermaid
sequenceDiagram
  actor R as Auditor
  participant A as API
  participant S as relatorio_service
  participant D as PostgreSQL
  participant O as Storage
  participant G as WeasyPrint e docxtpl
  R->>A: POST /inspecoes/{id}/relatorios/{tipo}
  A->>S: emitir
  S->>D: inspeção, tipo e contexto
  S->>S: valida obrigatórios (422)
  S->>O: baixa as fotos
  S->>G: gera PDF e depois DOCX (threads)
  Note over R,G: a conexão HTTP fica aberta durante toda a geração
  S->>D: trava a inspeção e calcula a próxima versão
  S->>O: grava PDF e DOCX
  S->>D: relatório com SHA-256 e auditoria, commit
  alt falha ao gravar
    S->>D: rollback
    S->>O: apaga os arquivos gravados
    S-->>R: erro
  else ok
    S-->>R: 201, versão e fotos com IA em rascunho
  end
```

**Portal do cliente**

```mermaid
sequenceDiagram
  actor C as Cliente
  participant A as API do portal
  participant D as PostgreSQL
  participant O as Storage
  C->>A: GET /portal/relatorios
  A->>D: perfil cliente e responsável vinculado (404 se não há)
  A->>D: relatórios de contratos em que ele é contratante
  A-->>C: versões, vigente e SHA-256
  C->>A: GET /portal/relatorios/{id}/download/pdf
  A->>D: relatório pertence a contrato dele?
  alt não pertence
    A-->>C: 404
  else pertence
    A->>O: assina URL (15 min)
    A-->>C: URL
    C->>O: baixa o arquivo
  end
```

### 2.8 Implantação

```mermaid
flowchart TB
  subgraph GH[GitHub]
    MAIN[main]
    MB[main_back]
    PAGES[Pages: site estático]
  end
  subgraph RENDER[Render]
    API[Contêiner FastAPI, usuário appuser]
    PG[(PostgreSQL)]
  end
  S3[(Cloudflare R2)]
  U[Navegador / PWA] --> PAGES
  U -->|HTTPS /api/v1| API
  U -->|URL pré-assinada| S3
  MAIN --> PAGES
  MAIN --> MB --> API
  API --> PG
  API --> S3
```

Do pull request à produção:

```mermaid
flowchart LR
  PR[Pull request] --> CI1[CI do PR]
  CI1 --> M[Merge na main] --> CI2[CI do push]
  CI2 --> B[Backend: migrations + pytest]
  CI2 --> F[Frontend: lint + build]
  B --> T[Imagens + Trivy]
  F --> T
  B --> E[E2E Playwright]
  F --> E
  T --> V{CI verde?}
  E --> V
  V -- não --> X[Nada é publicado]
  V -- sim --> S[Sync main para main_back]
  V -- sim --> P[Build estático]
  S --> R[Render constrói Dockerfile.render]
  R --> BOOT[Boot: migrations, seeds, API]
  P --> GP[GitHub Pages]
```

Frontend e backend são publicados de forma independente, então o front pode ir ao ar antes do back. As migrations rodam na subida do backend quando `RUN_MIGRATIONS_ON_STARTUP=true`; se uma falhar, o lote inteiro é desfeito e a API não sobe.

Ambiente local:

```mermaid
flowchart TB
  DEV([Desenvolvedor]) --> FE[frontend: next dev :3000]
  FE --> BE[backend: uvicorn --reload :8000]
  BE --> PG[(postgres:16 :5433)]
  BE --> MI[(MinIO :9000; moto no CI)]
  CB[createbuckets] --> MI
  BE -.-> IA[IA: provedor fake por padrão]
```

## 3. Padrões de projeto

| Em uso | Onde | Por quê |
|---|---|---|
| Camadas, Service Layer e Repository | `app/services`, `app/repositories` | separa regra, consulta e HTTP |
| Adapter | `app/services/storage` | usa Cloudflare R2, simulador de S3 ou disco sem mudar quem chama |
| Strategy com registro | `EMISSORES` em `relatorio_service.py` | tipo novo de laudo entra por registro |
| Injeção de dependência | `Depends`; `configurarModoLeitura` no front | testar sem rede nem provedor de IA |
| Proxy de proteção | `legenda_ia/saneamento.py` | delimita a entrada e limpa a saída da IA |
| Observer | `auditoria_service.py` | auditoria no mesmo commit da gravação |
| Compensação | `_apagar_sem_falhar` na emissão | não deixa arquivo órfão se o banco falhar |
| Trava pessimista e otimista | emissão, visitas; `versao_lida` na legenda | evita corrida e aprovação de texto não visto |
| Problem Details (RFC 7807) | `core/errors.py`; `ApiError` no front | erro uniforme |
| Stale-while-revalidate com lista de permissão | `public/sw.js` | leitura rápida sem guardar dado sensível |

| Recomendado | Problema que resolve | Tarefa |
|---|---|---|
| Policy de emissão por tipo | laudo sair sem foto da não conformidade | T197 |
| Bulkhead (limite de emissões simultâneas) | falta de memória com emissões paralelas | T197 |
| Exclusão após o commit | registro apontar para arquivo já apagado | T195 |
| Trava de sequência em ocorrências | número repetido no laudo | T199 |
| Contexto único de sessão no front | `/auth/me` repetido e saída indevida por oscilação de rede | T206 |
| Emissão assíncrona (pedido e consulta) | só se o tempo medido em produção exigir | fora do MVP |

## 4. Requisitos não funcionais

| RNF | Meta | Situação |
|---|---|---|
| RNF-01 celular | uso a partir de 5,5" | parcial: pouca prova automática (T207) |
| RNF-02 offline | leitura em cache, sem escrita offline (DEC-26) | atendido, com teste no CI |
| RNF-03 fidelidade visual | igual ao modelo do cliente | depende de conferência humana (HT-09) |
| RNF-04 formatos | PDF e DOCX | atendido, exceto ocorrências no RFO (R-36) |
| RNF-05 segurança | login, perfis e isolamento | atendido no código; revisão contínua |
| RNF-06 desempenho | 200 páginas e 150 fotos em menos de 60 s | atendido em notebook: LTIP 19,3 s, RFO 21,1 s, Residencial 24,2 s, Cautelar 34,2 s; não medido em produção |
| RNF-07 objetos | S3 compatível | atendido no código; envio real em produção não testado |
| RNF-08 backup | cópia automática e restauração | não comprovado em produção |

Sem meta definida: disponibilidade, latência, RPO e RTO. Proposta para decisão: RPO de 24 h e RTO de 4 h.

## 5. Rastreabilidade

Rotas relativas a `/api/v1`; lista completa em [openapi.json](../04_backend/openapi/openapi.json). Testes: backend em `04_backend/tests/test_*.py`, E2E em `03_frontend/e2e/*.spec.ts`. "(s)" indica API simulada. A associação foi feita pelo nome dos testes.

| Requisito | Rota | Tela | Teste | Situação |
|---|---|---|---|---|
| RF-01 edificações | `/edificacoes`, `/edificacoes/{id}/documentos` | `/edificacoes` | `edificacoes`; E2E `edificacoes-contratos` | feito; falta abrir o documento (T200) |
| RF-02 contratos | `/contratos`, `/contratos/ler-art` | `/contratos` | `contratos`, `art_leitor`; E2E `art-localizacao` | feito; falta barrar troca de tipo com trabalho feito (T199) |
| RF-03 visitas | `/inspecoes/{id}/visitas`, `/visitas/{id}` | `/inspecoes/visitas` | `visitas`; E2E `rfo` | feito; falta corrigir equipe e medições na tela (T204) |
| RF-04 ocorrências | `/inspecoes/{id}/ocorrencias` | `/inspecoes/ocorrencias` | `ocorrencias_*`; E2E `ltip` | feito; falta GUT no formulário (T205) |
| RF-05 fotos | `/fotos/upload`, `/ocorrencias/{id}/fotos`, `/visitas/{id}/fotos` | visitas e ocorrências | `fotos`; E2E `fotos-upload` | com defeito: fotos não reaparecem ao reabrir (T195, T196) |
| RF-06 emissão | `/inspecoes/{id}/relatorios/{tipo}` | `/inspecoes/relatorio` | `*_pipeline`; E2E `relatorio` (s) | feito; falta validar fotos e E2E real (T197, T198, T207) |
| RF-07, RF-08 indicadores | `/edificacoes/{id}/dashboard` | `/dashboard` | `ocorrencias_dashboard`; E2E `dashboard` | feito; evolução no tempo fora do MVP |
| RF-09 filtros | `/contratos` | `/contratos` | `contratos` | falta período (T199, T205) |
| RF-10 dados mestre | `/sistemas-prediais`, `/gabarito/*` | uso nos formulários | `gabarito` | só leitura; edição depende de decisão |
| RF-11 versões | `/inspecoes/{id}/relatorios` | `/inspecoes/relatorio` | `relatorio_unicidade` | feito |
| RF-12 executoras e NBRs | `/contratos` | `/contratos` | `contratos`, `rfo_art_execucao` | feito |
| RF-13 portal | `/portal/*` | `/portal`, `/portal/documentos` | `portal_*`; E2E `portal` (s) | feito; falta E2E real (T207) |
| RF-14 anotação | `/fotos/upload` | editor de foto | E2E `anotacao-editor-reabrir` | feito; não perder a edição se o envio falhar (T196) |
| RF-15 legenda por IA | `/fotos/{id}/legenda-ia/gerar` | visitas e ocorrências | `legenda_ia_*`; E2E `legenda-*` (s) | feito com provedor simulado |
| RN-03, RN-08 foto da não conformidade | emissão | `/inspecoes/relatorio` | sem teste | **não aplicada** (T197) |
| RN-10, RN-12 sistema ou documento ausente | emissão | `/inspecoes/relatorio` | parcial | falta avisar (T197) |
| RN-14 isolamento do cliente | `/portal/*` | `/portal` | `portal_cliente`, `rbac_portal` | feito |
| RN-16 a RN-18 aprovação e perfis | `/fotos/{id}`, emissão | todas | `legenda_ia_aprovacao*`, `rbac_*` | feito |

## 6. Limite do MVP

**Dentro:** contas e perfis; edificação, contrato e inspeção; visitas e ocorrências; fotos com anotação; classificação CMM/GUT; conteúdo, emissão e versões dos cinco tipos (RFO, LTIP, RFIP, Vistoria Cautelar e Vistoria Residencial) em PDF e DOCX; portal; painel básico; auditoria; backup; legenda por IA opcional, sem dado real até haver provedor aprovado.

**Fora:** aplicativo nativo, integração com o CREA, ICP-Brasil, financeiro, Power BI, escrita offline, calendário de reinspeção, autocadastro no portal, tipos novos de laudo, laudo judicial, fila com worker e evolução de indicadores no tempo.

**Depende do cliente**

| O que falta | Até lá |
|---|---|
| respostas de [DUVIDAS.md](DUVIDAS.md) (D-01 a D-20) | manter o comportamento atual |
| confirmar os modelos vigentes (HT-02) | usar os que já temos |
| conferência visual e homologação (HT-09) | tratar como não homologado |

**Depende do dono do produto**

| Decisão | Até lá (reversível) |
|---|---|
| ocorrências no RFO (R-36) | avisar na emissão, sem mudar o modelo |
| estados de contrato, inspeção e relatório (D-07) e equipe por contrato (D-08) | manter como está |
| edição dos dados mestre (RF-10) | carga por seed |
| remoção de foto aprovada (DEC-69) | manter a regra atual |
| provedores de IA (DEC-49) e de e-mail | IA simulada; senha provisória entregue pelo auditor |
| metas de RPO e RTO | proposta da seção 4 |

## 7. Estratégia de testes

Último CI verde consultado em detalhe (2026-12-27): 1278 testes do backend passaram, 2 foram pulados e 3 são falhas esperadas; 82 testes E2E passaram. A cobertura ainda não é medida.

| Nível | Critério de aceite |
|---|---|
| Unitário (back e front) | 100% passando no CI, com lint bloqueante |
| Cobertura | medir, travar o valor como piso; alvo proposto de 80% em `app/services` e `app/api` |
| Integração | nenhum teste pulado; rota de escrita com caso de sucesso, 401/403 e 422 |
| Migrations | banco vazio até o fim, uma única head e `alembic check` sem diferença |
| Contrato | `openapi.json` versionado igual ao gerado |
| Segurança | rotas testadas por perfil; Trivy sem falha HIGH ou CRITICAL corrigível |
| PDF e DOCX | os cinco tipos emitidos pela API com gerador e armazenamento reais |
| E2E | RFO e LTIP até baixar os arquivos e o cliente baixando pelo portal, sem simulação |
| Celular | visita, ocorrência e foto em tela de 5,5", sem rolagem horizontal |
| Desempenho | meta do RNF-06 no ambiente de produção (depende de pessoa) |
| Backup | restauração em banco descartável com contagens iguais (depende de pessoa) |
| Pós-deploy | API respondendo com a versão publicada em até 20 min |

## 8. Lacunas do MVP

Cada lacuna que depende só de código, teste ou documentação tem uma tarefa no [BACKLOG.md](../BACKLOG.md).

| Tarefa | Lacuna | Gravidade |
|---|---|---|
| T195, T196 | fotos não reaparecem e miniaturas ficam vazias; edição perdida se o envio falhar | alta |
| T197, T198 | emissão sem foto da não conformidade e sem avisos de omissão; sem limite de simultâneas | alta |
| T199 | numeração de ocorrência, troca de tipo, média GUT, índices e filtro por período | média |
| T200 | documento técnico não pode ser aberto | média |
| T201 | auditoria e exportação incompletas | média |
| T202 | prontidão da API, logs e volta de versão após migration | alta |
| T203 | CI: verificações que não bloqueiam ou não rodam | média |
| T204 | equipe e medições sem correção na tela; texto não salvo se perde | alta |
| T205 | GUT sem campo; falhas silenciosas em listas | alta |
| T206 | cache mostra lista antiga; atalhos quebrados; sessão | alta |
| T207 | nenhum teste emite um relatório de ponta a ponta | alta |
| T208 | identificação fixa no template do LTIP | alta |
| T209 | dependências do backend sem versão travada | média |
| T210 | documentos desatualizados | média |
