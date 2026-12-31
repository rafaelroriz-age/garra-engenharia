"""Endpoints de Edificação (BL-08, RF-01, `00_docs/arquitetura.md` Seção 4).

- `GET /edificacoes` — lista paginada, filtro por nome/endereço.
- `POST /edificacoes` — cria edificação.
- `GET /edificacoes/{id}` — detalhe com histórico de contratos vinculados.
- `PUT /edificacoes/{id}` — atualiza edificação.
- `POST /edificacoes/{id}/documentos` — upload de documento técnico (DEC-16, RF-01).
- `GET /edificacoes/{id}/documentos/{indice}/download` — URL assinada do documento (equipe).

Leitura liberada à equipe (`auditor`/`auxiliar`); escrita restrita ao `auditor`
(RN-18, DEC-27) — nenhuma rota aceita apenas "estar autenticado", para que um
usuário do Portal do Cliente não alcance dados internos (OWASP A01).
"""
import asyncio
import re
import unicodedata
import uuid
from pathlib import PurePosixPath

from fastapi import APIRouter, Depends, File, Form, Path, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_auditor, require_equipe
from app.core.database import get_db
from app.core.errors import DomainError, NotFoundError
from app.models import Edificacao, Usuario
from app.schemas.common import PaginatedResponse
from app.schemas.edificacao import (
    DocumentoDownloadRead,
    EdificacaoComContratos,
    EdificacaoCreate,
    EdificacaoRead,
    EdificacaoUpdate,
)
from app.services import auditoria_service, edificacao_service
from app.services.storage import get_storage_client
from app.services.storage.base import StorageClient
from app.services.storage.s3_client import DEFAULT_PRESIGNED_URL_EXPIRES_IN_SECONDS

router = APIRouter(prefix="/api/v1/edificacoes", tags=["edificacoes"])

_MAX_DOCUMENTO_SIZE_BYTES = 25 * 1024 * 1024
_EXTENSOES_DOCUMENTO = frozenset(
    {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".doc", ".docx", ".xls", ".xlsx", ".dwg", ".dxf"}
)


def _nome_seguro(nome: str | None) -> str:
    """Nome de arquivo sem diretórios nem caracteres de controle, para compor a chave do storage."""
    base = re.split(r"[/\\]", unicodedata.normalize("NFC", nome or ""))[-1]
    base = re.sub(r"[^\w.\- ()]", "_", base).strip(" .")
    base = re.sub(r"\.{2,}", ".", base)
    return base[-120:].lstrip(" .") or "documento"



@router.get("", response_model=PaginatedResponse[EdificacaoRead])
async def listar_edificacoes(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    nome: str | None = Query(None),
    endereco: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    _usuario: Usuario = Depends(require_equipe),
) -> PaginatedResponse:
    """Lista edificações paginadas, com filtro opcional por nome e/ou endereço."""
    items, total = await edificacao_service.listar(
        db, page=page, page_size=page_size, nome=nome, endereco=endereco
    )
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=EdificacaoRead, status_code=status.HTTP_201_CREATED)
async def criar_edificacao(
    dados: EdificacaoCreate,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(require_auditor),
) -> Edificacao:
    """Cria uma nova edificação (RF-01)."""
    return await edificacao_service.criar(db, dados, usuario_id=usuario.id)


@router.get("/{edificacao_id}", response_model=EdificacaoComContratos)
async def obter_edificacao(
    edificacao_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _usuario: Usuario = Depends(require_equipe),
) -> Edificacao:
    """Detalhe da edificação com o histórico de contratos vinculados."""
    return await edificacao_service.obter_por_id(db, edificacao_id)


@router.put("/{edificacao_id}", response_model=EdificacaoRead)
async def atualizar_edificacao(
    edificacao_id: uuid.UUID,
    dados: EdificacaoUpdate,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(require_auditor),
) -> Edificacao:
    """Atualiza os dados de uma edificação existente."""
    return await edificacao_service.atualizar(db, edificacao_id, dados, usuario_id=usuario.id)


@router.post("/{edificacao_id}/documentos", response_model=EdificacaoRead, status_code=status.HTTP_201_CREATED)
async def enviar_documento_tecnico(
    edificacao_id: uuid.UUID,
    arquivo: UploadFile = File(...),
    tipo: str = Form(...),
    db: AsyncSession = Depends(get_db),
    storage: StorageClient = Depends(get_storage_client),
    usuario: Usuario = Depends(require_auditor),
) -> Edificacao:
    """Envia um documento técnico (projeto, ART) e o anexa a `documentos_tecnicos` (DEC-16)."""
    edificacao = await edificacao_service.obter_por_id(db, edificacao_id)

    if PurePosixPath(_nome_seguro(arquivo.filename)).suffix.lower() not in _EXTENSOES_DOCUMENTO:
        raise DomainError(
            "Tipo de arquivo não aceito. Envie PDF, imagem, documento do Office, DWG ou DXF.",
            type_suffix="documento-tipo-invalido",
            title="Documento técnico inválido",
        )
    conteudo = await arquivo.read(_MAX_DOCUMENTO_SIZE_BYTES + 1)
    if not conteudo:
        raise DomainError(
            "O arquivo enviado está vazio.",
            type_suffix="documento-vazio",
            title="Documento técnico inválido",
        )
    if len(conteudo) > _MAX_DOCUMENTO_SIZE_BYTES:
        raise DomainError(
            f"O arquivo excede o limite máximo de {_MAX_DOCUMENTO_SIZE_BYTES} bytes.",
            type_suffix="documento-excede-tamanho-maximo",
            title="Documento técnico inválido",
        )

    nome = _nome_seguro(arquivo.filename)
    storage_key = f"edificacoes/{edificacao_id}/documentos/{uuid.uuid4()}-{nome}"
    await asyncio.to_thread(
        storage.upload, storage_key, conteudo, content_type=arquivo.content_type or "application/octet-stream"
    )

    # Trava e relê a linha: dois envios simultâneos não podem sobrescrever a lista um do outro.
    await db.refresh(edificacao, with_for_update=True)
    antes = auditoria_service.snapshot(edificacao)  # GT181
    documentos_atuais = edificacao.documentos_tecnicos or {}
    lista_documentos = list(documentos_atuais.get("itens", []))
    lista_documentos.append({"nome": nome, "tipo": tipo, "storage_key": storage_key})

    edificacao.documentos_tecnicos = {"itens": lista_documentos}
    auditoria_service.registrar(db, acao="alterar", objeto=edificacao, antes=antes, usuario_id=usuario.id)
    await db.commit()
    await db.refresh(edificacao)
    return edificacao


@router.get("/{edificacao_id}/documentos/{indice}/download", response_model=DocumentoDownloadRead)
async def baixar_documento_tecnico(
    edificacao_id: uuid.UUID,
    indice: int = Path(ge=0),
    db: AsyncSession = Depends(get_db),
    storage: StorageClient = Depends(get_storage_client),
    _usuario: Usuario = Depends(require_equipe),
) -> DocumentoDownloadRead:
    """URL assinada de um documento de `documentos_tecnicos`, identificado pela posição na lista.

    O cliente nunca informa a chave do storage. Como o `PUT` aceita a lista como JSON livre, só é
    assinada chave sob o prefixo de documentos desta edificação.
    """
    edificacao = await edificacao_service.obter_por_id(db, edificacao_id)
    itens = (edificacao.documentos_tecnicos or {}).get("itens")
    item = itens[indice] if isinstance(itens, list) and indice < len(itens) else None
    chave = item.get("storage_key") if isinstance(item, dict) else None

    prefixo = f"edificacoes/{edificacao_id}/documentos/"
    arquivo = chave.removeprefix(prefixo) if isinstance(chave, str) and chave.startswith(prefixo) else ""
    valida = arquivo not in ("", ".", "..") and "/" not in arquivo and "\\" not in arquivo
    if not valida or not await asyncio.to_thread(storage.exists, chave):
        raise NotFoundError("Documento técnico não encontrado.", type_suffix="documento-nao-encontrado")

    url = await asyncio.to_thread(
        storage.generate_presigned_url, chave, expires_in=DEFAULT_PRESIGNED_URL_EXPIRES_IN_SECONDS
    )
    return DocumentoDownloadRead(url=url, expira_em_segundos=DEFAULT_PRESIGNED_URL_EXPIRES_IN_SECONDS)
