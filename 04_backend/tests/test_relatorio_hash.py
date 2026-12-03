"""GT180: o relatório emitido guarda o SHA-256 do PDF e do DOCX.

Emissão pela rota genérica (fakes de storage e renderizador, como em
`test_relatorios_emissao_generica.py`); o hash gravado deve bater com os bytes lidos
do storage e aparecer na listagem da equipe e no portal. Relatório antigo (sem hash)
aparece com `null`. Exige o PostgreSQL de 05_infra/docker-compose.yml (localhost:5433).
"""
import hashlib
import re

from sqlalchemy import select

from app.models import Relatorio
from tests.test_relatorios_emissao_generica import (  # noqa: F401  (fixtures)
    _auth,
    _TestSessionLocal,
    _url,
    api,
    cenario,
)

_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _sha(conteudo: bytes) -> str:
    return hashlib.sha256(conteudo).hexdigest()


def test_emissao_grava_sha256_que_bate_com_o_storage(api, cenario):  # noqa: F811
    client, storage, _, _ = api
    rfo_id = cenario["rfo_id"]
    auditor = _auth(cenario["usuarios"]["auditor"])

    emitido = client.post(_url(rfo_id, "RFO"), headers=auditor)
    assert emitido.status_code == 201, emitido.text

    lista = client.get(f"/api/v1/inspecoes/{rfo_id}/relatorios", headers=auditor)
    assert lista.status_code == 200, lista.text
    (item,) = lista.json()
    assert _HEX64.match(item["pdf_sha256"])
    assert _HEX64.match(item["docx_sha256"])
    assert item["pdf_sha256"] == _sha(storage.objetos[f"relatorios/{rfo_id}/rfo-v01.pdf"])
    assert item["docx_sha256"] == _sha(storage.objetos[f"relatorios/{rfo_id}/rfo-v01.docx"])
    # Campos existentes preservados.
    assert item["tem_pdf"] is True and item["tem_docx"] is True and item["versao"] == "V01"


def test_portal_expoe_os_mesmos_hashes(api, cenario):  # noqa: F811
    client, storage, _, _ = api
    rfo_id = cenario["rfo_id"]
    assert client.post(_url(rfo_id, "RFO"), headers=_auth(cenario["usuarios"]["auditor"])).status_code == 201

    portal = client.get("/api/v1/portal/relatorios", headers=_auth(cenario["usuarios"]["cliente"]))
    assert portal.status_code == 200, portal.text
    (item,) = [r for r in portal.json() if r["inspecao_id"] == str(rfo_id)]
    assert item["pdf_sha256"] == _sha(storage.objetos[f"relatorios/{rfo_id}/rfo-v01.pdf"])
    assert item["docx_sha256"] == _sha(storage.objetos[f"relatorios/{rfo_id}/rfo-v01.docx"])


async def test_relatorio_antigo_sem_hash_aparece_com_null(api, cenario):  # noqa: F811
    client, _, _, _ = api
    rfo_id = cenario["rfo_id"]
    async with _TestSessionLocal() as s:
        s.add(Relatorio(inspecao_id=rfo_id, versao="V01", tipo="RFO", status="emitido",
                        pdf_key="relatorios/antigo/rfo-v01.pdf", docx_key="relatorios/antigo/rfo-v01.docx"))
        await s.commit()
        antigo = (await s.execute(select(Relatorio).where(Relatorio.inspecao_id == rfo_id))).scalar_one()
        assert antigo.pdf_sha256 is None and antigo.docx_sha256 is None

    auditor = _auth(cenario["usuarios"]["auditor"])
    (item,) = client.get(f"/api/v1/inspecoes/{rfo_id}/relatorios", headers=auditor).json()
    assert item["pdf_sha256"] is None and item["docx_sha256"] is None
    portal = client.get("/api/v1/portal/relatorios", headers=_auth(cenario["usuarios"]["cliente"])).json()
    (p,) = [r for r in portal if r["inspecao_id"] == str(rfo_id)]
    assert p["pdf_sha256"] is None and p["docx_sha256"] is None
