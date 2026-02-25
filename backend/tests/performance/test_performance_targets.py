"""Performance validation suite for SC-002, SC-005, and dashboard p95 targets.

SC-002: 99% of Partner DB syncs within 5 minutes of approval
SC-005: 95% of submission confirmations within 1 minute
Dashboard: p95 response < 2 seconds
"""

import statistics
import time
from typing import Any


async def measure_partner_db_sync_latency(
    complete_fn,
    case_ids: list[str],
    merchant_ids: list[str],
) -> dict[str, Any]:
    """Measure Partner DB sync latency (SC-002: 99% within 5 min).

    Args:
        complete_fn: Async callable that completes a case - complete_fn(case_id, merchant_id).
        case_ids: List of approved case IDs to complete.
        merchant_ids: Corresponding merchant IDs.
    """
    latencies: list[float] = []
    failures = 0

    for case_id, merchant_id in zip(case_ids, merchant_ids, strict=True):
        start = time.monotonic()
        try:
            await complete_fn(case_id, merchant_id)
            latencies.append(time.monotonic() - start)
        except Exception:
            failures += 1
            latencies.append(time.monotonic() - start)

    if not latencies:
        return {"error": "No test cases provided"}

    p99 = statistics.quantiles(latencies, n=100)[98] if len(latencies) >= 100 else max(latencies)
    target_seconds = 300  # 5 minutes

    return {
        "metric": "SC-002",
        "description": "Partner DB sync latency",
        "target": f"p99 < {target_seconds}s",
        "samples": len(latencies),
        "failures": failures,
        "p50_seconds": statistics.median(latencies),
        "p95_seconds": (
            statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies)
        ),
        "p99_seconds": p99,
        "max_seconds": max(latencies),
        "pass": p99 < target_seconds,
    }


async def measure_submission_confirmation_latency(
    submit_fn,
    submissions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Measure submission confirmation latency (SC-005: 95% within 1 min).

    Args:
        submit_fn: Async callable that submits a document - submit_fn(submission).
        submissions: List of submission payloads.
    """
    latencies: list[float] = []
    failures = 0

    for submission in submissions:
        start = time.monotonic()
        try:
            await submit_fn(submission)
            latencies.append(time.monotonic() - start)
        except Exception:
            failures += 1
            latencies.append(time.monotonic() - start)

    if not latencies:
        return {"error": "No test submissions provided"}

    p95 = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies)
    target_seconds = 60  # 1 minute

    return {
        "metric": "SC-005",
        "description": "Submission confirmation latency",
        "target": f"p95 < {target_seconds}s",
        "samples": len(latencies),
        "failures": failures,
        "p50_seconds": statistics.median(latencies),
        "p95_seconds": p95,
        "max_seconds": max(latencies),
        "pass": p95 < target_seconds,
    }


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
