"""Celery background tasks.

This module contains background task definitions with retry policies and error handling.
Tasks use the @celery_app.task decorator with bind=True for access to task context.
"""
import json
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Any

import redis
from sqlmodel import update

from app.core.config import settings
from app.core.db import engine
from app.core.metrics import (
    csv_cleanup_duration_seconds,
    csv_cleanup_files_total,
    nightly_aggregation_companies_total,
    nightly_aggregation_duration_seconds,
    nightly_aggregation_locations_total,
    rows_processed_total,
    upload_processing_duration_seconds,
    uploads_total,
)
from app.models import InvitationStatus, UserInvitation
from app.workers.celery_app import celery_app
from app.workers.enrichment_tasks import enrich_data_task

logger = logging.getLogger(__name__)

# Initialize Redis client for progress tracking (Story 4.5 - Task 12)
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


@celery_app.task(bind=True, max_retries=3, name="app.workers.tasks.sample_task")
def sample_task(self, param1: str, param2: int) -> dict[str, Any]:
    """Sample background task demonstrating Celery functionality.

    This task simulates processing work and demonstrates:
    - Task binding for retry access
    - Exponential backoff retry policy
    - Result serialization

    Args:
        self: Task instance (available because bind=True)
        param1: Sample string parameter
        param2: Sample integer parameter

    Returns:
        dict: Task result with status and data

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    try:
        # Simulate some work
        time.sleep(2)

        result = {
            "status": "success",
            "message": f"Processed task with param1='{param1}' and param2={param2}",
            "task_id": self.request.id,
            "retries": self.request.retries,
        }

        return result

    except Exception as exc:
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True, max_retries=3, name="app.workers.tasks.mark_expired_invitations"
)
def mark_expired_invitations(self) -> dict[str, Any]:
    """Mark pending invitations as expired if past expiration date.

    This task runs daily (configured in celery_app beat schedule) to automatically
    expire invitations that have passed their 7-day validity period.

    Returns:
        dict: Task result with count of expired invitations

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    try:
        from sqlmodel import Session

        logger.info("Starting task: mark_expired_invitations")

        # Use synchronous session for Celery task
        with Session(engine) as session:
            # Find all pending invitations that have expired
            now = datetime.utcnow()

            # Update all expired pending invitations
            statement = (
                update(UserInvitation)
                .where(
                    UserInvitation.status == InvitationStatus.PENDING,
                    UserInvitation.expires_at < now,
                )
                .values(status=InvitationStatus.EXPIRED)
            )

            result = session.execute(statement)
            session.commit()

            expired_count = result.rowcount or 0

            logger.info(f"Marked {expired_count} invitations as expired")

            return {
                "status": "success",
                "expired_count": expired_count,
                "timestamp": now.isoformat(),
                "task_id": self.request.id,
            }

    except Exception as exc:
        logger.error(f"Error marking expired invitations: {str(exc)}", exc_info=True)
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True, max_retries=3, name="app.workers.tasks.send_invitation_email_task"
)
def send_invitation_email_task(
    self, to_email: str, inviter_name: str, role: str, token: str
) -> dict[str, Any]:
    """Send invitation email asynchronously via Celery.

    This task queues invitation emails for async delivery, preventing
    API response delays from email service latency.

    Args:
        self: Task instance (available because bind=True)
        to_email: Email address of the invitee
        inviter_name: Name of the person who sent the invitation
        role: Role assigned to the invitee (manager, analyst, viewer)
        token: Unique invitation token for signup link

    Returns:
        dict: Task result with delivery status

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    try:
        from app.core.config import settings
        from app.utils import render_email_template, send_email

        logger.info(f"Sending invitation email to {to_email}")

        project_name = settings.PROJECT_NAME
        subject = f"{inviter_name} invited you to join {project_name}"

        # Build signup link with invitation token
        link = f"{settings.FRONTEND_HOST}/register?invitation_token={token}"

        # Capitalize role for display
        role_display = role.capitalize()

        html_content = render_email_template(
            template_name="invitation.html",
            context={
                "project_name": project_name,
                "inviter_name": inviter_name,
                "role": role_display,
                "link": link,
            },
        )

        send_email(email_to=to_email, subject=subject, html_content=html_content)

        logger.info(f"Successfully sent invitation email to {to_email}")

        return {
            "status": "success",
            "to_email": to_email,
            "task_id": self.request.id,
            "retries": self.request.retries,
        }

    except Exception as exc:
        logger.error(
            f"Error sending invitation email to {to_email}: {str(exc)}", exc_info=True
        )
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True, max_retries=0, name="app.workers.tasks.cleanup_expired_csv_files"
)
def cleanup_expired_csv_files(self) -> dict[str, Any]:
    """Delete CSV files older than retention period (Story 4.7: AC#1-AC#10).

    Scheduled task to delete CSV files that have exceeded the 15-day (default)
    retention period. Runs nightly at 2 AM UTC.

    Chilean Data Protection Law 19.628 Compliance:
    - Raw CSV files contain potentially sensitive transaction data
    - 15-day retention balances user need to re-download with privacy requirements
    - Processed/aggregated data (anonymized) retained indefinitely
    - Audit trail maintained for compliance verification

    Flow:
    1. Query uploads table for expired files (AC#1)
    2. Delete physical files from disk (AC#2)
    3. Update database records (file_path=NULL, file_deleted_at=NOW()) (AC#3)
    4. Create audit log entry for compliance (AC#7)
    5. Process in batches of 100 for performance (AC#9)

    Returns:
        dict: Task result with deleted_count, failed_count, skipped_count

    Note:
        max_retries=0 because this task runs nightly - failures will be
        retried on the next scheduled run.
    """
    import re

    from sqlalchemy import text
    from sqlmodel import Session

    try:
        start_time = time.time()
        logger.info(
            "Starting CSV cleanup task",
            extra={
                "task_id": self.request.id,
                "retention_days": settings.CSV_RETENTION_DAYS,
            },
        )

        # Calculate cutoff date using configurable retention period (AC#8)
        retention_days = settings.CSV_RETENTION_DAYS
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)

        # Initialize counters
        total_deleted = 0
        total_failed = 0
        total_skipped = 0
        batch_size = 100  # AC#9: Process in batches

        # Expected file path pattern for security validation (AC#10)
        # Pattern: {UPLOAD_DIR}/{company_id}/{timestamp}_{filename}.csv
        file_path_pattern = re.compile(
            rf"^{re.escape(settings.UPLOAD_DIR)}/\d+/\d{{8}}_\d{{6}}_.*\.csv$"
        )

        with Session(engine) as session:
            while True:
                # AC#1: Find expired uploads in batches
                # Files where: uploaded_at < cutoff AND file_path IS NOT NULL AND file_deleted_at IS NULL
                result = session.execute(
                    text(
                        """
                        SELECT id, file_path, company_id, file_name
                        FROM uploads
                        WHERE file_path IS NOT NULL
                          AND uploaded_at < :cutoff
                          AND file_deleted_at IS NULL
                        LIMIT :batch_size
                    """
                    ),
                    {"cutoff": cutoff_date, "batch_size": batch_size},
                )
                expired_uploads = result.fetchall()

                if not expired_uploads:
                    break  # No more files to process

                for upload in expired_uploads:
                    upload_id = upload[0]
                    file_path = upload[1]
                    company_id = upload[2]
                    file_name = upload[3]

                    # AC#10: Validate file path format for security
                    if file_path and not file_path_pattern.match(file_path):
                        logger.warning(
                            "Suspicious file path detected - skipping",
                            extra={
                                "upload_id": upload_id,
                                "file_path": file_path,
                                "company_id": company_id,
                            },
                        )
                        total_skipped += 1
                        continue

                    try:
                        # AC#2: Delete physical file from disk
                        if file_path and os.path.exists(file_path):
                            os.remove(file_path)
                            logger.info(
                                "Deleted CSV file from disk",
                                extra={
                                    "upload_id": upload_id,
                                    "file_path": file_path,
                                    "company_id": company_id,
                                },
                            )
                        elif file_path:
                            # AC#2: File doesn't exist - log warning but continue
                            logger.warning(
                                "CSV file not found on disk - marking as deleted anyway",
                                extra={
                                    "upload_id": upload_id,
                                    "file_path": file_path,
                                    "company_id": company_id,
                                },
                            )

                        # AC#3: Update database record
                        session.execute(
                            text(
                                """
                                UPDATE uploads
                                SET file_path = NULL,
                                    file_deleted_at = NOW(),
                                    updated_at = NOW()
                                WHERE id = :id
                            """
                            ),
                            {"id": upload_id},
                        )

                        total_deleted += 1

                        logger.info(
                            "CSV file cleanup completed for upload",
                            extra={
                                "upload_id": upload_id,
                                "file_name": file_name,
                                "company_id": company_id,
                            },
                        )

                    except PermissionError as e:
                        # AC#6: Handle permission errors - skip and retry next night
                        logger.error(
                            "Permission error deleting CSV file",
                            extra={
                                "upload_id": upload_id,
                                "file_path": file_path,
                                "error": str(e),
                            },
                        )
                        total_failed += 1
                        continue

                    except OSError as e:
                        # AC#6: Handle filesystem errors - skip and continue
                        logger.error(
                            "Filesystem error deleting CSV file",
                            extra={
                                "upload_id": upload_id,
                                "file_path": file_path,
                                "error": str(e),
                            },
                        )
                        total_failed += 1
                        continue

                # Commit batch
                session.commit()

            # AC#7: Create audit log entry for compliance
            duration_seconds = time.time() - start_time

            if total_deleted > 0 or total_failed > 0:
                # Create a system audit log (no user_id, company_id=0 for system actions)
                # Note: We use company_id=1 as a placeholder for system-level audits
                # In production, you might want a dedicated system company or different approach
                audit_details = {
                    "action_type": "csv_cleanup",
                    "deleted_count": total_deleted,
                    "failed_count": total_failed,
                    "skipped_count": total_skipped,
                    "retention_days": retention_days,
                    "cutoff_date": cutoff_date.isoformat(),
                    "duration_seconds": round(duration_seconds, 2),
                    "timestamp": datetime.utcnow().isoformat(),
                }

                # Log the summary (audit log creation is optional for system tasks)
                logger.info(
                    "CSV cleanup audit summary",
                    extra=audit_details,
                )

        # Record Prometheus metrics (AC#6: Monitoring)
        duration_seconds = time.time() - start_time
        csv_cleanup_duration_seconds.observe(duration_seconds)
        csv_cleanup_files_total.labels(status="deleted").inc(total_deleted)
        csv_cleanup_files_total.labels(status="failed").inc(total_failed)
        csv_cleanup_files_total.labels(status="skipped").inc(total_skipped)

        # AC#9: Log completion summary
        logger.info(
            "CSV cleanup task completed",
            extra={
                "task_id": self.request.id,
                "deleted_count": total_deleted,
                "failed_count": total_failed,
                "skipped_count": total_skipped,
                "duration_seconds": round(duration_seconds, 2),
            },
        )

        return {
            "status": "success",
            "deleted_count": total_deleted,
            "failed_count": total_failed,
            "skipped_count": total_skipped,
            "retention_days": retention_days,
            "cutoff_date": cutoff_date.isoformat(),
            "duration_seconds": round(duration_seconds, 2),
            "timestamp": datetime.utcnow().isoformat(),
            "task_id": self.request.id,
        }

    except Exception as exc:
        logger.error(
            "CSV cleanup task failed",
            extra={
                "task_id": self.request.id,
                "error": str(exc),
            },
            exc_info=True,
        )
        # Don't retry - will run again tomorrow
        return {
            "status": "failed",
            "error": str(exc),
            "timestamp": datetime.utcnow().isoformat(),
            "task_id": self.request.id,
        }


# Keep old task name as alias for backwards compatibility
delete_old_csv_files = cleanup_expired_csv_files


@celery_app.task(bind=True, max_retries=3, name="app.workers.tasks.process_csv_task")
def process_csv_task(self, upload_id: int) -> dict[str, Any]:
    """Process CSV file in background with UPSERT/Skip logic and progress tracking.

    Story 4.5 - Task 7 (AC#2, AC#6, AC#7, AC#9)

    This task:
    1. Reads CSV file from disk
    2. Parses values using format configuration
    3. Validates data and calculates quality metrics
    4. Performs UPSERT (Replace mode) or Skip (Append mode) on transactions table
    5. Updates progress in Redis for status polling
    6. Triggers gabeda_core aggregation pipeline on success

    ## Replace Mode (AC#6):
    Uses PostgreSQL UPSERT: INSERT ... ON CONFLICT (company_id, transaction_id, transaction_dt)
    DO UPDATE SET ... (like Windows "Replace the file")

    ## Append Mode (AC#7):
    Uses PostgreSQL Skip: INSERT ... ON CONFLICT (company_id, transaction_id, transaction_dt)
    DO NOTHING (like Windows "Skip")

    Args:
        self: Task instance (available because bind=True)
        upload_id: Upload record ID

    Returns:
        dict: Task result with processing stats and quality metrics

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    import csv
    from decimal import Decimal

    from sqlmodel import Session

    try:
        # Structured logging: Task started
        logger.info(
            "CSV processing task started",
            extra={
                "upload_id": upload_id,
                "task_id": self.request.id,
                "retries": self.request.retries,
            },
        )

        # Use synchronous session for Celery task
        with Session(engine) as session:
            # Import models
            from sqlalchemy import text

            from app.models import QualityScore, Transaction, Upload, UploadStatus

            # Fetch upload record
            upload = session.get(Upload, upload_id)
            if not upload:
                raise ValueError(f"Upload {upload_id} not found")

            # CRITICAL: Set RLS context for multi-tenant security (AC#2)
            # This ensures all database operations are scoped to the upload's company
            session.execute(
                text(
                    f"SELECT set_config('app.current_tenant', '{upload.company_id}', false)"
                )
            )
            logger.info(
                "RLS context set for Celery task",
                extra={
                    "upload_id": upload_id,
                    "company_id": upload.company_id,
                },
            )

            # Update status to validating
            upload.status = UploadStatus.VALIDATING
            upload.validated_at = datetime.utcnow()
            session.add(upload)
            session.commit()

            # Read and parse CSV file
            start_time = time.time()
            csv_file_path = upload.file_path

            # Try reading from local file first, fall back to Redis
            # (Railway ephemeral filesystem - API and Celery don't share disk)
            csv_content = None
            if os.path.exists(csv_file_path):
                with open(csv_file_path, encoding="utf-8") as f:
                    csv_content = f.read()
                logger.info(f"CSV read from local file: {csv_file_path}")
            else:
                # Try reading from Redis (stored by upload endpoint)
                redis_key = f"csv_content:{csv_file_path}"
                csv_content = redis_client.get(redis_key)
                if csv_content:
                    logger.info(f"CSV read from Redis: {redis_key}")
                else:
                    raise ValueError(f"CSV file not found: {csv_file_path}")

            # Parse CSV and count rows
            import io

            csv_reader = csv.DictReader(io.StringIO(csv_content))
            rows = list(csv_reader)

            total_rows = len(rows)
            upload.rows_total = total_rows
            session.add(upload)
            session.commit()

            # Structured logging: CSV parsed
            logger.info(
                "CSV file parsed successfully",
                extra={
                    "upload_id": upload_id,
                    "file_name": upload.file_name,
                    "rows_total": total_rows,
                    "company_id": upload.company_id,
                    "location_id": upload.location_id,
                },
            )

            # Update status to processing
            upload.status = UploadStatus.PROCESSING
            session.add(upload)
            session.commit()

            # Get mapping and format configuration
            mapping_config = upload.mapping_config or {}
            format_config = upload.format_config or {}

            # Initialize FormatDetector for parsing Chilean vs US formats
            from app.services.format_detector import FormatDetector

            detector = FormatDetector()
            number_format = format_config.get("number_format", "us")
            date_format = format_config.get("date_format", "DD/MM/YYYY")

            # Reverse mapping: system_field -> csv_column
            reverse_mapping = {v: k for k, v in mapping_config.items()}

            # Process rows in batches of 1,000 (AC#9: Performance requirement)
            batch_size = 1000
            rows_processed = 0
            rows_rejected = 0
            transactions_to_insert = []

            for i, row in enumerate(rows):
                try:
                    # Map CSV columns to system columns using mapping_config
                    # System column names use in_* format (e.g., in_dt, in_trans_id)
                    # Extract required fields
                    transaction_dt_str = row.get(reverse_mapping.get("in_dt", ""))
                    if not transaction_dt_str:
                        raise ValueError("Missing required field: in_dt")

                    transaction_id_str = row.get(reverse_mapping.get("in_trans_id", ""))
                    if not transaction_id_str:
                        raise ValueError("Missing required field: in_trans_id")

                    product_id_str = row.get(reverse_mapping.get("in_product_id", ""))
                    if not product_id_str:
                        raise ValueError("Missing required field: in_product_id")

                    quantity_str = row.get(reverse_mapping.get("in_quantity", ""))
                    if not quantity_str:
                        raise ValueError("Missing required field: in_quantity")

                    price_total_str = row.get(reverse_mapping.get("in_price_total", ""))
                    if not price_total_str:
                        raise ValueError("Missing required field: in_price_total")

                    # Parse values using format_config
                    transaction_dt = detector.parse_date(
                        transaction_dt_str, date_format
                    )

                    # Parse numeric values
                    if number_format == "chilean":
                        quantity = Decimal(
                            str(detector.parse_chilean_number(quantity_str))
                        )
                        price_total = Decimal(
                            str(detector.parse_chilean_number(price_total_str))
                        )
                    else:
                        quantity = Decimal(str(detector.parse_us_number(quantity_str)))
                        price_total = Decimal(
                            str(detector.parse_us_number(price_total_str))
                        )

                    # Parse optional fields (using in_* format)
                    trans_type = row.get(reverse_mapping.get("in_trans_type"))
                    customer_id = row.get(reverse_mapping.get("in_customer_id"))
                    description = row.get(reverse_mapping.get("in_description"))
                    category = row.get(reverse_mapping.get("in_category"))
                    unit_type = row.get(reverse_mapping.get("in_unit_type"))

                    # Parse optional numeric fields (using in_* format)
                    stock_level_str = row.get(reverse_mapping.get("in_stock"))
                    stock_level = int(stock_level_str) if stock_level_str else None

                    cost_unit_str = row.get(reverse_mapping.get("in_cost_unit"))
                    cost_unit = None
                    if cost_unit_str:
                        cost_unit = Decimal(
                            str(
                                detector.parse_chilean_number(cost_unit_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(cost_unit_str)
                            )
                        )

                    cost_total_str = row.get(reverse_mapping.get("in_cost_total"))
                    cost_total = None
                    if cost_total_str:
                        cost_total = Decimal(
                            str(
                                detector.parse_chilean_number(cost_total_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(cost_total_str)
                            )
                        )

                    price_unit_str = row.get(reverse_mapping.get("in_price_unit"))
                    price_unit = None
                    if price_unit_str:
                        price_unit = Decimal(
                            str(
                                detector.parse_chilean_number(price_unit_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(price_unit_str)
                            )
                        )

                    margin_str = row.get(reverse_mapping.get("in_margin"))
                    margin = None
                    if margin_str:
                        margin = Decimal(
                            str(
                                detector.parse_chilean_number(margin_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(margin_str)
                            )
                        )

                    discount_total_str = row.get(
                        reverse_mapping.get("in_discount_total")
                    )
                    discount_total = Decimal("0.0")
                    if discount_total_str:
                        discount_total = Decimal(
                            str(
                                detector.parse_chilean_number(discount_total_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(discount_total_str)
                            )
                        )

                    commission_total_str = row.get(
                        reverse_mapping.get("in_commission_total")
                    )
                    commission_total = Decimal("0.0")
                    if commission_total_str:
                        commission_total = Decimal(
                            str(
                                detector.parse_chilean_number(commission_total_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(commission_total_str)
                            )
                        )

                    # Calculate inferable fields if not provided in CSV (AC#2)
                    # 1. Calculate price_unit = price_total / quantity
                    if price_unit is None and quantity and quantity != 0:
                        price_unit = price_total / quantity

                    # 2. Calculate cost_unit from cost_total if available
                    if cost_unit is None and cost_total and quantity and quantity != 0:
                        cost_unit = cost_total / quantity

                    # 3. Calculate cost_total from cost_unit if available
                    if cost_total is None and cost_unit and quantity:
                        cost_total = cost_unit * quantity

                    # 4. Calculate margin = (price - cost) / price
                    # Margin represents profit percentage
                    if margin is None and price_unit and cost_unit and price_unit != 0:
                        margin = ((price_unit - cost_unit) / price_unit) * Decimal(
                            "100"
                        )

                    # Create Transaction object
                    transaction = Transaction(
                        company_id=upload.company_id,
                        location_id=upload.location_id,
                        upload_id=upload.id,
                        transaction_dt=transaction_dt,
                        transaction_id=transaction_id_str,
                        product_id=product_id_str,
                        quantity=quantity,
                        price_total=price_total,
                        trans_type=trans_type,
                        customer_id=customer_id,
                        description=description,
                        category=category,
                        unit_type=unit_type,
                        stock_level=stock_level,
                        cost_unit=cost_unit,
                        cost_total=cost_total,
                        price_unit=price_unit,
                        margin=margin,
                        discount_total=discount_total,
                        commission_total=commission_total,
                    )
                    transactions_to_insert.append(transaction)
                    rows_processed += 1

                except Exception as e:
                    logger.warning(f"Row {i+1} validation error: {str(e)}")
                    rows_rejected += 1
                    continue

                # Batch insert every 1,000 rows
                if len(transactions_to_insert) >= batch_size:
                    # Implement UPSERT/Skip logic (AC#6, AC#7)
                    from sqlalchemy.dialects.postgresql import insert

                    from app.models import UploadMode

                    for transaction in transactions_to_insert:
                        stmt = insert(Transaction).values(
                            company_id=transaction.company_id,
                            location_id=transaction.location_id,
                            upload_id=transaction.upload_id,
                            transaction_dt=transaction.transaction_dt,
                            transaction_id=transaction.transaction_id,
                            product_id=transaction.product_id,
                            quantity=transaction.quantity,
                            price_total=transaction.price_total,
                            trans_type=transaction.trans_type,
                            customer_id=transaction.customer_id,
                            description=transaction.description,
                            category=transaction.category,
                            unit_type=transaction.unit_type,
                            stock_level=transaction.stock_level,
                            cost_unit=transaction.cost_unit,
                            cost_total=transaction.cost_total,
                            price_unit=transaction.price_unit,
                            margin=transaction.margin,
                            discount_total=transaction.discount_total,
                            commission_total=transaction.commission_total,
                            created_at=datetime.utcnow(),
                        )

                        # AC#6: Replace mode = UPSERT (like Windows "Replace the file")
                        if upload.mode == UploadMode.REPLACE:
                            stmt = stmt.on_conflict_do_update(
                                index_elements=[
                                    "company_id",
                                    "transaction_id",
                                    "transaction_dt",
                                ],
                                set_={
                                    "location_id": transaction.location_id,
                                    "upload_id": transaction.upload_id,
                                    "product_id": transaction.product_id,
                                    "quantity": transaction.quantity,
                                    "price_total": transaction.price_total,
                                    "trans_type": transaction.trans_type,
                                    "customer_id": transaction.customer_id,
                                    "description": transaction.description,
                                    "category": transaction.category,
                                    "unit_type": transaction.unit_type,
                                    "stock_level": transaction.stock_level,
                                    "cost_unit": transaction.cost_unit,
                                    "cost_total": transaction.cost_total,
                                    "price_unit": transaction.price_unit,
                                    "margin": transaction.margin,
                                    "discount_total": transaction.discount_total,
                                    "commission_total": transaction.commission_total,
                                    "created_at": datetime.utcnow(),
                                },
                            )
                        # AC#7: Append mode = Skip (like Windows "Skip")
                        else:
                            stmt = stmt.on_conflict_do_nothing(
                                index_elements=[
                                    "company_id",
                                    "transaction_id",
                                    "transaction_dt",
                                ]
                            )

                        session.execute(stmt)

                    session.commit()
                    transactions_to_insert = []

                    # Update progress in Redis (AC#3) - Story 4.5 Task 12
                    progress_pct = (
                        (rows_processed / total_rows) * 100 if total_rows > 0 else 0
                    )
                    elapsed_seconds = time.time() - start_time
                    avg_time_per_row = (
                        elapsed_seconds / rows_processed if rows_processed > 0 else 0
                    )
                    estimated_remaining_seconds = int(
                        (total_rows - rows_processed) * avg_time_per_row
                    )

                    redis_client.set(
                        f"upload:{upload_id}:progress",
                        json.dumps(
                            {
                                "progress_pct": round(progress_pct, 1),
                                "rows_processed": rows_processed,
                                "rows_total": total_rows,
                                "estimated_remaining_seconds": estimated_remaining_seconds,
                            }
                        ),
                        ex=3600,  # Expire in 1 hour
                    )

                    # Structured logging: Progress update (every 1000 rows)
                    logger.info(
                        "CSV processing progress",
                        extra={
                            "upload_id": upload_id,
                            "rows_processed": rows_processed,
                            "rows_total": total_rows,
                            "progress_pct": round(progress_pct, 1),
                            "estimated_remaining_seconds": estimated_remaining_seconds,
                        },
                    )

            # Insert remaining rows
            if transactions_to_insert:
                from sqlalchemy.dialects.postgresql import insert

                from app.models import UploadMode

                for transaction in transactions_to_insert:
                    stmt = insert(Transaction).values(
                        company_id=transaction.company_id,
                        location_id=transaction.location_id,
                        upload_id=transaction.upload_id,
                        transaction_dt=transaction.transaction_dt,
                        transaction_id=transaction.transaction_id,
                        product_id=transaction.product_id,
                        quantity=transaction.quantity,
                        price_total=transaction.price_total,
                        trans_type=transaction.trans_type,
                        customer_id=transaction.customer_id,
                        description=transaction.description,
                        category=transaction.category,
                        unit_type=transaction.unit_type,
                        stock_level=transaction.stock_level,
                        cost_unit=transaction.cost_unit,
                        cost_total=transaction.cost_total,
                        price_unit=transaction.price_unit,
                        margin=transaction.margin,
                        discount_total=transaction.discount_total,
                        commission_total=transaction.commission_total,
                        created_at=datetime.utcnow(),
                    )

                    if upload.mode == UploadMode.REPLACE:
                        stmt = stmt.on_conflict_do_update(
                            index_elements=[
                                "company_id",
                                "transaction_id",
                                "transaction_dt",
                            ],
                            set_={
                                "location_id": transaction.location_id,
                                "upload_id": transaction.upload_id,
                                "product_id": transaction.product_id,
                                "quantity": transaction.quantity,
                                "price_total": transaction.price_total,
                                "trans_type": transaction.trans_type,
                                "customer_id": transaction.customer_id,
                                "description": transaction.description,
                                "category": transaction.category,
                                "unit_type": transaction.unit_type,
                                "stock_level": transaction.stock_level,
                                "cost_unit": transaction.cost_unit,
                                "cost_total": transaction.cost_total,
                                "price_unit": transaction.price_unit,
                                "margin": transaction.margin,
                                "discount_total": transaction.discount_total,
                                "commission_total": transaction.commission_total,
                                "created_at": datetime.utcnow(),
                            },
                        )
                    else:
                        stmt = stmt.on_conflict_do_nothing(
                            index_elements=[
                                "company_id",
                                "transaction_id",
                                "transaction_dt",
                            ]
                        )

                    session.execute(stmt)

                session.commit()

            # Calculate quality metrics (AC#4, AC#5)
            rejection_rate = (rows_rejected / total_rows) * 100 if total_rows > 0 else 0

            # Calculate completeness score based on optional fields (Story 4.5 - Task 15)
            # Optional fields to check
            optional_fields = [
                "trans_type",
                "customer_id",
                "description",
                "category",
                "unit_type",
                "stock_level",
                "cost_unit",
                "cost_total",
            ]

            # Sample transactions from this upload to calculate completeness

            sample_transactions = (
                session.query(Transaction)
                .filter(Transaction.upload_id == upload_id)
                .limit(min(1000, rows_processed))
                .all()
            )  # Sample max 1000 rows for performance

            if sample_transactions:
                total_optional_fields = len(optional_fields) * len(sample_transactions)
                populated_optional_fields = 0

                for transaction in sample_transactions:
                    for field in optional_fields:
                        if getattr(transaction, field, None) is not None:
                            populated_optional_fields += 1

                completeness_score = Decimal(
                    str(
                        (populated_optional_fields / total_optional_fields * 100)
                        if total_optional_fields > 0
                        else 100.0
                    )
                )
            else:
                completeness_score = Decimal("100.0")

            # Determine quality score (AC#5)
            if rejection_rate < 5:
                quality_score = QualityScore.EXCELLENT
            elif rejection_rate < 15:
                quality_score = QualityScore.GOOD
            elif rejection_rate < 30:
                quality_score = QualityScore.FAIR
            else:
                quality_score = QualityScore.POOR

            # NOTE: Aggregation is DISABLED for now (Course Correction 2025-12-02)
            # =================================================================
            # The aggregation pipeline (Story 4.6) was implemented prematurely.
            # Raw CSV data needs to go through the ayni_core enrichment pipeline
            # BEFORE aggregation can happen:
            #
            # Data Flow (corrected):
            #   1. CSV Upload → Raw transactions (Epic 4 - CURRENT)
            #   2. ayni_core Enrichment → Cleaned/enriched data (Future Epic)
            #   3. Aggregation → Dashboard metrics (Future Epic, after enrichment)
            #
            # The ayni_core library handles:
            #   - Data validation and schema mapping
            #   - Synthetic enrichment (inferable fields)
            #   - Feature calculation (margins, time features)
            #   - Multi-dimensional aggregation (product, customer, time)
            #
            # When ready to enable aggregation, uncomment the code below and
            # ensure it runs AFTER ayni_core enrichment completes.
            # =================================================================
            #
            # upload.status = UploadStatus.AGGREGATING
            # session.add(upload)
            # session.commit()
            #
            # try:
            #     from app.services.aggregation_service import trigger_aggregation
            #     aggregation_start = datetime.utcnow()
            #     trigger_aggregation(
            #         company_id=upload.company_id, location_id=upload.location_id
            #     )
            #     aggregation_duration_ms = int(
            #         (datetime.utcnow() - aggregation_start).total_seconds() * 1000
            #     )
            #     logger.info(
            #         f"Aggregation completed in {aggregation_duration_ms}ms for upload {upload_id}"
            #     )
            # except Exception as e:
            #     logger.error(f"Aggregation failed for upload {upload_id}: {str(e)}")

            # Calculate data date range from processed transactions
            from sqlalchemy import func, select

            date_range_result = session.execute(
                select(
                    func.min(Transaction.transaction_dt),
                    func.max(Transaction.transaction_dt),
                ).where(Transaction.upload_id == upload_id)
            ).first()
            data_date_min = date_range_result[0] if date_range_result else None
            data_date_max = date_range_result[1] if date_range_result else None

            # Update upload record with final stats
            processing_time_ms = int((time.time() - start_time) * 1000)
            upload.status = UploadStatus.COMPLETED
            upload.rows_processed = rows_processed
            upload.rows_rejected = rows_rejected
            upload.rejection_rate = Decimal(str(rejection_rate))
            upload.processing_time_ms = processing_time_ms
            upload.completeness_score = completeness_score
            upload.quality_score = quality_score
            upload.data_date_min = data_date_min
            upload.data_date_max = data_date_max
            upload.processed_at = datetime.utcnow()
            # aggregated_at left as None - aggregation disabled pending ayni_core integration
            # upload.aggregated_at = datetime.utcnow()
            session.add(upload)
            session.commit()

            # Clear Redis progress key on completion (Story 4.5 Task 12)
            redis_client.delete(f"upload:{upload_id}:progress")

            # Structured logging: Processing completed
            logger.info(
                "CSV processing completed successfully",
                extra={
                    "upload_id": upload_id,
                    "rows_processed": rows_processed,
                    "rows_total": total_rows,
                    "rows_rejected": rows_rejected,
                    "rejection_rate": float(rejection_rate),
                    "quality_score": quality_score.value,
                    "completeness_score": float(completeness_score),
                    "processing_time_ms": processing_time_ms,
                    "company_id": upload.company_id,
                    "location_id": upload.location_id,
                },
            )

            # Prometheus metrics: Record success
            company_id_str = str(upload.company_id)
            uploads_total.labels(status="success", company_id=company_id_str).inc()
            rows_processed_total.labels(company_id=company_id_str).inc(rows_processed)
            upload_processing_duration_seconds.labels(
                company_id=company_id_str
            ).observe(processing_time_ms / 1000)

            # Trigger enrichment pipeline (Epic 4.5 integration)
            # Flow: COMPLETED → ENRICHING → ENRICHED → AGGREGATING → COMPLETED
            logger.info(
                "Triggering enrichment pipeline",
                extra={"upload_id": upload_id, "company_id": upload.company_id},
            )
            enrich_data_task.delay(upload_id)

            return {
                "status": "success",
                "upload_id": upload_id,
                "rows_processed": rows_processed,
                "rows_rejected": rows_rejected,
                "rejection_rate": float(rejection_rate),
                "quality_score": quality_score,
                "processing_time_ms": processing_time_ms,
                "task_id": self.request.id,
            }

    except Exception as exc:
        # Structured logging: Processing failed
        logger.error(
            "CSV processing failed",
            extra={
                "upload_id": upload_id,
                "error": str(exc),
                "task_id": self.request.id,
                "retries": self.request.retries,
            },
            exc_info=True,
        )

        # Update upload status to failed
        try:
            with Session(engine) as session:
                from app.models import Upload, UploadStatus

                upload = session.get(Upload, upload_id)
                if upload:
                    upload.status = UploadStatus.FAILED
                    upload.error_log = str(exc)
                    session.add(upload)
                    session.commit()

                    # Clear Redis progress key on failure (Story 4.5 Task 12)
                    redis_client.delete(f"upload:{upload_id}:progress")

                    # Prometheus metrics: Record failure
                    company_id_str = str(upload.company_id)
                    uploads_total.labels(
                        status="failed", company_id=company_id_str
                    ).inc()
        except Exception as db_exc:
            logger.error(f"Failed to update upload status: {str(db_exc)}")

        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True, max_retries=3, name="app.workers.tasks.aggregate_company_task"
)
def aggregate_company_task(
    self, company_id: int, location_id: int, incremental: bool = False
) -> dict[str, Any]:
    """
    Celery task to run aggregation for a company/location (Story 4.6, AC#1, AC#9).

    This task can be triggered:
    1. After CSV processing completes (from process_csv_task)
    2. Manually for re-aggregation
    3. For specific incremental updates

    Args:
        self: Task instance (available because bind=True)
        company_id: Company ID for tenant context
        location_id: Location ID to aggregate
        incremental: If True, only recalculate recently affected periods

    Returns:
        dict: Task result with aggregation stats

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    try:
        from sqlmodel import Session

        from app.core.db import engine
        from app.services.aggregation_service import AggregationService

        logger.info(
            "Aggregation task started",
            extra={
                "company_id": company_id,
                "location_id": location_id,
                "task_id": self.request.id,
                "incremental": incremental,
            },
        )

        with Session(engine) as session:
            service = AggregationService(session)
            results = service.aggregate_all(
                company_id=company_id,
                location_id=location_id,
                incremental=incremental,
            )

        logger.info(
            "Aggregation task completed",
            extra={
                "company_id": company_id,
                "location_id": location_id,
                "task_id": self.request.id,
                "total_duration_ms": results.get("total_duration_ms"),
            },
        )

        return {
            "status": "success",
            "company_id": company_id,
            "location_id": location_id,
            "results": results,
            "task_id": self.request.id,
        }

    except Exception as exc:
        logger.error(
            "Aggregation task failed",
            extra={
                "company_id": company_id,
                "location_id": location_id,
                "task_id": self.request.id,
                "error": str(exc),
            },
            exc_info=True,
        )
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True, max_retries=3, name="app.workers.tasks.nightly_aggregation_task"
)
def nightly_aggregation_task(self) -> dict[str, Any]:
    """
    Nightly scheduled task to re-aggregate all companies (Story 4.6, AC#7).

    This task runs at 3 AM UTC to ensure all aggregates are up-to-date.
    It performs a full recalculation for each company/location combination.

    Benefits:
    1. Catches any missed aggregations from failed CSV processing
    2. Ensures data consistency across all time granularities
    3. Recalculates growth percentages with complete data

    Returns:
        dict: Task result with aggregation stats per company

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    try:
        from sqlmodel import Session, select

        from app.core.db import engine
        from app.models import Company, Location
        from app.services.aggregation_service import AggregationService

        logger.info(
            "Nightly aggregation task started",
            extra={"task_id": self.request.id},
        )

        start_time = datetime.utcnow()
        results_by_company = {}
        companies_processed = 0
        locations_processed = 0
        errors = []

        with Session(engine) as session:
            # Get all active companies (not soft-deleted)
            companies_query = select(Company).where(Company.deleted_at.is_(None))
            companies = session.execute(companies_query).scalars().all()

            for company in companies:
                # Get all active locations for this company
                locations_query = select(Location).where(
                    Location.company_id == company.id,
                    Location.deleted_at.is_(None),
                )
                locations = session.execute(locations_query).scalars().all()

                company_results = {}
                for location in locations:
                    try:
                        service = AggregationService(session)
                        result = service.aggregate_all(
                            company_id=company.id,
                            location_id=location.id,
                            incremental=False,  # Full recalculation
                        )
                        company_results[location.id] = result
                        locations_processed += 1

                        # Emit location success metric (AC#9)
                        nightly_aggregation_locations_total.labels(
                            status="success"
                        ).inc()

                        logger.info(
                            f"Nightly aggregation completed for company={company.id}, location={location.id}",
                            extra={
                                "company_id": company.id,
                                "location_id": location.id,
                                "total_duration_ms": result.get("total_duration_ms"),
                            },
                        )

                    except Exception as e:
                        error_msg = (
                            f"company={company.id}, location={location.id}: {str(e)}"
                        )
                        errors.append(error_msg)

                        # Emit location error metric (AC#9)
                        nightly_aggregation_locations_total.labels(status="error").inc()

                        logger.error(
                            f"Nightly aggregation failed for {error_msg}",
                            exc_info=True,
                        )

                results_by_company[company.id] = company_results
                companies_processed += 1

                # Emit company success metric (AC#9)
                nightly_aggregation_companies_total.labels(status="success").inc()

        total_duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        # Emit duration histogram metric (AC#9)
        nightly_aggregation_duration_seconds.observe(total_duration_ms / 1000)

        logger.info(
            "Nightly aggregation task completed",
            extra={
                "task_id": self.request.id,
                "companies_processed": companies_processed,
                "locations_processed": locations_processed,
                "errors_count": len(errors),
                "total_duration_ms": total_duration_ms,
            },
        )

        return {
            "status": "success" if not errors else "partial_failure",
            "companies_processed": companies_processed,
            "locations_processed": locations_processed,
            "errors": errors,
            "total_duration_ms": total_duration_ms,
            "task_id": self.request.id,
        }

    except Exception as exc:
        logger.error(
            "Nightly aggregation task failed",
            extra={"task_id": self.request.id, "error": str(exc)},
            exc_info=True,
        )
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)
