"""Prometheus metrics for observability (Story 4.5, 4.6).

This module provides Prometheus metrics for:
- CSV upload processing (Story 4.5)
- Multi-temporal aggregation pipeline (Story 4.6)

These metrics can be scraped by Prometheus at /metrics endpoint.
"""
from prometheus_client import Counter, Gauge, Histogram

# ============================================================================
# CSV Upload Metrics (Story 4.5 - Task 18)
# ============================================================================

# Counter: Total uploads by status (success, failed)
uploads_total = Counter(
    "uploads_total", "Total number of CSV uploads processed", ["status", "company_id"]
)

# Counter: Total rows processed across all uploads
rows_processed_total = Counter(
    "rows_processed_total", "Total number of transaction rows processed", ["company_id"]
)

# Histogram: Upload processing duration in seconds
# Buckets optimized for typical CSV processing times (1s to 5 minutes)
upload_processing_duration_seconds = Histogram(
    "upload_processing_duration_seconds",
    "Time taken to process CSV uploads in seconds",
    ["company_id"],
    buckets=[1, 5, 10, 30, 60, 120, 300],  # 1s, 5s, 10s, 30s, 1m, 2m, 5m
)

# ============================================================================
# Aggregation Metrics (Story 4.6 - AC#9)
# ============================================================================

# Counter: Total aggregation runs by status
aggregations_total = Counter(
    "aggregations_total",
    "Total number of aggregation runs",
    ["status", "granularity", "company_id"],  # status: success, error
)

# Histogram: Aggregation duration in seconds per granularity
# Buckets: 100ms to 5 minutes (aggregation should be fast)
aggregation_duration_seconds = Histogram(
    "aggregation_duration_seconds",
    "Time taken to run aggregation by granularity",
    ["granularity", "company_id"],
    buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60, 120, 300],
)

# Counter: Total periods aggregated
periods_aggregated_total = Counter(
    "periods_aggregated_total",
    "Total number of time periods aggregated",
    ["granularity", "company_id"],
)

# Gauge: Cache hit ratio (updated after each query)
cache_hits_total = Counter(
    "aggregation_cache_hits_total",
    "Total number of Redis cache hits for aggregation queries",
    ["company_id"],
)

cache_misses_total = Counter(
    "aggregation_cache_misses_total",
    "Total number of Redis cache misses for aggregation queries",
    ["company_id"],
)

# Histogram: Nightly aggregation job duration
nightly_aggregation_duration_seconds = Histogram(
    "nightly_aggregation_duration_seconds",
    "Time taken for nightly full aggregation job",
    buckets=[60, 120, 300, 600, 900, 1800, 3600],  # 1m to 1h
)

# Counter: Nightly aggregation stats
nightly_aggregation_companies_total = Counter(
    "nightly_aggregation_companies_total",
    "Total companies processed in nightly aggregation",
    ["status"],  # success, error
)

nightly_aggregation_locations_total = Counter(
    "nightly_aggregation_locations_total",
    "Total locations processed in nightly aggregation",
    ["status"],
)

# ============================================================================
# CSV Cleanup Metrics (Story 4.7 - AC#6)
# ============================================================================

# Counter: Total CSV files cleaned up by status
csv_cleanup_files_total = Counter(
    "csv_cleanup_files_total",
    "Total number of CSV files processed by cleanup task",
    ["status"],  # deleted, failed, skipped
)

# Histogram: CSV cleanup task duration
csv_cleanup_duration_seconds = Histogram(
    "csv_cleanup_duration_seconds",
    "Time taken for CSV cleanup task",
    buckets=[1, 5, 10, 30, 60, 120, 300],  # 1s to 5 minutes
)

# Gauge: Files pending cleanup (updated at task start)
csv_cleanup_pending_files = Gauge(
    "csv_cleanup_pending_files", "Number of CSV files pending cleanup at task start"
)
