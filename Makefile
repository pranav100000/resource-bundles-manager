.PHONY: server test lint fmt clean

server:
	uv run uvicorn resource_bundles.server.main:app --reload --port 8000

test:
	uv run pytest

lint:
	uvx pylint src/resource_bundles --disable=E0401,R0903,R0801,C0114,C0115,C0116

fmt:
	uvx ruff format src tests
	uvx ruff check --fix src tests

clean:
	rm -rf storage/ .pytest_cache/ __pycache__/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
