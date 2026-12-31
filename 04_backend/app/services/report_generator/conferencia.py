"""Conferência da emissão: foto por não conformidade e avisos de omissão (T197, RN-08/10/12).

`carregar_conferencia` lê do banco o que os contextos não trazem de forma uniforme entre os
tipos. As funções `avisos_*` descrevem, em texto para o auditor, o que o documento emitido não
mostra. Aviso não bloqueia; só a não conformidade sem foto bloqueia, e não no RFO (R-36).
"""
from __future__ import annotations

import unicodedata
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import PurePath
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Contrato, Edificacao, Foto, Inspecao, Ocorrencia, SistemaPredial
from app.services.report_generator.apresentacao_imovel import TIPOS_IMAGEM_AEREA
from app.services.report_generator.vistoria_residencial_contexto import TIPOS_DOCUMENTO_CAPA

_TIPOS_SO_IMAGEM = TIPOS_IMAGEM_AEREA | TIPOS_DOCUMENTO_CAPA
_MIN_CARACTERES_NOME = 4  # nome curto sem a extensão ("a") casaria com qualquer texto


@dataclass(frozen=True)
class OcorrenciaConferida:
    id: uuid.UUID
    seq_numero: int
    sistema: str
    nao_conforme: bool
    n_fotos: int


@dataclass(frozen=True)
class Conferencia:
    """O que a inspeção tem no banco, para comparar com o que o relatório imprime."""

    ocorrencias: list[OcorrenciaConferida] = field(default_factory=list)
    sistemas_sem_registro: list[str] = field(default_factory=list)
    documentos: list[dict[str, Any]] = field(default_factory=list)

    @property
    def nao_conformes_sem_foto(self) -> list[OcorrenciaConferida]:
        return [o for o in self.ocorrencias if o.nao_conforme and o.n_fotos == 0]


def eh_nao_conforme(situacao: str | None) -> bool:
    """`NAO_CONFORME`, inclusive na grafia livre anterior à validação ("Não Conforme")."""
    sem_acento = unicodedata.normalize("NFKD", situacao or "").encode("ascii", "ignore").decode()
    return "_".join(sem_acento.upper().replace("-", " ").replace("_", " ").split()) == "NAO_CONFORME"


async def carregar_conferencia(db: AsyncSession, inspecao_id: uuid.UUID) -> Conferencia:
    linhas = await db.execute(
        select(
            Ocorrencia.id, Ocorrencia.seq_numero, SistemaPredial.nome, Ocorrencia.situacao, func.count(Foto.id)
        )
        .join(SistemaPredial, SistemaPredial.id == Ocorrencia.sistema_id)
        .outerjoin(Foto, Foto.ocorrencia_id == Ocorrencia.id)
        .where(Ocorrencia.inspecao_id == inspecao_id)
        .group_by(Ocorrencia.id, SistemaPredial.nome)
        .order_by(Ocorrencia.seq_numero, Ocorrencia.id)
    )
    ocorrencias = [
        OcorrenciaConferida(id_, seq, sistema, eh_nao_conforme(situacao), n_fotos)
        for id_, seq, sistema, situacao, n_fotos in linhas
    ]
    com_registro = select(Ocorrencia.sistema_id).where(Ocorrencia.inspecao_id == inspecao_id)
    sistemas = await db.execute(
        select(SistemaPredial.nome)
        .where(SistemaPredial.id.not_in(com_registro))
        .order_by(SistemaPredial.ordem, SistemaPredial.nome)
    )
    documentos = (
        await db.execute(
            select(Edificacao.documentos_tecnicos)
            .join(Contrato, Contrato.edificacao_id == Edificacao.id)
            .join(Inspecao, Inspecao.contrato_id == Contrato.id)
            .where(Inspecao.id == inspecao_id)
        )
    ).scalar_one_or_none()
    return Conferencia(
        ocorrencias=ocorrencias,
        sistemas_sem_registro=list(sistemas.scalars()),
        documentos=[d for d in (documentos or {}).get("itens") or [] if isinstance(d, dict)],
    )


# --- avisos -----------------------------------------------------------------------------


def numeros(ocorrencias: Iterable[OcorrenciaConferida]) -> str:
    return ", ".join(str(o.seq_numero) for o in ocorrencias)


def _sistemas_sem_registro(conferencia: Conferencia) -> list[str]:
    if not conferencia.sistemas_sem_registro:
        return []
    return [
        "Sistemas prediais sem registro nesta inspeção: "
        + "; ".join(conferencia.sistemas_sem_registro)
        + ". Se algum não existe na edificação, registre como \"Não se Aplica\" (RN-10)."
    ]


def _textos(valor: Any) -> Iterable[str]:
    if isinstance(valor, str):
        yield valor
    elif isinstance(valor, dict):
        for item in valor.values():
            yield from _textos(item)
    elif isinstance(valor, list):
        for item in valor:
            yield from _textos(item)


def _citado(nome: str, texto: str) -> bool:
    candidatos = (nome, PurePath(nome).stem)
    return any(c.casefold() in texto for c in candidatos if c == nome or len(c) >= _MIN_CARACTERES_NOME)


def _documentos_nao_citados(conferencia: Conferencia, textos_do_laudo: Any) -> list[str]:
    """RN-12. O cadastro não tem marca de "analisado": vale o documento ser citado nos textos do laudo."""
    documentos = [
        d
        for d in conferencia.documentos
        if d.get("nome") and str(d.get("tipo") or "").strip().lower() not in _TIPOS_SO_IMAGEM
    ]
    if not documentos:
        return [
            "Nenhum documento técnico cadastrado na edificação. "
            "Confira se o laudo declara os documentos ausentes (RN-12)."
        ]
    texto = "\n".join(_textos(textos_do_laudo)).casefold()
    faltando = [str(d["nome"]) for d in documentos if not _citado(str(d["nome"]), texto)]
    if not faltando:
        return []
    return ["Documentos técnicos cadastrados que o laudo não cita como analisados (RN-12): " + "; ".join(faltando) + "."]


def _fotos_alem_da_primeira(conferencia: Conferencia) -> list[str]:
    com_extra = [o for o in conferencia.ocorrencias if o.n_fotos > 1]
    if not com_extra:
        return []
    total = sum(o.n_fotos - 1 for o in com_extra)
    return [
        "O modelo imprime só a primeira foto de cada ocorrência. "
        f"Fotos que ficaram de fora: {total} (ocorrências nº {numeros(com_extra)})."
    ]


def _assinatura_ausente(contexto: dict[str, Any]) -> list[str]:
    if contexto.get("assinatura_storage_key"):
        return []
    return ["Responsável técnico sem assinatura cadastrada: o laudo saiu sem a imagem da assinatura."]


def avisos_rfo(contexto: dict[str, Any], conferencia: Conferencia) -> list[str]:
    avisos = []
    if not contexto.get("visitas"):
        avisos.append("O RFO foi emitido sem nenhuma visita registrada.")
    if conferencia.ocorrencias:
        avisos.append(
            f"O modelo do RFO não imprime as ocorrências registradas (nº {numeros(conferencia.ocorrencias)}); "
            "só as observações das visitas aparecem no documento."
        )
    if conferencia.nao_conformes_sem_foto:
        avisos.append(f"Ocorrências não conformes sem foto (RN-08): nº {numeros(conferencia.nao_conformes_sem_foto)}.")
    return avisos


def avisos_rfip(contexto: dict[str, Any], conferencia: Conferencia) -> list[str]:
    return _sistemas_sem_registro(conferencia) + _fotos_alem_da_primeira(conferencia)


def avisos_ltip(contexto: dict[str, Any], conferencia: Conferencia) -> list[str]:
    avisos = _sistemas_sem_registro(conferencia)
    avisos += _documentos_nao_citados(conferencia, contexto.get("documentacao_analisada_paragrafos"))
    avisos += _fotos_alem_da_primeira(conferencia)
    if not contexto.get("imagem_aerea_storage_key"):
        avisos.append("Edificação sem imagem aérea cadastrada: o laudo saiu sem essa figura.")
    return avisos


def avisos_vistoria_cautelar(contexto: dict[str, Any], conferencia: Conferencia) -> list[str]:
    return (
        _sistemas_sem_registro(conferencia)
        + _documentos_nao_citados(conferencia, contexto.get("conteudo"))
        + _assinatura_ausente(contexto)
    )


def avisos_vistoria_residencial(contexto: dict[str, Any], conferencia: Conferencia) -> list[str]:
    avisos = _sistemas_sem_registro(conferencia)
    avisos += _documentos_nao_citados(conferencia, contexto.get("textos"))
    avisos += _assinatura_ausente(contexto)
    if not contexto.get("capa_fundo_storage_key"):
        avisos.append("Edificação sem imagem de capa ou fachada cadastrada: a capa saiu sem a arte de fundo.")
    return avisos
