"""Roda a suíte do backend um arquivo por vez, com limite de tempo por arquivo (R-19).

Só usa a biblioteca padrão. Uso, a partir de `04_backend`:

    python -m app.scripts.rodar_suite [arquivos...] [--limite 900] [--relatorio caminho.md]
        [--min-memoria-mb 400 [--esperar-memoria-s 1800]] [--retomar anterior.md]

Cada `tests/test_*.py` roda em um processo `python -m pytest` próprio, em sequência. Ao estourar o
limite, a árvore inteira de processos é encerrada. Do `.env` só entram `POSTGRES_*`, `MINIO_*` e
`JWT_SECRET_KEY`; nenhum valor de variável é impresso.

Com `--min-memoria-mb`, a rodada para antes do arquivo em que a memória livre estiver abaixo do
mínimo; `--esperar-memoria-s N` espera até N segundos por arquivo antes de parar.

`--retomar` reaproveita os arquivos `ok` de um relatório anterior do mesmo commit e roda os demais.
Pode ser o mesmo caminho de `--relatorio`. Passe a mesma lista de arquivos da rodada anterior: o
relatório novo só contém os arquivos desta chamada.

Ver `00_docs/backlog-auto/runner-suite.md` e `00_docs/backlog-auto/runner-suite-retomada.md`.
"""
from __future__ import annotations

import argparse
import ctypes
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

RAIZ_BACKEND = Path(__file__).resolve().parents[2]
LIMITE_PADRAO_S = 900.0
# Regra de pronto do BACKLOG.md: os testes nunca rodam no banco de desenvolvimento.
BANCO_PADRAO = "garra_engenharia_test"
INTERVALO_MEMORIA_S = 5.0

OK = "ok"
FALHA = "falha"
TEMPO_ESGOTADO = "tempo esgotado"
NAO_RODADO = "não rodado"

REAPROVEITADO = "reaproveitado"
DESCONHECIDO = "desconhecido"
SIM = "sim"
NAO = "não"


@dataclass
class Resultado:
    arquivo: str
    estado: str = NAO_RODADO
    passed: int | None = None
    failed: int | None = None  # falhas + erros
    skipped: int | None = None
    duracao: float | None = None
    detalhe: str = ""


@dataclass(frozen=True)
class EstadoGit:
    commit: str = DESCONHECIDO
    alterado: str = DESCONHECIDO  # alterações em arquivos de 04_backend: sim, não


# --- Ambiente -----------------------------------------------------------------------


def _permitida(nome: str) -> bool:
    nome = nome.upper()
    return nome.startswith(("POSTGRES_", "MINIO_")) or nome == "JWT_SECRET_KEY"


def ler_env_permitido(caminho: Path) -> dict[str, str]:
    """Lê do `.env` somente as variáveis permitidas. Arquivo ausente devolve vazio."""
    if not caminho.is_file():
        return {}
    variaveis: dict[str, str] = {}
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        nome, separador, valor = linha.strip().removeprefix("export ").partition("=")
        nome = nome.strip().upper()
        if not separador or not _permitida(nome):
            continue
        valor = valor.strip()
        fim_aspas = valor.find(valor[0], 1) if valor[:1] in ("'", '"') else -1
        if fim_aspas > 0:
            valor = valor[1:fim_aspas]
        else:
            valor = valor.split(" #", 1)[0].rstrip()
        variaveis[nome] = valor
    return variaveis


def montar_ambiente(herdado: Mapping[str, str], arquivo_env: Path) -> dict[str, str]:
    """Ambiente do processo filho. O que já está no ambiente vence o `.env`."""
    ambiente = {k: v for k, v in herdado.items() if k.upper() != "DEEPSEEK_API_KEY"}
    presentes = {k.upper() for k in ambiente}
    for nome, valor in ler_env_permitido(arquivo_env).items():
        # O nome do banco do `.env` é o de desenvolvimento: nunca é usado aqui.
        if nome != "POSTGRES_DB" and nome not in presentes:
            ambiente[nome] = valor
    if "POSTGRES_DB" not in presentes:
        ambiente["POSTGRES_DB"] = BANCO_PADRAO
    ambiente["LEGENDA_IA_PROVEDOR"] = "fake"
    return ambiente


# --- Memória ------------------------------------------------------------------------


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def memoria_livre_mb() -> float | None:
    """Memória física disponível em MB, ou None se não der para medir."""
    if os.name == "nt":
        status = _MemoryStatusEx()
        status.dwLength = ctypes.sizeof(status)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return status.ullAvailPhys / 1024**2
    try:
        for linha in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
            if linha.startswith("MemAvailable:"):
                return int(linha.split()[1]) / 1024
    except OSError:
        return None
    return None


def esperar_memoria(
    minimo_mb: float,
    espera_s: float,
    *,
    relogio: Callable[[], float] = time.monotonic,
    dormir: Callable[[float], None] = time.sleep,
) -> float | None:
    """Última medição: ao atingir o mínimo, esgotar a espera ou não conseguir medir."""
    livre = memoria_livre_mb()
    if livre is None or livre >= minimo_mb or espera_s <= 0:
        return livre
    print(
        f"Memória livre {livre:.0f} MB < mínimo {minimo_mb:g} MB; esperando até {espera_s:g} s.",
        flush=True,
    )
    prazo = relogio() + espera_s
    while livre is not None and livre < minimo_mb:
        restante = prazo - relogio()
        if restante <= 0:
            break
        dormir(min(INTERVALO_MEMORIA_S, restante))
        livre = memoria_livre_mb()
    return livre


# --- Git ----------------------------------------------------------------------------


def _git(raiz: Path, *argumentos: str) -> str | None:
    """Saída do comando git, ou None se o git não existir ou falhar."""
    try:
        processo = subprocess.run(
            ["git", *argumentos],
            cwd=raiz,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if processo.returncode != 0:
        return None
    return processo.stdout.decode("utf-8", errors="replace").strip()


def estado_git(raiz: Path) -> EstadoGit:
    """Commit atual e se há alterações (inclusive arquivos novos) dentro de `raiz`."""
    commit = _git(raiz, "rev-parse", "HEAD")
    if not commit:
        return EstadoGit()
    saida = _git(
        raiz, "--no-optional-locks", "status", "--porcelain", "--untracked-files=normal", "--", "."
    )
    if saida is None:
        return EstadoGit(commit)
    return EstadoGit(commit, SIM if saida else NAO)


# --- Processos ----------------------------------------------------------------------


def encerrar_arvore(processo: subprocess.Popen) -> None:
    """Encerra o processo e todos os descendentes."""
    if os.name == "nt":
        # Caminho completo: System32 pode não estar no PATH.
        taskkill = Path(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
        try:
            subprocess.run(
                [str(taskkill), "/PID", str(processo.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as erro:
            print(f"AVISO: taskkill falhou ({type(erro).__name__}); confira processos órfãos.")
    else:
        try:
            os.killpg(processo.pid, signal.SIGKILL)  # o filho é líder do próprio grupo
        except ProcessLookupError:
            pass
    processo.kill()  # sem efeito se já morreu
    processo.wait(timeout=60)


def _contagens(xml: Path) -> tuple[int, int, int] | None:
    """(passed, failed + errors, skipped) do relatório JUnit; None se não foi gerado."""
    try:
        raiz = ET.parse(xml).getroot()
    except (OSError, ET.ParseError):
        return None
    suites = [raiz] if raiz.tag == "testsuite" else raiz.findall("testsuite")
    total, falhas, erros, pulados = (
        sum(int(s.get(atributo, 0)) for s in suites)
        for atributo in ("tests", "failures", "errors", "skipped")
    )
    return max(total - falhas - erros - pulados, 0), falhas + erros, pulados


def rodar_arquivo(
    arquivo: Path, nome: str, *, raiz: Path, ambiente: dict[str, str], limite_s: float, logs: Path
) -> Resultado:
    xml = logs / f"{arquivo.stem}.xml"
    xml.unlink(missing_ok=True)
    comando = [
        sys.executable, "-m", "pytest", str(arquivo), "-q",
        "-p", "no:cacheprovider", "-rfEsxX", "--tb=short", f"--junitxml={xml}",
    ]  # fmt: skip
    resultado = Resultado(nome)
    inicio = time.monotonic()
    # Saída em arquivo, não em pipe: um neto sobrevivente não prende a leitura.
    with (logs / f"{arquivo.stem}.log").open("wb") as log:
        processo = subprocess.Popen(
            comando,
            cwd=raiz,
            env=ambiente,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=os.name != "nt",
        )
        try:
            codigo = processo.wait(timeout=limite_s)
        except subprocess.TimeoutExpired:
            encerrar_arvore(processo)
            resultado.estado = TEMPO_ESGOTADO
            resultado.detalhe = f"limite de {limite_s:g} s"
        except BaseException:  # Ctrl+C: não deixar o pytest para trás
            encerrar_arvore(processo)
            raise
        else:
            resultado.estado = OK if codigo == 0 else FALHA
            resultado.detalhe = "" if codigo == 0 else f"pytest saiu com código {codigo}"
    resultado.duracao = time.monotonic() - inicio
    contagens = _contagens(xml)
    if contagens:
        resultado.passed, resultado.failed, resultado.skipped = contagens
    return resultado


# --- Suíte e relatório --------------------------------------------------------------


def listar_arquivos(raiz: Path, pedidos: list[str]) -> list[Path]:
    """Arquivos pedidos (caminho ou só o nome) ou todos os `tests/test_*.py`."""
    if not pedidos:
        return sorted((raiz / "tests").glob("test_*.py"))
    arquivos = []
    for pedido in pedidos:
        candidatos = (raiz / pedido, raiz / "tests" / pedido)
        achado = next((c for c in candidatos if c.is_file()), None)
        if achado is None:
            raise FileNotFoundError(f"arquivo de teste não encontrado: {pedido}")
        arquivos.append(achado.resolve())
    return arquivos


def montar_relatorio(resultados: list[Resultado], git: EstadoGit | None = None) -> str:
    git = git or EstadoGit()

    def celula(valor: int | None) -> str:
        return "-" if valor is None else str(valor)

    linhas = [
        "# Suíte do backend por arquivo",
        "",
        f"**Commit:** {git.commit}",
        "",
        f"**Alterações em 04_backend:** {git.alterado}",
        "",
        "| Arquivo | Estado | passed | failed | skipped | Duração (s) | Detalhe |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for r in resultados:
        duracao = "-" if r.duracao is None else f"{r.duracao:.1f}"
        linhas.append(
            f"| `{r.arquivo}` | {r.estado} | {celula(r.passed)} | {celula(r.failed)} "
            f"| {celula(r.skipped)} | {duracao} | {r.detalhe} |"
        )
    por_estado = ", ".join(
        f"{estado}: {sum(r.estado == estado for r in resultados)}"
        for estado in (OK, FALHA, TEMPO_ESGOTADO, NAO_RODADO)
    )
    linhas += [
        "",
        f"**Arquivos ({len(resultados)}):** {por_estado}.",
        f"**Testes:** {sum(r.passed or 0 for r in resultados)} passed, "
        f"{sum(r.failed or 0 for r in resultados)} failed, "
        f"{sum(r.skipped or 0 for r in resultados)} skipped "
        "(arquivos sem contagem, marcados com `-`, não entram).",
        "",
    ]
    return "\n".join(linhas)


_LINHA_COMMIT = re.compile(r"^\*\*Commit:\*\* (\S+)$", re.MULTILINE)
_LINHA_ALTERADO = re.compile(r"^\*\*Alterações em 04_backend:\*\* (\S+)$", re.MULTILINE)
_LINHA_OK = re.compile(
    rf"^\| `([^`]+)` \| {OK} \| (\d+|-) \| (\d+|-) \| (\d+|-) \| ([\d.]+|-) \|", re.MULTILINE
)


def ler_relatorio(texto: str, atual: EstadoGit) -> tuple[dict[str, Resultado], EstadoGit]:
    """Arquivos `ok` de um relatório anterior e o estado do git em que foram medidos.

    ValueError se a retomada não puder ser aceita.
    """
    if atual.commit == DESCONHECIDO:
        raise ValueError("git indisponível: não dá para conferir o commit do relatório")
    achado = _LINHA_COMMIT.search(texto)
    if achado is None:
        raise ValueError("relatório sem a linha de commit")
    commit = achado[1]
    if commit != atual.commit:
        raise ValueError(f"relatório do commit {commit}, mas o atual é {atual.commit}")
    alterado = _LINHA_ALTERADO.search(texto)

    def numero(valor: str) -> int | None:
        return None if valor == "-" else int(valor)

    aprovados = {
        nome: Resultado(
            nome,
            OK,
            numero(passed),
            numero(failed),
            numero(skipped),
            None if duracao == "-" else float(duracao),
            REAPROVEITADO,
        )
        for nome, passed, failed, skipped, duracao in _LINHA_OK.findall(texto)
    }
    return aprovados, EstadoGit(commit, alterado[1] if alterado else DESCONHECIDO)


def _combinar(atual: EstadoGit, anterior: EstadoGit) -> EstadoGit:
    """O relatório retomado mistura duas medições: não esconder alterações de nenhuma delas."""
    estados = (atual.alterado, anterior.alterado)
    alterado = next((e for e in (SIM, DESCONHECIDO) if e in estados), NAO)
    return EstadoGit(atual.commit, alterado)


def rodar_suite(
    arquivos: list[Path],
    *,
    raiz: Path,
    ambiente: dict[str, str],
    limite_s: float,
    relatorio: Path,
    min_memoria_mb: float = 0,
    esperar_memoria_s: float = 0,
    git: EstadoGit | None = None,
    aprovados: Mapping[str, Resultado] | None = None,
    relogio: Callable[[], float] = time.monotonic,
    dormir: Callable[[float], None] = time.sleep,
) -> list[Resultado]:
    """Roda os arquivos em sequência e regrava o relatório a cada um (sobrevive a interrupção).

    Os arquivos presentes em `aprovados` não rodam: o resultado anterior vai para o relatório.
    """
    git = git or estado_git(raiz)
    aprovados = aprovados or {}
    logs = relatorio.parent / f"{relatorio.stem}_logs"
    logs.mkdir(parents=True, exist_ok=True)
    nomes = [
        a.relative_to(raiz).as_posix() if a.is_relative_to(raiz) else str(a) for a in arquivos
    ]
    # Os reaproveitados entram já na primeira gravação, que pode sobrescrever o relatório lido.
    resultados = [aprovados.get(nome) or Resultado(nome) for nome in nomes]

    def gravar() -> None:
        relatorio.write_text(montar_relatorio(resultados, git), encoding="utf-8")

    gravar()
    for i, arquivo in enumerate(arquivos):
        if nomes[i] in aprovados:
            print(f"[{i + 1}/{len(arquivos)}] {nomes[i]}: {REAPROVEITADO}.", flush=True)
            continue
        if min_memoria_mb > 0:
            livre = esperar_memoria(
                min_memoria_mb, esperar_memoria_s, relogio=relogio, dormir=dormir
            )
            if livre is None:
                print("AVISO: memória livre não pôde ser medida; seguindo sem o mínimo.")
            elif livre < min_memoria_mb:
                motivo = f"memória livre {livre:.0f} MB < mínimo {min_memoria_mb:g} MB"
                print(f"Parando antes de {nomes[i]}: {motivo}.")
                for pendente in resultados[i:]:
                    if pendente.estado == NAO_RODADO:  # preserva os reaproveitados
                        pendente.detalhe = motivo
                break
        print(f"[{i + 1}/{len(arquivos)}] {nomes[i]} ...", flush=True)
        r = rodar_arquivo(
            arquivo, nomes[i], raiz=raiz, ambiente=ambiente, limite_s=limite_s, logs=logs
        )
        resultados[i] = r
        gravar()
        print(f"    {r.estado} em {r.duracao:.1f} s", flush=True)
    gravar()
    return resultados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.scripts.rodar_suite",
        description="Roda cada arquivo de teste em um processo pytest separado, em sequência.",
    )
    parser.add_argument("arquivos", nargs="*", help="padrão: todos os tests/test_*.py")
    parser.add_argument(
        "--limite", type=float, default=LIMITE_PADRAO_S, help="segundos por arquivo (padrão: 900)"
    )
    parser.add_argument("--relatorio", type=Path, help="padrão: no diretório temporário")
    parser.add_argument(
        "--min-memoria-mb", type=float, default=0, help="para antes do próximo arquivo abaixo disso"
    )
    parser.add_argument(
        "--esperar-memoria-s",
        type=float,
        default=0,
        help="com --min-memoria-mb, espera até esse tempo por arquivo antes de parar (padrão: 0)",
    )
    parser.add_argument(
        "--retomar",
        type=Path,
        metavar="RELATORIO",
        help="não roda de novo os arquivos ok desse relatório (mesmo commit)",
    )
    parser.add_argument(
        "--env-file", type=Path, default=RAIZ_BACKEND / ".env", help="padrão: 04_backend/.env"
    )
    args = parser.parse_args(argv)
    if args.limite <= 0:
        parser.error("--limite deve ser maior que zero")
    if args.esperar_memoria_s < 0:
        parser.error("--esperar-memoria-s não pode ser negativo")
    if not args.env_file.is_file():
        print("AVISO: arquivo .env não encontrado; usando só o ambiente atual.")
    try:
        arquivos = listar_arquivos(RAIZ_BACKEND, args.arquivos)
    except FileNotFoundError as erro:
        parser.error(str(erro))
    if not arquivos:
        parser.error("nenhum arquivo de teste")

    git = estado_git(RAIZ_BACKEND)
    aprovados: dict[str, Resultado] = {}
    if args.retomar:  # lido antes de qualquer gravação: pode ser o mesmo arquivo de --relatorio
        try:
            texto = args.retomar.read_text(encoding="utf-8-sig")
            aprovados, anterior = ler_relatorio(texto, git)
        except (OSError, ValueError) as erro:
            parser.error(f"não dá para retomar de {args.retomar}: {erro}")
        if SIM in (git.alterado, anterior.alterado):
            print(
                "AVISO: há alterações não commitadas em 04_backend; "
                "resultados reaproveitados podem não valer para o código atual."
            )
        git = _combinar(git, anterior)

    padrao = Path(tempfile.gettempdir(), f"garra-suite-{time.strftime('%Y%m%d-%H%M%S')}.md")
    relatorio = (args.relatorio or padrao).resolve()
    relatorio.parent.mkdir(parents=True, exist_ok=True)
    print(f"Relatório: {relatorio}")

    resultados = rodar_suite(
        arquivos,
        raiz=RAIZ_BACKEND,
        ambiente=montar_ambiente(os.environ, args.env_file),
        limite_s=args.limite,
        relatorio=relatorio,
        min_memoria_mb=args.min_memoria_mb,
        esperar_memoria_s=args.esperar_memoria_s,
        git=git,
        aprovados=aprovados,
    )
    print(montar_relatorio(resultados, git))
    return 0 if all(r.estado == OK for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
