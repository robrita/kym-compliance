"""Create workflow containers in the rekym Cosmos DB database.

Creates the containers required for tracker tasks and audit trail.

Usage:
    python -m backend.scripts.setup_workflow_containers

    # Create with custom throughput
    python -m backend.scripts.setup_workflow_containers --throughput 400

Idempotent — safe to re-run. Uses create_container_if_not_exists.
Requires environment variables (or .env file) for Cosmos DB connection.
"""

from __future__ import annotations

import argparse
import asyncio
from typing import Any

from azure.cosmos import PartitionKey
from src.config import get_settings
from src.cosmos.client import CosmosClientManager

# Each entry: (container_name, partition_key_path, indexing_policy)
CONTAINERS: list[tuple[str, str, dict[str, Any]]] = [
    (
        "tracker-tasks",
        "/partnerId",
        {
            "indexingMode": "consistent",
            "automatic": True,
            "includedPaths": [
                {"path": "/taskId/?"},
                {"path": "/partnerId/?"},
                {"path": "/yearCreated/?"},
                {"path": "/status/?"},
                {"path": "/attentionSeverity/?"},
                {"path": "/makerUserId/?"},
                {"path": "/checkerUserId/?"},
                {"path": "/createdAt/?"},
                {"path": "/updatedAt/?"},
            ],
            "excludedPaths": [{"path": "/_etag/?"}, {"path": "/*"}],
        },
    ),
    (
        "audit-events",
        "/yearCreated",
        {
            "indexingMode": "consistent",
            "automatic": True,
            "includedPaths": [
                {"path": "/yearCreated/?"},
                {"path": "/entityId/?"},
                {"path": "/entityType/?"},
                {"path": "/entityName/?"},
                {"path": "/action/?"},
                {"path": "/actorId/?"},
                {"path": "/actorType/?"},
                {"path": "/occurredAt/?"},
            ],
            "excludedPaths": [{"path": "/_etag/?"}, {"path": "/*"}],
            "compositeIndexes": [
                [
                    {"path": "/entityType", "order": "ascending"},
                    {"path": "/occurredAt", "order": "descending"},
                ],
                [
                    {"path": "/action", "order": "ascending"},
                    {"path": "/occurredAt", "order": "descending"},
                ],
                [
                    {"path": "/actorType", "order": "ascending"},
                    {"path": "/occurredAt", "order": "descending"},
                ],
                [
                    {"path": "/entityType", "order": "ascending"},
                    {"path": "/action", "order": "ascending"},
                    {"path": "/occurredAt", "order": "descending"},
                ],
            ],
        },
    ),
]


async def setup(throughput: int | None) -> None:
    """Create all workflow containers with configured indexing policies."""
    settings = get_settings()
    manager = CosmosClientManager(settings)

    try:
        for container_name, pk_path, indexing_policy in CONTAINERS:
            kwargs: dict[str, Any] = {
                "id": container_name,
                "partition_key": PartitionKey(path=pk_path),
                "indexing_policy": indexing_policy,
            }
            if throughput is not None:
                kwargs["offer_throughput"] = throughput

            container = await manager.database.create_container_if_not_exists(**kwargs)
            # Sync indexing policy on existing containers (create_if_not_exists is a no-op)
            await container.replace_container(
                partition_key=PartitionKey(path=pk_path),
                indexing_policy=indexing_policy,
            )
            props = await container.read()
            print(f"  {props['id']} (partition key: {pk_path}) — indexing policy synced")

        print(f"\nDone — {len(CONTAINERS)} containers ready.")
    finally:
        await manager.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create all workflow containers in the rekym Cosmos DB database.",
    )
    parser.add_argument(
        "--throughput",
        type=int,
        default=None,
        help="Manual throughput in RU/s (omit for serverless accounts)",
    )
    args = parser.parse_args()
    asyncio.run(setup(throughput=args.throughput))


if __name__ == "__main__":
    main()
