"""gRPC server implementation for ModelServing service."""

import time
from concurrent import futures

import grpc
from fraud_model_serving.grpc.generated import model_pb2, model_pb2_grpc
from fraud_model_serving.logging import get_logger
from fraud_model_serving.metrics import (
    explanation_request_count,
    request_count,
    score_distribution,
    subgraph_size_edges,
    subgraph_size_nodes,
)
from fraud_model_serving.model.explain.simple import explain_prediction
from fraud_model_serving.model.registry import get_registry
from fraud_model_serving.utils.time import current_time_ms
from fraud_model_serving.utils.validation import ValidationError, validate_batch_request, validate_predict_request

logger = get_logger(__name__)


class ModelServingServicer(model_pb2_grpc.ModelServingServicer):
    """gRPC service for fraud detection model serving."""

    def __init__(self) -> None:
        """Initialize servicer."""
        self.registry = get_registry()
        self.logger = logger

    def Predict(
        self, request: model_pb2.PredictRequest, context: grpc.ServicerContext
    ) -> model_pb2.PredictResponse:
        """Handle single prediction request.

        Args:
            request: PredictRequest message
            context: gRPC context

        Returns:
            PredictResponse message
        """
        start_ms = current_time_ms()

        try:
            # Validate request
            validate_predict_request(request)

            # Record subgraph metrics
            subgraph_size_nodes.observe(len(request.subgraph.nodes))
            subgraph_size_edges.observe(len(request.subgraph.edges))

            # Get model
            model_inference = self.registry.get_model(request.model_version)

            # Run prediction
            score, decision = model_inference.predict(request)

            # Record score metric
            score_distribution.labels(model_version=request.model_version).observe(
                score
            )

            # Record request count
            request_count.labels(
                model_version=request.model_version,
                decision=model_pb2.PredictResponse.Decision.Name(decision),
            ).inc()

            # Generate explanation if requested
            explain_msg = None
            if request.need_explain:
                explanation_request_count.labels(
                    model_version=request.model_version
                ).inc()
                explain_msg = explain_prediction(request, score)

            # Calculate latency
            latency_ms = current_time_ms() - start_ms

            # Build response
            response = model_pb2.PredictResponse(
                request_id=request.request_id,
                score=score,
                threshold=model_inference.get_threshold(),
                decision=decision,
                model_version=request.model_version,
                feature_version=request.feature_version,
                model_latency_ms=latency_ms,
            )

            if explain_msg is not None:
                response.explain.CopyFrom(explain_msg)

            self.logger.info(
                "Prediction completed",
                request_id=request.request_id,
                model_version=request.model_version,
                score=score,
                decision=model_pb2.PredictResponse.Decision.Name(decision),
                latency_ms=latency_ms,
                num_nodes=len(request.subgraph.nodes),
                num_edges=len(request.subgraph.edges),
            )

            return response

        except ValidationError as e:
            self.logger.warning(
                "Validation error",
                request_id=request.request_id,
                error=e.message,
            )
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details(e.message)
            return model_pb2.PredictResponse()

        except Exception as e:
            self.logger.exception(
                "Prediction failed",
                request_id=request.request_id,
                error=str(e),
            )
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details("Internal server error")
            return model_pb2.PredictResponse()

    def BatchPredict(
        self,
        request: model_pb2.BatchPredictRequest,
        context: grpc.ServicerContext,
    ) -> model_pb2.BatchPredictResponse:
        """Handle batch prediction request.

        Args:
            request: BatchPredictRequest message
            context: gRPC context

        Returns:
            BatchPredictResponse message
        """
        start_ms = current_time_ms()

        try:
            # Validate batch request
            validate_batch_request(request)

            self.logger.info(
                "Batch prediction started",
                num_requests=len(request.requests),
            )

            # Process each request
            responses = []
            for idx, predict_request in enumerate(request.requests):
                try:
                    # Use Predict method for each request
                    response = self.Predict(predict_request, context)
                    if context.code() != grpc.StatusCode.OK:
                        # If Predict failed, create error response
                        response = model_pb2.PredictResponse(
                            request_id=predict_request.request_id,
                        )
                    responses.append(response)

                except Exception as e:
                    self.logger.error(
                        "Batch item failed",
                        index=idx,
                        request_id=predict_request.request_id,
                        error=str(e),
                    )
                    # Add error response
                    responses.append(
                        model_pb2.PredictResponse(request_id=predict_request.request_id)
                    )

            latency_ms = current_time_ms() - start_ms

            self.logger.info(
                "Batch prediction completed",
                num_requests=len(request.requests),
                latency_ms=latency_ms,
            )

            return model_pb2.BatchPredictResponse(responses=responses)

        except ValidationError as e:
            self.logger.warning(
                "Batch validation error",
                error=e.message,
            )
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details(e.message)
            return model_pb2.BatchPredictResponse()

        except Exception as e:
            self.logger.exception(
                "Batch prediction failed",
                error=str(e),
            )
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details("Internal server error")
            return model_pb2.BatchPredictResponse()


def create_grpc_server(
    grpc_port: int,
    max_workers: int = 10,
) -> grpc.Server:
    """Create and configure gRPC server.

    Args:
        grpc_port: Port to listen on
        max_workers: Maximum number of worker threads

    Returns:
        Configured gRPC server
    """
    # Import interceptors
    from fraud_model_serving.grpc.interceptors import (
        ErrorMappingInterceptor,
        LoggingInterceptor,
        MetricsInterceptor,
    )

    # Create thread pool
    thread_pool = futures.ThreadPoolExecutor(max_workers=max_workers)

    # Create interceptors
    # Note: grpcio executes interceptors in reverse order
    logging_interceptor = LoggingInterceptor()
    metrics_interceptor = MetricsInterceptor()
    error_mapping_interceptor = ErrorMappingInterceptor()

    # Create server with interceptors
    # Interceptors are applied in reverse order, so we pass them in reverse
    server = grpc.server(
        thread_pool,
        interceptors=[
            error_mapping_interceptor,  # Applied last (outermost)
            metrics_interceptor,        # Applied middle
            logging_interceptor,        # Applied first (innermost)
        ],
    )

    # Add servicer
    servicer = ModelServingServicer()
    model_pb2_grpc.add_ModelServingServicer_to_server(servicer, server)

    # Listen on port
    server.add_insecure_port(f"[::]:{grpc_port}")

    logger.info(
        "gRPC server created",
        port=grpc_port,
        max_workers=max_workers,
    )

    return server
