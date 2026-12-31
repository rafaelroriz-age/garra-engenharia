"""Ponto de entrada da API FastAPI — scaffold inicial (BL-02).

Endpoints de domínio (edificações, contratos, autenticação, etc.) são
adicionados em tarefas subsequentes do backlog (BL-06 e seguintes). Ver
`00_docs/arquitetura.md` Seção 7 e `00_docs/projeto/decisoes.md` DEC-05.
"""
import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1.arquivos import router as arquivos_router
from app.api.v1.auth import router as auth_router
from app.api.v1.conteudos import router as conteudos_router
from app.api.v1.contratos import router as contratos_router
from app.api.v1.dados_mestre import router as dados_mestre_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.edificacoes import router as edificacoes_router
from app.api.v1.exportacao import router as exportacao_router
from app.api.v1.fotos import router as fotos_router
from app.api.v1.ia_uso import router as ia_uso_router
from app.api.v1.inspecoes import router as inspecoes_router
from app.api.v1.ocorrencias import router as ocorrencias_router
from app.api.v1.portal import router as portal_router
from app.api.v1.relatorios import router as relatorios_router
from app.api.v1.responsaveis import router as responsaveis_router
from app.api.v1.sugestoes import router as sugestoes_router
from app.api.v1.tokens import router as tokens_router
from app.api.v1.usuarios import router as usuarios_router
from app.api.v1.visitas import router as visitas_router
from app.core.bootstrap import semear_no_boot, verificar_storage_local
from app.core.config import get_settings
from app.core.database import engine
from app.core.exception_handlers import register_exception_handlers
from app.core.middleware import (
    RequestBaseUrlMiddleware,
    RequestIdMiddleware,
    SecurityHeadersMiddleware,
)
from app.core.migrations import aplicar_migrations
from mcp_garra.montagem import ciclo_de_vida as mcp_ciclo_de_vida
from mcp_garra.montagem import instalar as instalar_mcp

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()

# Commit publicado, para conferir um deploy sem abrir o painel. O Render define RENDER_GIT_COMMIT;
# fora dele a versão é nula. É o commit de `main_back`, não o da `main`.
VERSAO_PUBLICADA = os.environ.get("RENDER_GIT_COMMIT", "")[:12] or None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Garante o schema do banco antes de servir tráfego, quando habilitado."""
    if settings.run_migrations_on_startup:
        logger.info("Aplicando migrations Alembic (RUN_MIGRATIONS_ON_STARTUP=true)...")
        await asyncio.to_thread(aplicar_migrations)
        logger.info("Migrations aplicadas com sucesso.")
    if settings.seed_on_startup:
        logger.info("Rodando seeds idempotentes (SEED_ON_STARTUP=true)...")
        await semear_no_boot(settings)
    if settings.storage_provedor == "local":
        estado = await asyncio.to_thread(verificar_storage_local, settings)
        logger.info("Storage local em %s: %s", settings.storage_local_dir, estado)
    async with mcp_ciclo_de_vida():
        yield

# Documentação interativa só em desenvolvimento (OWASP A05, arquitetura.md Seção 10.1).
_docs_habilitados = settings.is_development

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/docs" if _docs_habilitados else None,
    redoc_url="/redoc" if _docs_habilitados else None,
    openapi_url="/openapi.json" if _docs_habilitados else None,
    lifespan=lifespan,
)

app.add_middleware(SecurityHeadersMiddleware, hsts=not settings.is_development)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(RequestBaseUrlMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(dados_mestre_router)
app.include_router(auth_router)
app.include_router(arquivos_router)
app.include_router(edificacoes_router)
app.include_router(contratos_router)
app.include_router(responsaveis_router)
app.include_router(inspecoes_router)
app.include_router(visitas_router)
app.include_router(fotos_router)
app.include_router(ocorrencias_router)
app.include_router(dashboard_router)
app.include_router(portal_router)
app.include_router(relatorios_router)
app.include_router(conteudos_router)
app.include_router(ia_uso_router)
app.include_router(tokens_router)
app.include_router(usuarios_router)
app.include_router(exportacao_router)
app.include_router(sugestoes_router)
instalar_mcp(app)  # MCP do Garra em POST /mcp (token de acesso pessoal)


@app.get("/health", tags=["health"], summary="Healthcheck da API e do PostgreSQL")
async def health() -> dict:
    """Retorna o status da API e a conectividade com o PostgreSQL.

    Sempre responde HTTP 200: o campo `database` indica `ok` ou `unavailable`
    para permitir diagnóstico sem derrubar sondas de liveness simples.
    """
    database_status = "ok"
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Healthcheck: falha ao conectar ao PostgreSQL")
        database_status = "unavailable"

    storage_status = await asyncio.to_thread(verificar_storage_local, settings)
    saudavel = database_status == "ok" and storage_status != "unavailable"

    return {
        "status": "ok" if saudavel else "degraded",
        "app": settings.app_name,
        "versao": VERSAO_PUBLICADA,
        "environment": settings.environment,
        "database": database_status,
        "storage": storage_status,
    }
