"""Preprocessor to convert gRPC Subgraph to PyG Data object."""

from collections import defaultdict

import numpy as np
import torch
from torch_geometric.data import Data

from fraud_model_serving.config import get_settings
from fraud_model_serving.grpc.generated import model_pb2
from fraud_model_serving.logging import get_logger
from fraud_model_serving.utils.hashing import NodeIndexMap

logger = get_logger(__name__)
settings = get_settings()


class SubgraphPreprocessor:
    """Preprocess subgraph and features into PyG Data object."""

    def __init__(self) -> None:
        """Initialize preprocessor."""
        self.settings = get_settings()

        # Node type embeddings (simple lookup)
        self._node_types: dict[str, int] = {}
        self._next_node_type_idx = 0

    def _get_node_type_idx(self, node_type: str) -> int:
        """Get or create index for node type."""
        if node_type not in self._node_types:
            self._node_types[node_type] = self._next_node_type_idx
            self._next_node_type_idx += 1
        return self._node_types[node_type]

    def _parse_feature_value(self, feature: model_pb2.Feature) -> float:
        """Parse feature value to float based on dtype.

        Args:
            feature: Feature message

        Returns:
            Float value
        """
        dtype = feature.dtype.lower()
        value = feature.value

        try:
            if dtype == "float":
                return float(value)
            elif dtype == "int":
                return float(int(value))
            elif dtype == "bool":
                return 1.0 if value.lower() in ("true", "1", "yes") else 0.0
            elif dtype == "string":
                # Hash string to float
                hash_val = hash(value) % 1000
                return float(hash_val) / 1000.0
            else:
                logger.warning(f"Unknown feature dtype: {dtype}, using 0.0")
                return 0.0
        except (ValueError, TypeError) as e:
            logger.warning(f"Failed to parse feature {feature.name}: {e}, using 0.0")
            return 0.0

    def _build_feature_dict(
        self, features: list[model_pb2.Feature]
    ) -> dict[str, float]:
        """Build feature dictionary from feature list.

        Args:
            features: List of Feature messages

        Returns:
            Dictionary mapping feature name to float value
        """
        feature_dict = {}
        for feature in features:
            value = self._parse_feature_value(feature)
            feature_dict[feature.name] = value
        return feature_dict

    def _build_node_features(
        self,
        subgraph: model_pb2.Subgraph,
        subject_id: str,
        feature_dict: dict[str, float],
        node_map: NodeIndexMap,
    ) -> torch.Tensor:
        """Build node feature matrix.

        Args:
            subgraph: Subgraph message
            subject_id: Subject (target) node ID
            feature_dict: Dictionary of features for subject node
            node_map: Node ID to index mapping

        Returns:
            Node feature tensor of shape (num_nodes, feature_dim)
        """
        num_nodes = node_map.size()
        feature_dim = self.settings.feature_dim

        # Initialize feature matrix with zeros
        x = torch.zeros((num_nodes, feature_dim), dtype=torch.float32)

        # Get subject node index
        subject_idx = node_map.get_index(subject_id)
        if subject_idx is None:
            logger.error(f"Subject node {subject_id} not found in node_map")
            return x

        # Build feature vector for subject node
        feature_values = list(feature_dict.values())
        num_features = min(len(feature_values), feature_dim)

        # Fill features (truncate or pad)
        if num_features > 0:
            x[subject_idx, :num_features] = torch.tensor(
                feature_values[:num_features], dtype=torch.float32
            )

        # Add node type embedding for all nodes
        type_embedding_dim = self.settings.node_type_embedding_dim
        for node in subgraph.nodes:
            node_idx = node_map.get_index(node.node_id)
            if node_idx is not None:
                node_type_idx = self._get_node_type_idx(node.node_type)

                # One-hot encode node type
                type_start = feature_dim - type_embedding_dim
                if node_type_idx < type_embedding_dim:
                    x[node_idx, type_start + node_type_idx] = 1.0

        return x

    def _build_edge_index(
        self,
        subgraph: model_pb2.Subgraph,
        node_map: NodeIndexMap,
    ) -> torch.Tensor:
        """Build edge index tensor for PyG.

        Args:
            subgraph: Subgraph message
            node_map: Node ID to index mapping

        Returns:
            Edge index tensor of shape (2, num_edges * 2) for bidirectional edges
        """
        edge_list = []

        for edge in subgraph.edges:
            src_idx = node_map.get_index(edge.src)
            dst_idx = node_map.get_index(edge.dst)

            if src_idx is None or dst_idx is None:
                logger.warning(
                    f"Edge node not found: {edge.src} -> {edge.dst}, skipping edge"
                )
                continue

            # Add both directions (undirected/bidirectional)
            edge_list.append([src_idx, dst_idx])
            edge_list.append([dst_idx, src_idx])

        if not edge_list:
            # Self-loop for isolated nodes
            for i in range(node_map.size()):
                edge_list.append([i, i])

        edge_index = torch.tensor(edge_list, dtype=torch.long).t().contiguous()
        return edge_index

    def preprocess(
        self,
        subgraph: model_pb2.Subgraph,
        subject_id: str,
        features: list[model_pb2.Feature],
    ) -> tuple[Data, int]:
        """Preprocess subgraph to PyG Data object.

        Args:
            subgraph: Subgraph message
            subject_id: Subject (target) node ID
            features: List of feature messages

        Returns:
            Tuple of (PyG Data object, subject node index)
        """
        # Build node index mapping
        node_map = NodeIndexMap()
        for node in subgraph.nodes:
            node_map.get_or_create_index(node.node_id)

        # Build feature dictionary
        feature_dict = self._build_feature_dict(features)

        # Build node features
        x = self._build_node_features(subgraph, subject_id, feature_dict, node_map)

        # Build edge index
        edge_index = self._build_edge_index(subgraph, node_map)

        # Get subject node index
        subject_idx = node_map.get_index(subject_id)
        if subject_idx is None:
            raise ValueError(f"Subject node {subject_id} not found in node map")

        # Create PyG Data object
        data = Data(x=x, edge_index=edge_index)

        logger.debug(
            "Preprocessed subgraph",
            num_nodes=data.num_nodes,
            num_edges=data.num_edges,
            subject_idx=subject_idx,
            feature_dim=x.shape[1],
        )

        return data, subject_idx


# Global preprocessor instance
_preprocessor: SubgraphPreprocessor | None = None


def get_preprocessor() -> SubgraphPreprocessor:
    """Get global preprocessor instance (singleton)."""
    global _preprocessor
    if _preprocessor is None:
        _preprocessor = SubgraphPreprocessor()
    return _preprocessor
