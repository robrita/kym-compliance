"""Partner service — orchestrates partner CRUD operations."""

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from src.exceptions import NotFoundError
from src.repositories.partner import PartnerRepository
from src.services.audit.audit_writer import AuditWriter


class PartnerService:
    """Business logic for partner management."""

    def __init__(self, repo: PartnerRepository, audit_writer: AuditWriter) -> None:
        self._repo = repo
        self._audit_writer = audit_writer

    async def create_partner(self, data: dict[str, Any], *, actor_id: str) -> dict[str, Any]:
        """Create a new partner record with generated ID and timestamps."""
        now = datetime.now(UTC)
        partner_id = str(uuid.uuid4())
        year_created = str(now.year)

        doc = {
            "id": partner_id,
            "yearCreated": year_created,
            **data,
            "createdAt": now.isoformat(),
            "updatedAt": now.isoformat(),
        }
        results = await asyncio.gather(
            self._repo.create(doc),
            self._audit_writer.write_event(
                entity_id=partner_id,
                entity_type="partner",
                actor_id=actor_id,
                actor_type="user",
                action="partner_created",
                metadata={"yearCreated": year_created, "name": data.get("name")},
                entity_name=data.get("name"),
            ),
        )
        created: dict[str, Any] = results[0]
        return created

    async def get_partner(self, partner_id: str, year_created: str) -> dict[str, Any]:
        """Get a partner by ID and year."""
        try:
            return await self._repo.get_by_id(partner_id, year_created)
        except Exception as exc:
            raise NotFoundError(f"Partner {partner_id} not found") from exc

    async def update_partner(
        self, partner_id: str, year_created: str, updates: dict[str, Any], *, actor_id: str
    ) -> dict[str, Any]:
        """Merge updates into an existing partner document."""
        existing = await self.get_partner(partner_id, year_created)
        changed_fields = [k for k, v in updates.items() if v is not None and existing.get(k) != v]
        for key, value in updates.items():
            if value is not None:
                existing[key] = value
        existing["updatedAt"] = datetime.now(UTC).isoformat()
        results = await asyncio.gather(
            self._repo.upsert(existing),
            self._audit_writer.write_event(
                entity_id=partner_id,
                entity_type="partner",
                actor_id=actor_id,
                actor_type="user",
                action="partner_updated",
                metadata={"changedFields": changed_fields},
                entity_name=existing.get("name"),
            ),
        )
        updated: dict[str, Any] = results[0]
        return updated

    async def delete_partner(self, partner_id: str, year_created: str, *, actor_id: str) -> None:
        """Delete a partner by ID and year."""
        partner = await self.get_partner(partner_id, year_created)
        await asyncio.gather(
            self._repo.delete(partner_id, year_created),
            self._audit_writer.write_event(
                entity_id=partner_id,
                entity_type="partner",
                actor_id=actor_id,
                actor_type="user",
                action="partner_deleted",
                metadata={"name": partner.get("name"), "yearCreated": year_created},
                entity_name=partner.get("name"),
            ),
        )

    async def list_partners(
        self,
        search: str | None = None,
        product: str | None = None,
        industry: str | None = None,
        region: str | None = None,
        year: str | None = None,
    ) -> list[dict[str, Any]]:
        """List partners with optional search or filters."""
        if search:
            return await self._repo.search(search, year)
        if product or industry or region:
            return await self._repo.list_by_filters(product, industry, region, year)
        return await self._repo.list_all(year)

    async def get_dashboard_stats(self) -> dict[str, Any]:
        """Return aggregate dashboard stats from the repository."""
        return await self._repo.get_dashboard_stats()

    async def list_partners_paginated(
        self,
        offset: int = 0,
        limit: int = 50,
        search: str | None = None,
        product: str | None = None,
        industry: str | None = None,
        region: str | None = None,
        year: str | None = None,
        confirmation_status: str | None = None,
        tracker_status: str | None = None,
        tracker_attention_severity: str | None = None,
    ) -> dict[str, Any]:
        """Return a paginated slice of partners with total count."""
        import asyncio

        total, items = await asyncio.gather(
            self._repo.count_filtered(
                search,
                product,
                industry,
                region,
                year,
                confirmation_status,
                tracker_status,
                tracker_attention_severity,
            ),
            self._repo.list_paginated(
                offset,
                limit,
                search,
                product,
                industry,
                region,
                year,
                confirmation_status,
                tracker_status,
                tracker_attention_severity,
            ),
        )
        return {"items": items, "total": total, "offset": offset, "limit": limit}
