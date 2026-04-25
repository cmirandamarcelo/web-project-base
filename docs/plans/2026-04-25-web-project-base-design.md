# Web Project Base — Design Document

**Data:** 2026-04-25
**Autor:** Marcelo Miranda + Claude
**Status:** Aprovado

---

## 1. Objetivo

Transformar o monorepo kern-crm (no estágio fundacao + cadastro de usuarios) em um template reutilizavel GitHub Template Repository. Todo novo projeto fullstack (Next.js 15 + FastAPI + PostgreSQL) nasce a partir deste template com auth, CRUD de usuarios internos e toda a infraestrutura funcionando.

---

## 2. Decisoes

| # | Questao | Decisao |
|---|---------|---------|
| D1 | Como distribuir o template? | **GitHub Template Repository** — "Use this template" no GitHub + `init.sh` para rename de placeholders |
| D2 | O que fazer com o CRUD de usuarios? | **Manter como esta** — todo projeto nasce com gestao de usuarios internos funcionando |
| D3 | Nomes e placeholders? | **Placeholders genericos** (`{{PROJECT_SLUG}}`, `{{PROJECT_TITLE}}`, `{{DB_NAME}}`, `{{DB_USER}}`) + `init.sh` que faz o replace |
| D4 | CLAUDE.md e docs? | **CLAUDE.md generico incluido** + estrutura de docs com conteudo generico mantido e esqueletos para docs de dominio |
| D5 | Escopo do template? | **Template unico opinado** — sempre Next.js + FastAPI + PostgreSQL |
| D6 | Onde mora? | **Repo `web-project-base`** (este repo) |
| D7 | Como extrair do kern-crm? | **Copy & Clean** — copiar arquivos, remover dominio Kern, generalizar nomes |

---

## 3. Estrutura do Template

```
web-project-base/
├── api/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py              # get_db, get_current_user, require_admin
│   │   │   └── routes/
│   │   │       ├── auth.py           # login, refresh
│   │   │       ├── health.py         # health check
│   │   │       └── usuarios.py       # CRUD usuarios internos
│   │   ├── core/
│   │   │   ├── config.py            # Settings (pydantic-settings)
│   │   │   ├── logging.py           # structlog config
│   │   │   ├── middleware.py         # security headers
│   │   │   ├── rate_limit.py         # slowapi
│   │   │   └── security.py          # JWT, password hashing
│   │   ├── db/
│   │   │   ├── base.py              # Base, TimestampMixin, gen_uuid
│   │   │   └── session.py           # async engine + sessionmaker
│   │   ├── models/
│   │   │   └── usuario.py           # Usuario (admin/operador)
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   └── usuario.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   └── usuario_service.py
│   │   └── main.py
│   ├── alembic/                      # migration unica (citext + usuario)
│   ├── scripts/
│   │   └── seed.py                   # seed admin user
│   ├── tests/                        # ~84 testes (auth + usuarios)
│   ├── alembic.ini
│   ├── pyproject.toml
│   └── Dockerfile
├── web/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   ├── (auth)/login/
│   │   │   ├── (backoffice)/
│   │   │   │   ├── layout.tsx        # nav, sidebar
│   │   │   │   └── backoffice/
│   │   │   │       ├── page.tsx      # dashboard placeholder
│   │   │   │       ├── usuarios/     # CRUD completo
│   │   │   │       └── configuracoes/senha/
│   │   │   └── api/auth/[...nextauth]/
│   │   ├── components/
│   │   │   ├── ui/                   # shadcn components
│   │   │   └── backoffice/usuarios/
│   │   └── lib/
│   │       ├── api-client.ts
│   │       ├── auth.ts
│   │       ├── env.ts
│   │       ├── utils.ts
│   │       ├── schemas/usuario.ts
│   │       └── api/usuarios.ts
│   ├── middleware.ts
│   ├── package.json
│   ├── next.config.ts
│   ├── tsconfig.json
│   └── components.json
├── docs/
│   ├── coding-style.md              # padroes de CRUD, apiFetch, shadcn, etc. (adaptado)
│   ├── security-rules.md            # 36 regras de seguranca (como esta)
│   ├── caveats.md                   # pegadinhas de ambiente (sem secao Dominio)
│   ├── deployment.md                # env vars + checklist (sem vars Kern)
│   ├── guia-claude.md               # template CLAUDE.md de referencia (como esta)
│   ├── PRD.md                       # esqueleto vazio para o projeto novo
│   └── architecture/                # renomeado de superpowers/
│       ├── specs/
│       │   └── design.md            # arquitetura + auth + schema usuario (sem dominio Kern)
│       └── plans/
│           ├── sub1-fundacao.md              # como a fundacao foi construida
│           ├── sub1-fundacao-STATUS.md       # learnings e decisoes
│           ├── sub2-cadastro-usuarios.md     # template canonico de CRUD
│           └── sub2-cadastro-usuarios-STATUS.md  # padroes e caveats
├── .env.example
├── .gitignore
├── CLAUDE.md                         # generico com placeholders
├── README.md                         # duas camadas (template + projeto)
├── Makefile
├── docker-compose.yml
├── pnpm-workspace.yaml
└── init.sh                           # script de rename de placeholders
```

---

## 4. O que SAI do kern-crm

- `docs/PRD-kern-crm.md` — substituido por esqueleto `docs/PRD.md`
- `docs/kern-producoes.md` — especifico da empresa
- `docs/KERN PRODUCOES - IDEIA - SISTEMA 2026.pdf` — especifico da empresa
- `docs/integrations.md` — 100% especifico (Mercado Pago, Resend, WeasyPrint, etc.)
- `.superpowers/` — estado de brainstorm sessions
- `.playwright-mcp/` — config local

---

## 5. Adaptacoes nos docs que FICAM

### `docs/coding-style.md`
- Remover referencias a "Sub-projeto 2", "Kern", links para `../superpowers/plans/`
- Atualizar links para `../architecture/plans/`
- Conteudo tecnico permanece intacto

### `docs/caveats.md`
- Remover secao "Dominio (sub-projetos futuros)" (Mercado Pago, WeasyPrint, APScheduler, etc.)
- Manter secoes: Ambiente Python/SQLAlchemy, Testes, PostgreSQL, Frontend/Next.js

### `docs/deployment.md`
- Remover env vars de dominio (MERCADOPAGO_*, RESEND_*, SCHEDULER_*)
- Manter estrutura generica (DATABASE_URL, JWT_*, CORS_*, NEXTAUTH_*)
- Usar placeholders nos valores de exemplo

### `docs/architecture/specs/design.md` (ex `kern-crm-design.md`)
- Manter: secao 1 (arquitetura geral) sem mencoes a WeasyPrint/MP/portal
- Manter: secao 2 (auth) apenas fluxo 1 (admin/operador), remover fluxo 2 (responsavel por codigo)
- Manter: schema SQL apenas de `usuario`
- Remover: secoes 3-14 (modelo completo, rotas de dominio, importacao, webhook, PDF, etc.)

### `docs/architecture/plans/*`
- Remover referencias a "Kern Producoes", "fotografia escolar"
- Manter todo o conteudo tecnico (tasks, decisoes, caveats, status)
- Atualizar links internos para nova estrutura de pastas

### `CLAUDE.md`
- Substituir "Kern CRM" por `{{PROJECT_TITLE}}`
- Substituir descricao por placeholder generico
- Atualizar tabela "Onde encontrar mais" com novos paths
- Remover `docs/integrations.md` da tabela
- Conteudo tecnico (stack, comandos, invariantes, regras) permanece intacto

---

## 6. `init.sh` — Script de Setup

### Placeholders

| Placeholder | Derivado de | Exemplo |
|---|---|---|
| `{{PROJECT_SLUG}}` | input do usuario (kebab-case) | `meu-crm` |
| `{{PROJECT_TITLE}}` | title case do slug | `Meu CRM` |
| `{{DB_NAME}}` | snake_case do slug | `meu_crm` |
| `{{DB_USER}}` | snake_case do slug | `meu_crm` |

### Arquivos com placeholders

- `docker-compose.yml`
- `api/pyproject.toml`
- `api/alembic.ini`
- `api/app/core/config.py`
- `api/app/main.py`
- `api/scripts/seed.py`
- `web/package.json`
- `.env.example`
- `CLAUDE.md`
- `README.md`
- `Makefile` (se houver referencia)

### Acoes do script

1. Pergunta nome do projeto
2. Deriva slug, db_name, db_user, title
3. `sed -i` em todos os arquivos listados
4. Remove camada 1 do README (instrucoes do template)
5. Remove `init.sh`
6. `rm -rf .git && git init && git add -A && git commit -m "Initial commit from web-project-base"`

---

## 7. README — Duas Camadas

### Camada 1 (removida pelo init.sh)

Instrucoes de uso do template: como clonar, rodar `init.sh`, o que vem incluso.

### Camada 2 (fica apos init.sh)

README do projeto gerado: nome, descricao placeholder, comandos de setup, ponteiros para CLAUDE.md e docs.

---

## 8. Migrations e Seed

- **Migration unica:** extensao citext + tabela usuario
- **Seed:** admin padrao com email `admin@{{PROJECT_SLUG}}.com`, senha de dev, role admin
- **Testes:** ~84 testes copiados e adaptados (sem referencias "kern")
