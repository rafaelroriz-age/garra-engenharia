"""Geração, leitura e verificação dos tokens de acesso pessoais (GT183).

Formato: `garra_pat_<prefixo>_<segredo>`, com `prefixo` = 8 caracteres hexadecimais e
`segredo` = `secrets.token_urlsafe(32)` (pode conter `_` e `-`; por isso o prefixo tem tamanho
fixo e a leitura não depende de `split`). Guarda-se só o SHA-256 hexadecimal do segredo; a
comparação usa `hmac.compare_digest` (tempo constante).
"""
import hashlib
import hmac
import secrets

PREFIXO_TOKEN = "garra_pat_"
TAMANHO_PREFIXO = 8


def gerar_prefixo() -> str:
    return secrets.token_hex(TAMANHO_PREFIXO // 2)


def gerar_segredo() -> str:
    return secrets.token_urlsafe(32)


def montar_token(prefixo: str, segredo: str) -> str:
    return f"{PREFIXO_TOKEN}{prefixo}_{segredo}"


def hash_segredo(segredo: str) -> str:
    return hashlib.sha256(segredo.encode("utf-8")).hexdigest()


def eh_token_pessoal(token: str) -> bool:
    return token.startswith(PREFIXO_TOKEN)


def separar_token(token: str) -> tuple[str, str] | None:
    """Devolve `(prefixo, segredo)` ou `None` se o texto não tiver o formato esperado."""
    if not eh_token_pessoal(token):
        return None
    resto = token[len(PREFIXO_TOKEN):]
    prefixo = resto[:TAMANHO_PREFIXO]
    separador = resto[TAMANHO_PREFIXO:TAMANHO_PREFIXO + 1]
    segredo = resto[TAMANHO_PREFIXO + 1:]
    if len(prefixo) != TAMANHO_PREFIXO or separador != "_" or not segredo:
        return None
    if any(c not in "0123456789abcdef" for c in prefixo):
        return None
    return prefixo, segredo


def segredo_confere(segredo: str, hash_guardado: str) -> bool:
    return hmac.compare_digest(hash_segredo(segredo), hash_guardado)
