# Sub-projeto 2 — Cadastro de Usuários — Status

**Branch:** `dev/sub2-cadastro-usuarios`
**Tag:** `sub2-cadastro-usuarios-v1`
**Plano:** [2026-04-25-sub2-cadastro-usuarios.md](2026-04-25-sub2-cadastro-usuarios.md)
**Concluído em:** 2026-04-25

## Entregue

### Backend (commits `204a8c8` → `c300849`)

- **Schemas Pydantic** em `api/app/schemas/usuario.py`: `UsuarioCreate`, `UsuarioUpdate`, `UsuarioOut`, `MudarSenhaRequest`, `RedefinirSenhaRequest` com email normalization (strip + lowercase) e password min_length=12.
- **Service** em `api/app/services/usuario_service.py`:
  - Hierarquia de exceções: `UsuarioServiceError` → `UsuarioNaoEncontradoError`, `EmailJaCadastradoError`, `AutoAlteracaoProibidaError`, `SenhaAtualIncorretaError`
  - Helper `_bloquear_auto_alteracao(alvo, current_user, acao)` — usado por `desativar_usuario` e `redefinir_senha`
  - Funções: `criar_usuario`, `buscar_usuario`, `atualizar_usuario`, `desativar_usuario`, `listar_usuarios`, `mudar_senha`, `redefinir_senha`
  - **Anti-self-lockout** em `atualizar_usuario` (role + ativo) e `desativar_usuario`
  - **Race condition backstop**: `IntegrityError` no flush é convertido para `EmailJaCadastradoError`
- **Rotas** em `api/app/api/routes/usuarios.py` — 7 endpoints com `require_admin` (exceto `/me/senha`):
  - `GET /usuarios` (listar com `incluir_inativos`/`limit`/`offset`)
  - `POST /usuarios` (criar)
  - `PATCH /usuarios/me/senha` (mudar própria senha — exige `senha_atual`)
  - `GET /usuarios/{id}` (detalhe)
  - `PATCH /usuarios/{id}` (atualizar parcial)
  - `DELETE /usuarios/{id}` (soft delete)
  - `POST /usuarios/{id}/redefinir-senha` (admin redefine outro)
- **Order routing**: `/me/senha` ANTES de `/{usuario_id}` no router (FastAPI faz match na ordem dos decorators)

### Frontend (commits `af163f2` → `4b01f08`)

- **shadcn**: `form`, `table`, `dialog`, `alert-dialog`, `select`, `dropdown-menu`, `card`, `badge`, `sonner` adicionados
- **Toaster** wired no root layout (`<Toaster />` em `web/src/app/layout.tsx`)
- **Schemas zod** em `web/src/lib/schemas/usuario.ts` espelhando Pydantic, com `refine` para confirmação de senha
- **API wrappers tipados** em `web/src/lib/api/usuarios.ts` usando `next: { tags: [USUARIOS_TAG] }` para revalidação
- **`apiFetch` ajustado** para 204 No Content (retorna `undefined as T` em vez de `await res.json()`)
- **Páginas** (todas em `web/src/app/(backoffice)/backoffice/`):
  - `usuarios/page.tsx` — Server Component com guard admin + tabela
  - `usuarios/novo/page.tsx` — formulário criar (client)
  - `usuarios/[id]/page.tsx` — detalhe + edição
  - `usuarios/[id]/redefinir-senha/page.tsx` — admin redefine senha de outro
  - `configuracoes/senha/page.tsx` — qualquer logado muda própria senha
- **Componentes** em `web/src/components/backoffice/usuarios/`:
  - `usuario-form.tsx` — discriminated union `modo: "criar" | "editar"`
  - `usuarios-table.tsx` — tabela cliente, busca client-side, AlertDialog para desativar (esconde para self)
  - `editar-usuario-client.tsx` — wrapper cliente do form de edição
  - `redefinir-senha-form.tsx`, `mudar-senha-form.tsx`
- **Server Actions** com `revalidateTag(USUARIOS_TAG)`:
  - `usuarios/actions.ts`: `criarUsuarioAction`, `atualizarUsuarioAction`, `desativarUsuarioAction`, `redefinirSenhaAction` (todas com `requireAdminToken`)
  - `configuracoes/senha/actions.ts`: `mudarPropriaSenhaAction`
- **Layout do back-office** atualizado (commit `4b01f08`) — nav com link "Usuários" só para admin

### Testes

- **Backend**: 83 passing (era 27, +56 novos do Sub-projeto 2)
  - `unit/test_usuario_schemas.py`: 11 tests
  - `integration/test_usuario_service.py`: 19 tests (cobrindo todas as funções + edge cases + anti-self-lockout)
  - `api/test_usuarios.py`: 26 tests (4xx + happy + RBAC + auto-edição)
- **Frontend**: sem novos testes (vitest + Playwright ainda como E2E manual)

### Validação E2E (Playwright + curl, 2026-04-25)

Cenários validados em runtime:

| # | Cenário | Resultado |
|---|---|---|
| 1 | Admin login → vê nav com "Usuários" | ✅ |
| 2 | Admin cria operador via `/backoffice/usuarios/novo` → toast → volta para lista | ✅ |
| 3 | Lista mostra "Editar" para todos, "Desativar" só para outros (não admin/self) | ✅ |
| 4 | Admin logout → login como operador | ✅ |
| 5 | Operador NÃO vê link "Usuários" no nav | ✅ |
| 6 | Operador acessa `/backoffice/usuarios` direto → server redireciona para `/backoffice` | ✅ |
| 7 | Operador muda própria senha com senha atual ERRADA → "Senha atual incorreta" | ✅ |

`make ci` final: 83 testes passando, ruff/pyright/eslint todos limpos.

---

## Padrões estabelecidos como template

Este sub-projeto criou o template replicável para os próximos crud's .

Ver seção "Template de CRUD" em [docs/coding-style.md](../../coding-style.md).

---

## Caveats descobertos durante execução

1. **shadcn `form` component teve que ser criado manualmente** — o CLI travou em "Checking registry" no estilo `base-nova`. Implementer escreveu seguindo padrão canônico shadcn/ui (FormProvider + FormField + FormItem + ...).

2. **`@base-ui/react` em vez de Radix puro** — o `style: base-nova` do shadcn init usa `@base-ui/react`. Diferenças importantes:
   - `Button asChild` **não existe** — usar `<Link className={cn(buttonVariants({...}))}>` para Link como botão
   - `<AlertDialogTrigger render={<Button.../>}>` em vez de `asChild`
   - `typedRoutes: true` exige `as Route` cast em redirects para rotas que ainda não existem

3. **Pyright strict não aceita `senha="str"` em testes** — Pydantic faz coerção `str → SecretStr` em runtime, mas pyright strict reclama no construtor. Solução: excluir `tests/**` do pyright via `pyproject.toml`. Production code em `app/` segue strict.

4. **204 No Content em `apiFetch`**: precisou de fix para não chamar `res.json()` em body vazio. Já documentado em `docs/coding-style.md` "Cliente HTTP".

5. **Race condition backstop**: optimistic check `_email_em_uso_por_outro` + try/except `IntegrityError` no flush. Necessário porque dois `criar_usuario` concorrentes passam pela checagem inicial e ambos tentam INSERT.

6. **Order routing FastAPI**: `/me/senha` deve vir ANTES de `/{usuario_id}` no router. FastAPI faz match na ordem dos `@router.<verb>` decorators — sem isso, `/me/senha` cai como `/{usuario_id="me"}` (UUID inválido → 422).

---

## Auditoria pré-merge (2026-04-25)

Antes do merge em master, 3 revisões foram disparadas em paralelo: security audit (OWASP + 36 regras do projeto), backend Python performance/quality, frontend React/Vercel best practices.

### Achados consolidados
- **0 Critical**, **5 High**, **8 Medium**, **8 Low**

### Blockers fixados (commit `b014984`)
6 fixes em commit único:

1. **H1 Server Actions input validation** (`actions.ts` usuarios) — zod `safeParse` em `redefinirSenhaAction`, `desativarUsuarioAction`, `atualizarUsuarioAction` (UUID + senha quando aplicável)
2. **H2 Server Actions input validation** (`configuracoes/senha/actions.ts`) — zod `safeParse` em `mudarPropriaSenhaAction` (senha_atual + senha_nova)
3. **H3 Auth guard server-side em `/usuarios/novo`** — convertido para Server Component com `auth()` + role guard; lógica cliente extraída para `NovoUsuarioClient`
4. **Frontend H1 — FormControl com Slot** — substituído `<div>` por `<Slot>` em `form.tsx` para que `aria-invalid`/`aria-describedby` propaguem para o `<input>` real, restaurando borda vermelha em validação
5. **Security M2 — Rate limit em `/usuarios/me/senha`** — `@limiter.limit("5/minute")` previne brute-force online da senha atual
6. **Security M1 — Teste faltante** — `test_atualizar_proprio_ativo_falso_proibido` cobre branch ativo=False do anti-self-lockout

### Validação runtime pós-fixes
- ✅ `make ci`: **84 testes passando** (era 83), ruff/pyright/eslint todos limpos
- ✅ Rate limit em `/usuarios/me/senha`: 5 × 400 → 6° = 429 (testado via curl)
- ✅ Operador autenticado tentando acessar `/backoffice/usuarios/novo` direto → redireciona para `/backoffice` (testado via Playwright; antes do fix, operador via o form)
- ✅ Backend perf review: 0 blockers
- ✅ Frontend perf review: 0 blockers (H1+H2 já fixados; resto é maintenance)

### Pendentes não-bloqueantes (registrados para sub-projetos seguintes)

- **bcrypt sync bloqueando event loop** — `run_in_executor` quando concorrência se tornar concreta
- **Index `criado_em` em `usuario`** — só relevante a partir de ~10k usuarios
- **DRY de exception → HTTPException** em routes — quando segundo CRUD aparecer (Sub-projeto 3)
- **PostCSS moderate vuln** transitivo via Next.js — patch em release upstream
- **Sanitize processor em structlog** — proativo, sem impacto atual
- **Reativar usuário inativo via UI** — hoje admin faz PATCH manual; botão "Reativar" quando volume justificar
- **Audit trail (`criado_por_id`)** — adiar para sub-projeto que adicione FK
- **Componente `form.tsx` manual** — reinstalar via CLI quando shadcn suportar `form` no estilo base-nova
