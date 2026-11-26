"""Runner da suíte por arquivo (R-19): usa só arquivos temporários, sem banco."""
import ctypes
import os
import signal
import subprocess
import time
from pathlib import Path

import pytest

from app.scripts import rodar_suite as rs


def _projeto(tmp_path: Path, **testes: str) -> Path:
    (tmp_path / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    for nome, codigo in testes.items():
        (tmp_path / "tests" / f"{nome}.py").write_text(codigo, encoding="utf-8")
    return tmp_path


def _rodar(raiz: Path, limite_s: float = 120, **extra) -> list[rs.Resultado]:
    return rs.rodar_suite(
        rs.listar_arquivos(raiz, []),
        raiz=raiz,
        ambiente=dict(os.environ),
        limite_s=limite_s,
        relatorio=raiz / "relatorio.md",
        **extra,
    )


def _vivo(pid: int) -> bool:
    if os.name == "nt":
        # `os.kill(pid, 0)` no Windows encerraria o processo; consulta pela API.
        kernel32 = ctypes.windll.kernel32
        kernel32.OpenProcess.restype = ctypes.c_void_p
        handle = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            codigo = ctypes.c_ulong()
            kernel32.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(codigo))
            return codigo.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(ctypes.c_void_p(handle))
    try:
        estado = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        return estado != "Z"
    except FileNotFoundError:
        if Path("/proc").is_dir():
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


TESTE_TRAVADO = """
import os, subprocess, sys, time
from pathlib import Path

def test_trava():
    filho = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(300)"])
    Path("pids.txt").write_text(f"{os.getpid()} {filho.pid}")
    time.sleep(300)
"""


def test_tempo_esgotado_mata_pytest_e_processo_filho(tmp_path):
    raiz = _projeto(tmp_path, test_trava=TESTE_TRAVADO)
    pids: list[int] = []
    try:
        [resultado] = _rodar(raiz, limite_s=30)
        pids = [int(p) for p in (raiz / "pids.txt").read_text().split()]
        prazo = time.monotonic() + 10
        while any(map(_vivo, pids)) and time.monotonic() < prazo:
            time.sleep(0.2)

        assert resultado.estado == rs.TEMPO_ESGOTADO
        assert resultado.duracao < 120
        assert len(pids) == 2
        assert not any(map(_vivo, pids)), "sobrou processo órfão"
    finally:
        for pid in filter(_vivo, pids):  # só se o runner falhou: não deixar lixo
            os.kill(pid, getattr(signal, "SIGKILL", signal.SIGTERM))


def test_ambiente_do_filho_e_filtrado(tmp_path):
    env = tmp_path / ".env"
    env.write_text(
        "# comentário\n"
        "POSTGRES_USER=usuario_do_env\n"
        "POSTGRES_PASSWORD='senha # com cerquilha'  # nota\n"
        "POSTGRES_DB=garra_engenharia\n"
        "export MINIO_HOST=127.0.0.1 # nota\n"
        'JWT_SECRET_KEY="segredo-jwt"\n'
        "DEEPSEEK_API_KEY=chave-do-env\n"
        "LEGENDA_IA_PROVEDOR=deepseek\n"
        "ADMIN_SENHA=nao-entra\n",
        encoding="utf-8",
    )
    herdado = {"PATH": "x", "DEEPSEEK_API_KEY": "chave-herdada", "POSTGRES_USER": "do_ambiente"}

    ambiente = rs.montar_ambiente(herdado, env)

    assert ambiente == {
        "PATH": "x",
        "POSTGRES_USER": "do_ambiente",  # o ambiente vence o .env
        "POSTGRES_PASSWORD": "senha # com cerquilha",
        "POSTGRES_DB": rs.BANCO_PADRAO,  # nunca o banco de dev do .env
        "MINIO_HOST": "127.0.0.1",
        "JWT_SECRET_KEY": "segredo-jwt",
        "LEGENDA_IA_PROVEDOR": "fake",
    }
    assert rs.montar_ambiente({"POSTGRES_DB": "outro"}, env)["POSTGRES_DB"] == "outro"
    assert "JWT_SECRET_KEY" not in rs.montar_ambiente({}, tmp_path / "nao-existe")


def test_resumo_de_sucesso(tmp_path):
    raiz = _projeto(
        tmp_path,
        test_a="import pytest\ndef test_ok():\n    pass\n"
        "def test_pulado():\n    pytest.skip('x')\n",
    )

    resultados = _rodar(raiz)

    [r] = resultados
    assert (r.estado, r.passed, r.failed, r.skipped) == (rs.OK, 1, 0, 1)
    texto = (raiz / "relatorio.md").read_text(encoding="utf-8")
    assert "| `tests/test_a.py` | ok | 1 | 0 | 1 |" in texto
    assert "ok: 1, falha: 0, tempo esgotado: 0, não rodado: 0" in texto


def test_resumo_de_falha_continua_nos_demais_arquivos(tmp_path):
    raiz = _projeto(
        tmp_path,
        test_a="def test_falha():\n    assert False\ndef test_ok():\n    pass\n",
        test_b="def test_ok():\n    pass\n",
        test_c="import modulo_que_nao_existe\n",
    )

    a, b, c = _rodar(raiz)

    assert (a.estado, a.passed, a.failed) == (rs.FALHA, 1, 1)
    assert (b.estado, b.passed) == (rs.OK, 1)
    assert (c.estado, c.failed) == (rs.FALHA, 1)  # erro de coleta
    texto = (raiz / "relatorio.md").read_text(encoding="utf-8")
    assert "2 passed, 2 failed, 0 skipped" in texto


def test_memoria_insuficiente_nao_roda(tmp_path, monkeypatch):
    raiz = _projeto(tmp_path, test_a="def test_ok():\n    pass\n")
    monkeypatch.setattr(rs, "memoria_livre_mb", lambda: 100.0)

    [r] = _rodar(raiz, min_memoria_mb=500)

    assert r.estado == rs.NAO_RODADO
    assert "100 MB" in r.detalhe


def test_memoria_livre_e_medida_nesta_maquina():
    livre = rs.memoria_livre_mb()
    if livre is None:
        pytest.skip("plataforma sem medição de memória")
    assert livre > 0


@pytest.mark.parametrize(("estado", "codigo"), [(rs.OK, 0), (rs.FALHA, 1), (rs.NAO_RODADO, 1)])
def test_codigo_de_saida(tmp_path, monkeypatch, capsys, estado, codigo):
    monkeypatch.setenv("POSTGRES_PASSWORD", "valor-que-nao-pode-sair")
    monkeypatch.setattr(rs, "rodar_suite", lambda *a, **k: [rs.Resultado("t.py", estado)])

    saida = rs.main(["test_rodar_suite.py", "--relatorio", str(tmp_path / "r.md")])

    assert saida == codigo
    assert "valor-que-nao-pode-sair" not in capsys.readouterr().out


def test_arquivo_inexistente_e_erro_de_uso():
    with pytest.raises(SystemExit) as erro:
        rs.main(["test_nao_existe.py"])
    assert erro.value.code == 2


COMMIT = "a" * 40
TESTE_OK = "def test_ok():\n    pass\n"


class _Relogio:
    """Relógio falso: `dormir` só avança o tempo."""

    def __init__(self):
        self.agora = 0.0
        self.pausas: list[float] = []

    def ler(self) -> float:
        return self.agora

    def dormir(self, segundos: float) -> None:
        self.pausas.append(segundos)
        self.agora += segundos


def _memoria(monkeypatch, *medicoes):
    """Devolve as medições em ordem e repete a última."""
    fila = list(medicoes)
    monkeypatch.setattr(rs, "memoria_livre_mb", lambda: fila.pop(0) if len(fila) > 1 else fila[0])


def _sem_pytest(monkeypatch) -> list[str]:
    """Substitui a execução do pytest e devolve a lista dos arquivos que rodariam."""
    rodados: list[str] = []

    def falso(arquivo, nome, **_):
        rodados.append(nome)
        return rs.Resultado(nome, rs.OK, 1, 0, 0, 1.0)

    monkeypatch.setattr(rs, "rodar_arquivo", falso)
    return rodados


def _rodar_com_espera(raiz: Path, espera_s: float, relogio: _Relogio) -> list[rs.Resultado]:
    return _rodar(
        raiz,
        min_memoria_mb=500,
        esperar_memoria_s=espera_s,
        relogio=relogio.ler,
        dormir=relogio.dormir,
    )


def test_espera_a_memoria_voltar(tmp_path, monkeypatch):
    raiz = _projeto(tmp_path, test_a=TESTE_OK)
    rodados = _sem_pytest(monkeypatch)
    _memoria(monkeypatch, 100.0, 100.0, 900.0)
    relogio = _Relogio()

    [r] = _rodar_com_espera(raiz, 60, relogio)

    assert r.estado == rs.OK
    assert rodados == ["tests/test_a.py"]
    assert relogio.pausas == [rs.INTERVALO_MEMORIA_S] * 2


def test_espera_esgotada_para_a_rodada(tmp_path, monkeypatch):
    raiz = _projeto(tmp_path, test_a=TESTE_OK, test_b=TESTE_OK)
    rodados = _sem_pytest(monkeypatch)
    _memoria(monkeypatch, 100.0)
    relogio = _Relogio()

    resultados = _rodar_com_espera(raiz, 12, relogio)

    assert relogio.pausas == [5.0, 5.0, 2.0]  # nunca passa do prazo
    assert rodados == []
    assert [r.estado for r in resultados] == [rs.NAO_RODADO] * 2
    assert all("100 MB" in r.detalhe for r in resultados)


def test_prazo_de_espera_vale_para_cada_arquivo(tmp_path, monkeypatch):
    raiz = _projeto(tmp_path, test_a=TESTE_OK, test_b=TESTE_OK)
    rodados = _sem_pytest(monkeypatch)
    _memoria(monkeypatch, 100.0, 100.0, 900.0, 100.0, 100.0, 900.0)
    relogio = _Relogio()

    _rodar_com_espera(raiz, 10, relogio)

    assert len(rodados) == 2
    assert sum(relogio.pausas) == 20  # 10 s em cada arquivo


def test_sem_espera_nao_dorme(monkeypatch):
    _memoria(monkeypatch, 100.0)
    relogio = _Relogio()

    assert rs.esperar_memoria(500, 0, relogio=relogio.ler, dormir=relogio.dormir) == 100.0
    assert relogio.pausas == []


def _relatorio_anterior(commit: str = COMMIT, alterado: str = rs.NAO) -> str:
    return rs.montar_relatorio(
        [
            rs.Resultado("tests/test_a.py", rs.OK, 7, 0, 2, 33.5),
            rs.Resultado("tests/test_b.py", rs.FALHA, 1, 1, 0, 2.0, "pytest saiu com código 1"),
            rs.Resultado("tests/test_c.py", rs.TEMPO_ESGOTADO, duracao=900.0),
            rs.Resultado("tests/test_d.py"),
        ],
        rs.EstadoGit(commit, alterado),
    )


def _preparar_main(tmp_path, monkeypatch, git: rs.EstadoGit) -> list[str]:
    """`main` sobre um projeto temporário com os arquivos a..e (e não está no relatório)."""
    raiz = _projeto(tmp_path, **{f"test_{n}": TESTE_OK for n in "abcde"})
    monkeypatch.setattr(rs, "RAIZ_BACKEND", raiz)
    monkeypatch.setattr(rs, "estado_git", lambda _: git)
    return _sem_pytest(monkeypatch)


def test_retomada_no_mesmo_arquivo(tmp_path, monkeypatch):
    rodados = _preparar_main(tmp_path, monkeypatch, rs.EstadoGit(COMMIT, rs.NAO))
    relatorio = tmp_path / "r.md"
    relatorio.write_text(_relatorio_anterior(), encoding="utf-8")
    argumentos = ["--retomar", str(relatorio), "--relatorio", str(relatorio)]

    assert rs.main(argumentos) == 0

    assert rodados == [f"tests/test_{n}.py" for n in "bcde"]
    texto = relatorio.read_text(encoding="utf-8")
    assert "| `tests/test_a.py` | ok | 7 | 0 | 2 | 33.5 | reaproveitado |" in texto
    assert f"**Commit:** {COMMIT}" in texto
    assert "11 passed, 0 failed, 2 skipped" in texto

    # Retomar de novo não roda nada e mantém as contagens originais.
    rodados.clear()
    assert rs.main(argumentos) == 0
    assert rodados == []
    assert "| ok | 7 | 0 | 2 | 33.5 | reaproveitado |" in relatorio.read_text(encoding="utf-8")


def test_retomada_sobrevive_a_interrupcao_e_a_falta_de_memoria(tmp_path, monkeypatch):
    raiz = _projeto(tmp_path, test_a=TESTE_OK, test_b=TESTE_OK)
    # `b` reaproveitado vem depois de `a`, que precisa rodar.
    aprovados = {"tests/test_b.py": rs.Resultado("tests/test_b.py", rs.OK, 3, 0, 0, 4.0, "x")}

    def interrompe(*_, **__):
        raise KeyboardInterrupt

    monkeypatch.setattr(rs, "rodar_arquivo", interrompe)
    with pytest.raises(KeyboardInterrupt):
        _rodar(raiz, aprovados=aprovados)
    assert "| `tests/test_b.py` | ok | 3 |" in (raiz / "relatorio.md").read_text("utf-8")

    _memoria(monkeypatch, 100.0)
    a, b = _rodar(raiz, aprovados=aprovados, min_memoria_mb=500)
    assert a.estado == rs.NAO_RODADO
    assert (b.estado, b.detalhe) == (rs.OK, "x")


@pytest.mark.parametrize(
    ("anterior", "git", "mensagem"),
    [
        (_relatorio_anterior("b" * 40), rs.EstadoGit(COMMIT, rs.NAO), "relatório do commit bbbb"),
        (
            _relatorio_anterior().replace(f"**Commit:** {COMMIT}", ""),
            rs.EstadoGit(COMMIT, rs.NAO),
            "sem a linha de commit",
        ),
        (_relatorio_anterior(), rs.EstadoGit(), "git indisponível"),
        (_relatorio_anterior(rs.DESCONHECIDO), rs.EstadoGit(COMMIT), "commit desconhecido"),
        (None, rs.EstadoGit(COMMIT, rs.NAO), "não dá para retomar"),  # arquivo inexistente
    ],
    ids=["outro-commit", "sem-linha", "sem-git", "anterior-sem-git", "inexistente"],
)
def test_retomada_recusada(tmp_path, monkeypatch, capsys, anterior, git, mensagem):
    rodados = _preparar_main(tmp_path, monkeypatch, git)
    relatorio = tmp_path / "r.md"
    if anterior is not None:
        relatorio.write_text(anterior, encoding="utf-8")

    with pytest.raises(SystemExit) as erro:
        rs.main(["--retomar", str(relatorio), "--relatorio", str(relatorio)])

    assert erro.value.code == 2
    assert mensagem in capsys.readouterr().err
    assert rodados == []
    if anterior is None:
        assert not relatorio.exists()
    else:
        assert relatorio.read_text(encoding="utf-8") == anterior  # não foi sobrescrito


@pytest.mark.parametrize(("antes", "agora"), [(rs.SIM, rs.NAO), (rs.NAO, rs.SIM)])
def test_retomada_com_arvore_alterada_avisa_e_registra(
    tmp_path, monkeypatch, capsys, antes, agora
):
    _preparar_main(tmp_path, monkeypatch, rs.EstadoGit(COMMIT, agora))
    anterior = tmp_path / "anterior.md"
    anterior.write_text(_relatorio_anterior(alterado=antes), encoding="utf-8")
    novo = tmp_path / "novo.md"

    rs.main(["--retomar", str(anterior), "--relatorio", str(novo)])

    assert "AVISO: há alterações não commitadas" in capsys.readouterr().out
    assert "**Alterações em 04_backend:** sim" in novo.read_text(encoding="utf-8")


def test_espera_negativa_e_erro_de_uso():
    with pytest.raises(SystemExit) as erro:
        rs.main(["--esperar-memoria-s", "-1"])
    assert erro.value.code == 2


def test_estado_git_olha_so_a_pasta_do_backend(tmp_path, monkeypatch):
    # Repositório temporário isolado da configuração do usuário (hooks, assinatura).
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for papel in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{papel}_NAME", "teste")
        monkeypatch.setenv(f"GIT_{papel}_EMAIL", "teste@example.invalid")
    for nome in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(nome, raising=False)
    backend = tmp_path / "04_backend"
    backend.mkdir()
    (backend / "a.py").write_text("x = 1\n", encoding="utf-8")
    for argumentos in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "inicial"]):
        subprocess.run(["git", *argumentos], cwd=tmp_path, check=True)

    limpo = rs.estado_git(backend)
    (tmp_path / "fora.txt").write_text("fora", encoding="utf-8")
    fora = rs.estado_git(backend)
    (backend / "novo.py").write_text("y = 2\n", encoding="utf-8")
    dentro = rs.estado_git(backend)

    assert len(limpo.commit) == 40
    assert limpo.alterado == fora.alterado == rs.NAO
    assert dentro == rs.EstadoGit(limpo.commit, rs.SIM)


def test_sem_git_registra_desconhecido(tmp_path, monkeypatch):
    def sem_git(*_, **__):
        raise FileNotFoundError("git")

    raiz = _projeto(tmp_path, test_a=TESTE_OK)
    _sem_pytest(monkeypatch)
    monkeypatch.setattr(rs.subprocess, "run", sem_git)

    _rodar(raiz)

    texto = (raiz / "relatorio.md").read_text(encoding="utf-8")
    assert "**Commit:** desconhecido" in texto
    assert "**Alterações em 04_backend:** desconhecido" in texto
