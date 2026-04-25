from collections.abc import Awaitable, Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.core.security import decode_token
from app.db.session import get_db
from app.models.usuario import Usuario, UsuarioRole

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_usuario(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Usuario:
    if credentials is None:
        logger.warning("auth_token_missing")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "missing_token", "message": "Authentication required"},
        )
    try:
        payload = decode_token(credentials.credentials)
    except ValueError as exc:
        logger.warning("auth_token_invalid", reason=str(exc))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_token", "message": str(exc)},
        ) from exc

    if payload.get("type") != "access":
        logger.warning("auth_token_wrong_type", type=payload.get("type"))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "wrong_token_type", "message": "Expected access token"},
        )

    user_id = payload.get("sub")
    if not user_id:
        logger.warning("auth_token_missing_sub")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_token", "message": "Token missing subject"},
        )

    result = await db.execute(select(Usuario).where(Usuario.id == UUID(user_id)))
    usuario = result.scalar_one_or_none()
    if usuario is None or not usuario.ativo:
        logger.warning("auth_user_inactive_or_missing", user_id=user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_credentials", "message": "User not found or inactive"},
        )
    return usuario


def require_role(*roles: UsuarioRole) -> Callable[..., Awaitable[Usuario]]:
    async def checker(
        current: Annotated[Usuario, Depends(get_current_usuario)],
    ) -> Usuario:
        if current.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "forbidden", "message": "Insufficient role"},
            )
        return current

    return checker


require_admin = require_role(UsuarioRole.admin)
require_operador = require_role(UsuarioRole.admin, UsuarioRole.operador)
