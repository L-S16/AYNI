# Story 3.0.4: Fix SlowAPI Rate Limit Headers in Test Environment

Status: backlog

## Story

As a **developer**,
I want X-RateLimit-* headers to appear in test responses,
so that I can verify rate limiting header behavior in automated tests.

## Context

**Source:** Follow-up from Story 3-0-3 rate limiting headers investigation

**Current State:**
- Rate limiting **functionality works correctly** (limits enforced, 429 responses, Retry-After headers)
- X-RateLimit-* informational headers (Limit, Remaining, Reset) do **not appear in test responses**
- Headers work correctly in production with real HTTP requests
- Issue is specific to `httpx.AsyncClient` with `ASGITransport` test environment

**Root Cause Identified:**
SlowAPI's header injection relies on middleware response processing that may not trigger correctly with the ASGI test client configuration. See [Story 3-0-3 Investigation](3-0-3-fix-specific-failing-tests.md#action-item-2-rate-limiting-headers-investigation) for details.

**Impact:**
- **LOW Priority** - Headers are informational only, not security-critical
- Core rate limiting security functionality is unaffected
- 14 tests fail on header-presence assertions (functional tests pass)

## Acceptance Criteria

### AC#1: X-RateLimit-Limit Header Appears in Tests

**Given** a rate-limited endpoint is called in tests
**When** the response is received
**Then** the `X-RateLimit-Limit` header is present with the correct limit value

**Success Criteria:**
- Header appears in `httpx.AsyncClient` test responses
- Value matches the endpoint's configured rate limit
- Works for all rate-limited endpoints (login, register, OAuth, etc.)

### AC#2: X-RateLimit-Remaining Header Appears in Tests

**Given** a rate-limited endpoint is called in tests
**When** the response is received
**Then** the `X-RateLimit-Remaining` header is present showing requests remaining

**Success Criteria:**
- Header appears in test responses
- Value decrements correctly with each request
- Reaches 0 when rate limit is exceeded

### AC#3: X-RateLimit-Reset Header Appears in Tests

**Given** a rate-limited endpoint is called in tests
**When** the response is received
**Then** the `X-RateLimit-Reset` header is present with the reset timestamp

**Success Criteria:**
- Header appears in test responses
- Timestamp is valid Unix timestamp
- Reflects the correct rate limit window expiration

### AC#4: All Rate Limiting Tests Pass

**Given** all header injection fixes are implemented
**When** rate limiting tests are run
**Then** all 14 header-related tests pass

**Success Criteria:**
- `tests/api/test_rate_limiting.py` passes completely
- No regressions in functional rate limiting tests
- Headers work in both test and production environments

## Tasks / Subtasks

### Task 1: Research SlowAPI Middleware + ASGI Test Client Interaction
- [ ] Review SlowAPI source code for middleware response processing
- [ ] Investigate how httpx.AsyncClient + ASGITransport handles middleware
- [ ] Check SlowAPI GitHub issues for similar problems
- [ ] Review FastAPI/Starlette middleware documentation
- **Estimated:** 2 hours

### Task 2: Implement Solution (Choose Best Option)
- [ ] Option A: Configure middleware to work with ASGI transport
- [ ] Option B: Manually inject headers in response using custom middleware
- [ ] Option C: Replace httpx.AsyncClient with different test client
- [ ] Option D: Mock headers in tests (last resort)
- **Estimated:** 2-4 hours (depending on solution complexity)

### Task 3: Test Header Injection
- [ ] Run all rate limiting tests locally
- [ ] Verify headers appear in test responses
- [ ] Test with different rate limits and endpoints
- [ ] Verify no regressions in functional rate limiting
- **Estimated:** 1 hour

### Task 4: Verify in CI
- [ ] Push changes to CI
- [ ] Verify all rate limiting tests pass in CI
- [ ] Check for any environment-specific issues
- **Estimated:** 30 minutes

## Dev Notes

### Current Implementation

**Middleware Configuration** ([main.py:92-96](../../backend/app/main.py#L92-L96)):
```python
# Always add middleware to enable header injection
app.add_middleware(SlowAPIMiddleware)
```

**Limiter Configuration** ([rate_limit.py:121-134](../../backend/app/core/rate_limit.py#L121-L134)):
```python
limiter = Limiter(
    key_func=get_real_ip,
    storage_uri=settings.REDIS_URL if settings.RATE_LIMIT_ENABLED else "memory://",
    strategy="moving-window",
    headers_enabled=True,  # Headers should be injected
    swallow_errors=not settings.RATE_LIMIT_ENABLED,
)
```

### Investigation Starting Points

1. **SlowAPI Middleware Response Processing:**
   - Check `SlowAPIMiddleware.__call__` method
   - Verify middleware processes response after route handler
   - Ensure rate limit state is available during response processing

2. **ASGI Transport Compatibility:**
   - Review how `httpx.AsyncClient` with `ASGITransport` handles middleware
   - Check if middleware response cycle is triggered
   - Compare with production HTTP requests

3. **Alternative Approaches:**
   - Custom middleware to inject headers manually
   - Modify `conditional_limit` decorator to inject headers directly
   - Use different test client (TestClient vs AsyncClient)

### Failing Tests

**Tests that need headers** (14 tests in `tests/api/test_rate_limiting.py`):
- `test_login_rate_limit_headers_present`
- `test_register_allows_3_attempts_within_limit` (checks headers)
- `test_register_rate_limit_exceeded_after_3_attempts` (checks headers)
- `test_password_reset_allows_3_attempts` (checks headers)
- `test_resend_verification_allows_3_attempts` (checks headers)
- `test_resend_verification_rate_limit_exceeded` (checks headers)
- `test_oauth_authorize_allows_20_attempts` (checks headers)
- `test_rate_limit_custom_messages` (checks headers)
- `test_rate_limits_are_per_ip` (checks headers)
- And 5 more header-related tests

### References

- **Story 3-0-3:** [Rate Limiting Headers Investigation](3-0-3-fix-specific-failing-tests.md#action-item-2-rate-limiting-headers-investigation)
- **Story 2-10:** Original rate limiting implementation
- **SlowAPI Documentation:** https://slowapi.readthedocs.io/
- **FastAPI Testing:** https://fastapi.tiangolo.com/tutorial/testing/
- **httpx AsyncClient:** https://www.python-httpx.org/async/

## Dependencies

**Blocked By:**
- None (can start immediately)

**Blocks:**
- No critical dependencies, but improves test reliability

**Related:**
- Story 3-0-3 (parent story that identified this issue)
- Story 2-10 (original rate limiting implementation)

## Definition of Done

- [ ] All 14 rate limiting header tests pass locally
- [ ] All rate limiting header tests pass in CI
- [ ] X-RateLimit-* headers appear in test responses
- [ ] No regressions in functional rate limiting tests
- [ ] Solution is documented in code comments
- [ ] Story marked as "done" in sprint-status.yaml

## Dev Agent Record

### Summary of Work Completed

*This section will be updated as work progresses*

### Debug Log

*This section will be updated during implementation*

## File List

*Files will be listed here as they are modified*

## Change Log

- **2025-11-19 22:00**: Story created as follow-up to Story 3-0-3 rate limiting investigation
- **Priority**: LOW - Headers are informational, core functionality works
- **Estimated Effort**: 4-8 hours (research + implementation + testing)
- **Source**: Story 3-0-3 Action Item #2
