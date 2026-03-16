"""Insert a sample upload aggregate document into the upload Cosmos container."""

from __future__ import annotations

import argparse
import asyncio
import secrets
import string
from datetime import UTC, datetime, timedelta
from typing import Any

from azure.cosmos.aio import ContainerProxy, CosmosClient
from azure.identity.aio import DefaultAzureCredential
from src.config import get_settings

UPLOAD_CONTAINER_NAME = "upload"
UPLOAD_ID_ALPHABET = string.ascii_uppercase + string.digits
UPLOAD_ID_LENGTH = 8


def _generate_upload_id() -> str:
    return "".join(secrets.choice(UPLOAD_ID_ALPHABET) for _ in range(UPLOAD_ID_LENGTH))


def _utc_zulu(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        msg = "expiry-days must be at least 1"
        raise argparse.ArgumentTypeError(msg)
    return parsed


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--partner-id", default="partner-123")
    parser.add_argument("--expiry-days", type=_positive_int, default=7)
    return parser


def _build_sample_document(upload_id: str, partner_id: str, expiry_days: int) -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "id": upload_id,
        "yearCreated": now.year,
        "partnerId": partner_id,
        "partnerName": "Sample Partner",
        "expiresAt": _utc_zulu(now + timedelta(days=expiry_days)),
        "status": "active",
        "createdAt": _utc_zulu(now),
        "updatedAt": _utc_zulu(now),
        "metadata": {
            "source": "backend/scripts/seed_upload_sample.py",
            "note": "Sample upload aggregate inserted for local testing",
        },
    }


async def _create_sample_document(
    container: ContainerProxy,
    partner_id: str,
    expiry_days: int,
) -> str:
    for _ in range(10):
        upload_id = _generate_upload_id()
        document = _build_sample_document(upload_id, partner_id, expiry_days)
        try:
            await container.create_item(body=document)
        except Exception as exc:  # pragma: no cover - SDK-specific branch
            if getattr(exc, "status_code", None) == 409:
                continue
            raise
        return upload_id

    msg = "Unable to generate a unique 8-character upload ID after 10 attempts"
    raise RuntimeError(msg)


async def seed_upload_sample(partner_id: str = "partner-123", expiry_days: int = 7) -> None:
    """Insert a sample upload aggregate document and print the generated upload ID."""
    settings = get_settings()
    credential: str | DefaultAzureCredential
    default_credential: DefaultAzureCredential | None = None

    try:
        if settings.cosmos_auth_mode == "key":
            credential = settings.cosmos_key.get_secret_value()
        else:
            default_credential = DefaultAzureCredential()
            credential = default_credential

        client = CosmosClient(url=settings.cosmos_endpoint, credential=credential)
        async with client:
            database = client.get_database_client(settings.cosmos_database)
            container = database.get_container_client(UPLOAD_CONTAINER_NAME)
            upload_id = await _create_sample_document(container, partner_id, expiry_days)
            print(upload_id)  # noqa: T201
    finally:
        if default_credential is not None:
            await default_credential.close()


def main() -> None:
    """Run the sample upload aggregate seeding workflow."""
    args = _build_parser().parse_args()
    asyncio.run(seed_upload_sample(partner_id=args.partner_id, expiry_days=args.expiry_days))


if __name__ == "__main__":
    main()
