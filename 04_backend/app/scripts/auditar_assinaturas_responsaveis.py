"""Auditoria das assinaturas de responsáveis no storage (T188, consequência da DEC-64).

A `assinatura_storage_key` só é validada quando muda; uma chave antiga inválida permanece no
cadastro até ser trocada, e a assinatura falta no laudo. Este script lista esses casos.

SOMENTE LEITURA: não altera o banco nem o storage.

Uso:
    cd 04_backend
    python -m app.scripts.auditar_assinaturas_responsaveis [--json]

Código de saída: 0 sem problema, 1 se houver chave inválida ou inexistente.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections import Counter
from collections.abc import Iterable
from typing import Any

from sqlalchemy import select

from app.core.errors import DomainError
from app.services.foto_service import validar_assinatura_storage_key

OK = "ok"
FORMATO_INVALIDO = "formato-invalido"
INEXISTENTE = "inexistente-no-storage"
_SITUACAO_POR_ERRO = {
    "storage-key-invalida": FORMATO_INVALIDO,
    "assinatura-storage-key-inexistente": INEXISTENTE,
}


async def consultar_assinaturas() -> list[tuple[str, str, str]]:
    """`(id, nome, chave)` dos responsáveis com assinatura cadastrada."""
    from app.core.database import AsyncSessionLocal
    from app.models import Responsavel

    async with AsyncSessionLocal() as db:
        linhas = await db.execute(
            select(Responsavel.id, Responsavel.nome, Responsavel.assinatura_storage_key)
            .where(Responsavel.assinatura_storage_key.is_not(None))
            .order_by(Responsavel.nome, Responsavel.id)
        )
        return [(str(id_), nome, chave) for id_, nome, chave in linhas.all()]


def classificar(chave: str, storage) -> str:
    """Mesma regra da API (`validar_assinatura_storage_key`). Falha do storage não é engolida."""
    try:
        validar_assinatura_storage_key(chave, storage)
    except DomainError as erro:
        return _SITUACAO_POR_ERRO[erro.type_suffix]
    return OK


def auditar(assinaturas: Iterable[tuple[str, str, str]], storage) -> list[dict[str, Any]]:
    return [
        {"id": id_, "nome": nome, "chave": chave, "situacao": classificar(chave, storage)}
        for id_, nome, chave in assinaturas
    ]


def formatar(itens: list[dict[str, Any]]) -> str:
    contagem = Counter(item["situacao"] for item in itens)
    linhas = [
        "Assinaturas de responsáveis (somente leitura)",
        f"Total: {len(itens)} | " + " | ".join(f"{s}: {contagem[s]}" for s in (OK, FORMATO_INVALIDO, INEXISTENTE)),
    ]
    linhas += [f"{i['situacao']:<24} {i['id']} {i['nome']} {i['chave']}" for i in itens if i["situacao"] != OK]
    return "\n".join(linhas)


def main(argv: list[str] | None = None, storage=None) -> int:
    parser = argparse.ArgumentParser(description="Audita as assinaturas de responsáveis (somente leitura, DEC-64).")
    parser.add_argument("--json", action="store_true", help="saída em JSON, com todos os responsáveis")
    args = parser.parse_args(argv)

    if storage is None:
        from app.services.storage import get_storage_client

        storage = get_storage_client()

    itens = auditar(asyncio.run(consultar_assinaturas()), storage)
    print(json.dumps(itens, ensure_ascii=False, indent=2) if args.json else formatar(itens))
    return int(any(item["situacao"] != OK for item in itens))


if __name__ == "__main__":
    sys.exit(main())
