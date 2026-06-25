.PHONY: install dev backend frontend clean test help

help:
	@echo ""
	@echo "  🔥 Project Phoenix — Dev Commands"
	@echo ""
	@echo "  make install     Install all dependencies"
	@echo "  make dev         Run backend + frontend (requires two terminals)"
	@echo "  make backend     Start FastAPI backend only"
	@echo "  make frontend    Start React frontend only"
	@echo "  make test        Run backend tests"
	@echo "  make clean       Remove caches and build artifacts"
	@echo ""

install:
	@echo "📦 Installing backend dependencies..."
	cd backend && pip install -r requirements.txt
	@echo "📦 Installing frontend dependencies..."
	cd frontend && npm install
	@echo "✅ Done. Run 'make backend' and 'make frontend' in separate terminals."

backend:
	@echo "🔥 Starting Phoenix backend..."
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	@echo "⚡ Starting Phoenix frontend..."
	cd frontend && npm run dev

test:
	@echo "🧪 Running tests..."
	cd backend && pytest tests/ -v

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf frontend/dist frontend/node_modules/.vite 2>/dev/null || true
	@echo "🧹 Clean."
