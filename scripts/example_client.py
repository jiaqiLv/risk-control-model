#!/usr/bin/env python3
"""Example gRPC client for fraud model serving."""

import grpc
import time
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fraud_model_serving.grpc.generated import model_pb2, model_pb2_grpc


def create_sample_request(request_id: str = "test-123") -> model_pb2.PredictRequest:
    """Create a sample PredictRequest for testing.

    Args:
        request_id: Unique request identifier

    Returns:
        PredictRequest message
    """
    return model_pb2.PredictRequest(
        request_id=request_id,
        event_time_ms=int(time.time() * 1000),
        model_version="v1",
        feature_version="v1",
        subject=model_pb2.PredictRequest.Subject(
            subject_type="USER",
            subject_id="user_12345",
        ),
        subgraph=model_pb2.Subgraph(
            nodes=[
                model_pb2.Node(node_id="user_12345", node_type="USER"),
                model_pb2.Node(node_id="device_67890", node_type="DEVICE"),
                model_pb2.Node(node_id="ip_11111", node_type="IP"),
                model_pb2.Node(node_id="merchant_22222", node_type="MERCHANT"),
            ],
            edges=[
                model_pb2.Edge(
                    src="user_12345",
                    dst="device_67890",
                    edge_type="USED",
                    event_time_ms=int(time.time() * 1000),
                    weight=1.0,
                ),
                model_pb2.Edge(
                    src="user_12345",
                    dst="ip_11111",
                    edge_type="LOGIN_FROM",
                    event_time_ms=int(time.time() * 1000),
                    weight=1.0,
                ),
                model_pb2.Edge(
                    src="user_12345",
                    dst="merchant_22222",
                    edge_type="TRANSACTION_WITH",
                    event_time_ms=int(time.time() * 1000),
                    weight=0.8,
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
            model_pb2.Feature(name="transaction_count_24h", value="5", dtype="int"),
            model_pb2.Feature(name="failed_login_count", value="0", dtype="int"),
        ],
        need_explain=True,
        timeout_ms=5000,
    )


def print_response(response: model_pb2.PredictResponse) -> None:
    """Pretty print PredictResponse.

    Args:
        response: PredictResponse message
    """
    print("\n" + "=" * 60)
    print("PREDICTION RESPONSE")
    print("=" * 60)
    print(f"Request ID:      {response.request_id}")
    print(f"Fraud Score:     {response.score:.4f}")
    print(f"Threshold:       {response.threshold:.4f}")

    decision_name = model_pb2.PredictResponse.Decision.Name(response.decision)
    decision_symbols = {
        "ALLOW": "✅",
        "REVIEW": "⚠️ ",
        "REJECT": "❌",
    }
    symbol = decision_symbols.get(decision_name, "?")
    print(f"Decision:        {symbol} {decision_name}")

    print(f"Model Version:   {response.model_version}")
    print(f"Feature Version: {response.feature_version}")
    print(f"Latency:         {response.model_latency_ms}ms")

    if response.HasField("explain"):
        print("\n" + "-" * 60)
        print("EXPLANATION")
        print("-" * 60)

        print("\nTop Contributing Features:")
        for i, feature in enumerate(response.explain.top_features, 1):
            print(f"  {i}. {feature.name}")
            print(f"     Value: {feature.value} | Contribution: {feature.contribution:.4f}")

        if response.explain.suspicious_neighbors:
            print("\nSuspicious Neighbors:")
            for i, neighbor in enumerate(response.explain.suspicious_neighbors, 1):
                print(f"  {i}. {neighbor.node_id} ({neighbor.edge_type})")
                print(f"     Weight: {neighbor.weight:.4f}")

    print("=" * 60 + "\n")


def main():
    """Run example client."""
    host = "localhost"
    port = 50051

    print(f"Connecting to fraud model serving at {host}:{port}...")

    try:
        # Create gRPC channel
        with grpc.insecure_channel(f"{host}:{port}") as channel:
            # Create stub
            stub = model_pb2_grpc.ModelServingStub(channel)

            # Test 1: Single prediction
            print("\n📝 Test 1: Single Prediction with Explanation")
            print("-" * 60)
            request = create_sample_request("test-single-001")
            response = stub.Predict(request)
            print_response(response)

            # Test 2: Prediction without explanation
            print("\n📝 Test 2: Single Prediction without Explanation")
            print("-" * 60)
            request = create_sample_request("test-single-002")
            request.need_explain = False
            response = stub.Predict(request)
            print_response(response)

            # Test 3: Batch prediction
            print("\n📝 Test 3: Batch Prediction")
            print("-" * 60)
            batch_request = model_pb2.BatchPredictRequest(
                requests=[
                    create_sample_request(f"test-batch-{i:03d}")
                    for i in range(1, 4)
                ]
            )
            batch_response = stub.BatchPredict(batch_request)

            print(f"\nBatch size: {len(batch_response.responses)}")
            for i, response in enumerate(batch_response.responses, 1):
                print(f"\nResponse {i}:")
                print(f"  Request ID: {response.request_id}")
                print(f"  Score: {response.score:.4f}")
                print(f"  Decision: {model_pb2.PredictResponse.Decision.Name(response.decision)}")

            print("\n✅ All tests completed successfully!")

    except grpc.RpcError as e:
        print(f"\n❌ gRPC Error: {e.code()} - {e.details()}")
        sys.exit(1)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
