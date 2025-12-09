"""
Dashboard Cache Service
Story 5.8: Dashboard Performance Optimization & Caching (Task 1)

Provides centralized caching functionality for dashboard data with:
- Redis caching with 1h TTL
- Company-isolated cache keys
- Cache invalidation on data upload
- X-Cache header support

AC#2: Backend cache hit detection
AC#8: Cache invalidation on data upload
"""

import json
import logging
from typing import Any

from app.core.redis import RedisClient

logger = logging.getLogger("ayni.services.cache")

# Cache TTL constants
DASHBOARD_CACHE_TTL = 3600  # 1 hour in seconds
CACHE_TTL_SHORT = 300  # 5 minutes for frequently changing data


class DashboardCacheService:
    """Centralized dashboard caching service.

    Provides methods for:
    - Building cache keys with proper isolation
    - Getting/setting cached dashboard data
    - Invalidating cache on data updates
    - Tracking cache statistics
    """

    @staticmethod
    def build_cache_key(
        company_id: int,
        view: str,
        year: int,
        month: int | None = None,
        location_id: int | None = None,
    ) -> str:
        """Build a cache key for dashboard data (AC#2).

        Format: dashboard:{company_id}:{view}:{year}:{month}:{location_id or 'all'}

        Args:
            company_id: Company ID for tenant isolation
            view: Dashboard view type ('annual', 'monthly', 'daily')
            year: Year for the dashboard data
            month: Optional month (for monthly/daily views)
            location_id: Optional location ID for filtered views

        Returns:
            Cache key string

        Examples:
            >>> DashboardCacheService.build_cache_key(1, 'annual', 2025)
            'dashboard:1:annual:2025:all'
            >>> DashboardCacheService.build_cache_key(1, 'monthly', 2025, 12, 7)
            'dashboard:1:monthly:2025:12:7'
        """
        location_part = str(location_id) if location_id else "all"

        if month is not None:
            return f"dashboard:{company_id}:{view}:{year}:{month}:{location_part}"
        else:
            return f"dashboard:{company_id}:{view}:{year}:{location_part}"

    @staticmethod
    async def get(cache_key: str) -> dict | None:
        """Get cached dashboard data.

        Args:
            cache_key: Cache key to retrieve

        Returns:
            Cached data as dict if found, None otherwise
        """
        try:
            redis = await RedisClient.get_client()
            cached = await redis.get(cache_key)
            if cached:
                logger.debug(f"Cache HIT: {cache_key}")
                return json.loads(cached)
            logger.debug(f"Cache MISS: {cache_key}")
        except Exception as e:
            logger.warning(f"Cache get error for {cache_key}: {e}")
        return None

    @staticmethod
    async def set(
        cache_key: str,
        data: dict | Any,
        ttl: int = DASHBOARD_CACHE_TTL,
    ) -> bool:
        """Store dashboard data in cache.

        Args:
            cache_key: Cache key to store under
            data: Data to cache (will be JSON serialized)
            ttl: Time-to-live in seconds (default: 1 hour)

        Returns:
            True if successfully cached, False otherwise
        """
        try:
            redis = await RedisClient.get_client()
            # Handle Pydantic models and datetime objects
            json_data = json.dumps(data, default=str)
            await redis.setex(cache_key, ttl, json_data)
            logger.debug(f"Cache SET: {cache_key} (TTL={ttl}s)")
            return True
        except Exception as e:
            logger.warning(f"Cache set error for {cache_key}: {e}")
        return False

    @staticmethod
    async def invalidate_company_caches(company_id: int) -> int:
        """Invalidate all dashboard caches for a company (AC#8).

        Called after CSV upload/processing completes to ensure
        fresh data is fetched on next dashboard visit.

        Args:
            company_id: Company ID whose caches to invalidate

        Returns:
            Number of keys deleted
        """
        try:
            redis = await RedisClient.get_client()
            pattern = f"dashboard:{company_id}:*"

            # Use SCAN to find keys (safer than KEYS for production)
            keys_to_delete = []
            async for key in redis.scan_iter(match=pattern, count=100):
                keys_to_delete.append(key)

            if keys_to_delete:
                deleted_count = await redis.delete(*keys_to_delete)
                logger.info(
                    f"Cache invalidated for company {company_id}: "
                    f"{deleted_count} keys deleted"
                )
                return deleted_count
            else:
                logger.debug(f"No cache keys found for company {company_id}")
                return 0
        except Exception as e:
            logger.error(f"Cache invalidation error for company {company_id}: {e}")
            return 0

    @staticmethod
    async def invalidate_specific_view(
        company_id: int,
        view: str,
        year: int,
        month: int | None = None,
        location_id: int | None = None,
    ) -> bool:
        """Invalidate a specific cached view.

        Args:
            company_id: Company ID
            view: Dashboard view type
            year: Year
            month: Optional month
            location_id: Optional location ID

        Returns:
            True if key was deleted, False otherwise
        """
        cache_key = DashboardCacheService.build_cache_key(
            company_id, view, year, month, location_id
        )
        try:
            redis = await RedisClient.get_client()
            result = await redis.delete(cache_key)
            if result:
                logger.debug(f"Cache key deleted: {cache_key}")
                return True
        except Exception as e:
            logger.warning(f"Cache delete error for {cache_key}: {e}")
        return False

    @staticmethod
    async def get_cache_stats(company_id: int) -> dict:
        """Get cache statistics for a company (debugging/monitoring).

        Args:
            company_id: Company ID to check

        Returns:
            Dict with cache stats (key count, memory usage estimate)
        """
        try:
            redis = await RedisClient.get_client()
            pattern = f"dashboard:{company_id}:*"

            key_count = 0
            async for _ in redis.scan_iter(match=pattern, count=100):
                key_count += 1

            return {
                "company_id": company_id,
                "cached_views": key_count,
                "cache_ttl_seconds": DASHBOARD_CACHE_TTL,
            }
        except Exception as e:
            logger.warning(f"Cache stats error for company {company_id}: {e}")
            return {
                "company_id": company_id,
                "cached_views": 0,
                "error": str(e),
            }


# Convenience functions for backward compatibility with existing code
async def get_cached_dashboard(cache_key: str) -> dict | None:
    """Get cached dashboard data (backward compatible)."""
    return await DashboardCacheService.get(cache_key)


async def set_cached_dashboard(
    cache_key: str,
    data: dict,
    ttl: int = DASHBOARD_CACHE_TTL,
) -> bool:
    """Set cached dashboard data (backward compatible)."""
    return await DashboardCacheService.set(cache_key, data, ttl)


async def invalidate_dashboard_cache(company_id: int) -> int:
    """Invalidate all dashboard caches for company (backward compatible)."""
    return await DashboardCacheService.invalidate_company_caches(company_id)
