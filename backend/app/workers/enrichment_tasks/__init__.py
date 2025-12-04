"""
Celery enrichment tasks submodule.

Story 4.5-5: Enrichment task for gabeda_core integration.
"""
from app.workers.enrichment_tasks.enrichment import enrich_data_task

__all__ = ["enrich_data_task"]
