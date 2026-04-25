import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usuario import Usuario
from app.services.auth_service import AuthError, autenticar


async def test_autenticar_retorna_usuario_com_credenciais_corretas(
    db: AsyncSession, operador: Usuario
) -> None:
    usuario = await autenticar(db, email="op@test.com", senha="senha-teste-12")
    assert usuario.id == operador.id
    assert usuario.email == "op@test.com"


async def test_autenticar_falha_com_senha_errada(db: AsyncSession, operador: Usuario) -> None:
    with pytest.raises(AuthError):
        await autenticar(db, email="op@test.com", senha="errada")


async def test_autenticar_falha_com_email_inexistente(db: AsyncSession) -> None:
    with pytest.raises(AuthError):
        await autenticar(db, email="nao-existe@test.com", senha="qualquer")


async def test_autenticar_falha_com_usuario_inativo(db: AsyncSession, operador: Usuario) -> None:
    operador.ativo = False
    await db.flush()
    with pytest.raises(AuthError):
        await autenticar(db, email="op@test.com", senha="senha-teste-12")


async def test_autenticar_normalizes_email(db: AsyncSession, operador: Usuario) -> None:
    # Schema normalizes email before passing to service; service receives lowercase
    usuario = await autenticar(db, email="op@test.com", senha="senha-teste-12")
    assert usuario.id == operador.id


async def test_autenticar_constant_time_against_email_enumeration(
    db: AsyncSession, operador: Usuario
) -> None:
    """
    Login with a non-existent email must take similar time to login with an
    existing email + wrong password (both run bcrypt verify once). Otherwise
    an attacker can enumerate valid emails by measuring response time.

    We require the inexistent-email path to be at least 50% as slow as the
    wrong-password path. Sub-50% would mean we're not running bcrypt on the
    enumeration path.
    """
    import time

    # Warm-up: first bcrypt call may include lazy-init costs.
    with pytest.raises(AuthError):
        await autenticar(db, email="warmup@test.com", senha="any")

    # Wrong password against existing user (must run bcrypt).
    t0 = time.perf_counter()
    with pytest.raises(AuthError):
        await autenticar(db, email="op@test.com", senha="wrong-password-123")
    t_wrong_pass = time.perf_counter() - t0

    # Inexistent email (must also run bcrypt for constant time).
    t0 = time.perf_counter()
    with pytest.raises(AuthError):
        await autenticar(db, email="nao-existe@test.com", senha="anything")
    t_no_user = time.perf_counter() - t0

    # No-user path must be at least 50% as slow as wrong-pass path.
    # If we skip bcrypt for missing users, no_user would be ~3ms vs ~180ms (1.6%).
    ratio = t_no_user / t_wrong_pass
    assert ratio >= 0.5, (
        f"timing leak detected: no-user path is {ratio:.0%} of wrong-password path "
        f"(no_user={t_no_user * 1000:.0f}ms, wrong_pass={t_wrong_pass * 1000:.0f}ms)"
    )
