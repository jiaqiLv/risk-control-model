"""Tests for subgraph preprocessor."""

import pytest

from fraud_model_serving.grpc.generated import model_pb2
from fraud_model_serving.model.graphsage.preprocessor import SubgraphPreprocessor


@pytest.fixture
def preprocessor() -> SubgraphPreprocessor:
    """Create preprocessor fixture."""
    return SubgraphPreprocessor()


@pytest.fixture
def sample_subgraph() -> model_pb2.Subgraph:
    """Create sample subgraph for testing."""
    return model_pb2.Subgraph(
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
                event_time_ms=1704067200000,
                weight=1.0,
            ),
            model_pb2.Edge(
                src="user_123",
                dst="ip_789",
                edge_type="LOGIN_FROM",
                event_time_ms=1704067200000,
                weight=1.0,
            ),
        ],
        hop=2,
        neighbor_limit=100,
        snapshot_time_ms=1704067200000,
    )


@pytest.fixture
def sample_features() -> list[model_pb2.Feature]:
    """Create sample features for testing."""
    return [
        model_pb2.Feature(name="amount", value="150.0", dtype="float"),
        model_pb2.Feature(name="age_days", value="30", dtype="int"),
        model_pb2.Feature(name="is_new", value="true", dtype="bool"),
    ]


def test_preprocess_basic(preprocessor, sample_subgraph, sample_features):
    """Test basic preprocessing."""
    data, subject_idx = preprocessor.preprocess(
        subgraph=sample_subgraph,
        subject_id="user_123",
        features=sample_features,
    )

    assert data is not None
    assert data.num_nodes == 3
    assert data.num_nodes == 3
    assert subject_idx == 0
    assert data.x.shape[0] == 3


def test_node_index_mapping(preprocessor, sample_subgraph, sample_features):
    """Test node ID to index mapping."""
    data, subject_idx = preprocessor.preprocess(
        subgraph=sample_subgraph,
        subject_id="user_123",
        features=sample_features,
    )

    # Subject node should have index 0
    assert subject_idx == 0

    # Other nodes should have different indices
    assert data.num_nodes == 3


def test_edge_bidirectional(preprocessor, sample_subgraph, sample_features):
    """Test that edges are made bidirectional."""
    data, _ = preprocessor.preprocess(
        subgraph=sample_subgraph,
        subject_id="user_123",
        features=sample_features,
    )

    # 2 edges * 2 directions = 4 edge indices
    assert data.edge_index.shape[1] == 4


def test_feature_parsing(preprocessor):
    """Test feature value parsing."""
    # Test float
    f_float = model_pb2.Feature(name="f1", value="150.5", dtype="float")
    assert preprocessor._parse_feature_value(f_float) == 150.5

    # Test int
    f_int = model_pb2.Feature(name="f2", value="42", dtype="int")
    assert preprocessor._parse_feature_value(f_int) == 42.0

    # Test bool
    f_bool = model_pb2.Feature(name="f3", value="true", dtype="bool")
    assert preprocessor._parse_feature_value(f_bool) == 1.0

    f_bool_false = model_pb2.Feature(name="f4", value="false", dtype="bool")
    assert preprocessor._parse_feature_value(f_bool_false) == 0.0


def test_minimal_subgraph(preprocessor):
    """Test preprocessing of minimal subgraph with only subject node."""
    subgraph = model_pb2.Subgraph(
        nodes=[model_pb2.Node(node_id="user_123", node_type="USER")],
        edges=[],
        hop=0,
        neighbor_limit=0,
        snapshot_time_ms=1704067200000,
    )

    features = [
        model_pb2.Feature(name="amount", value="100.0", dtype="float"),
    ]

    data, subject_idx = preprocessor.preprocess(
        subgraph=subgraph,
        subject_id="user_123",
        features=features,
    )

    assert data.num_nodes == 1
    assert subject_idx == 0
    # Should have self-loop
    assert data.edge_index.shape[1] >= 1
