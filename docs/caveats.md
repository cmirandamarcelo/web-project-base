# Caveats — Pegadinhas reais que custaram horas

Pegadinhas específicas do ambiente, descobertas durante execução. Carregue este arquivo quando estiver debugando ambiente, dependências ou comportamentos inesperados.

## Ambiente Python / SQLAlchemy

- **Python 3.14 via uv:** `uv sync` resolve para CPython 3.14.3 no macOS ARM. Compatível com `requires-python = ">=3.12"`. Não force 3.12 sem motivo.
- **`greenlet` obrigatório no Python 3.14:** SQLAlchemy async exige `greenlet` explicitamente instalado no 3.14 (nas versões anteriores era auto-incluído). Já em `pyproject.toml`.
- **`bcrypt<4.1` pinned:** passlib 1.7.x é incompatível com `bcrypt>=4.1` (erro `AttributeError: module 'bcrypt' has no attribute '__about__'`). Pinado com comentário em `api/pyproject.toml`. Plano futuro: migrar para `argon2-cffi` (passlib não tem release há anos).
- **`asynccontextmanager` exige `AsyncGenerator[T, None]` no Python 3.14:** `AsyncIterator[T]` foi depreciado como tipo de retorno. Aplica-se a `get_db`, `lifespan`, fixtures pytest.
- **passlib sem type stubs:** `_pwd.hash()` e `_pwd.verify()` retornam `Unknown` no pyright strict. Solução: `cast(str, ...)` + `# pyright: ignore[reportUnknownMemberType]` inline. Não há stubs oficiais.
- **`values_callable` em Enum com pyright strict:** lambdas inline disparam `reportUnknownLambdaType`. Extrair para função nomeada tipada (ex: `def _role_values(enum_cls: type[UsuarioRole]) -> list[str]`).
- **Alembic autogenerate não detecta mudança:** o modelo novo não está importado em `api/app/models/__init__.py`.
- **`async with db.begin()` dentro de outro `begin()`** = `InvalidRequestError`. Use `db.begin_nested()` para savepoints.
- **`datetime.utcnow()` é deprecated em 3.12+.** Use `datetime.now(UTC)`.
- **Pydantic v2 `model_dump()`** substituiu `.dict()`. `model_dump_json()` substituiu `.json()`. Converter legacy na migração.

## Testes

- **pytest-asyncio 1.3+ exige session-scoped loop:** sem `asyncio_default_fixture_loop_scope = "session"` + `asyncio_default_test_loop_scope = "session"` no `pyproject.toml`, asyncpg quebra com "Task got Future attached to a different loop".
- **Test DB compartilha `DATABASE_URL` de dev:** os fixtures `test_engine` executam `Base.metadata.drop_all` + `create_all` no mesmo banco apontado por `.env`. **Consequência:** rodar `pytest` destrói dados de dev (admin seedado some). **Solução para smoke E2E:** rodar `make migrate && make seed` antes de subir o stack. Plano futuro: `TEST_DATABASE_URL` separada.
- **`reset_limiter` fixture autouse** em `tests/api/test_rate_limit.py`: precisa do tipo `Generator[None, None, None]` (não `None`) para passar pyright strict — pegadinha clássica de fixtures generator-based.
- **Slowapi deprecation warning** (Python 3.16): `asyncio.iscoroutinefunction` deprecated. Não é actionable agora; apenas warning, não quebra testes. Acompanhar releases do slowapi.

## PostgreSQL

- **Extensão `citext`:** precisa estar pré-instalada antes da primeira migration. A migration `0001_create_usuario` garante isso no `upgrade()`, mas `Base.metadata.create_all` (usado em testes) NÃO executa migrations — exige extensão preexistente. Já incluído em `make db-reset`.
- **`make dev` espera Postgres na porta `5433`** (não 5432) para não conflitar com instância local.
- **Docker `depends_on` não espera o Postgres estar pronto,** só startado. Use `healthcheck` + `condition: service_healthy`.

## Frontend / Next.js

- **Node 22+ obrigatório** — Next.js 15 quebra em Node <20.
- **Hydration mismatch** em Next: causa típica = `Date.now()`, `Math.random()`, ou `localStorage` lido em render. Mover para `useEffect`.
- **`use client` propaga:** um componente client importa outro, ambos são client. Mantenha client components nas folhas da árvore.
- **CORS preflight falha em dev:** FastAPI `CORSMiddleware` precisa ser **o primeiro** middleware adicionado. Se houver `SecurityHeadersMiddleware` antes, OK — só não pode ser middleware customizado bloqueante antes do CORS.
- **NextAuth callback URL em dev vs prod:** providers OAuth reclamam se a URL não bate exatamente. `NEXTAUTH_URL` correto em `.env`.
- **`useSearchParams()` exige `<Suspense>`** em build estático. Causa erro `useSearchParams() should be wrapped in a suspense boundary`. Solução: extrair o componente que usa em sub-componente e envolver no Page com `<Suspense>`.
- **`typedRoutes`** + `router.push(callback_dinâmico)`: typedRoutes constrange `RouteImpl<T>` a literais conhecidos. Para callbacks dinâmicos (ex.: `callbackUrl` do NextAuth), usar `window.location.assign(path)` como escape hatch.
- **`pnpm-lock.yaml` no monorepo** vive na **raiz**, não em `web/`. Stage de `web/package.json` muda o lockfile no root — não esqueça de adicionar.
- **shadcn/ui CLI deprecation:** `--base-color` foi removido em versões recentes; use `--defaults`. `init` é interativo por padrão; sempre passe `--yes` ou `--defaults`.

