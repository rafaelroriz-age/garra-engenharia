"""Leitura dos dados de uma ART em PDF (reunião com o cliente, 2026-12-03: "ele consegue puxar a
informação da ART").

As ARTs emitidas pelos CREAs (sistema SITAC/CONFEA) são PDFs com texto: número da ART, responsável
técnico (nome, título profissional, RNP, registro), contratante (nome, CPF/CNPJ), endereço da obra
e datas. O leitor extrai esse texto com `pypdf` e procura os campos por rótulo. É uma sugestão:
o usuário confere antes de salvar. PDF escaneado (só imagem) não tem texto e devolve vazio.
"""
from __future__ import annotations

import io
import re
from typing import Any

from pypdf import PdfReader

#: Máximo de páginas lidas (a ART tem 1 ou 2; evita PDFs enormes).
MAX_PAGINAS = 5

_ESPACO = r"[ \t]*"
_FIM_CAMPO = r"(?=[ \t]{2,}|\n|$)"


def texto_do_pdf(conteudo: bytes) -> str:
    """Texto das primeiras páginas do PDF; vazio se não houver texto ou o arquivo não for PDF."""
    try:
        leitor = PdfReader(io.BytesIO(conteudo))
        paginas = leitor.pages[:MAX_PAGINAS]
        return "\n".join((pagina.extract_text() or "") for pagina in paginas)
    except Exception:  # PDF inválido, cifrado ou corrompido: o chamador trata como "sem texto"
        return ""


def _primeiro(padroes: tuple[str, ...], texto: str, flags: int = re.IGNORECASE) -> str | None:
    for padrao in padroes:
        achado = re.search(padrao, texto, flags)
        if achado:
            valor = re.sub(r"\s+", " ", achado.group(1)).strip(" .:-;,")
            if valor:
                return valor
    return None


def _secao(texto: str, inicio: str, fim: str | None) -> str:
    """Trecho entre dois títulos de seção da ART ("1. Responsável Técnico" ... "2. Dados do Contrato")."""
    achado = re.search(inicio, texto, re.IGNORECASE)
    if not achado:
        return ""
    resto = texto[achado.end():]
    if fim:
        final = re.search(fim, resto, re.IGNORECASE)
        if final:
            return resto[: final.start()]
    return resto


def extrair_dados_art(texto: str) -> dict[str, Any]:
    """Campos encontrados no texto da ART (só os achados; dicionário vazio se nada for reconhecido)."""
    if not texto.strip():
        return {}
    responsavel = _secao(texto, r"Respons[áa]vel\s+T[ée]cnico", r"\n\s*2\s*[.\-]|Dados\s+do\s+Contrato") or texto
    contrato = _secao(texto, r"Dados\s+do\s+Contrato", r"\n\s*3\s*[.\-]|Dados\s+da\s+Obra") or texto
    obra = _secao(texto, r"Dados\s+da\s+Obra", r"\n\s*4\s*[.\-]|Atividade\s+T[ée]cnica")

    dados: dict[str, Any] = {
        "numero_art": _primeiro(
            (
                r"\bART\b[^\n]{0,40}?\b([A-Z]{2}\d{9,14})\b",
                r"\b([A-Z]{2}20\d{8,12})\b",
                r"N[úu]mero\s+da\s+ART\s*[:\-]?\s*([A-Z0-9./\-]{6,})",
                r"\bART\s*(?:n[º°o.]*)\s*[:\-]?\s*([A-Z0-9./\-]{6,})",
            ),
            texto,
        ),
        "profissional_nome": _primeiro(
            (r"Respons[áa]vel\s+T[ée]cnico\s*[:\-]?\s*\n?\s*([A-ZÀ-Ý][A-ZÀ-Ý '.]{4,}?)" + _FIM_CAMPO,),
            texto,
            0,
        ),
        "titulo_profissional": _primeiro(
            (r"T[íi]tulo\s+profissional\s*[:\-]?\s*([^\n]+?)" + r"(?=\s{2,}|\s+RNP|\s+Registro|\n|$)",),
            responsavel,
        ),
        "rnp": _primeiro((r"\bRNP\s*[:\-]?\s*(\d{6,12})",), texto),
        "registro_crea": _primeiro(
            (
                r"Registro\s*(?:CREA)?\s*[:\-]?\s*(\d{4,}[ \t]*/?[ \t]*[A-Z]?[ \t]*-?[ \t]*[A-Z]{2})\b",
                r"CREA\s*(?:-?[A-Z]{2})?\s*(?:n[º°o.]*)?\s*[:\-]?\s*(\d{5,}[ \t]*/?[ \t]*[A-Z]?)",
            ),
            responsavel,
        ),
        "contratante_nome": _primeiro(
            (r"Contratante\s*[:\-]\s*([^\n]+?)(?=\s+CPF|\s+CNPJ|\s{2,}|\n|$)",),
            contrato,
        ),
        "contratante_cpf_cnpj": _primeiro(
            (r"CPF\s*/\s*CNPJ\s*[:\-]?\s*([\d./\-]{11,18})", r"(?:CNPJ|CPF)\s*[:\-]?\s*([\d./\-]{11,18})"),
            contrato,
        ),
        "endereco_obra": _primeiro((r"Endere[çc]o\s*[:\-]\s*([^\n]+)",), obra) if obra else None,
        "data_inicio": _primeiro((r"Data\s+de\s+in[íi]cio\s*[:\-]?\s*(\d{2}/\d{2}/\d{4})",), texto),
        "previsao_termino": _primeiro(
            (r"Previs[ãa]o\s+de\s+t[ée]rmino\s*[:\-]?\s*(\d{2}/\d{2}/\d{4})",), texto
        ),
    }
    return {chave: valor for chave, valor in dados.items() if valor}
