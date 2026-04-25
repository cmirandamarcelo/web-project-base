<!-- TEMPLATE INSTRUCTIONS — removed by init.sh -->
# Web Project Base

Template fullstack opinado: **Next.js 15 + FastAPI + PostgreSQL**.

## O que vem incluso

- Auth completo (NextAuth v5 + JWT + bcrypt) com login, refresh, logout
- CRUD de usuarios internos (admin/operador) — backend + frontend
- Rate limiting, security headers, logging estruturado (structlog)
- ~84 testes passando (unit + integration + API)
- Pyright strict, ruff, eslint — tudo configurado
- CLAUDE.md + docs tecnicos para dev assistido por AI
- shadcn/ui + Tailwind v4 + react-hook-form + zod

## Como usar

1. Clique **"Use this template"** no GitHub (ou clone manualmente)
2. Rode `./init.sh` e informe o nome do projeto
3. Siga o setup abaixo

---

<!-- END TEMPLATE INSTRUCTIONS -->

# My App

[Descreva o projeto aqui]

## Setup

```bash
make setup
cp .env.example .env
# Copie .env para api/.env e web/.env.local
make db-up
make db-reset
```

## Dev

```bash
make dev-api   # FastAPI na porta 8000
make dev-web   # Next.js na porta 3000
```

**Admin padrao (dev):** `admin@myapp.local` / `admin-dev-12chars`

## Docs

- `CLAUDE.md` — regras de codigo e arquitetura
- `docs/PRD.md` — produto e escopo
- `docs/coding-style.md` — convencoes de codigo
- `docs/security-rules.md` — regras de seguranca
- `docs/architecture/` — specs e planos de implementacao
