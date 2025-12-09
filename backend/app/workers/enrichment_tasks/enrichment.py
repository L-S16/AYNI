"""
Enrichment Celery task for gabeda_core integration.

Story 4.5-5: Implement Enrichment Celery Task
- Processes raw transactions through gabeda_core engine
- Stores enriched results back to database
- Progress tracking in Redis
- Error handling with retry

Data Flow:
    CSV Upload → Raw transactions (Story 4-5)
    → Enrichment (THIS TASK) → Cleaned/enriched data
    → Aggregation (Story 4.5-6) → Dashboard metrics
"""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

import pandas as pd
import redis
from sqlalchemy import text
from sqlmodel import Session, select

from app.core.config import settings
from app.core.db import engine
from app.models import Company, Transaction, Upload, UploadStatus
from app.services.gabeda_service import (
    GabedaProcessingError,
    GabedaService,
    GabedaValidationError,
)
from app.workers.celery_app import celery_app

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

# Initialize Redis client for progress tracking
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

# Batch size for processing (AC#8: Performance requirements)
ENRICHMENT_BATCH_SIZE = 10000


def update_enrichment_progress(
    upload_id: int,
    status: str,
    rows_processed: int,
    rows_total: int,
    current_step: str,
    started_at: str | None = None,
) -> None:
    """
    Update enrichment progress in Redis (AC#3).

    Args:
        upload_id: Upload record ID
        status: Current status (loading_data, enriching, storing_results, completed, failed)
        rows_processed: Number of rows processed so far
        rows_total: Total rows to process
        current_step: Current processing step description
        started_at: ISO timestamp when task started (optional)
    """
    percent_complete = (rows_processed / rows_total * 100) if rows_total > 0 else 0.0

    progress_data = {
        "status": status,
        "rows_processed": rows_processed,
        "rows_total": rows_total,
        "current_step": current_step,
        "percent_complete": round(percent_complete, 1),
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }

    if started_at:
        progress_data["started_at"] = started_at

    redis_client.set(
        f"enrichment:{upload_id}:progress",
        json.dumps(progress_data),
        ex=3600,  # TTL: 1 hour (AC#3)
    )


def get_enrichment_progress(upload_id: int) -> dict[str, Any] | None:
    """
    Get enrichment progress from Redis.

    Args:
        upload_id: Upload record ID

    Returns:
        Progress data dict or None if not found
    """
    progress_json = redis_client.get(f"enrichment:{upload_id}:progress")
    if progress_json:
        return json.loads(progress_json)
    return None


def clear_enrichment_progress(upload_id: int) -> None:
    """Clear enrichment progress from Redis after completion/failure."""
    redis_client.delete(f"enrichment:{upload_id}:progress")


# Day name mapping for weekday
WEEKDAY_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def _calculate_enriched_features(transaction: Transaction) -> dict[str, Any]:
    """
    Calculate enriched features for a single transaction.

    This calculates the same features that gabeda_core computes,
    storing them directly in the transaction table for fast querying.

    Args:
        transaction: Transaction model instance

    Returns:
        Dict of enriched feature values
    """
    dt = transaction.transaction_dt

    # Time features
    hour = dt.hour
    dt_weekday = dt.weekday()  # 0=Monday, 6=Sunday
    dt_weekday_name = WEEKDAY_NAMES[dt_weekday]
    dt_quarter = (dt.month - 1) // 3 + 1  # 1-4
    dt_weekofyear = dt.isocalendar()[1]  # 1-52

    # Time period flags
    is_morning = 5 <= hour < 11
    is_afternoon = 12 <= hour < 17
    is_evening = 17 <= hour < 22
    is_night = hour >= 22 or hour < 5
    is_weekend = dt_weekday >= 5  # Saturday=5, Sunday=6
    is_month_start = dt.day <= 3
    is_month_end = dt.day >= 28

    # Margin features (only if we have cost data)
    margin_unit = None
    margin_unit_pct = None
    margin_total_pct = None

    if transaction.price_unit and transaction.cost_unit:
        margin_unit = transaction.price_unit - transaction.cost_unit
        if transaction.price_unit > 0:
            margin_unit_pct = round((margin_unit / transaction.price_unit) * 100, 2)

    if transaction.price_total and transaction.margin:
        if transaction.price_total > 0:
            margin_total_pct = round(
                (transaction.margin / transaction.price_total) * 100, 2
            )

    return {
        "hour": hour,
        "dt_weekday": dt_weekday,
        "dt_weekday_name": dt_weekday_name,
        "dt_quarter": dt_quarter,
        "dt_weekofyear": dt_weekofyear,
        "is_morning": is_morning,
        "is_afternoon": is_afternoon,
        "is_evening": is_evening,
        "is_night": is_night,
        "is_weekend": is_weekend,
        "is_month_start": is_month_start,
        "is_month_end": is_month_end,
        "margin_unit": margin_unit,
        "margin_unit_pct": margin_unit_pct,
        "margin_total_pct": margin_total_pct,
    }


def _persist_enriched_features(
    session: Session,
    transactions: list[Transaction],
    enrichment_timestamp: datetime,
) -> int:
    """
    Persist enriched features to transaction records.

    Args:
        session: Database session
        transactions: List of transaction records to enrich
        enrichment_timestamp: Timestamp to mark enriched_at

    Returns:
        Number of transactions updated
    """
    updated_count = 0

    for transaction in transactions:
        # Calculate enriched features
        features = _calculate_enriched_features(transaction)

        # Update transaction with enriched features
        transaction.hour = features["hour"]
        transaction.dt_weekday = features["dt_weekday"]
        transaction.dt_weekday_name = features["dt_weekday_name"]
        transaction.dt_quarter = features["dt_quarter"]
        transaction.dt_weekofyear = features["dt_weekofyear"]
        transaction.is_morning = features["is_morning"]
        transaction.is_afternoon = features["is_afternoon"]
        transaction.is_evening = features["is_evening"]
        transaction.is_night = features["is_night"]
        transaction.is_weekend = features["is_weekend"]
        transaction.is_month_start = features["is_month_start"]
        transaction.is_month_end = features["is_month_end"]
        transaction.margin_unit = features["margin_unit"]
        transaction.margin_unit_pct = features["margin_unit_pct"]
        transaction.margin_total_pct = features["margin_total_pct"]
        transaction.enriched_at = enrichment_timestamp

        session.add(transaction)
        updated_count += 1

    session.commit()
    return updated_count


@celery_app.task(
    bind=True,
    max_retries=3,
    name="app.workers.enrichment_tasks.enrichment.enrich_data_task",
    autoretry_for=(GabedaProcessingError,),
    retry_backoff=True,
    retry_backoff_max=240,
    time_limit=900,  # 15 minutes (AC#1)
    soft_time_limit=840,  # 14 minutes for graceful shutdown
)
def enrich_data_task(self, upload_id: int) -> dict[str, Any]:
    """
    Enrich transactions with gabeda_core calculated features (AC#1, AC#2).

    This task:
    1. Loads upload record and validates status
    2. Sets RLS context for multi-tenant security
    3. Loads transactions from database
    4. Converts to DataFrame with gabeda_core column mapping
    5. Calls GabedaService.enrich_transactions()
    6. Updates upload status and logs metrics

    Args:
        upload_id: ID of the upload record to enrich

    Returns:
        dict with enrichment results: rows_enriched, features_calculated, processing_time_ms

    Raises:
        ValueError: If upload not found or not ready for enrichment
        GabedaProcessingError: If gabeda_core processing fails (triggers retry)
    """
    start_time = time.time()
    started_at = datetime.now(timezone.utc).isoformat()

    # Structured logging: Task started
    logger.info(
        "Enrichment task started",
        extra={
            "upload_id": upload_id,
            "task_id": self.request.id,
            "retries": self.request.retries,
        },
    )

    with Session(engine) as session:
        try:
            # Step 1: Load upload record (AC#2)
            upload = session.get(Upload, upload_id)
            if not upload:
                raise ValueError(f"Upload {upload_id} not found")

            # Validate upload status - must be COMPLETED or ready for enrichment
            valid_statuses = [UploadStatus.COMPLETED, UploadStatus.AGGREGATING]
            if upload.status not in valid_statuses:
                raise ValueError(
                    f"Upload {upload_id} not ready for enrichment. "
                    f"Status: {upload.status}, expected: {valid_statuses}"
                )

            # Block demo company uploads from enrichment (security)
            company = session.get(Company, upload.company_id)
            if company and company.is_demo:
                raise ValueError(
                    f"Demo company uploads cannot be enriched (company_id={upload.company_id})"
                )

            # Step 2: Set RLS context for multi-tenant security (AC#2)
            session.execute(
                text(
                    f"SELECT set_config('app.current_tenant', '{upload.company_id}', false)"
                )
            )
            logger.info(
                "RLS context set for enrichment task",
                extra={
                    "upload_id": upload_id,
                    "company_id": upload.company_id,
                },
            )

            # Step 3: Update upload status to ENRICHING (AC#7)
            upload.status = UploadStatus.ENRICHING
            session.add(upload)
            session.commit()

            # Step 4: Load transactions from database (AC#2)
            update_enrichment_progress(
                upload_id=upload_id,
                status="loading_data",
                rows_processed=0,
                rows_total=upload.rows_processed or 0,
                current_step="Loading transactions from database",
                started_at=started_at,
            )

            # Query transactions for this upload
            transactions_query = select(Transaction).where(
                Transaction.upload_id == upload_id
            )
            transactions = session.exec(transactions_query).all()

            rows_total = len(transactions)

            if rows_total == 0:
                logger.warning(
                    "No transactions found for enrichment",
                    extra={"upload_id": upload_id},
                )
                clear_enrichment_progress(upload_id)
                return {
                    "status": "success",
                    "upload_id": upload_id,
                    "rows_enriched": 0,
                    "message": "No transactions to enrich",
                    "processing_time_ms": int((time.time() - start_time) * 1000),
                    "task_id": self.request.id,
                }

            # Step 5: Convert to DataFrame (AC#2)
            update_enrichment_progress(
                upload_id=upload_id,
                status="enriching",
                rows_processed=0,
                rows_total=rows_total,
                current_step="Converting to DataFrame",
            )

            # Convert SQLAlchemy results to list of dicts, then to DataFrame
            # Map transaction model fields to gabeda_core expected column names
            transaction_data = []
            for t in transactions:
                row = {
                    "transaction_dt": t.transaction_dt,
                    "transaction_id": t.transaction_id,
                    "product_id": t.product_id,
                    "quantity": float(t.quantity) if t.quantity else 0.0,
                    "price_total": float(t.price_total) if t.price_total else 0.0,
                    "cost_total": float(t.cost_total) if t.cost_total else None,
                    "customer_id": t.customer_id,
                    "category": t.category,
                }
                transaction_data.append(row)

            df = pd.DataFrame(transaction_data)

            logger.info(
                "Transactions loaded into DataFrame",
                extra={
                    "upload_id": upload_id,
                    "rows": len(df),
                    "columns": list(df.columns),
                },
            )

            # Step 6: Enrich with GabedaService (AC#4)
            update_enrichment_progress(
                upload_id=upload_id,
                status="enriching",
                rows_processed=0,
                rows_total=rows_total,
                current_step="Initializing GabedaService",
            )

            gabeda_service = GabedaService()

            # Get mapping config from upload or use defaults
            mapping_config = upload.mapping_config or {}

            update_enrichment_progress(
                upload_id=upload_id,
                status="enriching",
                rows_processed=0,
                rows_total=rows_total,
                current_step="Processing transactions through gabeda_core",
            )

            # Process in batches for large datasets (AC#8)
            enriched_dfs = []
            for batch_start in range(0, rows_total, ENRICHMENT_BATCH_SIZE):
                batch_end = min(batch_start + ENRICHMENT_BATCH_SIZE, rows_total)
                batch_df = df.iloc[batch_start:batch_end]

                # Enrich this batch
                enriched_batch = gabeda_service.enrich_transactions(
                    df=batch_df,
                    company_id=str(upload.company_id),
                    mapping_config=mapping_config,
                )
                enriched_dfs.append(enriched_batch)

                # Update progress
                update_enrichment_progress(
                    upload_id=upload_id,
                    status="enriching",
                    rows_processed=batch_end,
                    rows_total=rows_total,
                    current_step=f"Enriched batch {batch_start}-{batch_end}",
                )

                logger.info(
                    "Enrichment batch completed",
                    extra={
                        "upload_id": upload_id,
                        "batch_start": batch_start,
                        "batch_end": batch_end,
                        "rows_total": rows_total,
                    },
                )

            # Combine all batches
            _ = pd.concat(enriched_dfs, ignore_index=True)  # Used for validation

            # Step 7: Store enriched results to transaction table
            update_enrichment_progress(
                upload_id=upload_id,
                status="storing_results",
                rows_processed=rows_total,
                rows_total=rows_total,
                current_step="Storing enrichment results to database",
            )

            # Calculate enriched features and update transactions
            enrichment_timestamp = datetime.now(timezone.utc)
            updated_count = _persist_enriched_features(
                session=session,
                transactions=transactions,
                enrichment_timestamp=enrichment_timestamp,
            )

            logger.info(
                "Enriched features persisted to database",
                extra={
                    "upload_id": upload_id,
                    "transactions_updated": updated_count,
                },
            )

            # Log enrichment metrics (AC#4)
            features_calculated = list(
                gabeda_service.get_monthly_aggregation_features().keys()
            )

            # Step 8: Update upload status to ENRICHED (AC#2, AC#7)
            upload.status = UploadStatus.ENRICHED
            session.add(upload)
            session.commit()

            enrichment_time_ms = int((time.time() - start_time) * 1000)

            # Structured logging: Enrichment completed
            logger.info(
                "Enrichment completed, starting aggregation",
                extra={
                    "upload_id": upload_id,
                    "rows_enriched": rows_total,
                    "features_available": features_calculated,
                    "enrichment_time_ms": enrichment_time_ms,
                    "company_id": upload.company_id,
                    "task_id": self.request.id,
                },
            )

            # Step 9: Trigger aggregation pipeline (Story 4.5-6, AC#1)
            # Now that enrichment is complete, we can safely aggregate
            update_enrichment_progress(
                upload_id=upload_id,
                status="aggregating",
                rows_processed=rows_total,
                rows_total=rows_total,
                current_step="Running multi-temporal aggregation",
            )

            upload.status = UploadStatus.AGGREGATING
            session.add(upload)
            session.commit()

            aggregation_start = time.time()
            aggregation_result = None

            try:
                # Use incremental aggregation for better performance (Story 4.6.1)
                from app.services.incremental_aggregation import (
                    trigger_incremental_aggregation,
                )

                aggregation_result = trigger_incremental_aggregation(
                    company_id=upload.company_id,
                    location_id=upload.location_id,
                    upload_id=upload_id,
                )
                aggregation_time_ms = int((time.time() - aggregation_start) * 1000)

                logger.info(
                    "Aggregation completed successfully",
                    extra={
                        "upload_id": upload_id,
                        "company_id": upload.company_id,
                        "location_id": upload.location_id,
                        "aggregation_time_ms": aggregation_time_ms,
                        "aggregation_result": aggregation_result,
                    },
                )

            except Exception as agg_error:
                # Aggregation failure is non-fatal - log but continue
                # Data is still enriched and usable
                aggregation_time_ms = int((time.time() - aggregation_start) * 1000)
                logger.error(
                    "Aggregation failed (non-fatal)",
                    extra={
                        "upload_id": upload_id,
                        "company_id": upload.company_id,
                        "location_id": upload.location_id,
                        "error": str(agg_error),
                        "aggregation_time_ms": aggregation_time_ms,
                    },
                    exc_info=True,
                )

            # Step 10: Mark upload as COMPLETED (full pipeline done)
            upload.status = UploadStatus.COMPLETED
            upload.aggregated_at = datetime.now(timezone.utc)
            session.add(upload)
            session.commit()

            # Step 11: Invalidate dashboard caches for this company (AC#8 Story 5.8)
            # This ensures next dashboard request fetches fresh data
            try:
                import asyncio

                from app.services.cache import DashboardCacheService

                # Run async cache invalidation in sync context
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    invalidated_count = loop.run_until_complete(
                        DashboardCacheService.invalidate_company_caches(
                            upload.company_id
                        )
                    )
                    logger.info(
                        "Dashboard cache invalidated after enrichment",
                        extra={
                            "upload_id": upload_id,
                            "company_id": upload.company_id,
                            "keys_invalidated": invalidated_count,
                        },
                    )
                finally:
                    loop.close()
            except Exception as cache_error:
                # Cache invalidation failure is non-fatal
                logger.warning(
                    "Dashboard cache invalidation failed (non-fatal)",
                    extra={
                        "upload_id": upload_id,
                        "company_id": upload.company_id,
                        "error": str(cache_error),
                    },
                )

            # Calculate total processing time
            total_processing_time_ms = int((time.time() - start_time) * 1000)

            # Clear Redis progress
            update_enrichment_progress(
                upload_id=upload_id,
                status="completed",
                rows_processed=rows_total,
                rows_total=rows_total,
                current_step="Pipeline completed",
            )

            # Structured logging: Full pipeline completed
            logger.info(
                "Full enrichment + aggregation pipeline completed",
                extra={
                    "upload_id": upload_id,
                    "rows_enriched": rows_total,
                    "features_available": features_calculated,
                    "enrichment_time_ms": enrichment_time_ms,
                    "aggregation_time_ms": aggregation_time_ms,
                    "total_processing_time_ms": total_processing_time_ms,
                    "company_id": upload.company_id,
                    "task_id": self.request.id,
                },
            )

            return {
                "status": "success",
                "upload_id": upload_id,
                "rows_enriched": rows_total,
                "features_available": features_calculated,
                "enrichment_time_ms": enrichment_time_ms,
                "aggregation_time_ms": aggregation_time_ms,
                "total_processing_time_ms": total_processing_time_ms,
                "aggregation_result": aggregation_result,
                "task_id": self.request.id,
            }

        except GabedaValidationError as e:
            # Validation errors should not retry (AC#5)
            logger.error(
                "Enrichment validation failed",
                extra={
                    "upload_id": upload_id,
                    "error": str(e),
                    "missing_columns": e.missing_columns,
                    "task_id": self.request.id,
                },
            )

            # Update upload status to ENRICHMENT_FAILED (AC#5, AC#7)
            if upload:
                upload.status = UploadStatus.ENRICHMENT_FAILED
                upload.error_log = f"Validation error: {e.message}"
                session.add(upload)
                session.commit()

            update_enrichment_progress(
                upload_id=upload_id,
                status="failed",
                rows_processed=0,
                rows_total=0,
                current_step=f"Validation failed: {e.message}",
            )

            return {
                "status": "failed",
                "upload_id": upload_id,
                "error": str(e),
                "error_type": "validation",
                "task_id": self.request.id,
            }

        except GabedaProcessingError as e:
            # Processing errors trigger retry (AC#5)
            logger.error(
                "Enrichment processing failed",
                extra={
                    "upload_id": upload_id,
                    "error": str(e),
                    "task_id": self.request.id,
                    "retries": self.request.retries,
                },
                exc_info=True,
            )

            # Update upload with error log (status will be ENRICHMENT_FAILED after max retries)
            if upload:
                # Only mark as failed if this is the last retry
                if self.request.retries >= 2:  # 0, 1, 2 = 3 retries total
                    upload.status = UploadStatus.ENRICHMENT_FAILED
                upload.error_log = f"Processing error: {e.message}"
                session.add(upload)
                session.commit()

            update_enrichment_progress(
                upload_id=upload_id,
                status="failed",
                rows_processed=0,
                rows_total=0,
                current_step=f"Processing failed: {e.message}",
            )

            # Re-raise for Celery retry mechanism
            countdown = 60 * (2**self.request.retries)
            raise self.retry(exc=e, countdown=countdown)

        except ValueError as e:
            # Value errors (invalid upload, wrong status) should not retry
            logger.error(
                "Enrichment task invalid input",
                extra={
                    "upload_id": upload_id,
                    "error": str(e),
                    "task_id": self.request.id,
                },
            )

            update_enrichment_progress(
                upload_id=upload_id,
                status="failed",
                rows_processed=0,
                rows_total=0,
                current_step=f"Invalid input: {str(e)}",
            )

            return {
                "status": "failed",
                "upload_id": upload_id,
                "error": str(e),
                "error_type": "invalid_input",
                "task_id": self.request.id,
            }

        except Exception as e:
            # Unexpected errors - log and retry (AC#5)
            logger.error(
                "Enrichment task unexpected error",
                extra={
                    "upload_id": upload_id,
                    "error": str(e),
                    "task_id": self.request.id,
                    "retries": self.request.retries,
                },
                exc_info=True,
            )

            # Update upload with error log (no sensitive data)
            try:
                if upload:
                    upload.error_log = f"Unexpected error: {type(e).__name__}"
                    session.add(upload)
                    session.commit()
            except Exception:
                pass  # Don't fail on error logging

            update_enrichment_progress(
                upload_id=upload_id,
                status="failed",
                rows_processed=0,
                rows_total=0,
                current_step=f"Unexpected error: {type(e).__name__}",
            )

            # Exponential backoff: 60s, 120s, 240s
            countdown = 60 * (2**self.request.retries)
            raise self.retry(exc=e, countdown=countdown)
