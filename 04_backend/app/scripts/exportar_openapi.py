"""Exporta o contrato OpenAPI 3 da aplicação para 04_backend/openapi/openapi.json (GT185).

Uso (a partir de 04_backend):

    python -m app.scripts.exportar_openapi

O esquema é gerado por `app.openapi()`, sem banco e sem subir o servidor. Chaves ordenadas
e `ensure_ascii=False` deixam o arquivo estável entre execuções e diffs legíveis.
O teste `tests/test_openapi_versionado.py` falha se o arquivo versionado divergir do gerado.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

# Mesmas variáveis mínimas que tests/conftest.py usa: nenhum provedor de IA real e nenhum
# segredo. Precisam vir antes do import de app.main (que lê as settings).
os.environ.setdefault("LEGENDA_IA_PROVEDOR", "fake")
os.environ.setdefault("DEEPSEEK_API_KEY", "")

CAMINHO_SAIDA = Path(__file__).resolve().parents[2] / "openapi" / "openapi.json"


def gerar_esquema() -> dict:
    """Devolve o esquema OpenAPI gerado pela aplicação, sem I/O de banco."""
    from app.main import app

    return app.openapi()


def serializar(esquema: dict) -> str:
    """Formata o esquema do jeito versionado (indent=2, chaves ordenadas, \\n final)."""
    return json.dumps(esquema, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> None:
    conteudo = serializar(gerar_esquema())
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n" evita CRLF no Windows, para o arquivo bater byte a byte com o gerado em memória.
    with CAMINHO_SAIDA.open("w", encoding="utf-8", newline="\n") as arquivo:
        arquivo.write(conteudo)
    print(f"OpenAPI gravado em {CAMINHO_SAIDA}")


if __name__ == "__main__":
    main()
