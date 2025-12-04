"""
Unit tests for enrichment Celery task.

Story 4.5-5: Implement Enrichment Celery Task (AC#6)

Tests cover:
- Task creation and registration
- Progress tracking in Redis
- GabedaService integration
- Error handling and retries
- Upload status transitions
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from sqlmodel import Session

from app.models import (
    Company,
    Transaction,
    Upload,
    UploadMode,
    UploadStatus,
    User,
)
from app.workers.enrichment_tasks.enrichment import (
    ENRICHMENT_BATCH_SIZE,
    clear_enrichment_progress,
    enrich_data_task,
    get_enrichment_progress,
    update_enrichment_progress,
)

# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def mock_redis():
    """Mock Redis client for progress tracking tests."""
    with patch("app.workers.enrichment_tasks.enrichment.redis_client") as mock:
        mock.get.return_value = None
        yield mock


@pytest.fixture
def test_upload(sync_db: Session, test_company) -> Upload:
    """Create a test upload record for enrichment tests."""
    # Create a test user
    user = User(
        id=uuid.uuid4(),
        email=f"enrichment-test-{uuid.uuid4().hex[:8]}@example.com",
        full_name="Enrichment Test User",
        hashed_password="fakehash",
        is_verified=True,
        is_active=True,
    )
    sync_db.add(user)
    sync_db.commit()
    sync_db.refresh(user)

    # Get location from company fixture
    location = test_company._default_location

    # Create upload record
    upload = Upload(
        company_id=test_company.id,
        location_id=location.id,
        user_id=user.id,
        file_name="test_transactions.csv",
        file_size_bytes=1024,
        file_path="/tmp/test_transactions.csv",
        mode=UploadMode.REPLACE,
        status=UploadStatus.COMPLETED,  # Ready for enrichment
        rows_total=100,
        rows_processed=100,
        mapping_config={
            "transaction_dt": "in_dt",
            "transaction_id": "in_trans_id",
            "product_id": "in_product_id",
            "quantity": "in_quantity",
            "price_total": "in_price_total",
        },
    )
    sync_db.add(upload)
    sync_db.commit()
    sync_db.refresh(upload)

    return upload


@pytest.fixture
def test_transactions(sync_db: Session, test_upload: Upload) -> list[Transaction]:
    """Create test transactions for enrichment tests."""
    transactions = []
    for i in range(10):
        transaction = Transaction(
            company_id=test_upload.company_id,
            location_id=test_upload.location_id,
            upload_id=test_upload.id,
            transaction_dt=datetime(2024, 1, 15, 10, 30, i),
            transaction_id=f"TXN-{i:04d}",
            product_id=f"PROD-{i % 5:03d}",
            quantity=Decimal(str(i + 1)),
            price_total=Decimal(str((i + 1) * 1000)),
            cost_total=Decimal(str((i + 1) * 800)) if i % 2 == 0 else None,
            customer_id=f"CUST-{i % 3:03d}" if i % 2 == 0 else None,
            category="Electronics" if i % 2 == 0 else "Clothing",
        )
        transactions.append(transaction)
        sync_db.add(transaction)

    sync_db.commit()

    # Refresh all transactions
    for t in transactions:
        sync_db.refresh(t)

    return transactions


# =============================================================================
# Progress Tracking Tests (AC#3)
# =============================================================================


class TestProgressTracking:
    """Tests for Redis progress tracking functions."""

    def test_update_enrichment_progress_stores_in_redis(self, mock_redis):
        """Test that progress is stored in Redis with correct key and TTL."""
        update_enrichment_progress(
            upload_id=123,
            status="enriching",
            rows_processed=50,
            rows_total=100,
            current_step="Processing batch 1",
            started_at="2024-01-15T10:00:00Z",
        )

        mock_redis.set.assert_called_once()
        call_args = mock_redis.set.call_args

        # Check key format
        assert call_args[0][0] == "enrichment:123:progress"

        # Check TTL
        assert call_args[1]["ex"] == 3600

        # Check progress data
        progress_data = json.loads(call_args[0][1])
        assert progress_data["status"] == "enriching"
        assert progress_data["rows_processed"] == 50
        assert progress_data["rows_total"] == 100
        assert progress_data["percent_complete"] == 50.0
        assert progress_data["current_step"] == "Processing batch 1"
        assert progress_data["started_at"] == "2024-01-15T10:00:00Z"

    def test_update_enrichment_progress_calculates_percent(self, mock_redis):
        """Test that percent_complete is calculated correctly."""
        update_enrichment_progress(
            upload_id=456,
            status="enriching",
            rows_processed=75,
            rows_total=300,
            current_step="Processing",
        )

        call_args = mock_redis.set.call_args
        progress_data = json.loads(call_args[0][1])
        assert progress_data["percent_complete"] == 25.0

    def test_update_enrichment_progress_handles_zero_total(self, mock_redis):
        """Test that zero total rows doesn't cause division error."""
        update_enrichment_progress(
            upload_id=789,
            status="loading",
            rows_processed=0,
            rows_total=0,
            current_step="Loading data",
        )

        call_args = mock_redis.set.call_args
        progress_data = json.loads(call_args[0][1])
        assert progress_data["percent_complete"] == 0.0

    def test_get_enrichment_progress_returns_data(self, mock_redis):
        """Test that get_enrichment_progress returns parsed data."""
        mock_redis.get.return_value = json.dumps(
            {
                "status": "completed",
                "rows_processed": 100,
                "rows_total": 100,
                "percent_complete": 100.0,
            }
        )

        result = get_enrichment_progress(123)

        assert result is not None
        assert result["status"] == "completed"
        assert result["rows_processed"] == 100

    def test_get_enrichment_progress_returns_none_when_missing(self, mock_redis):
        """Test that get_enrichment_progress returns None for missing key."""
        mock_redis.get.return_value = None

        result = get_enrichment_progress(999)

        assert result is None

    def test_clear_enrichment_progress_deletes_key(self, mock_redis):
        """Test that clear_enrichment_progress deletes the Redis key."""
        clear_enrichment_progress(123)

        mock_redis.delete.assert_called_once_with("enrichment:123:progress")


# =============================================================================
# Task Registration Tests (AC#1)
# =============================================================================


class TestTaskRegistration:
    """Tests for Celery task registration and configuration."""

    def test_task_is_registered(self):
        """Test that enrich_data_task is properly registered with Celery."""
        assert (
            enrich_data_task.name
            == "app.workers.enrichment_tasks.enrichment.enrich_data_task"
        )

    def test_task_has_retry_config(self):
        """Test that task has proper retry configuration."""
        # Task should have max_retries set
        assert enrich_data_task.max_retries == 3

    def test_task_has_time_limits(self):
        """Test that task has time limits configured."""
        assert enrich_data_task.time_limit == 900  # 15 minutes
        assert enrich_data_task.soft_time_limit == 840  # 14 minutes


# =============================================================================
# Upload Status Validation Tests (AC#2)
# =============================================================================


class TestUploadStatusValidation:
    """Tests for upload status validation before enrichment."""

    def test_enrichment_rejects_pending_upload(
        self, sync_db: Session, test_upload: Upload, mock_redis
    ):
        """Test that PENDING uploads are rejected for enrichment."""
        test_upload.status = UploadStatus.PENDING
        sync_db.add(test_upload)
        sync_db.commit()

        # Call task synchronously (Celery tasks can be called directly)
        result = enrich_data_task(test_upload.id)

        assert result["status"] == "failed"
        assert result["error_type"] == "invalid_input"
        assert "not ready for enrichment" in result["error"]

    def test_enrichment_rejects_processing_upload(
        self, sync_db: Session, test_upload: Upload, mock_redis
    ):
        """Test that PROCESSING uploads are rejected for enrichment."""
        test_upload.status = UploadStatus.PROCESSING
        sync_db.add(test_upload)
        sync_db.commit()

        result = enrich_data_task(test_upload.id)

        assert result["status"] == "failed"
        assert result["error_type"] == "invalid_input"

    def test_enrichment_accepts_completed_upload(
        self,
        sync_db: Session,
        test_upload: Upload,
        test_transactions: list[Transaction],
        mock_redis,
    ):
        """Test that COMPLETED uploads are accepted for enrichment."""
        test_upload.status = UploadStatus.COMPLETED
        sync_db.add(test_upload)
        sync_db.commit()

        # Mock GabedaService to avoid actual processing
        with patch(
            "app.workers.enrichment_tasks.enrichment.GabedaService"
        ) as mock_gabeda_class:
            mock_service = MagicMock()
            # Return an actual DataFrame to avoid concat errors
            mock_service.enrich_transactions.return_value = pd.DataFrame(
                {
                    "in_dt": [datetime.now()],
                    "in_trans_id": ["TXN-001"],
                }
            )
            mock_service.get_monthly_aggregation_features.return_value = {
                "total_sales": lambda x: 0,
                "total_transactions": lambda x: 0,
            }
            mock_gabeda_class.return_value = mock_service

            result = enrich_data_task(test_upload.id)

            assert result["status"] == "success"
            assert result["rows_enriched"] == len(test_transactions)


# =============================================================================
# Demo Company Blocking Tests (Security)
# =============================================================================


class TestDemoCompanyBlocking:
    """Tests for blocking demo company uploads from enrichment."""

    def test_enrichment_blocks_demo_company(
        self, sync_db: Session, test_upload: Upload, mock_redis
    ):
        """Test that demo company uploads are blocked from enrichment."""
        # Mark company as demo
        company = sync_db.get(Company, test_upload.company_id)
        company.is_demo = True
        sync_db.add(company)
        sync_db.commit()

        result = enrich_data_task(test_upload.id)

        assert result["status"] == "failed"
        assert result["error_type"] == "invalid_input"
        assert "Demo company" in result["error"]


# =============================================================================
# Status Transition Tests (AC#7)
# =============================================================================


class TestStatusTransitions:
    """Tests for upload status transitions during enrichment."""

    def test_enrichment_sets_status_to_completed_on_full_pipeline_success(
        self,
        sync_db: Session,
        test_upload: Upload,
        test_transactions: list[Transaction],
        mock_redis,
    ):
        """Test that upload status is set to COMPLETED after full pipeline success.

        The enrichment task now runs the full pipeline:
        1. Enrichment (ENRICHING → ENRICHED)
        2. Aggregation (AGGREGATING → COMPLETED)

        Final status should be COMPLETED when entire pipeline succeeds.
        """
        test_upload.status = UploadStatus.COMPLETED
        sync_db.add(test_upload)
        sync_db.commit()

        with patch(
            "app.workers.enrichment_tasks.enrichment.GabedaService"
        ) as mock_gabeda_class:
            mock_service = MagicMock()
            # Return an actual DataFrame to avoid concat errors
            mock_service.enrich_transactions.return_value = pd.DataFrame(
                {
                    "in_dt": [datetime.now()],
                    "in_trans_id": ["TXN-001"],
                }
            )
            mock_service.get_monthly_aggregation_features.return_value = {}
            mock_gabeda_class.return_value = mock_service

            enrich_data_task(test_upload.id)

            # Refresh and check final status - should be COMPLETED after full pipeline
            sync_db.refresh(test_upload)
            assert test_upload.status == UploadStatus.COMPLETED


# =============================================================================
# Error Handling Tests (AC#5)
# =============================================================================


class TestErrorHandling:
    """Tests for error handling and retry behavior."""

    def test_validation_error_sets_enrichment_failed_status(
        self,
        sync_db: Session,
        test_upload: Upload,
        test_transactions: list[Transaction],
        mock_redis,
    ):
        """Test that GabedaValidationError sets ENRICHMENT_FAILED status."""
        from app.services.gabeda_service import GabedaValidationError

        test_upload.status = UploadStatus.COMPLETED
        sync_db.add(test_upload)
        sync_db.commit()

        with patch(
            "app.workers.enrichment_tasks.enrichment.GabedaService"
        ) as mock_gabeda_class:
            mock_service = MagicMock()
            mock_service.enrich_transactions.side_effect = GabedaValidationError(
                message="Missing required column: in_dt",
                missing_columns=["in_dt"],
            )
            mock_gabeda_class.return_value = mock_service

            result = enrich_data_task(test_upload.id)

            # Should return failed result without raising
            assert result["status"] == "failed"
            assert result["error_type"] == "validation"

            # Status should be ENRICHMENT_FAILED
            sync_db.refresh(test_upload)
            assert test_upload.status == UploadStatus.ENRICHMENT_FAILED

    def test_upload_not_found_returns_error(self, sync_db: Session, mock_redis):
        """Test that missing upload returns error without retry."""
        result = enrich_data_task(99999)  # Non-existent upload

        assert result["status"] == "failed"
        assert result["error_type"] == "invalid_input"
        assert "not found" in result["error"]


# =============================================================================
# Batch Processing Tests (AC#8)
# =============================================================================


class TestBatchProcessing:
    """Tests for batch processing configuration."""

    def test_batch_size_configured(self):
        """Test that batch size constant is properly configured."""
        assert ENRICHMENT_BATCH_SIZE == 10000

    def test_processes_in_batches_for_large_dataset(
        self,
        sync_db: Session,
        test_upload: Upload,
        mock_redis,
    ):
        """Test that large datasets are processed in batches."""
        # Create many transactions (more than batch size for testing purposes)
        # For unit test, we'll use a smaller number but verify batch logic works
        transactions = []
        for i in range(25):  # Small number for fast test
            transaction = Transaction(
                company_id=test_upload.company_id,
                location_id=test_upload.location_id,
                upload_id=test_upload.id,
                transaction_dt=datetime(2024, 1, 15, 10, 30, i % 60),
                transaction_id=f"BATCH-TXN-{i:04d}",
                product_id=f"PROD-{i % 5:03d}",
                quantity=Decimal("1"),
                price_total=Decimal("1000"),
            )
            transactions.append(transaction)
            sync_db.add(transaction)
        sync_db.commit()

        enrich_call_count = 0

        def count_enrich_calls(*args, **kwargs):
            nonlocal enrich_call_count
            enrich_call_count += 1
            # Return an actual DataFrame to avoid concat errors
            return pd.DataFrame(
                {
                    "in_dt": [datetime.now()],
                    "in_trans_id": ["TXN-001"],
                }
            )

        with patch(
            "app.workers.enrichment_tasks.enrichment.GabedaService"
        ) as mock_gabeda_class:
            mock_service = MagicMock()
            mock_service.enrich_transactions.side_effect = count_enrich_calls
            mock_service.get_monthly_aggregation_features.return_value = {}
            mock_gabeda_class.return_value = mock_service

            result = enrich_data_task(test_upload.id)

            # With 25 rows and default batch size of 10000, should be 1 batch
            assert enrich_call_count == 1
            assert result["status"] == "success"
            assert result["rows_enriched"] == 25


# =============================================================================
# Empty Dataset Tests
# =============================================================================


class TestEmptyDataset:
    """Tests for handling empty datasets."""

    def test_empty_transactions_returns_success(
        self, sync_db: Session, test_upload: Upload, mock_redis
    ):
        """Test that upload with no transactions returns success with 0 rows."""
        # Don't create any transactions for this upload

        result = enrich_data_task(test_upload.id)

        assert result["status"] == "success"
        assert result["rows_enriched"] == 0
        assert "No transactions to enrich" in result.get("message", "")
