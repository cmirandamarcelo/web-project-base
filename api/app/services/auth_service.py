from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.usuario import Usuario


class AuthError(Exception):
    """Falha de autenticação — credenciais inválidas ou usuário inativo."""


# Pre-computed bcrypt hash of an arbitrary string. Used as a dummy comparison
# target when authenticating an email that doesn't exist, so the request takes
# the same time as a real verify (~180ms). This prevents timing attacks that
# would otherwise let an attacker enumerate valid emails by measuring response
# time (≈3ms = email not found, ≈180ms = email found).
_DUMMY_HASH = hash_password("dummy-password-for-constant-time-auth")


async def autenticar(db: AsyncSession, *, email: str, senha: str) -> Usuario:
    result = await db.execute(select(Usuario).where(Usuario.email == email))
    usuario = result.scalar_one_or_none()

    # Always run verify_password to keep the response time constant whether or
    # not the email exists. Use the user's real hash if found, else the dummy.
    senha_hash = usuario.senha_hash if usuario is not None else _DUMMY_HASH
    senha_valida = verify_password(senha, senha_hash)

    if usuario is None or not usuario.ativo or not senha_valida:
        raise AuthError("invalid credentials")
    return usuario
