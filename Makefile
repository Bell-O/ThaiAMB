.PHONY: help install run test clean docker-build docker-run docker-stop

help: ## Show this help message
	@echo "ThaiAMB - Hotel Hideaway Thailand Community Website"
	@echo ""
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies
	python3 -m venv venv
	. venv/bin/activate && pip install --upgrade pip
	. venv/bin/activate && pip install -r requirements.txt

run: ## Run the application in development mode
	. venv/bin/activate && python app.py

run-prod: ## Run the application in production mode
	. venv/bin/activate && gunicorn --bind 0.0.0.0:8000 --workers 4 wsgi:app

test: ## Run tests
	. venv/bin/activate && python -m pytest tests/ -v

clean: ## Clean up temporary files
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type f -name ".DS_Store" -delete
	find . -type f -name "*.log" -delete

docker-build: ## Build Docker image
	docker build -t thaiamb .

docker-run: ## Run with Docker Compose
	docker-compose up -d

docker-stop: ## Stop Docker Compose
	docker-compose down

docker-logs: ## View Docker logs
	docker-compose logs -f

setup-db: ## Initialize database with sample data
	. venv/bin/activate && python -c "from app import init_db; init_db()"

backup-db: ## Backup database
	cp thaiamb.db thaiamb_backup_$(shell date +%Y%m%d_%H%M%S).db

restore-db: ## Restore database from backup
	@echo "Available backups:"
	@ls -la thaiamb_backup_*.db 2>/dev/null || echo "No backups found"
	@echo "Usage: make restore-db BACKUP=filename.db"

lint: ## Run code linting
	. venv/bin/activate && flake8 app.py
	. venv/bin/activate && black --check app.py

format: ## Format code with black
	. venv/bin/activate && black app.py

security-check: ## Run security checks
	. venv/bin/activate && bandit -r app.py
	. venv/bin/activate && safety check

deploy-prep: ## Prepare for deployment
	make clean
	make test
	make lint
	make security-check
	@echo "Ready for deployment!"

# Development helpers
dev-install: ## Install development dependencies
	. venv/bin/activate && pip install -r requirements-dev.txt

dev-run: ## Run with auto-reload
	. venv/bin/activate && flask run --debug --host=0.0.0.0 --port=5000

# Database management
db-migrate: ## Run database migrations
	. venv/bin/activate && flask db upgrade

db-rollback: ## Rollback database migrations
	. venv/bin/activate && flask db downgrade

# Monitoring
status: ## Check application status
	@echo "Checking application status..."
	@curl -s http://localhost:5000/ > /dev/null && echo "✅ Application is running" || echo "❌ Application is not running"
	@echo "Database size: $(shell du -h thaiamb.db 2>/dev/null | cut -f1 || echo 'N/A')"
	@echo "Uploads directory: $(shell du -sh static/uploads 2>/dev/null | cut -f1 || echo 'N/A')"
