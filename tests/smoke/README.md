# Production Smoke Tests

Automated smoke tests that verify the deployed application is functional.
These tests run after every deployment to catch critical issues immediately.

**Source:** Epic 5 Retrospective Action Item #1

---

## What Are Smoke Tests?

Smoke tests answer ONE question: **"Is the application running?"**

They are:
- **Fast** (<30 seconds total)
- **Simple** (test critical paths only)
- **Non-destructive** (read-only, no side effects)
- **Production-safe** (can run against live systems)

They are NOT:
- Comprehensive test coverage
- Business logic validation
- Performance benchmarks

---

## Test Coverage

### Frontend Smoke Tests (`test_frontend_smoke.py`)

| Test | What It Verifies |
|------|------------------|
| `test_frontend_loads` | Frontend URL returns HTTP 200 |
| `test_frontend_has_app_container` | Response contains `<div id="root">` (React mount point) |
| `test_frontend_response_time` | Page loads in <5 seconds |

### Backend Smoke Tests (`test_backend_smoke.py`)

| Test | What It Verifies |
|------|------------------|
| `test_health_endpoint` | `/health` returns 200 with healthy status |
| `test_login_endpoint_reachable` | `/api/v1/auth/login` returns 422 (not 500) |
| `test_dashboard_requires_auth` | `/api/v1/analytics/dashboard/annual` returns 401 |
| `test_swagger_ui_accessible` | `/docs` returns 200 |

### Authenticated Smoke Tests (`test_auth_smoke.py`) - Story 6-0.2

| Test | What It Verifies |
|------|------------------|
| `test_login_with_test_credentials` | Test account can log in |
| `test_login_returns_jwt_token` | Login returns valid JWT token structure |
| `test_dashboard_with_auth_returns_200` | Authenticated dashboard request succeeds |
| `test_dashboard_returns_months_array` | Dashboard includes 12-month array |
| `test_dashboard_returns_summary` | Dashboard includes summary metrics |
| `test_dashboard_has_data` | Demo company has actual data |
| `test_credentials_not_in_error_response` | Password not leaked in error messages |

---

## Running Smoke Tests

### Against Production

```bash
# Run all smoke tests (except auth tests without credentials)
pytest tests/smoke/ -v

# Run frontend tests only
pytest tests/smoke/test_frontend_smoke.py -v

# Run backend tests only
pytest tests/smoke/test_backend_smoke.py -v

# Run auth tests with credentials (requires SMOKE_TEST_PASSWORD)
SMOKE_TEST_PASSWORD="your-password-here" pytest tests/smoke/test_auth_smoke.py -v
```

### With Custom URLs

```bash
# Override production URLs
FRONTEND_URL=https://staging.example.com \
BACKEND_URL=https://api-staging.example.com \
pytest tests/smoke/ -v
```

### Locally (Development)

```bash
# Test against local development servers
FRONTEND_URL=http://localhost:5173 \
BACKEND_URL=http://localhost:8000 \
pytest tests/smoke/ -v
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `FRONTEND_URL` | `https://ayni-frontend.onrender.com` | Frontend deployment URL |
| `BACKEND_URL` | `https://ayni-backend-production.up.railway.app` | Backend deployment URL |
| `SMOKE_TEST_TIMEOUT` | `10` | HTTP request timeout (seconds) |
| `SMOKE_TEST_EMAIL` | `smoketest@masmecrece.com` | Test account email |
| `SMOKE_TEST_PASSWORD` | (none) | Test account password (GitHub Secret) |
| `SMOKE_TEST_COMPANY_ID` | `1` | Demo company ID for dashboard tests |

---

## Test Account (Story 6-0.2)

The authenticated smoke tests require a dedicated test account in production.

### Account Details

| Property | Value |
|----------|-------|
| Email | `smoketest@masmecrece.com` |
| Role | `viewer` (read-only) |
| Company | Demo company (`is_demo=true`) |
| Verified | `true` (no email verification needed) |

### Why Email/Password Instead of Google OAuth?

Google OAuth requires interactive browser login, which cannot be automated in CI/CD.
Email/password authentication can be fully automated:

1. POST credentials to `/api/v1/auth/login`
2. Receive JWT token
3. Use token for subsequent authenticated requests

### Setting Up the Test Account

1. **Create the account** (run once per environment):

   ```bash
   DATABASE_URL="postgresql+psycopg://user:pass@host:port/db" \
   python scripts/setup_smoke_test_account.py
   ```

2. **Save credentials to GitHub Secrets**:
   - Go to: Repository → Settings → Secrets and variables → Actions
   - Add secret: `SMOKE_TEST_PASSWORD` with the generated password

3. **Verify it works**:

   ```bash
   SMOKE_TEST_PASSWORD="your-password" pytest tests/smoke/test_auth_smoke.py -v
   ```

### Rotating Credentials (If Compromised)

1. **Generate new password**:

   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

2. **Update password in database**:

   ```sql
   -- Generate hash using Python:
   -- from app.core.security import get_password_hash
   -- print(get_password_hash("new_password"))

   UPDATE "user"
   SET hashed_password = '$2b$12$...'  -- bcrypt hash
   WHERE email = 'smoketest@masmecrece.com';
   ```

3. **Update GitHub Secret**:
   - Go to: Repository → Settings → Secrets → `SMOKE_TEST_PASSWORD`
   - Update with new password

4. **Verify new credentials work**:

   ```bash
   SMOKE_TEST_PASSWORD="new-password" pytest tests/smoke/test_auth_smoke.py -v
   ```

### Re-Creating the Account

If the test account needs to be completely recreated:

1. **Delete existing account**:

   ```bash
   DATABASE_URL="postgresql+psycopg://..." python scripts/setup_smoke_test_account.py --delete
   ```

2. **Create new account**:

   ```bash
   DATABASE_URL="postgresql+psycopg://..." python scripts/setup_smoke_test_account.py
   ```

3. **Update GitHub Secret** with new password

### Rate Limiting

The login endpoint has rate limiting (5 attempts per 15 minutes per IP).
The smoke tests include retry logic with exponential backoff to handle this:

- Max 3 retries
- Wait 5s, 10s, 15s between retries

---

## CI/CD Integration

Smoke tests run automatically via GitHub Actions:

1. **Manual Trigger:** Workflow dispatch from GitHub UI
2. **Webhook Trigger:** `repository_dispatch` event type `deployment-complete`

### Triggering from Railway/Render

Configure deployment webhooks to call:

```bash
curl -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  https://api.github.com/repos/OWNER/REPO/dispatches \
  -d '{"event_type":"deployment-complete"}'
```

---

## Adding New Smoke Tests

1. Add test to appropriate file (`test_frontend_smoke.py` or `test_backend_smoke.py`)
2. Follow naming convention: `test_<what>_<expected>`
3. Keep tests fast (<5 seconds each)
4. Include helpful error messages
5. Update this README

### Example Test

```python
def test_new_endpoint_accessible():
    """Verify new endpoint returns expected status."""
    response = httpx.get(
        f"{BACKEND_URL}/api/v1/new-endpoint",
        timeout=TIMEOUT,
    )

    # 401 = auth required (expected), 500 = broken (bad)
    assert response.status_code == 401, \
        f"Expected 401, got {response.status_code}: {response.text[:200]}"
```

---

## Troubleshooting

### Test Fails with Connection Error

- Verify the deployment URL is correct
- Check if the service is running
- Ensure no firewall/VPN blocking requests

### Test Fails with Timeout

- Increase `SMOKE_TEST_TIMEOUT` environment variable
- Check if service is under heavy load
- Verify network connectivity

### Test Passes Locally but Fails in CI

- Check CI environment has internet access
- Verify GitHub Actions runner can reach production URLs
- Check for rate limiting on production endpoints

---

## References

- [Epic 5 Retrospective](../../docs/sprint-artifacts/retrospectives/epic-5-retro-2025-12-10.md)
- [Story 6-0.1](../../docs/sprint-artifacts/stories/epic6/6-0-1-post-deployment-smoke-test-infrastructure.md) - Smoke test infrastructure
- [Story 6-0.2](../../docs/sprint-artifacts/stories/epic6/6-0-2-production-test-credentials-setup.md) - Test account setup
- [GitHub Actions Workflow](../../.github/workflows/smoke-tests.yml)
- [Setup Script](../../scripts/setup_smoke_test_account.py) - Create test account
