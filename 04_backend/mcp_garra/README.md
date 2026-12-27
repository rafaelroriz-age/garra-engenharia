# MCP do Garra

Servidor MCP que expõe a API do site a assistentes de IA. É cliente fino de `/api/v1`: regra de negócio, RBAC e escopo do token ficam no backend.

## Hospedado (produção)

Vai junto com o backend: `POST https://<backend>/mcp` (HTTP streamável, sem estado), montado em `app/main.py` por `mcp_garra.montagem`. Sem `Authorization: Bearer` responde 401; o token é repassado às chamadas internas da API (em processo, sem rede).

1. Um auditor cria um token: `POST /api/v1/tokens` ou tela Conexão MCP (escopo `leitura` só consulta; `sugestao` consulta e registra sugestões; `escrita` libera todas as ferramentas de escrita, mas nunca criar/revogar tokens). O valor `garra_pat_...` aparece uma vez.
2. No cliente MCP: URL `https://<backend>/mcp` + cabeçalho `Authorization: Bearer garra_pat_...`.
   Claude (site e aplicativo): Conectores > adicionar conector personalizado > cole a URL > chave de API, enviada como `Authorization: Bearer`.
   Claude Code: `claude mcp add --transport http garra https://<backend>/mcp --header "Authorization: Bearer garra_pat_..."`.

## Local (stdio)

`pip install -r 04_backend/mcp_garra/requirements.txt` e, de `04_backend/`, `python -m mcp_garra.server` com `GARRA_API_URL` e `GARRA_API_TOKEN` (ver `.mcp.json` na raiz).

## Ferramentas

Leitura: edificações (listar, obter, dashboard), contratos, responsáveis, inspeção, visita, ocorrências, conteúdo e relatórios emitidos, URL de download, gabarito.
Sugestões sobre o sistema: listar_sugestoes, registrar_sugestao (escopo `sugestao` ou `escrita`) e responder_sugestao (auditor, escopo `escrita`).
Escrita (exige token com escopo `escrita`): criar_visita, criar_ocorrencia, atualizar_ocorrencia, emitir_relatorio.
Testes: `tests/test_mcp_hospedado.py` e `tests/test_sugestoes.py`.
