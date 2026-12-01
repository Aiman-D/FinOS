.PHONY: help dev dev-backend dev-frontend test lint format eval seed demo clean docker-up docker-down

PYTHON ?= python3
VENV ?= .venv
BIN = $(VENV)/bin

help:
	@echo "FinOS Developer Commands:"
	@echo "  make dev         - Run both backend and frontend development servers"
	@echo "  make test        - Run test suite with coverage report"
	@echo "  make lint        - Run ruff (python) and oxlint (frontend)"
	@echo "  make format      - Autoformat codebases"
	@echo "  make seed        - Populate local database with realistic Indian investor mock data"
	@echo "  make eval        - Run the LLM evaluation harness"
	@echo "  make demo        - Seed data and run FinOS in offline demo mode"
	@echo "  make docker-up   - Start full stack using Docker Compose"
	@echo "  make docker-down - Stop Docker Compose containers"

dev:
	@echo "Starting FinOS full stack..."
	npx concurrently \
		-n "backend,frontend" \
		-c "cyan,magenta" \
		"$(BIN)/uvicorn finos.api.main:app --reload --port 8000" \
		"cd frontend && npm run dev"

dev-backend:
	$(BIN)/uvicorn finos.api.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

test:
	PYTHONPATH=.:src $(BIN)/pytest --cov=src --cov-report=term-missing tests/

lint:
	$(BIN)/ruff check src/ tests/ evals/ scripts/
	cd frontend && npm run lint

format:
	$(BIN)/ruff format src/ tests/ evals/ scripts/
	$(BIN)/ruff check --fix src/ tests/ evals/ scripts/

seed:
	PYTHONPATH=.:src $(BIN)/python scripts/seed_demo_user.py
	PYTHONPATH=.:src $(BIN)/python scripts/load_mock_data.py

eval:
	PYTHONPATH=.:src FINOS_DEMO_MODE=true $(BIN)/python evals/runner.py --smoke

eval-full:  ## real evaluation against local Ollama
	PYTHONPATH=.:src FINOS_DEMO_MODE=false $(BIN)/python evals/runner.py --full

demo: seed
	@echo "Starting FinOS against local Ollama (run: ollama pull llama3.1 nomic-embed-text)..."
	$(MAKE) dev

docker-up:
	docker compose up -d --build

docker-down:
	docker compose down

clean:
	rm -rf .pytest_cache .ruff_cache htmlcov .coverage
	find . -type d -name "__pycache__" -exec rm -rf {} +
