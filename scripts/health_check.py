#!/usr/bin/env python3
"""Simple health check HTTP server."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
import sys


class HealthCheckHandler(BaseHTTPRequestHandler):
    """Handle health check requests."""

    def do_GET(self):
        """Handle GET request."""
        if self.path == "/health" or self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            response = json.dumps({"status": "healthy"}).encode()
            self.wfile.write(response)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        """Suppress logging."""
        pass


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Threaded HTTP server."""


def main():
    """Start health check server."""
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000

    server = ThreadedHTTPServer(("0.0.0.0", port), HealthCheckHandler)
    print(f"Health check server running on port {port}")
    print(f"Health endpoint: http://localhost:{port}/health")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()
