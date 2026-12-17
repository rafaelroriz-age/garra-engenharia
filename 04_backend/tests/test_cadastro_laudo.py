"""Cadastro do imóvel para o laudo (reunião com o cliente, 2026-12): catálogos e validação."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.cadastro_laudo import CODIGOS_TIPOLOGIA_NBR12721, ESTADOS_CONSERVACAO
from app.schemas.contrato import ContratoBase
from app.schemas.edificacao import EdificacaoCreate
from app.schemas.responsavel import ResponsavelCreate


def _edificacao(**extra) -> EdificacaoCreate:
    return EdificacaoCreate(nome="Opus", endereco="Rua A, 1", **extra)


def test_tabela_1_nbr12721_tem_os_projetos_padrao_citados_pelo_cliente():
    for codigo in ("R1-B", "R1-N", "R1-A", "RP1Q", "PIS", "PP-4-B", "R8-N", "R16-N", "R16-A", "CSL-16-A", "GI"):
        assert codigo in CODIGOS_TIPOLOGIA_NBR12721


def test_campos_do_laudo_validos_sao_aceitos_e_normalizados():
    e = _edificacao(
        tipologia_nbr12721=" r16-n ",
        objeto_vistoria="unidade_autonoma",
        unidade_identificacao="  Apartamento 1404 ",
        unidade_pavimento="14º pavimento",
        area_privativa_m2=120.5,
        area_comum_m2=40,
        fracao_ideal=0.0123,
        vagas_garagem=2,
        idade_real_anos=0,
        estado_conservacao="Novo",
        matricula_imovel="123.456",
        regime_incorporacao="Patrimônio de afetação",
        sistemas_vistoriados=[" Pisos ", "Esquadrias", "Pisos", ""],
    )
    assert e.tipologia_nbr12721 == "R16-N"
    assert e.unidade_identificacao == "Apartamento 1404"
    assert e.sistemas_vistoriados == ["Pisos", "Esquadrias"]


def test_campos_vazios_viram_none():
    e = _edificacao(tipologia_nbr12721="", objeto_vistoria=" ", matricula_imovel="  ", sistemas_vistoriados=[])
    assert e.tipologia_nbr12721 is None and e.objeto_vistoria is None
    assert e.matricula_imovel is None and e.sistemas_vistoriados is None


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("tipologia_nbr12721", "R99"),
        ("objeto_vistoria", "garagem"),
        ("estado_conservacao", "Ótimo"),
        ("area_privativa_m2", -1),
        ("fracao_ideal", -0.1),
        ("vagas_garagem", -1),
        ("idade_real_anos", -3),
        ("unidade_pavimento", "x" * 61),
        ("sistemas_vistoriados", ["x" * 121]),
        ("sistemas_vistoriados", [f"S{i}" for i in range(41)]),
    ],
)
def test_valores_invalidos_sao_422(campo, valor):
    with pytest.raises(ValidationError):
        _edificacao(**{campo: valor})


def test_estados_de_conservacao_seguem_heidecke():
    assert ESTADOS_CONSERVACAO[0] == "Novo" and ESTADOS_CONSERVACAO[-1] == "Sem valor"


@pytest.mark.parametrize("nivel,ok", [(None, True), (1, True), (3, True), (0, False), (4, False)])
def test_nivel_de_inspecao_do_contrato(nivel, ok):
    dados = {
        "edificacao_id": "00000000-0000-0000-0000-000000000001",
        "fiscal_id": "00000000-0000-0000-0000-000000000002",
        "numero": "C-1",
        "tipo_servico": "LTIP",
        "status": "ativo",
        "nivel_inspecao": nivel,
    }
    if ok:
        assert ContratoBase(**dados).nivel_inspecao == nivel
    else:
        with pytest.raises(ValidationError):
            ContratoBase(**dados)


def test_rnp_do_responsavel():
    assert ResponsavelCreate(nome="R", tipo="fiscal", rnp="1234567890").rnp == "1234567890"
    with pytest.raises(ValidationError):
        ResponsavelCreate(nome="R", tipo="fiscal", rnp="9" * 31)


def test_endpoint_dos_catalogos():
    from app.main import app

    resp = TestClient(app).get("/api/v1/gabarito/cadastro-laudo")  # sem lifespan: não toca no banco
    assert resp.status_code == 200
    corpo = resp.json()
    assert {t["codigo"] for t in corpo["tipologias_nbr12721"]} == set(CODIGOS_TIPOLOGIA_NBR12721)
    assert [n["nivel"] for n in corpo["niveis_inspecao"]] == [1, 2, 3]
    assert "area_comum" in {o["codigo"] for o in corpo["objetos_vistoria"]}
