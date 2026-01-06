# Quick Start Guide

This guide will help you get the fraud model serving service running in 5 minutes.

## Prerequisites

- Python 3.11+
- Poetry (for dependency management) OR pip
- 4GB RAM minimum

## Installation

### Option 1: Using Poetry (Recommended)

```bash
# Install Poetry
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies
poetry install

# Generate gRPC stubs
poetry run python scripts/generate_proto.py

# Create mock model for testing
poetry run python scripts/create_mock_model.py
```

### Option 2: Using pip

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install grpcio grpcio-tools protobuf torch torch-geometric pydantic pydantic-settings prometheus-client structlog

# Generate gRPC stubs
python scripts/generate_proto.py

# Create mock model
python scripts/create_mock_model.py
```

## Running the Service

### Local Development

```bash
# Start the service
poetry run python -m fraud_model_serving.main

# Or with Make
make run
```

The service will start on:
- **gRPC**: `localhost:50051`
- **Metrics**: `http://localhost:8000/metrics`

You should see output like:
```
INFO     Starting fraud model serving service    grpc_port=50051 metrics_port=8000
INFO     Metrics server started                  port=8000
INFO     Model warmup complete
INFO     gRPC server started                     port=50051
INFO     Service started successfully
```

### Docker

```bash
# Build Docker image
docker build -t fraud-model-serving:latest .

# Run container
docker run -d \
  --name fraud-model-serving \
  -p 50051:50051 \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models:ro \
  fraud-model-serving:latest

# Check logs
docker logs -f fraud-model-serving
```

### Docker Compose

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Testing

### 1. Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy"}
```

### 2. Run Example Client

```bash
# In another terminal
poetry run python scripts/example_client.py

# Or with Make
make run-example-client
```

Expected output:
```
============================================================
PREDICTION RESPONSE
============================================================
Request ID:      test-single-001
Fraud Score:     0.2341
Threshold:       0.8500
Decision:        ✅ ALLOW
Model Version:   v1
Feature Version: v1
Latency:         15ms

------------------------------------------------------------
EXPLANATION
------------------------------------------------------------

Top Contributing Features:
  1. transaction_amount
     Value: 150.0 | Contribution: 0.0351
  2. account_age_days
     Value: 30 | Contribution: 0.0234
  3. is_new_device
     Value: true | Contribution: 0.0195

Suspicious Neighbors:
  1. device_67890 (USED)
     Weight: 1.0000
============================================================
```

### 3. Run Tests

```bash
# Run all tests
poetry run pytest -v

# Run with coverage
poetry run pytest --cov=src/fraud_model_serving --cov-report=html

# Or with Make
make test
```

### 4. Check Metrics

```bash
curl http://localhost:8000/metrics
```

You should see Prometheus metrics like:
```
fraud_model_request_count{model_version="v1",decision="ALLOW"} 3.0
fraud_model_request_latency_ms_count{model_version="v1"} 3.0
fraud_model_score_count{model_version="v1"} 3.0
```

## Using with Your Own Model

### 1. Train Your Model

Train a GraphSAGE model using PyTorch Geometric:

```python
from fraud_model_serving.model.graphsage.net import FraudDetectionModel

model = FraudDetectionModel(
    in_channels=64,
    hidden_channels=64,
    out_channels=32,
    mlp_hidden_dim=16,
    num_layers=2,
)

# ... your training code ...

# Save checkpoint
torch.save({
    'model_state_dict': model.state_dict(),
    'model_version': 'v2',
}, 'models/graphsage_v2.pth')
```

### 2. Place Checkpoint in Models Directory

```bash
# Your model file
models/graphsage_v1.pth
```

### 3. Update Configuration

Set environment variables or `.env` file:

```bash
# .env
DEFAULT_MODEL_VERSION=v1
MODEL_CHECKPOINT_PATTERN=graphsage_{version}.pth
```

### 4. Restart Service

```bash
# Stop service (Ctrl+C)
# Start again
poetry run python -m fraud_model_serving.main
```

## gRPC Client Examples

### Python

```python
import grpc
from fraud_model_serving.grpc.generated import model_pb2, model_pb2_grpc

# Connect
channel = grpc.insecure_channel("localhost:50051")
stub = model_pb2_grpc.ModelServingStub(channel)

# Build request
request = model_pb2.PredictRequest(
    request_id="test-123",
    model_version="v1",
    subject=model_pb2.PredictRequest.Subject(
        subject_type="USER",
        subject_id="user_123",
    ),
    # ... (see example_client.py for full example)
)

# Call prediction
response = stub.Predict(request)
print(f"Score: {response.score}, Decision: {response.decision}")
```

### Java

See [docs/JAVA_INTEGRATION.md](JAVA_INTEGRATION.md) for complete Java integration guide.

### Go

```go
conn, err := grpc.Dial("localhost:50051", grpc.WithTransportCredentials(insecure.NewCredentials()))
if err != nil {
    log.Fatalf("Failed to connect: %v", err)
}
defer conn.Close()

client := pb.NewModelServingClient(conn)

req := &pb.PredictRequest{
    RequestId: "test-123",
    ModelVersion: "v1",
    Subject: &pb.PredictRequest_Subject{
        SubjectType: "USER",
        SubjectId: "user_123",
    },
    // ... (rest of request)
}

ctx, cancel := context.WithTimeout(context.Background(), time.Second*5)
defer cancel()

resp, err := client.Predict(ctx, req)
if err != nil {
    log.Fatalf("Prediction failed: %v", err)
}

log.Printf("Score: %f, Decision: %s", resp.Score, resp.Decision)
```

## Monitoring

### Metrics Endpoint

Access Prometheus metrics at: `http://localhost:8000/metrics`

Key metrics:
- `fraud_model_request_count`: Request count by model version and decision
- `fraud_model_request_latency_ms`: Request latency histogram
- `fraud_model_score`: Fraud score distribution
- `fraud_model_error_count`: Error count by type

### Logs

Logs are output in JSON format by default. Example:

```json
{
  "event": "Prediction completed",
  "request_id": "test-123",
  "model_version": "v1",
  "score": 0.2341,
  "decision": "ALLOW",
  "latency_ms": 15,
  "num_nodes": 3,
  "num_edges": 4,
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

## Troubleshooting

### Port Already in Use

```bash
# Check what's using port 50051
lsof -i :50051  # Linux/Mac
netstat -ano | findstr :50051  # Windows

# Change port in .env
GRPC_PORT=50052
```

### Model Loading Failed

```bash
# Check model file exists
ls -la models/

# Verify model architecture matches checkpoint
# Check logs for error messages
docker logs fraud-model-serving
```

### Import Errors

```bash
# Reinstall dependencies
poetry install

# Regenerate gRPC stubs
poetry run python scripts/generate_proto.py
```

## Next Steps

- Read [README.md](../README.md) for full documentation
- See [docs/JAVA_INTEGRATION.md](JAVA_INTEGRATION.md) for Java client integration
- Explore model customization in `src/fraud_model_serving/model/`
- Configure thresholds and parameters in `.env`

## Getting Help

- Check logs: Enable DEBUG level in `.env`: `LOG_LEVEL=DEBUG`
- Run tests: `make test`
- Open issue on GitHub

Enjoy using the fraud model serving service! 🚀
