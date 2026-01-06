.PHONY: help install install-venv install-poetry generate-proto create-mock-model test lint format run build docker-build docker-run clean

help:  ## Show this help message
	@echo "Usage: make [target]"
	@echo ""
	@echo "Available targets:"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install-venv:  ## Install dependencies using venv (Linux/Mac)
	@echo "Setting up venv and installing dependencies..."
	chmod +x scripts/setup_venv.sh
	./scripts/setup_venv.sh

install-venv-win:  ## Install dependencies using venv (Windows)
	@echo "Setting up venv and installing dependencies..."
	scripts\setup_venv.bat

install-poetry:  ## Install dependencies using Poetry
	@echo "Installing dependencies with Poetry..."
	poetry install
	@echo "✅ Dependencies installed"

install: install-venv  ## Install dependencies (default: venv)

generate-proto:  ## Generate gRPC Python stubs from proto files
	@echo "Generating gRPC stubs..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && python scripts/generate_proto.py; \
	else \
		python scripts/generate_proto.py; \
	fi
	@echo "✅ gRPC stubs generated"

create-mock-model:  ## Create a mock model for testing
	@echo "Creating mock model..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && python scripts/create_mock_model.py; \
	else \
		python scripts/create_mock_model.py; \
	fi
	@echo "✅ Mock model created"

test:  ## Run tests
	@echo "Running tests..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && pytest -v; \
	else \
		poetry run pytest -v; \
	fi
	@echo "✅ Tests completed"

test-cov:  ## Run tests with coverage
	@echo "Running tests with coverage..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && pytest --cov=src/fraud_model_serving --cov-report=html; \
	else \
		poetry run pytest --cov=src/fraud_model_serving --cov-report=html; \
	fi
	@echo "✅ Coverage report generated in htmlcov/"

lint:  ## Run linting
	@echo "Running linting..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && ruff check src/ tests/; \
	else \
		poetry run ruff check src/ tests/; \
	fi
	@echo "✅ Linting completed"

format:  ## Format code
	@echo "Formatting code..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && black src/ tests/; \
	else \
		poetry run black src/ tests/; \
	fi
	@echo "✅ Code formatted"

type-check:  ## Run type checking
	@echo "Running type checking..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && mypy src/; \
	else \
		poetry run mypy src/; \
	fi
	@echo "✅ Type checking completed"

check: lint type-check  ## Run all checks (lint + type-check)

run: generate-proto  ## Run the service locally
	@echo "Starting fraud model serving service..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && python -m fraud_model_serving.main; \
	else \
		poetry run python -m fraud_model_serving.main; \
	fi

run-example-client:  ## Run example gRPC client
	@echo "Running example client..."
	@if [ -f "venv/bin/activate" ]; then \
		. venv/bin/activate && python scripts/example_client.py; \
	else \
		poetry run python scripts/example_client.py; \
	fi

build:  ## Build the project
	@echo "Building project..."
	poetry build
	@echo "✅ Build completed"

docker-build:  ## Build Docker image
	@echo "Building Docker image..."
	docker build -t fraud-model-serving:latest .
	@echo "✅ Docker image built"

docker-run:  ## Run Docker container
	@echo "Running Docker container..."
	docker run -d \
		--name fraud-model-serving \
		-p 50051:50051 \
		-p 8000:8000 \
		-v $(PWD)/models:/app/models:ro \
		fraud-model-serving:latest
	@echo "✅ Container started"
	@echo "  gRPC port: 50051"
	@echo "  Metrics port: 8000"

docker-stop:  ## Stop Docker container
	@echo "Stopping Docker container..."
	docker stop fraud-model-serving || true
	docker rm fraud-model-serving || true
	@echo "✅ Container stopped"

docker-compose-up:  ## Start services with docker-compose
	@echo "Starting services with docker-compose..."
	docker-compose up -d
	@echo "✅ Services started"

docker-compose-down:  ## Stop services with docker-compose
	@echo "Stopping services with docker-compose..."
	docker-compose down
	@echo "✅ Services stopped"

clean:  ## Clean build artifacts
	@echo "Cleaning..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf build/ dist/ .pytest_cache/ .mypy_cache/ .ruff_cache/ htmlcov/
	@echo "✅ Clean completed"

init-dev: install-venv generate-proto create-mock-model  ## Initialize development environment (venv)
	@echo "✅ Development environment initialized (venv)"

init-dev-poetry: install-poetry generate-proto create-mock-model  ## Initialize development environment (Poetry)
	@echo "✅ Development environment initialized (Poetry)"
