# Sub-projeto 1 — Fundação — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Entregar um monorepo Next.js 15 + FastAPI + PostgreSQL rodando via Docker Compose, com auth NextAuth v5 funcional (login de operador), testes passando e CI local verde.

**Architecture:** Monorepo com `web/` (Next.js App Router) e `api/` (FastAPI). Postgres 16 em container. NextAuth v5 no frontend valida credenciais contra o FastAPI, que retorna JWT. Testes unitários e integração rodam contra Postgres real. Makefile orquestra tudo.

**Tech Stack:** Next.js 15, React 19, TypeScript 5, Tailwind v4, NextAuth v5, Python 3.12, FastAPI 0.115+, SQLAlchemy 2.x (async), Pydantic v2, Alembic, asyncpg, PostgreSQL 16, Docker Compose, pnpm, uv, pytest, Vitest, ruff, pyright.

**Referências:**
- Spec: `docs/architecture/specs/design.md`
- PRD: `docs/PRD.md`
- CLAUDE.md (regras de código)

---

## Estrutura de arquivos a criar

```
/
├── Makefile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── pnpm-workspace.yaml
│
├── api/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # app factory, lifespan, middlewares
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py              # pydantic-settings
│   │   │   ├── security.py            # JWT, bcrypt
│   │   │   └── logging.py             # structlog
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                # Base declarativa
│   │   │   └── session.py             # async_sessionmaker
│   │   ├── models/
│   │   │   ├── __init__.py            # imports explícitos para Alembic
│   │   │   └── usuario.py             # único modelo do sub-projeto 1
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── auth.py                # LoginRequest, TokenResponse, UsuarioOut
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py                # get_db, get_current_usuario, require_admin
│   │   │   └── routes/
│   │   │       ├── __init__.py
│   │   │       ├── health.py          # GET /health
│   │   │       └── auth.py            # POST /auth/login, POST /auth/refresh
│   │   └── services/
│   │       ├── __init__.py
│   │       └── auth_service.py        # autenticar, gerar token
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py                # fixtures: db, client, usuario
│       ├── unit/
│       │   ├── __init__.py
│       │   └── test_security.py       # hash, verify, jwt
│       ├── integration/
│       │   ├── __init__.py
│       │   └── test_auth_service.py
│       └── api/
│           ├── __init__.py
│           ├── test_health.py
│           └── test_auth.py
│
└── web/
    ├── package.json
    ├── tsconfig.json
    ├── next.config.ts
    ├── postcss.config.mjs
    ├── vitest.config.ts
    ├── playwright.config.ts
    ├── .env.example
    ├── Dockerfile
    ├── middleware.ts                  # NextAuth route protection
    └── src/
        ├── app/
        │   ├── layout.tsx
        │   ├── page.tsx               # redirect para /login ou /backoffice
        │   ├── globals.css            # Tailwind v4 + design tokens
        │   ├── (auth)/
        │   │   └── login/
        │   │       └── page.tsx
        │   ├── (backoffice)/
        │   │   ├── layout.tsx         # protegido, exibe nome do usuário
        │   │   └── page.tsx           # dashboard placeholder
        │   └── api/
        │       └── auth/
        │           └── [...nextauth]/
        │               └── route.ts
        ├── components/
        │   └── ui/
        │       ├── button.tsx
        │       └── input.tsx
        ├── lib/
        │   ├── auth.ts                # NextAuth config
        │   ├── api-client.ts          # cliente tipado do FastAPI
        │   ├── env.ts                 # zod schema para env vars
        │   └── utils.ts               # cn()
        └── types/
            └── next-auth.d.ts         # augmentation para role
```

---

## Task 1: Criar estrutura do monorepo e gitignore

**Files:**
- Create: `./.gitignore`
- Create: `./.env.example`
- Create: `./pnpm-workspace.yaml`
- Create: `./README.md`

- [ ] **Step 1: Criar `.gitignore` na raiz**

```
# Dependencies
node_modules/
.pnpm-store/
__pycache__/
*.py[cod]
*.egg-info/
.venv/
venv/

# Build outputs
.next/
dist/
build/
*.tsbuildinfo

# Env
.env
.env.local
.env.*.local

# IDE
.vscode/
.idea/
.DS_Store

# Test / coverage
coverage/
.coverage
htmlcov/
.pytest_cache/

# Superpowers (brainstorming, agent state)
.superpowers/
```

- [ ] **Step 2: Criar `.env.example` na raiz**

```
# === Shared ===
NODE_ENV=development
ENVIRONMENT=development

# === Frontend (web/.env) ===
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_URL=http://localhost:3000
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=change-me-openssl-rand-base64-32

# === Backend (api/.env) ===
DATABASE_URL=postgresql+asyncpg://myapp:myapp@localhost:5433/myapp
JWT_SECRET=change-me-same-as-nextauth-secret
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=15
JWT_REFRESH_EXPIRE_DAYS=7
CORS_ORIGINS=http://localhost:3000
```

- [ ] **Step 3: Criar `pnpm-workspace.yaml`**

```yaml
packages:
  - 'web'
```

- [ ] **Step 4: Criar `README.md` mínimo**

```markdown
# MyApp

Aplicação web fullstack.

## Setup

```bash
make setup
cp .env.example .env
make dev
```

Ver `CLAUDE.md` para regras de código e `docs/PRD.md` para o produto.
```

- [ ] **Step 5: Commit**

```bash
git add .gitignore .env.example pnpm-workspace.yaml README.md
git commit -m "chore: initialize monorepo structure"
```

---

## Task 2: Docker Compose com PostgreSQL

**Files:**
- Create: `./docker-compose.yml`

- [ ] **Step 1: Criar `docker-compose.yml`**

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: myapp
      POSTGRES_PASSWORD: myapp
      POSTGRES_DB: myapp
    ports:
      - "5433:5432"
    volumes:
      - myapp_pg_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U myapp -d myapp"]
      interval: 5s
      timeout: 3s
      retries: 10

volumes:
  myapp_pg_data:
```

- [ ] **Step 2: Testar que sobe**

Run: `docker compose up -d db && docker compose ps`
Expected: container `db` listado como `healthy` após ~10s

- [ ] **Step 3: Testar conexão**

Run: `docker compose exec db psql -U myapp -d myapp -c "SELECT version();"`
Expected: mostra versão PostgreSQL 16

- [ ] **Step 4: Derrubar**

Run: `docker compose down`

- [ ] **Step 5: Commit**

```bash
git add docker-compose.yml
git commit -m "chore: add postgres 16 via docker compose"
```

---

## Task 3: Backend — estrutura base do FastAPI

**Files:**
- Create: `api/pyproject.toml`
- Create: `api/app/__init__.py`
- Create: `api/app/main.py`
- Create: `api/app/core/__init__.py`
- Create: `api/app/core/config.py`
- Create: `api/app/core/logging.py`
- Create: `api/app/api/__init__.py`
- Create: `api/app/api/routes/__init__.py`
- Create: `api/app/api/routes/health.py`

- [ ] **Step 1: Criar `api/pyproject.toml`**

```toml
[project]
name = "myapp-api"
version = "0.1.0"
description = "MyApp backend"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.30",
    "pydantic>=2.8",
    "pydantic-settings>=2.4",
    "sqlalchemy>=2.0.30",
    "asyncpg>=0.29",
    "alembic>=1.13",
    "python-jose[cryptography]>=3.3",
    "passlib[bcrypt]>=1.7",
    "structlog>=24.1",
    "email-validator>=2.2",
    "httpx>=0.27",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=0.23",
    "pytest-cov>=5.0",
    "ruff>=0.6",
    "pyright>=1.1.380",
    "bandit>=1.7",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "N", "UP", "B", "SIM", "ASYNC"]
ignore = ["E501"]

[tool.pyright]
pythonVersion = "3.12"
typeCheckingMode = "strict"
reportMissingImports = true
reportMissingTypeStubs = false

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 2: Instalar dependências do backend**

Run: `cd api && uv sync --extra dev`
Expected: `.venv` criado, dependências instaladas.

- [ ] **Step 3: Criar `api/app/__init__.py`**

Arquivo vazio.

- [ ] **Step 4: Criar `api/app/core/__init__.py`**

Arquivo vazio.

- [ ] **Step 5: Criar `api/app/core/config.py`**

```python
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ENVIRONMENT: str = "development"
    DATABASE_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_EXPIRE_DAYS: int = 7
    CORS_ORIGINS: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()  # type: ignore[call-arg]
```

- [ ] **Step 6: Criar `api/app/core/logging.py`**

```python
import logging
import sys

import structlog


def configure_logging() -> None:
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO,
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


logger = structlog.get_logger()
```

- [ ] **Step 7: Criar `api/app/api/__init__.py` e `api/app/api/routes/__init__.py`**

Arquivos vazios.

- [ ] **Step 8: Criar `api/app/api/routes/health.py`**

```python
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 9: Criar `api/app/main.py`**

```python
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health
from app.core.config import settings
from app.core.logging import configure_logging, logger


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    logger.info("app_starting", environment=settings.ENVIRONMENT)
    yield
    logger.info("app_stopping")


def create_app() -> FastAPI:
    app = FastAPI(title="MyApp API", version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    return app


app = create_app()
```

- [ ] **Step 10: Configurar `.env` do backend**

Run: `cd api && cp ../.env.example .env`

- [ ] **Step 11: Testar boot do FastAPI**

Run: `cd api && uv run uvicorn app.main:app --reload --port 8000 &`
Then: `curl http://localhost:8000/health`
Expected: `{"status":"ok"}`
Kill: `pkill -f "uvicorn app.main"`

- [ ] **Step 12: Commit**

```bash
git add api/
git commit -m "feat(api): initialize fastapi with config, logging and health endpoint"
```

---

## Task 4: Backend — camada de banco (SQLAlchemy async)

**Files:**
- Create: `api/app/db/__init__.py`
- Create: `api/app/db/base.py`
- Create: `api/app/db/session.py`

- [ ] **Step 1: Criar `api/app/db/__init__.py`**

Arquivo vazio.

- [ ] **Step 2: Criar `api/app/db/base.py`**

```python
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base declarativa para todos os models."""


class TimestampMixin:
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


def gen_uuid() -> UUID:
    return uuid4()
```

- [ ] **Step 3: Criar `api/app/db/session.py`**

```python
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False, future=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
```

- [ ] **Step 4: Commit**

```bash
git add api/app/db/
git commit -m "feat(api): add sqlalchemy async base and session"
```

---

## Task 5: Backend — Alembic setup

**Files:**
- Create: `api/alembic.ini`
- Create: `api/alembic/env.py`
- Create: `api/alembic/script.py.mako`
- Create: `api/alembic/versions/.gitkeep`

- [ ] **Step 1: Criar `api/alembic.ini`**

```ini
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os
sqlalchemy.url = driver://user:pass@localhost/dbname

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 2: Criar `api/alembic/env.py`**

```python
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import settings
from app.db.base import Base
from app.models import *  # noqa: F401,F403 — import para Alembic detectar modelos

config = context.config
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 3: Criar `api/alembic/script.py.mako`**

```python
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: str | None = ${repr(down_revision)}
branch_labels: str | Sequence[str] | None = ${repr(branch_labels)}
depends_on: str | Sequence[str] | None = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

- [ ] **Step 4: Criar `api/alembic/versions/.gitkeep`**

Arquivo vazio.

- [ ] **Step 5: Criar `api/app/models/__init__.py` (import hub vazio por enquanto)**

```python
# Re-exporta todos os modelos para o Alembic detectar.
# Adicione imports conforme novos modelos são criados.
```

- [ ] **Step 6: Testar que alembic inicializa sem erros**

Run: `docker compose up -d db`
Run: `cd api && uv run alembic current`
Expected: sem erro, sem output (nenhuma revisão aplicada).

- [ ] **Step 7: Commit**

```bash
git add api/alembic.ini api/alembic/ api/app/models/__init__.py
git commit -m "feat(api): add alembic migrations setup"
```

---

## Task 6: Backend — segurança (bcrypt + JWT) com testes

**Files:**
- Create: `api/app/core/security.py`
- Create: `api/tests/__init__.py`
- Create: `api/tests/unit/__init__.py`
- Create: `api/tests/unit/test_security.py`

- [ ] **Step 1: Criar `api/tests/__init__.py` e `api/tests/unit/__init__.py`**

Arquivos vazios.

- [ ] **Step 2: Escrever os testes (TDD) em `api/tests/unit/test_security.py`**

```python
from datetime import UTC, datetime, timedelta

import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_password_returns_bcrypt_hash() -> None:
    hashed = hash_password("senha123")
    assert hashed != "senha123"
    assert hashed.startswith("$2b$") or hashed.startswith("$2a$")


def test_verify_password_accepts_correct_password() -> None:
    hashed = hash_password("senha123")
    assert verify_password("senha123", hashed) is True


def test_verify_password_rejects_wrong_password() -> None:
    hashed = hash_password("senha123")
    assert verify_password("errada", hashed) is False


def test_create_access_token_embeds_claims() -> None:
    token = create_access_token(subject="user-123", role="admin")
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_access_token_expires() -> None:
    token = create_access_token(subject="user-123", role="admin", expires_delta=timedelta(seconds=-1))
    with pytest.raises(ValueError, match="expired"):
        decode_token(token)


def test_refresh_token_has_type_refresh() -> None:
    token = create_refresh_token(subject="user-123")
    payload = decode_token(token)
    assert payload["type"] == "refresh"


def test_decode_invalid_token_raises() -> None:
    with pytest.raises(ValueError):
        decode_token("nao-eh-um-jwt")
```

- [ ] **Step 3: Rodar testes e confirmar que falham**

Run: `cd api && uv run pytest tests/unit/test_security.py -v`
Expected: FAIL (ImportError em `app.core.security`)

- [ ] **Step 4: Implementar `api/app/core/security.py`**

```python
from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return _pwd.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd.verify(plain, hashed)


def _create_token(
    *,
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_access_token(
    *,
    subject: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    delta = expires_delta or timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    return _create_token(
        subject=subject,
        token_type="access",
        expires_delta=delta,
        extra_claims={"role": role},
    )


def create_refresh_token(*, subject: str) -> str:
    return _create_token(
        subject=subject,
        token_type="refresh",
        expires_delta=timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS),
    )


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as e:
        msg = str(e).lower()
        if "expired" in msg or "signature has expired" in msg:
            raise ValueError("token expired") from e
        raise ValueError("invalid token") from e
```

- [ ] **Step 5: Rodar testes e confirmar que passam**

Run: `cd api && uv run pytest tests/unit/test_security.py -v`
Expected: 7 passed

- [ ] **Step 6: Commit**

```bash
git add api/app/core/security.py api/tests/
git commit -m "feat(api): add bcrypt and JWT helpers with tests"
```

---

## Task 7: Backend — modelo Usuario + migration

**Files:**
- Create: `api/app/models/usuario.py`
- Modify: `api/app/models/__init__.py`
- Create: `api/alembic/versions/0001_create_usuario.py` (gerado via autogenerate, revisado à mão)

- [ ] **Step 1: Criar `api/app/models/usuario.py`**

```python
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, gen_uuid


class UsuarioRole(StrEnum):
    admin = "admin"
    operador = "operador"


class Usuario(TimestampMixin, Base):
    __tablename__ = "usuario"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=gen_uuid)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(CITEXT, nullable=False, unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UsuarioRole] = mapped_column(
        Enum(UsuarioRole, name="usuario_role", values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        default=UsuarioRole.operador,
    )
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    ultimo_login: Mapped["DateTime | None"] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"Usuario(id={self.id}, email={self.email}, role={self.role})"
```

- [ ] **Step 2: Atualizar `api/app/models/__init__.py`**

```python
from app.models.usuario import Usuario, UsuarioRole

__all__ = ["Usuario", "UsuarioRole"]
```

- [ ] **Step 3: Habilitar extensão CITEXT antes da migration**

Run: `docker compose up -d db`
Run: `docker compose exec db psql -U myapp -d myapp -c "CREATE EXTENSION IF NOT EXISTS citext;"`
Expected: `CREATE EXTENSION`

- [ ] **Step 4: Gerar migration via autogenerate**

Run: `cd api && uv run alembic revision --autogenerate -m "create usuario"`
Expected: arquivo criado em `alembic/versions/` (pegar o hash gerado).

- [ ] **Step 5: Revisar migration à mão**

Abrir o arquivo gerado em `api/alembic/versions/<hash>_create_usuario.py`. Garantir que:
- O `upgrade()` cria a extensão `citext` caso ainda não exista (algumas versões do Alembic pulam isso).
- O `upgrade()` cria a tabela `usuario` com os campos corretos.
- O `downgrade()` dropa `usuario` e o tipo enum `usuario_role`.

Se a extensão citext não estiver na migration, adicionar no topo de `upgrade()`:

```python
op.execute("CREATE EXTENSION IF NOT EXISTS citext")
```

E no final de `downgrade()`:

```python
sa.Enum(name="usuario_role").drop(op.get_bind(), checkfirst=False)
```

- [ ] **Step 6: Renomear arquivo para ordem estável**

Renomear para `0001_create_usuario.py` (mantendo o conteúdo do hash para `revision`):

Run: `cd api/alembic/versions && mv *_create_usuario.py 0001_create_usuario.py`

- [ ] **Step 7: Aplicar migration**

Run: `cd api && uv run alembic upgrade head`
Expected: `INFO  [alembic.runtime.migration] Running upgrade  -> <hash>, create usuario`

- [ ] **Step 8: Verificar tabela no banco**

Run: `docker compose exec db psql -U myapp -d myapp -c "\d usuario"`
Expected: mostra tabela com todas as colunas esperadas.

- [ ] **Step 9: Testar rollback**

Run: `cd api && uv run alembic downgrade -1`
Run: `docker compose exec db psql -U myapp -d myapp -c "\d usuario"`
Expected: erro "Did not find any relation named usuario".

Run: `cd api && uv run alembic upgrade head`

- [ ] **Step 10: Commit**

```bash
git add api/app/models/ api/alembic/versions/0001_create_usuario.py
git commit -m "feat(api): add Usuario model and initial migration"
```

---

## Task 8: Backend — fixtures de teste com Postgres real

**Files:**
- Create: `api/tests/conftest.py`
- Create: `api/tests/integration/__init__.py`

- [ ] **Step 1: Criar `api/tests/integration/__init__.py`**

Arquivo vazio.

- [ ] **Step 2: Criar `api/tests/conftest.py`**

```python
import asyncio
from collections.abc import AsyncIterator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.usuario import Usuario, UsuarioRole


@pytest.fixture(scope="session")
def event_loop() -> Any:
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine() -> AsyncIterator[Any]:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db(test_engine: Any) -> AsyncIterator[AsyncSession]:
    connection = await test_engine.connect()
    transaction = await connection.begin()
    sessionmaker = async_sessionmaker(bind=connection, expire_on_commit=False, class_=AsyncSession)
    session = sessionmaker()
    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()


@pytest_asyncio.fixture
async def client(db: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def override_get_db() -> AsyncIterator[AsyncSession]:
        yield db

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def operador(db: AsyncSession) -> Usuario:
    u = Usuario(
        nome="Op Teste",
        email="op@test.local",
        senha_hash=hash_password("senha-teste-12"),
        role=UsuarioRole.operador,
    )
    db.add(u)
    await db.flush()
    await db.refresh(u)
    return u


@pytest_asyncio.fixture
async def admin(db: AsyncSession) -> Usuario:
    u = Usuario(
        nome="Admin Teste",
        email="admin@test.local",
        senha_hash=hash_password("senha-teste-12"),
        role=UsuarioRole.admin,
    )
    db.add(u)
    await db.flush()
    await db.refresh(u)
    return u
```

- [ ] **Step 3: Rodar os testes unitários ainda funcionam**

Run: `cd api && uv run pytest tests/unit/ -v`
Expected: 7 passed

- [ ] **Step 4: Commit**

```bash
git add api/tests/conftest.py api/tests/integration/__init__.py
git commit -m "test(api): add pytest fixtures for db, client and usuarios"
```

---

## Task 9: Backend — schemas + service de auth (TDD)

**Files:**
- Create: `api/app/schemas/__init__.py`
- Create: `api/app/schemas/auth.py`
- Create: `api/app/services/__init__.py`
- Create: `api/app/services/auth_service.py`
- Create: `api/tests/integration/test_auth_service.py`

- [ ] **Step 1: Criar `api/app/schemas/__init__.py` e `api/app/services/__init__.py`**

Arquivos vazios.

- [ ] **Step 2: Criar `api/app/schemas/auth.py`**

```python
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr

from app.models.usuario import UsuarioRole


class LoginRequest(BaseModel):
    email: EmailStr
    senha: SecretStr = Field(min_length=1, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nome: str
    email: str
    role: UsuarioRole
    ativo: bool
```

- [ ] **Step 3: Escrever testes de integração em `api/tests/integration/test_auth_service.py`**

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usuario import Usuario
from app.services.auth_service import AuthError, autenticar


async def test_autenticar_retorna_usuario_com_credenciais_corretas(
    db: AsyncSession, operador: Usuario
) -> None:
    usuario = await autenticar(db, email="op@test.local", senha="senha-teste-12")
    assert usuario.id == operador.id
    assert usuario.email == "op@test.local"


async def test_autenticar_falha_com_senha_errada(db: AsyncSession, operador: Usuario) -> None:
    with pytest.raises(AuthError):
        await autenticar(db, email="op@test.local", senha="errada")


async def test_autenticar_falha_com_email_inexistente(db: AsyncSession) -> None:
    with pytest.raises(AuthError):
        await autenticar(db, email="nao-existe@test.local", senha="qualquer")


async def test_autenticar_falha_com_usuario_inativo(db: AsyncSession, operador: Usuario) -> None:
    operador.ativo = False
    await db.flush()
    with pytest.raises(AuthError):
        await autenticar(db, email="op@test.local", senha="senha-teste-12")
```

- [ ] **Step 4: Rodar testes e confirmar que falham**

Run: `cd api && uv run pytest tests/integration/test_auth_service.py -v`
Expected: FAIL (ImportError em `app.services.auth_service`)

- [ ] **Step 5: Implementar `api/app/services/auth_service.py`**

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password
from app.models.usuario import Usuario


class AuthError(Exception):
    """Falha de autenticação — credenciais inválidas ou usuário inativo."""


async def autenticar(db: AsyncSession, *, email: str, senha: str) -> Usuario:
    result = await db.execute(select(Usuario).where(Usuario.email == email))
    usuario = result.scalar_one_or_none()
    if usuario is None:
        raise AuthError("invalid credentials")
    if not usuario.ativo:
        raise AuthError("invalid credentials")
    if not verify_password(senha, usuario.senha_hash):
        raise AuthError("invalid credentials")
    return usuario
```

- [ ] **Step 6: Rodar testes e confirmar que passam**

Run: `cd api && uv run pytest tests/integration/test_auth_service.py -v`
Expected: 4 passed

- [ ] **Step 7: Commit**

```bash
git add api/app/schemas/ api/app/services/ api/tests/integration/
git commit -m "feat(api): add auth schemas and authenticate service with tests"
```

---

## Task 10: Backend — rotas de auth + dependencies

**Files:**
- Create: `api/app/api/deps.py`
- Create: `api/app/api/routes/auth.py`
- Modify: `api/app/main.py`
- Create: `api/tests/api/__init__.py`
- Create: `api/tests/api/test_health.py`
- Create: `api/tests/api/test_auth.py`

- [ ] **Step 1: Criar `api/tests/api/__init__.py`**

Arquivo vazio.

- [ ] **Step 2: Criar `api/tests/api/test_health.py`**

```python
from httpx import AsyncClient


async def test_health_endpoint_retorna_ok(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 3: Rodar e confirmar que passa**

Run: `cd api && uv run pytest tests/api/test_health.py -v`
Expected: 1 passed

- [ ] **Step 4: Escrever testes de auth em `api/tests/api/test_auth.py`**

```python
from httpx import AsyncClient

from app.models.usuario import Usuario


async def test_login_retorna_tokens_com_credenciais_corretas(
    client: AsyncClient, operador: Usuario
) -> None:
    response = await client.post(
        "/auth/login",
        json={"email": "op@test.local", "senha": "senha-teste-12"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"


async def test_login_rejeita_credenciais_invalidas(client: AsyncClient, operador: Usuario) -> None:
    response = await client.post(
        "/auth/login",
        json={"email": "op@test.local", "senha": "errada"},
    )
    assert response.status_code == 401


async def test_login_rejeita_email_inexistente(client: AsyncClient) -> None:
    response = await client.post(
        "/auth/login",
        json={"email": "nao-existe@test.local", "senha": "qualquer123"},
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
        json={"email": "op@test.local", "senha": "senha-teste-12"},
    )
    token = login.json()["access_token"]

    response = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "op@test.local"
    assert body["role"] == "operador"


async def test_me_sem_token_retorna_401(client: AsyncClient) -> None:
    response = await client.get("/auth/me")
    assert response.status_code == 401


async def test_me_com_token_invalido_retorna_401(client: AsyncClient) -> None:
    response = await client.get("/auth/me", headers={"Authorization": "Bearer nao-eh-jwt"})
    assert response.status_code == 401
```

- [ ] **Step 5: Rodar e confirmar que falham**

Run: `cd api && uv run pytest tests/api/test_auth.py -v`
Expected: FAIL (ImportError — `/auth/login` não existe)

- [ ] **Step 6: Criar `api/app/api/deps.py`**

```python
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_db
from app.models.usuario import Usuario, UsuarioRole

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_usuario(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Usuario:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "missing_token", "message": "Authentication required"},
        )
    try:
        payload = decode_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_token", "message": str(exc)},
        ) from exc

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "wrong_token_type", "message": "Expected access token"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid")

    result = await db.execute(select(Usuario).where(Usuario.id == UUID(user_id)))
    usuario = result.scalar_one_or_none()
    if usuario is None or not usuario.ativo:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid")
    return usuario


def require_role(*roles: UsuarioRole):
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
```

- [ ] **Step 7: Criar `api/app/api/routes/auth.py`**

```python
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_usuario
from app.core.security import create_access_token, create_refresh_token
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.auth import LoginRequest, TokenResponse, UsuarioOut
from app.services.auth_service import AuthError, autenticar

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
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
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_credentials", "message": "Invalid credentials"},
        ) from exc

    usuario.ultimo_login = datetime.now(UTC)
    await db.flush()

    access = create_access_token(subject=str(usuario.id), role=usuario.role.value)
    refresh = create_refresh_token(subject=str(usuario.id))
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.get("/me", response_model=UsuarioOut)
async def me(current: Annotated[Usuario, Depends(get_current_usuario)]) -> Usuario:
    return current
```

- [ ] **Step 8: Modificar `api/app/main.py` para incluir router de auth**

Alterar o bloco `app.include_router(health.router)` para:

```python
from app.api.routes import auth, health

# ... dentro de create_app():
app.include_router(health.router)
app.include_router(auth.router)
```

- [ ] **Step 9: Rodar testes de auth e confirmar que passam**

Run: `cd api && uv run pytest tests/api/test_auth.py -v`
Expected: 7 passed

- [ ] **Step 10: Rodar suite completa**

Run: `cd api && uv run pytest -v`
Expected: 18 passed (7 security + 4 service + 7 api)

- [ ] **Step 11: Commit**

```bash
git add api/app/api/ api/app/main.py api/tests/api/
git commit -m "feat(api): add /auth/login and /auth/me with RBAC deps"
```

---

## Task 11: Backend — Dockerfile

**Files:**
- Create: `api/Dockerfile`

- [ ] **Step 1: Criar `api/Dockerfile`**

```dockerfile
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.4 /uv /usr/local/bin/uv

COPY pyproject.toml ./
RUN uv sync --frozen --no-dev || uv sync --no-dev

COPY app ./app
COPY alembic.ini ./
COPY alembic ./alembic

ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Testar build**

Run: `cd api && docker build -t myapp-api:dev .`
Expected: build completa sem erros.

- [ ] **Step 3: Commit**

```bash
git add api/Dockerfile
git commit -m "chore(api): add production Dockerfile"
```

---

## Task 12: Frontend — inicializar Next.js 15

**Files:**
- Create: `web/package.json`
- Create: `web/tsconfig.json`
- Create: `web/next.config.ts`
- Create: `web/postcss.config.mjs`
- Create: `web/.env.example`
- Create: `web/src/app/layout.tsx`
- Create: `web/src/app/page.tsx`
- Create: `web/src/app/globals.css`

- [ ] **Step 1: Criar `web/package.json`**

```json
{
  "name": "myapp-web",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint",
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "test:watch": "vitest",
    "test:e2e": "playwright test"
  },
  "dependencies": {
    "next": "^15.0.3",
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "next-auth": "5.0.0-beta.25",
    "zod": "^3.23.8",
    "clsx": "^2.1.1",
    "tailwind-merge": "^2.5.4"
  },
  "devDependencies": {
    "@types/node": "^22.9.0",
    "@types/react": "^19.0.1",
    "@types/react-dom": "^19.0.1",
    "@tailwindcss/postcss": "^4.0.0",
    "tailwindcss": "^4.0.0",
    "typescript": "^5.6.3",
    "eslint": "^9",
    "eslint-config-next": "^15.0.3",
    "vitest": "^2.1.5",
    "@vitest/ui": "^2.1.5",
    "jsdom": "^25.0.1",
    "@testing-library/react": "^16.0.1",
    "@testing-library/jest-dom": "^6.6.3",
    "@playwright/test": "^1.48.2"
  }
}
```

- [ ] **Step 2: Criar `web/tsconfig.json`**

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": false,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
```

- [ ] **Step 3: Criar `web/next.config.ts`**

```ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  experimental: { typedRoutes: true },
};

export default nextConfig;
```

- [ ] **Step 4: Criar `web/postcss.config.mjs`**

```js
export default {
  plugins: {
    "@tailwindcss/postcss": {},
  },
};
```

- [ ] **Step 5: Criar `web/src/app/globals.css`**

```css
@import "tailwindcss";

@theme {
  --color-primary: oklch(0.65 0.18 260);
  --color-primary-foreground: oklch(0.98 0 0);
  --color-surface: oklch(0.99 0 0);
  --color-surface-muted: oklch(0.96 0 0);
  --color-border: oklch(0.9 0 0);
  --color-foreground: oklch(0.2 0 0);
  --color-muted-foreground: oklch(0.5 0 0);
  --color-danger: oklch(0.6 0.22 25);
}

html, body { height: 100%; }
body {
  background: var(--color-surface);
  color: var(--color-foreground);
  font-family: system-ui, -apple-system, sans-serif;
}
```

- [ ] **Step 6: Criar `web/src/app/layout.tsx`**

```tsx
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MyApp",
  description: "Sistema de gestão",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
```

- [ ] **Step 7: Criar `web/src/app/page.tsx`**

```tsx
import { redirect } from "next/navigation";

export default function RootPage() {
  redirect("/login");
}
```

- [ ] **Step 8: Criar `web/.env.example`**

```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_URL=http://localhost:3000
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=change-me-openssl-rand-base64-32
```

- [ ] **Step 9: Instalar dependências**

Run: `cd web && pnpm install`
Expected: `node_modules/` populado.

- [ ] **Step 10: Copiar env**

Run: `cd web && cp .env.example .env.local`

- [ ] **Step 11: Testar build Next.js**

Run: `cd web && pnpm build`
Expected: build concluído sem erros (pode avisar sobre rotas vazias — ok).

- [ ] **Step 12: Commit**

```bash
git add web/package.json web/tsconfig.json web/next.config.ts web/postcss.config.mjs web/.env.example web/src/
git commit -m "feat(web): initialize next.js 15 with tailwind v4"
```

---

## Task 13: Frontend — utilitários (env, utils, api-client)

**Files:**
- Create: `web/src/lib/env.ts`
- Create: `web/src/lib/utils.ts`
- Create: `web/src/lib/api-client.ts`
- Create: `web/src/components/ui/button.tsx`
- Create: `web/src/components/ui/input.tsx`

- [ ] **Step 1: Criar `web/src/lib/env.ts`**

```ts
import { z } from "zod";

const schema = z.object({
  NEXT_PUBLIC_API_URL: z.string().url(),
  NEXT_PUBLIC_APP_URL: z.string().url(),
  NEXTAUTH_URL: z.string().url(),
  NEXTAUTH_SECRET: z.string().min(16),
});

export const env = schema.parse({
  NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
  NEXT_PUBLIC_APP_URL: process.env.NEXT_PUBLIC_APP_URL,
  NEXTAUTH_URL: process.env.NEXTAUTH_URL,
  NEXTAUTH_SECRET: process.env.NEXTAUTH_SECRET,
});
```

- [ ] **Step 2: Criar `web/src/lib/utils.ts`**

```ts
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

- [ ] **Step 3: Criar `web/src/lib/api-client.ts`**

```ts
import { env } from "@/lib/env";

export class ApiError extends Error {
  constructor(public status: number, public detail: unknown) {
    super(`API error ${status}`);
  }
}

type Options = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  token?: string;
};

export async function apiFetch<T>(path: string, opts: Options = {}): Promise<T> {
  const { method = "GET", body, token } = opts;
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${env.NEXT_PUBLIC_API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });

  if (!res.ok) {
    let detail: unknown = undefined;
    try {
      detail = await res.json();
    } catch {
      detail = await res.text();
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}
```

- [ ] **Step 4: Criar `web/src/components/ui/button.tsx`**

```tsx
import { cn } from "@/lib/utils";
import type { ButtonHTMLAttributes } from "react";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary";
};

export function Button({ className, variant = "primary", ...props }: ButtonProps) {
  return (
    <button
      className={cn(
        "rounded-md px-4 py-2 font-medium transition-colors",
        "focus:outline-none focus:ring-2 focus:ring-offset-2",
        variant === "primary" && "bg-[var(--color-primary)] text-[var(--color-primary-foreground)] hover:opacity-90",
        variant === "secondary" && "bg-[var(--color-surface-muted)] text-[var(--color-foreground)] hover:bg-[var(--color-border)]",
        "disabled:opacity-50 disabled:cursor-not-allowed",
        className,
      )}
      {...props}
    />
  );
}
```

- [ ] **Step 5: Criar `web/src/components/ui/input.tsx`**

```tsx
import { cn } from "@/lib/utils";
import type { InputHTMLAttributes } from "react";

type InputProps = InputHTMLAttributes<HTMLInputElement>;

export function Input({ className, ...props }: InputProps) {
  return (
    <input
      className={cn(
        "w-full rounded-md border border-[var(--color-border)] bg-[var(--color-surface)]",
        "px-3 py-2 text-sm text-[var(--color-foreground)]",
        "focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)]",
        "disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}
```

- [ ] **Step 6: Testar typecheck**

Run: `cd web && pnpm typecheck`
Expected: sem erros.

- [ ] **Step 7: Commit**

```bash
git add web/src/lib/ web/src/components/
git commit -m "feat(web): add env, utils, api-client and ui primitives"
```

---

## Task 14: Frontend — NextAuth v5 com Credentials provider

**Files:**
- Create: `web/src/lib/auth.ts`
- Create: `web/src/types/next-auth.d.ts`
- Create: `web/src/app/api/auth/[...nextauth]/route.ts`
- Create: `web/middleware.ts`

- [ ] **Step 1: Criar `web/src/types/next-auth.d.ts`**

```ts
import type { DefaultSession } from "next-auth";

type UserRole = "admin" | "operador" | "responsavel";

declare module "next-auth" {
  interface Session {
    user: DefaultSession["user"] & {
      id: string;
      role: UserRole;
    };
    accessToken: string;
  }

  interface User {
    id: string;
    email: string;
    name: string;
    role: UserRole;
    accessToken: string;
    refreshToken: string;
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    id: string;
    role: UserRole;
    accessToken: string;
    refreshToken: string;
  }
}
```

- [ ] **Step 2: Criar `web/src/lib/auth.ts`**

```ts
import NextAuth from "next-auth";
import Credentials from "next-auth/providers/credentials";
import { z } from "zod";

import { apiFetch, ApiError } from "@/lib/api-client";

const credSchema = z.object({
  email: z.string().email(),
  senha: z.string().min(1),
});

type TokenResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
};

type UsuarioOut = {
  id: string;
  nome: string;
  email: string;
  role: "admin" | "operador";
  ativo: boolean;
};

export const { handlers, auth, signIn, signOut } = NextAuth({
  session: { strategy: "jwt", maxAge: 60 * 60 * 8 },
  pages: { signIn: "/login" },
  providers: [
    Credentials({
      credentials: { email: {}, senha: {} },
      async authorize(raw) {
        const parsed = credSchema.safeParse(raw);
        if (!parsed.success) return null;
        try {
          const tokens = await apiFetch<TokenResponse>("/auth/login", {
            method: "POST",
            body: parsed.data,
          });
          const me = await apiFetch<UsuarioOut>("/auth/me", { token: tokens.access_token });
          return {
            id: me.id,
            email: me.email,
            name: me.nome,
            role: me.role,
            accessToken: tokens.access_token,
            refreshToken: tokens.refresh_token,
          };
        } catch (e) {
          if (e instanceof ApiError && e.status === 401) return null;
          throw e;
        }
      },
    }),
  ],
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.id = user.id;
        token.role = user.role;
        token.accessToken = user.accessToken;
        token.refreshToken = user.refreshToken;
      }
      return token;
    },
    async session({ session, token }) {
      session.user.id = token.id;
      session.user.role = token.role;
      session.accessToken = token.accessToken;
      return session;
    },
  },
});
```

- [ ] **Step 3: Criar `web/src/app/api/auth/[...nextauth]/route.ts`**

```ts
export { GET, POST } from "@/lib/auth";
```

- [ ] **Step 4: Criar `web/middleware.ts`**

```ts
export { auth as middleware } from "@/lib/auth";

export const config = {
  matcher: ["/backoffice/:path*"],
};
```

- [ ] **Step 5: Typecheck**

Run: `cd web && pnpm typecheck`
Expected: sem erros.

- [ ] **Step 6: Commit**

```bash
git add web/src/lib/auth.ts web/src/types/ web/src/app/api/ web/middleware.ts
git commit -m "feat(web): add next-auth v5 credentials provider integrated with fastapi"
```

---

## Task 15: Frontend — página de login e backoffice protegido

**Files:**
- Create: `web/src/app/(auth)/login/page.tsx`
- Create: `web/src/app/(backoffice)/layout.tsx`
- Create: `web/src/app/(backoffice)/page.tsx`

- [ ] **Step 1: Criar `web/src/app/(auth)/login/page.tsx`**

```tsx
"use client";
// client component — precisa de useState para controle do form e signIn().

import { useState, type FormEvent } from "react";
import { signIn } from "next-auth/react";
import { useRouter, useSearchParams } from "next/navigation";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export default function LoginPage() {
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setErro(null);
    setCarregando(true);
    const res = await signIn("credentials", { email, senha, redirect: false });
    setCarregando(false);
    if (res?.error) {
      setErro("Credenciais inválidas.");
      return;
    }
    const callback = params.get("callbackUrl") ?? "/backoffice";
    router.push(callback);
  }

  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <form onSubmit={onSubmit} className="w-full max-w-sm space-y-4 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-6">
        <h1 className="text-xl font-semibold">Entrar</h1>
        <div>
          <label className="mb-1 block text-sm">E-mail</label>
          <Input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm">Senha</label>
          <Input
            type="password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            required
            autoComplete="current-password"
          />
        </div>
        {erro && <p className="text-sm text-[var(--color-danger)]">{erro}</p>}
        <Button type="submit" disabled={carregando} className="w-full">
          {carregando ? "Entrando..." : "Entrar"}
        </Button>
      </form>
    </main>
  );
}
```

- [ ] **Step 2: Criar `web/src/app/(backoffice)/layout.tsx`**

```tsx
import { auth, signOut } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { redirect } from "next/navigation";

export default async function BackofficeLayout({ children }: { children: React.ReactNode }) {
  const session = await auth();
  if (!session) redirect("/login");

  return (
    <div className="min-h-screen">
      <header className="flex items-center justify-between border-b border-[var(--color-border)] px-6 py-3">
        <span className="font-semibold">MyApp</span>
        <div className="flex items-center gap-4">
          <span className="text-sm text-[var(--color-muted-foreground)]">
            {session.user.name} · {session.user.role}
          </span>
          <form action={async () => {
            "use server";
            await signOut({ redirectTo: "/login" });
          }}>
            <Button type="submit" variant="secondary">Sair</Button>
          </form>
        </div>
      </header>
      <main className="p-6">{children}</main>
    </div>
  );
}
```

- [ ] **Step 3: Criar `web/src/app/(backoffice)/page.tsx`**

```tsx
export default function BackofficeHome() {
  return (
    <section>
      <h1 className="text-2xl font-semibold">Dashboard</h1>
      <p className="mt-2 text-[var(--color-muted-foreground)]">
        Bem-vindo ao sistema. Mais módulos serão adicionados em seguida.
      </p>
    </section>
  );
}
```

- [ ] **Step 4: Typecheck e build**

Run: `cd web && pnpm typecheck && pnpm build`
Expected: sem erros.

- [ ] **Step 5: Commit**

```bash
git add web/src/app/
git commit -m "feat(web): add login page and protected backoffice layout"
```

---

## Task 16: Seed de usuário admin para desenvolvimento

**Files:**
- Create: `api/scripts/__init__.py`
- Create: `api/scripts/seed.py`

- [ ] **Step 1: Criar `api/scripts/__init__.py`**

Arquivo vazio.

- [ ] **Step 2: Criar `api/scripts/seed.py`**

```python
"""
Seed de desenvolvimento: cria um usuário admin padrão se não existir.
Uso: `cd api && uv run python -m scripts.seed`
"""

import asyncio
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import hash_password
from app.models.usuario import Usuario, UsuarioRole

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin-password-2026"


async def run() -> int:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    sm = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with sm() as db:
        exists = await db.execute(select(Usuario).where(Usuario.email == ADMIN_EMAIL))
        if exists.scalar_one_or_none():
            print(f"ok — {ADMIN_EMAIL} ja existe")
            await engine.dispose()
            return 0
        admin = Usuario(
            nome="Admin",
            email=ADMIN_EMAIL,
            senha_hash=hash_password(ADMIN_PASSWORD),
            role=UsuarioRole.admin,
        )
        db.add(admin)
        await db.commit()
        print(f"ok — criado {ADMIN_EMAIL} / senha={ADMIN_PASSWORD}")
    await engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(run()))
```

- [ ] **Step 3: Rodar seed**

Run: `docker compose up -d db`
Run: `cd api && uv run alembic upgrade head && uv run python -m scripts.seed`
Expected: `ok — criado admin@example.com / senha=admin-password-2026`

- [ ] **Step 4: Testar idempotência**

Run: `cd api && uv run python -m scripts.seed`
Expected: `ok — admin@example.com ja existe`

- [ ] **Step 5: Commit**

```bash
git add api/scripts/
git commit -m "feat(api): add dev seed script for admin user"
```

---

## Task 17: Makefile orquestrando tudo

**Files:**
- Create: `Makefile`

- [ ] **Step 1: Criar `Makefile` na raiz**

```makefile
.PHONY: setup dev dev-api dev-web db-up db-down db-reset migrate seed test lint typecheck ci

setup:
	cd api && uv sync --extra dev
	cd web && pnpm install
	@echo "ok — rode 'cp .env.example .env', copie para api/.env e web/.env.local"

db-up:
	docker compose up -d db

db-down:
	docker compose down

db-reset:
	docker compose down -v
	docker compose up -d db
	@until docker compose exec -T db pg_isready -U myapp -d myapp > /dev/null 2>&1; do sleep 1; done
	docker compose exec -T db psql -U myapp -d myapp -c "CREATE EXTENSION IF NOT EXISTS citext;"
	cd api && uv run alembic upgrade head
	cd api && uv run python -m scripts.seed

migrate:
	cd api && uv run alembic upgrade head

seed:
	cd api && uv run python -m scripts.seed

dev-api:
	cd api && uv run uvicorn app.main:app --reload --port 8000

dev-web:
	cd web && pnpm dev

test:
	cd api && uv run pytest -v
	cd web && pnpm test

lint:
	cd api && uv run ruff check . && uv run ruff format --check .
	cd web && pnpm lint

typecheck:
	cd api && uv run pyright
	cd web && pnpm typecheck

ci: lint typecheck test
```

- [ ] **Step 2: Testar comandos principais**

Run: `make setup`
Expected: instala deps sem erro.

Run: `make db-reset`
Expected: banco recriado, migration aplicada, seed rodou.

Run: `make test`
Expected: 18 passed no backend (frontend sem testes ainda, pnpm test pode passar vazio).

- [ ] **Step 3: Commit**

```bash
git add Makefile
git commit -m "chore: add Makefile orchestrating dev/test/lint commands"
```

---

## Task 18: Smoke test E2E manual + commit final

- [ ] **Step 1: Garantir que tudo está rodando**

Run: `make db-reset`
Run: `make dev-api &` (no background)
Run: `make dev-web &` (no background)

- [ ] **Step 2: Testar manualmente no browser**

- Abrir `http://localhost:3000` → deve redirecionar para `/login`
- Fazer login com `admin@example.com` / `admin-password-2026`
- Deve redirecionar para `/backoffice` e mostrar "Dashboard" + nome/role no header
- Clicar em "Sair" → deve voltar para `/login`
- Tentar acessar `/backoffice` direto sem login → deve redirecionar para `/login`

- [ ] **Step 3: Matar processos**

Run: `pkill -f "uvicorn app.main" && pkill -f "next dev"`

- [ ] **Step 4: Rodar CI completo**

Run: `make ci`
Expected: tudo passa.

- [ ] **Step 5: Commit de fechamento (se houver mudanças pendentes)**

```bash
git status
# Se tudo ok, nenhum commit necessário.
```

- [ ] **Step 6: Tag do sub-projeto**

```bash
git tag -a sub1-fundacao-v1 -m "Sub-projeto 1 concluido: fundacao do monorepo com auth funcional"
```

---

## Self-Review

**1. Spec coverage** (referente a `docs/architecture/specs/design.md`):

- Arquitetura geral (seção 1): stack Next.js + FastAPI + Postgres ✅ (Tasks 2, 3, 12)
- Autenticação fluxo 1 — NextAuth + JWT (seção 2): ✅ (Tasks 6, 9, 10, 14, 15)
- Autenticação fluxo 2 — rota pública sem auth: **não escopado aqui** (será sub-projeto 4)
- Roles (admin/operador/responsavel): ✅ (Tasks 7, 10, 14) — apenas `admin` e `operador` implementados; `responsavel` será adicionado no sub-projeto 4
- Modelo `usuario` (seção 3, final): ✅ (Task 7)
- Demais tabelas: **fora de escopo** (sub-projetos 2, 3, 4, 5)
- Princípios: separação `routes`/`services`/`models` ✅, async all the way ✅, UUIDs públicos ✅, TIMESTAMPTZ ✅, Pydantic v2 ✅, SQLAlchemy 2.x ✅

**2. Placeholder scan:** Sem "TBD", "TODO", "implement later". Todos os trechos de código estão completos.

**3. Type consistency:**
- `UsuarioRole` (enum StrEnum) usado em `usuario.py`, `auth.py` (schema), `deps.py` — consistente
- `Usuario` (model) usado em fixtures, service, routes, deps — consistente
- `UsuarioOut` (schema) retornado em `/auth/me` — consistente
- NextAuth `UserRole` tipo em `next-auth.d.ts` inclui `"responsavel"` — consistente com o spec (apenas não usado nesta fase)
- `apiFetch`/`ApiError` usados em `auth.ts` — consistente

**4. Valores de teste consistentes:**
- Senha seed `admin-password-2026` tem 15 chars — ok para bcrypt
- Senhas de teste `senha-teste-12` têm ≥ 12 chars — compatível com o campo `SecretStr = Field(min_length=1, max_length=200)` (sem restrição forte por enquanto, será endurecida no sub-projeto 4)

Plano completo e coerente.
