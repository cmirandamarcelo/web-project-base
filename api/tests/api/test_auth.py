from httpx import AsyncClient

from app.models.usuario import Usuario


async def test_login_retorna_tokens_com_credenciais_corretas(
    client: AsyncClient, operador: Usuario
) -> None:
    response = await client.post(
        "/auth/login",
        json={"email": "op@test.com", "senha": "senha-teste-12"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"


async def test_login_rejeita_credenciais_invalidas(client: AsyncClient, operador: Usuario) -> None:
    response = await client.post(
        "/auth/login",
        json={"email": "op@test.com", "senha": "errada"},
    )
    assert response.status_code == 401


async def test_login_rejeita_email_inexistente(client: AsyncClient) -> None:
    response = await client.post(
        "/auth/login",
        json={"email": "nao-existe@test.com", "senha": "qualquer123"},
    )
    assert response.status_code == 401


async def test_login_valida_email_invalido(client: AsyncClient) -> None:
    response = await client.post(
        "/auth/login",
        json={"email": "nao-eh-email", "senha": "qualquer"},
    )
    assert response.status_code == 422


async def test_me_retorna_usuario_logado(client: AsyncClient, operador: Usuario) -> None:
    login = await client.post(
        "/auth/login",
        json={"email": "op@test.com", "senha": "senha-teste-12"},
    )
    token = login.json()["access_token"]

    response = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "op@test.com"
    assert body["role"] == "operador"


async def test_me_sem_token_retorna_401(client: AsyncClient) -> None:
    response = await client.get("/auth/me")
    assert response.status_code == 401


async def test_me_com_token_invalido_retorna_401(client: AsyncClient) -> None:
    response = await client.get("/auth/me", headers={"Authorization": "Bearer nao-eh-jwt"})
    assert response.status_code == 401


async def test_login_aceita_email_com_espaco_e_maiuscula(
    client: AsyncClient, operador: Usuario
) -> None:
    response = await client.post(
        "/auth/login",
        json={"email": "  OP@TEST.COM  ", "senha": "senha-teste-12"},
    )
    assert response.status_code == 200
