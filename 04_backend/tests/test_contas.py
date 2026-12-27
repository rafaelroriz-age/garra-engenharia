"""Contas e senha (DEC-77): troca, recuperação por link, gestão de usuários e revogação de acessos."""
import re
import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core import rate_limit
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import EventoAuditoria, Responsavel, TokenSenha, Usuario
from app.services.email import get_enviador_email

_settings = get_settings()
_test_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_Sessao = async_sessionmaker(bind=_test_engine, expire_on_commit=False)


async def _override_get_db():
    async with _Sessao() as session:
        yield session


client = TestClient(app)
SENHA = "senha-forte-123"


class CaixaDeSaida:
    ativo = True

    def __init__(self) -> None:
        self.mensagens: list[dict] = []

    def enviar(self, **mensagem) -> None:
        self.mensagens.append(mensagem)

    def token(self) -> str:
        return re.search(r"#token=([\w-]+)", self.mensagens[-1]["texto"]).group(1)


class SemEnvio(CaixaDeSaida):
    ativo = False


@pytest.fixture
def caixa():
    saida = CaixaDeSaida()
    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_enviador_email] = lambda: saida
    rate_limit.resetar()
    yield saida
    app.dependency_overrides.pop(get_enviador_email, None)
    rate_limit.resetar()


@pytest_asyncio.fixture
async def auditor(caixa):
    marca = uuid.uuid4().hex[:8]
    async with _Sessao() as s:
        usuario = Usuario(
            nome="Auditora Contas", email=f"contas-{marca}@garra.com", senha_hash=hash_password(SENHA), role="auditor"
        )
        s.add(usuario)
        await s.commit()
    yield usuario
    async with _Sessao() as s:
        await s.execute(delete(Responsavel).where(Responsavel.nome.like("Contas %")))
        await s.execute(delete(Usuario).where(Usuario.email.like("contas-%")))
        await s.commit()


def _jwt(usuario: Usuario) -> dict[str, str]:
    token = create_access_token(subject=str(usuario.id), versao=usuario.versao_sessao)
    return {"Authorization": f"Bearer {token}"}


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _email() -> str:
    return f"contas-{uuid.uuid4().hex[:8]}@garra.com"


def _criar(auditor: Usuario, role: str = "auxiliar", **extra) -> dict:
    resposta = client.post(
        "/api/v1/usuarios",
        json={"nome": "Pessoa Nova", "email": _email(), "role": role, **extra},
        headers=_jwt(auditor),
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def _login(email: str, senha: str):
    return client.post("/api/v1/auth/login", json={"email": email, "senha": senha})


def _trocar(token: str, atual: str, nova: str):
    return client.post(
        "/api/v1/auth/trocar-senha", json={"senha_atual": atual, "senha_nova": nova}, headers=_bearer(token)
    )


def _usuario_ativado(auditor: Usuario, role: str = "auxiliar") -> tuple[dict, str]:
    """Usuário que já trocou a senha provisória: `(dados, token)`."""
    novo = _criar(auditor, role)
    provisorio = _login(novo["email"], novo["senha_provisoria"]).json()["access_token"]
    return novo, _trocar(provisorio, novo["senha_provisoria"], SENHA).json()["access_token"]


def test_login_ignora_maiusculas_do_email(auditor):
    assert _login(auditor.email.upper(), SENHA).status_code == 200


def test_senha_provisoria_so_libera_a_troca(auditor):
    novo = _criar(auditor)
    token = _login(novo["email"], novo["senha_provisoria"]).json()["access_token"]

    assert client.get("/api/v1/auth/me", headers=_bearer(token)).json()["trocar_senha"] is True
    bloqueado = client.get("/api/v1/edificacoes", headers=_bearer(token))
    assert bloqueado.status_code == 403
    assert bloqueado.json()["type"].endswith("/troca-de-senha-obrigatoria")

    trocado = _trocar(token, novo["senha_provisoria"], SENHA)
    assert trocado.status_code == 200, trocado.text
    assert client.get("/api/v1/edificacoes", headers=_bearer(trocado.json()["access_token"])).status_code == 200
    # A sessão anterior à troca caiu.
    assert client.get("/api/v1/auth/me", headers=_bearer(token)).status_code == 401


def test_troca_recusa_senha_atual_errada_repetida_curta_ou_longa(auditor):
    token = _login(auditor.email, SENHA).json()["access_token"]
    assert _trocar(token, "errada-errada", "outra-senha-9").json()["type"].endswith("/senha-atual-incorreta")
    assert _trocar(token, SENHA, SENHA).json()["type"].endswith("/senha-repetida")
    assert _trocar(token, SENHA, "curta").status_code == 422
    assert _trocar(token, SENHA, "ç" * 37).status_code == 422  # 74 bytes
    assert client.get("/api/v1/auth/me", headers=_bearer(token)).status_code == 200


def test_token_sem_versao_continua_valendo_ate_a_primeira_troca(auditor):
    antigo = jwt.encode(
        {"sub": str(auditor.id), "exp": datetime.now(UTC) + timedelta(minutes=5)},
        _settings.jwt_secret_key,
        algorithm=_settings.jwt_algorithm,
    )
    assert client.get("/api/v1/auth/me", headers=_bearer(antigo)).status_code == 200
    assert _trocar(antigo, SENHA, "outra-senha-9").status_code == 200
    assert client.get("/api/v1/auth/me", headers=_bearer(antigo)).status_code == 401


def test_recuperacao_por_link_de_uso_unico(auditor, caixa):
    novo, sessao = _usuario_ativado(auditor)
    pat = client.post(
        "/api/v1/tokens", json={"usuario_id": novo["id"], "nome": "MCP"}, headers=_jwt(auditor)
    ).json()["token"]

    pedido = client.post("/api/v1/auth/esqueci-senha", json={"email": novo["email"].upper()})
    assert pedido.status_code == 202
    assert caixa.mensagens[-1]["para"] == novo["email"]
    token = caixa.token()

    dados = {"token": token, "senha_nova": "senha-recuperada-1"}
    assert client.post("/api/v1/auth/redefinir-senha", json=dados).status_code == 200
    assert _login(novo["email"], "senha-recuperada-1").status_code == 200
    assert _login(novo["email"], SENHA).status_code == 401
    assert client.get("/api/v1/auth/me", headers=_bearer(sessao)).status_code == 401
    assert client.get("/api/v1/auth/me", headers=_bearer(pat)).status_code == 401
    assert client.post("/api/v1/auth/redefinir-senha", json=dados).json()["type"].endswith("/link-invalido")


def test_pedido_novo_anula_o_anterior(auditor, caixa):
    client.post("/api/v1/auth/esqueci-senha", json={"email": auditor.email})
    primeiro = caixa.token()
    client.post("/api/v1/auth/esqueci-senha", json={"email": auditor.email})
    nova = {"senha_nova": "senha-recuperada-1"}
    assert client.post("/api/v1/auth/redefinir-senha", json={"token": primeiro, **nova}).status_code == 422
    assert client.post("/api/v1/auth/redefinir-senha", json={"token": caixa.token(), **nova}).status_code == 200


async def test_link_vencido_nao_redefine(auditor, caixa):
    client.post("/api/v1/auth/esqueci-senha", json={"email": auditor.email})
    async with _Sessao() as s:
        await s.execute(
            update(TokenSenha)
            .where(TokenSenha.usuario_id == auditor.id)
            .values(expira_em=datetime.now(UTC) - timedelta(seconds=1))
        )
        await s.commit()
    resposta = client.post(
        "/api/v1/auth/redefinir-senha", json={"token": caixa.token(), "senha_nova": "senha-recuperada-1"}
    )
    assert resposta.status_code == 422


def test_pedido_nao_revela_se_a_conta_existe_e_tem_limite(auditor, caixa):
    existente = client.post("/api/v1/auth/esqueci-senha", json={"email": auditor.email})
    inexistente = client.post("/api/v1/auth/esqueci-senha", json={"email": _email()})
    assert (existente.status_code, existente.json()) == (inexistente.status_code, inexistente.json())
    assert len(caixa.mensagens) == 1
    for _ in range(4):
        client.post("/api/v1/auth/esqueci-senha", json={"email": auditor.email})
    assert client.post("/api/v1/auth/esqueci-senha", json={"email": auditor.email}).status_code == 429


async def test_sem_envio_configurado_nao_cria_link(auditor):
    app.dependency_overrides[get_enviador_email] = lambda: SemEnvio()
    assert client.get("/api/v1/auth/opcoes").json() == {"recuperacao_por_email": False}
    assert client.post("/api/v1/auth/esqueci-senha", json={"email": auditor.email}).status_code == 202
    async with _Sessao() as s:
        total = await s.scalar(
            select(func.count()).select_from(TokenSenha).where(TokenSenha.usuario_id == auditor.id)
        )
    assert total == 0


@pytest.mark.parametrize("role", ["auxiliar", "cliente"])
def test_gestao_de_usuarios_e_so_do_auditor(auditor, role):
    _, token = _usuario_ativado(auditor, role)
    assert client.get("/api/v1/usuarios", headers=_bearer(token)).status_code == 403


def test_desativar_corta_o_acesso_e_reativar_nao_ressuscita_sessao(auditor):
    novo, sessao = _usuario_ativado(auditor)
    base = f"/api/v1/usuarios/{novo['id']}"

    assert client.post(f"{base}/desativar", headers=_jwt(auditor)).json()["ativo"] is False
    assert client.get("/api/v1/auth/me", headers=_bearer(sessao)).status_code == 401
    assert _login(novo["email"], SENHA).status_code == 401
    assert client.post(f"{base}/reativar", headers=_jwt(auditor)).json()["ativo"] is True
    assert client.get("/api/v1/auth/me", headers=_bearer(sessao)).status_code == 401
    assert _login(novo["email"], SENHA).status_code == 200


def test_senha_provisoria_libera_quem_estava_bloqueado(auditor):
    novo, sessao = _usuario_ativado(auditor)
    for _ in range(5):
        _login(novo["email"], "errada")
    assert _login(novo["email"], SENHA).status_code == 429

    resposta = client.post(f"/api/v1/usuarios/{novo['id']}/senha-provisoria", headers=_jwt(auditor))
    assert resposta.status_code == 200, resposta.text
    assert client.get("/api/v1/auth/me", headers=_bearer(sessao)).status_code == 401
    assert _login(novo["email"], resposta.json()["senha_provisoria"]).status_code == 200


def test_auditor_nao_altera_o_proprio_acesso(auditor):
    base = f"/api/v1/usuarios/{auditor.id}"
    for resposta in (
        client.post(f"{base}/desativar", headers=_jwt(auditor)),
        client.post(f"{base}/senha-provisoria", headers=_jwt(auditor)),
        client.put(base, json={"role": "auxiliar"}, headers=_jwt(auditor)),
    ):
        assert resposta.status_code == 422
        assert resposta.json()["type"].endswith("/propria-conta")


def test_email_repetido_com_outra_caixa_e_recusado(auditor):
    novo = _criar(auditor)
    resposta = client.post(
        "/api/v1/usuarios",
        json={"nome": "Outra", "email": novo["email"].upper(), "role": "auxiliar"},
        headers=_jwt(auditor),
    )
    assert resposta.status_code == 409


async def test_vinculo_do_cliente_e_trilha_de_auditoria(auditor):
    async with _Sessao() as s:
        responsavel = Responsavel(nome=f"Contas {uuid.uuid4().hex[:6]}", tipo="sindico")
        s.add(responsavel)
        await s.commit()

    novo = _criar(auditor, "cliente", responsavel_id=str(responsavel.id))
    assert novo["responsavel_id"] == str(responsavel.id)
    # Mudar de perfil desfaz o vínculo.
    mudado = client.put(f"/api/v1/usuarios/{novo['id']}", json={"role": "auxiliar"}, headers=_jwt(auditor))
    assert mudado.status_code == 200, mudado.text
    assert mudado.json()["responsavel_id"] is None

    async with _Sessao() as s:
        eventos = (
            await s.scalars(select(EventoAuditoria).where(EventoAuditoria.entidade_id == uuid.UUID(novo["id"])))
        ).all()
    assert {e.acao for e in eventos} == {"criar", "alterar"}
    assert not any("senha_hash" in e.alteracoes for e in eventos)


def test_smtp_pela_metade_nao_sobe():
    with pytest.raises(ValueError, match="SMTP_HOST"):
        Settings(email_provedor="smtp", smtp_host="", email_remetente="")
