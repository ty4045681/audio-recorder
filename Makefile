.PHONY: dev dev-backend dev-frontend test build install docker-up docker-dev

BACKEND_DIR := backend
FRONTEND_DIR := frontend
VENV := .venv/bin

install:
	cd $(BACKEND_DIR) && uv venv .venv 2>/dev/null || true
	cd $(BACKEND_DIR) && uv pip install -r requirements.txt
	cd $(FRONTEND_DIR) && npm install

dev-backend:
	cd $(BACKEND_DIR) && $(VENV)/uvicorn app.main:app --reload --reload-dir app --host 0.0.0.0 --port 8000

dev-frontend:
	cd $(FRONTEND_DIR) && npm run dev -- --host 0.0.0.0

dev:
	@echo "Run in two terminals: make dev-backend && make dev-frontend"

docker-up:
	docker compose up --build -d

docker-dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build

test:
	cd $(BACKEND_DIR) && $(VENV)/pytest -v

build:
	cd $(FRONTEND_DIR) && npm run build

migrate-csv:
	cd $(BACKEND_DIR) && PYTHONPATH=. $(VENV)/python ../scripts/migrate_legacy_csv.py
