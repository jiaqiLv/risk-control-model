"""Tests for model registry."""

from pathlib import Path

import pytest
import torch

from fraud_model_serving.config import reload_settings
from fraud_model_serving.model.graphsage.infer import ModelInference, create_mock_model
from fraud_model_serving.model.registry import ModelRegistry


@pytest.fixture
def registry(tmp_path: Path) -> ModelRegistry:
    """Create registry with temporary model directory."""
    # Update settings to use tmp_path
    from fraud_model_serving import config

    original_model_dir = config.settings.model_dir
    config.settings.model_dir = tmp_path

    registry = ModelRegistry()

    yield registry

    # Restore settings
    config.settings.model_dir = original_model_dir


def test_create_mock_model():
    """Test mock model creation."""
    model = create_mock_model()
    assert model is not None
    assert isinstance(model, ModelInference.model.__class__).__bases__[0].__name__ == "Module"


def test_registry_get_model_creates_mock(registry):
    """Test that registry creates mock model when checkpoint doesn't exist."""
    inference = registry.get_model("nonexistent_version")

    assert inference is not None
    assert inference.model_version == "nonexistent_version"


def test_registry_caches_model(registry):
    """Test that registry caches models."""
    # Get model twice
    inference1 = registry.get_model("v1")
    inference2 = registry.get_model("v1")

    # Should be the same instance
    assert inference1 is inference2


def test_registry_eviction(tmp_path: Path):
    """Test LRU cache eviction."""
    # Create registry with max 2 cached models
    from fraud_model_serving import config

    original_max = config.settings.max_cached_models
    config.settings.max_cached_models = 2

    registry = ModelRegistry()

    # Load 3 models
    registry.get_model("v1")
    registry.get_model("v2")
    registry.get_model("v3")

    # v1 should be evicted
    assert "v1" not in registry._cache
    assert "v2" in registry._cache
    assert "v3" in registry._cache

    # Restore settings
    config.settings.max_cached_models = original_max


def test_warmup(registry):
    """Test model warmup."""
    registry.warmup("v1")

    # Model should be in cache
    assert "v1" in registry._cache


def test_clear_cache(registry):
    """Test cache clearing."""
    registry.get_model("v1")
    registry.get_model("v2")

    assert len(registry._cache) == 2

    registry.clear_cache()

    assert len(registry._cache) == 0


def test_get_model_without_version(registry):
    """Test get_model without version uses default."""
    inference = registry.get_model(None)

    assert inference is not None
    # Should use default version
    from fraud_model_serving.config import get_settings
    assert inference.model_version == get_settings().default_model_version
