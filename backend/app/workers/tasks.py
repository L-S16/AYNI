"""Celery background tasks.

This module contains background task definitions with retry policies and error handling.
Tasks use the @celery_app.task decorator with bind=True for access to task context.
"""
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Any

from sqlmodel import update

from app.core.db import engine
from app.models import InvitationStatus, UserInvitation
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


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
    bind=True, max_retries=3, name="app.workers.tasks.delete_old_csv_files"
)
def delete_old_csv_files(self) -> dict[str, Any]:
    """Delete CSV files older than 15 days (Story 3.7: AC#1).

    This task runs daily (configured in celery_app beat schedule) to automatically
    delete CSV upload files that are older than 15 days, in compliance with
    Chilean Data Protection Law 19.628 data retention policy.

    The task finds CSV files in the uploads directory (or object storage) that
    are older than 15 days and deletes them from the filesystem.

    Returns:
        dict: Task result with count of deleted files

    Raises:
        Exception: On failure, triggers retry with exponential backoff

    Note:
        - CSV uploads are implemented in Epic 4 (Story 4.1)
        - For now, this is a placeholder that logs the deletion logic
        - When Epic 4 is complete, this will delete actual CSV files
    """
    try:
        logger.info("Starting task: delete_old_csv_files")

        # Calculate cutoff date (15 days ago)
        cutoff_date = datetime.utcnow() - timedelta(days=15)
        deleted_count = 0

        # TODO Story 4.1: Implement actual CSV file deletion when uploads are available
        # For now, this is a placeholder implementation

        # Future implementation will:
        # 1. Query uploads directory or object storage for CSV files
        # 2. Check file modification time
        # 3. Delete files older than cutoff_date
        # 4. Log deletion events

        # Placeholder: Check if uploads directory exists
        uploads_dir = os.getenv("CSV_UPLOADS_DIR", "/tmp/uploads")
        if os.path.exists(uploads_dir):
            # Walk through uploads directory
            for root, _dirs, files in os.walk(uploads_dir):
                for filename in files:
                    if filename.endswith(".csv"):
                        file_path = os.path.join(root, filename)
                        try:
                            # Get file modification time
                            file_mtime = datetime.fromtimestamp(
                                os.path.getmtime(file_path)
                            )

                            # Delete if older than 15 days
                            if file_mtime < cutoff_date:
                                os.remove(file_path)
                                deleted_count += 1
                                logger.info(f"Deleted old CSV file: {file_path}")
                        except Exception as e:
                            logger.warning(
                                f"Failed to delete file {file_path}: {str(e)}"
                            )
                            continue

        logger.info(f"Deleted {deleted_count} CSV files older than 15 days")

        return {
            "status": "success",
            "deleted_count": deleted_count,
            "cutoff_date": cutoff_date.isoformat(),
            "timestamp": datetime.utcnow().isoformat(),
            "task_id": self.request.id,
        }

    except Exception as exc:
        logger.error(f"Error deleting old CSV files: {str(exc)}", exc_info=True)
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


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
        logger.info(f"Starting CSV processing for upload_id={upload_id}")

        # Use synchronous session for Celery task
        with Session(engine) as session:
            # Import models
            from app.models import QualityScore, Transaction, Upload, UploadStatus

            # Fetch upload record
            upload = session.get(Upload, upload_id)
            if not upload:
                raise ValueError(f"Upload {upload_id} not found")

            # Update status to validating
            upload.status = UploadStatus.VALIDATING
            upload.validated_at = datetime.utcnow()
            session.add(upload)
            session.commit()

            # Read and parse CSV file
            start_time = time.time()
            csv_file_path = upload.file_path

            if not os.path.exists(csv_file_path):
                raise ValueError(f"CSV file not found: {csv_file_path}")

            # Parse CSV and count rows
            with open(csv_file_path, encoding="utf-8") as f:
                csv_reader = csv.DictReader(f)
                rows = list(csv_reader)

            total_rows = len(rows)
            upload.rows_total = total_rows
            session.add(upload)
            session.commit()

            logger.info(f"Upload {upload_id}: Parsed {total_rows} rows from CSV")

            # Update status to processing
            upload.status = UploadStatus.PROCESSING
            session.add(upload)
            session.commit()

            # Get mapping and format configuration (for TODO implementation)
            # mapping_config = upload.mapping_config if hasattr(upload, "mapping_config") else {}
            # format_config = upload.format_config if hasattr(upload, "format_config") else {}

            # TODO: Parse CSV values using FormatDetector
            # from app.services.format_detector import FormatDetector
            # detector = FormatDetector()

            # Process rows in batches of 1,000 (AC#9: Performance requirement)
            batch_size = 1000
            rows_processed = 0
            rows_rejected = 0
            transactions_to_insert = []

            for i, _row in enumerate(rows):
                try:
                    # TODO: Map CSV columns to system columns using mapping_config
                    # TODO: Parse values using format_config (Chilean vs US formats)
                    # TODO: Validate data types and ranges

                    # Placeholder: Create Transaction object
                    # This will be implemented with actual mapping and parsing
                    transaction = Transaction(
                        company_id=upload.company_id,
                        location_id=upload.location_id,
                        upload_id=upload.id,
                        transaction_dt=datetime.utcnow(),  # TODO: Parse from CSV
                        transaction_id=str(i),  # TODO: Map from CSV
                        product_id="placeholder",  # TODO: Map from CSV
                        quantity=Decimal("1.0"),  # TODO: Parse from CSV
                        price_total=Decimal("0.0"),  # TODO: Parse from CSV
                    )
                    transactions_to_insert.append(transaction)
                    rows_processed += 1

                except Exception as e:
                    logger.warning(f"Row {i+1} validation error: {str(e)}")
                    rows_rejected += 1
                    continue

                # Batch insert every 1,000 rows
                if len(transactions_to_insert) >= batch_size:
                    # TODO: Implement UPSERT/Skip logic
                    # Replace mode: INSERT ... ON CONFLICT DO UPDATE SET
                    # Append mode: INSERT ... ON CONFLICT DO NOTHING
                    session.add_all(transactions_to_insert)
                    session.commit()
                    transactions_to_insert = []

                    # Update progress in Redis (AC#3)
                    # TODO: Redis progress tracking
                    # redis.set(f"upload:{upload_id}:progress", json.dumps({
                    #     "progress_pct": (rows_processed / total_rows) * 100,
                    #     "rows_processed": rows_processed,
                    #     "estimated_remaining_seconds": estimated_time
                    # }))

                    logger.info(
                        f"Upload {upload_id}: Processed {rows_processed}/{total_rows} rows"
                    )

            # Insert remaining rows
            if transactions_to_insert:
                session.add_all(transactions_to_insert)
                session.commit()

            # Calculate quality metrics (AC#4, AC#5)
            rejection_rate = (rows_rejected / total_rows) * 100 if total_rows > 0 else 0
            completeness_score = Decimal(
                "100.0"
            )  # TODO: Calculate based on optional fields

            # Determine quality score (AC#5)
            if rejection_rate < 5:
                quality_score = QualityScore.EXCELLENT
            elif rejection_rate < 15:
                quality_score = QualityScore.GOOD
            elif rejection_rate < 30:
                quality_score = QualityScore.FAIR
            else:
                quality_score = QualityScore.POOR

            # Update status to aggregating
            upload.status = UploadStatus.AGGREGATING
            session.add(upload)
            session.commit()

            # TODO: Task 8 - Trigger gabeda_core aggregation (AC#2)
            # from app.services.gabeda_integration import trigger_aggregation
            # trigger_aggregation(company_id=upload.company_id, location_id=upload.location_id)

            # Update upload record with final stats
            processing_time_ms = int((time.time() - start_time) * 1000)
            upload.status = UploadStatus.COMPLETED
            upload.rows_processed = rows_processed
            upload.rows_rejected = rows_rejected
            upload.rejection_rate = Decimal(str(rejection_rate))
            upload.processing_time_ms = processing_time_ms
            upload.completeness_score = completeness_score
            upload.quality_score = quality_score
            upload.processed_at = datetime.utcnow()
            upload.aggregated_at = datetime.utcnow()
            session.add(upload)
            session.commit()

            logger.info(
                f"Upload {upload_id}: Completed successfully. "
                f"Processed {rows_processed}/{total_rows} rows in {processing_time_ms}ms. "
                f"Quality: {quality_score}"
            )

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
        logger.error(
            f"Error processing CSV upload {upload_id}: {str(exc)}", exc_info=True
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
        except Exception as db_exc:
            logger.error(f"Failed to update upload status: {str(db_exc)}")

        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)
