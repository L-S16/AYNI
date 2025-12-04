# Masmecrece -  Local Development Setup

This guide covers running all services locally for development: PostgreSQL, Redis, Celery workers, Backend API, and Frontend.

---

## 🧪 Testing Setup (Run Before Tests)

**IMPORTANT:** Always clean the database before running tests locally to prevent test failures from stale data.

### Quick Test Cleanup (Recommended)

Run this script before each test session to ensure a clean database:

```bash
cd backend
./scripts/cleanup_all_test_data.sh
```

This script will:
1. ✅ Delete all `@example.com` test users and their data
2. ✅ Delete orphaned tenants (tenants with no users)
3. ✅ Delete orphaned companies and locations
4. ✅ Preserve the production superuser (`brownbullforest@gmail.com`)

### Then Run Your Tests

```bash
# Run all tests
.venv/bin/python -m pytest tests/

# Run specific test file
.venv/bin/python -m pytest tests/api/test_auth.py -v

# Run single test
.venv/bin/python -m pytest tests/api/test_auth.py::test_register_new_user -v

# Run smoke tests (production-like configuration)
./scripts/smoke-test.sh
```

### Why Cleanup is Needed

Tests use hardcoded emails (e.g., `newuser@example.com`) for easier debugging. Without cleanup between test sessions, you'll get "user already exists" errors. This follows the Epic 2 pattern documented in `docs/sprint-artifacts/retrospectives/epic-2-retro-2025-11-18.md`.

**CI/CD handles this automatically** - see [.github/workflows/backend-ci.yml](.github/workflows/backend-ci.yml#L77-L86)

### Smoke Tests (Production-Like Configuration)

**What are Smoke Tests?**

Smoke tests are a lightweight test suite that runs with **production-like configuration** to catch issues before they reach production. They sit between unit tests (fast, isolated) and E2E tests (slow, comprehensive).

**When to Run Smoke Tests:**

- ✅ **Before pushing code** - Ensure your changes work with rate limiting enabled
- ✅ **Before deploying** - Verify production configuration doesn't break features
- ✅ **After fixing authentication issues** - Validate the fix works with production config

**How to Run:**

```bash
# Quick run (from project root)
./scripts/smoke-test.sh

# Or run directly with pytest
cd backend
export RATE_LIMIT_ENABLED=true
export EMAIL_PROVIDER=console
uv run pytest tests/integration/ -m smoke -v
```

**What Smoke Tests Cover:**

Currently (Story 3-0-8 - Reduced Scope):

1. **Health Checks & Infrastructure** ✅
   - API health endpoint (`/health`)
   - Database connectivity and latency (< 100ms)
   - Redis connectivity and latency (< 100ms)
   - Service status reporting

**Future Additions (Deferred):**

2. **Authentication Endpoints** (Story 3-0-9)
   - Login, registration with `RATE_LIMIT_ENABLED=true`
   - Password reset, OAuth authorize/callback
   - SlowAPI Response parameter validation

3. **RBAC Permission Enforcement** (Future)
   - Owner, Manager, Analyst, Viewer roles
   - Permission matrix enforcement
   - 403 Forbidden responses

**Note:** Auth and RBAC are thoroughly tested in the main test suite (`tests/api/`) and E2E tests (`frontend/e2e/`). Smoke tests provide an additional quick validation layer with production-like configuration.

**Performance Target:** < 2 minutes execution time

**Why Smoke Tests Matter:**

Smoke tests would have caught these production issues:
- Story 2-10: SlowAPI Response parameter requirement (500 errors)
- Story 3-0-6: OAuth callback response format mismatch
- Story 3-0-7: Authentication regressions

**Troubleshooting Smoke Test Failures:**

| Error | Cause | Solution |
|-------|-------|----------|
| `SlowAPI Response parameter issue` | Missing `Response` parameter in rate-limited endpoint | Add `response: Response` param to endpoint signature |
| `Database latency exceeds 100ms` | Database slow or connection issue | Check `docker ps` and ensure PostgreSQL is healthy |
| `Redis connectivity failed` | Redis not running | Run `docker compose up -d redis` |
| `Rate limiting caused 500 errors` | Rate limit decorator misconfigured | Check `@conditional_limit` decorator usage |

**Adding New Smoke Tests:**

```python
import pytest

@pytest.mark.smoke
@pytest.mark.asyncio
async def test_my_critical_endpoint(async_test_client: AsyncClient):
    """Test critical endpoint with production-like config"""
    response = await async_test_client.get("/api/v1/my-endpoint")
    assert response.status_code == 200
```

Mark tests with `@pytest.mark.smoke` to include them in the smoke test suite.

---

## First Time Setup

Before starting the application for the first time, complete these setup steps:

### 1. Create Backend Virtual Environment

```bash
cd backend
uv venv
uv sync
```

This creates `.venv` in the `backend` directory and installs all Python dependencies.

**Note**: If you have a `venv` directory in the project root, you can safely delete it - only `backend/.venv` is needed.

### 2. Verify Environment Configuration

Ensure `.env` file exists in the project root with required variables (see Environment Variables Reference section below).

### 3. Start Infrastructure Services

```bash
# Start PostgreSQL and Redis
docker compose up -d redis db

# Wait for services to be healthy (check with docker ps)
docker ps
```

### 4. Clean Database (If Needed)

If you're starting fresh or have test data issues:

```bash
cd backend
./scripts/cleanup_all_test_data.sh
```

### 5. Run Database Migrations

```bash
cd backend
uv run alembic upgrade head
```

### 6. Verify Setup

```bash
# Start backend API
cd backend
uv run uvicorn app.main:app --reload

# In another terminal, test health endpoint
curl http://localhost:8000/api/v1/health
```

You should see: `{"status":"healthy",...}`

---

## Quick Start (All Services)

**Note**: If this is your first time, complete the "First Time Setup" section above first.

### Option 1: Using Docker Compose (Recommended)

Start all infrastructure services at once:

```bash
# Start PostgreSQL and Redis (or use existing containers if already running)
docker compose up -d redis db

# Verify services are healthy
docker ps

# Run database migrations (IMPORTANT: First time or after pulling new code)
cd backend && uv run alembic upgrade head

# Start backend API (in one terminal)
cd backend && uv run uvicorn app.main:app --reload

# Start Celery worker (in another terminal)
cd backend && uv run celery -A app.workers.celery_app worker --loglevel=info --concurrency=4

# Start frontend (in another terminal)
cd frontend && npm run dev

# Start Flower (Celery monitoring) (in another terminal) - Optional
cd backend && uv run celery -A app.workers.celery_app flower --port=5555 --basic-auth=admin:admin
```

**Access the application:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/v1/health
- Flower UI: http://localhost:5555 (credentials: admin/admin)

---

### Database Cleanup Scripts

Clean up test data from local database. **Always run with `--dry-run` first!**

```bash
# RECOMMENDED: Clean test suite data (safest, most targeted)
cd backend
uv run python ../scripts/cleanup_test_suite_data.py --dry-run
# Review the dry-run output, then:
uv run python ../scripts/cleanup_test_suite_data.py --confirm

# Option 2: Clean specific user patterns (legacy, more patterns)
cd backend
uv run python ../scripts/cleanup_test_data.py --dry-run
uv run python ../scripts/cleanup_test_data.py --confirm

# Option 3: Comprehensive cleanup (cleans EVERYTHING matching test patterns)
cd backend
uv run python ../scripts/cleanup_all_test_data.py --dry-run
uv run python ../scripts/cleanup_all_test_data.py --confirm --force

# Option 4: Nuclear cleanup - Keep ONLY production user (brownbullforest@gmail.com)
cd backend
uv run python ../scripts/cleanup_keep_only_production.py --dry-run
uv run python ../scripts/cleanup_keep_only_production.py --confirm --force
```

**What gets cleaned:**

`cleanup_test_suite_data.py` (⭐ RECOMMENDED):
- **Deletes ONLY data generated by test suite**
- Pattern: ALL emails ending with `@example.com` (except brownbullforest@gmail.com)
- Covers ALL test patterns:
  - `test-*@example.com` (UUID-based test users)
  - `owner-*@example.com` (invitation test owners)
  - `manager-*@example.com` (invitation test managers)
  - `newuser*@example.com` (registration tests)
  - `loginuser@example.com` (login tests)
  - `verified-*@example.com` (verification tests)
  - `accepted-*@example.com`, `cancelled-*@example.com`, `pending-*@example.com` (invitation status tests)
  - `invitee-*@example.com`, `existing-*@example.com`, `wrong-*@example.com` (edge case tests)
  - `unverified@example.com` (email verification tests)
- **Safe to run repeatedly** after test execution
- Based on actual test suite patterns from `backend/tests/conftest.py`
- Deletes orphaned tenants automatically

`cleanup_test_data.py` (Targeted):
- Users matching email patterns: test, example.com, demo, localhost
- Their refresh tokens, invitations, companies, locations
- Safety: Prevents deletion if >50% of users match

`cleanup_all_test_data.py` (Comprehensive):
- All users matching test patterns
- **All their tenants and EVERYTHING associated**
- Complete cascade deletion across all tables (including Epic 4 tables)
- **Epic 4 tables deleted** (Story 4-0-2): transactions, uploads, mapping_templates, and 6 aggregate tables (hourly, daily, weekly, monthly, quarterly, yearly)
- Cascade order: aggregates → transactions → uploads → mapping_templates → locations → companies → users → tenants
- Gracefully skips Epic 4 tables if models don't exist yet (for pre-Epic 4 compatibility)
- Safety: Prevents deletion if >50% of users/tenants match

`cleanup_keep_only_production.py` (Nuclear):
- **Preserves brownbullforest@gmail.com and ALL their data:**
  - User account
  - User's tenant (if exists)
  - User's companies (if exists)
  - User's locations (if exists)
  - User's refresh tokens
- **Deletes everything else:**
  - All other users
  - All other tenants
  - All other companies and locations
  - All other invitations and refresh tokens
- Use this for complete database reset while keeping production user's data intact

**Dry-run example output:**
```
📊 Scanning database...
  tenants: 183 records
  users: 257 records
  companies: 58 records

🔍 Searching for test suite data (@example.com emails)...
  Found 256 test suite user(s)
  Found 225 test suite tenant(s)

[DRY RUN] Would delete:
  - test-abc123@example.com (tenant: 123)
  - owner-def456@example.com (tenant: 124)
  - newuser@example.com (tenant: 125)
  ... and 253 more users
```

**Tips:**
- ⭐ **Use `cleanup_test_suite_data.py` after running tests** - it's safe and targeted
- Always review dry-run output before confirming
- `cleanup_test_suite_data.py` matches the EXACT pattern used in test cleanup fixtures
- Use `cleanup_keep_only_production.py` for complete database reset
- Cleanup reports saved to: `scripts/cleanup_reports/`
## Individual Service Setup

### 1. PostgreSQL Database

#### Start PostgreSQL Container (WITHOUT Superuser)

**IMPORTANT**: We create the `ayni_user` role WITHOUT superuser privileges to enforce Row-Level Security (RLS) policies. Superuser roles bypass RLS even with `FORCE ROW LEVEL SECURITY` enabled.

```bash
docker run --name ayni-postgres \
  -e POSTGRES_USER=ayni_user \
  -e POSTGRES_PASSWORD=changethis \
  -e POSTGRES_DB=ayni_dev \
  -p 5432:5432 \
  -d postgres:17
```

#### Remove Superuser Privileges (Required for RLS)

After the container starts, the `ayni_user` role is created as a SUPERUSER by default. We need to remove these privileges:

```bash
# Connect to the database and remove superuser privileges
docker exec -it ayni-postgres psql -U ayni_user -d ayni_dev -c "ALTER ROLE ayni_user NOSUPERUSER NOBYPASSRLS;"

# Verify the role no longer has superuser privileges
docker exec -it ayni-postgres psql -U ayni_user -d ayni_dev -c "SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = 'ayni_user';"
```

Expected output:
```
  rolname   | rolsuper | rolbypassrls
------------+----------+--------------
 ayni_user  | f        | f
```

#### Run Database Migrations

```bash
cd backend
uv run alembic upgrade head
```

#### Managing PostgreSQL Container

```bash
# Stop the database
docker stop ayni-postgres

# Start it again
docker start ayni-postgres

# View logs
docker logs ayni-postgres

# Connect to database with psql
docker exec -it ayni-postgres psql -U ayni_user -d ayni_dev

# Remove container completely
docker stop ayni-postgres && docker rm ayni-postgres
```

---

### 2. Redis (Cache & Message Broker)

Redis is used for:
- Caching expensive database queries
- Celery message broker (task queue)
- Celery result backend (task results storage)

#### Start Redis Container

```bash
docker run --name ayni-redis \
  -p 6379:6379 \
  -d redis:7-alpine redis-server --appendonly yes
```

Or using Docker Compose:

```bash
docker compose up -d redis
```

#### Managing Redis Container

```bash
# Stop Redis
docker stop ayni-redis

# Start it again
docker start ayni-redis

# View logs
docker logs ayni-redis

# Connect to Redis CLI
docker exec -it ayni-redis redis-cli

# Test Redis connection
docker exec -it ayni-redis redis-cli ping
# Should return: PONG

# Remove container completely
docker stop ayni-redis && docker rm ayni-redis
```

#### Redis CLI Commands (For Debugging)

```bash
# Connect to Redis CLI
docker exec -it ayni-redis redis-cli

# View all keys
KEYS *

# View cache keys for a specific tenant
KEYS analytics:*:tenant_123:*

# Get a specific key
GET "analytics:get_monthly_sales:tenant_1:abc123"

# Delete all cache keys (use with caution!)
FLUSHDB

# View Redis info
INFO

# Monitor all commands in real-time
MONITOR
```

---

### 3. Backend API (FastAPI)

The backend API serves:
- REST API endpoints
- Health checks
- Task queue management
- Database queries with caching

#### Install Dependencies

```bash
cd backend
uv sync
```

#### Environment Configuration

Ensure `.env` file exists in the project root with:

```bash
# Database
POSTGRES_SERVER=localhost
POSTGRES_PORT=5432
POSTGRES_USER=ayni_user
POSTGRES_PASSWORD=changethis
POSTGRES_DB=ayni_dev

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=changethis-secret-key-for-local-dev-only
FIRST_SUPERUSER=admin@example.com
FIRST_SUPERUSER_PASSWORD=changethis

# CORS
BACKEND_CORS_ORIGINS=["http://localhost:5173"]
FRONTEND_HOST=http://localhost:5173

# Environment
ENVIRONMENT=local
```

#### Start Backend API

```bash
cd backend
uv run uvicorn app.main:app --reload
```

**Options:**
- `--reload`: Auto-reload on code changes (development only)
- `--host 0.0.0.0`: Listen on all interfaces
- `--port 8001`: Change port (default: 8000)

**Access Points:**
- API: http://localhost:8000
- Swagger Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health Check: http://localhost:8000/api/v1/health

#### Run Tests

```bash
cd backend

# Run all tests
uv run pytest

# Run specific test file
uv run pytest tests/core/test_redis.py -v

# Run with coverage
uv run pytest --cov=app tests/
```

#### Monitoring Endpoints

The backend includes comprehensive monitoring endpoints for observability:

**System Health & Metrics:**
```bash
# Get comprehensive system metrics
curl http://localhost:8000/api/v1/monitoring/metrics

# Response includes:
# - Application status and uptime
# - Database connection status
# - Redis connection status
# - Celery worker status
# - Request/response statistics
```

**Celery Task Monitoring:**
```bash
# Get Celery worker and task information
curl http://localhost:8000/api/v1/monitoring/celery/tasks

# Response includes:
# - Active workers
# - Registered tasks
# - Task execution statistics
```

**Error Tracking:**
All backend errors are automatically captured and sent to Sentry when `SENTRY_DSN` is configured in the environment variables. This includes:
- Unhandled exceptions
- HTTP errors (4xx, 5xx)
- Database errors
- Redis connection issues
- Celery task failures

**Performance Monitoring:**
Every API request includes an `X-Response-Time` header showing the request processing time in milliseconds. This is useful for identifying slow endpoints during development.

**Configuration:**
Set these environment variables in `.env` to enable monitoring:
```bash
# Sentry Error Tracking (Optional for local dev)
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
SENTRY_ENVIRONMENT=local
SENTRY_TRACES_SAMPLE_RATE=0.1
```

---

### 4. Celery Worker (Background Jobs)

Celery processes background tasks like:
- CSV file processing
- Data aggregation pipelines
- Email notifications (future)
- Report generation (future)

#### Start Celery Worker

```bash
cd backend
uv run celery -A app.workers.celery_app worker --loglevel=info --concurrency=4
```

**Options:**
- `--loglevel=info`: Show task execution logs (use `debug` for more detail)
- `--concurrency=4`: Number of worker processes (adjust based on CPU cores)
- `--pool=solo`: Use single-threaded execution (for debugging)

#### Monitor Celery

```bash
# View worker status
cd backend
uv run celery -A app.workers.celery_app inspect active

# View registered tasks
uv run celery -A app.workers.celery_app inspect registered

# View worker stats
uv run celery -A app.workers.celery_app inspect stats

# Purge all queued tasks (use with caution!)
uv run celery -A app.workers.celery_app purge
```

#### Flower UI (Celery Monitoring)

Start Flower to monitor Celery workers and tasks in a web interface:

```bash
cd backend
uv run celery -A app.workers.celery_app flower --port=5555 --basic-auth=admin:admin
```

**Access Flower:**
- URL: http://localhost:5555
- Username: `admin`
- Password: `admin`

**Flower Features:**
- Real-time worker monitoring
- Task history and status
- Task execution details
- Worker resource usage
- Task rate limiting controls

**Configuration:**
The `FLOWER_BASIC_AUTH` environment variable controls access credentials in the format `username:password`.

#### Test Background Tasks

Using the API:

```bash
# Queue a sample task
curl -X POST http://localhost:8000/api/v1/tasks/sample \
  -H "Content-Type: application/json" \
  -d '{"param1": "test", "param2": 42}'

# Response: {"task_id": "abc-123-def", "status": "queued"}

# Check task status
curl http://localhost:8000/api/v1/tasks/abc-123-def

# Response: {"task_id": "abc-123-def", "status": "success", "result": {...}}
```

---

### 5. Frontend (React + Vite)

**Status:** Placeholder - To be implemented

#### Install Dependencies

```bash
cd frontend
npm install
```

#### Start Development Server

```bash
cd frontend
npm run dev
```

**Access:** http://localhost:5173

#### Build for Production

```bash
cd frontend
npm run build
```

---

## Development Workflows

### Full Stack Development

Run all services in separate terminals:

```bash
# Terminal 1: Infrastructure services
docker compose up -d redis db

# Terminal 2: Backend API
cd backend && uv run uvicorn app.main:app --reload

# Terminal 3: Celery worker
cd backend && uv run celery -A app.workers.celery_app worker --loglevel=info

# Terminal 4: Frontend (when ready)
cd frontend && npm run dev
```

### Backend-Only Development

```bash
# Terminal 1: Start infrastructure
docker compose up -d redis db

# Terminal 2: Backend API
cd backend && uv run uvicorn app.main:app --reload

# Terminal 3 (optional): Celery worker
cd backend && uv run celery -A app.workers.celery_app worker --loglevel=info
```

### Testing Workflow

#### Backend Tests (pytest)

**Prerequisites:**
```bash
# Ensure Redis and PostgreSQL are running
docker compose up -d redis db
```

**Run All Tests:**
```bash
cd backend && uv run pytest -v
```

**Run Tests with Coverage:**
```bash
cd backend && uv run pytest --cov=app tests/ --cov-report=term-missing
# Expected: 70%+ coverage
```

**Run Specific Test Categories:**
```bash
# API tests
cd backend && uv run pytest tests/api/ -v

# Core/utility tests
cd backend && uv run pytest tests/core/ -v

# Email provider tests
cd backend && uv run pytest tests/utils/test_email_providers.py -v

# Database cleanup script tests
cd backend && uv run pytest tests/scripts/test_cleanup_script.py -v

# Specific test file
cd backend && uv run pytest tests/api/test_auth.py -v

# Specific test function
cd backend && uv run pytest tests/api/test_auth.py::test_login -v
```

**Watch Mode (run tests on file changes):**
```bash
cd backend && uv run pytest-watch
```

#### Frontend Tests (Vitest)

**Unit Tests:**
```bash
cd frontend && npm run test:unit
# Or with UI:
cd frontend && npm run test:ui
```

**Coverage:**
```bash
cd frontend && npm run test:coverage
# Expected: 70%+ coverage
# Opens coverage/index.html automatically
```

**Watch Mode:**
```bash
cd frontend && npm run test:unit -- --watch
```

**Specific Test Files:**
```bash
# Test specific component
cd frontend && npm run test:unit -- src/components/auth/__tests__/FormInput.test.tsx

# Test all auth components
cd frontend && npm run test:unit -- src/components/auth/
```

#### E2E Tests (Playwright)

**What are E2E Tests?**

E2E (End-to-End) tests validate the entire application stack from frontend to backend using a real browser. They test user workflows as they would actually happen in production.

**Test Suites Available:**

1. **Production Smoke Tests** (`production-smoke.spec.ts`)
   - Backend health checks (Railway deployment)
   - Frontend accessibility (Render deployment)
   - Full login flow with real credentials
   - Authenticated API calls with RBAC validation
   - Frontend-backend connectivity verification

2. **Auth Login Flow** (`auth-login.spec.ts`)
   - Login form rendering and validation
   - Email/password validation
   - Password visibility toggle
   - Navigation flows (register, forgot password)
   - Google OAuth button presence

3. **Token Refresh** (`auth-token-refresh.spec.ts`)
   - JWT token expiration handling
   - Refresh token flow
   - Session persistence

**Install Browsers (first time only):**
```bash
cd frontend
npx playwright install chromium
```

**Run All E2E Tests:**
```bash
cd frontend
npm run test:e2e
```

**Run Specific Test Suite:**
```bash
cd frontend
# Production smoke tests (validates deployed environments)
npm run test:e2e -- production-smoke.spec.ts

# Auth login flow tests
npm run test:e2e -- auth-login.spec.ts

# Token refresh tests
npm run test:e2e -- auth-token-refresh.spec.ts
```

**Run E2E in UI Mode (interactive debugging):**
```bash
cd frontend
npx playwright test --ui
```

**Run E2E in Headed Mode (see browser actions):**
```bash
cd frontend
npx playwright test --headed
```

**Debug Specific Test:**
```bash
cd frontend
npx playwright test --debug auth-login.spec.ts
```

**View Test Report:**
```bash
cd frontend
npx playwright show-report
# Opens HTML report with screenshots, traces, and video recordings
```

**When to Run E2E Tests:**

- ✅ **Before major releases** - Validate critical user flows
- ✅ **After auth changes** - Ensure login/OAuth still works
- ✅ **Production validation** - Run smoke tests against deployed environments
- ✅ **CI/CD** - Automatically run on pull requests

**Current E2E Test Status (Updated 2025-11-20):**

✅ **Passing (7 tests):**
- ✅ Login form rendering and element visibility
- ✅ Email validation error display
- ✅ Password validation error display
- ✅ Password visibility toggle functionality
- ✅ Navigation to register page
- ✅ Navigation to forgot password page
- ✅ Google OAuth button presence

⏭️ **Skipped (18 tests):**
- ⏭️ Token refresh tests (8 tests) - Require full authentication implementation
- ⏭️ Production smoke tests (9 tests) - Run against production deployments only
- ⏭️ Successful login test (1 test) - Requires complete backend integration

**Test Results:**
```bash
Running 25 tests using 6 workers
  18 skipped
  7 passed (2.6s)
```

**Why Tests Are Skipped:**
1. **Token Refresh Tests** - These tests verify JWT token refresh flows, token rotation, and automatic refresh on expiration. They require a complete authentication implementation with token storage in localStorage and dashboard navigation.

2. **Production Smoke Tests** - These tests validate the deployed production environment on Render (frontend) and Railway (backend). They test real API endpoints with production credentials and should only run in CI/CD or manual production validation.

3. **Login Success Test** - Requires backend authentication integration and dashboard route implementation.

**Performance:**
- Tests run in Chromium browser
- Auto-retry on failure (2x in CI)
- Screenshots captured on failure
- Average test duration: 2.6 seconds for passing tests
- Execution traces for debugging

#### Type Checking

**Backend (mypy):**
```bash
cd backend && uv run mypy app/
```

**Frontend (TypeScript):**
```bash
cd frontend && npm run type-check
```

#### Linting

**Backend (ruff):**
```bash
cd backend && uv run ruff check .
# Auto-fix:
cd backend && uv run ruff check --fix .
```

**Frontend (ESLint + Biome):**
```bash
cd frontend && npm run lint
# Auto-fix:
cd frontend && npm run lint:fix
```

#### Pre-commit Hooks

**Run all pre-commit hooks manually:**
```bash
pre-commit run --all-files
```

**Install pre-commit hooks (first time):**
```bash
pre-commit install
```

#### Complete Test Suite

**Run everything (CI-like):**
```bash
# Backend
cd backend && uv run pytest --cov=app tests/ && uv run mypy app/ && uv run ruff check .

# Frontend
cd frontend && npm run type-check && npm run lint && npm run test:coverage && npm run test:e2e
```

#### Database Cleanup After Tests

After running backend tests, you may want to clean up test data:

```bash
# Safe cleanup (only removes test suite generated data)
cd backend && uv run python scripts/cleanup_test_suite_data.py --dry-run
cd backend && uv run python scripts/cleanup_test_suite_data.py

# See run_app.local.md "Database Cleanup Scripts" section for more options
```

---

## Troubleshooting

### Initial Setup Issues

**Port 5432 or 6379 already in use:**
```bash
# Check what's using the port
docker ps | grep postgres
docker ps | grep redis

# If another container is using it, you can either:
# 1. Use the existing container (verify it has the correct database)
docker exec <container-name> psql -U ayni_user -d ayni_dev -c "SELECT current_database();"

# 2. Stop and remove the old container
docker stop <container-name>
docker rm <container-name>
docker compose up -d redis db
```

**Migration fails with "UniqueViolation: could not create unique index":**
```bash
# This means there are duplicate company identifiers in the database
# Clean the database before running migrations
cd backend
./scripts/cleanup_all_test_data.sh

# Then retry migrations
uv run alembic upgrade head
```

**Error: "column user.demo_created does not exist":**
```bash
# This means migrations haven't been run yet or are out of date
# First check if there are existing locations with invalid data:
docker exec ayni-db-1 psql -U ayni_user -d ayni_dev -c \
  "UPDATE locations SET address = 'Default Address' \
   WHERE address IS NULL AND website IS NULL AND deleted_at IS NULL;"

# Then run migrations:
cd backend
uv run alembic upgrade head

# Verify current migration version:
uv run alembic current
# Should show: a1b2c3d4e5f6 (head)
```

**ImportError: cannot import name 'X' from 'app.utils':**
```bash
# This should be fixed in the latest code (utils.py moved to utils/email.py)
# If you encounter this, ensure you have the latest code:
git pull

# And restart the backend API
# The auto-reload should pick up changes
```

**Virtual environment not found:**
```bash
# Make sure you created the venv in the backend directory
cd backend
uv venv
uv sync

# Verify it exists
ls -la .venv/
```

### PostgreSQL Issues

**RLS tests failing (seeing all users):**
```bash
# Remove superuser privileges
docker exec -it ayni-db-1 psql -U postgres -d ayni_dev -c "ALTER ROLE ayni_user NOSUPERUSER NOBYPASSRLS;"
```

**DBeaver or database client stuck loading data:**
```bash
# This is usually caused by idle transactions from pytest tests
# Terminate all idle transactions:
docker exec masmecrece-db-1 psql -U ayni_user -d ayni_dev -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle in transaction' AND datname = 'ayni_dev' AND application_name = '';"

# Then in DBeaver:
# 1. Click "Cancel" on the stuck dialog
# 2. Right-click connection → "Invalidate/Reconnect" (or press F5)
# 3. Try again - it should work now

# To prevent this: Run the cleanup command before using DBeaver after running tests
```

**Database locked by hanging pytest process:**
```bash
# If you can't query tables and the database seems locked, pytest processes may be holding connections.
# Kill all hanging pytest processes:
pkill -9 -f pytest

# If that doesn't work, find and kill specific PIDs:
ps aux | grep -E "pytest|python.*test" | grep -v grep
# Note the PIDs from the output, then:
kill -9 <PID1> <PID2> <PID3>

# Then verify database is accessible:
docker exec masmecrece-db-1 psql -U ayni_user -d ayni_dev -c 'SELECT id, email FROM "user" LIMIT 3;'
```

**Check for active connections and idle transactions:**
```bash
# See what's blocking the database
docker exec masmecrece-db-1 psql -U ayni_user -d ayni_dev -c "SELECT pid, usename, application_name, state, LEFT(query, 50) as query_preview FROM pg_stat_activity WHERE datname = 'ayni_dev';"

# Count idle transactions
docker exec masmecrece-db-1 psql -U ayni_user -d ayni_dev -c "SELECT COUNT(*) FILTER (WHERE state = 'idle in transaction') as idle_transactions FROM pg_stat_activity WHERE datname = 'ayni_dev';"
```

**Connection refused:**
```bash
# Check if container is running
docker ps | grep postgres

# Check logs (use the actual container name from docker ps)
docker logs masmecrece-db-1

# Restart container
docker restart ayni-db-1
```

### Redis Issues

**Connection refused:**
```bash
# Check if Redis is running
docker ps | grep redis

# Test connection
docker exec -it ayni-redis redis-cli ping

# Restart Redis
docker restart ayni-redis
```

**Cache not working:**
```bash
# Check Redis logs
docker logs ayni-redis

# Verify cache keys exist
docker exec -it ayni-redis redis-cli KEYS "*"

# Clear cache if needed
docker exec -it ayni-redis redis-cli FLUSHDB
```

**Rate limiting - 429 Too Many Requests:**
```bash
# Check current rate limit keys
docker exec ayni-redis-1 redis-cli KEYS "LIMITER*"

# Clear all rate limit data (resets all attempt counters)
docker exec ayni-redis-1 redis-cli FLUSHDB

# Clear specific IP rate limits (e.g., for login endpoint)
docker exec ayni-redis-1 redis-cli DEL "LIMITER/127.0.0.1/auth/login"

# Disable rate limiting for development (in backend/.env)
echo "RATE_LIMIT_ENABLED=false" >> backend/.env
# Then restart the backend API
```

**Note**: Rate limiting is controlled by the `RATE_LIMIT_ENABLED` environment variable:
- When `true`: Enforces rate limits and tracks attempts in Redis
- When `false`: Still adds rate limit headers but doesn't enforce limits (useful for development)

### Celery Issues

**Tasks not executing:**
```bash
# Check worker is running
uv run celery -A app.workers.celery_app inspect active

# Check worker logs for errors
# (View terminal where worker is running)

# Verify Redis connection
docker exec -it ayni-redis redis-cli ping

# Restart worker
# Ctrl+C in worker terminal, then restart command
```

**Task stuck in pending:**
- Verify Celery worker is running
- Check Redis connection
- Check worker logs for errors

### Backend API Issues

**Import errors:**
```bash
# Ensure dependencies are installed
cd backend && uv sync

# Check Python version
python --version  # Should be 3.12+
```

**Port already in use:**
```bash
# Find process using port 8000
lsof -i :8000

# Kill process
kill -9 <PID>

# Or use different port
uv run uvicorn app.main:app --reload --port 8001
```

**SlowAPI error - "parameter 'response' must be an instance of starlette.responses.Response":**
```bash
# This error occurs when rate-limited endpoints are missing the Response parameter
# All endpoints with @conditional_limit decorator need:

from fastapi import Response

@conditional_limit("5 per 15 minutes")
async def my_endpoint(
    response: Response,  # Required by SlowAPI
    # ... other parameters
):
    pass
```

This issue has been fixed in all authentication endpoints. If you encounter it in new code, ensure the `Response` parameter is the first parameter after the decorator.

---

## Docker Compose Commands

### Start All Services

```bash
# Start in background
docker compose up -d

# Start and view logs
docker compose up

# Start specific services
docker compose up -d redis db
```

### Stop Services

```bash
# Stop all services
docker compose stop

# Stop specific service
docker compose stop redis

# Stop and remove containers
docker compose down
```

### View Logs

```bash
# All services
docker compose logs

# Specific service
docker compose logs redis

# Follow logs
docker compose logs -f redis
```

### Manage Containers

```bash
# List running containers
docker compose ps

# Restart service
docker compose restart redis

# Remove all containers and volumes
docker compose down -v
```

---

## Environment Variables Reference

Create a `.env` file in the project root with these variables:

```bash
# Project
PROJECT_NAME=Ayni

# Database Configuration
POSTGRES_SERVER=localhost
POSTGRES_PORT=5432
POSTGRES_USER=ayni_user
POSTGRES_PASSWORD=changethis
POSTGRES_DB=ayni_dev

# Redis Configuration
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=changethis-secret-key-for-local-dev-only
FIRST_SUPERUSER=admin@example.com
FIRST_SUPERUSER_PASSWORD=changethis

# Backend CORS
BACKEND_CORS_ORIGINS=["http://localhost:5173"]

# Frontend
FRONTEND_HOST=http://localhost:5173

# Environment
ENVIRONMENT=local

# Docker Compose Configuration
STACK_NAME=ayni-stack
DOMAIN=localhost
DOCKER_IMAGE_BACKEND=ayni-backend
DOCKER_IMAGE_FRONTEND=ayni-frontend

# Optional: Email Configuration (not required for local dev)
# SMTP_HOST=
# SMTP_USER=
# SMTP_PASSWORD=
# EMAILS_FROM_EMAIL=

# Optional: Monitoring & Observability
# Sentry error tracking and performance monitoring
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
SENTRY_ENVIRONMENT=local
SENTRY_TRACES_SAMPLE_RATE=0.1

# Flower UI for Celery monitoring (username:password)
# Access at http://localhost:5555
FLOWER_BASIC_AUTH=admin:admin
```

---

## Port Reference

| Service             | Port | URL                                    |
|---------------------|------|----------------------------------------|
| Frontend            | 5173 | http://localhost:5173                  |
| Backend             | 8000 | http://localhost:8000                  |
| API Docs            | 8000 | http://localhost:8000/docs             |
| Monitoring Metrics  | 8000 | http://localhost:8000/api/v1/monitoring/metrics |
| Celery Task Monitor | 8000 | http://localhost:8000/api/v1/monitoring/celery/tasks |
| Flower UI           | 5555 | http://localhost:5555                  |
| PostgreSQL          | 5432 | postgresql://localhost:5432/ayni_dev   |
| Redis               | 6379 | redis://localhost:6379/0               |

---

## Additional Resources

- **Backend API Docs:** Once running, visit http://localhost:8000/docs
- **Health Check:** http://localhost:8000/api/v1/health
- **Project Documentation:** `/docs` folder
- **Story Files:** `.bmad-ephemeral/stories/`

---

## Tips for Productive Development

1. **Use tmux or terminal tabs** to run multiple services simultaneously
2. **Enable auto-reload** for backend (`--reload` flag) and frontend (`vite` does this automatically)
3. **Monitor logs** from all services to catch errors early
4. **Use Redis CLI** to debug caching issues
5. **Check health endpoint** regularly to ensure all services are healthy
6. **Run tests frequently** to catch regressions early

---

## Next Steps

After setting up local environment:

1. Run migrations: `cd backend && uv run alembic upgrade head`
2. Create test user: Use `/api/v1/utils/test-user` endpoint (local environment only)
3. Start development: Begin implementing features following the stories in `.bmad-ephemeral/stories/`
4. Run tests: Ensure all tests pass before committing changes
