"""Servidor MCP do site Garra Engenharia.

É um cliente fino da API REST (`/api/v1`): toda regra de negócio, RBAC e escopo de token
continuam no backend. Autentica com um token de acesso pessoal (`garra_pat_...`, GT183), criado
em `POST /api/v1/tokens` por um auditor. Com escopo `leitura` as ferramentas de escrita
recebem 403 da API, então o escopo do token é o interruptor de segurança.

Dois modos:
  * Hospedado (deploy): montado no próprio backend em `POST /mcp` (HTTP streamável, sem estado).
    O `Authorization: Bearer` da requisição MCP é repassado às chamadas internas da API, que
    rodam em processo (ASGI), sem rede. Ver `mcp_garra.montagem`.
  * Local (stdio): `python -m mcp_garra.server` com `GARRA_API_URL` (padrão
    http://localhost:8000) e `GARRA_API_TOKEN`.
"""
from __future__ import annotations

import json
import os
from typing import Any, Literal

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

API_URL = os.environ.get("GARRA_API_URL", "http://localhost:8000").rstrip("/")
TIMEOUT = float(os.environ.get("GARRA_API_TIMEOUT", "30"))

# Anotações MCP: o cliente (Claude) usa para saber quais ferramentas pedem confirmação.
_LEITURA = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
_ESCRITA = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)

TipoServico = Literal["RFO", "LTIP", "RFIP", "VISTORIA_CAUTELAR", "VISTORIA_RESIDENCIAL"]

mcp = FastMCP(
    "garra",
    stateless_http=True,
    json_response=True,
    streamable_http_path="/mcp",
    # A autenticação é o Bearer exigido em `montagem`; a proteção por Host só atrapalharia no Render.
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    instructions=(
        "Acesso ao site Garra Engenharia (inspeção predial): edificações, contratos, inspeções, "
        "visitas, ocorrências (CMM/GUT) e relatórios. Comece por listar_edificacoes; os ids são UUID. "
        "Ferramentas de escrita só funcionam se o token tiver escopo de escrita. "
        "Quando o usuário pedir uma melhoria, ajuste ou correção no próprio sistema, use listar_sugestoes e "
        "registrar_sugestao (basta token com permissão de sugestão)."
    ),
)


# App FastAPI do próprio backend, quando hospedado (definido por `montagem.instalar`).
_app_asgi: Any = None


def vincular_app(app: Any) -> None:
    global _app_asgi
    _app_asgi = app


def _requisicao_mcp() -> Any:
    """Requisição HTTP que trouxe a chamada MCP (None no modo stdio ou fora de uma chamada)."""
    try:
        return mcp.get_context().request_context.request
    except Exception:
        return None


def _cliente_e_headers() -> tuple[httpx.AsyncClient, dict[str, str]]:
    requisicao = _requisicao_mcp()
    if requisicao is not None and _app_asgi is not None:
        auth = requisicao.headers.get("authorization")
        if not auth:
            raise RuntimeError("Faltou o cabeçalho Authorization: Bearer <token de acesso do Garra>.")
        cliente = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=_app_asgi), base_url="http://garra.interno", timeout=TIMEOUT
        )
        return cliente, {"Authorization": auth}
    token = os.environ.get("GARRA_API_TOKEN")
    if not token:
        raise RuntimeError("Defina GARRA_API_TOKEN com um token de acesso pessoal do Garra (garra_pat_...).")
    return httpx.AsyncClient(base_url=API_URL, timeout=TIMEOUT), {"Authorization": f"Bearer {token}"}


async def _chamar(metodo: str, caminho: str, *, params: dict | None = None, corpo: Any = None) -> str:
    params = {k: v for k, v in (params or {}).items() if v is not None}
    cliente, headers = _cliente_e_headers()
    async with cliente:
        resp = await cliente.request(metodo, caminho, params=params, json=corpo, headers=headers)
    try:
        dados = resp.json()
    except ValueError:
        dados = resp.text
    if resp.is_error:
        detalhe = dados.get("detail") if isinstance(dados, dict) else dados
        raise RuntimeError(f"API Garra respondeu {resp.status_code}: {detalhe}")
    return json.dumps(dados, ensure_ascii=False, indent=2, default=str)


# ---------- leitura: cadastros ----------

@mcp.tool(annotations=_LEITURA)
async def listar_edificacoes(
    nome: str | None = None, endereco: str | None = None, page: int = 1, page_size: int = 20
) -> str:
    """Lista edificações (paginado), com filtro opcional por nome e/ou endereço."""
    return await _chamar("GET", "/api/v1/edificacoes", params=dict(nome=nome, endereco=endereco, page=page, page_size=page_size))


@mcp.tool(annotations=_LEITURA)
async def obter_edificacao(edificacao_id: str) -> str:
    """Detalhe de uma edificação, com seus contratos."""
    return await _chamar("GET", f"/api/v1/edificacoes/{edificacao_id}")


@mcp.tool(annotations=_LEITURA)
async def dashboard_edificacao(edificacao_id: str) -> str:
    """Dashboard de saúde da edificação (indicadores de anomalias e risco)."""
    return await _chamar("GET", f"/api/v1/edificacoes/{edificacao_id}/dashboard")


@mcp.tool(annotations=_LEITURA)
async def listar_contratos(
    edificacao_id: str | None = None,
    tipo_servico: TipoServico | None = None,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> str:
    """Lista contratos (paginado), filtráveis por edificação, tipo de serviço e status."""
    return await _chamar(
        "GET", "/api/v1/contratos",
        params=dict(edificacao_id=edificacao_id, tipo_servico=tipo_servico, status=status, page=page, page_size=page_size),
    )


@mcp.tool(annotations=_LEITURA)
async def obter_contrato(contrato_id: str) -> str:
    """Detalhe de um contrato."""
    return await _chamar("GET", f"/api/v1/contratos/{contrato_id}")


@mcp.tool(annotations=_LEITURA)
async def listar_responsaveis(page: int = 1, page_size: int = 20) -> str:
    """Lista responsáveis técnicos e contatos cadastrados."""
    return await _chamar("GET", "/api/v1/responsaveis", params=dict(page=page, page_size=page_size))


# ---------- leitura: inspeção em campo ----------

@mcp.tool(annotations=_LEITURA)
async def obter_inspecao(inspecao_id: str) -> str:
    """Detalhe de uma inspeção, com suas visitas."""
    return await _chamar("GET", f"/api/v1/inspecoes/{inspecao_id}")


@mcp.tool(annotations=_LEITURA)
async def obter_visita(visita_id: str) -> str:
    """Detalhe de uma visita."""
    return await _chamar("GET", f"/api/v1/visitas/{visita_id}")


@mcp.tool(annotations=_LEITURA)
async def listar_ocorrencias(inspecao_id: str) -> str:
    """Lista as ocorrências (anomalias) de uma inspeção, com grau de risco CMM e notas GUT."""
    return await _chamar("GET", f"/api/v1/inspecoes/{inspecao_id}/ocorrencias")


@mcp.tool(annotations=_LEITURA)
async def obter_ocorrencia(ocorrencia_id: str) -> str:
    """Detalhe de uma ocorrência."""
    return await _chamar("GET", f"/api/v1/ocorrencias/{ocorrencia_id}")


@mcp.tool(annotations=_LEITURA)
async def obter_conteudo_relatorio(inspecao_id: str, tipo: TipoServico) -> str:
    """Texto/conteúdo editável do relatório de um tipo (RFO, LTIP, ...) da inspeção."""
    return await _chamar("GET", f"/api/v1/inspecoes/{inspecao_id}/conteudo/{tipo}")


@mcp.tool(annotations=_LEITURA)
async def listar_relatorios(inspecao_id: str) -> str:
    """Lista as versões de relatório já emitidas para a inspeção."""
    return await _chamar("GET", f"/api/v1/inspecoes/{inspecao_id}/relatorios")


@mcp.tool(annotations=_LEITURA)
async def url_download_relatorio(inspecao_id: str, relatorio_id: str, formato: Literal["pdf", "docx"] = "pdf") -> str:
    """URL pré-assinada (temporária) para baixar um relatório emitido."""
    return await _chamar("GET", f"/api/v1/inspecoes/{inspecao_id}/relatorios/{relatorio_id}/download/{formato}")


# ---------- leitura: gabarito ----------

@mcp.tool(annotations=_LEITURA)
async def gabarito(
    tipo: Literal["sistemas-prediais", "tipos-anomalia", "tipos-falha", "localizacoes"],
) -> str:
    """Listas de referência usadas nas ocorrências (sistemas prediais, tipos de anomalia/falha, localizações)."""
    caminho = "/api/v1/sistemas-prediais" if tipo == "sistemas-prediais" else f"/api/v1/gabarito/{tipo}"
    return await _chamar("GET", caminho)


# ---------- sugestões do cliente sobre o sistema ----------

@mcp.tool(annotations=_ESCRITA)
async def registrar_sugestao(
    titulo: str,
    descricao: str,
    categoria: Literal["funcionalidade", "ajuste", "erro", "duvida", "outro"] = "ajuste",
    tela: str | None = None,
) -> str:
    """Registra para a equipe de desenvolvimento uma sugestão, pedido de ajuste, erro ou dúvida sobre o sistema Garra.

    Use quando o usuário quiser mudar algo no sistema (não nos dados de um laudo). `titulo` resume em até
    150 caracteres; `descricao` diz o que acontece hoje, o que ele espera e um exemplo; `tela` é o nome da
    tela, se houver. Confirme o texto com o usuário antes de registrar e não inclua dados pessoais de terceiros.
    Exige token com permissão de sugestão ou de escrita.
    """
    corpo = {"titulo": titulo, "descricao": descricao, "categoria": categoria, "tela": tela}
    return await _chamar("POST", "/api/v1/sugestoes", corpo=corpo)


@mcp.tool(annotations=_LEITURA)
async def listar_sugestoes(
    status: Literal["nova", "em_analise", "planejada", "em_desenvolvimento", "concluida", "recusada"] | None = None,
    categoria: Literal["funcionalidade", "ajuste", "erro", "duvida", "outro"] | None = None,
    page: int = 1,
    page_size: int = 20,
) -> str:
    """Lista as sugestões já registradas, com o andamento (status) e a resposta da equipe. Consulte antes de registrar uma nova, para não repetir."""
    return await _chamar(
        "GET", "/api/v1/sugestoes", params=dict(status=status, categoria=categoria, page=page, page_size=page_size)
    )


# ---------- escrita (exige token com escopo de escrita) ----------

@mcp.tool(annotations=_ESCRITA)
async def criar_visita(inspecao_id: str, data: str, servicos_executados: str, observacoes: str | None = None) -> str:
    """Cria uma visita na inspeção. `data` em ISO (AAAA-MM-DD)."""
    corpo = {"data": data, "servicos_executados": servicos_executados, "observacoes": observacoes}
    return await _chamar("POST", f"/api/v1/inspecoes/{inspecao_id}/visitas", corpo=corpo)


@mcp.tool(annotations=_ESCRITA)
async def criar_ocorrencia(inspecao_id: str, campos: dict[str, Any]) -> str:
    """Cria uma ocorrência. `campos` segue OcorrenciaCreate: obrigatórios sistema_id, situacao, classificacao; opcionais descricao, localizacao, tipo_anomalia, tipo_falha, subsistema_id, grau_risco, gut_gravidade/urgencia/tendencia, prioridade."""
    return await _chamar("POST", f"/api/v1/inspecoes/{inspecao_id}/ocorrencias", corpo={**campos, "inspecao_id": inspecao_id})


@mcp.tool(annotations=_ESCRITA)
async def atualizar_ocorrencia(ocorrencia_id: str, campos: dict[str, Any]) -> str:
    """Atualiza uma ocorrência (mesmos campos de criar_ocorrencia; o backend valida)."""
    return await _chamar("PUT", f"/api/v1/ocorrencias/{ocorrencia_id}", corpo=campos)


@mcp.tool(annotations=_ESCRITA)
async def emitir_relatorio(inspecao_id: str, tipo: TipoServico = "RFO") -> str:
    """Emite o relatório (PDF e DOCX) como nova versão. Gera um registro novo a cada chamada."""
    return await _chamar("POST", f"/api/v1/inspecoes/{inspecao_id}/relatorios/{tipo}")


@mcp.tool(annotations=_ESCRITA)
async def responder_sugestao(
    sugestao_id: str,
    status: Literal["nova", "em_analise", "planejada", "em_desenvolvimento", "concluida", "recusada"] | None = None,
    resposta: str | None = None,
) -> str:
    """Atualiza o andamento de uma sugestão e/ou responde a quem sugeriu (só auditor, token de escrita)."""
    corpo = {k: v for k, v in {"status": status, "resposta": resposta}.items() if v is not None}
    return await _chamar("PUT", f"/api/v1/sugestoes/{sugestao_id}", corpo=corpo)


def main() -> None:
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
