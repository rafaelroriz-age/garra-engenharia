"""Monta o MCP do Garra dentro do app FastAPI: `POST /mcp` (HTTP streamável, sem estado).

`instalar(app)` registra a rota; `ciclo_de_vida()` precisa envolver o lifespan do app (o gerenciador
de sessões do SDK roda como tarefa em segundo plano). Sem `Authorization: Bearer ...` a rota
responde 401 já na porta; a validação do token (e o RBAC) acontece em cada chamada à API.
"""
from __future__ import annotations

import json
from contextlib import asynccontextmanager

from starlette.routing import Route

from .server import mcp, vincular_app

_CORPO_401 = json.dumps({"detail": "Informe o token de acesso do Garra em Authorization: Bearer."}).encode()


class _ExigirBearer:
    """ASGI (classe, não função: o Starlette trata função como handler de Request) que barra sem Bearer."""

    def __init__(self, app_mcp):
        self.app_mcp = app_mcp

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            auth = dict(scope["headers"]).get(b"authorization", b"")
            if not auth.lower().startswith(b"bearer ") or len(auth) <= 7:
                await send(
                    {
                        "type": "http.response.start",
                        "status": 401,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"www-authenticate", b"Bearer"),
                            (b"content-length", str(len(_CORPO_401)).encode()),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": _CORPO_401})
                return
        await self.app_mcp(scope, receive, send)


class _EndpointMcp:
    """Entrega a requisição ao gerenciador de sessões *atual* (recriado a cada subida do app)."""

    async def __call__(self, scope, receive, send):
        await mcp.session_manager.handle_request(scope, receive, send)


def _novo_gerenciador():
    mcp._session_manager = None  # o SDK só deixa rodar `run()` uma vez por gerenciador
    mcp.streamable_http_app()  # recria o gerenciador (o app Starlette devolvido não é usado)


def instalar(app) -> None:
    vincular_app(app)
    _novo_gerenciador()
    app.router.routes.append(Route("/mcp", endpoint=_ExigirBearer(_EndpointMcp())))


@asynccontextmanager
async def ciclo_de_vida():
    """Liga o gerenciador de sessões do MCP durante a vida do app."""
    _novo_gerenciador()
    async with mcp.session_manager.run():
        yield
