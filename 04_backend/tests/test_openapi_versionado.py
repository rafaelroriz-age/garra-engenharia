"""Teste de deriva do contrato OpenAPI versionado (GT185).

O arquivo `04_backend/openapi/openapi.json` é o contrato publicado no repositório. Ele deve
bater com o esquema gerado pela aplicação. Quando a API muda, este teste falha e indica o
comando para regenerar o arquivo.
"""
import json
from pathlib import Path

from app.scripts.exportar_openapi import CAMINHO_SAIDA, gerar_esquema, serializar

MENSAGEM_DERIVA = (
    "openapi/openapi.json diverge do esquema gerado pela aplicação. "
    "Se a mudança na API é intencional, rode python -m app.scripts.exportar_openapi "
    "a partir de 04_backend e versione o arquivo atualizado."
)


def test_contrato_versionado_existe():
    assert CAMINHO_SAIDA.is_file(), (
        f"{CAMINHO_SAIDA} não existe. Rode python -m app.scripts.exportar_openapi "
        "a partir de 04_backend."
    )


def test_contrato_versionado_bate_com_a_aplicacao():
    gerado = serializar(gerar_esquema())
    versionado = Path(CAMINHO_SAIDA).read_text(encoding="utf-8")
    assert versionado == gerado, MENSAGEM_DERIVA


def test_contrato_versionado_e_openapi_3():
    esquema = json.loads(Path(CAMINHO_SAIDA).read_text(encoding="utf-8"))
    assert esquema["openapi"].startswith("3."), esquema.get("openapi")
    assert esquema["paths"], "o contrato não tem nenhum caminho"
