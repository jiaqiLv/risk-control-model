"""Prometheus metrics for fraud model serving."""

from prometheus_client import Counter, Histogram, Summary
from prometheus_client.registry import CollectorRegistry

# Global registry
_registry = CollectorRegistry()

# Request metrics
request_count = Counter(
    "fraud_model_request_count",
    "Total number of prediction requests",
    ["model_version", "decision"],
    registry=_registry,
)

request_latency_ms = Histogram(
    "fraud_model_request_latency_ms",
    "Request latency in milliseconds",
    ["model_version"],
    buckets=(1, 5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000),
    registry=_registry,
)

# Error metrics
error_count = Counter(
    "fraud_model_error_count",
    "Total number of errors",
    ["error_type"],
    registry=_registry,
)

# Score distribution
score_distribution = Summary(
    "fraud_model_score",
    "Fraud score distribution",
    ["model_version"],
    registry=_registry,
)

# Model-specific metrics
model_load_count = Counter(
    "fraud_model_load_count",
    "Total number of model loads",
    ["model_version", "status"],
    registry=_registry,
)

model_cache_size = Summary(
    "fraud_model_cache_size",
    "Number of models currently cached",
    registry=_registry,
)

# Subgraph metrics
subgraph_size_nodes = Summary(
    "fraud_model_subgraph_nodes",
    "Number of nodes in subgraph",
    registry=_registry,
)

subgraph_size_edges = Summary(
    "fraud_model_subgraph_edges",
    "Number of edges in subgraph",
    registry=_registry,
)

# Explanation metrics
explanation_request_count = Counter(
    "fraud_model_explanation_request_count",
    "Total number of explanation requests",
    ["model_version"],
    registry=_registry,
)
