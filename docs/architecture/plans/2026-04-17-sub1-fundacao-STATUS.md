# Sub-projeto 1 — Fundação — Status de Execução

**Branch:** `dev/sub1-fundacao`
**Plano original:** [2026-04-17-sub1-fundacao.md](2026-04-17-sub1-fundacao.md)
**Execução iniciada:** 2026-04-24

---

## Progresso

| Task | Descrição | Status | Commit(s) |
|------|-----------|--------|-----------|
| 1 | Estrutura do monorepo + gitignore | ✅ | `57e0314` |
| 2 | Docker Compose com Postgres 16 | ✅ | `f2582f8` |
| 3 | FastAPI base (config, logging, health) | ✅ | `7d4a2aa` |
| 4 | SQLAlchemy async base + session | ✅ | `106e4c7` |
| 5 | Alembic migrations setup | ✅ | `285071a` |
| 6 | Security (bcrypt + JWT) com TDD | ✅ | `461ef76`, `93f3185` (hardening) |
| 7 | Model Usuario + migration 0001 | ✅ | `aa60c39` |
| 8 | Fixtures pytest com Postgres real | ✅ | `cfc9ae7` |
| 9 | Schemas + auth_service com TDD | ✅ | `05858f2` |
| 10 | Rotas /auth + RBAC deps | ✅ | `06b60e0`, `c6fbcad` (hardening) |
| — | Correções pre-CI (ruff format + pyright strict) | ✅ | `b25fd88` |
| 11 | Dockerfile do backend | ✅ | `62adda2` |
| 12 | Next.js 15 init | ✅ | `38c0942` |
| 13 | Frontend utils (env, api-client, ui primitives) | ✅ | `edd6a51` |
| 14 | NextAuth v5 + Credentials provider | ✅ | `b50fe12`, `dc99d2d` (eslint + role doc) |
| 15 | Login page + backoffice protegido | ✅ | `eb5fb25` |
| 16 | Seed de admin | ✅ | `1042d1d` |
| 17 | Makefile | ✅ | `4283d2a` |
| 18 | Smoke test E2E + commit final | ✅ | (tag `sub1-fundacao-v1`) |

**Sub-projeto 1 concluído.** E2E via Playwright validou os 4 cenários críticos:
1. Login com credenciais corretas → redirect para `/backoffice` com header exibindo nome + role
2. Logout via server action → redirect para `/login` e sessão invalidada
3. Acesso a `/backoffice` sem sessão → redirect para `/login` (middleware protege)
4. Login com senha errada → mensagem "Credenciais inválidas." sem redirect

### Refactors pós-tag — UI library

Duas iterações sobre a biblioteca de UI ocorreram após `sub1-fundacao-v1`:

**1) Tremor Raw** (commit `5fd7299`) — Adotado inicialmente. Componentes em `web/src/components/<Nome>.tsx` PascalCase, `cx` helper, `tailwind-variants`, `@remixicon/react`, `@radix-ui/react-slot`+`react-label`. `tailwind-merge` upgrade 2.x → 3.x.

**2) shadcn/ui** (commit `c9c84de`) — **Decisão final.** Migrado de Tremor Raw para shadcn/ui pela maturidade, comunidade maior e melhor adequação ao perfil do produto (CRUD de back-office é a maior parte da UI; charts/dashboards podem usar Tremor charts pontuais quando chegarmos no Sub-projeto 7).

Estado final pós-`c9c84de`:
- shadcn/ui inicializado via CLI (`components.json` em `web/`)
- Componentes em `web/src/components/ui/<nome>.tsx` (kebab-case, subpasta `ui/`)
- `lib/utils.ts` exporta `cn()` apenas
- `class-variance-authority` para variantes
- `lucide-react` para ícones
- CSS variables shadcn (`--background`, `--foreground`, `--primary`, etc.) no `globals.css` com palette base `slate`
- `tailwind-variants`, `@remixicon/react` removidos
- E2E re-validado: login → dashboard → logout funciona com componentes shadcn

CLAUDE.md atualizado refletindo as convenções shadcn (`components/ui/`, `cn`, CVA, `lucide-react`, CLI para adicionar componentes).

### Refactor pós-tag — split do CLAUDE.md

Commit `7f342f0`. CLAUDE.md reduzido de ~700 para 161 linhas (28 KB → 8.5 KB) — economia de 70% por turno. Conteúdo preservado, redistribuído em 5 arquivos especializados em `docs/`:

- `docs/coding-style.md` — convenções TS/FastAPI/SQLA/Pydantic/test
- `docs/security-rules.md` — 31 regras de segurança + checklist
- `docs/caveats.md` — pegadinhas de ambiente
- `docs/integrations.md` — MP, Resend, WeasyPrint, APScheduler, openpyxl
- `docs/deployment.md` — env vars + deploy checklist

`CLAUDE.md` mantém só overview/stack/comandos/invariantes/regras + tabela de "onde encontrar mais" para o Claude carregar arquivos sob demanda.

### Security hardening (commit `73cd2e3`)

Audit `/security-audit` identificou 2 High + 5 Medium + 3 Low. Hardening aplicado em commit único cobrindo H1, H2, M1, M2, M4:

- **H1** — Rate limit em `POST /auth/login` (5/min/IP) via `slowapi`. Validado em runtime: 5 × 401 → 6° retorna 429.
- **H2** — Security headers middleware no backend (`X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, HSTS em produção) + headers no `next.config.ts` para o frontend.
- **M1** — Upgrade `next-auth` beta.25 → beta.30 (patch para GHSA-5jpx-9hw9-2fx4 Email misdelivery). PostCSS advisory residual é transitivo do Next.js, sem patch upstream e não aplicável ao nosso uso.
- **M2** — Logging estruturado de eventos de auth (`login_succeeded`, `login_failed`, `auth_token_missing/invalid/wrong_type`, `auth_user_inactive_or_missing`).
- **M4** — Normalização de email no `LoginRequest` schema (strip + lowercase) — protege contra mismatch com coluna `citext`.

5 testes novos: rate limit, security headers (×2), email normalization (×2). Total: **26 testes passando** (era 21).

Pendências do audit ainda em aberto (resolver na evolução natural do projeto):
- M3: revogação de refresh token (quando implementar `POST /auth/refresh`)
- M5: revisitar token-em-token NextAuth↔FastAPI antes do Sub-projeto 4 (portal público)
- L1, L2, L3: trivial, junto com qualquer commit relevante

---

## Métricas — backend (após task 10)

- **Testes:** 21 passing (9 unit + 4 integration service + 7 api auth + 1 health)
- **Ruff check:** 0 issues
- **Ruff format:** clean
- **Pyright strict:** 0 errors
- **Alembic:** migration 0001 aplicada (head = `f821f6f68431`)
- **Schema:** tabela `usuario` confirmada com todos os campos e índices corretos

---

## Ajustes ao plano original durante execução

Os seguintes ajustes foram aplicados por necessidade técnica (não são desvios de escopo):

### Dependências
- **`greenlet`** adicionado a `api/pyproject.toml` — obrigatório para SQLAlchemy async no Python 3.14 (antes era auto-incluído).
- **`bcrypt<4.1`** pinado — `passlib 1.7.x` incompatível com `bcrypt>=4.1`. Comentado no `pyproject.toml`.

### Código vs plano
- **`ultimo_login` usa `db.commit()`** em vez de `db.flush()` do plano — flush não persiste sem commit quando `get_db` só fecha a sessão. Detectado no code review da Task 10.
- **`AsyncGenerator[T, None]`** em vez de `AsyncIterator[T]` do plano — Python 3.14 depreciou esse uso com `@asynccontextmanager`.
- **Emails de teste usam `.com`** em vez de `.local` do plano — `email-validator` rejeita `.local` com checagem de deliverability. Fixtures ajustados.
- **`cast()` + `# pyright: ignore`** em `security.py` — passlib sem type stubs.
- **`_role_values` extraído como função nomeada** em `usuario.py` — lambdas inline disparam pyright strict.

### Testes
- **pytest-asyncio 1.3** exige `asyncio_default_fixture_loop_scope = "session"` e `asyncio_default_test_loop_scope = "session"` — sem isso, asyncpg quebra com "different loop".

### Hardening pós-review
Dois commits de hardening aplicados após code review de Claude senior:
- Task 6 (`93f3185`): exception subclass catch em `decode_token`, JWT_ALGORITHM allowlist validator, documentação do bcrypt pin, testes de refresh-expiry e wrong-signature.
- Task 10 (`c6fbcad`): reversão do EmailStr downgrade, fix do `ultimo_login` commit, unificação de error detail shapes.

---

## Caveats persistentes (documentados em CLAUDE.md)

1. **Test DB compartilha `DATABASE_URL` de dev** — rodar `pytest` dropa e recria tabelas. Dev data é perdida a cada run. Plano futuro: usar `TEST_DATABASE_URL` separada.
2. **Extensão `citext` precisa estar pré-instalada** — a migration 0001 habilita, mas `Base.metadata.create_all` (usado em testes) não executa migrations. Resolvido via `make db-reset` que cria a extensão antes.
3. **passlib effectively unmaintained** (último release 2022) — plano futuro: migrar para `argon2-cffi` conforme CLAUDE.md recomenda.

---

### Performance review do frontend (commit `559ec7d`)

Skill `vercel-react-best-practices` aplicada. Três melhorias práticas em commit único:

- **`bundle-barrel-imports`** — `experimental.optimizePackageImports: ["lucide-react"]` em `next.config.ts` para garantir tree-shaking efetivo conforme uso de ícones cresce.
- **`server-parallel-fetching`** — `apiFetch` deixou de hard-codar `cache: "no-store"`. Mutations (POST/PUT/PATCH/DELETE) continuam com `no-store`; GETs respeitam cache do Next por padrão e aceitam `cache` + `next: { revalidate, tags }` opcional. Necessário para Server Components do Sub-projeto 2 deduplicarem requests automaticamente.
- **`auth.ts`** — `/auth/me` no callback do NextAuth pede `cache: "no-store"` explicitamente (sempre fresh em login).
- Drive-by: `cn()` desnecessário removido do root layout; `.playwright-mcp/` adicionado ao `.gitignore`.

Build pós-fix: shared 102KB, `/login` 14.5KB, demais rotas 127B.

### Performance review do backend (commit `e02138b`)

Skill `python-performance` aplicada. Profiling expôs: bcrypt cost 12 = ~180ms por verify, JWT = 0.013ms (10000× mais rápido). Conclusão central: **bcrypt domina o tempo de login**, e o caminho de email inexistente saía em ~3ms (não rodava bcrypt) — **timing leak para email enumeration**.

Fix aplicado:
- **`auth_service._DUMMY_HASH`** pré-computado em module load.
- `verify_password` agora roda em **todos** os caminhos: hash real se usuário existe, dummy se não.
- Resposta uniforme em ~180ms para qualquer falha (rate-limited a 5/min, custo aceitável).
- **Novo teste** `test_autenticar_constant_time_against_email_enumeration` mede empiricamente os dois paths e exige razão `no_user / wrong_pass >= 0.5`. Se alguém remover a defesa, o teste falha (razão cai para ~1.6%).

Drive-by capturado pelo `make ci`: `ruff format` em `middleware.py` e `test_auth_service.py`; tipagem `Generator[None, None, None]` em `reset_limiter`.

### Validação E2E final (2026-04-25)

Smoke test completo via Playwright + curl direto contra stack local:

| Cenário | Resultado |
|---|---|
| Login com credenciais corretas → `/backoffice` exibindo "Admin · admin" | ✅ |
| Logout via Server Action → redirect `/login`, sessão invalidada | ✅ |
| Navegação direta para `/backoffice` sem sessão → middleware → `/login` | ✅ |
| Senha errada → "Credenciais inválidas." sem redirect | ✅ |
| Rate limit em `POST /auth/login`: 5 × 401 → 6° = **429** | ✅ |
| Security headers presentes em backend (4 headers) e frontend (5 incluindo HSTS) | ✅ |

`make ci` final: **27 testes passando**, ruff/pyright/eslint clean, build limpo.

---

## Caveats persistentes (documentados em CLAUDE.md / docs/caveats.md)

1. **Test DB compartilha `DATABASE_URL` de dev** — rodar `pytest` dropa e recria tabelas. Dev data é perdida a cada run. Plano futuro: usar `TEST_DATABASE_URL` separada.
2. **Extensão `citext` precisa estar pré-instalada** — a migration 0001 habilita, mas `Base.metadata.create_all` (usado em testes) não executa migrations. Resolvido via `make db-reset` que cria a extensão antes.
3. **passlib effectively unmaintained** (último release 2022) — plano futuro: migrar para `argon2-cffi` conforme CLAUDE.md recomenda.

---

## Audit items pendentes (resolver ao longo do projeto)

Identificados em `/security-audit` e ainda em aberto:

- **M3** — Revogação de refresh token via DB. Aplicar quando implementar `POST /auth/refresh`.
- **M5** — Revisar token-em-token (`accessToken` da FastAPI dentro do JWT do NextAuth) antes do Sub-projeto 4 (portal público).
- **L1, L2, L3** — Triviais, junto de qualquer commit relevante.
- **DB pool config explícito** — antes do Sub-projeto 4 (portal público com centenas de famílias acessando simultaneamente).

---

## Sub-projeto 1 — Fechamento

**Tag:** `sub1-fundacao-v1` (no commit `4283d2a`, antes dos refactors UI/security/perf)
**Estado final do branch `dev/sub1-fundacao`:** 35 commits.

Postura final do produto:
- Auth funcional ponta-a-ponta (NextAuth v5 + FastAPI + JWT + bcrypt cost 12)
- Constant-time login (sem timing leak para email enumeration)
- Rate limit em login (5/min/IP), security headers em backend + frontend
- Logging estruturado de eventos auth, email normalization
- shadcn/ui como UI library padrão
- `apiFetch` cache-aware para Server Components
- CLAUDE.md modular (70% economia de tokens por turno)
- 27 testes, pyright strict, lint limpo
- Vulnerabilidades de deps patched (next-auth ✓; postcss residual aceitável)
- Tudo validado via Playwright E2E

**Pronto para merge em `master` ou para iniciar Sub-projeto 2 (Cadastros base — Escola, Kit, Produto).**
