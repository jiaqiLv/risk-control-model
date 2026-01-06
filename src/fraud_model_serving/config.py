"""Configuration management for fraud model serving."""

import os
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server settings
    grpc_port: int = Field(default=50051, description="gRPC server port")
    metrics_port: int = Field(default=8000, description="Prometheus metrics HTTP port")
    max_workers: int = Field(default=10, description="Maximum number of gRPC workers")
    request_timeout_ms: int = Field(
        default=30000, description="Default request timeout in milliseconds"
    )

    # Model settings
    model_dir: Path = Field(
        default=Path("models"), description="Directory containing model checkpoints"
    )
    default_model_version: str = Field(
        default="v1", description="Default model version"
    )
    model_checkpoint_pattern: str = Field(
        default="graphsage_{version}.pth",
        description="Pattern for model checkpoint filenames",
    )
    max_cached_models: int = Field(
        default=5, description="Maximum number of models to cache in memory"
    )

    # Thresholds
    default_reject_threshold: float = Field(
        default=0.85, description="Default threshold for REJECT decision"
    )
    default_review_threshold: float = Field(
        default=0.70, description="Default threshold for REVIEW decision"
    )

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO", description="Logging level"
    )
    log_format: Literal["json", "console"] = Field(
        default="json", description="Log output format"
    )

    # GraphSAGE model parameters
    graph_sage_num_layers: int = Field(default=2, description="Number of GraphSAGE layers")
    graph_sage_hidden_channels: int = Field(
        default=64, description="GraphSAGE hidden channels"
    )
    graph_sage_out_channels: int = Field(
        default=32, description="GraphSAGE output channels"
    )

    # MLP parameters
    mlp_hidden_dim: int = Field(default=16, description="MLP hidden layer dimension")

    # Feature settings
    max_features: int = Field(
        default=100, description="Maximum number of features per request"
    )
    feature_dim: int = Field(
        default=64, description="Dimension of feature embeddings"
    )

    # Node type embedding
    node_type_embedding_dim: int = Field(
        default=16, description="Dimension of node type embeddings"
    )

    # Explanation settings
    default_top_k_features: int = Field(
        default=5, description="Number of top features to return in explanations"
    )
    default_top_k_neighbors: int = Field(
        default=5, description="Number of suspicious neighbors to return in explanations"
    )

    # Validation settings
    max_nodes: int = Field(
        default=1000, description="Maximum number of nodes in subgraph"
    )
    max_edges: int = Field(
        default=5000, description="Maximum number of edges in subgraph"
    )
    max_hops: int = Field(default=5, description="Maximum number of hops in subgraph")

    @property
    def model_checkpoint_path(self) -> Path:
        """Get path to model checkpoint for given version."""
        return self.model_dir / self.model_checkpoint_pattern.format(version=self.default_model_version)


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get global settings instance (singleton)."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment."""
    global _settings
    _settings = Settings()
    return _settings
