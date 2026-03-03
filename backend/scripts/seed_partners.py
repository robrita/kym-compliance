"""Seed the partners container from sample-data.json.

Usage:
    # Load all records
    python -m backend.scripts.seed_partners

    # Load a single record by ID
    python -m backend.scripts.seed_partners --id 0374f72f-67e2-49cd-8a81-76adc7d19591

    # Overwrite existing records (upsert)
    python -m backend.scripts.seed_partners --force
    python -m backend.scripts.seed_partners --id 0374f72f-67e2-49cd-8a81-76adc7d19591 --force

Requires environment variables (or .env file) for Cosmos DB connection.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from azure.cosmos.exceptions import CosmosResourceExistsError
from src.config import get_settings
from src.cosmos.client import CosmosClientManager

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "sample-data.json"


def _enrich(record: dict[str, Any]) -> dict[str, Any]:
    """Add yearCreated, createdAt, updatedAt fields required by the partner model."""
    now = datetime.now(tz=UTC).isoformat()
    record.setdefault("yearCreated", str(datetime.now(tz=UTC).year))
    record.setdefault("createdAt", now)
    record.setdefault("updatedAt", now)
    return record


async def seed(partner_id: str | None = None, *, force: bool = False) -> None:
    """Insert partner records into the partners container.

    With --force, existing records are overwritten (upsert). Without it,
    existing records are skipped.
    """
    raw: list[dict[str, Any]] = json.loads(DATA_FILE.read_text(encoding="utf-8"))

    if partner_id:
        raw = [r for r in raw if r["id"] == partner_id]
        if not raw:
            print(f"ERROR: No record found with id={partner_id}")
            sys.exit(1)

    settings = get_settings()
    manager = CosmosClientManager(settings)

    created = 0
    replaced = 0
    skipped = 0
    try:
        container = manager.database.get_container_client("partners")
        for record in raw:
            doc = _enrich(record)
            if force:
                await container.upsert_item(body=doc)
                print(f"  Upserted: {doc['id']} — {doc['name']}")
                replaced += 1
            else:
                try:
                    await container.create_item(body=doc)
                    print(f"  Created: {doc['id']} — {doc['name']}")
                    created += 1
                except CosmosResourceExistsError:
                    print(f"  Skipped (exists): {doc['id']} — {doc['name']}")
                    skipped += 1

        parts = []
        if created:
            parts.append(f"{created} created")
        if replaced:
            parts.append(f"{replaced} upserted")
        if skipped:
            parts.append(f"{skipped} skipped (already exist)")
        print(f"\nDone. {', '.join(parts)}.")
    finally:
        await manager.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed partners container from sample data.")
    parser.add_argument("--id", dest="partner_id", help="Load a single record by its ID.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing records (upsert).")
    args = parser.parse_args()
    asyncio.run(seed(partner_id=args.partner_id, force=args.force))


if __name__ == "__main__":
    main()
