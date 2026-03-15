"""Provision the Cosmos database and required containers."""

from __future__ import annotations

import asyncio

from azure.cosmos import PartitionKey
from azure.cosmos.aio import CosmosClient, DatabaseProxy
from azure.identity.aio import DefaultAzureCredential
from src.config import get_settings

UPLOAD_CONTAINER_NAME = "upload"
UPLOAD_CONTAINER_INDEXING_POLICY = {
    "indexingMode": "consistent",
    "automatic": True,
    "includedPaths": [
        {"path": "/yearCreated/?"},
        {"path": "/partnerId/?"},
        {"path": "/expiresAt/?"},
        {"path": "/status/?"},
        {"path": "/createdAt/?"},
        {"path": "/updatedAt/?"},
    ],
    "excludedPaths": [
        {"path": "/*"},
        {"path": "/metadata/*"},
        {"path": "/files/*"},
        {"path": '/"_etag"/?'},
    ],
}

UPLOAD_CONTENT_CONTAINER_NAME = "upload-content"
UPLOAD_CONTENT_CONTAINER_INDEXING_POLICY = {
    "indexingMode": "consistent",
    "automatic": True,
    "includedPaths": [
        {"path": "/partnerId/?"},
        {"path": "/uploadId/?"},
        {"path": "/fileMetadataId/?"},
        {"path": "/analyzerId/?"},
        {"path": "/status/?"},
        {"path": "/extractedAt/?"},
        {"path": "/createdAt/?"},
    ],
    "excludedPaths": [
        {"path": "/*"},
        {"path": "/markdown/*"},
        {"path": "/pages/*"},
        {"path": "/fields/*"},
        {"path": "/entities/*"},
        {"path": '/"_etag"/?'},
    ],
}

UPLOAD_CHECK_CONTAINER_NAME = "upload-check"
UPLOAD_CHECK_CONTAINER_INDEXING_POLICY = {
    "indexingMode": "consistent",
    "automatic": True,
    "includedPaths": [
        {"path": "/partnerId/?"},
        {"path": "/status/?"},
        {"path": "/createdAt/?"},
    ],
    "excludedPaths": [
        {"path": "/*"},
        {"path": "/checks/*"},
        {"path": "/summary/*"},
        {"path": '/"_etag"/?'},
    ],
}


async def _create_database(client: CosmosClient, database_name: str) -> DatabaseProxy:
    database_response = await client.create_database_if_not_exists(id=database_name)
    if isinstance(database_response, tuple):
        return database_response[0]
    return database_response


async def provision_cosmos() -> None:
    """Create the configured Cosmos database and upload containers if needed."""
    settings = get_settings()
    credential: str | DefaultAzureCredential | None = None
    default_credential: DefaultAzureCredential | None = None

    try:
        if settings.cosmos_auth_mode == "key":
            credential = settings.cosmos_key.get_secret_value()
        else:
            default_credential = DefaultAzureCredential()
            credential = default_credential

        client = CosmosClient(url=settings.cosmos_endpoint, credential=credential)
        async with client:
            database = await _create_database(client, settings.cosmos_database)
            await database.create_container_if_not_exists(
                id=UPLOAD_CONTAINER_NAME,
                partition_key=PartitionKey(path="/yearCreated"),
                indexing_policy=UPLOAD_CONTAINER_INDEXING_POLICY,
            )
            await database.create_container_if_not_exists(
                id=UPLOAD_CONTENT_CONTAINER_NAME,
                partition_key=PartitionKey(path="/partnerId"),
                indexing_policy=UPLOAD_CONTENT_CONTAINER_INDEXING_POLICY,
            )
            await database.create_container_if_not_exists(
                id=UPLOAD_CHECK_CONTAINER_NAME,
                partition_key=PartitionKey(path="/partnerId"),
                indexing_policy=UPLOAD_CHECK_CONTAINER_INDEXING_POLICY,
            )
    finally:
        if default_credential is not None:
            await default_credential.close()


def main() -> None:
    """Run the Cosmos provisioning workflow."""
    asyncio.run(provision_cosmos())


if __name__ == "__main__":
    main()
