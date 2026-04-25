from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_usuario
from app.core.logging import logger
from app.core.rate_limit import limiter
from app.core.security import create_access_token, create_refresh_token
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.auth import LoginRequest, TokenResponse, UsuarioOut
from app.services.auth_service import AuthError, autenticar

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")  # pyright: ignore[reportUnknownMemberType,reportUntypedFunctionDecorator]
async def login(
    request: Request,  # required by slowapi
    body: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    try:
        usuario = await autenticar(
            db,
            email=body.email,
            senha=body.senha.get_secret_value(),
        )
    except AuthError as exc:
        logger.warning(
            "login_failed",
            email=body.email,
            ip=request.client.host if request.client else "unknown",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_credentials", "message": "Invalid credentials"},
        ) from exc

    usuario.ultimo_login = datetime.now(UTC)
    await db.commit()

    logger.info(
        "login_succeeded",
        user_id=str(usuario.id),
        role=usuario.role.value,
        ip=request.client.host if request.client else "unknown",
    )

    access = create_access_token(subject=str(usuario.id), role=usuario.role.value)
    refresh = create_refresh_token(subject=str(usuario.id))
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.get("/me", response_model=UsuarioOut)
async def me(current: Annotated[Usuario, Depends(get_current_usuario)]) -> Usuario:
    return current
