"""Create the configuration container in the rekym Cosmos DB database.

Usage:
    # Create with default serverless mode (no explicit throughput)
    python -m backend.scripts.setup_configuration_container

    # Create with custom throughput
    python -m backend.scripts.setup_configuration_container --throughput 600

Idempotent — safe to re-run. Uses create_container_if_not_exists.
Requires environment variables (or .env file) for Cosmos DB connection.
"""

from __future__ import annotations

import argparse
import asyncio

from azure.cosmos import PartitionKey
from azure.cosmos.aio import ContainerProxy
from src.config import get_settings
from src.cosmos.client import CosmosClientManager

CONTAINER_NAME = "configuration"
PARTITION_KEY_PATH = "/yearCreated"

INDEXING_POLICY: dict = {
    "indexingMode": "consistent",
    "automatic": True,
    "includedPaths": [
        {"path": "/type/?"},
        {"path": "/key/?"},
        {"path": "/version/?"},
        {"path": "/isActive/?"},
        {"path": "/yearCreated/?"},
        {"path": "/createdAt/?"},
        {"path": "/updatedAt/?"},
        {"path": "/payload/name/?"},
        {"path": "/payload/email/?"},
        {"path": "/payload/team/?"},
        {"path": "/payload/isActive/?"},
        {"path": "/payload/complianceDistributionList/*"},
        {"path": "/payload/defaultDueDays/?"},
        {"path": "/payload/nudgeIntervalDays/?"},
        {"path": "/payload/roles/*"},
    ],
    "excludedPaths": [
        {"path": "/_etag/?"},
        {"path": "/*"},
    ],
}


async def setup(throughput: int | None) -> None:
    """Create the configuration container with the configured indexing policy."""
    settings = get_settings()
    manager = CosmosClientManager(settings)

    try:
        kwargs: dict = {
            "id": CONTAINER_NAME,
            "partition_key": PartitionKey(path=PARTITION_KEY_PATH),
            "indexing_policy": INDEXING_POLICY,
        }
        if throughput is not None:
            kwargs["offer_throughput"] = throughput

        container: ContainerProxy = await manager.database.create_container_if_not_exists(**kwargs)
        props = await container.read()
        print(f"Container: {props['id']}")
        print(f"Partition key: {PARTITION_KEY_PATH}")
        print(f"Throughput: {throughput} RU/s" if throughput else "Throughput: serverless")
        print(f"Indexing mode: {props['indexingPolicy']['indexingMode']}")
        print(
            f"Included paths: {len(props['indexingPolicy']['includedPaths'])} "
            f"| Excluded paths: {len(props['indexingPolicy']['excludedPaths'])}"
        )
        print("\nDone.")
    finally:
        await manager.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create the configuration container in the rekym Cosmos DB database.",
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
