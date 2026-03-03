"""Partner workflow admin settings repository."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class WorkflowConfigRepository(BaseRepository):
    """Data access for workflow configuration."""

    DEFAULT_CONFIG_ID = "workflowConfig:partnerWorkflow"
    CONFIG_TYPE = "workflowConfig"
    CONFIG_KEY = "partnerWorkflow"

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "configuration")

    async def get_config(self) -> dict[str, Any] | None:
        """Get singleton workflow config document."""
        items = await self.query(
            ('SELECT * FROM c WHERE c.type = @type AND c["key"] = @key AND c.id = @id'),
            parameters=[
                {"name": "@type", "value": self.CONFIG_TYPE},
                {"name": "@key", "value": self.CONFIG_KEY},
                {"name": "@id", "value": self.DEFAULT_CONFIG_ID},
            ],
        )
        if not items:
            return None
        return items[0]
