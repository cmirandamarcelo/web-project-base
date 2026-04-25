from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_usuario, require_admin
from app.core.logging import logger
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.usuario import (
    MudarSenhaRequest,
    RedefinirSenhaRequest,
    UsuarioCreate,
    UsuarioOut,
    UsuarioUpdate,
)
from app.services.usuario_service import (
    AutoAlteracaoProibidaError,
    EmailJaCadastradoError,
    SenhaAtualIncorretaError,
    UsuarioNaoEncontradoError,
    atualizar_usuario,
    buscar_usuario,
    criar_usuario,
    desativar_usuario,
    listar_usuarios,
    mudar_senha,
    redefinir_senha,
)

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


# 1. GET "" (listar)
@router.get("", response_model=list[UsuarioOut])
async def listar(
    _: Annotated[Usuario, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    incluir_inativos: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[Usuario]:
    return await listar_usuarios(db, incluir_inativos=incluir_inativos, limit=limit, offset=offset)


# 2. POST "" (criar)
@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
async def criar(
    payload: UsuarioCreate,
    current: Annotated[Usuario, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Usuario:
    try:
        u = await criar_usuario(db, payload)
    except EmailJaCadastradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "email_em_uso", "message": "Email already in use"},
        ) from exc
    await db.commit()
    logger.info("usuario_criado", actor=str(current.id), criado_id=str(u.id))
    return u


# 3. PATCH "/me/senha" — MUST be declared BEFORE /{usuario_id} routes
# (FastAPI matches in declaration order; without this ordering, "me" would be
# interpreted as a UUID path param, returning 422 instead of the correct response.)
@router.patch("/me/senha", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")  # pyright: ignore[reportUnknownMemberType,reportUntypedFunctionDecorator]
async def mudar_propria_senha(
    request: Request,
    payload: MudarSenhaRequest,
    current: Annotated[Usuario, Depends(get_current_usuario)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    try:
        await mudar_senha(
            db,
            usuario=current,
            senha_atual=payload.senha_atual.get_secret_value(),
            senha_nova=payload.senha_nova.get_secret_value(),
        )
    except SenhaAtualIncorretaError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "senha_atual_incorreta", "message": "Current password incorrect"},
        ) from exc
    await db.commit()
    logger.info("senha_alterada_pelo_proprio_usuario", actor=str(current.id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# 4. GET "/{usuario_id}" (detalhe)
@router.get("/{usuario_id}", response_model=UsuarioOut)
async def detalhe(
    usuario_id: UUID,
    _: Annotated[Usuario, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Usuario:
    try:
        return await buscar_usuario(db, usuario_id)
    except UsuarioNaoEncontradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "usuario_nao_encontrado", "message": "User not found"},
        ) from exc


# 5. PATCH "/{usuario_id}" (atualizar)
@router.patch("/{usuario_id}", response_model=UsuarioOut)
async def atualizar(
    usuario_id: UUID,
    payload: UsuarioUpdate,
    current: Annotated[Usuario, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Usuario:
    try:
        u = await atualizar_usuario(db, alvo_id=usuario_id, payload=payload, current_user=current)
    except UsuarioNaoEncontradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "usuario_nao_encontrado", "message": "User not found"},
        ) from exc
    except EmailJaCadastradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "email_em_uso", "message": "Email already in use"},
        ) from exc
    except AutoAlteracaoProibidaError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "auto_alteracao_proibida", "message": str(exc)},
        ) from exc
    await db.commit()
    logger.info("usuario_atualizado", actor=str(current.id), alvo=str(u.id))
    return u


# 6. DELETE "/{usuario_id}" (desativar)
@router.delete("/{usuario_id}", response_model=UsuarioOut)
async def desativar(
    usuario_id: UUID,
    current: Annotated[Usuario, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Usuario:
    try:
        u = await desativar_usuario(db, alvo_id=usuario_id, current_user=current)
    except UsuarioNaoEncontradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "usuario_nao_encontrado", "message": "User not found"},
        ) from exc
    except AutoAlteracaoProibidaError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "auto_alteracao_proibida", "message": str(exc)},
        ) from exc
    await db.commit()
    logger.info("usuario_desativado", actor=str(current.id), alvo=str(u.id))
    return u


# 7. POST "/{usuario_id}/redefinir-senha" (redefinir — admin only)
@router.post("/{usuario_id}/redefinir-senha", status_code=status.HTTP_204_NO_CONTENT)
async def redefinir_senha_de_outro(
    usuario_id: UUID,
    payload: RedefinirSenhaRequest,
    current: Annotated[Usuario, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    try:
        await redefinir_senha(
            db,
            alvo_id=usuario_id,
            senha_nova=payload.senha_nova.get_secret_value(),
            current_user=current,
        )
    except UsuarioNaoEncontradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "usuario_nao_encontrado", "message": "User not found"},
        ) from exc
    except AutoAlteracaoProibidaError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "auto_alteracao_proibida", "message": str(exc)},
        ) from exc
    await db.commit()
    logger.info("senha_redefinida_por_admin", actor=str(current.id), alvo=str(usuario_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
