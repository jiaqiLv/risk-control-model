"""Request validation utilities."""

from fraud_model_serving.grpc.generated import model_pb2
from fraud_model_serving.logging import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    """Raised when request validation fails."""

    def __init__(self, message: str, field: str | None = None) -> None:
        """Initialize validation error.

        Args:
            message: Error message
            field: Field that caused the error (optional)
        """
        self.message = message
        self.field = field
        super().__init__(message)


def validate_predict_request(request: model_pb2.PredictRequest) -> None:
    """Validate PredictRequest.

    Args:
        request: gRPC PredictRequest message

    Raises:
        ValidationError: If validation fails
    """
    # Validate required fields
    if not request.request_id:
        raise ValidationError("request_id is required", "request_id")

    if not request.model_version:
        raise ValidationError("model_version is required", "model_version")

    # Validate subject
    if not request.subject.subject_type:
        raise ValidationError("subject.subject_type is required", "subject.subject_type")

    if not request.subject.subject_id:
        raise ValidationError("subject.subject_id is required", "subject.subject_id")

    # Validate subgraph
    subgraph = request.subgraph
    if not subgraph:
        raise ValidationError("subgraph is required", "subgraph")

    if len(subgraph.nodes) == 0:
        raise ValidationError("subgraph must contain at least one node", "subgraph.nodes")

    # Check if subject node exists in subgraph
    node_ids = {node.node_id for node in subgraph.nodes}
    if request.subject.subject_id not in node_ids:
        logger.warning(
            "subject_id not found in subgraph nodes",
            request_id=request.request_id,
            subject_id=request.subject.subject_id,
            node_ids=list(node_ids),
        )

    # Validate edges (can be empty for minimal subgraph)
    for edge in subgraph.edges:
        if not edge.src:
            raise ValidationError("edge.src is required", "subgraph.edges.src")
        if not edge.dst:
            raise ValidationError("edge.dst is required", "subgraph.edges.dst")
        if not edge.edge_type:
            raise ValidationError("edge_type is required", "subgraph.edges.edge_type")

        # Check if edge nodes exist
        if edge.src not in node_ids:
            logger.warning(
                "edge src node not in subgraph nodes",
                request_id=request.request_id,
                src=edge.src,
            )
        if edge.dst not in node_ids:
            logger.warning(
                "edge dst node not in subgraph nodes",
                request_id=request.request_id,
                dst=edge.dst,
            )

    # Validate features (can be empty)
    for feature in request.features:
        if not feature.name:
            raise ValidationError("feature.name is required", "features.name")
        if feature.value is None:
            raise ValidationError("feature.value is required", "features.value")
        if not feature.dtype:
            raise ValidationError("feature.dtype is required", "features.dtype")

    # Validate timeout
    if request.timeout_ms < 0:
        raise ValidationError("timeout_ms must be non-negative", "timeout_ms")

    logger.info(
        "Request validation passed",
        request_id=request.request_id,
        num_nodes=len(subgraph.nodes),
        num_edges=len(subgraph.edges),
        num_features=len(request.features),
    )


def validate_batch_request(request: model_pb2.BatchPredictRequest) -> None:
    """Validate BatchPredictRequest.

    Args:
        request: gRPC BatchPredictRequest message

    Raises:
        ValidationError: If validation fails
    """
    if len(request.requests) == 0:
        raise ValidationError("Batch request must contain at least one request")

    for idx, req in enumerate(request.requests):
        try:
            validate_predict_request(req)
        except ValidationError as e:
            raise ValidationError(
                f"Request at index {idx} failed validation: {e.message}",
                f"requests[{idx}].{e.field}" if e.field else f"requests[{idx}]",
            )
