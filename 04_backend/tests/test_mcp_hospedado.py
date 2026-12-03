"""MCP hospedado em `POST /mcp`: exige Bearer, lista as ferramentas e repassa o token à API."""
from fastapi.testclient import TestClient

from app.main import app

_HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


def _rpc(metodo: str, params: dict | None = None, id_: int = 1) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "method": metodo, "params": params or {}}


def _inicializar() -> dict:
    return _rpc(
        "initialize",
        {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "teste", "version": "0"}},
    )


def test_mcp_sem_bearer_da_401():
    with TestClient(app) as client:
        resp = client.post("/mcp", json=_inicializar(), headers=_HEADERS)
    assert resp.status_code == 401
    assert resp.headers["www-authenticate"] == "Bearer"


def test_mcp_lista_ferramentas_e_repassa_token_invalido_a_api():
    headers = {**_HEADERS, "Authorization": "Bearer garra_pat_invalido"}
    with TestClient(app) as client:
        resp = client.post("/mcp", json=_inicializar(), headers=headers)
        assert resp.status_code == 200
        assert resp.json()["result"]["serverInfo"]["name"] == "garra"

        resp = client.post("/mcp", json=_rpc("tools/list", id_=2), headers=headers)
        nomes = {t["name"] for t in resp.json()["result"]["tools"]}
        assert {"listar_edificacoes", "criar_ocorrencia", "emitir_relatorio"} <= nomes

        # a API recebe o mesmo Bearer e recusa (401): o erro volta como erro da ferramenta
        resp = client.post(
            "/mcp",
            json=_rpc("tools/call", {"name": "listar_edificacoes", "arguments": {}}, id_=3),
            headers=headers,
        )
        resultado = resp.json()["result"]
        assert resultado["isError"] is True
        assert "401" in resultado["content"][0]["text"]
