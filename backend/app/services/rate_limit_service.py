"""
Per-Company Rate Limiting Service

Story 4.4: Per-company rate limiting for CSV validation and data operations.
Enables configurable rate limits per company based on subscription tier.
"""

import logging
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.config import settings
from app.core.redis import RedisClient
from app.models import CompanyRateLimit

logger = logging.getLogger(__name__)


# Default rate limits by tier (requests per hour / requests per day)
DEFAULT_LIMITS = {
    "free": {"requests_per_hour": 5, "requests_per_day": 20},
    "basic": {"requests_per_hour": 20, "requests_per_day": 100},
    "pro": {"requests_per_hour": 100, "requests_per_day": 500},
    "enterprise": {"requests_per_hour": 500, "requests_per_day": 2000},
}


class RateLimitService:
    """
    Service for per-company rate limiting.

    Uses Redis for distributed rate tracking with company_id as the key.
    Falls back to database configuration for custom limits.
    """

    def __init__(self, redis_client: RedisClient | None = None):
        """
        Initialize rate limit service.

        Args:
            redis_client: Optional Redis client for distributed rate tracking.
                          If None, uses in-memory tracking (not recommended for production).
        """
        self.redis = redis_client
        self._memory_cache: dict[str, dict[str, Any]] = {}

    async def get_company_limits(
        self,
        session: AsyncSession,
        company_id: int,
        endpoint: str,
    ) -> dict[str, int]:
        """
        Get rate limits for a specific company and endpoint.

        First checks database for custom limits, then falls back to defaults.

        Args:
            session: Database session
            company_id: Company ID
            endpoint: Endpoint identifier (e.g., 'data/validate')

        Returns:
            Dict with requests_per_hour and requests_per_day
        """
        # Check database for custom limits
        # Use execute() for compatibility with both SQLModel and SQLAlchemy sessions
        result = await session.execute(
            select(CompanyRateLimit).where(
                CompanyRateLimit.company_id == company_id,
                CompanyRateLimit.endpoint == endpoint,
            )
        )
        custom_limit = result.scalars().first()

        if custom_limit:
            return {
                "requests_per_hour": custom_limit.requests_per_hour,
                "requests_per_day": custom_limit.requests_per_day,
                "tier": custom_limit.tier,
            }

        # Fall back to default limits based on company tier
        # For now, all companies start at 'free' tier
        tier = "free"
        defaults = DEFAULT_LIMITS.get(tier, DEFAULT_LIMITS["free"])
        return {
            "requests_per_hour": defaults["requests_per_hour"],
            "requests_per_day": defaults["requests_per_day"],
            "tier": tier,
        }

    async def check_rate_limit(
        self,
        session: AsyncSession,
        company_id: int,
        endpoint: str,
    ) -> tuple[bool, dict[str, Any]]:
        """
        Check if company is within rate limits for an endpoint.

        Args:
            session: Database session
            company_id: Company ID
            endpoint: Endpoint identifier

        Returns:
            Tuple of (is_allowed, details_dict)
            details_dict contains: remaining_hour, remaining_day, reset_hour, reset_day, tier
        """
        limits = await self.get_company_limits(session, company_id, endpoint)

        # Redis keys for tracking
        hour_key = f"rate_limit:{company_id}:{endpoint}:hour"
        day_key = f"rate_limit:{company_id}:{endpoint}:day"

        if self.redis and settings.RATE_LIMIT_ENABLED:
            return await self._check_redis_rate_limit(hour_key, day_key, limits)
        else:
            return await self._check_memory_rate_limit(hour_key, day_key, limits)

    async def _check_redis_rate_limit(
        self,
        hour_key: str,
        day_key: str,
        limits: dict[str, int],
    ) -> tuple[bool, dict[str, Any]]:
        """Check rate limit using Redis for distributed tracking."""
        try:
            # Get current counts
            hour_count = await self.redis.get(hour_key) or 0
            day_count = await self.redis.get(day_key) or 0

            hour_count = int(hour_count)
            day_count = int(day_count)

            # Check if within limits
            is_allowed = (
                hour_count < limits["requests_per_hour"]
                and day_count < limits["requests_per_day"]
            )

            # Get TTLs for reset times
            hour_ttl = await self.redis.ttl(hour_key)
            day_ttl = await self.redis.ttl(day_key)

            return is_allowed, {
                "remaining_hour": max(0, limits["requests_per_hour"] - hour_count),
                "remaining_day": max(0, limits["requests_per_day"] - day_count),
                "reset_hour": hour_ttl if hour_ttl > 0 else 3600,
                "reset_day": day_ttl if day_ttl > 0 else 86400,
                "tier": limits.get("tier", "free"),
                "limit_hour": limits["requests_per_hour"],
                "limit_day": limits["requests_per_day"],
            }
        except Exception as e:
            logger.warning(f"Redis rate limit check failed: {e}, allowing request")
            return True, {"error": str(e)}

    async def _check_memory_rate_limit(
        self,
        hour_key: str,
        day_key: str,
        limits: dict[str, int],
    ) -> tuple[bool, dict[str, Any]]:
        """Check rate limit using in-memory tracking (for testing/development)."""
        now = datetime.utcnow()

        # Initialize or clean up expired entries
        if hour_key not in self._memory_cache:
            self._memory_cache[hour_key] = {
                "count": 0,
                "expires": now + timedelta(hours=1),
            }
        elif self._memory_cache[hour_key]["expires"] < now:
            self._memory_cache[hour_key] = {
                "count": 0,
                "expires": now + timedelta(hours=1),
            }

        if day_key not in self._memory_cache:
            self._memory_cache[day_key] = {
                "count": 0,
                "expires": now + timedelta(days=1),
            }
        elif self._memory_cache[day_key]["expires"] < now:
            self._memory_cache[day_key] = {
                "count": 0,
                "expires": now + timedelta(days=1),
            }

        hour_count = self._memory_cache[hour_key]["count"]
        day_count = self._memory_cache[day_key]["count"]

        is_allowed = (
            hour_count < limits["requests_per_hour"]
            and day_count < limits["requests_per_day"]
        )

        hour_reset = int(
            (self._memory_cache[hour_key]["expires"] - now).total_seconds()
        )
        day_reset = int((self._memory_cache[day_key]["expires"] - now).total_seconds())

        return is_allowed, {
            "remaining_hour": max(0, limits["requests_per_hour"] - hour_count),
            "remaining_day": max(0, limits["requests_per_day"] - day_count),
            "reset_hour": max(0, hour_reset),
            "reset_day": max(0, day_reset),
            "tier": limits.get("tier", "free"),
            "limit_hour": limits["requests_per_hour"],
            "limit_day": limits["requests_per_day"],
        }

    async def increment_counter(
        self,
        company_id: int,
        endpoint: str,
    ) -> None:
        """
        Increment rate limit counter after successful request.

        Args:
            company_id: Company ID
            endpoint: Endpoint identifier
        """
        hour_key = f"rate_limit:{company_id}:{endpoint}:hour"
        day_key = f"rate_limit:{company_id}:{endpoint}:day"

        if self.redis and settings.RATE_LIMIT_ENABLED:
            await self._increment_redis_counter(hour_key, day_key)
        else:
            await self._increment_memory_counter(hour_key, day_key)

    async def _increment_redis_counter(self, hour_key: str, day_key: str) -> None:
        """Increment Redis counters."""
        try:
            # Increment hour counter with 1 hour expiry
            pipe = self.redis.pipeline()
            pipe.incr(hour_key)
            pipe.expire(hour_key, 3600)  # 1 hour
            pipe.incr(day_key)
            pipe.expire(day_key, 86400)  # 24 hours
            await pipe.execute()
        except Exception as e:
            logger.warning(f"Redis counter increment failed: {e}")

    async def _increment_memory_counter(self, hour_key: str, day_key: str) -> None:
        """Increment in-memory counters."""
        now = datetime.utcnow()

        # Ensure keys exist
        if hour_key not in self._memory_cache:
            self._memory_cache[hour_key] = {
                "count": 0,
                "expires": now + timedelta(hours=1),
            }
        if day_key not in self._memory_cache:
            self._memory_cache[day_key] = {
                "count": 0,
                "expires": now + timedelta(days=1),
            }

        self._memory_cache[hour_key]["count"] += 1
        self._memory_cache[day_key]["count"] += 1

    async def set_company_limits(
        self,
        session: AsyncSession,
        company_id: int,
        endpoint: str,
        requests_per_hour: int,
        requests_per_day: int,
        tier: str = "custom",
    ) -> CompanyRateLimit:
        """
        Set or update custom rate limits for a company.

        Args:
            session: Database session
            company_id: Company ID
            endpoint: Endpoint identifier
            requests_per_hour: Max requests per hour
            requests_per_day: Max requests per day
            tier: Subscription tier name

        Returns:
            Created or updated CompanyRateLimit record
        """
        # Check for existing limit
        # Use execute() for compatibility with both SQLModel and SQLAlchemy sessions
        result = await session.execute(
            select(CompanyRateLimit).where(
                CompanyRateLimit.company_id == company_id,
                CompanyRateLimit.endpoint == endpoint,
            )
        )
        existing = result.scalars().first()

        if existing:
            # Update existing
            existing.requests_per_hour = requests_per_hour
            existing.requests_per_day = requests_per_day
            existing.tier = tier
            existing.updated_at = datetime.utcnow()
            session.add(existing)
            await session.commit()
            await session.refresh(existing)
            return existing
        else:
            # Create new
            new_limit = CompanyRateLimit(
                company_id=company_id,
                endpoint=endpoint,
                requests_per_hour=requests_per_hour,
                requests_per_day=requests_per_day,
                tier=tier,
            )
            session.add(new_limit)
            await session.commit()
            await session.refresh(new_limit)
            return new_limit

    async def reset_company_limits(
        self,
        company_id: int,
        endpoint: str | None = None,
    ) -> None:
        """
        Reset rate limit counters for a company (admin function).

        Args:
            company_id: Company ID
            endpoint: Optional specific endpoint. If None, resets all endpoints.
        """
        if endpoint:
            keys_pattern = f"rate_limit:{company_id}:{endpoint}:*"
        else:
            keys_pattern = f"rate_limit:{company_id}:*"

        if self.redis and settings.RATE_LIMIT_ENABLED:
            try:
                keys = await self.redis.keys(keys_pattern)
                if keys:
                    await self.redis.delete(*keys)
            except Exception as e:
                logger.warning(f"Redis counter reset failed: {e}")
        else:
            # Clear memory cache entries
            keys_to_delete = [
                k
                for k in self._memory_cache.keys()
                if k.startswith(f"rate_limit:{company_id}:")
                and (endpoint is None or endpoint in k)
            ]
            for key in keys_to_delete:
                del self._memory_cache[key]


# Singleton instance
_rate_limit_service: RateLimitService | None = None


def get_rate_limit_service() -> RateLimitService:
    """Get or create the rate limit service singleton."""
    global _rate_limit_service
    if _rate_limit_service is None:
        _rate_limit_service = RateLimitService()
    return _rate_limit_service
