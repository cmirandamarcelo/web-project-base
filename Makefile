.PHONY: setup dev dev-api dev-web db-up db-down db-reset migrate seed test lint typecheck ci

setup:
	cd api && uv sync --extra dev
	cd web && pnpm install
	@echo "ok — rode 'cp .env.example .env', copie para api/.env e web/.env.local"

db-up:
	docker compose up -d db

db-down:
	docker compose down

db-reset:
	docker compose down -v
	docker compose up -d db
	@until docker compose exec -T db pg_isready -U kern -d kern_crm > /dev/null 2>&1; do sleep 1; done
	docker compose exec -T db psql -U kern -d kern_crm -c "CREATE EXTENSION IF NOT EXISTS citext;"
	cd api && uv run alembic upgrade head
	cd api && uv run python -m scripts.seed

migrate:
	cd api && uv run alembic upgrade head

seed:
	cd api && uv run python -m scripts.seed

dev-api:
	cd api && uv run uvicorn app.main:app --reload --port 8000

dev-web:
	cd web && pnpm dev

test:
	cd api && uv run pytest -v
	cd web && pnpm test

lint:
	cd api && uv run ruff check . && uv run ruff format --check .
	cd web && pnpm lint

typecheck:
	cd api && uv run pyright
	cd web && pnpm typecheck

ci: lint typecheck test
