"""Main entry point for fraud model serving service."""

import signal
import sys

import grpc
from prometheus_client import start_http_server
from prometheus_client.exposition import ThreadingWSGIServer

from fraud_model_serving.config import get_settings
from fraud_model_serving.grpc.server import create_grpc_server
from fraud_model_serving.logging import get_logger, setup_logging
from fraud_model_serving.model.registry import get_registry

# Setup logging
setup_logging()
logger = get_logger(__name__)
settings = get_settings()


class FraudModelServing:
    """Main service application."""

    def __init__(self) -> None:
        """Initialize service."""
        self.grpc_server: grpc.Server | None = None
        self.metrics_server: ThreadingWSGIServer | None = None
        self.settings = get_settings()
        self.registry = get_registry()

    def start(self) -> None:
        """Start the service."""
        logger.info(
            "Starting fraud model serving service",
            grpc_port=self.settings.grpc_port,
            metrics_port=self.settings.metrics_port,
            model_version=self.settings.default_model_version,
        )

        # Start metrics server
        try:
            self.metrics_server = start_http_server(self.settings.metrics_port)
            logger.info(
                "Metrics server started",
                port=self.settings.metrics_port,
            )
        except Exception as e:
            logger.error("Failed to start metrics server", error=str(e))
            raise

        # Warmup model
        try:
            self.registry.warmup(self.settings.default_model_version)
            logger.info("Model warmup complete")
        except Exception as e:
            logger.warning("Model warmup failed, will load on first request", error=str(e))

        # Create and start gRPC server
        try:
            self.grpc_server = create_grpc_server(
                grpc_port=self.settings.grpc_port,
                max_workers=self.settings.max_workers,
            )
            self.grpc_server.start()
            logger.info("gRPC server started", port=self.settings.grpc_port)
        except Exception as e:
            logger.error("Failed to start gRPC server", error=str(e))
            raise

        logger.info("Service started successfully")

    def stop(self, signum: int | None = None, frame=None) -> None:
        """Stop the service.

        Args:
            signum: Signal number (optional)
            frame: Current stack frame (optional)
        """
        logger.info("Stopping service...")

        if self.grpc_server:
            logger.info("Stopping gRPC server...")
            self.grpc_server.stop(grace=5)
            logger.info("gRPC server stopped")

        if self.metrics_server:
            logger.info("Stopping metrics server...")
            self.metrics_server.shutdown()
            logger.info("Metrics server stopped")

        logger.info("Service stopped")

    def wait(self) -> None:
        """Wait for service to be terminated."""
        if self.grpc_server:
            self.grpc_server.wait_for_termination()


def main() -> int:
    """Main entry point.

    Returns:
        Exit code (0 for success, 1 for error)
    """
    service = FraudModelServing()

    # Setup signal handlers
    def signal_handler(signum: int, frame) -> None:
        """Handle shutdown signals."""
        logger.info("Received signal", signum=signum)
        service.stop(signum, frame)
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Start service
    try:
        service.start()
        service.wait()
        return 0

    except Exception as e:
        logger.exception("Service failed", error=str(e))
        service.stop()
        return 1


if __name__ == "__main__":
    sys.exit(main())
