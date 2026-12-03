"""Testes do seed do prompt compacto de `legenda_foto` (BL-34, IA-02), sem banco.

O `prompt_ia_service` é substituído por um repositório em memória e o engine do `main` por um
falso: nenhum teste abre conexão. `calcular_hash` continua sendo o real.
"""
import asyncio
import uuid
from types import SimpleNamespace

import pytest

from app.core.errors import DomainError
from app.scripts import seed_prompt_legenda as seed
from app.services import prompt_ia_service

NOME = "legenda_foto"


class RepositorioFalso:
    def __init__(self) -> None:
        self.versoes: list[SimpleNamespace] = []
        self.escritas: list[str] = []

    async def obter_ativo(self, db, nome):
        for v in self.versoes:
            if v.nome == nome and v.ativo:
                return v
        raise DomainError("sem versão ativa", type_suffix="prompt-ia-sem-versao-ativa")

    async def criar_versao(self, db, *, nome, conteudo, criado_por_id=None):
        self.escritas.append("criar_versao")
        proxima = str(sum(v.nome == nome for v in self.versoes) + 1)
        versao = SimpleNamespace(id=uuid.uuid4(), nome=nome, versao=proxima, conteudo=conteudo, ativo=False)
        self.versoes.append(versao)
        return versao

    async def ativar(self, db, prompt_id):
        self.escritas.append("ativar")
        alvo = next(v for v in self.versoes if v.id == prompt_id)
        for v in self.versoes:
            if v.nome == alvo.nome:
                v.ativo = v is alvo
        return alvo

    def ativas(self):
        return [v for v in self.versoes if v.ativo]


@pytest.fixture
def repo(monkeypatch):
    falso = RepositorioFalso()
    for nome in ("obter_ativo", "criar_versao", "ativar"):
        monkeypatch.setattr(prompt_ia_service, nome, getattr(falso, nome))
    return falso


@pytest.fixture
def sem_banco(monkeypatch):
    """Engine e sessão falsos para exercitar `main` sem PostgreSQL.

    `asyncio.run` zera o event loop corrente e quebraria os testes seguintes, que usam o loop de
    sessão (pytest.ini); aqui `main` roda num loop próprio, sem mexer no global.
    """

    def rodar(corrotina):
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(corrotina)
        finally:
            loop.close()

    class Engine:
        descartado = False

        async def dispose(self):
            self.descartado = True

    class Sessao:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

    engine = Engine()
    monkeypatch.setattr(seed, "asyncio", SimpleNamespace(run=rodar))
    monkeypatch.setattr(seed, "create_async_engine", lambda *a, **k: engine)
    monkeypatch.setattr(seed, "async_sessionmaker", lambda **k: Sessao)
    return engine


def _markdown(corpo: str) -> str:
    return f"# Título\n\n{seed.MARCADOR_INICIO}\n```text\n{corpo}\n```\n{seed.MARCADOR_FIM}\n\nfim\n"


def _arquivo(tmp_path, corpo: str):
    caminho = tmp_path / "prompt.md"
    caminho.write_text(_markdown(corpo), encoding="utf-8")
    return caminho


# --- extração ---------------------------------------------------------------------------------------
def test_extrai_so_o_bloco():
    assert seed.extrair_prompt(_markdown("linha 1\n\nlinha 2")) == "linha 1\n\nlinha 2"


def test_hash_independe_de_fim_de_linha_e_espacos_a_direita():
    unix = _markdown("a\nb")
    windows = _markdown("a   \nb\t").replace("\n", "\r\n")
    assert seed.extrair_prompt(unix) == seed.extrair_prompt(windows)


def test_marcador_citado_no_meio_do_paragrafo_nao_conta():
    texto = f"Use `{seed.MARCADOR_INICIO}` e `{seed.MARCADOR_FIM}`.\n" + _markdown("corpo")
    assert seed.extrair_prompt(texto) == "corpo"


@pytest.mark.parametrize(
    "texto",
    [
        "sem marcadores",
        _markdown("a") + _markdown("b"),
        f"{seed.MARCADOR_FIM}\n```text\na\n```\n{seed.MARCADOR_INICIO}",
        f"{seed.MARCADOR_INICIO}\nsem cerca\n{seed.MARCADOR_FIM}",
        _markdown("   "),
    ],
    ids=["sem-marcador", "duplicado", "invertido", "sem-cerca", "vazio"],
)
def test_bloco_invalido(texto):
    with pytest.raises(seed.BlocoPromptInvalido):
        seed.extrair_prompt(texto)


def test_documento_real_tem_formato_de_saida_e_limite():
    prompt = seed.extrair_prompt(seed.ARQUIVO_PADRAO.read_text(encoding="utf-8"))
    for campo in (
        "legenda_tecnica",
        "nivel_certeza",
        "status_validacao",
        "alertas",
        "pendencias",
        "termos_preservados",
        "necessita_revisao_profissional",
    ):
        assert f'"{campo}"' in prompt
    assert "no máximo 481 caracteres" in prompt
    assert seed.MARCADOR_INICIO not in prompt and "```" not in prompt


# --- sincronização ----------------------------------------------------------------------------------
async def test_cria_e_ativa_quando_nao_ha_versao_ativa(repo):
    resultado = await seed.sincronizar(None, "prompt A")
    assert (resultado.acao, resultado.versao) == ("criado", "1")
    assert resultado.hash == prompt_ia_service.calcular_hash("prompt A")
    assert [(v.nome, v.conteudo) for v in repo.ativas()] == [(NOME, "prompt A")]


async def test_mesmo_hash_nao_duplica(repo):
    await seed.sincronizar(None, "prompt A")
    repo.escritas.clear()
    resultado = await seed.sincronizar(None, "prompt A")
    assert (resultado.acao, resultado.versao) == ("inalterado", None)
    assert repo.escritas == []
    assert len(repo.versoes) == 1


async def test_conteudo_novo_cria_e_ativa_outra_versao(repo):
    await seed.sincronizar(None, "prompt A")
    resultado = await seed.sincronizar(None, "prompt B")
    assert (resultado.acao, resultado.versao) == ("criado", "2")
    assert [v.conteudo for v in repo.ativas()] == ["prompt B"]
    assert [v.conteudo for v in repo.versoes] == ["prompt A", "prompt B"]


@pytest.mark.parametrize("anterior", [None, "prompt A"], ids=["sem-ativo", "ativo-diferente"])
async def test_dry_run_nao_grava(repo, anterior):
    if anterior:
        await seed.sincronizar(None, anterior)
        repo.escritas.clear()
    resultado = await seed.sincronizar(None, "prompt B", dry_run=True)
    assert (resultado.acao, resultado.versao) == ("seria_criado", None)
    assert repo.escritas == []
    assert [v.conteudo for v in repo.ativas()] == ([anterior] if anterior else [])


async def test_outro_erro_de_dominio_nao_vira_criacao(repo, monkeypatch):
    async def falha(db, nome):
        raise DomainError("outro", type_suffix="outro-erro")

    monkeypatch.setattr(prompt_ia_service, "obter_ativo", falha)
    with pytest.raises(DomainError):
        await seed.sincronizar(None, "prompt A")
    assert repo.escritas == []


# --- linha de comando -------------------------------------------------------------------------------
def test_main_dry_run_e_execucao_idempotente(repo, sem_banco, tmp_path, capsys):
    argv = ["--arquivo", str(_arquivo(tmp_path, "prompt A"))]

    assert seed.main([*argv, "--dry-run"]) == 0
    assert "[dry-run]" in capsys.readouterr().out
    assert repo.escritas == []

    assert seed.main(argv) == 0
    assert "Versão 1" in capsys.readouterr().out
    assert seed.main(argv) == 0
    assert "nada a fazer" in capsys.readouterr().out
    assert repo.escritas == ["criar_versao", "ativar"]
    assert sem_banco.descartado


@pytest.mark.parametrize("conteudo", [None, b"sem marcadores", b"\xff\xfe\x00"], ids=["ausente", "invalido", "nao-utf8"])
def test_main_arquivo_com_problema_nao_abre_banco(tmp_path, monkeypatch, capsys, conteudo):
    def proibido(*a, **k):
        raise AssertionError("não deveria abrir o banco")

    monkeypatch.setattr(seed, "create_async_engine", proibido)
    caminho = tmp_path / "prompt.md"
    if conteudo is not None:
        caminho.write_bytes(conteudo)
    assert seed.main(["--arquivo", str(caminho)]) == 1
    assert "Erro ao ler o prompt" in capsys.readouterr().err
