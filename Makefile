.PHONY: install dev dev-stub check

install:
	cd backend && uv sync
	cd web && pnpm install

dev:
	cd backend && uv run uvicorn app.main:app --reload --host $${API_HOST:-127.0.0.1} --port $${API_PORT:-8000} &
	cd web && NEXT_PUBLIC_API_URL=$${NEXT_PUBLIC_API_URL:-http://localhost:$${API_PORT:-8000}} pnpm dev

dev-stub:
	cd backend && TRUTH_LLM=stub uv run uvicorn app.main:app --reload --host $${API_HOST:-127.0.0.1} --port $${API_PORT:-8000} &
	cd web && NEXT_PUBLIC_API_URL=$${NEXT_PUBLIC_API_URL:-http://localhost:$${API_PORT:-8000}} pnpm dev

check:
	cd backend && uv run ruff check app/ tests/
	cd backend && uv run ruff format --check app/ tests/
	cd backend && uv run mypy app/
	cd backend && uv run pytest tests/unit/ -q
	cd web && pnpm exec tsc --noEmit
	cd web && pnpm exec eslint app/ components/ lib/ hooks/ --max-warnings 0
