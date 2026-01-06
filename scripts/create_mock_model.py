#!/usr/bin/env python3
"""Create a mock GraphSAGE model for testing.

This script creates a simple mock model checkpoint that can be used
for testing the service without needing a trained model.
"""

import torch
from pathlib import Path

# Add src to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fraud_model_serving.config import get_settings
from fraud_model_serving.model.graphsage.net import FraudDetectionModel

settings = get_settings()


def create_mock_model(
    output_path: str | None = None,
    model_version: str = "v1",
) -> None:
    """Create a mock model checkpoint.

    Args:
        output_path: Output path for checkpoint (defaults to models/graphsage_{version}.pth)
        model_version: Model version identifier
    """
    if output_path is None:
        output_path = str(settings.model_dir / f"graphsage_{model_version}.pth")

    # Create model directory if needed
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Create model
    model = FraudDetectionModel(
        in_channels=settings.feature_dim,
        hidden_channels=settings.graph_sage_hidden_channels,
        out_channels=settings.graph_sage_out_channels,
        mlp_hidden_dim=settings.mlp_hidden_dim,
        num_layers=settings.graph_sage_num_layers,
    )

    # Save checkpoint
    checkpoint = {
        "model_state_dict": model.state_dict(),
        "model_version": model_version,
        "config": {
            "in_channels": settings.feature_dim,
            "hidden_channels": settings.graph_sage_hidden_channels,
            "out_channels": settings.graph_sage_out_channels,
            "mlp_hidden_dim": settings.mlp_hidden_dim,
            "num_layers": settings.graph_sage_num_layers,
        },
    }

    torch.save(checkpoint, output_path)

    print(f"Mock model created: {output_path}")
    print(f"  Model version: {model_version}")
    print(f"  Parameters: {sum(p.numel() for p in model.parameters()):,}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Create mock model for testing")
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Output path for checkpoint",
    )
    parser.add_argument(
        "--version",
        "-v",
        type=str,
        default="v1",
        help="Model version",
    )

    args = parser.parse_args()

    create_mock_model(args.output, args.version)
