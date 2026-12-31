"""Endpoints de Inspeção (BL-10, RF-03, `00_docs/arquitetura.md` Seção 4).

- `GET /inspecoes/{id}` — detalhe da inspeção com visitas (ordenadas por `seq_numero`).
- `POST /inspecoes/{id}/visitas` — cria visita de fiscalização (RN-01, RN-02).

Dados de campo: liberados à equipe (`auditor`/`auxiliar`), com autoria gravada
em `Visita.criado_por_id` (RN-18, DEC-27).
"""
import uuid
from collections.abc import Callable

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_storage_factory, require_equipe
from app.core.database import get_db
from app.models import Usuario, Visita
from app.schemas.inspecao import InspecaoDetalhe
from app.schemas.visita import VisitaComDetalhes, VisitaCreatePayload
from app.services import foto_service, inspecao_service, visita_service
from app.services.storage.base import StorageClient

router = APIRouter(prefix="/api/v1/inspecoes", tags=["inspecoes"])


@router.get("/{inspecao_id}", response_model=InspecaoDetalhe)
async def obter_inspecao(
    inspecao_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _usuario: Usuario = Depends(require_equipe),
    abrir_storage: Callable[[], StorageClient] = Depends(get_storage_factory),
) -> InspecaoDetalhe:
    """Detalhe da inspeção com visitas, equipe, medições e fotos vinculadas."""
    leitura = InspecaoDetalhe.model_validate(await inspecao_service.obter_por_id(db, inspecao_id))
    await foto_service.assinar_urls([foto for visita in leitura.visitas for foto in visita.fotos], abrir_storage)
    return leitura


@router.post("/{inspecao_id}/visitas", response_model=VisitaComDetalhes, status_code=status.HTTP_201_CREATED)
async def criar_visita(
    inspecao_id: uuid.UUID,
    dados: VisitaCreatePayload,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(require_equipe),
) -> Visita:
    """Cria uma visita de fiscalização, com `seq_numero` atribuído automaticamente (RN-01)."""
    return await visita_service.criar_visita(db, inspecao_id, dados, criado_por_id=usuario.id)
