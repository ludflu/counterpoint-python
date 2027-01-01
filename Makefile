.PHONY: run test lint format golden

run:
	uv run python main.py generate --play --species 2

test:
	uv run pytest -q

golden:
	UPDATE_GOLDEN=1 uv run pytest -q tests/test_golden.py

lint:
	uv run ruff check .
	uv run flake8 .
	uv run black --check .

format:
	uv run black .
