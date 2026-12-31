"""Documentos técnicos da edificação: envio e download por URL assinada (T200, DEC-16)."""
import uuid

import pytest
from sqlalchemy import update

from app.api.v1 import edificacoes as edificacoes_api
from app.models import Edificacao
from tests.test_protecoes_mvp import _auth, _Sessao, cenario, client, storage  # noqa: F401


@pytest.fixture(autouse=True)
def _assinatura(storage):  # noqa: F811
    storage.generate_presigned_url = lambda key, expires_in: f"https://storage.exemplo/{key}?e={expires_in}"


def _base(cenario):  # noqa: F811
    return f"/api/v1/edificacoes/{cenario['edificacao']}/documentos"


def _enviar(client, cenario, conteudo=b"conteudo", perfil="aud"):  # noqa: F811
    return client.post(
        _base(cenario), files={"arquivo": ("projeto.pdf", conteudo)}, data={"tipo": "projeto"},
        headers=_auth(cenario[perfil]),
    )


@pytest.mark.parametrize("perfil", ["aud", "aux"])
def test_equipe_recebe_url_assinada_do_documento(client, cenario, storage, perfil):  # noqa: F811
    assert _enviar(client, cenario).status_code == 201
    (chave,) = storage.objetos

    r = client.get(f"{_base(cenario)}/0/download", headers=_auth(cenario[perfil]))

    assert r.status_code == 200, r.text
    assert r.json() == {"url": f"https://storage.exemplo/{chave}?e=900", "expira_em_segundos": 900}


def test_download_exige_login_e_recusa_cliente(client, cenario):  # noqa: F811
    assert _enviar(client, cenario).status_code == 201
    url = f"{_base(cenario)}/0/download"

    assert client.get(url).status_code == 401
    assert client.get(url, headers=_auth(cenario["a"])).status_code == 403


def test_download_de_documento_inexistente(client, cenario, storage):  # noqa: F811
    h = _auth(cenario["aud"])
    assert client.get(f"{_base(cenario)}/0/download", headers=h).status_code == 404
    assert _enviar(client, cenario).status_code == 201
    assert client.get(f"{_base(cenario)}/1/download", headers=h).status_code == 404
    assert client.get(f"{_base(cenario)}/-1/download", headers=h).status_code == 422
    outra = f"/api/v1/edificacoes/{uuid.uuid4()}/documentos/0/download"
    assert client.get(outra, headers=h).status_code == 404
    storage.objetos.clear()  # registro sem o arquivo no storage
    assert client.get(f"{_base(cenario)}/0/download", headers=h).status_code == 404


@pytest.mark.parametrize(
    "chave",
    [
        "relatorios/x/laudo.pdf",
        "edificacoes/00000000-0000-0000-0000-000000000000/documentos/a.pdf",
        "{prefixo}../../../relatorios/laudo.pdf",
        "{prefixo}..",
        None,
    ],
)
async def test_download_recusa_chave_de_fora_da_edificacao(client, cenario, storage, chave):  # noqa: F811
    """A lista pode ser gravada pelo `PUT`: chave alheia não é assinada, mesmo existindo."""
    if chave is not None:
        chave = chave.format(prefixo=f"edificacoes/{cenario['edificacao']}/documentos/")
        storage.objetos[chave] = b"x"
    async with _Sessao() as db:
        await db.execute(
            update(Edificacao)
            .where(Edificacao.id == uuid.UUID(str(cenario["edificacao"])))
            .values(documentos_tecnicos={"itens": [{"nome": "a.pdf", "tipo": "x", "storage_key": chave}]})
        )
        await db.commit()

    r = client.get(f"{_base(cenario)}/0/download", headers=_auth(cenario["aud"]))

    assert r.status_code == 404, r.text


def test_envio_exige_login_e_recusa_arquivo_vazio_ou_grande(client, cenario, storage, monkeypatch):  # noqa: F811
    sem_login = client.post(_base(cenario), files={"arquivo": ("a.pdf", b"x")}, data={"tipo": "projeto"})
    assert sem_login.status_code == 401
    assert _enviar(client, cenario, b"").status_code == 422
    monkeypatch.setattr(edificacoes_api, "_MAX_DOCUMENTO_SIZE_BYTES", 4)
    assert _enviar(client, cenario, b"12345").status_code == 422
    assert not storage.objetos


def test_envio_para_edificacao_inexistente_nao_grava(client, cenario, storage):  # noqa: F811
    r = client.post(
        f"/api/v1/edificacoes/{uuid.uuid4()}/documentos", files={"arquivo": ("a.pdf", b"x")},
        data={"tipo": "projeto"}, headers=_auth(cenario["aud"]),
    )
    assert r.status_code == 404
    assert not storage.objetos
