# Deployment & Env Vars

Carregue quando estiver configurando ambiente, deploy, ou adicionando env vars.

## Status

- **Frontend:** Vercel (candidato, não decidido).
- **Backend FastAPI:** Railway / Render / Fly.io (a decidir).
- **PostgreSQL:** gerenciado (Supabase, Neon, ou Railway Postgres).

## Estrutura completa de env vars

```bash
# === Shared ===
NODE_ENV=development
ENVIRONMENT=development  # development | staging | production

# === Frontend (web/.env.local) ===
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_URL=http://localhost:3000
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=<openssl rand -base64 32>

# === Backend (api/.env) ===
DATABASE_URL=postgresql+asyncpg://myapp:myapp@localhost:5433/myapp
JWT_SECRET=<mesmo NEXTAUTH_SECRET>
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=15
JWT_REFRESH_EXPIRE_DAYS=7
CORS_ORIGINS=http://localhost:3000

# === Sentry (opcional) ===
SENTRY_DSN=
```

## Toda env var nova é adicionada simultaneamente em

- `.env.example` (commitado)
- `web/src/lib/env.ts` (zod schema) **OU** `api/app/core/config.py` (pydantic-settings)
- `docker-compose.yml` se passa por variável de ambiente do container
- `docs/deployment.md` (este arquivo) se exigida em prod

## Pre-deploy checklist

1. Migrations aplicadas (`alembic upgrade head`)
2. Seed básico se for ambiente novo (`make seed` cria admin padrão em dev — em prod usar processo manual seguro)
3. CORS_ORIGINS aponta para domínio real de produção
4. `NEXTAUTH_SECRET` rotado e diferente de dev
5. Sentry DSN configurado (se em uso)
6. HTTPS obrigatório (HSTS, Secure cookies)
7. Rate limiting verificado em rotas públicas (`/auth/login`)
