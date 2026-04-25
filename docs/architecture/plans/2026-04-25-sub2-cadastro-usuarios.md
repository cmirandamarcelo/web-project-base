# Sub-projeto 2 — Cadastro de Usuários — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CRUD completo de Usuário (admin/operador) no back-office, estabelecendo o template arquitetural replicável (rotas, services, schemas, páginas, server actions, testes) para os crud's seguintes (Escola, Produto, Kit, Cliente, Campanha, Aluno).

**Architecture:** Backend FastAPI segue separação `routes/ → services/ → models/`, com Pydantic schemas separados por direção (Create/Update/Out). Frontend Next.js 15 usa Server Components para listas (`apiFetch` direto via `auth().accessToken`), Server Actions para mutations (com `revalidateTag`), shadcn/ui para componentes. Autorização: tudo em `/usuarios/*` exige `require_admin`; `/usuarios/me/senha` exige só estar logado.

**Tech Stack:** Python 3.12+ (FastAPI 0.115, SQLAlchemy 2.x async, Pydantic v2, pytest), Next.js 15 (App Router, Server Components, Server Actions), shadcn/ui, react-hook-form + zod.

**Referências:**
- Spec técnico: `docs/architecture/specs/design.md` seção 2 (auth/roles), seção 4 (rotas)
- PRD: `docs/PRD.md`
- Coding style: `docs/coding-style.md`
- Security rules: `docs/security-rules.md`
- Caveats: `docs/caveats.md`

**Decisões já tomadas (do brainstorm):**

1. Admin define senha no formulário de criação (sem Resend ainda).
2. Admin **não pode** alterar próprio role nem se desativar.
3. Soft delete via `ativo=false`. Lista mostra ativos por default; toggle "mostrar inativos".
4. Mudar própria senha **exige** senha atual. Admin redefine sem precisar da antiga.
5. Campos editáveis em PATCH: `nome`, `email`, `role`, `ativo`. Senha é rota separada.
6. Senha mínimo 12 caracteres (igual a `LoginRequest`).
7. Sem self-service de "esqueci senha" — admin reseta manualmente.

---

## Estrutura de arquivos a criar/modificar

### Backend

```
api/app/
  schemas/
    usuario.py                   ← CREATE: UsuarioCreate, UsuarioUpdate, UsuarioOut, MudarSenhaRequest, RedefinirSenhaRequest
  services/
    usuario_service.py           ← CREATE: criar, atualizar, desativar, redefinir_senha, mudar_senha + UsuarioServiceError subclasses
  api/routes/
    usuarios.py                  ← CREATE: 7 endpoints
  main.py                        ← MODIFY: include router

api/tests/
  unit/
    test_usuario_schemas.py      ← CREATE: validação de schemas (senha curta, email inválido, etc.)
  integration/
    test_usuario_service.py      ← CREATE: criar, atualizar, desativar, mudar_senha, redefinir_senha
  api/
    test_usuarios.py             ← CREATE: 7 endpoints × cenários (happy/unauth/wrong-role/auto-edição)
  conftest.py                    ← MODIFY: adicionar fixture `client_admin` (httpx client com Bearer admin) e `client_operador`
```

### Frontend

```
web/src/
  lib/
    schemas/
      usuario.ts                 ← CREATE: zod schemas espelhando Pydantic (UsuarioCreate, UsuarioUpdate, MudarSenha)
    api/
      usuarios.ts                ← CREATE: wrappers tipados (listarUsuarios, buscarUsuario, criarUsuario, etc.) usando apiFetch
  components/
    backoffice/
      usuarios/
        usuario-form.tsx         ← CREATE: client component, react-hook-form, zodResolver
        usuarios-table.tsx       ← CREATE: tabela shadcn com filtro ativo/inativo + busca client-side
        delete-usuario-dialog.tsx ← CREATE: AlertDialog confirmando desativação
  app/
    (backoffice)/
      backoffice/
        layout.tsx               ← MODIFY: navegação lateral mostra "Usuários" só para admin
        usuarios/
          page.tsx               ← CREATE: lista (Server Component)
          actions.ts             ← CREATE: Server Actions criar/atualizar/desativar
          novo/page.tsx          ← CREATE: form criar (client component)
          [id]/page.tsx          ← CREATE: detalhe + form edição
          [id]/redefinir-senha/page.tsx ← CREATE: admin redefine senha de outro user
        configuracoes/
          senha/
            page.tsx             ← CREATE: usuário muda própria senha
            actions.ts           ← CREATE: Server Action mudarSenhaPropria
```

### Componentes shadcn a adicionar via CLI (Task 9)

`form` (`react-hook-form` integration), `table`, `dialog`, `alert-dialog`, `select`, `dropdown-menu`, `card`, `badge`, `sonner` (toasts).

---

## Padrão de teste — convenção do template

Cada camada tem seus testes e papel claro:

- `tests/unit/test_<dominio>_schemas.py` — só valida Pydantic (sem DB, sem rede)
- `tests/integration/test_<dominio>_service.py` — service + DB (transação por teste, rollback)
- `tests/api/test_<dominio>.py` — rotas com auth real (Bearer JWT), via `httpx.AsyncClient`

---

## Task 1: Schemas Pydantic com TDD

**Files:**
- Create: `api/app/schemas/usuario.py`
- Create: `api/tests/unit/test_usuario_schemas.py`

- [ ] **Step 1: Criar `api/tests/unit/test_usuario_schemas.py` (escrever os testes primeiro)**

```python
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
        nome="Admin",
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
```

- [ ] **Step 2: Rodar testes — devem FALHAR (ImportError)**

Run: `cd api && uv run pytest tests/unit/test_usuario_schemas.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.schemas.usuario'`

- [ ] **Step 3: Criar `api/app/schemas/usuario.py`**

```python
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator

from app.models.usuario import UsuarioRole


class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    email: EmailStr
    senha: SecretStr = Field(min_length=12, max_length=200)
    role: UsuarioRole

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UsuarioUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    role: UsuarioRole | None = None
    ativo: bool | None = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str | None) -> str | None:
        return v.strip().lower() if v else v


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nome: str
    email: str
    role: UsuarioRole
    ativo: bool


class MudarSenhaRequest(BaseModel):
    senha_atual: SecretStr = Field(min_length=1, max_length=200)
    senha_nova: SecretStr = Field(min_length=12, max_length=200)


class RedefinirSenhaRequest(BaseModel):
    senha_nova: SecretStr = Field(min_length=12, max_length=200)
```

- [ ] **Step 4: Rodar testes — devem PASSAR**

Run: `cd api && uv run pytest tests/unit/test_usuario_schemas.py -v`
Expected: 11 passed

- [ ] **Step 5: Commit**

```bash
git add api/app/schemas/usuario.py api/tests/unit/test_usuario_schemas.py
git commit -m "feat(api): add Usuario Pydantic schemas with validation tests"
```

---

## Task 2: Service de Usuario com TDD — parte 1 (criar / atualizar / desativar)

**Files:**
- Create: `api/app/services/usuario_service.py`
- Modify: `api/tests/conftest.py` — adicionar fixture `outro_admin` para testar regras de auto-edição
- Create: `api/tests/integration/test_usuario_service.py`

- [ ] **Step 1: Adicionar fixture `outro_admin` em `api/tests/conftest.py`**

Encontre o bloco com fixtures `operador` e `admin` (já existentes) e adicione APÓS:

```python
@pytest_asyncio.fixture
async def outro_admin(db: AsyncSession) -> Usuario:
    u = Usuario(
        nome="Outro Admin",
        email="admin2@test.com",
        senha_hash=hash_password("senha-teste-12"),
        role=UsuarioRole.admin,
    )
    db.add(u)
    await db.flush()
    await db.refresh(u)
    return u
```

- [ ] **Step 2: Criar `api/tests/integration/test_usuario_service.py` com testes da Parte 1**

```python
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


async def test_criar_usuario_rejeita_email_duplicado(
    db: AsyncSession, operador: Usuario
) -> None:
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


async def test_atualizar_usuario_inexistente_levanta(
    db: AsyncSession, admin: Usuario
) -> None:
    from uuid import uuid4
    payload = UsuarioUpdate(nome="X")
    with pytest.raises(UsuarioNaoEncontradoError):
        await atualizar_usuario(
            db, alvo_id=uuid4(), payload=payload, current_user=admin
        )


async def test_atualizar_proprio_role_e_proibido(
    db: AsyncSession, admin: Usuario
) -> None:
    payload = UsuarioUpdate(role=UsuarioRole.operador)
    with pytest.raises(AutoAlteracaoProibidaError):
        await atualizar_usuario(
            db, alvo_id=admin.id, payload=payload, current_user=admin
        )


async def test_atualizar_proprio_ativo_para_false_e_proibido(
    db: AsyncSession, admin: Usuario
) -> None:
    payload = UsuarioUpdate(ativo=False)
    with pytest.raises(AutoAlteracaoProibidaError):
        await atualizar_usuario(
            db, alvo_id=admin.id, payload=payload, current_user=admin
        )


async def test_atualizar_proprio_nome_e_email_e_permitido(
    db: AsyncSession, admin: Usuario
) -> None:
    payload = UsuarioUpdate(nome="Admin Novo Nome", email="novo-email@test.com")
    atualizado = await atualizar_usuario(
        db, alvo_id=admin.id, payload=payload, current_user=admin
    )
    assert atualizado.nome == "Admin Novo Nome"
    assert atualizado.email == "novo-email@test.com"


async def test_atualizar_email_para_um_ja_existente_falha(
    db: AsyncSession, admin: Usuario, operador: Usuario
) -> None:
    payload = UsuarioUpdate(email=operador.email)
    with pytest.raises(EmailJaCadastradoError):
        await atualizar_usuario(
            db, alvo_id=admin.id, payload=payload, current_user=admin
        )


# desativar_usuario
async def test_desativar_usuario_seta_ativo_false(
    db: AsyncSession, admin: Usuario, operador: Usuario
) -> None:
    desativado = await desativar_usuario(
        db, alvo_id=operador.id, current_user=admin
    )
    assert desativado.ativo is False


async def test_desativar_a_si_mesmo_e_proibido(
    db: AsyncSession, admin: Usuario
) -> None:
    with pytest.raises(AutoAlteracaoProibidaError):
        await desativar_usuario(db, alvo_id=admin.id, current_user=admin)


async def test_desativar_inexistente_levanta(db: AsyncSession, admin: Usuario) -> None:
    from uuid import uuid4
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
```

- [ ] **Step 3: Rodar testes — devem FALHAR (ImportError)**

Run: `cd api && uv run pytest tests/integration/test_usuario_service.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.services.usuario_service'`

- [ ] **Step 4: Criar `api/app/services/usuario_service.py` com criar/atualizar/desativar/listar**

```python
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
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
    await db.flush()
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

    if "email" in dados and dados["email"] != alvo.email:
        if await _email_em_uso_por_outro(db, dados["email"], excluir_id=alvo.id):
            raise EmailJaCadastradoError(dados["email"])

    for campo, valor in dados.items():
        setattr(alvo, campo, valor)

    await db.flush()
    await db.refresh(alvo)
    return alvo


async def desativar_usuario(
    db: AsyncSession, *, alvo_id: UUID, current_user: Usuario
) -> Usuario:
    alvo = await buscar_usuario(db, alvo_id)
    if alvo.id == current_user.id:
        raise AutoAlteracaoProibidaError("cannot deactivate yourself")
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
    stmt = select(Usuario).order_by(Usuario.criado_em.desc()).limit(limit).offset(offset)
    if not incluir_inativos:
        stmt = stmt.where(Usuario.ativo.is_(True))
    result = await db.execute(stmt)
    return list(result.scalars().all())
```

- [ ] **Step 5: Rodar testes — devem PASSAR**

Run: `cd api && uv run pytest tests/integration/test_usuario_service.py -v`
Expected: 13 passed

- [ ] **Step 6: Commit**

```bash
git add api/app/services/usuario_service.py api/tests/conftest.py api/tests/integration/test_usuario_service.py
git commit -m "feat(api): add usuario service (criar/atualizar/desativar/listar) with TDD"
```

---

## Task 3: Service de Usuario — parte 2 (mudar_senha / redefinir_senha)

**Files:**
- Modify: `api/app/services/usuario_service.py` — adicionar funções
- Modify: `api/tests/integration/test_usuario_service.py` — adicionar testes

- [ ] **Step 1: Adicionar testes ao final de `test_usuario_service.py`**

```python
# mudar_senha (próprio usuário)
async def test_mudar_senha_aceita_senha_atual_correta(
    db: AsyncSession, operador: Usuario
) -> None:
    from app.services.usuario_service import SenhaAtualIncorretaError, mudar_senha

    await mudar_senha(
        db,
        usuario=operador,
        senha_atual="senha-teste-12",
        senha_nova="nova-senha-12-aqui",
    )
    # senha foi atualizada
    assert verify_password("nova-senha-12-aqui", operador.senha_hash)
    assert not verify_password("senha-teste-12", operador.senha_hash)


async def test_mudar_senha_rejeita_senha_atual_errada(
    db: AsyncSession, operador: Usuario
) -> None:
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


async def test_redefinir_senha_a_si_mesmo_e_proibido(
    db: AsyncSession, admin: Usuario
) -> None:
    from app.services.usuario_service import redefinir_senha

    with pytest.raises(AutoAlteracaoProibidaError):
        await redefinir_senha(
            db,
            alvo_id=admin.id,
            senha_nova="qualquer-senha-12",
            current_user=admin,
        )


async def test_redefinir_senha_de_inexistente_levanta(
    db: AsyncSession, admin: Usuario
) -> None:
    from uuid import uuid4

    from app.services.usuario_service import redefinir_senha

    with pytest.raises(UsuarioNaoEncontradoError):
        await redefinir_senha(
            db, alvo_id=uuid4(), senha_nova="qualquer-senha-12", current_user=admin
        )
```

- [ ] **Step 2: Rodar testes — devem FALHAR (ImportError em `SenhaAtualIncorretaError` e `mudar_senha`/`redefinir_senha`)**

Run: `cd api && uv run pytest tests/integration/test_usuario_service.py -v`
Expected: 5 errors (collection failure ou ImportError)

- [ ] **Step 3: Adicionar funções e exceção em `api/app/services/usuario_service.py`**

Adicionar imports no topo (junto aos existentes):

```python
from app.core.security import hash_password, verify_password
```

Adicionar nova exceção (junto às outras):

```python
class SenhaAtualIncorretaError(UsuarioServiceError):
    """A senha atual fornecida não confere com o hash armazenado."""
```

Adicionar funções no fim do arquivo:

```python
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
    if alvo_id == current_user.id:
        raise AutoAlteracaoProibidaError("use mudar_senha to change your own password")
    alvo = await buscar_usuario(db, alvo_id)
    alvo.senha_hash = hash_password(senha_nova)
    await db.flush()
```

- [ ] **Step 4: Rodar testes — devem PASSAR**

Run: `cd api && uv run pytest tests/integration/test_usuario_service.py -v`
Expected: 18 passed (13 anteriores + 5 novos)

- [ ] **Step 5: Commit**

```bash
git add api/app/services/usuario_service.py api/tests/integration/test_usuario_service.py
git commit -m "feat(api): add mudar_senha and redefinir_senha to usuario service"
```

---

## Task 4: Rotas FastAPI — listar / criar / detalhe

**Files:**
- Create: `api/app/api/routes/usuarios.py`
- Modify: `api/app/main.py` — incluir router
- Modify: `api/tests/conftest.py` — adicionar helpers `auth_header_for(usuario)` e fixtures `client_admin`, `client_operador`
- Create: `api/tests/api/test_usuarios.py`

- [ ] **Step 1: Adicionar helpers em `api/tests/conftest.py`**

Adicionar APÓS as fixtures existentes:

```python
def _auth_header_for(usuario: Usuario) -> dict[str, str]:
    from app.core.security import create_access_token

    token = create_access_token(subject=str(usuario.id), role=usuario.role.value)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def client_admin(client: AsyncClient, admin: Usuario) -> AsyncClient:
    client.headers.update(_auth_header_for(admin))
    return client


@pytest_asyncio.fixture
async def client_operador(client: AsyncClient, operador: Usuario) -> AsyncClient:
    client.headers.update(_auth_header_for(operador))
    return client
```

- [ ] **Step 2: Criar `api/tests/api/test_usuarios.py` com testes de listar/criar/detalhe**

```python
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
async def test_detalhe_usuario_admin_ok(
    client_admin: AsyncClient, operador: Usuario
) -> None:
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
```

- [ ] **Step 3: Rodar testes — devem FALHAR (rotas não existem)**

Run: `cd api && uv run pytest tests/api/test_usuarios.py -v`
Expected: vários failures com 404 ou ImportError

- [ ] **Step 4: Criar `api/app/api/routes/usuarios.py`**

```python
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.core.logging import logger
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCreate, UsuarioOut, UsuarioUpdate
from app.services.usuario_service import (
    AutoAlteracaoProibidaError,
    EmailJaCadastradoError,
    UsuarioNaoEncontradoError,
    atualizar_usuario,
    buscar_usuario,
    criar_usuario,
    desativar_usuario,
    listar_usuarios,
)

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.get("", response_model=list[UsuarioOut])
async def listar(
    _: Annotated[Usuario, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    incluir_inativos: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[Usuario]:
    return await listar_usuarios(
        db, incluir_inativos=incluir_inativos, limit=limit, offset=offset
    )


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
```

- [ ] **Step 5: Modificar `api/app/main.py` para incluir router**

Encontrar o bloco:

```python
from app.api.routes import auth, health
```

Alterar para:

```python
from app.api.routes import auth, health, usuarios
```

E encontrar:

```python
app.include_router(health.router)
app.include_router(auth.router)
```

Alterar para:

```python
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(usuarios.router)
```

- [ ] **Step 6: Rodar testes — devem PASSAR**

Run: `cd api && uv run pytest tests/api/test_usuarios.py -v`
Expected: 12 passed

- [ ] **Step 7: Commit**

```bash
git add api/app/api/routes/usuarios.py api/app/main.py api/tests/conftest.py api/tests/api/test_usuarios.py
git commit -m "feat(api): add /usuarios routes (list, create, detail) with admin RBAC"
```

---

## Task 5: Rotas FastAPI — atualizar / desativar

**Files:**
- Modify: `api/app/api/routes/usuarios.py` — adicionar PATCH e DELETE
- Modify: `api/tests/api/test_usuarios.py` — adicionar testes

- [ ] **Step 1: Adicionar testes ao final de `test_usuarios.py`**

```python
# PATCH /usuarios/{id}
async def test_atualizar_usuario_admin_ok(
    client_admin: AsyncClient, operador: Usuario
) -> None:
    response = await client_admin.patch(
        f"/usuarios/{operador.id}",
        json={"nome": "Operador Atualizado"},
    )
    assert response.status_code == 200
    assert response.json()["nome"] == "Operador Atualizado"


async def test_atualizar_proprio_role_proibido(
    client_admin: AsyncClient, admin: Usuario
) -> None:
    response = await client_admin.patch(
        f"/usuarios/{admin.id}",
        json={"role": "operador"},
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


async def test_atualizar_operador_proibido(
    client_operador: AsyncClient, admin: Usuario
) -> None:
    response = await client_operador.patch(
        f"/usuarios/{admin.id}",
        json={"nome": "X"},
    )
    assert response.status_code == 403


# DELETE /usuarios/{id}
async def test_desativar_admin_ok(
    client_admin: AsyncClient, operador: Usuario
) -> None:
    response = await client_admin.delete(f"/usuarios/{operador.id}")
    assert response.status_code == 200
    assert response.json()["ativo"] is False


async def test_desativar_a_si_mesmo_proibido(
    client_admin: AsyncClient, admin: Usuario
) -> None:
    response = await client_admin.delete(f"/usuarios/{admin.id}")
    assert response.status_code == 400


async def test_desativar_operador_proibido_pra_operador(
    client_operador: AsyncClient, admin: Usuario
) -> None:
    response = await client_operador.delete(f"/usuarios/{admin.id}")
    assert response.status_code == 403
```

- [ ] **Step 2: Rodar testes — devem FALHAR**

Run: `cd api && uv run pytest tests/api/test_usuarios.py -v -k "atualizar or desativar"`
Expected: failures (rotas inexistentes)

- [ ] **Step 3: Adicionar PATCH e DELETE em `api/app/api/routes/usuarios.py`**

Adicionar APÓS a função `detalhe`:

```python
@router.patch("/{usuario_id}", response_model=UsuarioOut)
async def atualizar(
    usuario_id: UUID,
    payload: UsuarioUpdate,
    current: Annotated[Usuario, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Usuario:
    try:
        u = await atualizar_usuario(
            db, alvo_id=usuario_id, payload=payload, current_user=current
        )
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
```

- [ ] **Step 4: Rodar testes — devem PASSAR**

Run: `cd api && uv run pytest tests/api/test_usuarios.py -v`
Expected: 20 passed (12 + 8)

- [ ] **Step 5: Commit**

```bash
git add api/app/api/routes/usuarios.py api/tests/api/test_usuarios.py
git commit -m "feat(api): add PATCH and DELETE on /usuarios with anti-self-lockout"
```

---

## Task 6: Rotas de senha — redefinir (admin) e mudar (próprio)

**Files:**
- Modify: `api/app/api/routes/usuarios.py` — adicionar 2 rotas
- Modify: `api/tests/api/test_usuarios.py` — adicionar testes

- [ ] **Step 1: Adicionar testes**

```python
# POST /usuarios/{id}/redefinir-senha (admin)
async def test_redefinir_senha_admin_ok(
    client_admin: AsyncClient, operador: Usuario
) -> None:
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
```

- [ ] **Step 2: Rodar — devem FALHAR**

Run: `cd api && uv run pytest tests/api/test_usuarios.py -v -k "senha"`
Expected: failures (rotas inexistentes)

- [ ] **Step 3: Adicionar imports e rotas em `api/app/api/routes/usuarios.py`**

Modificar imports — adicionar:

```python
from fastapi import Response
from app.api.deps import get_current_usuario
from app.schemas.usuario import MudarSenhaRequest, RedefinirSenhaRequest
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
```

Adicionar rotas (importante: `/me/senha` precisa vir ANTES de `/{usuario_id}` em rotas dinâmicas — colocar logo após `/usuarios` POST):

```python
@router.patch("/me/senha", status_code=status.HTTP_204_NO_CONTENT)
async def mudar_propria_senha(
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


@router.post(
    "/{usuario_id}/redefinir-senha", status_code=status.HTTP_204_NO_CONTENT
)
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
```

**IMPORTANTE:** A rota `/me/senha` precisa estar declarada **antes** de qualquer rota com `/{usuario_id}` para que o FastAPI faça o match correto. Ordem final no arquivo: GET `""` → POST `""` → PATCH `/me/senha` → GET `/{usuario_id}` → PATCH `/{usuario_id}` → DELETE `/{usuario_id}` → POST `/{usuario_id}/redefinir-senha`. Reorganize o arquivo se necessário.

- [ ] **Step 4: Rodar testes — devem PASSAR**

Run: `cd api && uv run pytest tests/api/test_usuarios.py -v`
Expected: 26 passed (20 + 6)

- [ ] **Step 5: Rodar suite completa**

Run: `cd api && uv run pytest -v`
Expected: 53 passed total (27 anteriores + 26 do Sub-projeto 2)

- [ ] **Step 6: Lint e typecheck**

Run: `cd api && uv run ruff check . && uv run ruff format --check . && uv run pyright app/`
Expected: tudo limpo. Se houver issues de format, rodar `uv run ruff format .` e re-stage.

- [ ] **Step 7: Commit**

```bash
git add api/app/api/routes/usuarios.py api/tests/api/test_usuarios.py
git commit -m "feat(api): add password routes (PATCH /usuarios/me/senha, POST /usuarios/{id}/redefinir-senha)"
```

---

## Task 7: Adicionar componentes shadcn ao frontend

**Files:**
- Modify: `web/src/components/ui/` — vários componentes via CLI

- [ ] **Step 1: Adicionar componentes shadcn**

Run em `web/`:

```bash
cd web && pnpm dlx shadcn@latest add form table dialog alert-dialog select dropdown-menu card badge sonner --yes
```

**Possível issue:** se shadcn CLI fizer perguntas interativas, responder com defaults. Se algum componente falhar, instalar individualmente.

- [ ] **Step 2: Adicionar Toaster ao root layout**

Editar `web/src/app/layout.tsx` para incluir o Toaster:

```tsx
import type { Metadata } from "next";
import "./globals.css";
import { Geist } from "next/font/google";
import { Toaster } from "@/components/ui/sonner";

const geist = Geist({ subsets: ["latin"], variable: "--font-sans" });

export const metadata: Metadata = {
  title: "MyApp",
  description: "Sistema de gestão",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" className={`font-sans ${geist.variable}`}>
      <body>
        {children}
        <Toaster />
      </body>
    </html>
  );
}
```

- [ ] **Step 3: Verificar build**

Run: `cd web && pnpm build`
Expected: build passa sem erros.

- [ ] **Step 4: Commit**

```bash
git add web/src/components/ui/ web/src/app/layout.tsx web/package.json web/pnpm-lock.yaml
git commit -m "chore(web): add shadcn components needed for crud (form, table, dialog, sonner, ...)"
```

Note: `pnpm-lock.yaml` está no monorepo root — ajustar `git add` se necessário.

---

## Task 8: Cliente tipado — schemas zod e wrappers de API

**Files:**
- Create: `web/src/lib/schemas/usuario.ts`
- Create: `web/src/lib/api/usuarios.ts`

- [ ] **Step 1: Criar `web/src/lib/schemas/usuario.ts`**

```ts
import { z } from "zod";

export const usuarioRoleSchema = z.enum(["admin", "operador"]);
export type UsuarioRole = z.infer<typeof usuarioRoleSchema>;

export const usuarioOutSchema = z.object({
  id: z.string().uuid(),
  nome: z.string(),
  email: z.string().email(),
  role: usuarioRoleSchema,
  ativo: z.boolean(),
});
export type UsuarioOut = z.infer<typeof usuarioOutSchema>;

export const usuarioCreateSchema = z.object({
  nome: z.string().min(1).max(120),
  email: z.string().email().transform((s) => s.trim().toLowerCase()),
  senha: z.string().min(12).max(200),
  role: usuarioRoleSchema,
});
export type UsuarioCreate = z.infer<typeof usuarioCreateSchema>;

export const usuarioUpdateSchema = z.object({
  nome: z.string().min(1).max(120).optional(),
  email: z.string().email().transform((s) => s.trim().toLowerCase()).optional(),
  role: usuarioRoleSchema.optional(),
  ativo: z.boolean().optional(),
});
export type UsuarioUpdate = z.infer<typeof usuarioUpdateSchema>;

export const mudarSenhaSchema = z
  .object({
    senha_atual: z.string().min(1),
    senha_nova: z.string().min(12).max(200),
    senha_nova_confirmacao: z.string().min(12).max(200),
  })
  .refine((data) => data.senha_nova === data.senha_nova_confirmacao, {
    path: ["senha_nova_confirmacao"],
    message: "As senhas não coincidem",
  });
export type MudarSenha = z.infer<typeof mudarSenhaSchema>;

export const redefinirSenhaSchema = z
  .object({
    senha_nova: z.string().min(12).max(200),
    senha_nova_confirmacao: z.string().min(12).max(200),
  })
  .refine((data) => data.senha_nova === data.senha_nova_confirmacao, {
    path: ["senha_nova_confirmacao"],
    message: "As senhas não coincidem",
  });
export type RedefinirSenha = z.infer<typeof redefinirSenhaSchema>;
```

- [ ] **Step 2: Criar `web/src/lib/api/usuarios.ts`**

```ts
import { apiFetch } from "@/lib/api-client";
import type {
  UsuarioCreate,
  UsuarioOut,
  UsuarioUpdate,
} from "@/lib/schemas/usuario";

const TAG = "usuarios";

export async function listarUsuarios(
  token: string,
  opts: { incluirInativos?: boolean; limit?: number; offset?: number } = {},
): Promise<UsuarioOut[]> {
  const params = new URLSearchParams();
  if (opts.incluirInativos) params.set("incluir_inativos", "true");
  if (opts.limit !== undefined) params.set("limit", String(opts.limit));
  if (opts.offset !== undefined) params.set("offset", String(opts.offset));
  const qs = params.toString();
  const path = `/usuarios${qs ? `?${qs}` : ""}`;
  return apiFetch<UsuarioOut[]>(path, {
    token,
    next: { tags: [TAG] },
  });
}

export async function buscarUsuario(token: string, id: string): Promise<UsuarioOut> {
  return apiFetch<UsuarioOut>(`/usuarios/${id}`, {
    token,
    next: { tags: [TAG, `${TAG}:${id}`] },
  });
}

export async function criarUsuario(
  token: string,
  payload: UsuarioCreate,
): Promise<UsuarioOut> {
  return apiFetch<UsuarioOut>("/usuarios", {
    method: "POST",
    token,
    body: payload,
  });
}

export async function atualizarUsuario(
  token: string,
  id: string,
  payload: UsuarioUpdate,
): Promise<UsuarioOut> {
  return apiFetch<UsuarioOut>(`/usuarios/${id}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export async function desativarUsuario(token: string, id: string): Promise<UsuarioOut> {
  return apiFetch<UsuarioOut>(`/usuarios/${id}`, {
    method: "DELETE",
    token,
  });
}

export async function redefinirSenhaUsuario(
  token: string,
  id: string,
  senha_nova: string,
): Promise<void> {
  await apiFetch<void>(`/usuarios/${id}/redefinir-senha`, {
    method: "POST",
    token,
    body: { senha_nova },
  });
}

export async function mudarPropriaSenha(
  token: string,
  senha_atual: string,
  senha_nova: string,
): Promise<void> {
  await apiFetch<void>("/usuarios/me/senha", {
    method: "PATCH",
    token,
    body: { senha_atual, senha_nova },
  });
}

export const USUARIOS_TAG = TAG;
```

**Nota sobre `apiFetch` retornando void:** o helper sempre faz `await res.json()` ao final. Para 204 No Content, o backend retorna body vazio. `apiFetch` precisa lidar com isso. Verificar implementação atual em `web/src/lib/api-client.ts` linha 52: `return (await res.json()) as T;`. Se o body estiver vazio (status 204), `res.json()` lança. **Ajuste necessário** em `api-client.ts`:

```ts
// substituir a linha final por:
if (res.status === 204 || res.headers.get("content-length") === "0") {
  return undefined as T;
}
return (await res.json()) as T;
```

- [ ] **Step 3: Aplicar ajuste em `web/src/lib/api-client.ts`**

Encontrar:

```ts
return (await res.json()) as T;
```

Substituir por:

```ts
if (res.status === 204 || res.headers.get("content-length") === "0") {
  return undefined as T;
}
return (await res.json()) as T;
```

- [ ] **Step 4: Typecheck**

Run: `cd web && pnpm typecheck`
Expected: clean.

- [ ] **Step 5: Commit**

```bash
git add web/src/lib/schemas/ web/src/lib/api/ web/src/lib/api-client.ts
git commit -m "feat(web): add zod schemas and typed API wrappers for usuarios"
```

---

## Task 9: Componente UsuarioForm (cliente, reutilizado em criar/editar)

**Files:**
- Create: `web/src/components/backoffice/usuarios/usuario-form.tsx`

- [ ] **Step 1: Criar componente**

```tsx
"use client";
// client component — react-hook-form + zodResolver + estado de submit.

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useState } from "react";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  usuarioCreateSchema,
  usuarioUpdateSchema,
  type UsuarioCreate,
  type UsuarioOut,
  type UsuarioUpdate,
} from "@/lib/schemas/usuario";

type CreateMode = {
  modo: "criar";
  initial?: undefined;
  onSubmit: (data: UsuarioCreate) => Promise<{ erro?: string }>;
};

type EditMode = {
  modo: "editar";
  initial: UsuarioOut;
  onSubmit: (data: UsuarioUpdate) => Promise<{ erro?: string }>;
};

type Props = (CreateMode | EditMode) & { onCancel?: () => void };

export function UsuarioForm(props: Props) {
  const [erroGeral, setErroGeral] = useState<string | null>(null);

  if (props.modo === "criar") {
    return <CreateForm {...props} erroGeral={erroGeral} setErroGeral={setErroGeral} />;
  }
  return <EditForm {...props} erroGeral={erroGeral} setErroGeral={setErroGeral} />;
}

function CreateForm({
  onSubmit,
  onCancel,
  erroGeral,
  setErroGeral,
}: CreateMode & {
  onCancel?: () => void;
  erroGeral: string | null;
  setErroGeral: (e: string | null) => void;
}) {
  const form = useForm<UsuarioCreate>({
    resolver: zodResolver(usuarioCreateSchema),
    defaultValues: { nome: "", email: "", senha: "", role: "operador" },
  });

  async function handleSubmit(data: UsuarioCreate) {
    setErroGeral(null);
    const result = await onSubmit(data);
    if (result.erro) setErroGeral(result.erro);
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="nome"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nome</FormLabel>
              <FormControl><Input {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="email"
          render={({ field }) => (
            <FormItem>
              <FormLabel>E-mail</FormLabel>
              <FormControl><Input type="email" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="senha"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Senha (mínimo 12 caracteres)</FormLabel>
              <FormControl><Input type="password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="role"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Papel</FormLabel>
              <Select onValueChange={field.onChange} value={field.value}>
                <FormControl>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                </FormControl>
                <SelectContent>
                  <SelectItem value="operador">Operador</SelectItem>
                  <SelectItem value="admin">Admin</SelectItem>
                </SelectContent>
              </Select>
              <FormMessage />
            </FormItem>
          )}
        />
        {erroGeral && <p className="text-sm text-red-600">{erroGeral}</p>}
        <div className="flex gap-2">
          <Button type="submit" disabled={form.formState.isSubmitting}>
            {form.formState.isSubmitting ? "Criando..." : "Criar"}
          </Button>
          {onCancel && (
            <Button type="button" variant="secondary" onClick={onCancel}>
              Cancelar
            </Button>
          )}
        </div>
      </form>
    </Form>
  );
}

function EditForm({
  initial,
  onSubmit,
  onCancel,
  erroGeral,
  setErroGeral,
}: EditMode & {
  onCancel?: () => void;
  erroGeral: string | null;
  setErroGeral: (e: string | null) => void;
}) {
  const form = useForm<UsuarioUpdate>({
    resolver: zodResolver(usuarioUpdateSchema),
    defaultValues: {
      nome: initial.nome,
      email: initial.email,
      role: initial.role,
      ativo: initial.ativo,
    },
  });

  async function handleSubmit(data: UsuarioUpdate) {
    setErroGeral(null);
    const result = await onSubmit(data);
    if (result.erro) setErroGeral(result.erro);
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="nome"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nome</FormLabel>
              <FormControl><Input {...(field as { value: string; onChange: (v: string) => void })} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="email"
          render={({ field }) => (
            <FormItem>
              <FormLabel>E-mail</FormLabel>
              <FormControl><Input type="email" {...(field as { value: string; onChange: (v: string) => void })} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="role"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Papel</FormLabel>
              <Select onValueChange={field.onChange} value={field.value as string}>
                <FormControl>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                </FormControl>
                <SelectContent>
                  <SelectItem value="operador">Operador</SelectItem>
                  <SelectItem value="admin">Admin</SelectItem>
                </SelectContent>
              </Select>
              <FormMessage />
            </FormItem>
          )}
        />
        {erroGeral && <p className="text-sm text-red-600">{erroGeral}</p>}
        <div className="flex gap-2">
          <Button type="submit" disabled={form.formState.isSubmitting}>
            {form.formState.isSubmitting ? "Salvando..." : "Salvar"}
          </Button>
          {onCancel && (
            <Button type="button" variant="secondary" onClick={onCancel}>
              Cancelar
            </Button>
          )}
        </div>
      </form>
    </Form>
  );
}
```

- [ ] **Step 2: Typecheck**

Run: `cd web && pnpm typecheck`
Expected: clean. Pode haver warnings de tipos no Input/Select com `field` do react-hook-form — ignorar se forem só de variância.

- [ ] **Step 3: Commit**

```bash
git add web/src/components/backoffice/
git commit -m "feat(web): add UsuarioForm component (criar/editar) with react-hook-form"
```

---

## Task 10: Server Actions e Página de listagem

**Files:**
- Create: `web/src/app/(backoffice)/backoffice/usuarios/actions.ts`
- Create: `web/src/app/(backoffice)/backoffice/usuarios/page.tsx`
- Create: `web/src/components/backoffice/usuarios/usuarios-table.tsx`

- [ ] **Step 1: Criar `web/src/app/(backoffice)/backoffice/usuarios/actions.ts`**

```ts
"use server";

import { revalidateTag } from "next/cache";
import { redirect } from "next/navigation";

import { auth } from "@/lib/auth";
import { ApiError } from "@/lib/api-client";
import {
  USUARIOS_TAG,
  atualizarUsuario,
  criarUsuario,
  desativarUsuario,
  redefinirSenhaUsuario,
} from "@/lib/api/usuarios";
import {
  usuarioCreateSchema,
  usuarioUpdateSchema,
} from "@/lib/schemas/usuario";

async function requireAdminToken(): Promise<string> {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") {
    throw new Error("Acesso restrito a administradores");
  }
  return session.accessToken;
}

export async function criarUsuarioAction(
  raw: unknown,
): Promise<{ erro?: string; id?: string }> {
  const token = await requireAdminToken();
  const parsed = usuarioCreateSchema.safeParse(raw);
  if (!parsed.success) return { erro: "Dados inválidos" };
  try {
    const created = await criarUsuario(token, parsed.data);
    revalidateTag(USUARIOS_TAG);
    return { id: created.id };
  } catch (e) {
    if (e instanceof ApiError && e.status === 409) {
      return { erro: "E-mail já cadastrado" };
    }
    return { erro: "Erro ao criar usuário" };
  }
}

export async function atualizarUsuarioAction(
  id: string,
  raw: unknown,
): Promise<{ erro?: string }> {
  const token = await requireAdminToken();
  const parsed = usuarioUpdateSchema.safeParse(raw);
  if (!parsed.success) return { erro: "Dados inválidos" };
  try {
    await atualizarUsuario(token, id, parsed.data);
    revalidateTag(USUARIOS_TAG);
    return {};
  } catch (e) {
    if (e instanceof ApiError) {
      if (e.status === 409) return { erro: "E-mail já cadastrado" };
      if (e.status === 400) return { erro: "Operação não permitida sobre o próprio usuário" };
      if (e.status === 404) return { erro: "Usuário não encontrado" };
    }
    return { erro: "Erro ao salvar" };
  }
}

export async function desativarUsuarioAction(
  id: string,
): Promise<{ erro?: string }> {
  const token = await requireAdminToken();
  try {
    await desativarUsuario(token, id);
    revalidateTag(USUARIOS_TAG);
    return {};
  } catch (e) {
    if (e instanceof ApiError && e.status === 400) {
      return { erro: "Você não pode desativar a si mesmo" };
    }
    return { erro: "Erro ao desativar" };
  }
}

export async function redefinirSenhaAction(
  id: string,
  senha_nova: string,
): Promise<{ erro?: string }> {
  const token = await requireAdminToken();
  try {
    await redefinirSenhaUsuario(token, id, senha_nova);
    return {};
  } catch (e) {
    if (e instanceof ApiError && e.status === 400) {
      return { erro: "Operação não permitida" };
    }
    return { erro: "Erro ao redefinir senha" };
  }
}
```

- [ ] **Step 2: Criar tabela cliente `web/src/components/backoffice/usuarios/usuarios-table.tsx`**

```tsx
"use client";
// client component — toggle ativo/inativo + filtro client-side + actions de linha.

import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { desativarUsuarioAction } from "@/app/(backoffice)/backoffice/usuarios/actions";
import type { UsuarioOut } from "@/lib/schemas/usuario";

type Props = {
  usuarios: UsuarioOut[];
  meId: string;
};

export function UsuariosTable({ usuarios, meId }: Props) {
  const [busca, setBusca] = useState("");
  const filtrados = usuarios.filter((u) =>
    `${u.nome} ${u.email}`.toLowerCase().includes(busca.toLowerCase()),
  );

  async function handleDesativar(id: string) {
    const result = await desativarUsuarioAction(id);
    if (result.erro) toast.error(result.erro);
    else toast.success("Usuário desativado");
  }

  return (
    <div className="space-y-4">
      <Input
        placeholder="Buscar por nome ou e-mail..."
        value={busca}
        onChange={(e) => setBusca(e.target.value)}
        className="max-w-md"
      />
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Nome</TableHead>
            <TableHead>E-mail</TableHead>
            <TableHead>Papel</TableHead>
            <TableHead>Status</TableHead>
            <TableHead className="text-right">Ações</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {filtrados.map((u) => (
            <TableRow key={u.id}>
              <TableCell>{u.nome}</TableCell>
              <TableCell>{u.email}</TableCell>
              <TableCell>
                <Badge variant={u.role === "admin" ? "default" : "secondary"}>
                  {u.role}
                </Badge>
              </TableCell>
              <TableCell>
                <Badge variant={u.ativo ? "default" : "destructive"}>
                  {u.ativo ? "Ativo" : "Inativo"}
                </Badge>
              </TableCell>
              <TableCell className="text-right">
                <div className="flex justify-end gap-2">
                  <Button asChild variant="ghost" size="sm">
                    <Link href={`/backoffice/usuarios/${u.id}`}>Editar</Link>
                  </Button>
                  {u.id !== meId && u.ativo && (
                    <AlertDialog>
                      <AlertDialogTrigger asChild>
                        <Button variant="ghost" size="sm">Desativar</Button>
                      </AlertDialogTrigger>
                      <AlertDialogContent>
                        <AlertDialogHeader>
                          <AlertDialogTitle>Desativar usuário?</AlertDialogTitle>
                          <AlertDialogDescription>
                            {u.nome} não poderá mais fazer login até ser reativado.
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel>Cancelar</AlertDialogCancel>
                          <AlertDialogAction onClick={() => handleDesativar(u.id)}>
                            Desativar
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  )}
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {filtrados.length === 0 && (
        <p className="text-center text-sm text-muted-foreground py-8">
          Nenhum usuário encontrado.
        </p>
      )}
    </div>
  );
}
```

- [ ] **Step 3: Criar `web/src/app/(backoffice)/backoffice/usuarios/page.tsx`**

```tsx
import Link from "next/link";
import { redirect } from "next/navigation";

import { Button } from "@/components/ui/button";
import { UsuariosTable } from "@/components/backoffice/usuarios/usuarios-table";
import { listarUsuarios } from "@/lib/api/usuarios";
import { auth } from "@/lib/auth";

type SearchParams = Promise<{ inativos?: string }>;

export default async function UsuariosPage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") redirect("/backoffice");

  const params = await searchParams;
  const incluirInativos = params.inativos === "true";

  const usuarios = await listarUsuarios(session.accessToken, {
    incluirInativos,
    limit: 200,
  });

  return (
    <section className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Usuários</h1>
          <p className="text-sm text-muted-foreground">
            Administre operadores e administradores do sistema.
          </p>
        </div>
        <div className="flex gap-2">
          <Button asChild variant="secondary">
            <Link
              href={
                incluirInativos
                  ? "/backoffice/usuarios"
                  : "/backoffice/usuarios?inativos=true"
              }
            >
              {incluirInativos ? "Ocultar inativos" : "Mostrar inativos"}
            </Link>
          </Button>
          <Button asChild>
            <Link href="/backoffice/usuarios/novo">Novo usuário</Link>
          </Button>
        </div>
      </div>
      <UsuariosTable usuarios={usuarios} meId={session.user.id} />
    </section>
  );
}
```

- [ ] **Step 4: Typecheck e build**

Run: `cd web && pnpm typecheck && pnpm build`
Expected: clean.

- [ ] **Step 5: Commit**

```bash
git add web/src/app/'(backoffice)'/backoffice/usuarios/ web/src/components/backoffice/usuarios/usuarios-table.tsx
git commit -m "feat(web): add /backoffice/usuarios listing page with admin guard and table"
```

---

## Task 11: Páginas de criar e editar usuário

**Files:**
- Create: `web/src/app/(backoffice)/backoffice/usuarios/novo/page.tsx`
- Create: `web/src/app/(backoffice)/backoffice/usuarios/[id]/page.tsx`

- [ ] **Step 1: Criar página de novo usuário**

`web/src/app/(backoffice)/backoffice/usuarios/novo/page.tsx`:

```tsx
"use client";
// client component — UsuarioForm precisa rodar no cliente.

import { useRouter } from "next/navigation";
import { toast } from "sonner";

import { UsuarioForm } from "@/components/backoffice/usuarios/usuario-form";
import { criarUsuarioAction } from "../actions";

export default function NovoUsuarioPage() {
  const router = useRouter();

  async function handleSubmit(
    data: Parameters<typeof criarUsuarioAction>[0],
  ): Promise<{ erro?: string }> {
    const result = await criarUsuarioAction(data);
    if (result.erro) return { erro: result.erro };
    toast.success("Usuário criado");
    router.push("/backoffice/usuarios");
    return {};
  }

  return (
    <section className="max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Novo usuário</h1>
        <p className="text-sm text-muted-foreground">
          Defina nome, e-mail, senha inicial e papel. Comunique a senha ao usuário fora do sistema.
        </p>
      </div>
      <UsuarioForm
        modo="criar"
        onSubmit={handleSubmit}
        onCancel={() => router.push("/backoffice/usuarios")}
      />
    </section>
  );
}
```

- [ ] **Step 2: Criar página de detalhe/edição**

`web/src/app/(backoffice)/backoffice/usuarios/[id]/page.tsx`:

```tsx
import Link from "next/link";
import { notFound, redirect } from "next/navigation";

import { Button } from "@/components/ui/button";
import { EditarUsuarioClient } from "@/components/backoffice/usuarios/editar-usuario-client";
import { ApiError } from "@/lib/api-client";
import { buscarUsuario } from "@/lib/api/usuarios";
import { auth } from "@/lib/auth";

export default async function DetalheUsuarioPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") redirect("/backoffice");

  const { id } = await params;
  let usuario;
  try {
    usuario = await buscarUsuario(session.accessToken, id);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }

  return (
    <section className="max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{usuario.nome}</h1>
        <p className="text-sm text-muted-foreground">{usuario.email}</p>
      </div>
      <EditarUsuarioClient usuario={usuario} ehProprio={usuario.id === session.user.id} />
      <div className="border-t pt-4">
        <Button asChild variant="secondary">
          <Link href={`/backoffice/usuarios/${usuario.id}/redefinir-senha`}>
            Redefinir senha
          </Link>
        </Button>
      </div>
    </section>
  );
}
```

- [ ] **Step 3: Criar wrapper cliente para edição**

`web/src/components/backoffice/usuarios/editar-usuario-client.tsx`:

```tsx
"use client";
// client component — handler de submit precisa de useRouter para refresh após update.

import { useRouter } from "next/navigation";
import { toast } from "sonner";

import { UsuarioForm } from "@/components/backoffice/usuarios/usuario-form";
import { atualizarUsuarioAction } from "@/app/(backoffice)/backoffice/usuarios/actions";
import type { UsuarioOut, UsuarioUpdate } from "@/lib/schemas/usuario";

export function EditarUsuarioClient({
  usuario,
  ehProprio,
}: {
  usuario: UsuarioOut;
  ehProprio: boolean;
}) {
  const router = useRouter();

  async function handleSubmit(data: UsuarioUpdate): Promise<{ erro?: string }> {
    const result = await atualizarUsuarioAction(usuario.id, data);
    if (result.erro) return { erro: result.erro };
    toast.success("Alterações salvas");
    router.refresh();
    return {};
  }

  return (
    <>
      {ehProprio && (
        <p className="text-xs text-muted-foreground">
          Você não pode alterar seu próprio papel ou se desativar.
        </p>
      )}
      <UsuarioForm
        modo="editar"
        initial={usuario}
        onSubmit={handleSubmit}
        onCancel={() => router.push("/backoffice/usuarios")}
      />
    </>
  );
}
```

- [ ] **Step 4: Typecheck e build**

Run: `cd web && pnpm typecheck && pnpm build`
Expected: clean.

- [ ] **Step 5: Commit**

```bash
git add web/src/app/'(backoffice)'/backoffice/usuarios/ web/src/components/backoffice/usuarios/editar-usuario-client.tsx
git commit -m "feat(web): add new and edit usuario pages"
```

---

## Task 12: Página de redefinir senha (admin)

**Files:**
- Create: `web/src/app/(backoffice)/backoffice/usuarios/[id]/redefinir-senha/page.tsx`
- Create: `web/src/components/backoffice/usuarios/redefinir-senha-form.tsx`

- [ ] **Step 1: Criar form**

`web/src/components/backoffice/usuarios/redefinir-senha-form.tsx`:

```tsx
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { redefinirSenhaAction } from "@/app/(backoffice)/backoffice/usuarios/actions";
import { redefinirSenhaSchema, type RedefinirSenha } from "@/lib/schemas/usuario";

export function RedefinirSenhaForm({ usuarioId, usuarioNome }: { usuarioId: string; usuarioNome: string }) {
  const router = useRouter();
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const form = useForm<RedefinirSenha>({
    resolver: zodResolver(redefinirSenhaSchema),
    defaultValues: { senha_nova: "", senha_nova_confirmacao: "" },
  });

  async function onSubmit(data: RedefinirSenha) {
    setErroGeral(null);
    const result = await redefinirSenhaAction(usuarioId, data.senha_nova);
    if (result.erro) {
      setErroGeral(result.erro);
      return;
    }
    toast.success(`Senha redefinida para ${usuarioNome}`);
    router.push(`/backoffice/usuarios/${usuarioId}`);
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="senha_nova"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nova senha (mínimo 12 caracteres)</FormLabel>
              <FormControl><Input type="password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="senha_nova_confirmacao"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Confirme a nova senha</FormLabel>
              <FormControl><Input type="password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        {erroGeral && <p className="text-sm text-red-600">{erroGeral}</p>}
        <div className="flex gap-2">
          <Button type="submit" disabled={form.formState.isSubmitting}>
            {form.formState.isSubmitting ? "Salvando..." : "Redefinir senha"}
          </Button>
          <Button
            type="button"
            variant="secondary"
            onClick={() => router.push(`/backoffice/usuarios/${usuarioId}`)}
          >
            Cancelar
          </Button>
        </div>
      </form>
    </Form>
  );
}
```

- [ ] **Step 2: Criar página**

`web/src/app/(backoffice)/backoffice/usuarios/[id]/redefinir-senha/page.tsx`:

```tsx
import { notFound, redirect } from "next/navigation";

import { RedefinirSenhaForm } from "@/components/backoffice/usuarios/redefinir-senha-form";
import { ApiError } from "@/lib/api-client";
import { buscarUsuario } from "@/lib/api/usuarios";
import { auth } from "@/lib/auth";

export default async function RedefinirSenhaPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") redirect("/backoffice");

  const { id } = await params;
  if (id === session.user.id) redirect(`/backoffice/configuracoes/senha`);

  let usuario;
  try {
    usuario = await buscarUsuario(session.accessToken, id);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }

  return (
    <section className="max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Redefinir senha</h1>
        <p className="text-sm text-muted-foreground">
          Definindo nova senha para <strong>{usuario.nome}</strong>. Comunique a senha ao usuário fora do sistema.
        </p>
      </div>
      <RedefinirSenhaForm usuarioId={usuario.id} usuarioNome={usuario.nome} />
    </section>
  );
}
```

- [ ] **Step 3: Typecheck e build**

Run: `cd web && pnpm typecheck && pnpm build`
Expected: clean.

- [ ] **Step 4: Commit**

```bash
git add web/src/app/'(backoffice)'/backoffice/usuarios/'[id]'/redefinir-senha web/src/components/backoffice/usuarios/redefinir-senha-form.tsx
git commit -m "feat(web): add admin reset-password page for other users"
```

---

## Task 13: Página de mudar própria senha

**Files:**
- Create: `web/src/app/(backoffice)/backoffice/configuracoes/senha/page.tsx`
- Create: `web/src/app/(backoffice)/backoffice/configuracoes/senha/actions.ts`
- Create: `web/src/components/backoffice/usuarios/mudar-senha-form.tsx`

- [ ] **Step 1: Criar action**

`web/src/app/(backoffice)/backoffice/configuracoes/senha/actions.ts`:

```ts
"use server";

import { redirect } from "next/navigation";

import { ApiError } from "@/lib/api-client";
import { mudarPropriaSenha } from "@/lib/api/usuarios";
import { auth } from "@/lib/auth";

export async function mudarPropriaSenhaAction(
  senha_atual: string,
  senha_nova: string,
): Promise<{ erro?: string }> {
  const session = await auth();
  if (!session) redirect("/login");
  try {
    await mudarPropriaSenha(session.accessToken, senha_atual, senha_nova);
    return {};
  } catch (e) {
    if (e instanceof ApiError && e.status === 400) {
      return { erro: "Senha atual incorreta" };
    }
    return { erro: "Erro ao alterar senha" };
  }
}
```

- [ ] **Step 2: Criar form**

`web/src/components/backoffice/usuarios/mudar-senha-form.tsx`:

```tsx
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { mudarPropriaSenhaAction } from "@/app/(backoffice)/backoffice/configuracoes/senha/actions";
import { mudarSenhaSchema, type MudarSenha } from "@/lib/schemas/usuario";

export function MudarSenhaForm() {
  const router = useRouter();
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const form = useForm<MudarSenha>({
    resolver: zodResolver(mudarSenhaSchema),
    defaultValues: { senha_atual: "", senha_nova: "", senha_nova_confirmacao: "" },
  });

  async function onSubmit(data: MudarSenha) {
    setErroGeral(null);
    const result = await mudarPropriaSenhaAction(data.senha_atual, data.senha_nova);
    if (result.erro) {
      setErroGeral(result.erro);
      return;
    }
    toast.success("Senha alterada");
    router.push("/backoffice");
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="senha_atual"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Senha atual</FormLabel>
              <FormControl><Input type="password" autoComplete="current-password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="senha_nova"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nova senha (mínimo 12 caracteres)</FormLabel>
              <FormControl><Input type="password" autoComplete="new-password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="senha_nova_confirmacao"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Confirme a nova senha</FormLabel>
              <FormControl><Input type="password" autoComplete="new-password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        {erroGeral && <p className="text-sm text-red-600">{erroGeral}</p>}
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? "Salvando..." : "Alterar senha"}
        </Button>
      </form>
    </Form>
  );
}
```

- [ ] **Step 3: Criar página**

`web/src/app/(backoffice)/backoffice/configuracoes/senha/page.tsx`:

```tsx
import { redirect } from "next/navigation";

import { MudarSenhaForm } from "@/components/backoffice/usuarios/mudar-senha-form";
import { auth } from "@/lib/auth";

export default async function MudarSenhaPage() {
  const session = await auth();
  if (!session) redirect("/login");

  return (
    <section className="max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Alterar minha senha</h1>
        <p className="text-sm text-muted-foreground">
          Para sua segurança, confirme a senha atual antes de definir uma nova.
        </p>
      </div>
      <MudarSenhaForm />
    </section>
  );
}
```

- [ ] **Step 4: Typecheck e build**

Run: `cd web && pnpm typecheck && pnpm build`
Expected: clean.

- [ ] **Step 5: Commit**

```bash
git add web/src/app/'(backoffice)'/backoffice/configuracoes web/src/components/backoffice/usuarios/mudar-senha-form.tsx
git commit -m "feat(web): add change-own-password page"
```

---

## Task 14: Atualizar layout do back-office com navegação

**Files:**
- Modify: `web/src/app/(backoffice)/layout.tsx` — adicionar navegação lateral/topo

- [ ] **Step 1: Substituir conteúdo de `web/src/app/(backoffice)/layout.tsx`**

```tsx
import Link from "next/link";
import { redirect } from "next/navigation";

import { Button } from "@/components/ui/button";
import { auth, signOut } from "@/lib/auth";

export default async function BackofficeLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = await auth();
  if (!session) redirect("/login");

  const isAdmin = session.user.role === "admin";

  return (
    <div className="min-h-screen">
      <header className="flex items-center justify-between border-b border-border px-6 py-3">
        <div className="flex items-center gap-6">
          <Link href="/backoffice" className="font-semibold">MyApp</Link>
          <nav className="flex items-center gap-4 text-sm">
            <Link href="/backoffice" className="hover:underline">Dashboard</Link>
            {isAdmin && (
              <Link href="/backoffice/usuarios" className="hover:underline">
                Usuários
              </Link>
            )}
            <Link href="/backoffice/configuracoes/senha" className="hover:underline">
              Minha senha
            </Link>
          </nav>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-sm text-muted-foreground">
            {session.user.name} · {session.user.role}
          </span>
          <form
            action={async () => {
              "use server";
              await signOut({ redirectTo: "/login" });
            }}
          >
            <Button type="submit" variant="secondary">
              Sair
            </Button>
          </form>
        </div>
      </header>
      <main className="p-6">{children}</main>
    </div>
  );
}
```

- [ ] **Step 2: Typecheck e build**

Run: `cd web && pnpm typecheck && pnpm build`
Expected: clean.

- [ ] **Step 3: Commit**

```bash
git add web/src/app/'(backoffice)'/layout.tsx
git commit -m "feat(web): add nav with Usuarios link (admin-only) and Minha senha"
```

---

## Task 15: Smoke test E2E manual + validações finais

- [ ] **Step 1: Reset DB e seed**

```bash
make db-reset
```

Expected: extensão citext criada, migration aplicada, admin seedado.

- [ ] **Step 2: Subir stack**

```bash
docker compose up -d db
cd api && uv run uvicorn app.main:app --port 8000 > /tmp/myapp-api.log 2>&1 &
cd web && pnpm dev > /tmp/myapp-web.log 2>&1 &
sleep 8
```

- [ ] **Step 3: Smoke test manual no browser** (ou via Playwright se preferir automatizar)

Cenários a validar em http://localhost:3000:

1. Login com `admin@example.com` / `admin-password-2026` → vai para `/backoffice` com nav mostrando "Usuários".
2. Click em "Usuários" → lista mostra apenas o admin (não há outros).
3. "Novo usuário" → preencher operador → criar → toast verde, volta para lista, operador aparece.
4. "Editar" o operador → mudar nome → salvar → toast verde, nome atualizado.
5. "Desativar" o operador → confirmar dialog → status muda para "Inativo" → operador some da lista por default.
6. "Mostrar inativos" → operador reaparece.
7. Editar operador inativo → reativar via campo `ativo` (form atualmente não expõe; **atualização do form:** considerar adicionar checkbox "Ativo" no edit form se ainda não exposto. Skip se complica — admin reativa via PATCH manual ou aguarda sub-projetos seguintes).
8. Em "Editar" do próprio admin → tentar mudar role para operador → toast erro "Operação não permitida sobre o próprio usuário".
9. Em "Editar" do próprio admin → tentar desativar → erro idem.
10. Logout → relogar como operador (após reativá-lo) → nav NÃO mostra "Usuários".
11. Operador acessar `/backoffice/usuarios` direto → redireciona para `/backoffice`.
12. "Minha senha" → mudar senha com senha atual incorreta → erro. Com correta → sucesso, relogar com nova senha.
13. Como admin: click em "Redefinir senha" → definir nova → toast → operador relogar com nova senha.

Se algum cenário falhar, debug e ajustar; depois rodar de novo.

- [ ] **Step 4: Rodar suite completa**

```bash
make ci
```

Expected: 53+ testes passando, ruff/pyright/eslint todos limpos.

- [ ] **Step 5: Cleanup processos**

```bash
pkill -f "uvicorn app.main" 2>/dev/null
pkill -f "next dev" 2>/dev/null
```

- [ ] **Step 6: Tag**

```bash
git tag -a sub2-cadastro-usuarios-v1 -m "Sub-projeto 2 concluido: CRUD de usuarios + template arquitetural"
```

---

## Task 16: Atualizar documentação com aprendizados e template

**Files:**
- Create: `docs/architecture/plans/2026-04-25-sub2-cadastro-usuarios-STATUS.md`
- Modify: `docs/coding-style.md` — adicionar seção "Template de CRUD"
- Modify: `docs/security-rules.md` — adicionar regras sobre auto-edição

- [ ] **Step 1: Criar STATUS do sub-projeto 2**

`docs/architecture/plans/2026-04-25-sub2-cadastro-usuarios-STATUS.md`:

```markdown
# Sub-projeto 2 — Cadastro de Usuários — Status

**Branch:** `dev/sub2-cadastro-usuarios`
**Tag:** `sub2-cadastro-usuarios-v1`
**Plano:** [2026-04-25-sub2-cadastro-usuarios.md](2026-04-25-sub2-cadastro-usuarios.md)
**Concluído em:** _<preencher>_

## Entregue

- `/usuarios` — CRUD completo (list, create, detail, update, soft delete)
- `/usuarios/{id}/redefinir-senha` — admin redefine senha de outro
- `/usuarios/me/senha` — usuário muda própria senha (exige senha atual)
- Frontend: lista com filtro ativo/inativo, criar, editar, redefinir senha, mudar própria senha
- Navegação: link "Usuários" só aparece para admin
- Regras de auto-edição: admin não pode mudar próprio role nem se desativar (testado)
- 26 novos testes API (53 total no projeto)

## Padrões estabelecidos como template

Este sub-projeto criou o template replicável:

**Backend:**
- Pydantic schemas em `api/app/schemas/<dominio>.py` com `<X>Create`, `<X>Update`, `<X>Out` separados
- Service em `api/app/services/<dominio>_service.py` levanta exceções de domínio (`<X>NaoEncontradoError`, etc.)
- Routes em `api/app/api/routes/<dominio>.py` traduzem exceções → HTTPException
- Testes por camada: `unit/test_<dominio>_schemas.py`, `integration/test_<dominio>_service.py`, `api/test_<dominio>.py`

**Frontend:**
- Schemas zod em `web/src/lib/schemas/<dominio>.ts` espelhando Pydantic
- API wrappers em `web/src/lib/api/<dominio>.ts` usando `apiFetch` + tags
- Server Actions em `app/(backoffice)/backoffice/<dominio>/actions.ts`
- Páginas: `page.tsx` (lista), `novo/page.tsx`, `[id]/page.tsx`
- Componentes em `components/backoffice/<dominio>/`

**Convenção:** próximos crud's (Escola, Produto, Kit, Cliente) seguem este molde com modificações mínimas.

## Caveats descobertos

_(preencher conforme execução real)_

## Pendências

- Reativar usuário inativo via UI: hoje admin precisa fazer PATCH manual com `{"ativo": true}`. Adicionar botão "Reativar" na tabela quando volume justificar.
- Audit trail (quem criou/alterou): adiar para sub-projeto que adicionar `criado_por_id` em escolas/campanhas (sub-projeto 4 ou 5).
```

- [ ] **Step 2: Adicionar seção em `docs/coding-style.md`**

Adicionar antes de "Cliente HTTP — `apiFetch`":

```markdown
## Template de CRUD (estabelecido no Sub-projeto 2)

Todo novo crud (Escola, Produto, Kit, Cliente, etc.) segue este molde:

### Backend

- `api/app/schemas/<dominio>.py` — `<X>Create`, `<X>Update` (todos campos opcionais), `<X>Out`. Validators para normalização (lowercase, strip).
- `api/app/services/<dominio>_service.py` — funções `criar_X`, `atualizar_X`, `desativar_X`, `listar_Xs`, `buscar_X`. Levanta `<X>NaoEncontradoError`, `<X>ConstraintError` (etc.). **Não conhece HTTP.**
- `api/app/api/routes/<dominio>.py` — converte exceções de service em HTTPException com `detail={"code": ..., "message": ...}`. Sempre `response_model` declarado. `await db.commit()` no fim de mutations.
- Testes:
  - `tests/unit/test_<dominio>_schemas.py` — só Pydantic
  - `tests/integration/test_<dominio>_service.py` — service + DB (rollback)
  - `tests/api/test_<dominio>.py` — happy + 401 + wrong role + 404 + 409 + business rule

### Frontend

- `web/src/lib/schemas/<dominio>.ts` — zod schemas espelhando Pydantic.
- `web/src/lib/api/<dominio>.ts` — wrappers tipados sobre `apiFetch`. Define `<X>_TAG` para revalidação.
- `web/src/app/(backoffice)/backoffice/<dominio>/`:
  - `page.tsx` — Server Component, lista
  - `actions.ts` — Server Actions com `revalidateTag(<X>_TAG)`
  - `novo/page.tsx` — form criar (cliente)
  - `[id]/page.tsx` — detalhe + form editar
- `web/src/components/backoffice/<dominio>/` — `<X>Form` (reutilizado criar/editar), `<X>sTable` (lista cliente).
```

- [ ] **Step 3: Adicionar regra em `docs/security-rules.md`**

Adicionar após a regra 12:

```markdown
### Anti-self-lockout

13. **Operações destrutivas sobre próprio usuário são bloqueadas em service.** Admin não pode mudar próprio role nem se desativar (previne lockout total). Implementação: comparar `alvo.id == current_user.id` em `atualizar_*` e `desativar_*`; levantar `AutoAlteracaoProibidaError` (→ HTTP 400). Aplica-se a qualquer entidade que represente principal de auth.
```

E renumerar as seções seguintes (Input Validation começa em 14, etc.) — usar `sed` ou edição manual cuidadosa.

- [ ] **Step 4: Commit**

```bash
git add docs/
git commit -m "docs: record sub2-cadastro-usuarios learnings and crud template"
```

---

## Self-Review

**1. Spec coverage:**

- ✅ Endpoints `/usuarios/*` (Tasks 4, 5, 6) cobrem GET list/detail, POST create, PATCH update, DELETE soft, POST redefinir-senha, PATCH /me/senha
- ✅ Pydantic schemas separados (Task 1)
- ✅ Service com regras de auto-edição (Task 2, 3)
- ✅ Frontend: lista, criar, editar, redefinir senha, mudar própria senha (Tasks 9-13)
- ✅ Navegação admin-only (Task 14)
- ✅ Componentes shadcn (Task 7)
- ✅ Cliente tipado + zod (Task 8)
- ✅ E2E (Task 15)
- ✅ Docs (Task 16)
- ✅ Decisão #1 (admin define senha): Task 1 + 9
- ✅ Decisão #2 (anti-self-edit): Task 2 + 5 + tests
- ✅ Decisão #3 (soft delete + filtro): Task 2 + 4 + 10
- ✅ Decisão #4 (mudar senha com confirmação): Task 3 + 6 + 13
- ✅ Decisão #5 (campos editáveis): Task 1 + 2
- ✅ Decisão #6 (12 chars): Task 1
- ✅ Decisão #7 (sem self-service): nenhuma rota de "esqueci senha"

**2. Placeholder scan:**

Search results: nenhum "TBD", "TODO", "implement later" ou "fill in details" no plano.

**3. Type consistency:**

- `UsuarioCreate`, `UsuarioUpdate`, `UsuarioOut` — definidos em Task 1, usados consistentemente em 2-13.
- `criar_usuario`, `atualizar_usuario`, `desativar_usuario`, `listar_usuarios`, `buscar_usuario`, `mudar_senha`, `redefinir_senha` — assinaturas batem entre service (Tasks 2, 3) e routes (Tasks 4, 5, 6) e API client (Task 8).
- `UsuarioServiceError` hierarquia consistente: `UsuarioNaoEncontradoError`, `EmailJaCadastradoError`, `AutoAlteracaoProibidaError`, `SenhaAtualIncorretaError`.
- Tags de revalidação: `USUARIOS_TAG = "usuarios"` no Task 8, usado em Task 10 (actions.ts) — consistente.
- `client_admin`, `client_operador` fixtures (Task 4) — usadas consistentemente em testes API das Tasks 4-6.
- `EditarUsuarioClient` componente (Task 11) referenciado em `[id]/page.tsx` no mesmo Task — consistente.
- Caminhos `web/src/components/backoffice/usuarios/<componente>.tsx` consistentes entre tasks.

Plano coerente.
