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
from app.models import InvitationStatus, UserInvitation
from app.workers.celery_app import celery_app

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
                    # Extract required fields
                    transaction_dt_str = row.get(
                        reverse_mapping.get("transaction_dt", "")
                    )
                    if not transaction_dt_str:
                        raise ValueError("Missing required field: transaction_dt")

                    transaction_id_str = row.get(
                        reverse_mapping.get("transaction_id", "")
                    )
                    if not transaction_id_str:
                        raise ValueError("Missing required field: transaction_id")

                    product_id_str = row.get(reverse_mapping.get("product_id", ""))
                    if not product_id_str:
                        raise ValueError("Missing required field: product_id")

                    quantity_str = row.get(reverse_mapping.get("quantity", ""))
                    if not quantity_str:
                        raise ValueError("Missing required field: quantity")

                    price_total_str = row.get(reverse_mapping.get("price_total", ""))
                    if not price_total_str:
                        raise ValueError("Missing required field: price_total")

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

                    # Parse optional fields
                    trans_type = row.get(reverse_mapping.get("trans_type"))
                    customer_id = row.get(reverse_mapping.get("customer_id"))
                    description = row.get(reverse_mapping.get("description"))
                    category = row.get(reverse_mapping.get("category"))
                    unit_type = row.get(reverse_mapping.get("unit_type"))

                    # Parse optional numeric fields
                    stock_level_str = row.get(reverse_mapping.get("stock_level"))
                    stock_level = int(stock_level_str) if stock_level_str else None

                    cost_unit_str = row.get(reverse_mapping.get("cost_unit"))
                    cost_unit = None
                    if cost_unit_str:
                        cost_unit = Decimal(
                            str(
                                detector.parse_chilean_number(cost_unit_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(cost_unit_str)
                            )
                        )

                    cost_total_str = row.get(reverse_mapping.get("cost_total"))
                    cost_total = None
                    if cost_total_str:
                        cost_total = Decimal(
                            str(
                                detector.parse_chilean_number(cost_total_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(cost_total_str)
                            )
                        )

                    price_unit_str = row.get(reverse_mapping.get("price_unit"))
                    price_unit = None
                    if price_unit_str:
                        price_unit = Decimal(
                            str(
                                detector.parse_chilean_number(price_unit_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(price_unit_str)
                            )
                        )

                    margin_str = row.get(reverse_mapping.get("margin"))
                    margin = None
                    if margin_str:
                        margin = Decimal(
                            str(
                                detector.parse_chilean_number(margin_str)
                                if number_format == "chilean"
                                else detector.parse_us_number(margin_str)
                            )
                        )

                    discount_total_str = row.get(reverse_mapping.get("discount_total"))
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
                        reverse_mapping.get("commission_total")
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

                    logger.info(
                        f"Upload {upload_id}: Processed {rows_processed}/{total_rows} rows ({progress_pct:.1f}%)"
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

            # Update status to aggregating
            upload.status = UploadStatus.AGGREGATING
            session.add(upload)
            session.commit()

            # Trigger aggregation pipeline (Story 4.5 - Task 13)
            # Actual implementation in Story 4.6
            try:
                from app.services.aggregation_service import trigger_aggregation

                aggregation_start = datetime.utcnow()
                trigger_aggregation(
                    company_id=upload.company_id, location_id=upload.location_id
                )
                aggregation_duration_ms = int(
                    (datetime.utcnow() - aggregation_start).total_seconds() * 1000
                )
                logger.info(
                    f"Aggregation completed in {aggregation_duration_ms}ms for upload {upload_id}"
                )
            except Exception as e:
                # Log aggregation error but don't fail the upload
                # Aggregation can be re-run manually or via scheduled job
                logger.error(f"Aggregation failed for upload {upload_id}: {str(e)}")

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

            # Clear Redis progress key on completion (Story 4.5 Task 12)
            redis_client.delete(f"upload:{upload_id}:progress")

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

                    # Clear Redis progress key on failure (Story 4.5 Task 12)
                    redis_client.delete(f"upload:{upload_id}:progress")
        except Exception as db_exc:
            logger.error(f"Failed to update upload status: {str(db_exc)}")

        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)
