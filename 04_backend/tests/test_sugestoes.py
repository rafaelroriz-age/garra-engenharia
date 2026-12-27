"""Sugestões do cliente: API, isolamento por perfil, escopo `sugestao` do token e ferramentas MCP."""
import json
import uuid

import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import EventoAuditoria, Sugestao, TokenAcesso, Usuario

client = TestClient(app)
ROTA = "/api/v1/sugestoes"
CORPO = {"titulo": "Botão de exportar", "descricao": "Quero exportar a lista em Excel.", "categoria": "funcionalidade"}


@pytest_asyncio.fixture
async def usuarios():
    async with AsyncSessionLocal() as db:
        criados = {
            role: Usuario(
                nome=f"Sugestão {role}",
                email=f"sugestao-{role}-{uuid.uuid4()}@garra.com",
                senha_hash=hash_password("senha-forte-123"),
                ativo=True,
                role=role,
            )
            for role in ("auditor", "auxiliar", "cliente")
        }
        db.add_all(criados.values())
        await db.commit()
        yield criados
        ids = [u.id for u in criados.values()]
        await db.execute(delete(EventoAuditoria).where(EventoAuditoria.usuario_id.in_(ids)))
        await db.execute(delete(Sugestao).where(Sugestao.autor_id.in_(ids)))
        await db.execute(delete(TokenAcesso).where(TokenAcesso.usuario_id.in_(ids)))
        await db.execute(delete(Usuario).where(Usuario.id.in_(ids)))
        await db.commit()


def _jwt(usuario: Usuario) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=str(usuario.id))}"}


def _token(auditor: Usuario, dono: Usuario, escopo: str) -> dict[str, str]:
    resposta = client.post(
        "/api/v1/tokens",
        json={"usuario_id": str(dono.id), "nome": "Claude do cliente", "escopo": escopo},
        headers=_jwt(auditor),
    )
    assert resposta.status_code == 201, resposta.text
    return {"Authorization": f"Bearer {resposta.json()['token']}"}


async def test_cliente_cria_e_so_ve_as_proprias(usuarios):
    criada = client.post(ROTA, json=CORPO, headers=_jwt(usuarios["cliente"]))
    assert criada.status_code == 201, criada.text
    corpo = criada.json()
    assert (corpo["status"], corpo["origem"], corpo["token_nome"]) == ("nova", "web", None)
    assert corpo["autor_nome"] == "Sugestão cliente"

    assert [s["id"] for s in client.get(ROTA, headers=_jwt(usuarios["cliente"])).json()["items"]] == [corpo["id"]]
    assert client.get(ROTA, headers=_jwt(usuarios["auxiliar"])).json()["total"] == 0
    assert client.get(f"{ROTA}/{corpo['id']}", headers=_jwt(usuarios["auxiliar"])).status_code == 404
    todas = client.get(ROTA, params={"page_size": 100}, headers=_jwt(usuarios["auditor"])).json()["items"]
    assert corpo["id"] in [s["id"] for s in todas]


async def test_so_auditor_atualiza_e_a_mudanca_fica_na_auditoria(usuarios):
    criada = client.post(ROTA, json=CORPO, headers=_jwt(usuarios["cliente"])).json()
    url = f"{ROTA}/{criada['id']}"
    assert client.put(url, json={"status": "concluida"}, headers=_jwt(usuarios["cliente"])).status_code == 403

    atualizada = client.put(
        url, json={"status": "planejada", "resposta": "Entra em janeiro."}, headers=_jwt(usuarios["auditor"])
    )
    assert atualizada.status_code == 200, atualizada.text
    assert atualizada.json()["resposta"] == "Entra em janeiro."
    # Só o status: a resposta fica.
    so_status = client.put(url, json={"status": "concluida"}, headers=_jwt(usuarios["auditor"])).json()
    assert (so_status["status"], so_status["resposta"]) == ("concluida", "Entra em janeiro.")

    async with AsyncSessionLocal() as db:
        eventos = list(
            await db.scalars(
                select(EventoAuditoria)
                .where(EventoAuditoria.entidade_id == uuid.UUID(criada["id"]))
                .order_by(EventoAuditoria.ocorrido_em)
            )
        )
    assert [e.alteracoes["status"] for e in eventos] == [["nova", "planejada"], ["planejada", "concluida"]]


async def test_valida_entrada_e_exige_login(usuarios):
    assert client.post(ROTA, json=CORPO).status_code == 401
    headers = _jwt(usuarios["cliente"])
    for invalido in ({"titulo": "  "}, {"descricao": ""}, {"categoria": "outra"}, {"titulo": "x" * 151}):
        assert client.post(ROTA, json={**CORPO, **invalido}, headers=headers).status_code == 422, invalido


async def test_escopo_sugestao_le_e_registra_mas_nao_altera_mais_nada(usuarios):
    auditor = usuarios["auditor"]
    headers = _token(auditor, auditor, "sugestao")
    assert client.get("/api/v1/edificacoes", headers=headers).status_code == 200

    criada = client.post(ROTA, json=CORPO, headers=headers)
    assert criada.status_code == 201, criada.text
    assert (criada.json()["origem"], criada.json()["token_nome"]) == ("mcp", "Claude do cliente")

    for resposta in (
        client.put(f"{ROTA}/{criada.json()['id']}", json={"status": "concluida"}, headers=headers),
        client.post("/api/v1/edificacoes", json={"nome": "X", "endereco": "Y"}, headers=headers),
        client.post("/api/v1/tokens", json={"usuario_id": str(auditor.id), "nome": "filho"}, headers=headers),
    ):
        assert resposta.status_code == 403, resposta.text
        assert resposta.json()["type"].endswith("/escopo-insuficiente")

    leitura = _token(auditor, auditor, "leitura")
    assert client.post(ROTA, json=CORPO, headers=leitura).status_code == 403


async def test_mcp_registra_e_lista_sugestao(usuarios):
    headers = {
        **_token(usuarios["auditor"], usuarios["cliente"], "sugestao"),
        "Accept": "application/json, text/event-stream",
    }

    def chamar(cliente: TestClient, nome: str, argumentos: dict) -> dict:
        corpo = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": nome, "arguments": argumentos}}
        resultado = cliente.post("/mcp", json=corpo, headers=headers).json()["result"]
        assert not resultado.get("isError"), resultado
        return json.loads(resultado["content"][0]["text"])

    with TestClient(app) as cliente:
        criada = chamar(cliente, "registrar_sugestao", {**CORPO, "tela": "Contratos"})
        assert (criada["origem"], criada["tela"]) == ("mcp", "Contratos")
        listadas = chamar(cliente, "listar_sugestoes", {})
        assert [s["id"] for s in listadas["items"]] == [criada["id"]]

        ferramentas = cliente.post(
            "/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, headers=headers
        ).json()["result"]["tools"]
        leitura = {f["name"]: f["annotations"]["readOnlyHint"] for f in ferramentas}
        assert leitura["listar_sugestoes"] is True
        assert leitura["registrar_sugestao"] is False
        assert leitura["emitir_relatorio"] is False
