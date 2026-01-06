"""Model registry for loading and caching models."""

from functools import lru_cache
from pathlib import Path

import torch

from fraud_model_serving.config import get_settings
from fraud_model_serving.logging import get_logger
from fraud_model_serving.metrics import model_cache_size, model_load_count
from fraud_model_serving.model.graphsage.infer import ModelInference, create_mock_model
from fraud_model_serving.model.graphsage.net import FraudDetectionModel

logger = get_logger(__name__)
settings = get_settings()


class ModelRegistry:
    """Registry for loading and caching models by version."""

    def __init__(self) -> None:
        """Initialize model registry."""
        self.settings = get_settings()
        self._cache: dict[str, ModelInference] = {}
        self._cache_order: list[str] = []

    def _get_checkpoint_path(self, model_version: str) -> Path:
        """Get checkpoint path for model version.

        Args:
            model_version: Model version identifier

        Returns:
            Path to model checkpoint
        """
        checkpoint_path = self.settings.model_dir / self.settings.model_checkpoint_pattern.format(
            version=model_version
        )

        if not checkpoint_path.exists():
            logger.warning(
                "Model checkpoint not found",
                model_version=model_version,
                checkpoint_path=str(checkpoint_path),
            )

        return checkpoint_path

    def _load_model(self, model_version: str) -> FraudDetectionModel:
        """Load model from checkpoint.

        Args:
            model_version: Model version identifier

        Returns:
            Loaded FraudDetectionModel

        Raises:
            RuntimeError: If model loading fails
        """
        checkpoint_path = self._get_checkpoint_path(model_version)

        if not checkpoint_path.exists():
            logger.warning(
                "Checkpoint not found, creating mock model",
                model_version=model_version,
            )
            model_load_count.labels(
                model_version=model_version, status="mock"
            ).inc()
            return create_mock_model()

        try:
            # Create model architecture
            model = FraudDetectionModel(
                in_channels=self.settings.feature_dim,
                hidden_channels=self.settings.graph_sage_hidden_channels,
                out_channels=self.settings.graph_sage_out_channels,
                mlp_hidden_dim=self.settings.mlp_hidden_dim,
                num_layers=self.settings.graph_sage_num_layers,
            )

            # Load checkpoint
            checkpoint = torch.load(checkpoint_path, map_location="cpu")
            state_dict = checkpoint.get("model_state_dict", checkpoint)
            model.load_state_dict(state_dict)
            model.eval()

            logger.info(
                "Model loaded successfully",
                model_version=model_version,
                checkpoint_path=str(checkpoint_path),
            )

            model_load_count.labels(
                model_version=model_version, status="success"
            ).inc()

            return model

        except Exception as e:
            logger.error(
                "Failed to load model",
                model_version=model_version,
                checkpoint_path=str(checkpoint_path),
                error=str(e),
            )
            model_load_count.labels(model_version=model_version, status="error").inc()
            raise RuntimeError(f"Failed to load model {model_version}: {e}") from e

    def get_model(self, model_version: str | None = None) -> ModelInference:
        """Get model inference handler for version.

        Args:
            model_version: Model version (uses default if None)

        Returns:
            ModelInference handler

        Raises:
            RuntimeError: If model loading fails
        """
        if model_version is None:
            model_version = self.settings.default_model_version

        # Check cache
        if model_version in self._cache:
            # Move to end of order (LRU)
            self._cache_order.remove(model_version)
            self._cache_order.append(model_version)
            logger.debug("Using cached model", model_version=model_version)
            return self._cache[model_version]

        # Load model
        logger.info("Loading model", model_version=model_version)
        model = self._load_model(model_version)
        inference = ModelInference(model, model_version)

        # Add to cache
        self._cache[model_version] = inference
        self._cache_order.append(model_version)

        # Evict oldest if cache is full
        if len(self._cache) > self.settings.max_cached_models:
            oldest = self._cache_order.pop(0)
            del self._cache[oldest]
            logger.info("Evicted model from cache", model_version=oldest)

        # Update cache size metric
        model_cache_size.observe(len(self._cache))

        return inference

    def warmup(self, model_version: str | None = None) -> None:
        """Warmup model by loading it into cache.

        Args:
            model_version: Model version to warmup (uses default if None)
        """
        if model_version is None:
            model_version = self.settings.default_model_version

        logger.info("Warming up model", model_version=model_version)
        self.get_model(model_version)
        logger.info("Model warmup complete", model_version=model_version)

    def clear_cache(self) -> None:
        """Clear model cache."""
        self._cache.clear()
        self._cache_order.clear()
        logger.info("Model cache cleared")


# Global registry instance
_registry: ModelRegistry | None = None


def get_registry() -> ModelRegistry:
    """Get global model registry instance (singleton)."""
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
    return _registry
