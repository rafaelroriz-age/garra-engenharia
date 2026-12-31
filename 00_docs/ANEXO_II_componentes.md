---
title: Anexo II — Registro de componentes e dependências
type: knowledge
status: ativo
owner: Garra Engenharia
related:
  - 00_docs/cliente_sugestoes/analise-lacunas.md
  - 00_docs/DUVIDAS.md
tags: [anexo-ii, dependencias, licencas, componentes]
last_updated: 2026-12-02
---

# Anexo II — Registro de componentes e dependências

Atende ao pedido do cliente (`00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` §3.9; Anexo II do contrato revisado em `01_output-context/Contrato_Revisado_Garra_Software.md`). Pela DEC-09 o arquivo fica em `00_docs/`, não em `/docs`. Origem: A-16 (e A-91, Fabric.js) em `00_docs/cliente_sugestoes/analise-lacunas.md`.

Data da verificação: 2026-12-02. Tarefa GT186.

## Como ler e como foi levantado

- **Backend:** só dependências diretas de `04_backend/requirements.txt`. O arquivo não tem lock: a coluna "Versão" traz a faixa pedida e a versão **instalada no ambiente de verificação** (Python 3.14 do Anaconda da máquina, via `importlib.metadata`). O `04_backend/.venv` não existe neste worktree, então a versão instalada pode diferir da do venv, do CI e da imagem Docker (Python 3.12). A licença vem do campo `License-Expression`/`License` ou, na falta, do classificador `License ::` dos metadados do pacote.
- **Frontend:** versão e licença lidas do `03_frontend/package-lock.json` (lockfileVersion 3; campos `version` e `license` de cada pacote). `node_modules` não existe neste worktree.
- **Imagens Docker:** linhas `FROM` e `image:` lidas nos arquivos. A licença de cada imagem não foi consultada: "não determinado".
- **Custo:** "gratuito" só onde a licença é livre e não há serviço pago envolvido. Software livre não implica ausência de custo de hospedagem; esse custo aparece nos serviços (tabela 4).
- **Risco:** só o que tem evidência no repositório. "—" significa que nenhum risco foi registrado, não que não exista.
- **Finalidade:** deduzida do uso e dos comentários de `requirements.txt` e dos documentos citados.

Reproduzir:

```bash
# Backend (a partir de 04_backend/)
python -I -c "from importlib import metadata as m; print(m.version('fastapi'), m.metadata('fastapi').get('License-Expression'))"
# Frontend (a partir de 03_frontend/)
python -c "import json;p=json.load(open('package-lock.json'))['packages'];print(p['node_modules/next']['version'],p['node_modules/next']['license'])"
```

## 1. Backend (Python)

| Nome | Versão (requirements → instalada) | Licença | Finalidade | Custo | Risco |
|---|---|---|---|---|---|
| fastapi | `>=0.111,<1.0` → 0.162.0 | MIT | API REST (DEC-05) | gratuito | — |
| uvicorn[standard] | `>=0.51.0,<1.0` → 0.54.0 | BSD-3-Clause | Servidor ASGI | gratuito | — |
| sqlalchemy[asyncio] | `>=2.0,<3.0` → 2.0.51 | MIT | ORM | gratuito | — |
| alembic | `>=1.13,<2.0` → 1.20.1 | MIT | Migrations do banco | gratuito | — |
| asyncpg | `>=0.29,<1.0` → 0.32.0 | Apache-2.0 | Driver PostgreSQL assíncrono | gratuito | — |
| pydantic | `>=2.7,<3.0` → 2.13.4 | MIT | Validação de schemas | gratuito | — |
| pydantic-settings | `>=2.3,<3.0` → 2.14.2 | MIT | Configuração por variáveis de ambiente | gratuito | — |
| email-validator | `>=2.1,<3.0` → 2.3.0 | Unlicense | Validação de e-mail | gratuito | — |
| python-jose[cryptography] | `>=3.3,<4.0` → 3.5.0 | MIT | JWT da autenticação | gratuito | — |
| cryptography | `>=42.0,<51.0` → 49.0.0 | Apache-2.0 OR BSD-3-Clause | Cifra do snapshot de leitura, PBKDF2 + AES-256-GCM (DEC-57/T81) | gratuito | — |
| passlib[bcrypt] | `>=1.7.4,<2.0` → 1.7.4 | BSD | Hash de senha | gratuito | `requirements.txt` registra incompatibilidade com bcrypt ≥ 4.1 |
| bcrypt | `>=4.0,<4.1` → 4.0.1 | Apache-2.0 | Algoritmo de hash de senha | gratuito | Versão fixada por incompatibilidade com o passlib (ver acima) |
| boto3 | `>=1.43.56,<2.0` → 1.44.0 | Apache-2.0 | Cliente S3 do storage, Cloudflare R2 (DEC-78) | gratuito (biblioteca; o Cloudflare R2 é contratado à parte) | — |
| weasyprint | `>=69.0` → 70.0 | BSD (classificador do pacote) | PDF a partir de HTML (ADR-13) | gratuito | Sem limite superior de versão no `requirements.txt` |
| docxtpl | `>=0.17,<1.0` → 0.20.2 | LGPL-2.1-only | DOCX a partir de template | gratuito | Licença copyleft (LGPL); o efeito dela sobre a distribuição não foi analisado |
| docxcompose | `>=1.4,<3.0` → 2.2.0 | MIT | Exigida por `docxtpl.new_subdoc()` (listas de fotos por visita, BL-22) | gratuito | Não é dependência declarada do docxtpl; instalada explicitamente |
| jinja2 | `>=3.1,<4.0` → 3.1.6 | BSD (classificador do pacote) | Templates HTML dos relatórios | gratuito | — |
| openpyxl | `>=3.1,<4.0` → 3.1.5 | MIT | Leitura dos `.xlsx`/`.xlsm` originais do cliente (macros nunca executadas) | gratuito | — |
| pdfplumber | `>=0.11,<1.0` → 0.11.10 | MIT (classificador do pacote) | Medir métricas tipográficas dos PDFs do cliente (BL-17) | gratuito | — |
| pypdf | `>=5.0,<7.0` → 6.19.0 | BSD-3-Clause | Leitura/manipulação de PDF | gratuito | — |
| pillow | `>=13.0,<14.0` → 12.3.0 | MIT-CMU | Tratamento de imagens/fotos | gratuito | A versão instalada no ambiente de verificação (12.3.0) está abaixo do mínimo do `requirements.txt` (13.0, que corrige CVEs acusadas pelo Trivy, T114); conferir no venv/imagem |
| python-multipart | `>=0.0.9,<1.0` → 0.0.32 | Apache-2.0 | Upload de arquivos | gratuito | — |
| pytest | `>=9.1.1,<10.0` → 9.2.0 | MIT | Testes (só desenvolvimento) | gratuito | — |
| pytest-asyncio | `>=1.4.1,<1.5` → 1.4.1.post1 | Apache-2.0 | Testes assíncronos (só desenvolvimento) | gratuito | — |
| httpx | `>=0.27,<1.0` → 0.28.1 | BSD-3-Clause | Cliente HTTP (testes e chamadas à API) | gratuito | — |

Observação: `ruff` é usado no checklist de PR (`ruff check .`), mas não está em `requirements.txt`; por isso não consta aqui.

## 2. Frontend (Node)

Versões e licenças do `package-lock.json`.

### dependencies

| Nome | Versão (package.json → lock) | Licença | Finalidade | Custo | Risco |
|---|---|---|---|---|---|
| @radix-ui/react-avatar | ^1.2.2 → 1.2.2 | MIT | Componente de avatar | gratuito | — |
| @radix-ui/react-dialog | ^1.1.23 → 1.1.23 | MIT | Componente de diálogo | gratuito | — |
| @radix-ui/react-separator | ^1.1.11 → 1.1.11 | MIT | Componente separador | gratuito | — |
| @radix-ui/react-slot | ^1.3.0 → 1.3.0 | MIT | Composição de componentes | gratuito | — |
| class-variance-authority | ^0.7.1 → 0.7.1 | Apache-2.0 | Variantes de classes CSS | gratuito | — |
| clsx | ^2.1.1 → 2.1.1 | MIT | Composição de classes CSS | gratuito | — |
| fabric | ^7.4.0 → 7.4.0 | MIT | Canvas de anotação das fotos (DEC-19; A-91 pede o registro) | gratuito | — |
| lucide-react | ^1.25.0 → 1.25.0 | ISC | Ícones | gratuito | — |
| next | 15.5.29 → 15.5.29 | MIT | Framework do frontend; export estático no GitHub Pages (DEC-55) | gratuito | — |
| next-themes | ^0.3.0 → 0.3.0 | MIT | Tema claro/escuro | gratuito | — |
| react | ^18 → 18.3.1 | MIT | Biblioteca de interface | gratuito | — |
| react-dom | ^18 → 18.3.1 | MIT | Renderização React no navegador | gratuito | — |
| tailwind-merge | ^3.6.0 → 3.6.0 | MIT | Mescla de classes Tailwind | gratuito | — |
| tailwindcss-animate | ^1.0.7 → 1.0.7 | MIT | Animações Tailwind | gratuito | — |

### devDependencies

| Nome | Versão (package.json → lock) | Licença | Finalidade | Custo | Risco |
|---|---|---|---|---|---|
| @playwright/test | ^1.48.0 → 1.62.1 | Apache-2.0 | Testes E2E | gratuito | — |
| @types/node | ^20 → 20.19.43 | MIT | Tipos TypeScript | gratuito | — |
| @types/react | ^18 → 18.3.31 | MIT | Tipos TypeScript | gratuito | — |
| @types/react-dom | ^18 → 18.3.7 | MIT | Tipos TypeScript | gratuito | — |
| eslint | ^8 → 8.57.1 | MIT | Lint (`npm run lint`) | gratuito | — |
| eslint-config-next | 15.5.29 → 15.5.29 | MIT | Regras de lint do Next | gratuito | — |
| postcss | ^8 → 8.5.32 | MIT | Processamento CSS (também em `overrides` do `next`) | gratuito | — |
| tailwindcss | ^3.4.1 → 3.4.1 | MIT | CSS utilitário | gratuito | — |
| typescript | ^5 → 5.9.3 | Apache-2.0 | Compilador TypeScript | gratuito | — |

## 3. Imagens Docker

| Imagem | Onde | Versão/tag | Licença | Finalidade | Custo | Risco |
|---|---|---|---|---|---|---|
| `python` | `04_backend/Dockerfile`, `04_backend/Dockerfile.render` | `3.15-slim` | não determinado | Base do backend | não determinado | — |
| `node` | `03_frontend/Dockerfile` | `24-alpine` | não determinado | Base do frontend | não determinado | — |
| `postgres` | `05_infra/docker-compose.yml`, `docker-compose.prod.yml` | `16-alpine` | não determinado | Banco PostgreSQL 16 | não determinado | — |
| `minio/minio` | idem | `latest` | não determinado | Só no compose local; sem uso em produção (DEC-78) | não determinado | Tag `latest` não fixa a versão; MinIO no CI e nas imagens é ação humana pendente (`00_docs/backlog-auto/habilitar-minio.md`) |
| `minio/mc` | idem | `latest` | não determinado | Cliente de linha de comando do MinIO | não determinado | Tag `latest` não fixa a versão |
| `nginx` | `05_infra/docker-compose.prod.yml` | `1.27-alpine` | não determinado | Proxy reverso da VPS | não determinado | — |
| `certbot/certbot` | `05_infra/docker-compose.prod.yml` | `latest` | não determinado | Certificados TLS | não determinado | Tag `latest` não fixa a versão |
| `ghcr.io/<repositório>/backend` | `05_infra/docker-compose.prod.yml` | `${IMAGE_TAG}` (obrigatória) | imagem própria do projeto | Backend publicado no GHCR | — | — |
| `ghcr.io/<repositório>/frontend` | `05_infra/docker-compose.prod.yml` | `${IMAGE_TAG}` | imagem própria do projeto | Frontend publicado no GHCR | — | — |

## 4. Serviços externos citados em decisões

Fonte: `00_docs/projeto/decisoes.md`. Várias dessas decisões constam como "Proposta" (DEC-49, DEC-58, DEC-60) e a escolha do alvo de produção está em aberto; ver `00_docs/DUVIDAS.md`.

| Serviço | Decisão | Finalidade | Licença/termos | Custo (segundo a decisão) | Risco (segundo a decisão) |
|---|---|---|---|---|---|
| GitHub Pages | DEC-55; DEC-57 P3; DEC-60 P1 | Frontend estático (`output: "export"`) | não determinado | DEC-55: fim do custo do web service do frontend; DEC-57: Pages grátis no próprio repositório, que ficou público em 2026-11-17 | Repositório público: na DEC-57 os dados cifrados do snapshot ficam públicos e a proteção é a força da senha da equipe (mínimo 16 caracteres) |
| Render | deploy por branch (DEC-17); aposentado na DEC-57; volta na DEC-60 (proposta) | Backend Docker e PostgreSQL gerenciado | não determinado | DEC-55: o web service do frontend era plano `starter`, pago; DEC-60: "Disco persistente exige plano pago" | DEC-60 registra que "nada foi validado no Render real" |
| Neon | DEC-58 (proposta) | PostgreSQL gerenciado | não determinado | DEC-58: plano gratuito que escala a zero e não expira | Cold start de ~1–2 s após 5 min ocioso; o plano gratuito não substitui backup; dumps com dados pessoais ficam em pasta sincronizada pelo OneDrive |
| DeepSeek Platform API | DEC-49 (proposta) | Legenda das fotos por IA (modelo padrão `deepseek-flash`) | não determinado | Não registrado nas decisões | Provedor fora do Brasil (R-10, R-21); a regex de anonimização não detecta nome de pessoa em texto livre; política de retenção do provedor não definida |
| Cloudflare Tunnel (`cloudflared`) | DEC-57 P2 | Expor a API do PC do dono por URL aleatória | não determinado | DEC-57 declara custo zero no conjunto | URL muda a cada boot; portal do cliente só funciona com o PC ligado |
| Cloudflare R2 | DEC-78 | Fotos, documentos e relatórios de produção | não determinado | Conta do dono; cobrança conforme o plano da Cloudflare | Cópia de segurança do bucket a definir |

Custo da DeepSeek e termos de uso de cada serviço não constam nas decisões lidas e não foram inventados.
