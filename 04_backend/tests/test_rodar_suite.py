"""Runner da suíte por arquivo (R-19): usa só arquivos temporários, sem banco."""
import ctypes
import os
import signal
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
