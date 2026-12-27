"""Regras dos Dockerfiles do backend que não podem regredir em silêncio (T191, DEC-60, R-35)."""
import re
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
DOCKERFILES = sorted(BACKEND.glob("Dockerfile*"))
SEGREDO = re.compile(r"(^|[\s/])(\.env(?!\.example)\S*|\S+\.(pem|key|p12|pfx)|id_rsa\S*)(\s|$)", re.IGNORECASE)


def _instrucoes(caminho: Path) -> list[str]:
    """Instruções sem comentários, com as continuações de linha unidas."""
    linhas = [linha for linha in caminho.read_text(encoding="utf-8").splitlines() if not linha.lstrip().startswith("#")]
    return [linha.strip() for linha in re.sub(r"\\\n", " ", "\n".join(linhas)).splitlines() if linha.strip()]


def test_os_dois_dockerfiles_existem():
    assert {d.name for d in DOCKERFILES} >= {"Dockerfile", "Dockerfile.render"}


@pytest.mark.parametrize("dockerfile", DOCKERFILES, ids=lambda d: d.name)
def test_instala_harfbuzz_subset(dockerfile: Path):
    # Sem a biblioteca o WeasyPrint embute a fonte inteira no PDF (R-35).
    assert any(i.startswith("RUN") and "libharfbuzz-subset0" in i for i in _instrucoes(dockerfile))


@pytest.mark.parametrize("dockerfile", DOCKERFILES, ids=lambda d: d.name)
def test_nao_copia_segredo(dockerfile: Path):
    copias = [i for i in _instrucoes(dockerfile) if i.startswith(("COPY", "ADD"))]
    assert copias
    assert not [i for i in copias if SEGREDO.search(i)]


def test_env_fica_fora_do_contexto_de_build():
    # `COPY . .` levaria o .env local para a imagem se o .dockerignore não o excluísse.
    assert ".env" in (BACKEND / ".dockerignore").read_text(encoding="utf-8").split()


@pytest.mark.parametrize("dockerfile", DOCKERFILES, ids=lambda d: d.name)
def test_imagem_base_com_versao_fixa(dockerfile: Path):
    bases = [i.split()[1] for i in _instrucoes(dockerfile) if i.startswith("FROM")]
    assert bases
    for base in bases:
        assert ":" in base and not base.endswith(":latest"), base


def test_producao_roda_o_uvicorn_como_appuser():
    instrucoes = _instrucoes(BACKEND / "Dockerfile.render")
    assert any(i.startswith("RUN") and "useradd" in i and "appuser" in i for i in instrucoes)
    assert instrucoes[-1] == 'CMD ["sh", "/app/render-start.sh"]'
    # A troca de usuário fica no script de partida (T110).
    partida = " ".join(_instrucoes(BACKEND / "render-start.sh"))
    assert re.search(r"setpriv --reuid=appuser --regid=appuser --init-groups\s+uvicorn", partida)
