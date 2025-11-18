# Story 2.10: Rate Limiting for Authentication Endpoints

Status: ready-for-dev

## Story

As a **platform administrator**,
I want rate limiting implemented on all authentication endpoints,
so that the platform is protected from brute force attacks, credential stuffing, and denial-of-service attempts.

## Context

This story addresses **technical debt** identified in both Epic 1 and Epic 2 retrospectives:
- Epic 1 retrospective: Flagged rate limiting as security risk (not implemented)
- Epic 2 retrospective: Still not done, auth endpoints currently vulnerable
- NFR2.8 requires: Failed login attempts SHALL be rate-limited (5 attempts per 15 minutes)

**Security Risk:** Authentication endpoints are currently exposed without rate limiting, making them vulnerable to:
- Brute force attacks on passwords
- Credential stuffing attacks
- Account enumeration attempts
- Denial of service through excessive requests

## Acceptance Criteria

### AC#1: Rate Limiting Middleware Implementation

**Given** the backend has Redis infrastructure available (from Story 1.4)
**When** rate limiting middleware is configured
**Then**:
- SlowAPI is installed and configured with Redis backend
- Rate limiter uses Redis for distributed rate tracking
- Configuration supports per-endpoint rate limits
- Rate limits work across multiple API server instances

**And** middleware is properly integrated:
- Applied globally to the FastAPI application
- Can be customized per route with decorators
- Returns proper HTTP 429 (Too Many Requests) responses
- Includes Retry-After header in responses

### AC#2: Authentication Endpoint Protection

**Given** rate limiting middleware is configured
**When** the following endpoints receive requests
**Then** these rate limits are enforced:

**Login Endpoint** (`POST /api/v1/auth/login`):
- Limit: 5 attempts per 15 minutes per IP address
- After limit: Block for 15 minutes
- Response: 429 with message "Too many login attempts. Please try again later."

**Registration Endpoint** (`POST /api/v1/auth/register`):
- Limit: 3 registrations per hour per IP address
- After limit: Block for 1 hour
- Response: 429 with message "Registration limit exceeded. Please try again later."

**Password Reset Request** (`POST /api/v1/auth/forgot-password`):
- Limit: 3 requests per hour per IP address
- After limit: Block for 1 hour
- Response: 429 with message "Too many password reset requests. Please try again later."

**Email Verification Resend** (`POST /api/v1/auth/resend-verification`):
- Limit: 3 requests per hour per email
- After limit: Block for 1 hour
- Response: 429 with message "Too many verification email requests."

**OAuth Endpoints** (`GET /api/v1/auth/google/*`):
- Limit: 20 attempts per minute per IP address
- After limit: Block for 5 minutes
- Response: 429 with message "Too many OAuth requests. Please try again shortly."

### AC#3: Rate Limit Headers & Information

**Given** any rate-limited endpoint is called
**When** a response is returned (successful or rate-limited)
**Then** the following headers are included:
- `X-RateLimit-Limit`: Maximum requests allowed
- `X-RateLimit-Remaining`: Requests remaining in window
- `X-RateLimit-Reset`: Unix timestamp when limit resets
- `Retry-After`: Seconds until retry allowed (only on 429 responses)

### AC#4: Monitoring & Logging

**Given** rate limiting is active
**When** rate limit events occur
**Then**:
- Log rate limit violations with IP address, endpoint, timestamp
- Track metrics: total blocks per endpoint, repeat offenders
- Alert on suspicious patterns (>100 blocks from single IP in 1 hour)
- Maintain rate limit statistics in Redis with 7-day retention

**And** provide admin visibility:
- Admin endpoint to view current blocked IPs
- Ability to manually unblock an IP if needed
- Daily summary of rate limit activity

### AC#5: Testing & Validation

**Given** rate limiting is implemented
**When** tests are executed
**Then**:
- Unit tests verify rate limit calculations
- Integration tests confirm Redis backend works
- E2E tests validate actual rate limiting behavior
- Load tests ensure rate limiting doesn't impact normal users
- Security tests confirm protection against common attacks

## Tasks / Subtasks

### Task 1: Install and Configure SlowAPI (AC: #1)
- [ ] Add `slowapi` to backend dependencies
- [ ] Configure SlowAPI with Redis backend storage
- [ ] Set up global rate limiter instance
- [ ] Configure default rate limit settings
- [ ] Test Redis connection and key storage

### Task 2: Implement Authentication Rate Limits (AC: #2)
- [ ] Apply rate limits to `/api/v1/auth/login` endpoint
- [ ] Apply rate limits to `/api/v1/auth/register` endpoint
- [ ] Apply rate limits to `/api/v1/auth/forgot-password` endpoint
- [ ] Apply rate limits to `/api/v1/auth/resend-verification` endpoint
- [ ] Apply rate limits to OAuth endpoints
- [ ] Configure proper error messages for each endpoint

### Task 3: Add Rate Limit Headers (AC: #3)
- [ ] Implement header injection middleware
- [ ] Calculate and include X-RateLimit-* headers
- [ ] Add Retry-After header on 429 responses
- [ ] Test header presence and accuracy

### Task 4: Implement Monitoring & Logging (AC: #4)
- [ ] Set up structured logging for rate limit events
- [ ] Create Redis keys for tracking statistics
- [ ] Implement admin endpoint for blocked IP viewing
- [ ] Add manual unblock functionality
- [ ] Create daily summary report generation

### Task 5: Write Comprehensive Tests (AC: #5)
- [ ] Write unit tests for rate limit logic
- [ ] Write integration tests with Redis
- [ ] Create E2E test for login rate limiting
- [ ] Create E2E test for registration rate limiting
- [ ] Add security test suite for attack scenarios
- [ ] Document test coverage achieved

### Task 6: Update Documentation
- [ ] Update API documentation with rate limits
- [ ] Add rate limiting section to DEPLOYMENT.md
- [ ] Create troubleshooting guide for rate limit issues
- [ ] Document Redis keys used for rate limiting

## Dev Notes

### Technical Implementation Details

**SlowAPI Configuration:**
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware
from slowapi.errors import RateLimitExceeded

# Initialize with Redis backend
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri=f"redis://{REDIS_HOST}:{REDIS_PORT}",
    strategy="moving-window"
)

# Add to FastAPI app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)
```

**Per-Endpoint Configuration:**
```python
@router.post("/login")
@limiter.limit("5 per 15 minutes")
async def login(request: Request, credentials: LoginSchema):
    # Login logic
    pass
```

### Redis Key Structure

- Rate limit counters: `rate_limit:{endpoint}:{ip}:{window}`
- Blocked IPs: `blocked:{endpoint}:{ip}`
- Statistics: `stats:rate_limit:{date}:{endpoint}`
- Configuration: `config:rate_limit:{endpoint}`

### Security Considerations

1. **IP Address Extraction**: Use proper headers for proxied requests (X-Forwarded-For, X-Real-IP)
2. **Distributed Systems**: Redis ensures rate limits work across multiple API instances
3. **Bypass for Testing**: Whitelist test IPs in non-production environments
4. **Grace Period**: Consider implementing soft limits with warnings before hard blocks
5. **User-Specific Limits**: Future enhancement to track by user_id after authentication

### Learnings from Previous Stories

**From Story 2.9.1 (Status: review)**

- **Redis Infrastructure**: Redis is already configured and working in production on Railway
- **Environment Variables**: Add `RATE_LIMIT_ENABLED=true` to production env vars
- **Testing Constraints**: Production testing limited to single test user - test rate limiting locally first
- **Deployment Pattern**: Deploy to Railway backend, no frontend changes needed

[Source: stories/2-9-1-production-deployment-and-testing.md#Dev-Agent-Record]

### Project Structure Notes

- Rate limiting module: `backend/app/core/rate_limit.py`
- Configuration: `backend/app/core/config.py` (add rate limit settings)
- Tests: `backend/tests/api/test_rate_limiting.py`
- Admin endpoints: `backend/app/api/v1/endpoints/admin/rate_limits.py`

### References

- NFR2.8 requirement: [Source: docs/PRD/non-functional-requirements.md#Authentication]
- Epic 1 retrospective action item: Rate limiting flagged but not implemented
- Epic 2 retrospective action item #5: [Source: docs/sprint-artifacts/retrospectives/epic-2-retro-2025-11-18.md#ACTION-ITEM-5]
- SlowAPI documentation: https://slowapi.readthedocs.io/
- Redis already available: [Source: docs/architecture/architecture-decision-records-adrs.md#ADR-003]

## Dev Agent Record

### Context Reference

- docs/sprint-artifacts/stories/2-10-rate-limiting-for-auth-endpoints.context.xml

### Agent Model Used

<!-- Will be filled by dev agent -->

### Debug Log References

<!-- Will be filled during implementation -->

### Completion Notes List

<!-- Will be filled during implementation -->

### File List

<!-- Will be filled during implementation -->

## Senior Developer Review (AI)

<!-- Review section will be added by code-review workflow -->

## Change Log

- **2025-11-18**: Story created from Epic 2 retrospective action item #5
- **Priority**: HIGH - Security risk identified in two retrospectives
- **Target**: Complete before Epic 3 or as Epic 2.5 technical debt cleanup
