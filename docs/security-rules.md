# Security Rules

Carregue quando estiver implementando auth, validação de input, integrações externas, ou revisando código de segurança.

## Autenticação & Autorização

1. **`current_user` sempre via dependency,** resolvido do token/session. Nunca aceite `user_id` no body ou query.
2. **Autorização em cada route,** não em middleware genérico. Use deps específicas: `Depends(require_admin)`, `Depends(require_owner(resource))`.
3. **Scope queries pelo user:** `select(Order).where(Order.user_id == current_user.id)`. Jamais `Order.get(id)` sem scope.
4. **RBAC explícito.** Roles em enum no DB, checagem em dep. Nunca string matching em N lugares — centralize em `is_admin(user)`.
5. **Senhas hashed com `argon2-cffi`** (t=3, m=64MB, p=4) ou `bcrypt` (cost 12+). Nunca SHA/MD5.
6. **Password reset tokens:** `secrets.token_urlsafe(32)`, hash armazenado (não o token cru), single-use, expira em 1h.
7. **Session JWT com exp curto** (15min) + refresh token rotacionável (7d). Refresh revogável por DB.
8. **Logout invalida session** no DB (se for database session) ou adiciona jti a blocklist (se JWT puro).
9. **Login é constant-time.** Sempre rode o algoritmo de hash (bcrypt/argon2) **mesmo quando o email não existe**, contra um hash dummy pré-computado em module load. Diferença de tempo entre "email existe + senha errada" vs "email não existe" é um oracle de email enumeration. Implementação: `_DUMMY_HASH = hash_password("dummy-...")` em escopo de módulo; no service, `senha_hash = usuario.senha_hash if usuario else _DUMMY_HASH; verify_password(senha, senha_hash)`. Teste com asserção de razão de tempo (ver `test_autenticar_constant_time_against_email_enumeration`).
10. **Rate limit em rotas de auth.** `/auth/login` limitado a 5/min/IP via `slowapi`. `/publico/checkout` (Sub-projeto 4) deve ter limite mais agressivo (3/min/IP).
11. **Errors de auth são uniformes.** "Invalid credentials" para qualquer falha (email não existe, senha errada, usuário inativo). Detalhe específico vai apenas para log estruturado, nunca para o cliente.
12. **Eventos de auth são logados.** `login_succeeded`, `login_failed`, `auth_token_invalid`, `auth_token_missing`, `auth_user_inactive_or_missing`. Inclua IP, user_id (quando disponível), e razão. Sem isso, incidents passam despercebidos.
13. **Anti-self-lockout em operações de admin sobre principals de auth.** Operações destrutivas/elevadas (alterar role, desativar, redefinir senha) sobre o **próprio usuário** são bloqueadas em service: `if alvo.id == current_user.id: raise AutoAlteracaoProibidaError(...)`. Previne lockout total se o último admin se desativar ou rebaixar. Exemplo: `_bloquear_auto_alteracao(alvo, current_user, "deactivate")` em `desativar_usuario`. Aplica-se a qualquer entidade que represente principal de auth (Usuario hoje; futuro: Cliente quando self-management entrar).

## Input Validation

14. **Todo payload de request passa por Pydantic.** `request.json()` cru é banido.
15. **Length limits** em todo campo string (`Field(max_length=N)`). Sem limite = DoS vector.
16. **Email em lowercase no DB** (via normalizer no schema **e** `citext`). Belt-and-suspenders — schema valida com `@field_validator("email")` + `.strip().lower()`; coluna `citext` reforça no DB.
17. **Nunca interpole user input em SQL.** ORM faz parametrização automática; `text()` exige `:bindparam`. F-string em SQL é banido.
18. **Arquivos upload:** valide content-type **e** magic bytes (não só extensão). Limite tamanho. Salve com nome gerado, nunca o nome original do usuário.
19. **Nomes de arquivo sanitizados** se exibidos: strip `/`, `\`, control chars, leading dots; truncar a 255 bytes preservando extensão.
20. **Paths nunca construídos com input do usuário** (`Path("/uploads") / user_input` — path traversal). Use ID gerado como filename.

## Output & Data Exposure

21. **Response models filtram campos sensíveis.** `password_hash`, `otp_secret`, `internal_notes` nunca em `UserOut`.
22. **Error messages não vazam estado interno.** "Email not found" vs "Invalid credentials" expõe enumeration — padronize em "Invalid credentials" (ver regra 11).
23. **Stack traces só em dev.** Produção retorna mensagem genérica + request_id para correlação em logs.
24. **Logs não contêm secrets.** Sanitize headers (`Authorization`, `Cookie`) e body (`password`, `token`) antes de logar.
25. **CORS restrito.** `allow_origins=["https://app.example.com"]` — nunca `["*"]` em prod.

## HTTP / Transport

26. **HTTPS obrigatório em prod.** HSTS, `Secure` cookies, redirect 80 → 443.
27. **Cookies:** `HttpOnly`, `Secure`, `SameSite=Lax` (ou `Strict` se não tiver OAuth redirect).
28. **CSRF:** NextAuth cuida em forms. Para route handlers que aceitam POST de origem externa, valide token CSRF ou origin header.
29. **Rate limiting** em rotas sensíveis. `slowapi` no FastAPI; escale por IP + user. Defaults atuais: `/auth/login` 5/min/IP. Adicionar agressivo para o portal público no Sub-projeto 4.
30. **Security headers via middleware** em backend e frontend. Headers obrigatórios: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(), microphone=(), camera=()`. Em produção: `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`. CSP fica para PR dedicado (fácil quebrar build/dev).

## Secrets

31. **Secrets via env vars,** nunca em código. Validadas na boot (`pydantic-settings`).
32. **`.env.example`** commitado com keys vazias. `.env` sempre gitignored.
33. **Secret rotation:** documente o procedimento em `docs/runbook.md` antes de precisar dele.
34. **Quando o Claude opera no terminal:** nunca `echo $DATABASE_URL`, nunca `cat .env`, nunca `printenv`. Para debug: `python -c "import os; print('set' if os.environ.get('X') else 'unset')"`. Se secret vazar em output, avise imediatamente e recomende rotation.

## SSRF / Outbound

35. **Todo HTTP outbound** (webhooks, integrações, fetch de URL do usuário) passa por allowlist de hosts **ou** validação que bloqueia private IPs, loopback, link-local, metadata endpoints (`169.254.169.254`).
36. **Timeouts explícitos** em `httpx.AsyncClient(timeout=10.0)`. Nunca request sem timeout — hang permanente.

## Checklist — feature nova com dados externos ou autenticação

- [ ] Schema Pydantic para request e response separados
- [ ] Autorização explícita na route (`require_admin`, `require_owner`, etc.)
- [ ] Query scoped ao `current_user` quando aplicável
- [ ] Length limits em todos os campos string
- [ ] Response model filtra campos sensíveis
- [ ] Rate limit se a rota for pública ou sensível
- [ ] Errors uniformes (sem revelar existência/estado interno)
- [ ] Eventos relevantes vão para log estruturado (login, falhas de auth, devoluções, etc.)
- [ ] Constant-time em qualquer ponto que faça comparação contra dados de usuário (auth, tokens, códigos)
- [ ] Testes cobrem: happy path, input inválido, sem auth, com auth errada, ownership errada
- [ ] Migration revisada à mão (não só autogenerate)
- [ ] Logs não incluem secrets do payload
