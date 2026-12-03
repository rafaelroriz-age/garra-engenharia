"""Exportação integral em ZIP (GT182, cláusula 5.5 do contrato revisado).

Só o perfil `auditor` (administrador) exporta: o ZIP leva todos os dados de todas as
edificações. O arquivo é gerado em disco (`exportacao_service.gerar_exportacao`),
enviado em streaming por `FileResponse` e apagado depois do envio.
"""
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.background import BackgroundTask

from app.api.deps import require_auditor
from app.core.database import get_db
from app.models import Usuario
from app.services.exportacao_service import gerar_exportacao
from app.services.storage import StorageClient, get_storage_client

router = APIRouter(prefix="/api/v1/exportacao", tags=["exportacao"])


@router.get(
    "",
    response_class=FileResponse,
    summary="Exportação integral dos dados em ZIP (JSON + arquivos)",
    responses={
        200: {
            "content": {"application/zip": {}},
            "description": "ZIP com dados/*.json, arquivos/, esquema JSON e LEIAME.txt.",
        },
        403: {"description": "Só o perfil auditor exporta."},
    },
)
async def exportar(
    db: AsyncSession = Depends(get_db),
    storage: StorageClient = Depends(get_storage_client),
    usuario: Usuario = Depends(require_auditor),
) -> FileResponse:
    caminho = await gerar_exportacao(db, storage)
    nome = f"garra-exportacao-{datetime.now(UTC).strftime('%Y-%m-%d')}.zip"
    return FileResponse(
        caminho,
        media_type="application/zip",
        filename=nome,
        headers={"Cache-Control": "private, no-store"},
        background=BackgroundTask(caminho.unlink, missing_ok=True),
    )
