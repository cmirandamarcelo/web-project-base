# CLAUDE.md — Guia de Desenvolvimento

> Template de boas práticas compilado a partir de 15 projetos ativos do @akitaonrails
> (Rails, Rust, Go, Flutter, Tauri, Python, Crystal, Hugo, Ansible, Marp).
> Adapte cada seção ao stack do projeto. Seções marcadas com **[obrigatório]** são invariantes.

Este arquivo orienta o Claude Code ao trabalhar neste repositório. Leia antes de escrever qualquer código.

---

## 1. Project Overview

> **[obrigatório]** Toda CLAUDE.md começa com 2–4 linhas descrevendo **o que o projeto é e o que ele faz**, não o que ele usa.

Exemplo do formato esperado:

> `<Nome> é um <tipo de aplicação> que <função principal>. Usa <stack principal>. Deployado como <forma de deploy>.`

Inclua também, quando aplicável:
- O **princípio de design central** (uma frase que resume a filosofia — ex: "Truth over consensus", "Backward compatibility is sacred", "Read-only: never writes to scanned directories").
- Um ponteiro de **onde começar a ler** para quem está se orientando rápido (ex: `"start with main.go, handlers.go, consumer.py"`).

---

## 2. Tech Stack

Liste versões exatas, não faixas. Exemplos reais dos projetos:

- Ruby 3.4.8 / Rails 8.1.2, SQLite3, Solid Queue/Cache/Cable, Propshaft, Importmap, Tailwind CSS v4
- Rust Edition 2024, MSRV 1.93+, tokio, axum, rusqlite
- Go 1.22+, Redis Streams, WebSockets
- Flutter + Riverpod, webview_flutter, Tauri v2.10+
- Python 3.10+ (stdlib only quando possível)

Indique também dependências **proibidas** no projeto (ex: "No clap — usamos lexopt", "No jQuery/axios — fetch API", "No React/Vue — Turbo Streams").

---

## 3. Commands

> **[obrigatório]** Todo comando que o dev/Claude executa com frequência vive aqui, em bloco bash com um comentário de uma linha por cima.

Template mínimo:

```bash
# Setup
bin/setup                         # Deps + DB + migrations

# Dev
bin/dev                           # Server (Procfile.dev ou equivalente)

# Tests
bundle exec rails test            # Suite completa
bundle exec rails test path_test  # Um arquivo

# Lint / security
bundle exec rubocop
bundle exec brakeman --no-pager --quiet
bundle exec bundler-audit check

# Deploy
bin/deploy
```

**Regras:**
- Se um comando exige uma env var especial (ex: `export BUNDLE_USER_HOME=/tmp/bundler_home`), documente junto.
- Se um comando tem caveat operacional (ex: "kill stale processes before retrying"), documente junto.
- Prefira comandos curtos padronizados (`bin/ci`, `bin/dev`, `bin/deploy`) em vez de cadeias longas.

---

## 4. Architecture

Mapeie o repo em prosa curta + tabela. Do projeto mais complexo (Rust, 13 crates) ao mais simples (Crystal, 4 módulos), o padrão é o mesmo:

| Módulo / Dir | Propósito |
|-------------|-----------|
| `app/services/analyzers/` | Análise por domínio, pattern `.call` |
| `app/jobs/` | Background via Solid Queue |
| ... | ... |

Para projetos multi-linguagem/multi-componente (server + client, Go + Python + Flutter), use subseções:

```
### Server
- server/main.go: boot, env parsing, graceful shutdown
- server/handlers.go: REST API, cache endpoints

### Client
- client/lib/screens/: telas
- client/lib/services/: HTTP + websocket
```

**Dica cara do akita:** depois do mapa, descreva o **runtime flow** em passos numerados. Exemplo:

> 1. Client submete PNG para `POST /api/v1/jobs`
> 2. Go enfileira em Redis Streams
> 3. Worker Python processa e publica notificação WebSocket
> 4. Client faz download e renderiza overlay

---

## 5. Core Principles / Design Invariants

> **[obrigatório quando aplicável]** Princípios são as regras que o Claude **não pode quebrar sem permissão explícita**. Sempre que o projeto tem uma filosofia ("conservador por default", "local-only", "read-only"), ela vira uma lista numerada aqui.

Exemplos reais consolidados:

1. **Authority trumps volume** — uma fonte primária sempre pesa mais que mil secundárias (fact-checking).
2. **Conservative degradation** — se a análise semântica (LLM) falha, o fallback heurístico fica **mais** conservador, não mais confiante. Prefira `needs_more_evidence` a um veredito fraco.
3. **Backward compatibility is sacred** — nunca remova/renomeie campos de config ou flags de CLI. Aliases sim, remoção não.
4. **Read-only sobre recursos do usuário** — nunca escreva em diretórios escaneados/importados. Dados internos vão para `~/.local/share/<app>/`.
5. **Local-only** — sem APIs de nuvem. LLM e OCR rodam em processos locais isolados.
6. **Multi-OS paridade** — código OS-specific vive exclusivamente em `src/platform/`. CI testa Linux + macOS + Windows em todo push.
7. **Incremental + resilient** — operações longas fazem checkpoint por item. Jobs interrompidos resumem do último cursor.
8. **Truth over pattern-matching** — se o LLM pode alucinar API, leia a integração real à mão antes de confiar no output.

Quando dúvida: escreva o princípio e o **porquê**. O "porquê" é o que impede o Claude de racionalizar uma violação em contextos novos.

---

## 6. Coding Conventions

Organize por linguagem/camada. Cada bullet é **prescritivo** (faça X) ou **proibitivo** (nunca Y).

### Geral

- Errors: tipos explícitos por variante (`thiserror` em Rust, enums em Elixir, custom classes em Ruby). Nunca catch-all genérico em libs.
- Nunca `.unwrap()` em código de produção. Use `.expect("invariant: <razão>")` só onde a invariante é demonstrável.
- Secrets embrulhados em tipos que zeram no drop e mostram `[REDACTED]` no Debug.
- Comparação de tokens sempre constant-time.
- Permissões de arquivo: `0o600` para dados sensíveis, `0o700` para diretórios.
- `Time.current` / equivalente com timezone, nunca `Time.now` cru.
- Nomes de variáveis, comentários e erros internos em inglês. Só texto exibido ao usuário final passa por i18n.

### Modelos (Rails / ORM em geral)

Ordenação fixa dentro do arquivo:

1. Associations → 2. Encryption → 3. Normalizations → 4. Validations → 5. Callbacks → 6. Scopes → 7. Public instance methods → 8. Private methods

Boas práticas recorrentes:
- `SecureRandom.urlsafe_base64` para tokens (16 bytes IDs, 24 bytes hashes públicos).
- Campos sensíveis usam `encrypts` (ActiveRecord Encryption) ou equivalente.
- Para cada estado, defina **scope e predicate** (ex: `scope :active` + `def active?`).
- Métodos que mudam estado com `!` (`ban!`, `redeem!`, `enable_otp!`).
- Booleans em migrations sempre com `default: false, null: false`.
- Colunas de lookup (hashes, códigos, email) com índice único. FKs e `expires_at` com índice regular.

### Controllers

Ordenação fixa:
1. Auth (`allow_unauthenticated_access only: …`) → 2. `before_action` → 3. Actions (new, create, show, edit, update, destroy) → 4. Private (inclui strong params).

- Sempre escope queries ao usuário: `current_user.shared_files.find(params[:id])`.
- `params.require(:model).permit(...)` — nunca `params.permit` no topo.
- `status: :unprocessable_entity` em re-render após validation fail.
- `status: :see_other` em redirect de destroy.
- Trabalho pesado → job, nunca inline.
- Admin controllers herdam de `Admin::ApplicationController`, não do `ApplicationController`.

### Services / Analyzers

- Um serviço por domínio, pattern `.call` classe → `#call` instância.
- `initialize(deps)`, `call` cria/atualiza **um** registro e retorna ele.
- Services organizados por subpasta de domínio (`analyzers/`, `fetchers/`, `llm/`, `parsing/`).

### Frontend / Views

- Design tokens (`--primary`, `--surface`, `--dark-bg`) — nunca cores cruas.
- Dark mode via classe `dark` no `<html>`, persistida em `localStorage`.
- Partials compartilhados: `shared/_form_errors`, `shared/_navbar`, `shared/_download_toast`.
- Flash inline por página (não no layout): `flash[:alert]` vermelho, `flash[:notice]` verde.
- CSRF token sempre via `meta[name='csrf-token']` em requests `fetch`.
- Sem dependências JS via npm: importmap + CDN pins, ou vendored.
- Stimulus: `static targets`, `static values`, `data-controller`/`data-action`.

### Testes

- **Framework:** o que já estiver no stack (Minitest em Rails, `cargo test` em Rust, vitest em JS).
- Factories: uma por modelo, traits para estados comuns (`:admin`, `:banned`, `:expired`).
- `build(:model)` para validations, `create(:model)` quando precisa de DB.
- Testes controller: sempre logar no `setup`.
- Nomeie testes como sentenças descritivas: `test "rejects expired tokens" do`.
- `assert`/`assert_not` — não `refute`.
- Rode em paralelo (processos, não threads).
- **Toda feature nova testa: validations + scopes + controller (happy + error + authz) + edge cases (expired, exhausted, banned).**
- Integration tests hit real DB — mocks só para I/O externo.

### Jobs

```ruby
class SomeJob < ApplicationJob
  queue_as :default

  def perform(id)
    record = Model.find_by(id: id)   # guard: pode ter sido deletado
    return unless record
    # ... trabalho
  end
end
```

- `find_by` + guard sempre (record pode sumir entre enqueue e perform).
- Config de segurança lida de `Rails.application.config.x.security`.
- Contadores em `Rails.cache.increment` com `expires_in:`.
- Jobs que fazem fetch externo vão em fila dedicada de baixa concorrência (ex: `:fetch`), pra não wedging o resto do pipeline.
- **Recurring jobs precisam estar ligados a uma fila que tem worker vivo.** Confirme o binding `default` + `solid_queue_recurring` no pool de prod.

### Migrations

- `null: false` em colunas required.
- `default:` em booleans.
- `unique: true` em lookups.
- Índices em FKs e `expires_at`.
- `bigint` em `file_size` (>2GB possível).
- **Nunca edite ou reordene migrations já enviadas.** São identificadas por posição.
- Adicionar coluna = `ALTER TABLE ADD COLUMN ... DEFAULT ...` em migration nova.
- Migrations devem ser idempotentes e seguras em DB existente.

---

## 7. Security Rules [obrigatório]

Lista numerada. Cada regra tem **razão**, não só a regra. Template consolidado dos projetos:

### Input validation

1. **Todos os IDs user-facing têm limite de tamanho.** String que chega de HTTP/WS/webhook passa por `clamp_id()` (255 bytes IDs simples, 800 compostos). Nunca crie tipo de ID novo sem limite.
2. **Todo text input tem size check antes de processar.** Webhooks, mensagens, canvas — valide contra `max_body_bytes` antes de armazenar ou mandar pro LLM.
3. **Jamais passe dados do usuário para `sh -c` sem filtrar metacaracteres.** Allowlist rejeita `;`, `|`, `&`, `` ` ``, `$`, `()`, `{}`, `<>`, `!`, newline. Nunca dependa só da extração do primeiro token.
4. **Jamais interpole dados do usuário em system prompts.** System prompts usam só config + templates estáticos. Mensagens do usuário **só** aparecem em slots `Role::User`, nunca concatenadas na string do system.
5. **Argumentos de tool são untrusted** (vêm do LLM). Nome contra allowlist; args JSON-parsed e validados pela implementação do tool.
6. **Todo texto que entra no contexto do LLM passa por `sanitize_for_prompt()`.** Remove Unicode control (Cc) e format chars (Cf, zero-width, bidi override). Whitespace preservado.
7. **Conteúdo externo vai entre tags de fronteira.** Use `wrap_external_content(source, content)` para URLs/media/APIs, `wrap_untrusted_text(text)` para textos de usuário que não são mensagens diretas.
8. **Prompt total bounded.** Hard cap em `MAX_PROMPT_BYTES` (ex: 2MB) para prevenir DoS por exaustão de tokens.
9. **SQL sempre parametrizado.** `params![]` / placeholders — nunca concatenar user data em string SQL.
10. **HTTP outbound passa por SSRF guard.** `SafeFetcher::fetch()` bloqueia IPs privados, loopback, CGNAT, link-local e ranges de documentação. Nunca `reqwest::get()` cru em URL de usuário.
11. **Nomes de arquivo sanitizados.** Strip de `/`, `\`, leading dots, control chars, Windows reserved (CON/PRN/AUX/NUL/COM*/LPT*), max 255 bytes preservando extensão.
12. **Arquivos de fontes externas são scaneados quando há scanner configurado** (VirusTotal etc). Use `store()` (scan) para uploads externos, `store_unscanned()` só para conteúdo gerado internamente.

### Transport & runtime

- Gateway **recusa** bind em endereço não-loopback sem auth (hard error, não warning).
- Headers: CSP, HSTS, X-Frame-Options via lib (secure_headers ou equivalente). CSP nunca com `'unsafe-eval'`.
- Cookies: Secure, HttpOnly, SameSite=Lax. Session cookie assinado.
- Rate limiting escala via multiplier (10x dev, 1x prod).
- IP banning via tabela `Ban` com `expires_at`. Banning desabilitado em dev.
- Passwords: Argon2id (t=3, m=64MB, p=4).
- Encryption at rest: ChaCha20-Poly1305 quando master key disponível.
- Secrets nunca em código — ENV ou credentials.

### Segredos em tool output (quando o Claude opera o terminal)

**NUNCA imprima, ecoe ou exponha API keys, tokens, senhas.** O transcript é preservado e qualquer leak precisa rotation imediata.

- Sem `env`, `printenv`, `cat .env`, `echo $FOO`, `grep FOO`.
- Para checar se env var está setada: `python3 -c "import os; print('set' if os.environ.get('FOO') else 'unset')"`.
- Para debugar key: só prefixo + length (`${KEY:0:6}…(${#KEY} chars)`).
- Se secret vazar em output: avise o usuário **imediatamente** e recomende rotation.

### Checklist — feature nova que toca dados externos

- [ ] String inputs com length limit
- [ ] Text payloads com size check
- [ ] Nenhum user data em system prompt ou template var
- [ ] Nenhum user data concatenado em shell ou SQL
- [ ] URLs do usuário via SSRF validation
- [ ] Filenames sanitizados
- [ ] Tool args validados defensivamente
- [ ] Texto para LLM via `sanitize_for_prompt()`
- [ ] Conteúdo externo via `wrap_external_content()`
- [ ] Prompt size checado contra `MAX_PROMPT_BYTES`
- [ ] Testes cobrem rejection de inputs oversized/maliciosos

### Nunca faça

- Expor IDs internos em URLs públicas (use hash dedicado).
- Renderizar HTML do usuário sem sanitização.
- `'unsafe-eval'` em CSP.
- Skip de CSRF.
- `params` direto sem strong parameters.
- Segredos em código.

---

## 8. i18n [obrigatório quando há UI com usuário final]

- **Sempre** use `t()` / `t!()`. Nunca hardcode strings em views/controllers/helpers/CLI.
- Arquivos de locale: `en.yml` é canonical, `pt-BR.yml` obrigatório.
- Keep locales em sync: ao adicionar/mudar key, atualize **todos** os locales na mesma edição. Nunca deixe key em `en.yml` faltando em outro.
- Código (variáveis, comentários, erros internos) permanece em inglês. Só texto para usuário final passa por i18n.
- Datas/horas via `l()` com format key, nunca `strftime` com formato hardcoded.
- Acentos portugueses sempre corretos: á, ã, ç, é, ê, í, ó, õ, ú.
- **System prompts de LLM NÃO são traduzidos.** Em vez disso, `build_system_prompt()` anexa "respond in {language}" quando o locale é não-inglês.
- Locale vem de env var (`<APP>_LOCALE`, `<APP>_LANG`), default `en`.
- Testes que verificam substrings em inglês funcionam porque fallback é `en`.

---

## 9. Pre-Commit Checklist [obrigatório]

Antes de qualquer commit, o Claude **roda e verifica**:

1. **Testes passam** — zero failures. Rode a suite completa, não só o arquivo que você tocou.
2. **Linter limpo** — zero offenses (`rubocop`, `clippy -- -D warnings`, `golangci-lint run`, `flutter analyze`, `crystal tool format --check`, `cargo fmt --check`).
3. **Security scan limpo** — `brakeman --no-pager --quiet`, `cargo audit`, `bundler-audit check` (sem vulnerabilidades novas).
4. Novos modelos têm factory + model tests.
5. Novos controllers têm integration test cobrindo auth, happy path e error case.
6. Novas migrations têm `null:`, `default:` e índices apropriados.
7. Views usam design tokens existentes — não cores cruas.
8. Dados sensíveis via `encrypts` ou ENV — nunca hardcoded.
9. `CLAUDE.md` atualizado se a mudança afeta workflow, princípios ou arquitetura.
10. `README.md` atualizado se a feature é user-facing.

CI enforca os pontos 1–3. Os outros o humano revisa.

---

## 10. Feature Development Rules

- **Uma feature por vez.** Complete, teste, commit, e só aí começa a próxima.
- **Refatore em vez de duplicar.** Abstraia comportamento compartilhado quando houver múltiplos call sites ou boundary estável.
- **Pequeno e composto > grande e feature-specific.**
- **Toda feature nova inclui teste unitário da nova lógica e da lógica extraída.**
- **Regression resistance é parte do trabalho.** Não merge capacidade nova sem teste que proteja o caminho existente.
- **Execução faseada:** nunca tente refactor multi-arquivo numa única resposta. Complete uma fase, verifique, peça aprovação antes da próxima. Máximo ~5 arquivos por fase.
- **Verify before "done":** rode lint + test + smoke real antes de declarar uma tarefa completa.
- **Assuma que hardware funciona.** Se algo não funciona no dispositivo, o problema é a nossa config, não o SO. Pesquise documentação antes de tentar fixes aleatórios.
- **Research before implementing:** para features não-triviais, apresente o plano antes de escrever código. Zero trial-and-error — cheque docs primeiro.

---

## 11. Documentation Sync

Quando a mudança afeta análise, scores, pipeline, layout de report, ou qualquer coisa user-facing:

1. Atualize `README.md` na lista de features.
2. Atualize a página de metodologia/help user-facing (ambos locales).
3. Atualize `CLAUDE.md` se a mudança afeta workflow, princípios, ou arquitetura.
4. Atualize `AGENTS.md` se existir (alguns projetos mantêm `CLAUDE.md` como ponteiro curto para `AGENTS.md`).
5. Atualize `docs/` se houver guia operacional específico.

Para projetos multi-componente: toque **todos** os pontos de contato. Se mudou formato de payload:
- Server (Go/Rails)
- Worker (Python)
- Client (Flutter/React)

Se mudou cache path: atualize implementações Go e Python simultaneamente.

---

## 12. Dev Workflow Caveats

Seção para **pegadinhas do ambiente** que custaram horas em algum momento. Exemplos reais:

- `BUNDLE_USER_HOME=/tmp/bundler_home` obrigatório (workaround de `~/.bundle` read-only).
- Node v25.x quebra `@marp-team/marp-cli` — pin Node 22 via `npx -p node@22`.
- Chromium export precisa de `--no-sandbox` — wrapper dedicado.
- Docker Compose: **não** mount `db/` como volume (shadows migration files da imagem).
- SQLite em prod: WAL mode + pragmas tunados. Sem dependência de Postgres.
- Vector search é local (sqlite-vec compilado na imagem). Não dependa de extensão globalmente instalada.
- Kill stale processes antes de retry — eles seguram locks de DB/model servers silenciosamente.
- Timeouts HTTP explícitos sempre: ex. 30s submit, 10s status poll, 45s download.
- Retry com backoff exponencial em fetch-heavy paths (max 3 tentativas).

---

## 13. Release Workflow

Quando aplicável (binário ou app distribuído):

- Versioning: `versionCode` derivado de `git rev-list --count HEAD` — nunca bumpar manual (evita "app not installed" no Android).
- CI precisa `fetch-depth: 0` para ter o histórico completo do git.
- Multi-plataforma: **três builds** (Linux AppImage, macOS DMG, Windows MSI) **todos** precisam passar. Nunca tag se qualquer plataforma estiver quebrada.
- Release notes em `releases/vX.Y.Z.md`, lidas pelo workflow e incluídas no GitHub Release.
- Distribuição secundária (AUR, Homebrew tap) via workflow automático — se `productName`/ícones/desktop file mudar, atualize o template.

---

## 14. LLM-Specific Guidance

Quando o projeto **integra** com LLMs:

- **LLM provider é configurável.** Route chat/embedding via env vars (`<APP>_LLM_PROVIDER`, `<APP>_LLM_MODELS`, `<APP>_EMBEDDING_PROVIDER`). Produção pode alternar sem redeploy.
- **Votos de LLM pesados por confiança, não contados por cabeça.** Um modelo com alta confiança bate dois com baixa. Nunca majority voting puro.
- **Heuristic fallback deve ser conservador.** Quando LLM falha, o sistema continua operando mas output fica **mais** cauteloso, não inflado. Degraded mode nunca produz `:supported` por repetição.
- **Vector retrieval é retrieval, não verdade.** Embeddings ampliam a busca mas não contornam guardrails determinísticos. Decisão final conservadora.
- **Stubs de LLM em teste devem parecer reais.** Faça uma chamada real pelo menos uma vez para ver o shape. Stubs que retornam arrays vazios não validam parsing.
- **Ao adicionar provider/modelo:** leia o código de integração **à mão** para verificar que o modelo usa métodos reais da lib (a maioria alucina APIs fluentes que crasham em runtime). Documente tier de confiança.

---

## 15. O que NÃO mudar

Toda CLAUDE.md termina com uma seção "tripwires" — coisas que parecem melhorias mas quebram invariantes:

- Não remova/renomeie campos de config ou flags de CLI (backward compat).
- Não modifique arquivos nos diretórios escaneados pelo usuário.
- Não remova FTS5 virtual table sem migration lógica.
- Não mexa no `csp: null` do `tauri.conf.json` (quebra `convertFileSrc`).
- Não edite `_index.md` gerado por script — regenere.
- Não bumpe `versionCode` à mão.
- Não commit artifacts gerados (shader caches, saves, logs, firmware, ROMs, `build/` temp).
- Não faça auto-commit de conteúdo novo sem aprovação do usuário — especialmente traduções e artigos.
- Não traduza system prompts de LLM (use "respond in X" append).

---

## Referência: 15 projetos analisados

Este compilado agregou padrões de:

**Rails:** frank_investigator, FrankMega, frank_fbi, FrankMD
**Rust:** FrankClaw, ai-jail, FrankSherlock (Tauri)
**Go + Python + Flutter:** FrankYomik
**Flutter:** frank_karaoke
**Go:** tvclipboard
**Python:** llm-coding-benchmark
**Crystal:** easy-subtitle
**Hugo/Ruby scripts:** akitaonrails.github.io
**Ansible:** distrobox-gaming
**Marp:** tropicalruby-2026

Os padrões mais recorrentes (Pre-Commit Checklist, i18n discipline, Security Rules numeradas, Design invariants, Backward Compat, Conservative Degradation, Docs Sync) apareceram em pelo menos 70% dos projetos e formam o núcleo deste template.