"""Consistência entre `Settings`, os exemplos de ambiente e os compose (T192, DEC-63)."""
import re
from pathlib import Path

import pytest

from app.core.config import Settings

RAIZ = Path(__file__).resolve().parents[2]
INFRA = RAIZ / "05_infra"
EXEMPLOS = [
    RAIZ / "04_backend" / ".env.example",
    INFRA / ".env.example",
    INFRA / ".env.homolog.example",
    INFRA / ".env.render.example",
    INFRA / "local" / ".env.example",
]
COMPOSES = sorted(INFRA.glob("docker-compose*.yml"))

# Campos de Settings que não precisam estar em 04_backend/.env.example.
EXCECOES = {
    "APP_NAME",  # nome fixo do sistema, não muda por ambiente
}
SEGREDOS = re.compile(r"(PASSWORD|SENHA|SECRET|TOKEN|API_KEY)")
# Configurações com nome parecido que não são segredo.
NAO_SEGREDOS = {"JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "SENHA_TOKEN_VALIDADE_MINUTOS"}
MARCA_DE_EXEMPLO = re.compile(r"troque|changeme|defina|gere|exemplo|<.*>", re.IGNORECASE)


def _ids(caminho: Path) -> str:
    return caminho.relative_to(RAIZ).as_posix()


def _variaveis(caminho: Path) -> dict[str, str]:
    texto = caminho.read_text(encoding="utf-8")
    return {nome: valor.strip() for nome, valor in re.findall(r"^([A-Z][A-Z0-9_]*)=(.*)$", texto, re.MULTILINE)}


def test_todo_campo_de_settings_esta_no_env_example():
    campos = {nome.upper() for nome in Settings.model_fields}
    documentadas = set(_variaveis(EXEMPLOS[0]))
    assert campos - documentadas - EXCECOES == set()
    assert EXCECOES <= campos, "exceção que não existe mais em Settings"


def test_rag_desligado_por_padrao_no_codigo():
    assert Settings.model_fields["legenda_ia_rag_ativo"].default is False


@pytest.mark.parametrize("caminho", EXEMPLOS + COMPOSES, ids=_ids)
def test_rag_desligado_nos_exemplos_e_nos_compose(caminho: Path):
    """R-21: ligado, texto de outros clientes iria ao provedor de IA."""
    linhas = [linha for linha in caminho.read_text(encoding="utf-8").splitlines() if not linha.lstrip().startswith("#")]
    for linha in linhas:
        if achado := re.match(r"\s*-?\s*LEGENDA_IA_RAG_ATIVO\s*[=:]\s*(.*)", linha):
            valor = achado.group(1).strip().strip("\"'")
            assert valor in {"false", "${LEGENDA_IA_RAG_ATIVO:-false}"}, linha


def test_rag_declarado_onde_a_equipe_configura():
    assert _variaveis(EXEMPLOS[0])["LEGENDA_IA_RAG_ATIVO"] == "false"
    assert "LEGENDA_IA_RAG_ATIVO: ${LEGENDA_IA_RAG_ATIVO:-false}" in (INFRA / "docker-compose.yml").read_text("utf-8")


@pytest.mark.parametrize("caminho", EXEMPLOS, ids=_ids)
def test_exemplos_sem_segredo_real(caminho: Path):
    suspeitos = [
        nome
        for nome, valor in _variaveis(caminho).items()
        if SEGREDOS.search(nome) and nome not in NAO_SEGREDOS and valor and not MARCA_DE_EXEMPLO.search(valor)
    ]
    assert suspeitos == []
