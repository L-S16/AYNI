# End-to-End (E2E) Tests

This directory contains end-to-end tests that validate complete user flows and integration scenarios.

## OAuth E2E Tests (`test_oauth_flow.py`)

### Purpose

These tests validate the complete Google OAuth 2.0 authorization code flow with a mocked Google provider. They serve as **regression tests** to prevent issues like [Story 3-0-6](../../../docs/sprint-artifacts/stories/3-0-6-fix-google-oauth-callback-flow.md), where the backend incorrectly returned a `RedirectResponse` instead of JSON.

### Test Coverage

**Main Test: `test_complete_oauth_authorization_code_flow`**
- ✅ **AC#2**: Tests all 7 OAuth flow steps
- ✅ **AC#3**: Explicitly validates JSON response format (Critical regression test)
- Validates backend returns `Content-Type: application/json` (not redirect)
- Verifies user created with `is_verified=True`
- Confirms OAuth account linked correctly
- Tests generated tokens work with `/users/me`

**Error Scenario Tests:**
- `test_oauth_callback_invalid_authorization_code` - Google rejects invalid code
- `test_oauth_callback_expired_state` - CSRF protection (expired state parameter)
- `test_oauth_callback_google_api_error` - Google API failure handling
- `test_oauth_callback_missing_parameters` - Missing code/state parameters

**Account Merging Test:**
- `test_oauth_flow_account_merging_existing_user` - Links OAuth to existing email/password account

### Running the Tests

**Run all OAuth E2E tests:**
```bash
pytest tests/e2e/test_oauth_flow.py -v
```

**Run specific test:**
```bash
pytest tests/e2e/test_oauth_flow.py::test_complete_oauth_authorization_code_flow -v
```

**Run only smoke tests (subset of E2E):**
```bash
pytest -m smoke tests/e2e/
```

**Run only E2E tests:**
```bash
pytest -m e2e tests/e2e/
```

### Performance

- **Target:** < 5 seconds per test
- **Actual:** ~2.5 seconds for main OAuth flow test
- **Status:** ✅ Meets performance target

### Test Strategy

**What We Mock:**
- Google OAuth API calls (`get_access_token`, `get_id_email`)
- Google userinfo endpoint (httpx requests)

**What We DON'T Mock (Real Integration):**
- FastAPI application
- PostgreSQL database
- Redis (mocked via conftest for test isolation)
- JWT token generation
- Database queries and transactions

This approach ensures we test the actual OAuth flow logic while avoiding external dependencies.

### Why This Test Would Have Caught Story 3-0-6

**Story 3-0-6 Bug:**
Backend returned `RedirectResponse` with tokens in URL:
```python
return RedirectResponse(
    url=f"{frontend_url}/auth/callback?access_token={token}...",
    status_code=302
)
```

**How This Test Catches It:**
```python
# Line 156-161 in test_oauth_flow.py
content_type = response.headers.get("content-type", "")
assert "application/json" in content_type, (
    f"Expected Content-Type to contain 'application/json', "
    f"got '{content_type}'. This indicates backend may be returning "
    f"RedirectResponse instead of JSON (Story 3-0-6 issue)."
)
```

If the backend returns a redirect:
1. `status_code` would be `302` (not `200`)
2. `Content-Type` would be `text/html` (not `application/json`)
3. `response.json()` would fail parsing redirect HTML

**Result:** Test would fail immediately with a clear error message pointing to the issue.

### Mock Google OAuth Provider Pattern

**Mocking the OAuth Client:**
```python
with patch("app.core.oauth.google_oauth_client") as mock_oauth_client:
    # Mock token exchange
    mock_oauth_client.get_access_token = AsyncMock(
        return_value={"access_token": "fake_token", ...}
    )

    # Mock user ID/email extraction
    mock_oauth_client.get_id_email = AsyncMock(
        return_value=("google_user_id", "test@example.com")
    )
```

**Mocking the Userinfo Endpoint:**
```python
with patch("httpx.AsyncClient") as mock_httpx_client_class:
    # Mock context manager (__aenter__, __aexit__)
    mock_httpx_instance = AsyncMock()
    mock_httpx_client_class.return_value.__aenter__.return_value = mock_httpx_instance

    # Mock .get() response
    mock_get_response = AsyncMock()
    mock_get_response.json = lambda: {"sub": "123", "email": "test@example.com", ...}
    mock_get_response.raise_for_status = lambda: None
    mock_httpx_instance.get = AsyncMock(return_value=mock_get_response)
```

### Reusing Mocks in Other Tests

To use the OAuth mock pattern in your own tests:

1. Import the mocking utilities:
```python
from unittest.mock import AsyncMock, patch
```

2. Use the mock pattern shown above in your test

3. Remember to use unique email addresses for test isolation:
```python
from tests.utils.utils import random_email
test_email = random_email()  # Generates unique @example.com email
```

### CI/CD Integration

These tests run automatically in the Backend CI workflow:

```yaml
# .github/workflows/backend-ci.yml
- name: Run E2E tests
  run: pytest -m e2e --tb=short
```

**Markers:**
- `@pytest.mark.e2e` - Marks as E2E test (runs in CI)
- `@pytest.mark.smoke` - Marks as smoke test (critical functionality)

### Known Issues

**Event Loop Errors in Test Suite:**
When running multiple E2E tests together, you may see:
```
RuntimeError: Task got Future attached to a different loop
```

This is a known issue from Story 3-0-1 related to pytest-asyncio and function-scoped async fixtures.

**Workaround:** Run tests individually:
```bash
pytest tests/e2e/test_oauth_flow.py::test_complete_oauth_authorization_code_flow
```

The main OAuth flow test (`test_complete_oauth_authorization_code_flow`) runs reliably when executed individually or as the first test in the suite.

### Related Stories

- **Story 3-0-6**: OAuth callback fix (this test prevents regression)
- **Story 3-0-7**: Investigation that recommended creating this test
- **Story 3-0-9**: This story - OAuth E2E test implementation
- **Story 2.5**: Original Google OAuth 2.0 integration

### References

- [OAuth 2.0 Authorization Code Flow](https://developers.google.com/identity/protocols/oauth2/web-server)
- [Story 3-0-6 Summary](../../../docs/sprint-artifacts/stories/3-0-6-fix-google-oauth-callback-flow-summary.md)
- [Story 3-0-7 Investigation Report](../../../docs/investigations/cicd-auth-regression-2025-11-20.md)
