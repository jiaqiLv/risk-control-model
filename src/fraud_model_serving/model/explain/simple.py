"""Simple explanation implementation for fraud detection."""

from collections import defaultdict

import numpy as np
from scipy import stats

from fraud_model_serving.config import get_settings
from fraud_model_serving.grpc.generated import model_pb2
from fraud_model_serving.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


# Simple feature weights (can be trained or configured)
FEATURE_WEIGHTS: dict[str, float] = {
    "transaction_amount": 0.3,
    "account_age_days": -0.2,
    "is_new_device": 0.25,
    "transaction_count_24h": 0.15,
    "failed_login_count": 0.2,
    "distance_from_usual_location": 0.18,
}


def explain_prediction(
    request: model_pb2.PredictRequest,
    score: float,
) -> model_pb2.Explain:
    """Generate simple explanation for prediction.

    Args:
        request: Original PredictRequest
        score: Predicted fraud score

    Returns:
        Explain message with top features and suspicious neighbors
    """
    # Generate top features
    top_features = _get_top_features(request, score)

    # Generate suspicious neighbors
    suspicious_neighbors = _get_suspicious_neighbors(request, score)

    explain = model_pb2.Explain(
        top_features=top_features,
        suspicious_neighbors=suspicious_neighbors,
    )

    logger.debug(
        "Generated explanation",
        request_id=request.request_id,
        num_features=len(top_features),
        num_neighbors=len(suspicious_neighbors),
    )

    return explain


def _get_top_features(
    request: model_pb2.PredictRequest,
    score: float,
) -> list[model_pb2.TopFeature]:
    """Get top K contributing features.

    Args:
        request: PredictRequest
        score: Fraud score

    Returns:
        List of TopFeature messages
    """
    feature_contributions: list[tuple[str, str, float]] = []

    for feature in request.features:
        # Get feature weight (default to 0 if not in weight dict)
        weight = FEATURE_WEIGHTS.get(feature.name, 0.0)

        # Parse value to float
        try:
            dtype = feature.dtype.lower()
            if dtype == "float":
                value = float(feature.value)
            elif dtype == "int":
                value = float(int(feature.value))
            elif dtype == "bool":
                value = 1.0 if feature.value.lower() in ("true", "1") else 0.0
            else:
                value = 0.0
        except (ValueError, TypeError):
            value = 0.0

        # Calculate contribution (weight * value * score)
        contribution = abs(weight * value * score)

        feature_contributions.append((feature.name, feature.value, contribution))

    # Sort by contribution and take top K
    feature_contributions.sort(key=lambda x: x[2], reverse=True)
    top_k = settings.default_top_k_features
    top_features = feature_contributions[:top_k]

    # Convert to protobuf messages
    result = [
        model_pb2.TopFeature(name=name, value=value, contribution=contribution)
        for name, value, contribution in top_features
    ]

    return result


def _get_suspicious_neighbors(
    request: model_pb2.PredictRequest,
    score: float,
) -> list[model_pb2.SuspiciousNeighbor]:
    """Get top K suspicious neighbors based on edge weights and types.

    Args:
        request: PredictRequest
        score: Fraud score

    Returns:
        List of SuspiciousNeighbor messages
    """
    # Subject node ID
    subject_id = request.subject.subject_id

    # Score edges by suspiciousness
    edge_scores: dict[str, tuple[str, str, float]] = {}

    for edge in request.subgraph.edges:
        # Check if edge connects to subject
        if edge.src != subject_id and edge.dst != subject_id:
            continue

        # Get neighbor ID
        neighbor_id = edge.dst if edge.src == subject_id else edge.src

        # Calculate suspiciousness score
        edge_type = edge.edge_type
        weight = edge.weight

        # Risky edge types get higher scores
        edge_type_risk = {
            "SHARED_CREDENTIAL": 0.9,
            "SAME_IP": 0.8,
            "SAME_DEVICE": 0.7,
            "FREQUENT_TRANSACTION": 0.6,
            "LARGE_AMOUNT": 0.7,
        }.get(edge_type, 0.3)

        suspicious_score = weight * edge_type_risk * score

        # Keep the highest score per neighbor
        neighbor_key = f"{neighbor_id}:{edge_type}"
        if neighbor_key not in edge_scores:
            edge_scores[neighbor_key] = (neighbor_id, edge_type, suspicious_score)
        else:
            existing_score = edge_scores[neighbor_key][2]
            if suspicious_score > existing_score:
                edge_scores[neighbor_key] = (neighbor_id, edge_type, suspicious_score)

    # Sort by suspiciousness and take top K
    sorted_edges = sorted(edge_scores.values(), key=lambda x: x[2], reverse=True)
    top_k = settings.default_top_k_neighbors
    top_neighbors = sorted_edges[:top_k]

    # Convert to protobuf messages
    result = [
        model_pb2.SuspiciousNeighbor(node_id=node_id, edge_type=edge_type, weight=score)
        for node_id, edge_type, score in top_neighbors
    ]

    return result
