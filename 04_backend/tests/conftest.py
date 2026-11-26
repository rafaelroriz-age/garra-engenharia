"""Fixtures compartilhadas dos testes de integração (BL-04).

Usa `NullPool` para o engine assíncrono de testes: cada operação abre/fecha
uma conexão física própria, evitando problemas de reuso de conexão do
`asyncpg` observados no Windows com `ProactorEventLoop` quando o pool padrão
(`QueuePool`) é compartilhado entre fixtures/testes.
"""
import os

# R-33: os testes nunca usam o provedor de IA real. Variável de ambiente tem prioridade sobre o
# `.env` no pydantic-settings, então isto vence `LEGENDA_IA_PROVEDOR=deepseek` e a chave real que
# o `04_backend/.env` possa ter. Precisa rodar antes de `get_settings()` e dos imports do app.
# Chave vazia vira `SecretStr("")`, que `_validar_segredos_de_producao` trata como ausente.
os.environ["LEGENDA_IA_PROVEDOR"] = "fake"
os.environ["DEEPSEEK_API_KEY"] = ""

import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal

settings = get_settings()

test_engine = create_async_engine(settings.database_url, poolclass=NullPool, future=True)
TestSessionLocal = async_sessionmaker(bind=test_engine, expire_on_commit=False)

# A API sob teste (`get_db`) também precisa do NullPool: cada `TestClient` roda em um
# event loop próprio e o asyncpg não permite reaproveitar conexão do pool entre loops.
AsyncSessionLocal.configure(bind=test_engine)


@pytest_asyncio.fixture
async def db_session():
    """Sessão async de banco de dados isolada por teste (conexão própria via NullPool)."""
    async with TestSessionLocal() as session:
        yield session
