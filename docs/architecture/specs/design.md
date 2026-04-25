# Technical Design Spec

> **PRD de referencia:** `docs/PRD.md`

**Goal:** Sistema web monorepo (Next.js 15 + FastAPI + PostgreSQL) com auth, CRUD de usuarios internos e infraestrutura para adicionar modulos de dominio.

---

## 1. Arquitetura Geral

```
┌─────────────────────────────────────────────┐
│               Browser / Mobile              │
└──────────┬──────────────────────────────────┘
           │
   Back-office
  (NextAuth JWT)
           │
┌──────────▼──────────────────────────────────┐
│              Next.js 15 (web/)              │
│  App Router · Server Components · Actions  │
│  NextAuth v5 · shadcn/ui · Tailwind v4     │
└──────────────────────┬──────────────────────┘
                       │ HTTP (REST)
                       │ Bearer JWT (back-office)
                       │ sem auth (rotas públicas)
┌──────────────────────▼──────────────────────┐
│              FastAPI (api/)                 │
│  SQLAlchemy 2.x · Pydantic v2 · asyncpg   │
└──────────┬──────────────────────────────────┘
           │
    ┌──────▼──────┐
    │ PostgreSQL  │
    │    16+      │
    └─────────────┘
```

### Princípios arquiteturais

1. **Server is source of truth.** Frontend nunca calcula status, totais ou autorização.
2. **Separação dura de camadas:** `routes` → `services` → `repositories` → `models`. Zero SQL em routes, zero HTTP em services.
3. **Rotas públicas são explícitas.** Tudo que é sem auth é por design, não por acidente.

---

## 2. Autenticação e Autorização

### Fluxo — Usuários internos (NextAuth)

```
POST /api/auth/[...nextauth]
  ↓
NextAuth CredentialsProvider
  ↓ valida email+senha
FastAPI POST /auth/token  →  JWT (15min) + refresh (7d)
  ↓
Session armazenada via JWT cookie (HttpOnly, Secure, SameSite=Lax)
  ↓
Server Components leem sessão via auth()
API calls incluem Bearer token
```

### Roles e permissões

| Role | Pode fazer |
|---|---|
| `admin` | Tudo: CRUD completo, config de sistema |
| `operador` | CRUD de entidades de domínio, relatórios; **não** pode alterar config de sistema |

Implementação: `Depends(require_admin)`, `Depends(require_operador)` em `api/app/api/deps.py`. Role vem do JWT, validado em cada dep.

---

## 3. Modelo de Dados

### Tabela base: usuario

```sql
CREATE EXTENSION IF NOT EXISTS "citext";

CREATE TYPE usuario_role AS ENUM ('admin', 'operador');

CREATE TABLE usuario (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome        TEXT NOT NULL,
    email       CITEXT NOT NULL UNIQUE,
    senha_hash  TEXT NOT NULL,
    role        usuario_role NOT NULL DEFAULT 'operador',
    ativo       BOOLEAN NOT NULL DEFAULT true,
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultimo_login TIMESTAMPTZ
);
```

Tabelas de domínio são adicionadas em sub-projetos seguintes, seguindo o template de CRUD estabelecido no Sub-projeto 2.
