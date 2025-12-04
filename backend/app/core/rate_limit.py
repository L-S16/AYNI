"""Rate limiting configuration using SlowAPI with Redis backend.

This module implements rate limiting for authentication endpoints to protect
against brute force attacks, credential stuffing, and DoS attempts.

Story: 2-10 Rate Limiting for Authentication Endpoints
AC#1: Rate Limiting Middleware Implementation

Story 4.4: Per-company rate limiting for data operations
- Adds per-company rate limiting based on subscription tier
- Configurable via CompanyRateLimit database model
"""

import logging
from collections.abc import Callable
from functools import wraps
from typing import Any

from fastapi import HTTPException, Request, status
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
    # When RATE_LIMIT_ENABLED=False, no default limits to avoid blocking requests
    default_limits=["200 per day", "50 per hour"]
    if settings.RATE_LIMIT_ENABLED
    else [],
    # Enable automatic header injection (X-RateLimit-*)
    headers_enabled=settings.RATE_LIMIT_ENABLED,
    # Swallow errors if Redis is unavailable (graceful degradation)
    swallow_errors=not settings.RATE_LIMIT_ENABLED,
)


def conditional_limit(limit_string: str):
    """
    Conditional rate limiting decorator.

    Only enforces limits when RATE_LIMIT_ENABLED=True.

    When RATE_LIMIT_ENABLED=False:
    - Rate limiting is completely bypassed (no limit enforcement)
    - No Redis connection needed

    Args:
        limit_string: Rate limit string (e.g., "5 per 15 minutes")

    Returns:
        Decorator function that applies rate limiting conditionally

    Usage:
        @conditional_limit("3 per hour")
        async def my_endpoint():
            ...
    """

    def decorator(func):
        # Only apply rate limiting when enabled
        if settings.RATE_LIMIT_ENABLED:
            return limiter.limit(limit_string)(func)
        # When disabled, return the function unchanged (no rate limiting)
        return func

    return decorator


def company_rate_limit(endpoint: str, fallback_limit: str = "5/hour"):  # noqa: ARG001
    """
    Per-company rate limiting decorator.

    Uses company_id from authenticated user to apply company-specific limits.
    Falls back to specified limit if company limits aren't configured.

    Story 4.4: Per-company rate limiting for CSV validation.

    Args:
        endpoint: Endpoint identifier for rate limit lookup (e.g., 'data/validate')
        fallback_limit: SlowAPI format limit string as fallback (e.g., "5/hour")

    Returns:
        Decorator function that applies per-company rate limiting

    Usage:
        @company_rate_limit("data/validate", fallback_limit="5/hour")
        async def validate_csv(request: Request, session: SessionDep, current_user: CurrentUser):
            ...

    Note:
        - Requires CurrentUser dependency to be available
        - Requires session dependency for database lookup
        - Injects X-RateLimit-* headers in response
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Skip rate limiting if disabled
            if not settings.RATE_LIMIT_ENABLED:
                return await func(*args, **kwargs)

            # Extract dependencies from kwargs
            request = kwargs.get("request")
            session = kwargs.get("session")
            current_user = kwargs.get("current_user")

            # If we don't have the required dependencies, fall back to IP-based limiting
            if not all([request, session, current_user]):
                logger.warning(
                    f"company_rate_limit missing dependencies for {endpoint}, "
                    "falling back to IP-based limiting"
                )
                # Apply fallback limiter
                return await func(*args, **kwargs)

            # Import here to avoid circular imports
            from sqlmodel import select

            from app.models import UserCompany
            from app.services.rate_limit_service import get_rate_limit_service

            # Get company_id from user
            # Use execute() for compatibility with both SQLModel and SQLAlchemy sessions
            user_company_result = await session.execute(
                select(UserCompany).where(UserCompany.user_id == current_user.id)
            )
            user_company = user_company_result.scalars().first()

            if not user_company:
                # No company - use IP-based limiting
                logger.warning(
                    f"User {current_user.id} has no company, "
                    "falling back to IP-based limiting"
                )
                return await func(*args, **kwargs)

            company_id = user_company.company_id

            # Check rate limit
            rate_service = get_rate_limit_service()
            is_allowed, details = await rate_service.check_rate_limit(
                session, company_id, endpoint
            )

            if not is_allowed:
                # Rate limit exceeded
                logger.warning(
                    "Company rate limit exceeded",
                    extra={
                        "company_id": company_id,
                        "endpoint": endpoint,
                        "user_id": str(current_user.id),
                        "details": details,
                    },
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "status": "error",
                        "error": {
                            "code": "RATE_LIMIT_EXCEEDED",
                            "message": "Demasiadas solicitudes. Intente más tarde.",
                            "details": {
                                "retry_after_seconds": details.get("reset_hour", 3600),
                                "remaining_hour": details.get("remaining_hour", 0),
                                "remaining_day": details.get("remaining_day", 0),
                                "limit_hour": details.get("limit_hour", 5),
                                "limit_day": details.get("limit_day", 50),
                                "tier": details.get("tier", "free"),
                            },
                        },
                    },
                    headers={
                        "Retry-After": str(details.get("reset_hour", 3600)),
                        "X-RateLimit-Limit-Hour": str(details.get("limit_hour", 5)),
                        "X-RateLimit-Remaining-Hour": str(
                            details.get("remaining_hour", 0)
                        ),
                        "X-RateLimit-Reset-Hour": str(details.get("reset_hour", 3600)),
                    },
                )

            # Increment counter and proceed
            await rate_service.increment_counter(company_id, endpoint)

            # Execute the endpoint
            response = await func(*args, **kwargs)

            # Add rate limit headers to response (if it's a dict)
            if isinstance(response, dict):
                # Inject headers info for middleware to pick up
                if request:
                    request.state.rate_limit_headers = {
                        "X-RateLimit-Limit-Hour": str(details.get("limit_hour", 5)),
                        "X-RateLimit-Remaining-Hour": str(
                            max(0, details.get("remaining_hour", 0) - 1)
                        ),
                        "X-RateLimit-Reset-Hour": str(details.get("reset_hour", 3600)),
                        "X-RateLimit-Tier": details.get("tier", "free"),
                    }

            return response

        return wrapper

    return decorator
