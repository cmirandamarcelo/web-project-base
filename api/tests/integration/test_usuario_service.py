from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password
from app.models.usuario import Usuario, UsuarioRole
from app.schemas.usuario import UsuarioCreate, UsuarioUpdate
from app.services.usuario_service import (
    AutoAlteracaoProibidaError,
    EmailJaCadastradoError,
    UsuarioNaoEncontradoError,
    atualizar_usuario,
    criar_usuario,
    desativar_usuario,
    listar_usuarios,
)


# criar_usuario
async def test_criar_usuario_persiste_com_senha_hashed(db: AsyncSession) -> None:
    payload = UsuarioCreate(
        nome="Novo Op",
        email="novo@test.com",
        senha="senha-teste-12-aqui",
        role=UsuarioRole.operador,
    )
    u = await criar_usuario(db, payload)
    assert u.id is not None
    assert u.email == "novo@test.com"
    assert u.role == UsuarioRole.operador
    assert u.ativo is True
    # senha foi hashed
    assert u.senha_hash != "senha-teste-12-aqui"
    assert verify_password("senha-teste-12-aqui", u.senha_hash)


async def test_criar_usuario_rejeita_email_duplicado(db: AsyncSession, operador: Usuario) -> None:
    payload = UsuarioCreate(
        nome="Outro",
        email=operador.email,  # mesmo email do operador existente
        senha="senha-teste-12",
        role=UsuarioRole.operador,
    )
    with pytest.raises(EmailJaCadastradoError):
        await criar_usuario(db, payload)


# atualizar_usuario
async def test_atualizar_usuario_aplica_apenas_campos_fornecidos(
    db: AsyncSession, operador: Usuario
) -> None:
    payload = UsuarioUpdate(nome="Nome Atualizado")
    atualizado = await atualizar_usuario(
        db, alvo_id=operador.id, payload=payload, current_user=operador
    )
    assert atualizado.nome == "Nome Atualizado"
    # email/role/ativo permanecem
    assert atualizado.email == operador.email
    assert atualizado.role == operador.role
    assert atualizado.ativo is True


async def test_atualizar_usuario_inexistente_levanta(db: AsyncSession, admin: Usuario) -> None:
    payload = UsuarioUpdate(nome="X")
    with pytest.raises(UsuarioNaoEncontradoError):
        await atualizar_usuario(db, alvo_id=uuid4(), payload=payload, current_user=admin)


async def test_atualizar_proprio_role_e_proibido(db: AsyncSession, admin: Usuario) -> None:
    payload = UsuarioUpdate(role=UsuarioRole.operador)
    with pytest.raises(AutoAlteracaoProibidaError):
        await atualizar_usuario(db, alvo_id=admin.id, payload=payload, current_user=admin)


async def test_atualizar_proprio_ativo_para_false_e_proibido(
    db: AsyncSession, admin: Usuario
) -> None:
    payload = UsuarioUpdate(ativo=False)
    with pytest.raises(AutoAlteracaoProibidaError):
        await atualizar_usuario(db, alvo_id=admin.id, payload=payload, current_user=admin)


async def test_atualizar_proprio_nome_e_email_e_permitido(db: AsyncSession, admin: Usuario) -> None:
    payload = UsuarioUpdate(nome="Admin Novo Nome", email="novo-email@test.com")
    atualizado = await atualizar_usuario(db, alvo_id=admin.id, payload=payload, current_user=admin)
    assert atualizado.nome == "Admin Novo Nome"
    assert atualizado.email == "novo-email@test.com"
    # role and ativo must NOT change for self-update of allowed fields
    assert atualizado.role == UsuarioRole.admin
    assert atualizado.ativo is True


async def test_atualizar_email_para_um_ja_existente_falha(
    db: AsyncSession, admin: Usuario, operador: Usuario
) -> None:
    payload = UsuarioUpdate(email=operador.email)
    with pytest.raises(EmailJaCadastradoError):
        await atualizar_usuario(db, alvo_id=admin.id, payload=payload, current_user=admin)


# desativar_usuario
async def test_desativar_usuario_seta_ativo_false(
    db: AsyncSession, admin: Usuario, operador: Usuario
) -> None:
    desativado = await desativar_usuario(db, alvo_id=operador.id, current_user=admin)
    assert desativado.ativo is False


async def test_desativar_a_si_mesmo_e_proibido(db: AsyncSession, admin: Usuario) -> None:
    with pytest.raises(AutoAlteracaoProibidaError):
        await desativar_usuario(db, alvo_id=admin.id, current_user=admin)


async def test_desativar_inexistente_levanta(db: AsyncSession, admin: Usuario) -> None:
    with pytest.raises(UsuarioNaoEncontradoError):
        await desativar_usuario(db, alvo_id=uuid4(), current_user=admin)


# listar_usuarios
async def test_listar_usuarios_filtra_por_ativo_default(
    db: AsyncSession, admin: Usuario, operador: Usuario
) -> None:
    # Desativa o operador
    operador.ativo = False
    await db.flush()

    apenas_ativos = await listar_usuarios(db, incluir_inativos=False)
    ids = {u.id for u in apenas_ativos}
    assert admin.id in ids
    assert operador.id not in ids


async def test_listar_usuarios_pode_incluir_inativos(
    db: AsyncSession, admin: Usuario, operador: Usuario
) -> None:
    operador.ativo = False
    await db.flush()

    todos = await listar_usuarios(db, incluir_inativos=True)
    ids = {u.id for u in todos}
    assert admin.id in ids
    assert operador.id in ids


async def test_listar_usuarios_pagina(
    db: AsyncSession, admin: Usuario, operador: Usuario, outro_admin: Usuario
) -> None:
    primeira = await listar_usuarios(db, limit=2, offset=0)
    segunda = await listar_usuarios(db, limit=2, offset=2)
    assert len(primeira) == 2
    assert len(segunda) >= 1
    # sem repetição entre páginas
    primeira_ids = {u.id for u in primeira}
    segunda_ids = {u.id for u in segunda}
    assert primeira_ids.isdisjoint(segunda_ids)


# mudar_senha (próprio usuário)
async def test_mudar_senha_aceita_senha_atual_correta(db: AsyncSession, operador: Usuario) -> None:
    from app.services.usuario_service import mudar_senha

    await mudar_senha(
        db,
        usuario=operador,
        senha_atual="senha-teste-12",
        senha_nova="nova-senha-12-aqui",
    )
    # senha foi atualizada
    assert verify_password("nova-senha-12-aqui", operador.senha_hash)
    assert not verify_password("senha-teste-12", operador.senha_hash)


async def test_mudar_senha_rejeita_senha_atual_errada(db: AsyncSession, operador: Usuario) -> None:
    from app.services.usuario_service import SenhaAtualIncorretaError, mudar_senha

    with pytest.raises(SenhaAtualIncorretaError):
        await mudar_senha(
            db,
            usuario=operador,
            senha_atual="senha-errada",
            senha_nova="nova-senha-12-aqui",
        )


# redefinir_senha (admin redefine outro)
async def test_redefinir_senha_atualiza_hash(
    db: AsyncSession, admin: Usuario, operador: Usuario
) -> None:
    from app.services.usuario_service import redefinir_senha

    await redefinir_senha(
        db,
        alvo_id=operador.id,
        senha_nova="senha-redefinida-12",
        current_user=admin,
    )
    await db.refresh(operador)
    assert verify_password("senha-redefinida-12", operador.senha_hash)


async def test_redefinir_senha_a_si_mesmo_e_proibido(db: AsyncSession, admin: Usuario) -> None:
    from app.services.usuario_service import redefinir_senha

    with pytest.raises(AutoAlteracaoProibidaError):
        await redefinir_senha(
            db,
            alvo_id=admin.id,
            senha_nova="qualquer-senha-12",
            current_user=admin,
        )


async def test_redefinir_senha_de_inexistente_levanta(db: AsyncSession, admin: Usuario) -> None:
    from app.services.usuario_service import redefinir_senha

    with pytest.raises(UsuarioNaoEncontradoError):
        await redefinir_senha(
            db, alvo_id=uuid4(), senha_nova="qualquer-senha-12", current_user=admin
        )
