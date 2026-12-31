"""Emissão de relatórios (PDF + DOCX) a partir do banco, por tipo (BL-13, V1-02, RF-06, RN-18/DEC-27).

Cada tipo de relatório é um `Emissor` registrado em `EMISSORES` (hoje RFO e
VISTORIA_CAUTELAR): ele sabe montar e validar o contexto, quais fotos o template embute e
qual módulo de `app.services.report_generator` renderiza o documento. Contrato
e passo a passo para registrar um tipo novo: 00_docs/backlog-auto/v1-emissao-generica.md.

Fluxo (`emitir_relatorio`): tipo registrado (422) → inspeção existe (404) e é
do tipo pedido (409) → `montar_contexto` → `validar_contexto` e foto das não
conformidades (422, RN-08) → encerra a transação de leitura → ocupa uma vaga de
emissão (503 se não houver, `limite_emissoes`) → baixa as fotos do storage →
renderiza PDF e DOCX (renderizador injetável) → devolve a vaga → trava a
inspeção → calcula a próxima versão do tipo → grava os arquivos em chaves
determinísticas → cria um `Relatorio` novo por emissão (versões anteriores
preservadas).

O `Renderizador` importa o pipeline (WeasyPrint) sob demanda: sem as
bibliotecas nativas (GTK/Pango, ex.: Windows fora do container) a emissão falha
com 503 `gerador-relatorio-indisponivel`, nunca com 500.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import tempfile
import uuid
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, DomainError, NotFoundError
from app.models import Foto, Inspecao, Relatorio
from app.schemas.portal import PortalDownloadRead
from app.services import auditoria_service, portal_service
from app.services.report_generator.conferencia import (
    Conferencia,
    OcorrenciaConferida,
    avisos_ltip,
    avisos_rfip,
    avisos_rfo,
    avisos_vistoria_cautelar,
    avisos_vistoria_residencial,
    carregar_conferencia,
    numeros,
)
from app.services.report_generator.imagem import otimizar_imagem
from app.services.report_generator.legenda_foto import sinalizar_fotos_ia_em_rascunho
from app.services.report_generator.limite_emissoes import get_limite_emissoes
from app.services.report_generator.ltip_contexto import (
    TIPO_LTIP,
    extrair_fotos_ltip,
    montar_contexto_ltip,
    validar_contexto_ltip,
)
from app.services.report_generator.ltip_contexto import (
    anexar_imagem_aerea as anexar_imagem_aerea_ltip,
)
from app.services.report_generator.rfip_contexto import (
    TIPO_RFIP,
    extrair_fotos_rfip,
    montar_contexto_rfip,
    validar_contexto_rfip,
)
from app.services.report_generator.rfo_contexto import (
    TIPO_RFO,
    montar_contexto_rfo,
    validar_contexto_rfo,
)
from app.services.report_generator.vistoria_cautelar_contexto import (
    TIPO_VISTORIA_CAUTELAR,
    extrair_fotos_vistoria_cautelar,
    montar_contexto_vistoria_cautelar,
    validar_contexto_vistoria_cautelar,
)
from app.services.report_generator.vistoria_residencial_contexto import (
    TIPO_VISTORIA_RESIDENCIAL,
    anexar_imagens_do_storage,
    extrair_fotos_vistoria_residencial,
    montar_contexto_vistoria_residencial,
    validar_contexto_vistoria_residencial,
)
from app.services.storage import ObjectNotFoundError, StorageClient

logger = logging.getLogger(__name__)

STATUS_EMITIDO = "emitido"
CONTENT_TYPE_PDF = "application/pdf"
CONTENT_TYPE_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
# Um relatório com muitas fotos passa fácil do limite de foto de `StorageClient.upload`.
MAX_RELATORIO_SIZE_BYTES = 200 * 1024 * 1024
_VERSAO_RE = re.compile(r"^V(\d+)$")
PACOTE_PIPELINES = "app.services.report_generator"


# --- erros -------------------------------------------------------------------------


class ContextoIncompletoError(DomainError):
    """Contexto sem campos que o template imprime sem fallback (DEC-47) ou não conformidade
    sem foto (RN-08). Vira HTTP 422 com todas as pendências de uma vez.

    `type_suffix` = `{tipo}-contexto-incompleto` (ex.: `rfo-contexto-incompleto`). Cada ocorrência
    sem foto vira um item `ocorrencias.{seq_numero}.fotos`, com `ocorrencia_id`.
    """

    def __init__(
        self, tipo: str, campos_faltantes: list[str], ocorrencias_sem_foto: Sequence[OcorrenciaConferida] = ()
    ) -> None:
        pendencias = list(campos_faltantes)
        if ocorrencias_sem_foto:
            pendencias.append(f"foto das ocorrências não conformes nº {numeros(ocorrencias_sem_foto)}")
        super().__init__(
            f"Dados obrigatórios do {tipo} ausentes: " + ", ".join(pendencias) + ".",
            type_suffix=f"{tipo.lower()}-contexto-incompleto",
            title=f"Contexto do {tipo} incompleto",
            status_code=422,
            errors=[
                {"field": campo, "message": f"Campo obrigatório para emitir o {tipo}."}
                for campo in campos_faltantes
            ]
            + [
                {
                    "field": f"ocorrencias.{o.seq_numero}.fotos",
                    "message": f"Ocorrência nº {o.seq_numero} ({o.sistema}) é não conforme e não tem foto (RN-08).",
                    "ocorrencia_id": str(o.id),
                }
                for o in ocorrencias_sem_foto
            ],
        )
        self.tipo = tipo
        self.campos_faltantes = campos_faltantes
        self.ocorrencias_sem_foto = list(ocorrencias_sem_foto)


class RfoContextoIncompletoError(ContextoIncompletoError):
    """Compatibilidade (BL-13/DEC-47): `ContextoIncompletoError` do RFO."""

    def __init__(self, campos_faltantes: list[str]) -> None:
        super().__init__(TIPO_RFO, campos_faltantes)


class TipoRelatorioNaoRegistradoError(DomainError):
    """Tipo sem `Emissor` registrado. Vira HTTP 422 com a lista de tipos disponíveis."""

    def __init__(self, tipo: str, disponiveis: list[str]) -> None:
        super().__init__(
            f"Tipo de relatório '{tipo}' não é emitível. Tipos disponíveis: " + ", ".join(disponiveis) + ".",
            type_suffix="tipo-relatorio-nao-registrado",
            title="Tipo de relatório não registrado",
            status_code=422,
            errors=[{"field": "tipo", "message": "Use um dos tipos disponíveis.", "disponiveis": disponiveis}],
        )
        self.tipo = tipo
        self.disponiveis = disponiveis


class GeradorIndisponivelError(DomainError):
    """Motor de renderização sem dependências nativas. Vira HTTP 503."""

    def __init__(self, detail: str) -> None:
        super().__init__(
            detail,
            type_suffix="gerador-relatorio-indisponivel",
            title="Gerador de relatório indisponível",
            status_code=503,
        )


# --- renderização --------------------------------------------------------------------


class RenderizadorProtocol(Protocol):
    """O que a emissão consome: bytes do PDF e do DOCX a partir do contexto e das fotos."""

    def gerar_pdf(self, contexto: dict[str, Any], fotos_bytes: dict[str, bytes]) -> bytes: ...

    def gerar_docx(self, contexto: dict[str, Any], fotos_bytes: dict[str, bytes]) -> bytes: ...


# Compatibilidade: nome usado por `app/api/v1/relatorios.py` e testes do BL-13.
RenderizadorRFO = RenderizadorProtocol


class Renderizador:
    """Adapta um pipeline (`gerar_pdf/gerar_docx(contexto, fotos, destino)`) para devolver bytes.

    `pipeline` é o nome do módulo em `app.services.report_generator` (importado
    sob demanda, para não carregar o WeasyPrint fora do container) ou o próprio
    módulo já importado. As fotos passam por `otimizar_imagem` antes de embutir.
    """

    def __init__(self, pipeline: str | ModuleType, *, otimizar_fotos: bool = True) -> None:
        self.pipeline = pipeline
        self.otimizar_fotos = otimizar_fotos

    def _pipeline(self) -> Any:
        if isinstance(self.pipeline, ModuleType):
            return self.pipeline
        try:
            pacote = __import__(PACOTE_PIPELINES, fromlist=[self.pipeline])
            return getattr(pacote, self.pipeline)
        except (ImportError, OSError) as exc:  # OSError: libpango/libgobject ausentes
            logger.warning("Pipeline '%s' indisponível: %s", self.pipeline, exc)
            raise GeradorIndisponivelError(
                "O gerador de PDF (WeasyPrint) não está disponível neste servidor: faltam as "
                "bibliotecas nativas GTK/Pango. Gere o relatório pelo container da API."
            ) from exc

    def _gerar(self, metodo: str, extensao: str, contexto: dict[str, Any], fotos: dict[str, bytes]) -> bytes:
        pipeline = self._pipeline()
        if self.otimizar_fotos:
            fotos = {chave: otimizar_imagem(conteudo) for chave, conteudo in fotos.items()}
        with tempfile.TemporaryDirectory(prefix="relatorio-") as pasta:
            destino = Path(pasta) / f"relatorio.{extensao}"
            getattr(pipeline, metodo)(contexto, fotos, destino)
            return destino.read_bytes()

    def gerar_pdf(self, contexto: dict[str, Any], fotos_bytes: dict[str, bytes]) -> bytes:
        return self._gerar("gerar_pdf", "pdf", contexto, fotos_bytes)

    def gerar_docx(self, contexto: dict[str, Any], fotos_bytes: dict[str, bytes]) -> bytes:
        return self._gerar("gerar_docx", "docx", contexto, fotos_bytes)


class RenderizadorRFOPadrao(Renderizador):
    """Compatibilidade (BL-13): `Renderizador` do `rfo_pipeline`."""

    def __init__(self) -> None:
        super().__init__("rfo_pipeline")


# --- registro de emissores --------------------------------------------------------------


@dataclass(frozen=True)
class Emissor:
    """Como emitir um tipo de relatório. Contrato em 00_docs/backlog-auto/v1-emissao-generica.md.

    - `tipo`: valor de `Inspecao.tipo`/`Relatorio.tipo` (maiúsculas, ex. `RFO`).
    - `montar_contexto(db, inspecao_id)`: dict consumido pelo pipeline. Pode lançar
      404/409; a emissão já garante antes que a inspeção existe e é deste tipo.
    - `validar_contexto(contexto)`: caminhos obrigatórios ausentes (lista vazia = ok).
    - `extrair_fotos(contexto)`: `storage_key` das fotos que o template embute.
    - `pipeline`: módulo em `app.services.report_generator` com `gerar_pdf` e `gerar_docx`.
    - `anexar_do_storage(contexto, storage)` (opcional): completa o contexto com arquivos
      opcionais do storage (ex.: assinatura e capa como data URI). Roda depois da validação e
      de `extrair_fotos`; deve tratar os próprios erros (arquivo opcional ausente não derruba a
      emissão) e pode descrevê-los em `contexto["avisos"]`, que vai para a resposta.
    - `imprime_ocorrencias`: o template imprime as ocorrências; exige foto em toda não
      conformidade (RN-08, 422). Falso só no RFO (R-36), que apenas avisa.
    - `montar_avisos(contexto, conferencia)` (opcional): o que o documento emitido omite.
    """

    tipo: str
    montar_contexto: Callable[[AsyncSession, uuid.UUID], Awaitable[dict[str, Any]]]
    validar_contexto: Callable[[dict[str, Any]], list[str]]
    extrair_fotos: Callable[[dict[str, Any]], set[str]]
    pipeline: str
    anexar_do_storage: Callable[[dict[str, Any], StorageClient], None] | None = None
    imprime_ocorrencias: bool = True
    montar_avisos: Callable[[dict[str, Any], Conferencia], list[str]] | None = None

    def criar_renderizador(self) -> RenderizadorProtocol:
        return Renderizador(self.pipeline)


EMISSORES: dict[str, Emissor] = {}


def normalizar_tipo(tipo: str) -> str:
    return tipo.strip().upper()


def registrar_emissor(tipo: str, emissor: Emissor) -> Emissor:
    """Registra (ou substitui) o emissor de `tipo`. Devolve o próprio emissor."""
    chave = normalizar_tipo(tipo)
    if normalizar_tipo(emissor.tipo) != chave:
        raise ValueError(f"Emissor do tipo '{emissor.tipo}' registrado como '{chave}'.")
    EMISSORES[chave] = emissor
    return emissor


def tipos_disponiveis() -> list[str]:
    return sorted(EMISSORES)


def obter_emissor(tipo: str) -> Emissor:
    """Emissor de `tipo` (sem diferenciar maiúsculas) ou 422 com os tipos disponíveis."""
    emissor = EMISSORES.get(normalizar_tipo(tipo))
    if emissor is None:
        raise TipoRelatorioNaoRegistradoError(normalizar_tipo(tipo), tipos_disponiveis())
    return emissor


def storage_keys_das_fotos(contexto: dict[str, Any]) -> list[str]:
    """Fotos que o `rfo_pipeline` embute: só as das visitas (o template não imprime ocorrências)."""
    chaves = [f["storage_key"] for v in contexto.get("visitas", []) for f in v.get("fotos", [])]
    return list(dict.fromkeys(chaves))


def extrair_fotos_rfo(contexto: dict[str, Any]) -> set[str]:
    return set(storage_keys_das_fotos(contexto))


registrar_emissor(
    TIPO_RFO,
    Emissor(
        tipo=TIPO_RFO,
        montar_contexto=montar_contexto_rfo,
        validar_contexto=validar_contexto_rfo,
        extrair_fotos=extrair_fotos_rfo,
        pipeline="rfo_pipeline",
        imprime_ocorrencias=False,
        montar_avisos=avisos_rfo,
    ),
)

registrar_emissor(
    TIPO_LTIP,
    Emissor(
        tipo=TIPO_LTIP,
        montar_contexto=montar_contexto_ltip,
        validar_contexto=validar_contexto_ltip,
        extrair_fotos=extrair_fotos_ltip,
        pipeline="ltip_pipeline",
        anexar_do_storage=anexar_imagem_aerea_ltip,
        montar_avisos=avisos_ltip,
    ),
)

registrar_emissor(
    TIPO_RFIP,
    Emissor(
        tipo=TIPO_RFIP,
        montar_contexto=montar_contexto_rfip,
        validar_contexto=validar_contexto_rfip,
        extrair_fotos=extrair_fotos_rfip,
        pipeline="rfip_pipeline",
        montar_avisos=avisos_rfip,
    ),
)

registrar_emissor(
    TIPO_VISTORIA_CAUTELAR,
    Emissor(
        tipo=TIPO_VISTORIA_CAUTELAR,
        montar_contexto=montar_contexto_vistoria_cautelar,
        validar_contexto=validar_contexto_vistoria_cautelar,
        extrair_fotos=extrair_fotos_vistoria_cautelar,
        pipeline="vistoria_cautelar_pipeline",
        montar_avisos=avisos_vistoria_cautelar,
    ),
)

registrar_emissor(
    TIPO_VISTORIA_RESIDENCIAL,
    Emissor(
        tipo=TIPO_VISTORIA_RESIDENCIAL,
        montar_contexto=montar_contexto_vistoria_residencial,
        validar_contexto=validar_contexto_vistoria_residencial,
        extrair_fotos=extrair_fotos_vistoria_residencial,
        pipeline="vistoria_residencial_pipeline",
        anexar_do_storage=anexar_imagens_do_storage,
        montar_avisos=avisos_vistoria_residencial,
    ),
)


# --- versão, chave e storage ------------------------------------------------------------


def chave_relatorio(inspecao_id: uuid.UUID, versao: str, extensao: str, tipo: str = TIPO_RFO) -> str:
    """Chave determinística no storage: `relatorios/{inspecao_id}/{tipo}-{versao}.{ext}` em minúsculas.

    Ex.: `relatorios/{id}/rfo-v01.pdf` (formato do BL-13 preservado).
    """
    return f"relatorios/{inspecao_id}/{tipo.lower()}-{versao.lower()}.{extensao}"


def proxima_versao(versoes: list[str]) -> str:
    """`V01`, `V02`... Ignora valores fora do padrão (ex.: cargas manuais antigas)."""
    numeros = [int(m.group(1)) for v in versoes if (m := _VERSAO_RE.match(v or ""))]
    return f"V{max(numeros, default=0) + 1:02d}"


def _baixar_fotos(storage: StorageClient, chaves: Iterable[str]) -> dict[str, bytes]:
    fotos: dict[str, bytes] = {}
    for chave in sorted(chaves):
        try:
            fotos[chave] = storage.download(chave)
        except ObjectNotFoundError as exc:
            raise ConflictError(
                f"A foto '{chave}' está vinculada à inspeção mas não existe no storage.",
                type_suffix="foto-ausente-no-storage",
            ) from exc
    return fotos


def _apagar_sem_falhar(storage: StorageClient, chaves: list[str]) -> None:
    for chave in chaves:
        try:
            storage.delete(chave)
        except Exception:  # limpeza best-effort; o erro original prevalece
            logger.exception("Falha ao remover '%s' após erro na emissão do relatório", chave)


async def _exigir_inspecao_do_tipo(db: AsyncSession, inspecao_id: uuid.UUID, tipo: str) -> None:
    tipo_inspecao = (await db.execute(select(Inspecao.tipo).where(Inspecao.id == inspecao_id))).scalar_one_or_none()
    if tipo_inspecao is None:
        raise NotFoundError(f"Inspeção '{inspecao_id}' não encontrada.", type_suffix="inspecao-nao-encontrada")
    if tipo_inspecao != tipo:
        raise ConflictError(
            f"Inspeção '{inspecao_id}' é do tipo '{tipo_inspecao}'; o {tipo} só é gerado para "
            f"inspeções do tipo '{tipo}'.",
            type_suffix=f"inspecao-nao-{tipo.lower()}",
        )


async def fotos_ia_em_rascunho(db: AsyncSession, chaves: Iterable[str]) -> list[uuid.UUID]:
    """Ids das fotos usadas no relatório com legenda IA ainda em rascunho (BL-38, DEC-37 DP-9).

    Alerta, não bloqueio. Devolve ids (estáveis) e não índices: o contexto de cada tipo não
    carrega o status da IA e a ordem das fotos varia entre pipelines. Ordenado por `storage_key`.
    """
    chaves = sorted(set(chaves))
    if not chaves:
        return []
    consulta = select(Foto).where(Foto.storage_key.in_(chaves)).order_by(Foto.storage_key, Foto.id)
    fotos = list((await db.execute(consulta)).scalars().all())
    return [fotos[i].id for i in sinalizar_fotos_ia_em_rascunho(fotos)]


# --- emissão ----------------------------------------------------------------------------


def _gerar_arquivos(
    emissor: Emissor,
    contexto: dict[str, Any],
    chaves_fotos: set[str],
    storage: StorageClient,
    renderizador: RenderizadorProtocol,
) -> tuple[bytes, bytes]:
    """Parte pesada da emissão (síncrona, em thread e com vaga ocupada): devolve PDF e DOCX."""
    if emissor.anexar_do_storage is not None:
        emissor.anexar_do_storage(contexto, storage)
    fotos = _baixar_fotos(storage, chaves_fotos)
    return renderizador.gerar_pdf(contexto, fotos), renderizador.gerar_docx(contexto, fotos)


async def emitir_relatorio(
    db: AsyncSession,
    inspecao_id: uuid.UUID,
    tipo: str,
    storage: StorageClient,
    renderizador: RenderizadorProtocol | None = None,
    *,
    usuario_id: uuid.UUID | None = None,
) -> Relatorio:
    """Gera PDF e DOCX do `tipo` e registra uma nova versão de `Relatorio`.

    Sem `renderizador`, usa o do emissor (`Emissor.criar_renderizador`). A emissão entra na trilha
    de auditoria (GT181) no mesmo commit da nova versão, com `usuario_id` como autor.
    """
    emissor = obter_emissor(tipo)
    await _exigir_inspecao_do_tipo(db, inspecao_id, emissor.tipo)
    contexto = await emissor.montar_contexto(db, inspecao_id)
    conferencia = await carregar_conferencia(db, inspecao_id)
    faltantes = emissor.validar_contexto(contexto)
    sem_foto = conferencia.nao_conformes_sem_foto if emissor.imprime_ocorrencias else []
    if faltantes or sem_foto:
        if emissor.tipo == TIPO_RFO:
            raise RfoContextoIncompletoError(faltantes)
        raise ContextoIncompletoError(emissor.tipo, faltantes, sem_foto)
    renderizador = renderizador or emissor.criar_renderizador()
    chaves_fotos = emissor.extrair_fotos(contexto)
    em_rascunho = await fotos_ia_em_rascunho(db, chaves_fotos)

    # Encerra a transação de leitura (aberta desde a autenticação) e devolve a conexão: a espera
    # pela vaga e a geração levam dezenas de segundos e não usam o banco.
    await db.commit()
    pdf, docx = await get_limite_emissoes().executar(
        _gerar_arquivos, emissor, contexto, chaves_fotos, storage, renderizador
    )
    avisos = emissor.montar_avisos(contexto, conferencia) if emissor.montar_avisos else []
    avisos += contexto.get("avisos") or []

    # FOR NO KEY UPDATE: serializa emissões da mesma inspeção (versão única) sem
    # bloquear inserts de visitas/ocorrências (que só pegam FOR KEY SHARE no pai).
    await db.execute(select(Inspecao.id).where(Inspecao.id == inspecao_id).with_for_update(key_share=True))
    versoes = (
        await db.execute(
            select(Relatorio.versao).where(Relatorio.inspecao_id == inspecao_id, Relatorio.tipo == emissor.tipo)
        )
    ).scalars().all()
    versao = proxima_versao(list(versoes))
    pdf_key = chave_relatorio(inspecao_id, versao, "pdf", emissor.tipo)
    docx_key = chave_relatorio(inspecao_id, versao, "docx", emissor.tipo)

    gravadas: list[str] = []
    try:
        for chave, conteudo, content_type in (
            (pdf_key, pdf, CONTENT_TYPE_PDF),
            (docx_key, docx, CONTENT_TYPE_DOCX),
        ):
            await asyncio.to_thread(
                storage.upload, chave, conteudo, content_type, max_size_bytes=MAX_RELATORIO_SIZE_BYTES
            )
            gravadas.append(chave)

        relatorio = Relatorio(
            inspecao_id=inspecao_id,
            versao=versao,
            tipo=emissor.tipo,
            status=STATUS_EMITIDO,
            pdf_key=pdf_key,
            docx_key=docx_key,
            pdf_sha256=hashlib.sha256(pdf).hexdigest(),
            docx_sha256=hashlib.sha256(docx).hexdigest(),
            emitido_em=datetime.now(UTC),
        )
        db.add(relatorio)
        auditoria_service.registrar(db, acao="emitir", objeto=relatorio, usuario_id=usuario_id)
        await db.commit()
    except Exception:
        await db.rollback()
        await asyncio.to_thread(_apagar_sem_falhar, storage, gravadas)
        raise
    await db.refresh(relatorio)
    # Atributos transitórios (não mapeados): a API os expõe em `RelatorioEmitidoRead`.
    relatorio.fotos_ia_em_rascunho = em_rascunho
    relatorio.avisos = avisos
    return relatorio


async def emitir_rfo(
    db: AsyncSession,
    inspecao_id: uuid.UUID,
    storage: StorageClient,
    renderizador: RenderizadorProtocol,
    *,
    usuario_id: uuid.UUID | None = None,
) -> Relatorio:
    """Compatibilidade (BL-13): `emitir_relatorio` com tipo `RFO`."""
    return await emitir_relatorio(db, inspecao_id, TIPO_RFO, storage, renderizador, usuario_id=usuario_id)


# --- consulta e download (equipe interna) -------------------------------------------------


async def listar_relatorios(db: AsyncSession, inspecao_id: uuid.UUID) -> list[Relatorio]:
    """Versões emitidas da inspeção (mais recente primeiro); 404 se a inspeção não existe."""
    if (await db.execute(select(Inspecao.id).where(Inspecao.id == inspecao_id))).scalar_one_or_none() is None:
        raise NotFoundError(f"Inspeção '{inspecao_id}' não encontrada.", type_suffix="inspecao-nao-encontrada")
    result = await db.execute(
        select(Relatorio)
        .where(Relatorio.inspecao_id == inspecao_id)
        .order_by(Relatorio.emitido_em.desc().nullslast(), Relatorio.tipo, Relatorio.versao.desc(), Relatorio.id)
    )
    return list(result.scalars().all())


async def gerar_url_download(
    db: AsyncSession,
    inspecao_id: uuid.UUID,
    relatorio_id: uuid.UUID,
    formato: str,
    storage: StorageClient,
) -> PortalDownloadRead:
    """URL pré-assinada do PDF/DOCX; a mesma lógica do portal, mas escopada pela inspeção.

    404 se o formato não é suportado, se o relatório não pertence à inspeção ou se
    não há arquivo daquele formato.
    """
    campo_key = portal_service.campo_do_formato(formato)
    relatorio = (
        await db.execute(
            select(Relatorio).where(Relatorio.id == relatorio_id, Relatorio.inspecao_id == inspecao_id)
        )
    ).scalar_one_or_none()
    if relatorio is None:
        raise NotFoundError(
            f"Relatório '{relatorio_id}' não encontrado na inspeção '{inspecao_id}'.",
            type_suffix="relatorio-nao-encontrado",
        )
    return portal_service.url_assinada_do_relatorio(relatorio, campo_key, formato, storage)
