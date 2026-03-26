"""Shared test fixtures and mocks for backend unit tests."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from src.middleware.auth_policy import AuthUser
from src.services.audit.audit_writer import AuditWriter

# ---------------------------------------------------------------------------
# Mock Cosmos DatabaseProxy / ContainerProxy
# ---------------------------------------------------------------------------


class MockContainerProxy:
    """In-memory fake Cosmos container for unit tests."""

    def __init__(self, items: list[dict[str, Any]] | None = None) -> None:
        self._items = list(items or [])
        self.create_item = AsyncMock(side_effect=self._create_item)
        self.read_item = AsyncMock(side_effect=self._read_item)
        self.upsert_item = AsyncMock(side_effect=self._upsert_item)
        self.delete_item = AsyncMock(return_value=None)
        self.query_items = MagicMock(side_effect=self._query_items)

    async def _create_item(self, body: dict[str, Any], **_kw: Any) -> dict[str, Any]:
        self._items.append(body)
        return body

    async def _read_item(self, item: str, partition_key: str, **_kw: Any) -> dict[str, Any]:
        for doc in self._items:
            if doc.get("id") == item:
                return doc
        from azure.cosmos.exceptions import CosmosResourceNotFoundError

        raise CosmosResourceNotFoundError(status_code=404, message="Not found")

    async def _upsert_item(self, body: dict[str, Any], **_kw: Any) -> dict[str, Any]:
        for i, doc in enumerate(self._items):
            if doc.get("id") == body.get("id"):
                self._items[i] = body
                return body
        self._items.append(body)
        return body

    def _query_items(self, **kwargs: Any) -> _FakeAsyncIter:
        return _FakeAsyncIter(list(self._items))


class _FakeAsyncIter:
    """Async iterator that yields items from a list, faking Cosmos SDK pager."""

    def __init__(self, items: list[dict[str, Any]]) -> None:
        self._items = items
        self._index = 0
        self.continuation_token = None

    def __aiter__(self) -> _FakeAsyncIter:
        return self

    async def __anext__(self) -> dict[str, Any]:
        if self._index >= len(self._items):
            raise StopAsyncIteration
        item = self._items[self._index]
        self._index += 1
        return item

    def by_page(self, _token: str | None = None) -> _FakePageIter:
        return _FakePageIter(self._items)


class _FakePageIter:
    """Async iterator that yields one page of items."""

    def __init__(self, items: list[dict[str, Any]]) -> None:
        self._items = items
        self._done = False
        self.continuation_token = None

    def __aiter__(self) -> _FakePageIter:
        return self

    async def __anext__(self) -> _FakeAsyncIter:
        if self._done:
            raise StopAsyncIteration
        self._done = True
        return _FakeAsyncIter(self._items)


class MockDatabaseProxy:
    """Fake Cosmos DatabaseProxy that returns MockContainerProxy instances."""

    def __init__(self) -> None:
        self._containers: dict[str, MockContainerProxy] = {}
        self.read = AsyncMock(return_value={"id": "test-db"})

    def get_container_client(self, container_name: str) -> MockContainerProxy:
        if container_name not in self._containers:
            self._containers[container_name] = MockContainerProxy()
        return self._containers[container_name]

    def seed(self, container_name: str, items: list[dict[str, Any]]) -> MockContainerProxy:
        """Seed a container with items and return it."""
        container = MockContainerProxy(items)
        self._containers[container_name] = container
        return container


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_db() -> MockDatabaseProxy:
    return MockDatabaseProxy()


@pytest.fixture()
def mock_audit_writer() -> AsyncMock:
    writer = AsyncMock(spec=AuditWriter)
    writer.write_event = AsyncMock(return_value=None)
    return writer


@pytest.fixture()
def admin_user() -> AuthUser:
    return AuthUser(user_id="admin-1", user_type="internal", roles=["admin"])


@pytest.fixture()
def maker_user() -> AuthUser:
    return AuthUser(user_id="maker-1", user_type="internal", roles=["maker"])


@pytest.fixture()
def checker_user() -> AuthUser:
    return AuthUser(user_id="checker-1", user_type="internal", roles=["checker"])
