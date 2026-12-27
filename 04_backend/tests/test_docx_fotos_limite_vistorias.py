"""Limite configurável das fotos no DOCX das vistorias (T194, DEC-70). Sem banco e sem rede."""
from pathlib import Path
from types import ModuleType

import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.services.report_generator import (
    ltip_pipeline,
    rfip_pipeline,
    vistoria_cautelar_pipeline,
    vistoria_residencial_pipeline,
)
from tests.test_docx_fotos_reduzidas import _contexto, _fotos_embutidas, _jpeg

VISTORIAS = [vistoria_cautelar_pipeline, vistoria_residencial_pipeline]


def _lado_maior(pipeline: ModuleType, destino: Path) -> int:
    pipeline.gerar_docx(_contexto(pipeline, ["a.jpg"]), {"a.jpg": _jpeg((2000, 1500))}, destino)
    (foto,) = _fotos_embutidas(destino)
    return max(foto.size)


def test_padrao_e_o_limite_dos_outros_laudos():
    assert Settings.model_fields["docx_foto_max_lado_vistorias"].default == ltip_pipeline.LADO_MAX_FOTO_DOCX_PX == 640


@pytest.mark.parametrize("pipeline", VISTORIAS)
@pytest.mark.parametrize("limite", [640, 1260])
def test_vistorias_respeitam_o_limite(pipeline: ModuleType, limite: int, tmp_path: Path, monkeypatch):
    monkeypatch.setattr(get_settings(), "docx_foto_max_lado_vistorias", limite)
    assert _lado_maior(pipeline, tmp_path / "x.docx") == limite


def test_rfip_nao_muda_com_o_limite_das_vistorias(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(get_settings(), "docx_foto_max_lado_vistorias", 1260)
    assert _lado_maior(rfip_pipeline, tmp_path / "x.docx") == 640


@pytest.mark.parametrize("valor", [0, 2001])
def test_valor_fora_da_faixa_e_recusado(valor: int):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, docx_foto_max_lado_vistorias=valor)
