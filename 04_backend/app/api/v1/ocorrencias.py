"""Endpoints de Ocorrência (BL-14, RF-04, RN-03, RN-05, RN-10).

- `GET /inspecoes/{id}/ocorrencias` — lista ocorrências da inspeção, com filtros opcionais.
- `POST /inspecoes/{id}/ocorrencias` — cria ocorrência para a inspeção.
- `GET /ocorrencias/{id}` — detalhe da ocorrência.
- `PUT /ocorrencias/{id}` — atualiza ocorrência.
- `DELETE /ocorrencias/{id}` — remove ocorrência.

Dados de campo: liberados à equipe (`auditor`/`auxiliar`), com autoria gravada
em `Ocorrencia.criado_por_id` (RN-18, DEC-27).
"""
import uuid
from collections.abc import Callable

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_storage_factory, require_equipe
from app.core.database import get_db
from app.models import Ocorrencia, Usuario
from app.schemas.common import PaginatedResponse
from app.schemas.ocorrencia import OcorrenciaCreate, OcorrenciaRead
from app.services import foto_service, ocorrencia_service
from app.services.storage.base import StorageClient

router = APIRouter(prefix="/api/v1", tags=["ocorrencias"])


async def _para_leitura(ocorrencia: Ocorrencia, abrir_storage: Callable[[], StorageClient]) -> OcorrenciaRead:
    """Schema de leitura com as fotos e suas URLs assinadas; o objeto ORM não é alterado (T195)."""
    leitura = OcorrenciaRead.model_validate(ocorrencia)
    await foto_service.assinar_urls(leitura.fotos, abrir_storage)
    return leitura


@router.get("/inspecoes/{inspecao_id}/ocorrencias", response_model=PaginatedResponse[OcorrenciaRead])
async def listar_ocorrencias_da_inspecao(
    inspecao_id: uuid.UUID,
    sistema_id: uuid.UUID | None = Query(None),
    grau_risco: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    _usuario: Usuario = Depends(require_equipe),
    abrir_storage: Callable[[], StorageClient] = Depends(get_storage_factory),
) -> PaginatedResponse:
    """Lista ocorrências da inspeção com filtros opcionais por sistema e grau de risco."""
    itens = await ocorrencia_service.listar_por_inspecao(
        db,
        inspecao_id=inspecao_id,
        sistema_id=sistema_id,
        grau_risco=grau_risco,
    )
    leituras = [OcorrenciaRead.model_validate(item) for item in itens]
    await foto_service.assinar_urls([foto for leitura in leituras for foto in leitura.fotos], abrir_storage)
    return PaginatedResponse(items=leituras, total=len(leituras), page=1, page_size=len(leituras) or 1)


@router.post("/inspecoes/{inspecao_id}/ocorrencias", response_model=OcorrenciaRead, status_code=status.HTTP_201_CREATED)
async def criar_ocorrencia(
    inspecao_id: uuid.UUID,
    dados: OcorrenciaCreate,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(require_equipe),
) -> Ocorrencia:
    """Cria uma nova ocorrência vinculada a uma inspeção."""
    return await ocorrencia_service.criar(
        db, inspecao_id=inspecao_id, dados=dados, criado_por_id=usuario.id
    )


@router.get("/ocorrencias/{ocorrencia_id}", response_model=OcorrenciaRead)
async def obter_ocorrencia(
    ocorrencia_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _usuario: Usuario = Depends(require_equipe),
    abrir_storage: Callable[[], StorageClient] = Depends(get_storage_factory),
) -> OcorrenciaRead:
    """Retorna uma ocorrência específica."""
    return await _para_leitura(await ocorrencia_service.obter_por_id(db, ocorrencia_id), abrir_storage)


@router.put("/ocorrencias/{ocorrencia_id}", response_model=OcorrenciaRead)
async def atualizar_ocorrencia(
    ocorrencia_id: uuid.UUID,
    dados: OcorrenciaCreate,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(require_equipe),
    abrir_storage: Callable[[], StorageClient] = Depends(get_storage_factory),
) -> OcorrenciaRead:
    """Atualiza uma ocorrência existente."""
    ocorrencia = await ocorrencia_service.atualizar(db, ocorrencia_id, dados, usuario_id=usuario.id)
    return await _para_leitura(ocorrencia, abrir_storage)


@router.delete("/ocorrencias/{ocorrencia_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover_ocorrencia(
    ocorrencia_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(require_equipe),
) -> None:
    """Remove uma ocorrência existente."""
    await ocorrencia_service.remover(db, ocorrencia_id, usuario_id=usuario.id)
