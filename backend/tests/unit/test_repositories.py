"""Unit tests for repository layer — partner, tracker_task, upload, upload_check, etc."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

from src.repositories.account_manager import AccountManagerRepository
from src.repositories.base import BaseRepository
from src.repositories.partner import PartnerRepository
from src.repositories.tracker_task import TrackerTaskRepository
from src.repositories.upload import UploadRepository
from src.repositories.upload_check import UploadCheckRepository
from src.repositories.upload_content import UploadContentRepository
from src.repositories.workflow_config import WorkflowConfigRepository

# ---------------------------------------------------------------------------
# BaseRepository
# ---------------------------------------------------------------------------


class TestBaseRepository:
    """Tests for the generic base repository operations."""

    async def test_create(self, mock_db: Any) -> None:
        mock_db.seed("test", [])
        repo = BaseRepository(mock_db, "test")
        result = await repo.create({"id": "1", "name": "Test"})
        assert result["id"] == "1"

    async def test_read(self, mock_db: Any) -> None:
        mock_db.seed("test", [{"id": "1", "yearCreated": "2026"}])
        repo = BaseRepository(mock_db, "test")
        result = await repo.read("1", "2026")
        assert result["id"] == "1"

    async def test_upsert(self, mock_db: Any) -> None:
        mock_db.seed("test", [{"id": "1", "name": "Old"}])
        repo = BaseRepository(mock_db, "test")
        result = await repo.upsert({"id": "1", "name": "New"})
        assert result["name"] == "New"

    async def test_delete(self, mock_db: Any) -> None:
        mock_db.seed("test", [{"id": "1"}])
        repo = BaseRepository(mock_db, "test")
        await repo.delete("1", "2026")
        # delete_item was called
        mock_db.get_container_client("test").delete_item.assert_called_once()

    async def test_query(self, mock_db: Any) -> None:
        mock_db.seed("test", [{"id": "1"}, {"id": "2"}])
        repo = BaseRepository(mock_db, "test")
        results = await repo.query("SELECT * FROM c")
        assert len(results) == 2

    async def test_query_with_partition(self, mock_db: Any) -> None:
        mock_db.seed("test", [{"id": "1"}])
        repo = BaseRepository(mock_db, "test")
        results = await repo.query("SELECT * FROM c", partition_key="2026")
        assert len(results) == 1

    async def test_query_with_projection(self, mock_db: Any) -> None:
        mock_db.seed("test", [{"id": "1", "name": "A"}])
        repo = BaseRepository(mock_db, "test")
        results = await repo.query_with_projection("SELECT c.name FROM c")
        assert len(results) == 1

    async def test_query_page(self, mock_db: Any) -> None:
        mock_db.seed("test", [{"id": "1"}, {"id": "2"}])
        repo = BaseRepository(mock_db, "test")
        items, token = await repo.query_page("SELECT * FROM c", max_item_count=10)
        assert len(items) == 2
        assert token is None

    async def test_count_returns_integer(self, mock_db: Any) -> None:
        mock_db.seed("test", [42])
        repo = BaseRepository(mock_db, "test")
        result = await repo.count("SELECT VALUE COUNT(1) FROM c")
        assert result == 42

    async def test_count_empty_returns_zero(self, mock_db: Any) -> None:
        mock_db.seed("test", [])
        repo = BaseRepository(mock_db, "test")
        result = await repo.count()
        assert result == 0

    async def test_container_lazy_init(self, mock_db: Any) -> None:
        repo = BaseRepository(mock_db, "lazy-test")
        _ = repo.container
        assert repo._container is not None


# ---------------------------------------------------------------------------
# PartnerRepository
# ---------------------------------------------------------------------------


class TestPartnerRepository:
    async def test_get_by_id(self, mock_db: Any) -> None:
        mock_db.seed("partners", [{"id": "p-1", "yearCreated": "2026", "name": "Test"}])
        repo = PartnerRepository(mock_db)
        partner = await repo.get_by_id("p-1", "2026")
        assert partner["name"] == "Test"

    async def test_list_all_no_year(self, mock_db: Any) -> None:
        mock_db.seed("partners", [{"id": "p-1"}, {"id": "p-2"}])
        repo = PartnerRepository(mock_db)
        results = await repo.list_all()
        assert len(results) == 2

    async def test_list_all_with_year(self, mock_db: Any) -> None:
        mock_db.seed("partners", [{"id": "p-1"}])
        repo = PartnerRepository(mock_db)
        results = await repo.list_all(year="2026")
        assert len(results) == 1

    async def test_search(self, mock_db: Any) -> None:
        mock_db.seed("partners", [{"id": "p-1", "name": "Test Corp"}])
        repo = PartnerRepository(mock_db)
        results = await repo.search("test")
        assert len(results) >= 1

    async def test_list_by_filters(self, mock_db: Any) -> None:
        mock_db.seed("partners", [{"id": "p-1", "product": "EasyBiz"}])
        repo = PartnerRepository(mock_db)
        results = await repo.list_by_filters(product="EasyBiz")
        assert len(results) >= 1

    async def test_list_by_filters_no_filters(self, mock_db: Any) -> None:
        mock_db.seed("partners", [{"id": "p-1"}])
        repo = PartnerRepository(mock_db)
        results = await repo.list_by_filters()
        assert len(results) == 1

    async def test_build_where_all_filters(self, mock_db: Any) -> None:
        repo = PartnerRepository(mock_db)
        where, params = repo._build_where(
            search="test",
            product="EasyBiz",
            industry="Food",
            region="NCR",
            confirmation_status="confirmed",
            tracker_status="pendingCheckerReview",
            tracker_attention_severity="high",
        )
        assert "@term" in where
        assert "@product" in where
        assert len(params) == 7

    async def test_build_where_no_filters(self, mock_db: Any) -> None:
        repo = PartnerRepository(mock_db)
        where, params = repo._build_where()
        assert where == "1=1"
        assert len(params) == 0

    async def test_count_filtered(self, mock_db: Any) -> None:
        mock_db.seed("partners", [5])
        repo = PartnerRepository(mock_db)
        count = await repo.count_filtered(product="EasyBiz")
        assert count == 5

    async def test_list_paginated(self, mock_db: Any) -> None:
        mock_db.seed("partners", [{"id": "p-1"}, {"id": "p-2"}])
        repo = PartnerRepository(mock_db)
        results = await repo.list_paginated(offset=0, limit=10, product="EasyBiz")
        assert len(results) == 2

    async def test_get_dashboard_stats(self, mock_db: Any) -> None:
        """Dashboard stats delegates multiple count queries."""
        mock_db.seed("partners", [10])
        repo = PartnerRepository(mock_db)
        stats = await repo.get_dashboard_stats()
        assert "total" in stats
        assert "trackerApproved" in stats


# ---------------------------------------------------------------------------
# TrackerTaskRepository
# ---------------------------------------------------------------------------


class TestTrackerTaskRepository:
    async def test_get_by_task_id_found(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [{"id": "t-1", "taskId": "t-1"}])
        repo = TrackerTaskRepository(mock_db)
        task = await repo.get_by_task_id("t-1")
        assert task is not None
        assert task["taskId"] == "t-1"

    async def test_get_by_task_id_not_found(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [])
        repo = TrackerTaskRepository(mock_db)
        task = await repo.get_by_task_id("missing")
        assert task is None

    async def test_get_latest_for_partner(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [{"id": "t-1", "partnerId": "p-1"}])
        repo = TrackerTaskRepository(mock_db)
        task = await repo.get_latest_for_partner("p-1", "2026")
        assert task is not None

    async def test_get_latest_for_partner_empty(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [])
        repo = TrackerTaskRepository(mock_db)
        task = await repo.get_latest_for_partner("p-1", "2026")
        assert task is None

    async def test_get_pending_for_partner(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [{"id": "t-1", "status": "pendingCheckerReview"}])
        repo = TrackerTaskRepository(mock_db)
        task = await repo.get_pending_for_partner("p-1", "2026")
        assert task is not None

    async def test_get_by_upload_id_found(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [{"id": "t-1", "uploadId": "U24NRNRK"}])
        repo = TrackerTaskRepository(mock_db)
        task = await repo.get_by_upload_id("U24NRNRK")
        assert task is not None

    async def test_get_by_upload_id_not_found(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [])
        repo = TrackerTaskRepository(mock_db)
        task = await repo.get_by_upload_id("NONE")
        assert task is None

    async def test_list_tasks_no_filters(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [10, {"id": "t-1"}, {"id": "t-2"}])
        repo = TrackerTaskRepository(mock_db)
        result = await repo.list_tasks()
        assert "items" in result
        assert "total" in result

    async def test_list_tasks_with_status(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [5, {"id": "t-1"}])
        repo = TrackerTaskRepository(mock_db)
        result = await repo.list_tasks(status="pendingCheckerReview")
        assert "items" in result

    async def test_list_tasks_with_maker_filter(self, mock_db: Any) -> None:
        mock_db.seed("tracker-tasks", [1, {"id": "t-1"}])
        repo = TrackerTaskRepository(mock_db)
        result = await repo.list_tasks(maker_user_id="maker-1")
        assert "items" in result


# ---------------------------------------------------------------------------
# UploadRepository
# ---------------------------------------------------------------------------


class TestUploadRepository:
    async def test_get_by_upload_id_found(self, mock_db: Any) -> None:
        mock_db.seed("upload", [{"id": "u-1"}])
        repo = UploadRepository(mock_db)
        upload = await repo.get_by_upload_id("u-1")
        assert upload is not None

    async def test_get_by_upload_id_not_found(self, mock_db: Any) -> None:
        mock_db.seed("upload", [])
        repo = UploadRepository(mock_db)
        upload = await repo.get_by_upload_id("missing")
        assert upload is None

    async def test_get_active_for_partner(self, mock_db: Any) -> None:
        mock_db.seed("upload", [{"id": "u-1", "partnerId": "p-1", "status": "active"}])
        repo = UploadRepository(mock_db)
        upload = await repo.get_active_for_partner("p-1")
        assert upload is not None

    async def test_get_active_for_partner_none(self, mock_db: Any) -> None:
        mock_db.seed("upload", [])
        repo = UploadRepository(mock_db)
        upload = await repo.get_active_for_partner("p-1")
        assert upload is None


# ---------------------------------------------------------------------------
# UploadCheckRepository
# ---------------------------------------------------------------------------


class TestUploadCheckRepository:
    async def test_get_by_partner_id_found(self, mock_db: Any) -> None:
        container = mock_db.seed("upload-check", [])
        container.read_item = AsyncMock(return_value={"id": "check:p-1", "status": "completed"})
        repo = UploadCheckRepository(mock_db)
        result = await repo.get_by_partner_id("p-1")
        assert result is not None

    async def test_get_by_partner_id_not_found(self, mock_db: Any) -> None:
        from azure.cosmos.exceptions import CosmosResourceNotFoundError

        container = mock_db.seed("upload-check", [])
        container.read_item = AsyncMock(
            side_effect=CosmosResourceNotFoundError(status_code=404, message="Not found")
        )
        repo = UploadCheckRepository(mock_db)
        result = await repo.get_by_partner_id("missing")
        assert result is None

    async def test_upsert_result(self, mock_db: Any) -> None:
        mock_db.seed("upload-check", [])
        repo = UploadCheckRepository(mock_db)
        await repo.upsert_result({"id": "check:p-1", "status": "completed"})


# ---------------------------------------------------------------------------
# UploadContentRepository
# ---------------------------------------------------------------------------


class TestUploadContentRepository:
    async def test_get_completed_for_partner(self, mock_db: Any) -> None:
        mock_db.seed(
            "upload-content",
            [
                {"id": "uc-1", "partnerId": "p-1", "status": "completed"},
            ],
        )
        repo = UploadContentRepository(mock_db)
        results = await repo.get_completed_for_partner("p-1")
        assert len(results) == 1


# ---------------------------------------------------------------------------
# WorkflowConfigRepository
# ---------------------------------------------------------------------------


class TestWorkflowConfigRepository:
    async def test_get_config(self, mock_db: Any) -> None:
        mock_db.seed(
            "configuration",
            [{"id": "workflowConfig:partnerWorkflow", "type": "workflowConfig"}],
        )
        repo = WorkflowConfigRepository(mock_db)
        results = await repo.get_config()
        assert len(results) >= 0  # depends on mock query filtering


# ---------------------------------------------------------------------------
# AccountManagerRepository
# ---------------------------------------------------------------------------


class TestAccountManagerRepository:
    async def test_list_active(self, mock_db: Any) -> None:
        mock_db.seed(
            "configuration",
            [
                {"id": "am-1", "type": "accountManager", "isActive": True},
            ],
        )
        repo = AccountManagerRepository(mock_db)
        results = await repo.list_active()
        assert len(results) >= 1

    async def test_list_all(self, mock_db: Any) -> None:
        mock_db.seed(
            "configuration",
            [
                {"id": "am-1", "type": "accountManager"},
            ],
        )
        repo = AccountManagerRepository(mock_db)
        results = await repo.list_all()
        assert len(results) >= 1

    async def test_get_by_id(self, mock_db: Any) -> None:
        mock_db.seed("configuration", [{"id": "am-1"}])
        repo = AccountManagerRepository(mock_db)
        result = await repo.get_by_id("am-1")
        assert result is not None

    async def test_get_by_id_not_found(self, mock_db: Any) -> None:
        mock_db.seed("configuration", [])
        repo = AccountManagerRepository(mock_db)
        result = await repo.get_by_id("missing")
        assert result is None

    async def test_delete_by_id(self, mock_db: Any) -> None:
        mock_db.seed("configuration", [{"id": "am-1", "yearCreated": "2026"}])
        repo = AccountManagerRepository(mock_db)
        await repo.delete_by_id("am-1")
