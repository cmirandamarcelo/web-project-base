from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCreate, UsuarioUpdate


class UsuarioServiceError(Exception):
    """Erro base para falhas do service de Usuario."""


class UsuarioNaoEncontradoError(UsuarioServiceError):
    """Usuário com o ID solicitado não existe."""


class EmailJaCadastradoError(UsuarioServiceError):
    """Email já está em uso por outro usuário."""


class AutoAlteracaoProibidaError(UsuarioServiceError):
    """Admin tentou alterar próprio role ou se desativar."""


class SenhaAtualIncorretaError(UsuarioServiceError):
    """A senha atual fornecida não confere com o hash armazenado."""


def _bloquear_auto_alteracao(alvo: Usuario, current_user: Usuario, acao: str) -> None:
    """Levanta AutoAlteracaoProibidaError se alvo == current_user."""
    if alvo.id == current_user.id:
        raise AutoAlteracaoProibidaError(f"cannot {acao} yourself")


async def _email_em_uso_por_outro(
    db: AsyncSession, email: str, excluir_id: UUID | None = None
) -> bool:
    stmt = select(Usuario).where(Usuario.email == email)
    if excluir_id is not None:
        stmt = stmt.where(Usuario.id != excluir_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none() is not None


async def criar_usuario(db: AsyncSession, payload: UsuarioCreate) -> Usuario:
    if await _email_em_uso_por_outro(db, payload.email):
        raise EmailJaCadastradoError(payload.email)
    u = Usuario(
        nome=payload.nome,
        email=payload.email,
        senha_hash=hash_password(payload.senha.get_secret_value()),
        role=payload.role,
        ativo=True,
    )
    db.add(u)
    try:
        await db.flush()
    except IntegrityError as exc:
        # Race: another concurrent creation won the unique constraint.
        # Treat as duplicate email rather than letting a 500 surface.
        await db.rollback()
        raise EmailJaCadastradoError(payload.email) from exc
    await db.refresh(u)
    return u


async def buscar_usuario(db: AsyncSession, alvo_id: UUID) -> Usuario:
    result = await db.execute(select(Usuario).where(Usuario.id == alvo_id))
    u = result.scalar_one_or_none()
    if u is None:
        raise UsuarioNaoEncontradoError(str(alvo_id))
    return u


async def atualizar_usuario(
    db: AsyncSession,
    *,
    alvo_id: UUID,
    payload: UsuarioUpdate,
    current_user: Usuario,
) -> Usuario:
    alvo = await buscar_usuario(db, alvo_id)
    dados = payload.model_dump(exclude_unset=True)

    # Regras anti-auto-lockout
    if alvo.id == current_user.id:
        if "role" in dados and dados["role"] != alvo.role:
            raise AutoAlteracaoProibidaError("cannot change own role")
        if "ativo" in dados and dados["ativo"] is False:
            raise AutoAlteracaoProibidaError("cannot deactivate yourself")

    if (
        "email" in dados
        and dados["email"] != alvo.email
        and await _email_em_uso_por_outro(db, dados["email"], excluir_id=alvo.id)
    ):
        raise EmailJaCadastradoError(dados["email"])

    for campo, valor in dados.items():
        setattr(alvo, campo, valor)

    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise EmailJaCadastradoError(dados.get("email", "")) from exc
    await db.refresh(alvo)
    return alvo


async def desativar_usuario(db: AsyncSession, *, alvo_id: UUID, current_user: Usuario) -> Usuario:
    alvo = await buscar_usuario(db, alvo_id)
    _bloquear_auto_alteracao(alvo, current_user, "deactivate")
    alvo.ativo = False
    await db.flush()
    await db.refresh(alvo)
    return alvo


async def listar_usuarios(
    db: AsyncSession,
    *,
    incluir_inativos: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> list[Usuario]:
    stmt = select(Usuario)
    if not incluir_inativos:
        stmt = stmt.where(Usuario.ativo.is_(True))
    stmt = stmt.order_by(Usuario.criado_em.desc(), Usuario.id).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def mudar_senha(
    db: AsyncSession,
    *,
    usuario: Usuario,
    senha_atual: str,
    senha_nova: str,
) -> None:
    """Usuário troca a própria senha — exige confirmar a atual."""
    if not verify_password(senha_atual, usuario.senha_hash):
        raise SenhaAtualIncorretaError()
    usuario.senha_hash = hash_password(senha_nova)
    await db.flush()


async def redefinir_senha(
    db: AsyncSession,
    *,
    alvo_id: UUID,
    senha_nova: str,
    current_user: Usuario,
) -> None:
    """Admin redefine senha de outro usuário (sem precisar da antiga)."""
    alvo = await buscar_usuario(db, alvo_id)
    _bloquear_auto_alteracao(alvo, current_user, "redefine password for")
    alvo.senha_hash = hash_password(senha_nova)
    await db.flush()
