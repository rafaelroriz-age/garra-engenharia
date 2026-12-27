# ruff: noqa: F811, F401
"""Caracteriza os caminhos de remoção de foto com legenda IA aprovada (T193, DEC-69, R-30).

Registra o comportamento ATUAL, sem julgar se está certo: a decisão de fechar ou aceitar os
caminhos (b) e (c) é do dono. Requer PostgreSQL e storage S3.
"""
from asyncio import run as run_async

from app.models import Foto, Ocorrencia
from tests.test_legenda_ia_endpoints import (
    _gerar,
    _headers,
    _nova_foto,
    _put,
    _Session,
    client,
    criar_foto,
    fake_ia,
    nome_prompt,
    prompt_ativo,
    usuarios,
    vinculos,
)


def _aprovada(usuarios, criar_foto, vinculo="visita"):
    foto_id = _nova_foto(criar_foto, vinculo=vinculo)
    assert _gerar(foto_id, usuarios["auditor"], {"legenda_bruta": "fissura"}).status_code == 200
    resposta = _put(foto_id, usuarios["auditor"], {"aprovar_legenda_ia": True})
    assert resposta.json()["status_validacao_ia"] == "aprovada", resposta.text
    return foto_id


def _remover(foto_id, usuario_id):
    return client.delete(f"/api/v1/fotos/{foto_id}", headers=_headers(usuario_id))


def _no_banco(foto_id) -> Foto | None:
    async def buscar():
        async with _Session() as session:
            return await session.get(Foto, foto_id)

    return run_async(buscar())


def test_a_auxiliar_nao_remove_e_auditor_remove(usuarios, prompt_ativo, fake_ia, criar_foto):
    foto_id = _aprovada(usuarios, criar_foto)

    assert _remover(foto_id, usuarios["auxiliar"]).status_code == 403
    assert _no_banco(foto_id) is not None
    assert _remover(foto_id, usuarios["auditor"]).status_code == 204
    assert _no_banco(foto_id) is None


def test_b_auxiliar_edita_a_legenda_e_depois_remove(usuarios, prompt_ativo, fake_ia, criar_foto):
    foto_id = _aprovada(usuarios, criar_foto)

    editada = _put(foto_id, usuarios["auxiliar"], {"legenda": "Outro texto"})
    assert editada.json()["status_validacao_ia"] == "rascunho"
    assert _remover(foto_id, usuarios["auxiliar"]).status_code == 204
    assert _no_banco(foto_id) is None


def test_c_auxiliar_exclui_a_ocorrencia_e_desvincula_a_foto(usuarios, prompt_ativo, fake_ia, criar_foto, vinculos):
    foto_id = _aprovada(usuarios, criar_foto, vinculo="ocorrencia")

    async def mover_para_ocorrencia_descartavel():
        """A ocorrência de `vinculos` é apagada pela própria fixture; o teste exclui outra."""
        async with _Session() as session:
            base = await session.get(Ocorrencia, vinculos["ocorrencia"])
            nova = Ocorrencia(
                inspecao_id=base.inspecao_id,
                sistema_id=base.sistema_id,
                situacao=base.situacao,
                classificacao=base.classificacao,
                seq_numero=2,
            )
            session.add(nova)
            await session.flush()
            (await session.get(Foto, foto_id)).ocorrencia_id = nova.id
            await session.commit()
            return nova.id

    ocorrencia_id = run_async(mover_para_ocorrencia_descartavel())
    resposta = client.delete(f"/api/v1/ocorrencias/{ocorrencia_id}", headers=_headers(usuarios["auxiliar"]))

    assert resposta.status_code == 204, resposta.text
    foto = _no_banco(foto_id)
    # A foto continua aprovada, mas sem vínculo: sai do laudo sem passar pelo auditor.
    assert foto.status_validacao_ia == "aprovada"
    assert foto.ocorrencia_id is None and foto.visita_id is None
