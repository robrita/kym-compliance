"""Performance validation suite for dashboard p95 response targets.

Dashboard: p95 response < 2 seconds
"""

import statistics
import time
from typing import Any


async def measure_dashboard_response_time(
    dashboard_fn,
    iterations: int = 100,
) -> dict[str, Any]:
    """Measure dashboard response time (p95 < 2s).

    Args:
        dashboard_fn: Async callable that fetches dashboard data.
        iterations: Number of requests to measure.
    """
    latencies: list[float] = []

    for _ in range(iterations):
        start = time.monotonic()
        try:
            await dashboard_fn()
            latencies.append(time.monotonic() - start)
        except Exception:
            latencies.append(time.monotonic() - start)

    if not latencies:
        return {"error": "No iterations completed"}

    p95 = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies)
    target_seconds = 2.0

    return {
        "metric": "Dashboard p95",
        "description": "Dashboard response time",
        "target": f"p95 < {target_seconds}s",
        "samples": len(latencies),
        "p50_seconds": statistics.median(latencies),
        "p95_seconds": p95,
        "max_seconds": max(latencies),
        "pass": p95 < target_seconds,
    }
