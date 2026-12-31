"""Endpoints de Contrato (BL-09, RF-02, RF-12, RN-06, RN-09, `00_docs/arquitetura.md` Seção 4).

- `GET /contratos` — lista paginada, filtro por tipo, status, edificação e período (RF-09).
- `POST /contratos` — cria contrato com executoras e NBRs em cascata (cria também a Inspeção 1:1).
- `GET /contratos/{id}` — detalhe completo (executoras, NBRs, inspeção).
- `PUT /contratos/{id}` — atualiza contrato substituindo executoras e NBRs.
- `POST /contratos/ler-art` — lê número da ART, RNP, profissional e contratante de uma ART em PDF.

Leitura liberada à equipe (`auditor`/`auxiliar`); escrita restrita ao `auditor`
(RN-18, DEC-27) — contrato é ato administrativo, não dado de campo.
"""
import uuid
from datetime import date

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_auditor, require_equipe
from app.core.database import get_db
from app.core.errors import DomainError
from app.models import Contrato, Usuario
from app.schemas.art import ArtLida
from app.schemas.common import PaginatedResponse
from app.schemas.contrato import (
    ContratoCreatePayload,
    ContratoDetalhe,
    ContratoRead,
    ContratoUpdatePayload,
)
from app.services import art_leitor, contrato_service

router = APIRouter(prefix="/api/v1/contratos", tags=["contratos"])

# Uma ART tem 1 a 2 páginas (~200 KB); 10 MB cobre PDFs com imagem embutida.
_MAX_ART_BYTES = 10 * 1024 * 1024


@router.post("/ler-art", response_model=ArtLida)
async def ler_art(
    arquivo: UploadFile = File(...),
    _usuario: Usuario = Depends(require_auditor),
) -> ArtLida:
    """Lê os dados de uma ART em PDF (não grava nada). 422 se o arquivo não tem texto legível."""
    conteudo = await arquivo.read(_MAX_ART_BYTES + 1)
    if len(conteudo) > _MAX_ART_BYTES:
        raise DomainError(
            "A ART excede o limite de 10 MB.", type_suffix="art-excede-tamanho-maximo", title="ART inválida"
        )
    texto = art_leitor.texto_do_pdf(conteudo)
    if not texto.strip():
        raise DomainError(
            "Não foi possível ler texto deste arquivo. Envie o PDF da ART emitido pelo CREA (não uma foto ou "
            "digitalização).",
            type_suffix="art-sem-texto",
            title="ART ilegível",
        )
    return ArtLida(**art_leitor.extrair_dados_art(texto))


@router.get("", response_model=PaginatedResponse[ContratoRead])
async def listar_contratos(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    tipo_servico: str | None = Query(None),
    status_contrato: str | None = Query(None, alias="status"),
    edificacao_id: uuid.UUID | None = Query(None),
    data_de: date | None = Query(None, description="Início do contrato a partir desta data (inclusive)."),
    data_ate: date | None = Query(None, description="Início do contrato até esta data (inclusive)."),
    db: AsyncSession = Depends(get_db),
    _usuario: Usuario = Depends(require_equipe),
) -> PaginatedResponse:
    """Lista contratos paginados, com filtro opcional por tipo de serviço, status, edificação e período de início."""
    items, total = await contrato_service.listar(
        db,
        page=page,
        page_size=page_size,
        tipo_servico=tipo_servico,
        status_contrato=status_contrato,
        edificacao_id=edificacao_id,
        data_de=data_de,
        data_ate=data_ate,
    )
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=ContratoDetalhe, status_code=status.HTTP_201_CREATED)
async def criar_contrato(
    dados: ContratoCreatePayload,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(require_auditor),
) -> Contrato:
    """Cria um contrato com N empresas executoras e N NBRs (RN-06, RF-12), e a Inspeção originada."""
    return await contrato_service.criar(db, dados, usuario_id=usuario.id)


@router.get("/{contrato_id}", response_model=ContratoDetalhe)
async def obter_contrato(
    contrato_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _usuario: Usuario = Depends(require_equipe),
) -> Contrato:
    """Detalhe completo do contrato, incluindo executoras, NBRs e inspeção."""
    return await contrato_service.obter_por_id(db, contrato_id)


@router.put("/{contrato_id}", response_model=ContratoDetalhe)
async def atualizar_contrato(
    contrato_id: uuid.UUID,
    dados: ContratoUpdatePayload,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(require_auditor),
) -> Contrato:
    """Atualiza um contrato, substituindo integralmente suas executoras e NBRs."""
    return await contrato_service.atualizar(db, contrato_id, dados, usuario_id=usuario.id)
