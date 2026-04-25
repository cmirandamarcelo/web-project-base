"""
Seed de desenvolvimento: cria um usuário admin padrão se não existir.
Uso: `cd api && uv run python -m scripts.seed`
"""

import asyncio
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import hash_password
from app.models.usuario import Usuario, UsuarioRole

ADMIN_EMAIL = "admin@kern.com.br"
ADMIN_PASSWORD = "kern-admin-2026"


async def run() -> int:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    sm = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with sm() as db:
        exists = await db.execute(select(Usuario).where(Usuario.email == ADMIN_EMAIL))
        if exists.scalar_one_or_none():
            print(f"ok — {ADMIN_EMAIL} ja existe")
            await engine.dispose()
            return 0
        admin = Usuario(
            nome="Admin Kern",
            email=ADMIN_EMAIL,
            senha_hash=hash_password(ADMIN_PASSWORD),
            role=UsuarioRole.admin,
        )
        db.add(admin)
        await db.commit()
        print(f"ok — criado {ADMIN_EMAIL} / senha={ADMIN_PASSWORD}")
    await engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(run()))
