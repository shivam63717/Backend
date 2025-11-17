PYTHON=uv run python
UV=uv run

.PHONY: dev worker test lint fmt migrate upgrade seed

dev:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

worker:
	uv run celery -A app.workers.celery_app.celery_app worker --loglevel=info

test:
	uv run pytest

lint:
	uv run ruff check app tests
	uv run mypy app

fmt:
	uv run ruff format app tests
	uv run black app tests

migrate:
	uv run alembic revision --autogenerate -m "update"

upgrade:
	uv run alembic upgrade head

seed:
	uv run python scripts/seed.py

