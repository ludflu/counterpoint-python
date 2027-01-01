.PHONY: run test lint format

run:
	uv run python main.py generate --play --species 2

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run flake8 .
	uv run black --check .

format:
	uv run black .
