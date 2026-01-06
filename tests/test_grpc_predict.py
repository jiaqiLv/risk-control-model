"""Integration tests for gRPC Predict endpoint."""

import time
from concurrent import futures

import grpc
import pytest

from fraud_model_serving.grpc.generated import model_pb2, model_pb2_grpc
from fraud_model_serving.grpc.server import create_grpc_server


@pytest.fixture(scope="module")
def grpc_server():
    """Start gRPC server for testing."""
    # Create and start server
    server = create_grpc_server(grpc_port=0, max_workers=2)  # Use random port
    server.start()

    # Get actual port
    port = server._state.dummy_pool._server_socket.getsockname()[1]

    yield port

    # Stop server
    server.stop(grace=1)


@pytest.fixture
def grpc_channel(grpc_server):
    """Create gRPC channel for testing."""
    channel = grpc.insecure_channel(f"localhost:{grpc_server}")
    yield channel
    channel.close()


@pytest.fixture
def stub(grpc_channel):
    """Create gRPC stub for testing."""
    return model_pb2_grpc.ModelServingStub(grpc_channel)


@pytest.fixture
def sample_request():
    """Create sample PredictRequest."""
    return model_pb2.PredictRequest(
        request_id="test-123",
        event_time_ms=int(time.time() * 1000),
        model_version="v1",
        feature_version="v1",
        subject=model_pb2.PredictRequest.Subject(
            subject_type="USER",
            subject_id="user_123",
        ),
        subgraph=model_pb2.Subgraph(
            nodes=[
                model_pb2.Node(node_id="user_123", node_type="USER"),
                model_pb2.Node(node_id="device_456", node_type="DEVICE"),
                model_pb2.Node(node_id="ip_789", node_type="IP"),
            ],
            edges=[
                model_pb2.Edge(
                    src="user_123",
                    dst="device_456",
                    edge_type="USED",
                    event_time_ms=int(time.time() * 1000),
                    weight=1.0,
                ),
                model_pb2.Edge(
                    src="user_123",
                    dst="ip_789",
                    edge_type="LOGIN_FROM",
                    event_time_ms=int(time.time() * 1000),
                    weight=1.0,
                ),
            ],
            hop=2,
            neighbor_limit=100,
            snapshot_time_ms=int(time.time() * 1000),
        ),
        features=[
            model_pb2.Feature(name="transaction_amount", value="150.0", dtype="float"),
            model_pb2.Feature(name="account_age_days", value="30", dtype="int"),
            model_pb2.Feature(name="is_new_device", value="true", dtype="bool"),
        ],
        need_explain=True,
        timeout_ms=5000,
    )


def test_predict_basic(stub, sample_request):
    """Test basic Predict call."""
    response = stub.Predict(sample_request)

    assert response is not None
    assert response.request_id == sample_request.request_id
    assert 0.0 <= response.score <= 1.0
    assert response.threshold > 0
    assert response.decision in [
        model_pb2.PredictResponse.ALLOW,
        model_pb2.PredictResponse.REVIEW,
        model_pb2.PredictResponse.REJECT,
    ]
    assert response.model_version == sample_request.model_version
    assert response.model_latency_ms >= 0


def test_predict_with_explanation(stub, sample_request):
    """Test Predict with explanation."""
    response = stub.Predict(sample_request)

    assert response.HasField("explain")
    assert len(response.explain.top_features) > 0
    assert len(response.explain.suspicious_neighbors) >= 0

    # Check top features structure
    for feature in response.explain.top_features:
        assert feature.name != ""
        assert feature.value != ""
        assert feature.contribution >= 0


def test_predict_without_explanation(stub, sample_request):
    """Test Predict without explanation."""
    sample_request.need_explain = False

    response = stub.Predict(sample_request)

    assert not response.HasField("explain")


def test_predict_minimal_subgraph(stub):
    """Test Predict with minimal subgraph (only subject node)."""
    request = model_pb2.PredictRequest(
        request_id="test-minimal",
        event_time_ms=int(time.time() * 1000),
        model_version="v1",
        feature_version="v1",
        subject=model_pb2.PredictRequest.Subject(
            subject_type="USER",
            subject_id="user_123",
        ),
        subgraph=model_pb2.Subgraph(
            nodes=[
                model_pb2.Node(node_id="user_123", node_type="USER"),
            ],
            edges=[],
            hop=0,
            neighbor_limit=0,
            snapshot_time_ms=int(time.time() * 1000),
        ),
        features=[
            model_pb2.Feature(name="amount", value="100.0", dtype="float"),
        ],
        need_explain=False,
        timeout_ms=5000,
    )

    response = stub.Predict(request)

    assert response is not None
    assert response.request_id == request.request_id


def test_predict_validation_error(stub):
    """Test Predict with invalid request."""
    request = model_pb2.PredictRequest(
        request_id="",  # Missing request_id
        event_time_ms=int(time.time() * 1000),
        model_version="v1",
        feature_version="v1",
        subject=model_pb2.PredictRequest.Subject(
            subject_type="",
            subject_id="user_123",
        ),
        subgraph=model_pb2.Subgraph(
            nodes=[],
            edges=[],
            hop=0,
            neighbor_limit=0,
            snapshot_time_ms=int(time.time() * 1000),
        ),
        features=[],
        need_explain=False,
        timeout_ms=5000,
    )

    with pytest.raises(grpc.RpcError) as exc_info:
        stub.Predict(request)

    assert exc_info.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_batch_predict_basic(stub, sample_request):
    """Test BatchPredict with multiple requests."""
    batch_request = model_pb2.BatchPredictRequest(
        requests=[
            sample_request,
            sample_request,
        ]
    )

    response = stub.BatchPredict(batch_request)

    assert response is not None
    assert len(response.responses) == 2

    for resp in response.responses:
        assert resp.request_id == sample_request.request_id
        assert 0.0 <= resp.score <= 1.0


def test_batch_predict_empty(stub):
    """Test BatchPredict with empty batch."""
    batch_request = model_pb2.BatchPredictRequest(requests=[])

    with pytest.raises(grpc.RpcError) as exc_info:
        stub.BatchPredict(batch_request)

    assert exc_info.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_concurrent_requests(stub, sample_request):
    """Test concurrent Predict requests."""
    num_requests = 10

    def make_request(idx):
        req = model_pb2.PredictRequest()
        req.CopyFrom(sample_request)
        req.request_id = f"concurrent-{idx}"
        return stub.Predict(req)

    with futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures_list = [executor.submit(make_request, i) for i in range(num_requests)]
        responses = [f.result() for f in futures_list]

    assert len(responses) == num_requests
    request_ids = {r.request_id for r in responses}
    assert len(request_ids) == num_requests  # All unique
