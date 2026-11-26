"""A origem do front publicado é definida uma única vez (R-32).

Um merge que duplica `ORIGEM_FRONT_PRODUCAO` em `app/core/config.py` não acusa conflito no git.
Este teste barra a duplicação na análise do fonte e confere que a origem não repete na lista de CORS.
Complementa `test_cors_render.py`, que já cobre a liberação no Render.
"""

import ast
from pathlib import Path

from app.core import config
from app.core.config import ORIGEM_FRONT_PRODUCAO, Settings

NOME = "ORIGEM_FRONT_PRODUCAO"


def _atribuicoes_de_modulo(fonte: str, nome: str) -> int:
    """Conta as atribuições ao `nome` no nível do módulo (Assign e AnnAssign)."""
    total = 0
    for no in ast.parse(fonte).body:
        if isinstance(no, ast.Assign):
            alvos = no.targets
        elif isinstance(no, ast.AnnAssign):
            alvos = [no.target]
        else:
            continue
        for alvo in alvos:
            total += sum(1 for n in ast.walk(alvo) if isinstance(n, ast.Name) and n.id == nome)
    return total


def test_origem_front_tem_uma_unica_atribuicao_no_modulo():
    fonte = Path(config.__file__).read_text(encoding="utf-8")
    assert _atribuicoes_de_modulo(fonte, NOME) == 1


def test_contagem_detecta_atribuicao_repetida():
    # Prova que a contagem acima pega a duplicação que o merge produziu (Assign + AnnAssign).
    fonte_duplicada = (
        f'{NOME} = "https://a.exemplo"\n'
        f'{NOME}: str = "https://b.exemplo"\n'
        "def f():\n"
        f'    {NOME} = "local"\n'  # dentro de função não conta: não é atribuição de módulo
    )
    assert _atribuicoes_de_modulo(fonte_duplicada, NOME) == 2


def test_origem_aparece_uma_vez_na_lista_de_cors_no_render(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    valor = f"http://localhost:3000, {ORIGEM_FRONT_PRODUCAO}, https://outro.exemplo"
    origens = Settings(_env_file=None, backend_cors_origins=valor).cors_origins_list
    assert origens.count(ORIGEM_FRONT_PRODUCAO) == 1
