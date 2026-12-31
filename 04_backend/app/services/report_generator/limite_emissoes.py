"""Limite de emissões simultâneas por processo (T197, bulkhead).

Gerar PDF e DOCX consome muita memória; emissões paralelas podem derrubar o processo. Cada
emissão ocupa uma vaga enquanto baixa as fotos e renderiza. Sem vaga em `ESPERA_VAGA_SEGUNDOS`,
a API responde 503 com `Retry-After`.

A vaga é devolvida quando o trabalho termina na thread, e não quando a requisição termina: se o
cliente desistir, a renderização continua consumindo memória e a vaga segue ocupada até o fim.
"""
from __future__ import annotations

import asyncio
import contextvars
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Any, TypeVar

from app.core.config import get_settings
from app.core.errors import DomainError

T = TypeVar("T")

ESPERA_VAGA_SEGUNDOS = 5.0
RETRY_AFTER_SEGUNDOS = 30  # ordem de grandeza de uma emissão grande (RNF-06: 19 a 34 s)
_INTERVALO_SEGUNDOS = 0.1


class EmissaoOcupadaError(DomainError):
    """Todas as vagas de emissão ocupadas. Vira HTTP 503 com `Retry-After`."""

    def __init__(self) -> None:
        super().__init__(
            "Já há um relatório sendo gerado neste servidor. "
            f"Tente de novo em cerca de {RETRY_AFTER_SEGUNDOS} segundos.",
            type_suffix="emissao-em-andamento",
            title="Emissão em andamento",
            status_code=503,
            headers={"Retry-After": str(RETRY_AFTER_SEGUNDOS)},
        )


class LimiteEmissoes:
    """Executa funções síncronas em threads próprias, no máximo `vagas` por vez."""

    def __init__(self, vagas: int, *, espera_segundos: float = ESPERA_VAGA_SEGUNDOS) -> None:
        self._vagas = threading.BoundedSemaphore(vagas)
        self._executor = ThreadPoolExecutor(max_workers=vagas, thread_name_prefix="emissao")
        self._espera_segundos = espera_segundos

    async def _ocupar_vaga(self) -> None:
        # Consulta periódica em vez de `asyncio.Semaphore`, que fica preso a um único event loop.
        limite = time.monotonic() + self._espera_segundos
        while not self._vagas.acquire(blocking=False):
            if time.monotonic() >= limite:
                raise EmissaoOcupadaError
            await asyncio.sleep(_INTERVALO_SEGUNDOS)

    async def executar(self, funcao: Callable[..., T], *args: Any) -> T:
        await self._ocupar_vaga()
        try:
            futuro = self._executor.submit(contextvars.copy_context().run, funcao, *args)
        except BaseException:
            self._vagas.release()
            raise
        futuro.add_done_callback(lambda _futuro: self._vagas.release())
        return await asyncio.wrap_future(futuro)


@lru_cache
def get_limite_emissoes() -> LimiteEmissoes:
    """Limite único do processo, com `RELATORIO_EMISSOES_SIMULTANEAS` vagas."""
    return LimiteEmissoes(get_settings().relatorio_emissoes_simultaneas)
