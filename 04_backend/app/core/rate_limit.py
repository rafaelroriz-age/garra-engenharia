"""Limitador de tentativas de login em memória (OWASP A07, BL-23).

Conta apenas tentativas MALSUCEDIDAS por (IP, e-mail) dentro de uma janela
deslizante; um login bem-sucedido zera o contador. Isso freia força bruta sem
penalizar uso legítimo.

Escopo consciente desta implementação: o estado vive no processo. Para o porte
atual (uso individual/pequena equipe, um único worker) é suficiente. Se a API
passar a rodar com múltiplos workers/réplicas, migrar o contador para o Redis
já previsto em ADR-06/DEC-10 — a interface pública (`registrar_falha`,
`verificar_bloqueio`, `registrar_sucesso`) não muda.
"""
import math
import time
from collections import defaultdict
from threading import Lock

MAX_TENTATIVAS = 5
JANELA_SEGUNDOS = 15 * 60

_tentativas: dict[tuple[str, str], list[float]] = defaultdict(list)
_lock = Lock()


def _limpar_expiradas(chave: tuple[str, str], agora: float) -> list[float]:
    recentes = [t for t in _tentativas[chave] if agora - t < JANELA_SEGUNDOS]
    _tentativas[chave] = recentes
    return recentes


def segundos_ate_liberar(ip: str, email: str) -> int:
    """Retorna quantos segundos faltam para liberar; 0 se não estiver bloqueado."""
    agora = time.monotonic()
    chave = (ip, email.lower())
    with _lock:
        recentes = _limpar_expiradas(chave, agora)
        if len(recentes) < MAX_TENTATIVAS:
            return 0
        return max(1, int(JANELA_SEGUNDOS - (agora - recentes[0])))


def registrar_falha(ip: str, email: str) -> None:
    agora = time.monotonic()
    chave = (ip, email.lower())
    with _lock:
        _limpar_expiradas(chave, agora)
        _tentativas[chave].append(agora)


def registrar_sucesso(ip: str, email: str) -> None:
    with _lock:
        _tentativas.pop((ip, email.lower()), None)


def liberar_email(email: str) -> None:
    """Zera o bloqueio de um e-mail em qualquer IP (senha redefinida)."""
    alvo = email.lower()
    with _lock:
        for chave in [c for c in _tentativas if c[1] == alvo]:
            del _tentativas[chave]


def resetar() -> None:
    """Limpa todo o estado — usado apenas por testes."""
    with _lock:
        _tentativas.clear()


# --- Limite de requisições autenticadas da API (GT184, I-10) ---------------------------
# Janela deslizante em memória, separada do limite de login. Chave `token:<id>` (token pessoal)
# ou `usuario:<id>` (JWT): token e JWT do mesmo usuário contam em separado. Mesma limitação de
# processo único: com vários workers cada um conta sozinho (o limite efetivo vira N x o
# configurado); a migração para o Redis (ADR-06/DEC-10) fica para depois e não muda a interface.
_requisicoes: dict[str, list[float]] = {}
_lock_api = Lock()
_LIMITE_CHAVES = 10_000


def consumir_requisicao(chave: str, maximo: int, janela_segundos: int) -> int:
    """Registra uma requisição. Devolve 0 se couber, senão os segundos até liberar.

    Requisição recusada não ocupa a janela. `maximo <= 0` desliga o limite.
    """
    if maximo <= 0:
        return 0
    agora = time.monotonic()
    with _lock_api:
        recentes = [t for t in _requisicoes.get(chave, ()) if agora - t < janela_segundos]
        if len(recentes) >= maximo:
            _requisicoes[chave] = recentes
            return max(1, math.ceil(janela_segundos - (agora - recentes[0])))
        recentes.append(agora)
        _requisicoes[chave] = recentes
        if len(_requisicoes) > _LIMITE_CHAVES:  # limpeza de chaves inativas
            for k in [k for k, v in _requisicoes.items() if agora - v[-1] >= janela_segundos]:
                del _requisicoes[k]
        return 0


def resetar_requisicoes() -> None:
    """Limpa o estado do limite de requisições — usado apenas por testes."""
    with _lock_api:
        _requisicoes.clear()
