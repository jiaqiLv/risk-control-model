# Dockerfile for fraud model serving service

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry && \
    poetry config virtualenvs.create false

# Copy dependency files
COPY pyproject.toml ./

# Install dependencies
RUN poetry install --no-dev --no-root

# Copy source code
COPY src/ ./src/

# Generate gRPC stubs
RUN python -m grpc_tools.protoc \
    --proto_path=src/fraud_model_serving/grpc/proto \
    --python_out=src/fraud_model_serving/grpc/generated \
    --grpc_python_out=src/fraud_model_serving/grpc/generated \
    src/fraud_model_serving/grpc/proto/model.proto

# Create models directory
RUN mkdir -p /app/models

# Create non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Expose ports
EXPOSE 50051 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Set environment variables
ENV PYTHONPATH=/app/src
ENV GRPC_PORT=50051
ENV METRICS_PORT=8000
ENV LOG_LEVEL=INFO
ENV LOG_FORMAT=json

# Run the service
CMD ["python", "-m", "fraud_model_serving.main"]
