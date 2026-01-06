"""gRPC interceptors for logging, timeout, and error mapping."""

import time
from typing import Callable, TypeVar

import grpc
from grpc import StatusCode

from fraud_model_serving.logging import get_logger
from fraud_model_serving.metrics import error_count, request_latency_ms

logger = get_logger(__name__)

T = TypeVar("T")


class LoggingInterceptor(grpc.ServerInterceptor):
    """Interceptor for logging gRPC requests and responses."""

    def __init__(self) -> None:
        """Initialize logging interceptor."""
        self.logger = logger

    def intercept_service(
        self,
        continuation: Callable[[grpc.HandlerCallDetails], grpc.RpcMethodHandler],
        handler_call_details: grpc.HandlerCallDetails,
    ) -> grpc.RpcMethodHandler:
        """Intercept gRPC call for logging.

        Args:
            continuation: Next interceptor or handler
            handler_call_details: Call details

        Returns:
            Handler response
        """
        method_name = handler_call_details.method.split("/")[-1]

        # Log request
        self.logger.info(
            "gRPC request received",
            method=method_name,
            invocation_metadata=dict(handler_call_details.invocation_metadata),
        )

        start_time = time.time()

        # Call next interceptor/handler
        try:
            response = continuation(handler_call_details)

            # Log success
            elapsed_ms = (time.time() - start_time) * 1000
            self.logger.debug(
                "gRPC request completed",
                method=method_name,
                elapsed_ms=elapsed_ms,
            )

            return response

        except Exception as e:
            # Log error
            elapsed_ms = (time.time() - start_time) * 1000
            self.logger.error(
                "gRPC request failed",
                method=method_name,
                elapsed_ms=elapsed_ms,
                error=str(e),
            )
            raise


class ErrorMappingInterceptor(grpc.ServerInterceptor):
    """Interceptor for mapping exceptions to gRPC status codes."""

    def intercept_service(
        self,
        continuation: Callable[[grpc.HandlerCallDetails], grpc.RpcMethodHandler],
        handler_call_details: grpc.HandlerCallDetails,
    ) -> grpc.RpcMethodHandler:
        """Intercept gRPC call for error mapping.

        Args:
            continuation: Next interceptor or handler
            handler_call_details: Call details

        Returns:
            Handler response

        Raises:
            grpc.RpcError: Mapped from exceptions
        """
        method_name = handler_call_details.method.split("/")[-1]

        try:
            return continuation(handler_call_details)

        except grpc.RpcError:
            # Already a gRPC error, re-raise
            raise

        except ValueError as e:
            # Map validation errors to INVALID_ARGUMENT
            error_count.labels(error_type="invalid_argument").inc()
            logger.warning(
                "Invalid argument error",
                method=method_name,
                error=str(e),
            )
            raise grpc.RpcError(
                grpc StatusCode.INVALID_ARGUMENT,
                str(e),
            )

        except KeyError as e:
            # Map key errors to NOT_FOUND
            error_count.labels(error_type="not_found").inc()
            logger.warning(
                "Not found error",
                method=method_name,
                error=str(e),
            )
            raise grpc.RpcError(
                grpc.StatusCode.NOT_FOUND,
                str(e),
            )

        except TimeoutError as e:
            # Map timeout errors to DEADLINE_EXCEEDED
            error_count.labels(error_type="deadline_exceeded").inc()
            logger.warning(
                "Deadline exceeded",
                method=method_name,
                error=str(e),
            )
            raise grpc.RpcError(
                grpc.StatusCode.DEADLINE_EXCEEDED,
                str(e),
            )

        except Exception as e:
            # Map all other errors to INTERNAL
            error_count.labels(error_type="internal").inc()
            logger.exception(
                "Internal error",
                method=method_name,
                error=str(e),
            )
            raise grpc.RpcError(
                grpc.StatusCode.INTERNAL,
                "Internal server error",
            )


class MetricsInterceptor(grpc.ServerInterceptor):
    """Interceptor for collecting Prometheus metrics."""

    def __init__(self) -> None:
        """Initialize metrics interceptor."""
        self.logger = logger

    def intercept_service(
        self,
        continuation: Callable[[grpc.HandlerCallDetails], grpc.RpcMethodHandler],
        handler_call_details: grpc.HandlerCallDetails,
    ) -> grpc.RpcMethodHandler:
        """Intercept gRPC call for metrics.

        Args:
            continuation: Next interceptor or handler
            handler_call_details: Call details

        Returns:
            Handler response
        """
        start_time = time.time()

        try:
            response = continuation(handler_call_details)
            elapsed_ms = (time.time() - start_time) * 1000

            # Record latency (model_version will be added in server)
            request_latency_ms.labels(model_version="unknown").observe(elapsed_ms)

            return response

        except Exception:
            elapsed_ms = (time.time() - start_time) * 1000
            request_latency_ms.labels(model_version="unknown").observe(elapsed_ms)
            raise
