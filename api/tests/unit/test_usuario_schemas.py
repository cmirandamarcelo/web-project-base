import pytest
from pydantic import ValidationError

from app.models.usuario import UsuarioRole
from app.schemas.usuario import (
    MudarSenhaRequest,
    RedefinirSenhaRequest,
    UsuarioCreate,
    UsuarioUpdate,
)


# UsuarioCreate
def test_usuario_create_normaliza_email() -> None:
    u = UsuarioCreate(
        nome="Test Admin",
        email="  ADMIN@EXAMPLE.COM  ",
        senha="senha-de-teste-12",
        role=UsuarioRole.admin,
    )
    assert u.email == "admin@example.com"


def test_usuario_create_rejeita_senha_curta() -> None:
    with pytest.raises(ValidationError):
        UsuarioCreate(
            nome="X",
            email="x@y.com",
            senha="curta",  # < 12 chars
            role=UsuarioRole.operador,
        )


def test_usuario_create_rejeita_email_invalido() -> None:
    with pytest.raises(ValidationError):
        UsuarioCreate(
            nome="X",
            email="nao-eh-email",
            senha="senha-de-teste-12",
            role=UsuarioRole.operador,
        )


def test_usuario_create_rejeita_nome_vazio() -> None:
    with pytest.raises(ValidationError):
        UsuarioCreate(
            nome="",
            email="x@y.com",
            senha="senha-de-teste-12",
            role=UsuarioRole.operador,
        )


# UsuarioUpdate (todos campos opcionais)
def test_usuario_update_aceita_apenas_um_campo() -> None:
    u = UsuarioUpdate(nome="Novo Nome")
    assert u.nome == "Novo Nome"
    assert u.email is None
    assert u.role is None
    assert u.ativo is None


def test_usuario_update_normaliza_email_quando_fornecido() -> None:
    u = UsuarioUpdate(email="  TEST@EXAMPLE.COM  ")
    assert u.email == "test@example.com"


def test_usuario_update_aceita_vazio() -> None:
    # Update sem campos não levanta — service decide se isso é noop ou erro
    u = UsuarioUpdate()
    assert u.model_dump(exclude_unset=True) == {}


# MudarSenhaRequest (próprio usuário)
def test_mudar_senha_rejeita_senha_nova_curta() -> None:
    with pytest.raises(ValidationError):
        MudarSenhaRequest(senha_atual="qualquer-coisa", senha_nova="curta")


def test_mudar_senha_aceita_payload_valido() -> None:
    m = MudarSenhaRequest(
        senha_atual="senha-atual-aqui",
        senha_nova="senha-nova-12-chars",
    )
    assert m.senha_atual.get_secret_value() == "senha-atual-aqui"
    assert m.senha_nova.get_secret_value() == "senha-nova-12-chars"


# RedefinirSenhaRequest (admin redefine outro user)
def test_redefinir_senha_rejeita_senha_curta() -> None:
    with pytest.raises(ValidationError):
        RedefinirSenhaRequest(senha_nova="curta")


def test_redefinir_senha_aceita_payload_valido() -> None:
    r = RedefinirSenhaRequest(senha_nova="nova-senha-12-chars")
    assert r.senha_nova.get_secret_value() == "nova-senha-12-chars"
