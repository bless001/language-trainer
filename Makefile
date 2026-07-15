.PHONY: setup setup-speech migrate models-download models-check dev dev-backend dev-frontend test lint typecheck e2e docker-up docker-down offline-smoke-test

setup:
	cd backend && uv sync --all-groups
	cd frontend && npm install

setup-speech:
	cd backend && uv sync --extra speech --all-groups

migrate:
	cd backend && uv run alembic upgrade head

models-download:
	uv run --project backend --extra speech python scripts/download_models.py --yes --accept-voice-license

models-check:
	cd backend && uv run python ../scripts/verify_models.py

dev:
	@echo "Run 'make dev-backend' and 'make dev-frontend' in separate terminals."

dev-backend:
	cd backend && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

dev-frontend:
	cd frontend && npm run dev

test:
	cd backend && uv run pytest
	cd frontend && npm test -- --run

lint:
	cd backend && uv run ruff check .
	cd frontend && npm run lint

typecheck:
	cd backend && uv run mypy app tests
	cd frontend && npm run typecheck

e2e:
	cd frontend && npm run e2e

docker-up:
	docker compose up --build

docker-down:
	docker compose down

offline-smoke-test:
	cd frontend && npm run build
	cd backend && uv run python ../scripts/smoke_test.py
