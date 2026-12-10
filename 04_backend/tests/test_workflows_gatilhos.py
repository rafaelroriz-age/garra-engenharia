"""Gatilhos dos workflows de CI -> sync/Pages (DEC-61, DEC-72).

`sync-deploy-branches.yml` e `deploy-pages.yml` disparam por `workflow_run` do workflow
`CI`. O gatilho casa pelo `name:` do workflow de CI; se esse nome divergir do texto em
`workflows:`, o disparo deixa de acontecer em silêncio. Nenhum outro teste cobre isso.

Sem PyYAML nas dependências do backend (DEC: não adicionar dependência sem registro),
os workflows são lidos com um parser mínimo por indentação, limitado às chaves usadas aqui.
"""

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve()
while RAIZ != RAIZ.parent and not (RAIZ / ".github" / "workflows").is_dir():
    RAIZ = RAIZ.parent
WORKFLOWS = RAIZ / ".github" / "workflows"

CI = "ci.yml"
SYNC = "sync-deploy-branches.yml"
PAGES = "deploy-pages.yml"


def _ler(nome: str) -> str:
    return (WORKFLOWS / nome).read_text(encoding="utf-8")


def _linhas_sem_comentario(texto: str) -> list[str]:
    return [re.sub(r"\s+#.*$", "", linha) if not linha.lstrip().startswith("#") else "" for linha in texto.splitlines()]


def _bloco(linhas: list[str], chave_regex: str, indent_pai: int = 0) -> list[str]:
    """Devolve as linhas do bloco iniciado pela chave (indentação > da chave)."""
    for i, linha in enumerate(linhas):
        m = re.match(rf"^(\s*){chave_regex}\s*:", linha)
        if m and len(m.group(1)) >= indent_pai:
            indent = len(m.group(1))
            saida = []
            for prox in linhas[i + 1 :]:
                if prox.strip() == "":
                    saida.append(prox)
                    continue
                if len(prox) - len(prox.lstrip()) <= indent:
                    break
                saida.append(prox)
            return saida
    raise AssertionError(f"chave {chave_regex!r} não encontrada")


def _nome_workflow(texto: str) -> str:
    m = re.search(r"^name:\s*(.+?)\s*$", texto, re.MULTILINE)
    assert m, "workflow sem `name:` de topo"
    return m.group(1).strip().strip("'\"")


def _gatilho_workflow_run(texto: str) -> dict:
    """Extrai `on.workflow_run` (workflows, types, branches) sem depender de PyYAML."""
    linhas = _linhas_sem_comentario(texto)
    on_bloco = _bloco(linhas, r"on")
    wr = _bloco(on_bloco, r"workflow_run")
    conteudo = {}
    for linha in wr:
        m = re.match(r"^\s*(workflows|types|branches)\s*:\s*\[(.*)\]\s*$", linha)
        if m:
            conteudo[m.group(1)] = [x.strip().strip("'\"") for x in m.group(2).split(",") if x.strip()]
    return conteudo


def _tem_chave_em_on(texto: str, chave: str) -> bool:
    on_bloco = _bloco(_linhas_sem_comentario(texto), r"on")
    return any(re.match(rf"^\s*{chave}\s*:", linha) for linha in on_bloco)


@pytest.fixture(scope="module")
def nome_ci() -> str:
    return _nome_workflow(_ler(CI))


def test_nome_do_ci_bate_com_os_gatilhos(nome_ci):
    for arquivo in (SYNC, PAGES):
        gatilho = _gatilho_workflow_run(_ler(arquivo))
        assert gatilho.get("workflows") == [nome_ci], (
            f"{arquivo}: workflow_run.workflows={gatilho.get('workflows')} "
            f"diverge do name do CI ({nome_ci!r}); o gatilho não dispara"
        )


@pytest.mark.parametrize("arquivo", [SYNC, PAGES])
def test_gatilho_so_na_main_e_conclusao_success(arquivo):
    texto = _ler(arquivo)
    gatilho = _gatilho_workflow_run(texto)
    assert gatilho.get("types") == ["completed"], f"{arquivo}: types inesperado {gatilho}"
    assert gatilho.get("branches") == ["main"], f"{arquivo}: branches inesperado {gatilho}"
    assert "github.event.workflow_run.conclusion == 'success'" in texto, (
        f"{arquivo}: falta a condição conclusion == 'success'"
    )
    assert "github.event.workflow_run.event == 'push'" in texto, (
        f"{arquivo}: falta a condição event == 'push'"
    )


@pytest.mark.parametrize("arquivo", [SYNC, PAGES])
def test_workflow_dispatch_presente(arquivo):
    assert _tem_chave_em_on(_ler(arquivo), "workflow_dispatch"), (
        f"{arquivo}: workflow_dispatch removido (saída manual)"
    )


def test_pages_faz_checkout_do_head_sha():
    texto = _ler(PAGES)
    assert "github.event.workflow_run.head_sha" in texto, (
        "deploy-pages.yml deve fazer checkout do head_sha do workflow_run (DEC-72)"
    )
    assert re.search(r"actions/checkout@v\d+", texto), "deploy-pages.yml sem actions/checkout"
