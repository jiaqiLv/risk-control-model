"""Inference logic for GraphSAGE model."""

import torch

from fraud_model_serving.config import get_settings
from fraud_model_serving.grpc.generated import model_pb2
from fraud_model_serving.logging import get_logger
from fraud_model_serving.model.graphsage.net import FraudDetectionModel
from fraud_model_serving.model.graphsage.preprocessor import get_preprocessor

logger = get_logger(__name__)
settings = get_settings()


class ModelInference:
    """Handle model inference for fraud detection."""

    def __init__(self, model: FraudDetectionModel, model_version: str) -> None:
        """Initialize inference handler.

        Args:
            model: Loaded FraudDetectionModel
            model_version: Model version identifier
        """
        self.model = model
        self.model_version = model_version
        self.model.eval()
        self.preprocessor = get_preprocessor()

        # Get thresholds
        self.reject_threshold = settings.default_reject_threshold
        self.review_threshold = settings.default_review_threshold

    @torch.no_grad()
    def predict(
        self,
        request: model_pb2.PredictRequest,
    ) -> tuple[float, model_pb2.PredictResponse.Decision]:
        """Run prediction on a single request.

        Args:
            request: PredictRequest message

        Returns:
            Tuple of (fraud_score, decision)
        """
        # Preprocess subgraph
        try:
            data, subject_idx = self.preprocessor.preprocess(
                subgraph=request.subgraph,
                subject_id=request.subject.subject_id,
                features=list(request.features),
            )
        except Exception as e:
            logger.error(
                "Preprocessing failed",
                request_id=request.request_id,
                error=str(e),
            )
            raise

        # Run model inference
        device = next(self.model.parameters()).device
        data = data.to(device)

        score_tensor = self.model(data.x, data.edge_index, subject_idx)
        score = score_tensor.item()

        # Determine decision
        if score >= self.reject_threshold:
            decision = model_pb2.PredictResponse.Decision.REJECT
        elif score >= self.review_threshold:
            decision = model_pb2.PredictResponse.Decision.REVIEW
        else:
            decision = model_pb2.PredictResponse.Decision.ALLOW

        logger.debug(
            "Prediction complete",
            request_id=request.request_id,
            score=score,
            decision=model_pb2.PredictResponse.Decision.Name(decision),
            threshold=self.reject_threshold,
        )

        return score, decision

    def get_threshold(self) -> float:
        """Get the threshold used for decision making.

        Returns:
            Threshold value
        """
        return self.reject_threshold


def create_mock_model() -> FraudDetectionModel:
    """Create a mock model for testing.

    Returns:
        Untrained FraudDetectionModel

    Note:
        This is a simple mock for testing. In production, load from checkpoint.
    """
    model = FraudDetectionModel(
        in_channels=settings.feature_dim,
        hidden_channels=settings.graph_sage_hidden_channels,
        out_channels=settings.graph_sage_out_channels,
        mlp_hidden_dim=settings.mlp_hidden_dim,
        num_layers=settings.graph_sage_num_layers,
    )
    return model
