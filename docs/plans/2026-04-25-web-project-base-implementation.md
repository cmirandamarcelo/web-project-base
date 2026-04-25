# Web Project Base — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Copy the kern-crm monorepo (foundation + user CRUD) into web-project-base, clean all domain-specific references, replace with generic defaults (`myapp`), create `init.sh` for project renaming, and verify the template is fully functional.

**Architecture:** Copy & Clean approach. Bulk copy source files, then systematically adapt each layer. The template uses `myapp` / `My App` as valid default names so the project runs as-is. `init.sh` replaces these with the user's chosen project name.

**Tech Stack:** Next.js 15, React 19, TypeScript 5, Tailwind v4, shadcn/ui, NextAuth v5, Python 3.12+, FastAPI 0.115, SQLAlchemy 2.x async, Pydantic v2, PostgreSQL 16, Docker Compose, pnpm, uv, pytest.

**Source:** `../kern-producoes/kern-crm/`
**Destination:** `.` (this repo, `web-project-base`)

**Design doc:** `docs/plans/2026-04-25-web-project-base-design.md`

---

## File Map — what gets copied and what changes

### Copied as-is (no modifications needed)
```
api/app/__init__.py
api/app/core/__init__.py
api/app/core/logging.py
api/app/core/middleware.py
api/app/core/rate_limit.py
api/app/core/security.py
api/app/core/config.py            # no "kern" references
api/app/db/__init__.py
api/app/db/base.py
api/app/db/session.py
api/app/models/__init__.py
api/app/models/usuario.py
api/app/schemas/__init__.py
api/app/schemas/auth.py
api/app/schemas/usuario.py
api/app/services/__init__.py
api/app/services/auth_service.py
api/app/services/usuario_service.py
api/app/api/__init__.py
api/app/api/deps.py
api/app/api/routes/__init__.py
api/app/api/routes/auth.py
api/app/api/routes/health.py
api/app/api/routes/usuarios.py
api/alembic/env.py
api/alembic/script.py.mako
api/alembic/versions/0001_create_usuario.py
api/alembic.ini
api/Dockerfile
api/tests/                         # all test files (one file needs edit)
web/src/lib/api-client.ts
web/src/lib/auth.ts
web/src/lib/env.ts
web/src/lib/utils.ts
web/src/lib/schemas/usuario.ts
web/src/lib/api/usuarios.ts
web/src/components/ui/             # all shadcn components
web/src/components/backoffice/     # all usuario components
web/src/app/page.tsx
web/src/app/globals.css
web/src/app/(auth)/login/page.tsx
web/src/app/(backoffice)/backoffice/usuarios/   # all pages + actions
web/src/app/(backoffice)/backoffice/configuracoes/  # senha pages + actions
web/src/app/api/auth/[...nextauth]/route.ts
web/src/types/next-auth.d.ts
web/middleware.ts
web/next.config.ts
web/tsconfig.json
web/components.json
web/postcss.config.mjs
web/eslint.config.mjs
web/.env.example
pnpm-workspace.yaml
```

### Copied with modifications (kern → myapp)
```
docker-compose.yml                 # kern → myapp (user, db, volume)
.env.example                       # kern:kern → myapp:myapp, kern_crm → myapp
Makefile                           # kern → myapp in db-reset command
api/pyproject.toml                 # name: kern-crm-api → myapp-api
api/app/main.py                    # title "Kern CRM API" → "My App API"
api/scripts/seed.py                # admin@kern.com.br → admin@myapp.local
api/tests/unit/test_usuario_schemas.py  # kern email references in test data
web/package.json                   # name: kern-crm-web → myapp-web
web/src/app/layout.tsx             # title/description
web/src/app/(backoffice)/layout.tsx # "Kern CRM" in nav
web/src/app/(backoffice)/backoffice/page.tsx  # welcome message
```

### New files (created from scratch)
```
.gitignore                         # same content, no kern refs
CLAUDE.md                          # adapted from kern-crm, generic
README.md                          # two-layer (template instructions + project)
init.sh                            # rename script
docs/PRD.md                        # skeleton
docs/coding-style.md               # adapted from kern-crm
docs/security-rules.md             # copied as-is
docs/caveats.md                    # adapted (no domain section)
docs/deployment.md                 # adapted (no domain env vars)
docs/guia-claude.md                # copied as-is
docs/architecture/specs/design.md  # adapted (only arch + auth + usuario)
docs/architecture/plans/sub1-fundacao.md          # adapted
docs/architecture/plans/sub1-fundacao-STATUS.md   # adapted
docs/architecture/plans/sub2-cadastro-usuarios.md          # adapted
docs/architecture/plans/sub2-cadastro-usuarios-STATUS.md   # adapted
```

### NOT copied (kern-specific or generated)
```
.git/
.superpowers/
.playwright-mcp/
.DS_Store (any)
node_modules/
.next/
.venv/
__pycache__/
.pytest_cache/
.ruff_cache/
pnpm-lock.yaml                    # regenerated via pnpm install
uv.lock                           # regenerated via uv sync
web/tsconfig.tsbuildinfo
docs/PRD-kern-crm.md
docs/kern-producoes.md
docs/integrations.md
docs/KERN PRODUCOES - IDEIA - SISTEMA 2026.pdf
```

---

## Task 1: Bulk copy source files

**Files:** All source files from kern-crm to web-project-base (excluding generated/domain files)

- [ ] **Step 1: Clean the destination repo**

Keep only `docs/plans/` (our design docs). Remove everything else.

```bash
cd /Users/marcelomiranda/Dev/projects/web-project-base
# Keep docs/plans, remove the rest
find . -maxdepth 1 -not -name '.' -not -name '.git' -not -name 'docs' | xargs rm -rf
# docs/plans already has our design docs, nothing else to clean
```

- [ ] **Step 2: Copy API backend**

```bash
SRC=../kern-producoes/kern-crm
DEST=.

# API source code
mkdir -p api
cp -R $SRC/api/app api/
cp -R $SRC/api/alembic api/
cp -R $SRC/api/scripts api/
cp -R $SRC/api/tests api/
cp $SRC/api/pyproject.toml api/
cp $SRC/api/alembic.ini api/
cp $SRC/api/Dockerfile api/

# Clean generated files
find api/ -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
find api/ -name '.pytest_cache' -type d -exec rm -rf {} + 2>/dev/null || true
find api/ -name '.ruff_cache' -type d -exec rm -rf {} + 2>/dev/null || true
rm -rf api/.venv api/.DS_Store
```

- [ ] **Step 3: Copy web frontend**

```bash
SRC=../kern-producoes/kern-crm

cp -R $SRC/web/src web/src/
cp $SRC/web/package.json web/
cp $SRC/web/next.config.ts web/
cp $SRC/web/tsconfig.json web/
cp $SRC/web/components.json web/
cp $SRC/web/postcss.config.mjs web/
cp $SRC/web/eslint.config.mjs web/
cp $SRC/web/middleware.ts web/
cp $SRC/web/.env.example web/

# Clean generated files
rm -rf web/.next web/node_modules web/.DS_Store web/tsconfig.tsbuildinfo
```

- [ ] **Step 4: Copy infrastructure files**

```bash
SRC=../kern-producoes/kern-crm

cp $SRC/docker-compose.yml .
cp $SRC/Makefile .
cp $SRC/.env.example .
cp $SRC/.gitignore .
cp $SRC/pnpm-workspace.yaml .
```

- [ ] **Step 5: Verify file structure**

```bash
find . -maxdepth 1 -not -name '.' -not -name '.git' | sort
# Expected:
# ./.env.example
# ./.gitignore
# ./Makefile
# ./api
# ./docker-compose.yml
# ./docs
# ./pnpm-workspace.yaml
# ./web

find api/app -name "*.py" | wc -l
# Expected: ~25 files

find web/src -name "*.ts" -o -name "*.tsx" | wc -l
# Expected: ~38 files
```

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "chore: bulk copy source files from kern-crm

Copy & Clean approach — raw files from kern-crm monorepo.
Next steps: replace domain references with generic defaults."
```

---

## Task 2: Adapt infrastructure files (kern → myapp)

**Files:**
- Modify: `docker-compose.yml`
- Modify: `.env.example`
- Modify: `Makefile`
- Modify: `.gitignore`

- [ ] **Step 1: Edit `docker-compose.yml`**

Replace the entire content with:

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

- [ ] **Step 2: Edit `.env.example`**

Replace the entire content with:

```bash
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

- [ ] **Step 3: Edit `Makefile`**

Replace the `db-reset` target (the only one with kern references):

Change:
```makefile
db-reset:
	docker compose down -v
	docker compose up -d db
	@until docker compose exec -T db pg_isready -U kern -d kern_crm > /dev/null 2>&1; do sleep 1; done
	docker compose exec -T db psql -U kern -d kern_crm -c "CREATE EXTENSION IF NOT EXISTS citext;"
	cd api && uv run alembic upgrade head
	cd api && uv run python -m scripts.seed
```

To:
```makefile
db-reset:
	docker compose down -v
	docker compose up -d db
	@until docker compose exec -T db pg_isready -U myapp -d myapp > /dev/null 2>&1; do sleep 1; done
	docker compose exec -T db psql -U myapp -d myapp -c "CREATE EXTENSION IF NOT EXISTS citext;"
	cd api && uv run alembic upgrade head
	cd api && uv run python -m scripts.seed
```

- [ ] **Step 4: Verify no kern references remain in infrastructure files**

```bash
grep -i "kern" docker-compose.yml .env.example Makefile .gitignore
# Expected: no output (zero matches)
```

- [ ] **Step 5: Commit**

```bash
git add docker-compose.yml .env.example Makefile .gitignore
git commit -m "chore: replace kern references in infrastructure files

docker-compose: myapp user/db/volume
.env.example: myapp DATABASE_URL
Makefile: myapp in db-reset"
```

---

## Task 3: Adapt API backend files

**Files:**
- Modify: `api/pyproject.toml`
- Modify: `api/app/main.py`
- Modify: `api/scripts/seed.py`
- Modify: `api/tests/unit/test_usuario_schemas.py`

- [ ] **Step 1: Edit `api/pyproject.toml`**

Change line 2:
```toml
name = "myapp-api"
```
(was `kern-crm-api`)

Change line 4:
```toml
description = "My App backend"
```
(was `Kern CRM backend`)

- [ ] **Step 2: Edit `api/app/main.py`**

Change line 25:
```python
    app = FastAPI(title="My App API", version="0.1.0", lifespan=lifespan)
```
(was `Kern CRM API`)

- [ ] **Step 3: Edit `api/scripts/seed.py`**

Replace lines 16-17:
```python
ADMIN_EMAIL = "admin@myapp.local"
ADMIN_PASSWORD = "admin-dev-12chars"
```
(was `admin@kern.com.br` / `kern-admin-2026`)

Replace line 29:
```python
            nome="Admin",
```
(was `Admin Kern`)

Replace line 36:
```python
        print(f"ok — criado {ADMIN_EMAIL} / senha={ADMIN_PASSWORD}")
```
(unchanged, just verify it doesn't reference kern)

- [ ] **Step 4: Edit `api/tests/unit/test_usuario_schemas.py`**

In `test_usuario_create_normaliza_email` (lines 14-21), change:
```python
def test_usuario_create_normaliza_email() -> None:
    u = UsuarioCreate(
        nome="Test Admin",
        email="  ADMIN@EXAMPLE.COM  ",
        senha="senha-de-teste-12",
        role=UsuarioRole.admin,
    )
    assert u.email == "admin@example.com"
```
(was `Admin Kern`, `ADMIN@KERN.COM.BR`, `admin@kern.com.br`)

- [ ] **Step 5: Verify no kern references remain in API files**

```bash
grep -ri "kern" api/ --include="*.py" --include="*.toml" --include="*.ini"
# Expected: no output (zero matches)
```

- [ ] **Step 6: Commit**

```bash
git add api/
git commit -m "chore: replace kern references in API backend

pyproject.toml: myapp-api
main.py: My App API
seed.py: admin@myapp.local
tests: example.com emails"
```

---

## Task 4: Adapt web frontend files

**Files:**
- Modify: `web/package.json`
- Modify: `web/src/app/layout.tsx`
- Modify: `web/src/app/(backoffice)/layout.tsx`
- Modify: `web/src/app/(backoffice)/backoffice/page.tsx`

- [ ] **Step 1: Edit `web/package.json`**

Change line 2:
```json
  "name": "myapp-web",
```
(was `kern-crm-web`)

- [ ] **Step 2: Edit `web/src/app/layout.tsx`**

Replace lines 8-11:
```tsx
export const metadata: Metadata = {
  title: "My App",
  description: "My App — sistema web",
};
```
(was `Kern CRM` / `Gestão operacional Kern Produções`)

- [ ] **Step 3: Edit `web/src/app/(backoffice)/layout.tsx`**

Change line 22 (the nav brand link text):
```tsx
            My App
```
(was `Kern CRM`)

- [ ] **Step 4: Edit `web/src/app/(backoffice)/backoffice/page.tsx`**

Replace the entire content:
```tsx
export default function BackofficeHome() {
  return (
    <section>
      <h1 className="text-2xl font-semibold">Dashboard</h1>
      <p className="mt-2 text-[var(--color-muted-foreground)]">
        Bem-vindo. Mais modulos serao adicionados em seguida.
      </p>
    </section>
  );
}
```
(was `Bem-vindo ao Kern CRM.`)

- [ ] **Step 5: Verify no kern references remain in web files**

```bash
grep -ri "kern" web/ --include="*.ts" --include="*.tsx" --include="*.json" --include="*.mjs"
# Expected: no output (zero matches)
```

- [ ] **Step 6: Commit**

```bash
git add web/
git commit -m "chore: replace kern references in web frontend

package.json: myapp-web
layout.tsx: My App title and nav brand
page.tsx: generic welcome message"
```

---

## Task 5: Adapt and reorganize docs

This is the largest task — docs need kern references removed, domain-specific content stripped, and the folder structure reorganized (`superpowers/` → `architecture/`).

**Files:**
- Create: `docs/PRD.md` (skeleton)
- Modify: `docs/coding-style.md`
- Copy as-is: `docs/security-rules.md`
- Modify: `docs/caveats.md`
- Modify: `docs/deployment.md`
- Copy as-is: `docs/guia-claude.md`
- Create: `docs/architecture/specs/design.md` (adapted from kern design spec)
- Modify: `docs/architecture/plans/sub1-fundacao.md`
- Modify: `docs/architecture/plans/sub1-fundacao-STATUS.md`
- Modify: `docs/architecture/plans/sub2-cadastro-usuarios.md`
- Modify: `docs/architecture/plans/sub2-cadastro-usuarios-STATUS.md`
- Delete: `docs/PRD-kern-crm.md`, `docs/kern-producoes.md`, `docs/integrations.md`, `docs/KERN PRODUCOES*.pdf`

- [ ] **Step 1: Copy source docs**

```bash
SRC=../kern-producoes/kern-crm/docs

# Copy docs that stay (will be adapted in later steps)
cp $SRC/coding-style.md docs/
cp $SRC/security-rules.md docs/
cp $SRC/caveats.md docs/
cp $SRC/deployment.md docs/
cp $SRC/guia-claude.md docs/

# Copy architecture docs (renamed from superpowers)
mkdir -p docs/architecture/specs docs/architecture/plans
cp $SRC/superpowers/specs/2026-04-17-kern-crm-design.md docs/architecture/specs/design.md
cp $SRC/superpowers/plans/2026-04-17-sub1-fundacao.md docs/architecture/plans/
cp $SRC/superpowers/plans/2026-04-17-sub1-fundacao-STATUS.md docs/architecture/plans/
cp $SRC/superpowers/plans/2026-04-25-sub2-cadastro-usuarios.md docs/architecture/plans/
cp $SRC/superpowers/plans/2026-04-25-sub2-cadastro-usuarios-STATUS.md docs/architecture/plans/
```

- [ ] **Step 2: Create `docs/PRD.md` skeleton**

Write the file:

```markdown
# PRD — [Project Name]
**Versao:** 0.1
**Data:** [data]
**Autor:** [autor]
**Status:** Rascunho

---

## 1. Contexto e Problema

[Descreva o problema que o sistema resolve]

---

## 2. Objetivo do Produto

[Uma frase descrevendo o objetivo]

---

## 3. Usuarios

| Perfil | Descricao | Acesso |
|---|---|---|
| **Admin** | Acesso total | Back-office completo |
| **Operador** | Funcionarios internos | Back-office (sem configuracoes de sistema) |

---

## 4. Fora do Escopo (v1)

- [item]

---

## 5. Funcionalidades por Modulo

### 5.1 [Modulo]

- [funcionalidade]

---

## 6. Requisitos Nao-Funcionais

| Requisito | Detalhe |
|---|---|
| **Autenticacao** | JWT com refresh token; senhas com bcrypt |
| **Roles** | `admin`, `operador` |
| **Responsividade** | [detalhe] |

---

## 7. Metricas de Sucesso

| Metrica | Meta |
|---|---|
| [metrica] | [meta] |
```

- [ ] **Step 3: Adapt `docs/coding-style.md`**

Apply these targeted edits:

1. In "Template de CRUD" section (~line 25-27), replace:
   ```
   Todo novo crud (Escola, Produto, Kit, Cliente, etc.) segue este molde — referência canônica em [Sub-projeto 2](../superpowers/plans/2026-04-25-sub2-cadastro-usuarios-STATUS.md).
   ```
   With:
   ```
   Todo novo crud segue este molde — referência canônica em [Sub-projeto 2](../architecture/plans/2026-04-25-sub2-cadastro-usuarios-STATUS.md).
   ```

2. Remove the parenthetical `(Escola, Produto, Kit, Cliente, etc.)` — it's kern-specific.

3. In "Caveats do template" section (~line 64-70), keep all items as they're generic. No changes needed.

4. In section headers with examples referencing kern domain, replace with generic examples:
   - `(Escola, Produto, Kit, Cliente, Campanha, Aluno)` → remove or replace with `(e.g., new domain entities)`

- [ ] **Step 4: Adapt `docs/caveats.md`**

Remove the entire "Dominio (sub-projetos futuros)" section (lines 45-52 in the original), which contains:
- Webhook Mercado Pago em dev
- WeasyPrint em macOS
- APScheduler + FastAPI lifespan
- QR Code no PDF
- Importacao de planilha com copy-paste CSV
- Status de kit é imutavel para tras
- Codigo unico do aluno

Replace the section header "# Caveats — Pegadinhas reais que custaram horas" subtitle:
```
Pegadinhas específicas do ambiente, descobertas durante execução. Carregue este arquivo quando estiver debugando ambiente, dependências ou comportamentos inesperados.
```
(remove "Kern CRM" if present)

Keep all other sections intact (Ambiente Python/SQLAlchemy, Testes, PostgreSQL, Frontend/Next.js).

- [ ] **Step 5: Adapt `docs/deployment.md`**

1. Replace the DATABASE_URL example:
   ```
   DATABASE_URL=postgresql+asyncpg://myapp:myapp@localhost:5433/myapp
   ```

2. Remove domain-specific env var blocks:
   - `# === Mercado Pago (Sub-projeto 4) ===` and its 3 vars
   - `# === Resend (Sub-projeto 4) ===` and its 2 vars
   - `# === APScheduler (Sub-projeto 7) ===` and its 2 vars

3. Remove kern-specific references in pre-deploy checklist:
   - Item 5: remove "(não sandbox)" mercadopago reference
   - Item 6: remove webhook MP reference

4. Replace `noreply@kernproducoes.com.br` if present.

5. In "Status" section, keep as "a decidir" (it's already generic).

- [ ] **Step 6: Adapt `docs/architecture/specs/design.md`**

This requires significant trimming. Keep only:

**Section 1 (Arquitetura Geral):**
- Keep the ASCII diagram but remove `WeasyPrint · openpyxl` and `Mercado Pago / Resend` boxes
- Keep principles 1-3 (server is source of truth, separation of layers, public routes explicit)
- Remove principles 4-5 (webhook idempotent, status append-only — kern domain)

**Section 2 (Autenticacao e Autorizacao):**
- Keep Fluxo 1 (usuarios internos via NextAuth)
- Remove Fluxo 2 (responsavel por codigo)
- In roles table, keep only `admin` and `operador` rows
- Remove `responsavel` role

**Section 3 (Modelo de Dados):**
- Keep ONLY the `usuario` table schema SQL (lines ~347-359 from original)
- Remove all other tables (escola, aluno, cliente, produto, kit, campanha, etc.)
- Remove the entity relationship diagram

**Remove sections 4-14 entirely.**

Replace the header:
```markdown
# Technical Design Spec

> **PRD de referencia:** `docs/PRD.md`

**Goal:** Sistema web monorepo (Next.js 15 + FastAPI + PostgreSQL) com auth, CRUD de usuarios internos e infraestrutura para adicionar modulos de dominio.
```

- [ ] **Step 7: Adapt architecture plans (sed bulk replacement)**

Run targeted replacements on the 4 plan files:

```bash
cd docs/architecture/plans

# Replace kern-specific text in all plan files
for f in *.md; do
  # Fix links: superpowers → architecture
  sed -i '' 's|superpowers/plans/|architecture/plans/|g' "$f"
  sed -i '' 's|superpowers/specs/|architecture/specs/|g' "$f"
  # Fix doc references
  sed -i '' 's|docs/PRD-kern-crm.md|docs/PRD.md|g' "$f"
  sed -i '' 's|2026-04-17-kern-crm-design.md|design.md|g' "$f"
done
```

Then manually review each file and remove/replace obvious kern references:
- "Kern CRM" → "the project" or remove
- "Kern Produções" → remove
- "fotografia escolar" → remove
- "campanhas de kits fotográficos" → remove

Keep all technical content (tasks, caveats, decisions, status, metrics).

- [ ] **Step 8: Verify no kern references remain in docs**

```bash
grep -ri "kern" docs/ --include="*.md" | grep -v "plans/2026-04-25-web-project-base"
# Expected: no output (our design doc references kern as source, that's fine)
```

- [ ] **Step 9: Commit**

```bash
git add docs/
git commit -m "docs: adapt and reorganize documentation for template

- Rename superpowers/ → architecture/
- Remove kern domain content from design spec
- Remove domain section from caveats.md
- Remove domain env vars from deployment.md
- Create PRD.md skeleton
- Clean kern references from all plan files
- Keep all generic technical content intact"
```

---

## Task 6: Create CLAUDE.md

**Files:**
- Create: `CLAUDE.md`

- [ ] **Step 1: Write CLAUDE.md**

Read the current kern-crm CLAUDE.md (`../kern-producoes/kern-crm/CLAUDE.md`) and create an adapted version. The content is largely identical with these changes:

1. **Header (lines 1-7):** Replace with:
```markdown
# My App — Guia para Claude

**My App** e um sistema web [descreva o projeto aqui]. Usa Next.js 15 + FastAPI + PostgreSQL em monorepo.

> **Principio central:** *Server is source of truth*. Frontend nunca calcula status, autorizacao ou totais. Toda logica de negocio vive no backend.

**Para se orientar rapido:** `web/src/app/layout.tsx`, `api/app/main.py`, `api/app/models/`, `api/app/api/routes/`.

**Documentos de referencia:**
- `docs/PRD.md` — produto e escopo
- `docs/architecture/specs/design.md` — design tecnico, modelo de dados
- `docs/architecture/plans/` — planos de implementacao
```

2. **Section 1 (Tech Stack):** Keep identical (the stack is the same).

3. **Section 2 (Comandos):** Keep identical.

4. **Section 3 (Arquitetura):** Keep identical.

5. **Section 4 (Invariantes):** Keep identical.

6. **Section 5 (Pre-commit checklist):** Keep identical.

7. **Section 6 (Feature Development Rules):** Keep identical.

8. **Section 7 (O que NAO mudar):** Keep identical.

9. **Section 8 (Onde encontrar mais):** Update the table:

```markdown
| Arquivo | Quando carregar |
|---|---|
| `docs/coding-style.md` | Criando arquivos novos, duvidas de padrao (TS, FastAPI, SQLAlchemy, Pydantic, testes) |
| `docs/security-rules.md` | Implementando auth, validacao, integracoes externas, revisao de seguranca |
| `docs/caveats.md` | Debugando ambiente, deps, comportamentos inesperados (Python 3.14, bcrypt, pytest, Next 15, etc.) |
| `docs/deployment.md` | Configurando env vars, deploy, lista completa de variaveis de ambiente |
| `docs/architecture/specs/design.md` | Design de qualquer modulo de dominio — modelo de dados e rotas |
| `docs/PRD.md` | Duvidas sobre escopo, requisitos, fluxo de negocio |
```

(Removed `docs/integrations.md` row. Updated paths from `superpowers/` to `architecture/`. Removed kern-specific description from design.md row.)

- [ ] **Step 2: Verify no kern references**

```bash
grep -i "kern" CLAUDE.md
# Expected: no output
```

- [ ] **Step 3: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: create generic CLAUDE.md for template

Adapted from kern-crm CLAUDE.md with generic project name,
updated doc paths (architecture/ instead of superpowers/),
removed domain-specific references."
```

---

## Task 7: Create README with two layers

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README.md**

```markdown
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
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: create two-layer README

Layer 1: template instructions (removed by init.sh)
Layer 2: project README with setup instructions"
```

---

## Task 8: Create init.sh

**Files:**
- Create: `init.sh`

- [ ] **Step 1: Write init.sh**

```bash
#!/usr/bin/env bash
set -euo pipefail

# ─── Web Project Base — init script ───
# Renames all "myapp" / "My App" placeholders to your project name.
# Run once after cloning the template. Deletes itself when done.

echo "=== Web Project Base — Setup ==="
echo ""

# ── Get project name ──
read -rp "Nome do projeto (kebab-case, ex: meu-crm): " PROJECT_SLUG

# Validate: must be lowercase kebab-case
if [[ ! "$PROJECT_SLUG" =~ ^[a-z][a-z0-9-]*$ ]]; then
  echo "Erro: use apenas letras minusculas, numeros e hifens (ex: meu-crm)"
  exit 1
fi

# ── Derive variants ──
DB_NAME="${PROJECT_SLUG//-/_}"
DB_USER="${DB_NAME}"
# Title case: meu-crm → Meu Crm → Meu CRM (heuristic)
PROJECT_TITLE=$(echo "$PROJECT_SLUG" | sed 's/-/ /g' | awk '{for(i=1;i<=NF;i++) $i=toupper(substr($i,1,1)) tolower(substr($i,2))}1')

echo ""
echo "Slug:    $PROJECT_SLUG"
echo "Title:   $PROJECT_TITLE"
echo "DB name: $DB_NAME"
echo "DB user: $DB_USER"
echo ""
read -rp "Confirma? (s/n): " CONFIRM
if [[ "$CONFIRM" != "s" && "$CONFIRM" != "S" ]]; then
  echo "Cancelado."
  exit 0
fi

echo ""
echo "Aplicando..."

# ── Files to process ──
FILES=(
  "docker-compose.yml"
  ".env.example"
  "Makefile"
  "CLAUDE.md"
  "README.md"
  "api/pyproject.toml"
  "api/app/main.py"
  "api/scripts/seed.py"
  "web/package.json"
  "web/src/app/layout.tsx"
  "web/src/app/(backoffice)/layout.tsx"
  "web/src/app/(backoffice)/backoffice/page.tsx"
)

# ── macOS / Linux sed compatibility ──
sedi() {
  if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "$@"
  else
    sed -i "$@"
  fi
}

for f in "${FILES[@]}"; do
  if [[ -f "$f" ]]; then
    sedi "s/myapp-api/${PROJECT_SLUG}-api/g" "$f"
    sedi "s/myapp-web/${PROJECT_SLUG}-web/g" "$f"
    sedi "s/myapp_pg_data/${DB_NAME}_pg_data/g" "$f"
    sedi "s|myapp:myapp@|${DB_USER}:${DB_USER}@|g" "$f"
    sedi "s/myapp:myapp/${DB_USER}:${DB_USER}/g" "$f"
    sedi "s|admin@myapp\.local|admin@${PROJECT_SLUG}.local|g" "$f"
    sedi "s/POSTGRES_USER: myapp/POSTGRES_USER: ${DB_USER}/g" "$f"
    sedi "s/POSTGRES_PASSWORD: myapp/POSTGRES_PASSWORD: ${DB_USER}/g" "$f"
    sedi "s/POSTGRES_DB: myapp/POSTGRES_DB: ${DB_NAME}/g" "$f"
    sedi "s/-U myapp/-U ${DB_USER}/g" "$f"
    sedi "s/-d myapp/-d ${DB_NAME}/g" "$f"
    sedi "s|/myapp\b|/${DB_NAME}|g" "$f"
    # Title replacement (order matters — do specific patterns first)
    sedi "s/My App API/${PROJECT_TITLE} API/g" "$f"
    sedi "s/My App/${PROJECT_TITLE}/g" "$f"
    # Generic myapp (db name in remaining contexts)
    sedi "s/myapp/${DB_NAME}/g" "$f"
  fi
done

# ── Remove template instructions from README ──
sedi '/<!-- TEMPLATE INSTRUCTIONS/,/<!-- END TEMPLATE INSTRUCTIONS -->/d' README.md

# ── Clean up ──
rm -f init.sh
echo ""
echo "Pronto! Projeto '$PROJECT_SLUG' configurado."
echo ""
echo "Proximos passos:"
echo "  make setup"
echo "  cp .env.example .env"
echo "  # Copie .env para api/.env e web/.env.local"
echo "  make db-up && make db-reset"
echo "  make dev-api  # porta 8000"
echo "  make dev-web  # porta 3000"
```

- [ ] **Step 2: Make executable**

```bash
chmod +x init.sh
```

- [ ] **Step 3: Commit**

```bash
git add init.sh
git commit -m "feat: add init.sh for project rename

Replaces myapp/My App placeholders with user's project name.
Handles: slug, db name, db user, title, admin email.
Removes template instructions from README.
Deletes itself when done."
```

---

## Task 9: Verify — full setup and test run

**Files:** None (verification only)

- [ ] **Step 1: Install backend dependencies**

```bash
cd api && uv sync --extra dev
```

Expected: installs all deps including dev (pytest, ruff, pyright). No errors.

- [ ] **Step 2: Install frontend dependencies**

```bash
cd web && pnpm install
```

Expected: installs all deps. `pnpm-lock.yaml` created at repo root.

- [ ] **Step 3: Create .env files**

```bash
# Root .env → api/.env
cp .env.example .env
cp .env.example api/.env
cp web/.env.example web/.env.local
```

- [ ] **Step 4: Start database and run migrations**

```bash
make db-up
# Wait for postgres to be ready
sleep 3
make db-reset
```

Expected: Postgres starts, citext extension created, migration runs, seed creates admin user with output `ok — criado admin@myapp.local / senha=admin-dev-12chars`.

- [ ] **Step 5: Run backend tests**

```bash
cd api && uv run pytest -v
```

Expected: ~84 tests pass. Zero failures. All test names should NOT contain "kern".

- [ ] **Step 6: Run backend lint and typecheck**

```bash
cd api && uv run ruff check . && uv run ruff format --check .
cd api && uv run pyright
```

Expected: zero issues from ruff, zero errors from pyright.

- [ ] **Step 7: Run frontend typecheck and lint**

```bash
cd web && pnpm typecheck && pnpm lint
```

Expected: zero errors.

- [ ] **Step 8: Run frontend build**

```bash
cd web && pnpm build
```

Expected: build succeeds without errors.

- [ ] **Step 9: Final grep for kern references in source files**

```bash
grep -ri "kern" --include="*.py" --include="*.ts" --include="*.tsx" --include="*.json" --include="*.yml" --include="*.yaml" --include="*.toml" --include="*.md" --include="*.ini" --include="*.mjs" --include="*.example" . | grep -v node_modules | grep -v .venv | grep -v .next | grep -v pnpm-lock | grep -v uv.lock | grep -v ".git/"
```

Expected: only matches in `docs/plans/2026-04-25-web-project-base-design.md` (our design doc that references kern as the source project) and architecture plan files that mention kern as historical context. Zero matches in source code or config files.

- [ ] **Step 10: Test init.sh (dry run in temp copy)**

```bash
# Create a temp copy to test init.sh without affecting the template
TMPDIR=$(mktemp -d)
cp -R . "$TMPDIR/test-template"
cd "$TMPDIR/test-template"
echo -e "meu-crm\ns" | ./init.sh

# Verify replacements
grep "meu-crm" docker-compose.yml api/pyproject.toml web/package.json
grep "meu_crm" docker-compose.yml .env.example Makefile
grep "Meu Crm" CLAUDE.md web/src/app/layout.tsx
grep "myapp" docker-compose.yml .env.example Makefile api/pyproject.toml web/package.json
# Expected: myapp should return no matches
# meu-crm / meu_crm / Meu Crm should return matches

# Verify init.sh removed itself
test ! -f init.sh && echo "init.sh removed OK"

# Verify template instructions removed from README
grep "TEMPLATE INSTRUCTIONS" README.md
# Expected: no output

# Clean up
rm -rf "$TMPDIR"
```

- [ ] **Step 11: Commit lock files and verify clean state**

```bash
cd /Users/marcelomiranda/Dev/projects/web-project-base
git add pnpm-lock.yaml
git status
git commit -m "chore: add pnpm-lock.yaml from fresh install"
```

- [ ] **Step 12: Stop database**

```bash
make db-down
```

---

## Self-Review Checklist

- [x] **Spec coverage:** All items from design doc are covered:
  - D1 GitHub Template: Task 8 (init.sh) + README
  - D2 CRUD usuarios kept: Task 1 (bulk copy)
  - D3 Placeholders: Tasks 2-4 (myapp defaults) + Task 8 (init.sh)
  - D4 CLAUDE.md + docs: Tasks 5-6
  - D5 Single template: entire plan
  - D6 web-project-base: Task 1
  - D7 Copy & Clean: Tasks 1-4

- [x] **Placeholder scan:** No TBD/TODO in any step. All steps have code or exact commands.

- [x] **Type consistency:** File paths and names are consistent across tasks. `myapp` used consistently as the default name pattern.

- [x] **Kern reference elimination:** Tasks 2-6 each end with a grep verification step. Task 9 Step 9 does a final comprehensive grep.
