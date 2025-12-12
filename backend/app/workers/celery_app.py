"""Celery application configuration with Redis broker and result backend.

This module initializes the Celery app with:
- Redis as message broker (database 0)
- Redis as result backend (database 1)
- Task routing and retry policies
- JSON serialization for security
- Beat schedule for periodic tasks
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

# Initialize Celery with broker and result backend
celery_app = Celery(
    "ayni",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

# Configure Celery
celery_app.conf.update(
    # Task serialization (JSON is secure and cross-language compatible)
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    # Timezone
    timezone="UTC",
    enable_utc=True,
    # Task routing (default queue for MVP, can add fast/slow queues later)
    task_default_queue="default",
    task_default_exchange="default",
    task_default_routing_key="default",
    # Result expiration
    result_expires=3600,  # 1 hour
    # Task retry settings (exponential backoff)
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # Worker settings
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    worker_concurrency=2,  # Limit workers to prevent OOM in Railway (2GB limit)
    # Monitoring and events (enable for Flower and task tracking)
    worker_send_task_events=True,
    task_send_sent_event=True,
    task_track_started=True,
)

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    # Mark expired invitations daily at 1 AM UTC
    "mark-expired-invitations": {
        "task": "app.workers.tasks.mark_expired_invitations",
        "schedule": crontab(hour=1, minute=0),  # Daily at 01:00 UTC
    },
    # Delete old CSV files daily at 2 AM UTC (Story 3.7: AC#1)
    "delete-old-csv-files": {
        "task": "app.workers.tasks.delete_old_csv_files",
        "schedule": crontab(hour=2, minute=0),  # Daily at 02:00 UTC
    },
    # Nightly aggregation at 3 AM UTC (Story 4.5-6: AC#3)
    # Re-enabled after gabeda_core enrichment integration complete (Story 4.5-5)
    # Ensures all aggregates are up-to-date and catches any missed aggregations
    "nightly-aggregation": {
        "task": "app.workers.tasks.nightly_aggregation_task",
        "schedule": crontab(hour=3, minute=0),  # Daily at 03:00 UTC
    },
    # Nightly performance calculation at 3:30 AM UTC (Story 6-1)
    # Runs after nightly aggregation to calculate sector averages and scores
    "nightly-performance-calculation": {
        "task": "app.workers.performance_tasks.nightly_performance_calculation_task",
        "schedule": crontab(hour=3, minute=30),  # Daily at 03:30 UTC
    },
}

# Auto-discover tasks from workers modules
celery_app.autodiscover_tasks(
    [
        "app.workers",
        "app.workers.enrichment_tasks",
        "app.workers.performance_tasks",
    ]
)
