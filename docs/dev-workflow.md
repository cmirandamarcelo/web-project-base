# Dev Workflow — Skills e Processo

Fluxo de desenvolvimento assistido por AI validado em producao. Carregue este arquivo ao iniciar uma feature nova ou ao planejar um sub-projeto.

---

## Instalacao de skills

As skills usadas neste workflow vem de 3 fontes:

### Incluidas no template (`.claude/skills/`)
Ja estao no repositorio e funcionam sem instalacao:
- `security-audit` — auditoria OWASP para web apps
- `python-performance` — profiling e otimizacao Python
- `code-reviewer` — revisao rigorosa de codigo
- `react-refactoring` — refactoring e otimizacao React

### Superpowers plugin (requer instalacao)
Instalar via Claude Code: `/install-plugin superpowers`
- `brainstorming` — explorar requisitos e design antes de implementar
- `writing-plans` — gerar planos de implementacao detalhados
- `subagent-driven-development` — executar planos com subagents
- `test-driven-development` — TDD por task
- `requesting-code-review` — code review entre tasks
- `verification-before-completion` — verificar antes de declarar pronto
- `systematic-debugging` — debugging estruturado

### Skills da comunidade (instalar individualmente)
Instalar via Claude Code: `/install-skill <nome>`
- `vercel-react-best-practices` — guidelines React/Next.js da Vercel
- `next-best-practices` — convencoes Next.js (RSC, metadata, data patterns)
- `next-cache-components` — PPR, use cache, cacheLife/cacheTag
- `playwright-e2e-testing` — testes E2E com Playwright
- `supabase-postgres-best-practices` — otimizacao Postgres

---

## Fluxo por feature

```
Feature nova
  1. brainstorming         → decisoes de escopo e design
  2. writing-plans         → plano detalhado com TDD, bite-sized tasks
  3. subagent-driven-dev   → execucao task por task com review
  4. security-audit        → auditoria pre-merge
  5. performance review    → otimizacao backend + frontend
  6. merge
```

---

## Skills essenciais (usar sempre)

### 1. `brainstorming`
**Quando:** Antes de qualquer feature — mesmo as "simples".
**O que faz:** Explora requisitos, propoe abordagens, documenta decisoes.
**Por que:** Evita retrabalho. Decisoes como "admin define senha no form" vs "envio por email" mudam a implementacao inteira. Sem brainstorm, voce descobre isso no meio do codigo.

### 2. `writing-plans`
**Quando:** Apos brainstorm aprovado.
**O que faz:** Gera plano de implementacao com tasks bite-sized (2-5 min cada), TDD, file paths exatos, codigo completo.
**Por que:** O plano e o que permite subagents executarem com qualidade. Sem plano, subagents improvisam e a qualidade cai.

### 3. `subagent-driven-development`
**Quando:** Para executar planos.
**O que faz:** Despacha um subagent fresco por task, com review de spec compliance + code quality apos cada uma.
**Por que:** Contexto fresco por task = menos confusao, menos erros. Review automatico pega problemas antes de acumular.

### 4. `test-driven-development`
**Quando:** Em toda task de backend (schemas, services, routes).
**O que faz:** Escreve teste primeiro, roda para confirmar falha, implementa, roda para confirmar sucesso.
**Por que:** Os 84 testes deste template pegaram bugs reais: timing leak de email enumeration, race conditions em email unico, anti-self-lockout.

### 5. `security-audit`
**Quando:** Pre-merge de cada sub-projeto. Nao pule.
**O que faz:** Auditoria OWASP + regras do projeto (docs/security-rules.md). Classifica achados por severidade.
**Por que:** Em dois sub-projetos do projeto original, encontrou:
- **Sub1:** Rate limit faltando em login, security headers ausentes, timing leak para email enumeration
- **Sub2:** Server Actions sem validacao zod (5 High), auth guard faltando em pagina de criacao, rate limit ausente em mudanca de senha
Todos eram bugs reais que teriam ido para producao.

---

## Skills recomendadas (usar em checkpoints)

### 6. `vercel-react-best-practices`
**Quando:** Apos completar frontend de um sub-projeto.
**O que faz:** Revisa codigo React/Next.js contra guidelines da Vercel.
**Achados reais:** Otimizou apiFetch para ser cache-aware em Server Components, adicionou `optimizePackageImports` para lucide-react, corrigiu cache em auth callback.

### 7. `python-performance`
**Quando:** Apos completar backend de um sub-projeto.
**O que faz:** Profiling e otimizacao de codigo Python.
**Achado critico:** Descobriu que bcrypt cost 12 = ~180ms por verify, e que login com email inexistente saia em ~3ms (sem bcrypt). Diferenca de 60x = timing leak para email enumeration. Fix: `_DUMMY_HASH` pre-computado + teste empirico.

### 8. `code-reviewer` / `requesting-code-review`
**Quando:** Entre tasks ou pre-merge.
**O que faz:** Revisao rigorosa de codigo contra padroes do projeto.
**Achados reais:** Pegou bugs sutis como `db.flush()` sem `db.commit()` (dados nao persistiam), import paths errados, shape inconsistente de error responses.

---

## Skills situacionais

| Skill | Quando usar |
|---|---|
| `react-refactoring` | Componentes com boolean prop proliferation, re-renders excessivos |
| `next-best-practices` | Implementando RSC boundaries, data patterns, metadata |
| `next-cache-components` | PPR, use cache directive, cacheLife/cacheTag |
| `playwright-e2e-testing` | Criando testes E2E automatizados (Playwright config + specs) |
| `supabase-postgres-best-practices` | Otimizando queries, schema design, indixes |
| `api-docs` | Documentando endpoints, parametros, auth |
| `claude-api` | Integrando com Claude API / Anthropic SDK |

---

## Ferramentas MCP uteis

| Ferramenta | Uso |
|---|---|
| **Context7** | Consultar docs atualizados de libs (Next.js, FastAPI, SQLAlchemy, shadcn). Usar mesmo quando "sabe" a resposta — training data pode estar desatualizado. |
| **Playwright MCP** | Testes E2E interativos via browser — validar fluxos visuais (login, CRUD, RBAC) sem sair do terminal. |

---

## Antipatterns descobertos

1. **Pular brainstorm em features "simples"** — features simples sao onde suposicoes erradas custam mais.
2. **Executar plano sem subagents** — contexto acumulado degrada qualidade. Subagent fresco por task e superior.
3. **Pular security-audit** — "depois eu reviso" = nunca. Os achados mais graves foram em codigo que "parecia obvio".
4. **TDD so no happy path** — os bugs reais estavam em: email duplicado concorrente, auto-desativacao de admin, timing de bcrypt. Teste edge cases.
5. **Otimizar antes de medir** — `python-performance` com profiling real > intuicao. O bottleneck era bcrypt, nao queries.
