# Coding Style

Convenções de código com exemplos. Carregue quando estiver criando arquivos novos ou tiver dúvida sobre padrões.

## TypeScript / React / Next.js

- **Server Components default.** `"use client"` só em componentes com interatividade — documente o porquê no topo.
- **File naming:** `kebab-case` para arquivos, `PascalCase` para componentes, `camelCase` para funções/vars/hooks.
- **Imports ordenados:** externos → aliased (`@/`) → relativos. Enforce via `eslint-plugin-import`.
- **Exports nomeados** por padrão. Default export só onde Next.js exige (page, layout, loading, error).
- **Zero `any`.** Use `unknown` + type guard, ou tipo gerado do OpenAPI.
- **Discriminated unions** para estado, não múltiplos booleans:
  ```ts
  type State =
    | { status: "idle" }
    | { status: "loading" }
    | { status: "error"; error: string }
    | { status: "success"; data: User };
  ```
- **`async/await`** sempre — evite `.then()` chains.
- **Loading/error UI via convenções do Next:** `loading.tsx` e `error.tsx` em vez de estado manual.
- **Forms** via Server Actions quando possível; para casos interativos, `react-hook-form` + `zodResolver` + mesmo schema zod usado na validação.
- **Env vars** sempre via `@/lib/env` (zod-validated). Nunca `process.env.X` cru.

## Template de CRUD (estabelecido no Sub-projeto 2)

Todo novo crud segue este molde — referência canônica em [Sub-projeto 2](../architecture/plans/2026-04-25-sub2-cadastro-usuarios-STATUS.md).

### Backend

- `api/app/schemas/<dominio>.py` — `<X>Create`, `<X>Update` (todos campos opcionais), `<X>Out`. Validators `@field_validator` para normalização (`strip().lower()` em emails, etc.). `model_config = ConfigDict(from_attributes=True)` em `<X>Out`.
- `api/app/services/<dominio>_service.py`:
  - Hierarquia de exceções: `<X>ServiceError` (base) → `<X>NaoEncontradoError`, `<X>ConstraintError` (ex: `EmailJaCadastradoError`), regras de negócio específicas.
  - Funções: `criar_X`, `buscar_X`, `atualizar_X`, `desativar_X`, `listar_Xs`. Não conhecem HTTP. Levantam exceções de domínio.
  - **Race condition backstop**: catch `IntegrityError` no `db.flush()` → re-raise como exceção de domínio (`EmailJaCadastradoError`, etc.).
  - **Anti-self-lockout** quando aplicável (entidades que representam principal de auth): comparação `alvo.id == current_user.id` antes de operações destrutivas. Helper `_bloquear_auto_alteracao(alvo, current, acao)`.
  - Service **não chama `db.commit()`** — apenas `db.flush()` + `db.refresh()`. Caller (route) decide o commit.
- `api/app/api/routes/<dominio>.py`:
  - `response_model=<X>Out` em todas as rotas
  - Tradução de exceções de service → `HTTPException` com `detail={"code": ..., "message": ...}`
  - `await db.commit()` no final de mutations (após service retornar)
  - Logging estruturado: `logger.info("<dominio>_<acao>", actor=str(current.id), alvo=str(x.id))`
  - **Order routing**: rotas estáticas (ex: `/me`) **antes** de rotas dinâmicas (`/{id}`) — FastAPI faz match na ordem
- Testes:
  - `tests/unit/test_<dominio>_schemas.py` — só Pydantic, sem DB
  - `tests/integration/test_<dominio>_service.py` — service + DB (transação por teste, rollback)
  - `tests/api/test_<dominio>.py` — happy + 401 (sem auth) + 403 (wrong role) + 404 + 409 (constraint) + business rules

### Frontend

- `web/src/lib/schemas/<dominio>.ts` — zod schemas espelhando Pydantic. `refine` para validações cross-field (ex: confirmação de senha).
- `web/src/lib/api/<dominio>.ts` — wrappers tipados sobre `apiFetch`. Constante `<X>S_TAG` para revalidação. Wrappers retornam tipos do schema, não `unknown`.
- `web/src/app/(backoffice)/backoffice/<dominio>/`:
  - `page.tsx` — Server Component, valida `auth()` + role; chama API wrapper; renderiza tabela cliente
  - `actions.ts` — `"use server"`. Helper `requireAdminToken()` no topo. Cada action valida zod + chama wrapper + `revalidateTag(<X>S_TAG)`. Captura `ApiError` e traduz status para mensagem amigável (não vaza detail interno).
  - `novo/page.tsx` — client component com form de criar
  - `[id]/page.tsx` — Server Component (busca + auth) + client wrapper para form de editar; `notFound()` em 404
- `web/src/components/backoffice/<dominio>/`:
  - `<X>-form.tsx` — discriminated union `modo: "criar" | "editar"`. CreateForm tem todos campos required; EditForm tem todos optional (handle `field.value ?? ""` para evitar uncontrolled-to-controlled).
  - `<X>s-table.tsx` — client component, busca client-side, AlertDialog para delete (esconder ação para self quando aplicável).
  - `editar-<x>-client.tsx` — wrapper cliente do form de edição (precisa de `useRouter` para `router.refresh()` pós-update).
- **Auth flow nas rotas**: Server Component faz `await auth()` → `redirect("/login")` se sem sessão; redireciona para `/backoffice` se role insuficiente.

### Caveats do template (descobertos no Sub-projeto 2)

- **shadcn `form` foi criado manualmente** (CLI travou no estilo `base-nova`). Reutilizar o existente em `web/src/components/ui/form.tsx`.
- **`@base-ui/react` não tem `asChild`** — usar `<Link className={cn(buttonVariants({...}))}>` para Link como botão; `<AlertDialogTrigger render={<Button.../>}>` em vez de `asChild`.
- **`typedRoutes: true`** exige `as Route` cast em redirects para rotas que ainda não existem (ex: redirect entre tasks do mesmo plano).
- **204 No Content em `apiFetch`**: já tratado pelo helper (`if (res.status === 204) return undefined as T`).
- **Pyright strict não aceita `senha="str"` direto em testes** — `tests/**` está excluído do pyright via `pyproject.toml`. Production code (`app/`) continua strict.

## Cliente HTTP — `apiFetch`

`web/src/lib/api-client.ts` é a única forma de chamar o FastAPI. Convenções:

- **Mutations** (POST/PUT/PATCH/DELETE) — `cache: "no-store"` é forçado pelo helper. Não passe `cache` para mutations.
- **GETs em Server Components** — não passe `cache` por padrão. O Next dedupa requests automaticamente por URL+headers no mesmo render.
- **GETs cacheados entre requests** — passe `next: { revalidate: 60 }` ou `next: { tags: ["escolas"] }` para revalidação por tag.
- **GETs sempre frescos** — passe `cache: "no-store"` explicitamente. Use só quando há razão concreta (ex.: `/auth/me` em login flow).
- **Bearer token** — passe `token` quando chamando endpoints autenticados. Em Server Components: `const session = await auth(); apiFetch(path, { token: session.accessToken })`.
- **Erros** — `apiFetch` lança `ApiError(status, detail)`. Capture status específicos quando necessário (ex.: 401 → re-login). Para outros erros, deixe propagar e o `error.tsx` segmental cuida.
- **Tipagem** — passe o tipo esperado: `apiFetch<EscolaOut>("/escolas/123", { token })`. Cast cego (`as T`) é aceitável por enquanto; quando integrarmos `openapi-typescript` viramos validação runtime via zod schema.

## Tailwind v4 + shadcn/ui

- **Componentes em `web/src/components/ui/<nome>.tsx`** (kebab-case, subpasta `ui/`).
- **Adicionar componentes**: `cd web && pnpm dlx shadcn@latest add <component>`.
- **Variantes via `class-variance-authority`** (CVA). Nunca `tailwind-variants` ou condicionais inline.
- **Helper `cn()` em `@/lib/utils`** para merge de classes.
- **Ícones via `lucide-react`**. Não instale outras libs sem motivo.
- **Tokens shadcn** (`bg-background`, `text-foreground`, `bg-primary`, `text-muted-foreground`, `border-border`). Nunca hexa inline.
- **Spacing scale Tailwind** (`p-4`, `gap-6`). Evite valores arbitrários (`p-[17px]`).
- **Charts** (Sub-projeto 7+): avaliar `@tremor/react` charts ou Recharts pontualmente.
- **Dark mode** via classe `dark` no `<html>`, persistida via cookie (não `localStorage` — SSR mismatch).
- **Antes de criar componente novo**, cheque [shadcn blocks](https://ui.shadcn.com/blocks).

## NextAuth (Auth.js v5)

- **Config centralizada** em `web/src/lib/auth.ts` exportando `{ auth, signIn, signOut, handlers }`.
- **`auth()` helper** em Server Components. Nunca leia cookie direto.
- **Middleware protege rotas** via `matcher`:
  ```ts
  export { auth as middleware } from "@/lib/auth";
  export const config = { matcher: ["/backoffice/:path*"] };
  ```
- **Session token enviado ao backend** como Bearer via `api-client`.
- **Nunca dados sensíveis no JWT** (legível pelo cliente). Apenas `user_id`, `email`, `role`.
- **Callbacks `jwt` e `session` imutáveis entre deploys.** Mudar shape quebra sessões ativas.

## Python / FastAPI

- **Type hints obrigatórios** em todo parâmetro e retorno público. Pyright strict no CI.
- **Async routes por padrão.** Sync só para CPU-bound puro sem I/O.
- **`Annotated[X, Depends(...)]`** > `x: X = Depends(...)` (melhor pro Pyright):
  ```python
  @router.get("/me", response_model=UserOut)
  async def read_me(
      current_user: Annotated[User, Depends(get_current_user)],
  ) -> User:
      return current_user
  ```
- **`response_model` sempre declarado.** Valida + documenta + remove campos sensíveis.
- **Status codes explícitos:** `status_code=201` em create, `204` em delete sem body.
- **HTTPException com detalhe estruturado:**
  ```python
  raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail={"code": "user_not_found", "message": "User does not exist"},
  )
  ```
- **Service não conhece HTTP.** Service levanta `UserNotFoundError`; exception handler converte para HTTP.
- **Logging estruturado** (structlog). Nunca `print()`. Inclui `request_id`, `user_id` quando disponível.

## SQLAlchemy 2.x (estilo novo)

- **Models com `Mapped[...]`:**
  ```python
  class User(Base):
      __tablename__ = "users"
      id: Mapped[UUID] = mapped_column(primary_key=True, default=gen_uuid)
      email: Mapped[str] = mapped_column(CITEXT, unique=True, index=True)
      created_at: Mapped[datetime] = mapped_column(
          default=lambda: datetime.now(UTC), server_default=func.now()
      )
  ```
- **Queries com `select()`:**
  ```python
  result = await db.execute(select(User).where(User.email == email))
  user = result.scalar_one_or_none()
  ```
- **Session async** via `async_sessionmaker`. Nunca session global — sempre `Depends(get_db)`.
- **`selectinload`/`joinedload` explícito** para evitar N+1.
- **Commits em service**, não em repository. Repository faz query; service coordena transação.

## Pydantic v2

- **Schemas separados por direção** (`UserCreate`, `UserUpdate`, `UserOut` — nunca reuse).
  ```python
  class UserBase(BaseModel):
      email: EmailStr
      name: str = Field(min_length=1, max_length=100)

  class UserCreate(UserBase):
      password: SecretStr = Field(min_length=12)

  class UserOut(UserBase):
      id: UUID
      created_at: datetime
      model_config = ConfigDict(from_attributes=True)
  ```
- **`model_config = ConfigDict(...)`** — nunca `Config` class antiga.
- **Validators** via `@field_validator` / `@model_validator` v2.
- **`SecretStr`** para senhas, tokens, API keys.
- **`EmailStr`, `HttpUrl`, `UUID`** — tipos prontos do Pydantic.
- **Enums via `StrEnum`** do stdlib (3.11+), não strings soltas.

## PostgreSQL / Migrations

- **Toda coluna não-nullable tem default** (em CREATE ou backfill antes de ALTER NOT NULL).
- **Adicionar NOT NULL em coluna existente é 3 passos:** add nullable + backfill + alter. Nunca tudo numa migration em prod.
- **Índices em:** FKs, colunas de lookup (email, slug, token), `created_at`/`expires_at`, colunas usadas em `WHERE` frequente.
- **Índices parciais** quando faz sentido: `CREATE INDEX ... WHERE deleted_at IS NULL`.
- **Soft delete via `deleted_at TIMESTAMPTZ NULL`** quando auditoria importa — não `is_deleted BOOLEAN`.
- **`ON DELETE CASCADE`** só em "composição forte" (post → comments). Para histórico, `RESTRICT` ou `SET NULL`.
- **Migrations autogenerated são revisadas à mão.** Alembic erra em: CHECK constraints, índices parciais, tipos custom, server_default vs default Python.
- **Nunca `DROP COLUMN` sem duas releases:** primeiro deploy remove uso, segundo dropa.

## Testing

### Frontend (Vitest + Testing Library + Playwright)
- **Unit:** funções puras em `lib/`, hooks, utilitários.
- **Component:** componentes UI isolados via Testing Library — teste comportamento, não implementação.
- **E2E (Playwright):** fluxos críticos (login, CRUD principal, checkout). Roda contra stack local completa.
- **Mock do backend** via MSW — não mock de `fetch` direto.

### Backend (pytest + pytest-asyncio + httpx)
- **`pytest-asyncio` com `asyncio_mode = auto`.**
- **`httpx.AsyncClient`** para testes de rota. Mesmo comportamento de prod.
- **DB de teste:** Postgres real (SQLite ≠ Postgres em JSON, citext, partial indexes). Transação por teste com rollback.
- **Testes por camada:**
  - `tests/unit/` — services, utils (rápido, sem DB)
  - `tests/integration/` — repository + service + DB (com rollback)
  - `tests/api/` — routes end-to-end com auth
- **Nome do teste = frase:** `test_create_user_rejects_duplicate_email`.
- **Toda feature testa:** happy path, input inválido, sem auth, sem permissão, ownership errada, edge case.
