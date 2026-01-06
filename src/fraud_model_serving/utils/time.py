"""Time utilities."""

import time


def current_time_ms() -> int:
    """Get current time in milliseconds."""
    return int(time.time() * 1000)


def elapsed_ms(start_ms: int) -> int:
    """Calculate elapsed milliseconds from start time."""
    return current_time_ms() - start_ms
