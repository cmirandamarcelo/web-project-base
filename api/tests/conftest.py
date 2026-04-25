import asyncio
from collections.abc import AsyncGenerator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.usuario import Usuario, UsuarioRole


@pytest.fixture(scope="session")
def event_loop() -> Any:
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine() -> AsyncGenerator[Any, None]:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db(test_engine: Any) -> AsyncGenerator[AsyncSession, None]:
    connection = await test_engine.connect()
    transaction = await connection.begin()
    sessionmaker = async_sessionmaker(bind=connection, expire_on_commit=False, class_=AsyncSession)
    session = sessionmaker()
    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()


@pytest_asyncio.fixture
async def client(db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def operador(db: AsyncSession) -> Usuario:
    u = Usuario(
        nome="Op Teste",
        email="op@test.com",
        senha_hash=hash_password("senha-teste-12"),
        role=UsuarioRole.operador,
    )
    db.add(u)
    await db.flush()
    await db.refresh(u)
    return u


@pytest_asyncio.fixture
async def admin(db: AsyncSession) -> Usuario:
    u = Usuario(
        nome="Admin Teste",
        email="admin@test.com",
        senha_hash=hash_password("senha-teste-12"),
        role=UsuarioRole.admin,
    )
    db.add(u)
    await db.flush()
    await db.refresh(u)
    return u


@pytest_asyncio.fixture
async def outro_admin(db: AsyncSession) -> Usuario:
    u = Usuario(
        nome="Outro Admin",
        email="admin2@test.com",
        senha_hash=hash_password("senha-teste-12"),
        role=UsuarioRole.admin,
    )
    db.add(u)
    await db.flush()
    await db.refresh(u)
    return u


def _auth_header_for(usuario: Usuario) -> dict[str, str]:
    from app.core.security import create_access_token

    token = create_access_token(subject=str(usuario.id), role=usuario.role.value)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def client_admin(client: AsyncClient, admin: Usuario) -> AsyncClient:
    client.headers.update(_auth_header_for(admin))
    return client


@pytest_asyncio.fixture
async def client_operador(client: AsyncClient, operador: Usuario) -> AsyncClient:
    client.headers.update(_auth_header_for(operador))
    return client
