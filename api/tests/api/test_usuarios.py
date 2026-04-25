from uuid import uuid4

from httpx import AsyncClient

from app.models.usuario import Usuario


# GET /usuarios
async def test_listar_usuarios_exige_admin(client_operador: AsyncClient) -> None:
    response = await client_operador.get("/usuarios")
    assert response.status_code == 403


async def test_listar_usuarios_sem_auth_retorna_401(client: AsyncClient) -> None:
    response = await client.get("/usuarios")
    assert response.status_code == 401


async def test_listar_usuarios_admin_retorna_lista(
    client_admin: AsyncClient, admin: Usuario, operador: Usuario
) -> None:
    response = await client_admin.get("/usuarios")
    assert response.status_code == 200
    body = response.json()
    emails = {u["email"] for u in body}
    assert admin.email in emails
    assert operador.email in emails


async def test_listar_usuarios_filtra_inativos_por_default(
    client_admin: AsyncClient, db, operador: Usuario
) -> None:
    operador.ativo = False
    await db.flush()
    response = await client_admin.get("/usuarios")
    assert response.status_code == 200
    body = response.json()
    emails = {u["email"] for u in body}
    assert operador.email not in emails


async def test_listar_usuarios_inclui_inativos_com_query_param(
    client_admin: AsyncClient, db, operador: Usuario
) -> None:
    operador.ativo = False
    await db.flush()
    response = await client_admin.get("/usuarios?incluir_inativos=true")
    assert response.status_code == 200
    body = response.json()
    emails = {u["email"] for u in body}
    assert operador.email in emails


# POST /usuarios
async def test_criar_usuario_admin_cria_novo(client_admin: AsyncClient) -> None:
    response = await client_admin.post(
        "/usuarios",
        json={
            "nome": "Novo Operador",
            "email": "novo-op@test.com",
            "senha": "senha-teste-12-aqui",
            "role": "operador",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "novo-op@test.com"
    assert body["role"] == "operador"
    assert "senha_hash" not in body


async def test_criar_usuario_rejeita_email_duplicado(
    client_admin: AsyncClient, operador: Usuario
) -> None:
    response = await client_admin.post(
        "/usuarios",
        json={
            "nome": "Duplicado",
            "email": operador.email,
            "senha": "senha-teste-12-aqui",
            "role": "operador",
        },
    )
    assert response.status_code == 409


async def test_criar_usuario_rejeita_payload_invalido(
    client_admin: AsyncClient,
) -> None:
    response = await client_admin.post(
        "/usuarios",
        json={"nome": "X", "email": "nao-eh-email", "senha": "curta", "role": "x"},
    )
    assert response.status_code == 422


async def test_criar_usuario_operador_e_proibido(client_operador: AsyncClient) -> None:
    response = await client_operador.post(
        "/usuarios",
        json={
            "nome": "Tentativa",
            "email": "x@y.com",
            "senha": "senha-teste-12",
            "role": "operador",
        },
    )
    assert response.status_code == 403


# GET /usuarios/{id}
async def test_detalhe_usuario_admin_ok(client_admin: AsyncClient, operador: Usuario) -> None:
    response = await client_admin.get(f"/usuarios/{operador.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == operador.email


async def test_detalhe_usuario_inexistente_retorna_404(
    client_admin: AsyncClient,
) -> None:
    response = await client_admin.get(f"/usuarios/{uuid4()}")
    assert response.status_code == 404


async def test_detalhe_usuario_operador_proibido(
    client_operador: AsyncClient, admin: Usuario
) -> None:
    response = await client_operador.get(f"/usuarios/{admin.id}")
    assert response.status_code == 403


# PATCH /usuarios/{id}
async def test_atualizar_usuario_admin_ok(client_admin: AsyncClient, operador: Usuario) -> None:
    response = await client_admin.patch(
        f"/usuarios/{operador.id}",
        json={"nome": "Operador Atualizado"},
    )
    assert response.status_code == 200
    assert response.json()["nome"] == "Operador Atualizado"


async def test_atualizar_proprio_role_proibido(client_admin: AsyncClient, admin: Usuario) -> None:
    response = await client_admin.patch(
        f"/usuarios/{admin.id}",
        json={"role": "operador"},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "auto_alteracao_proibida"


async def test_atualizar_proprio_ativo_falso_proibido(
    client_admin: AsyncClient, admin: Usuario
) -> None:
    response = await client_admin.patch(
        f"/usuarios/{admin.id}",
        json={"ativo": False},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "auto_alteracao_proibida"


async def test_atualizar_email_em_uso_falha(
    client_admin: AsyncClient, admin: Usuario, operador: Usuario
) -> None:
    response = await client_admin.patch(
        f"/usuarios/{admin.id}",
        json={"email": operador.email},
    )
    assert response.status_code == 409


async def test_atualizar_inexistente_retorna_404(client_admin: AsyncClient) -> None:
    response = await client_admin.patch(
        f"/usuarios/{uuid4()}",
        json={"nome": "X"},
    )
    assert response.status_code == 404


async def test_atualizar_operador_proibido(client_operador: AsyncClient, admin: Usuario) -> None:
    response = await client_operador.patch(
        f"/usuarios/{admin.id}",
        json={"nome": "X"},
    )
    assert response.status_code == 403


# DELETE /usuarios/{id}
async def test_desativar_admin_ok(client_admin: AsyncClient, operador: Usuario) -> None:
    response = await client_admin.delete(f"/usuarios/{operador.id}")
    assert response.status_code == 200
    assert response.json()["ativo"] is False


async def test_desativar_a_si_mesmo_proibido(client_admin: AsyncClient, admin: Usuario) -> None:
    response = await client_admin.delete(f"/usuarios/{admin.id}")
    assert response.status_code == 400


async def test_desativar_operador_proibido_pra_operador(
    client_operador: AsyncClient, admin: Usuario
) -> None:
    response = await client_operador.delete(f"/usuarios/{admin.id}")
    assert response.status_code == 403


# POST /usuarios/{id}/redefinir-senha (admin)
async def test_redefinir_senha_admin_ok(client_admin: AsyncClient, operador: Usuario) -> None:
    response = await client_admin.post(
        f"/usuarios/{operador.id}/redefinir-senha",
        json={"senha_nova": "nova-senha-12-aqui"},
    )
    assert response.status_code == 204


async def test_redefinir_propria_senha_via_admin_proibido(
    client_admin: AsyncClient, admin: Usuario
) -> None:
    response = await client_admin.post(
        f"/usuarios/{admin.id}/redefinir-senha",
        json={"senha_nova": "nova-senha-12-aqui"},
    )
    assert response.status_code == 400


async def test_redefinir_senha_operador_proibido(
    client_operador: AsyncClient, admin: Usuario
) -> None:
    response = await client_operador.post(
        f"/usuarios/{admin.id}/redefinir-senha",
        json={"senha_nova": "nova-senha-12-aqui"},
    )
    assert response.status_code == 403


# PATCH /usuarios/me/senha (qualquer logado)
async def test_mudar_propria_senha_ok(client_operador: AsyncClient) -> None:
    response = await client_operador.patch(
        "/usuarios/me/senha",
        json={
            "senha_atual": "senha-teste-12",
            "senha_nova": "nova-senha-12-mudada",
        },
    )
    assert response.status_code == 204


async def test_mudar_senha_atual_errada_falha(client_operador: AsyncClient) -> None:
    response = await client_operador.patch(
        "/usuarios/me/senha",
        json={
            "senha_atual": "senha-errada",
            "senha_nova": "qualquer-12-chars",
        },
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "senha_atual_incorreta"


async def test_mudar_senha_sem_auth_falha(client: AsyncClient) -> None:
    response = await client.patch(
        "/usuarios/me/senha",
        json={"senha_atual": "x", "senha_nova": "y" * 12},
    )
    assert response.status_code == 401
