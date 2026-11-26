"""R-33: o conftest força o provedor de IA fake, mesmo com `.env`/ambiente apontando para deepseek.

O teste roda o conftest num subprocesso com `LEGENDA_IA_PROVEDOR=deepseek` e uma chave
fictícia no ambiente. Não há chamada à DeepSeek e a chave nunca é impressa: o subprocesso
só devolve o nome do provedor e se existe uma chave utilizável.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]

CHAVE_FICTICIA = "chave-ficticia-somente-teste-nao-e-real"

SCRIPT = """
import json
import tests.conftest  # noqa: F401  (executa a neutralização do provedor)
from app.core.config import get_settings

s = get_settings()
chave = s.deepseek_api_key.get_secret_value().strip() if s.deepseek_api_key else ""
print(json.dumps({"provedor": s.legenda_ia_provedor, "chave_utilizavel": bool(chave)}))
"""


def _rodar_conftest_com_deepseek() -> dict:
    ambiente = dict(os.environ)
    ambiente["LEGENDA_IA_PROVEDOR"] = "deepseek"
    ambiente["DEEPSEEK_API_KEY"] = CHAVE_FICTICIA
    resultado = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        cwd=BACKEND,
        env=ambiente,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert resultado.returncode == 0, resultado.stderr[-2000:]
    return json.loads(resultado.stdout.strip().splitlines()[-1])


def test_conftest_forca_provedor_fake_mesmo_com_deepseek_no_ambiente():
    dados = _rodar_conftest_com_deepseek()

    assert dados["provedor"] == "fake"


def test_conftest_neutraliza_chave_deepseek():
    dados = _rodar_conftest_com_deepseek()

    assert dados["chave_utilizavel"] is False
