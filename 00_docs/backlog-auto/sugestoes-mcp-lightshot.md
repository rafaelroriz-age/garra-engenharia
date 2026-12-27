# Sugestões do cliente pelo MCP, Ctrl+V e envio em lote de fotos

Data: 2026-12-26 · Pedido do dono: MCP para o cliente sugerir melhorias, Lightshot completo e fechamento das tarefas abertas.

## O que mudou

### Sugestões do cliente
- Tabela `sugestoes` (migration `e9b4c7a2d6f1`, com downgrade) e rotas `/api/v1/sugestoes`.
- Qualquer usuário autenticado registra. O auditor vê todas, muda o andamento e responde; os demais veem só as próprias (sugestão alheia responde 404).
- Tela **Sugestões** no menu da equipe (`/sugestoes`) e no portal (`/portal/sugestoes`).
- Mudança de andamento e resposta entram na trilha de auditoria (GT181).

### MCP
- Ferramentas novas: `registrar_sugestao`, `listar_sugestoes` e `responder_sugestao` (auditor, token de escrita).
- Escopo novo de token, `sugestao`: consulta o que o dono consulta e só grava em `POST /api/v1/sugestoes`. A sugestão guarda `origem = mcp` e o nome do token.
- As ferramentas passaram a declarar `readOnlyHint` e `destructiveHint` (Especificacao_Integracao_Claude.md §4).
- A tela Conexão MCP explica como conectar no Claude (site e aplicativo) com chave de API no cabeçalho `Authorization: Bearer`.

### Lightshot e fotos
- Ctrl+V em qualquer ponto da tela abre o editor com a captura, sem depender da permissão de leitura da área de transferência. Com várias visitas na página, a foto vai para a visita sob o mouse. Colar texto num campo não muda.
- Correção: ao escolher várias imagens, só a primeira era enviada. Agora vão todas, na ordem, com progresso; a falha de uma não interrompe as outras. Uma imagem só continua abrindo o editor.

### Tarefas que estavam prontas fora da `main`
- GT184 (limite de requisições por usuário e token) e T190 (teste dos gatilhos dos workflows) foram integradas.
- T187: `npm audit` zerado. `parse5` foi forçado para 8.1.1 (CVE-2026-133245, HIGH), que passou a barrar o Trivy no CI.
- `pypdf` (leitor da ART em PDF) subiu para 7.2+ (CVE-2026-150312, HIGH).

## Verificação

| Comando | Resultado |
|---|---|
| `alembic upgrade head`, `downgrade -1`, `upgrade head` (PostgreSQL 17 descartável) | ok |
| `pytest` (suíte completa) | executada no CI do PR (o merge só ocorre com ela verde) |
| `ruff check .` | sem erros |
| `npm run lint`, `npm run build`, `npm audit` | sem erros; 0 vulnerabilidades |
| `npx playwright test` (backend real, S3 simulado com moto) | 76 passed |
| `npx playwright test -c playwright.offline.config.ts` | 2 passed |

## O que não entrou

- **OAuth no MCP** (login do próprio usuário em vez de token): Fase 2 da especificação do cliente, depende de termo aditivo.
- **Marcações editáveis depois de salvas** (camada JSON), original da foto preservado, espessura e mover/apagar marcação: dependem da Garra (DUVIDAS.md, análise A-81 e A-82, conflito C-06).
- Dados de clientes consultados pelo assistente passam pelo provedor dele, fora do Brasil. O cliente pede autorização escrita para isso (especificação §6).

## Para o fechamento de lote (00_docs/)

- `status.md` e `backlog-tarefas.md`: registrar as entregas acima.
- `dicionario-de-dados.md`: tabela `sugestoes` e escopo `sugestao`.
