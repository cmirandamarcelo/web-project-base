# My App — Guia para Claude

**My App** é um sistema web fullstack genérico.

> **Princípio central:** *Server is source of truth*. Frontend nunca calcula status, autorização ou totais. Toda lógica de negócio vive no backend.

**Para se orientar rápido:** `web/src/app/layout.tsx`, `api/app/main.py`, `api/app/models/`, `api/app/api/routes/`.

**Documentos de referência:**
- `docs/PRD.md` — produto e escopo
- `docs/architecture/specs/design.md` — design técnico, modelo de dados
- `docs/architecture/plans/` — planos de implementação por sub-projeto

---

## 1. Tech Stack (versões em uso)

| Camada | Stack |
|---|---|
| Frontend | Next.js 15 (App Router) + React 19 + TypeScript 5 strict + Tailwind v4 + shadcn/ui |
| Auth Frontend | NextAuth v5 (Auth.js, JWT session) |
| Backend | Python 3.12+ (uv resolve 3.14) + FastAPI 0.115 + SQLAlchemy 2.x async + Pydantic v2 |
| DB | PostgreSQL 16 (asyncpg, Alembic, citext, pg_trgm) |
| Pkg managers | pnpm (web), uv (api) |
| Lint/Type | ruff + pyright strict (api), eslint + tsc strict (web) |
| Tests | pytest + pytest-asyncio (api), vitest + Playwright (web) |
| Domínio | Mercado Pago, Resend, WeasyPrint, openpyxl, qrcode[pil], APScheduler |

**Proibido no frontend:** `any` (use `unknown`), `fetch` cru em componentes (use api-client), `localStorage` para auth state, jQuery/axios/moment/lodash.

**Proibido no backend:** SQLAlchemy 1.x style, Pydantic v1 syntax, `psycopg2` em rotas async, `requests` em código async (use `httpx`), `print()` para logs, raw SQL com f-string, `pandas` para planilhas (use `openpyxl`).

---

## 2. Comandos essenciais

```bash
# Setup inicial
make setup                    # deps frontend + backend
cp .env.example .env          # depois copiar para api/.env e web/.env.local

# Dev
make db-up                    # sobe Postgres (porta 5433)
make dev-api                  # FastAPI com reload na porta 8000
make dev-web                  # Next.js dev na porta 3000
make db-reset                 # drop + recreate + migrate + seed

# Migrations
cd api && uv run alembic revision --autogenerate -m "msg"
cd api && uv run alembic upgrade head

# Tests
make test                     # full suite (frontend + backend)
cd api && uv run pytest tests/path::test_name  # um teste

# CI local
make ci                       # lint + typecheck + test (tudo)

# Adicionar componente shadcn
cd web && pnpm dlx shadcn@latest add <nome>
```

---

## 3. Arquitetura — separação de camadas (regra dura)

**Backend:**
- **`routes/`** valida via Pydantic, chama `services/`, retorna schema. Zero SQL, zero lógica de negócio.
- **`services/`** lógica de negócio. DI explícita. Retorna entidades/DTOs, nunca response models HTTP.
- **`repositories/`** queries complexas reutilizadas. CRUD trivial pode ir direto em service.
- **`models/`** SQLAlchemy puros. Zero lógica de negócio.
- **`schemas/`** Pydantic puros. Separe `Create`/`Update`/`Out` — nunca reuse.

**Frontend:**
- **Server Components default.** `"use client"` só com motivo (estado, eventos) — comente o porquê.
- **Mutations via Server Actions** ou route handler — ambos chamam o backend FastAPI; nunca query direto ao DB.
- **Loading/error** via `loading.tsx`/`error.tsx`, não estado manual.
- **Components shadcn em `web/src/components/ui/`** (kebab-case via CLI). Compostos em `components/<dominio>/`.

**Request lifecycle típico:**
1. Server Component chama `api-client.ts`
2. `api-client` adiciona Bearer token (NextAuth `auth()`)
3. FastAPI route valida com Pydantic, resolve deps (`get_current_user`, `get_db`)
4. Route → service → repository → SQLAlchemy async session
5. Response passa por `XOut.model_validate(x)` antes de sair

---

## 4. Invariantes que NÃO se quebra sem permissão explícita

1. **Server is source of truth.** Frontend nunca calcula autorização, preço, ou estado canônico.
2. **Schemas são contratos.** Toda entrada e saída de API passa por Pydantic. Nunca `dict` cru.
3. **Migrations são imutáveis.** Mergeada = imutável. Mudanças vão em migration nova.
4. **Nunca confie em dados do cliente.** `user_id`, `role` vêm do token validado server-side, nunca do body.
5. **Async all the way.** Rota async → tudo downstream async. Sem bloquear event loop.
6. **Transações explícitas** (`async with db.begin():`) em service para operações multi-step.
7. **Conservative degradation.** Serviço externo falhou? Operação principal degrada graciosamente, log + fallback, nunca cascata em 500.
8. **Timezone-aware:** `datetime.now(UTC)`. Armazenar em UTC, converter na apresentação.
9. **Public IDs são UUIDs**, nunca serial. Sem enumerable attack.
10. **Type-safe end to end:** TS strict + Pyright strict + Pydantic v2.

---

## 5. Pre-commit checklist

CI enforce 1–4. Restante revise na PR.

1. **Tests passam** (`make test`).
2. **Lint limpo** (`make lint`).
3. **Type-check limpo** (`make typecheck`).
4. **Security scan** (`pnpm audit --prod`, `bandit -r app/`).
5. **Migration revisada à mão** se houve mudança de modelo. Testada com `upgrade` + `downgrade`.
6. **Nova rota FastAPI** tem: schema request/response, dep de auth, teste happy + unauth + invalid.
7. **Novo client component** tem `"use client"` + comentário do porquê.
8. **Env vars novas** em `.env.example`, `lib/env.ts` ou `core/config.py`, e `docs/deployment.md` se exigida em prod.
9. **CLAUDE.md / docs/** atualizados se a mudança afeta workflow ou arquitetura.

---

## 6. Feature Development Rules

- **Uma feature por vez.** Complete, teste, commit, próxima.
- **Phased execution:** nunca refactor multi-arquivo numa única resposta. Máx ~5 arquivos por fase, verifique, peça aprovação.
- **Research before implementing:** features não-triviais → plano antes de código. Cheque docs do Next/FastAPI/SQLAlchemy primeiro (libs mudam rápido, training data desatualizado).
- **Assuma que a lib funciona.** Se quebra, problema é nossa config/uso. Leia o erro, leia a doc, então tente.
- **Verify before "done":** lint + typecheck + test + smoke manual antes de declarar completo.
- **Contratos end-to-end:** mudou schema no backend? Atualize cliente tipado do frontend no mesmo commit.
- **Refatore em vez de duplicar** quando há 2+ call sites com mesma lógica.

---

## 7. O que NÃO mudar (regras de compatibilidade)

- Não remova/renomeie campos de schema Pydantic público sem deprecar primeiro (quebra cliente).
- Não mude shape do JWT/session sem plano de migration (invalida sessões ativas).
- Não edite migrations já mergeadas — sempre nova migration.
- Não troque `TIMESTAMPTZ` por `TIMESTAMP` em coluna existente (quebra timezones silenciosamente).
- Não adicione `allow_origins=["*"]` em CORS "só pra testar".
- Não exponha IDs sequenciais em URLs públicas (use UUIDs).
- Não auto-commite `.env` ou secrets. Se acontecer, rotacione.
- Não use `any` em TypeScript "só pra destravar".
- Não pule `response_model` em rota FastAPI "porque é rápido".
- Não use Server Actions para operações que o backend FastAPI já expõe.

---

## 8. Onde encontrar mais (carregamento sob demanda)

Carregue estes arquivos quando o contexto pedir — eles existem para manter este CLAUDE.md enxuto:

| Arquivo | Quando carregar |
|---|---|
| `docs/coding-style.md` | Criando arquivos novos, dúvidas de padrão (TS, FastAPI, SQLAlchemy, Pydantic, testes) |
| `docs/security-rules.md` | Implementando auth, validação, integrações externas, revisão de segurança |
| `docs/caveats.md` | Debugando ambiente, deps, comportamentos inesperados (Python 3.14, bcrypt, pytest, Next 15, etc.) |
| `docs/deployment.md` | Configurando env vars, deploy, lista completa de variáveis de ambiente |
| `docs/architecture/specs/design.md` | Design de qualquer modulo de dominio — modelo de dados e rotas |
| `docs/PRD.md` | Dúvidas sobre escopo, requisitos, fluxo de negócio |
| `docs/dev-workflow.md` | Iniciando feature nova, planejando sub-projeto, escolhendo skills para cada fase |
| `docs/architecture/plans/` | Planos de implementação por sub-projeto |

**Quando você (Claude) está prestes a tomar uma decisão que envolve um desses temas e não tem o arquivo no contexto: leia o arquivo antes de responder.** Não invente padrões que já estão documentados.
