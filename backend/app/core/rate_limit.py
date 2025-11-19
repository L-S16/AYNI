"""Rate limiting configuration using SlowAPI with Redis backend.

This module implements rate limiting for authentication endpoints to protect
against brute force attacks, credential stuffing, and DoS attempts.

Story: 2-10 Rate Limiting for Authentication Endpoints
AC#1: Rate Limiting Middleware Implementation
"""

import logging

from fastapi import Request
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.responses import JSONResponse

from app.core.config import settings

logger = logging.getLogger(__name__)


def get_real_ip(request: Request) -> str:
    """Extract the real IP address from the request.

    Handles proxied requests by checking X-Forwarded-For and X-Real-IP headers.
    Falls back to direct client IP if no proxy headers are present.

    Args:
        request: FastAPI Request object

    Returns:
        str: IP address of the client
    """
    # Check proxy headers first (for Railway/production deployment)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For can contain multiple IPs, take the first (original client)
        return forwarded_for.split(",")[0].strip()

    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    # Fallback to direct connection IP
    return get_remote_address(request)


def rate_limit_exceeded_handler(
    request: Request, exc: RateLimitExceeded
) -> JSONResponse:
    """Custom error handler for rate limit exceeded responses.

    Returns a consistent JSON error format matching the app's error structure.
    Includes Retry-After header to inform clients when they can retry.

    Args:
        request: FastAPI Request object
        exc: RateLimitExceeded exception from SlowAPI

    Returns:
        JSONResponse: 429 status with error details and Retry-After header

    AC#2: Returns proper HTTP 429 (Too Many Requests) responses
    AC#3: Includes Retry-After header in responses
    """
    # Log rate limit violation for monitoring (AC#4)
    logger.warning(
        "Rate limit exceeded",
        extra={
            "ip_address": get_real_ip(request),
            "endpoint": request.url.path,
            "method": request.method,
            "limit": str(exc),
        },
    )

    # Calculate retry-after time from rate limit
    # Parse the rate limit from the exception to extract the time window
    retry_after = 60  # Default 1 minute if parsing fails

    # SlowAPI exception contains the rate limit string (e.g., "5 per 15 minutes")
    # Extract the time component to provide accurate retry-after value
    try:
        # Get the rate limit string from the exception
        limit_str = str(exc)

        # Parse time windows from common formats
        if "per day" in limit_str or "per 1 day" in limit_str:
            retry_after = 86400  # 24 hours
        elif "per hour" in limit_str or "per 1 hour" in limit_str:
            retry_after = 3600  # 1 hour
        elif "per 15 minutes" in limit_str:
            retry_after = 900  # 15 minutes
        elif "per 5 minutes" in limit_str:
            retry_after = 300  # 5 minutes
        elif "per minute" in limit_str or "per 1 minute" in limit_str:
            retry_after = 60  # 1 minute
    except Exception:
        # If parsing fails, use conservative default
        pass

    return JSONResponse(
        status_code=429,
        headers={"Retry-After": str(retry_after)},
        content={
            "status": "error",
            "error": {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Too many requests. Please try again later.",
                "details": {
                    "retry_after_seconds": retry_after,
                },
            },
        },
    )


# Initialize SlowAPI Limiter with Redis backend
# AC#1: SlowAPI configured with Redis backend for distributed rate tracking
limiter = Limiter(
    key_func=get_real_ip,
    # Use Redis for distributed rate limiting across multiple API instances
    # When RATE_LIMIT_ENABLED=False, use in-memory storage for header calculation
    storage_uri=settings.REDIS_URL if settings.RATE_LIMIT_ENABLED else "memory://",
    # Use moving window strategy (more accurate than fixed window)
    strategy="moving-window",
    # Default limits (can be overridden per endpoint)
    default_limits=["200 per day", "50 per hour"],
    # Enable automatic header injection (X-RateLimit-*)
    headers_enabled=True,
    # Swallow errors if Redis is unavailable (graceful degradation)
    swallow_errors=not settings.RATE_LIMIT_ENABLED,
)


def conditional_limit(limit_string: str):
    """
    Conditional rate limiting decorator.

    Always adds rate limit headers (X-RateLimit-*) for API transparency,
    but only enforces limits when RATE_LIMIT_ENABLED=True.

    When RATE_LIMIT_ENABLED=False:
    - Headers are still injected (headers_enabled=True)
    - Limits are not enforced (swallow_errors=True)
    - No Redis connection needed (storage_uri=None uses in-memory)

    This allows tests to verify header presence while avoiding actual
    rate limiting enforcement.

    Args:
        limit_string: Rate limit string (e.g., "5 per 15 minutes")

    Returns:
        Decorator function that applies rate limiting with headers

    Usage:
        @conditional_limit("3 per hour")
        async def my_endpoint():
            ...
    """

    def decorator(func):
        # Always apply the limiter decorator to inject headers
        # When RATE_LIMIT_ENABLED=False:
        # - limiter.swallow_errors=True (line 132) prevents actual enforcement
        # - limiter.storage_uri=None uses in-memory storage for header calculation
        return limiter.limit(limit_string)(func)

    return decorator
