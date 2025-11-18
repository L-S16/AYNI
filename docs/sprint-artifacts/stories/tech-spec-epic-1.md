# Epic Technical Specification: Foundation & Project Infrastructure

Date: 2025-11-12
Author: Gabe
Epic ID: 1
Status: Draft

---

## Overview

Epic 1 establishes the technical foundation for MasMeCrece, a multi-tenant SaaS platform for Chilean retail analytics. This epic creates the bedrock infrastructure upon which all subsequent features will be built: project scaffolding, database architecture with PostgreSQL Row-Level Security (RLS) for multi-tenant isolation, core API structure with FastAPI, background processing with Celery + Redis, CI/CD pipelines for automated deployment to Railway, environment configuration, database seeding for development, comprehensive security testing for tenant isolation, and observability infrastructure for monitoring production health.

This epic directly supports PRD requirements for multi-tenant isolation (NFR2.11-2.14), authentication infrastructure (FR1.1-1.9), and sets up the technical groundwork for CSV processing (Epic 4), analytics dashboards (Epic 5), and cross-tenant benchmarking (Epic 7).

## Objectives and Scope

**In Scope:**
- Project initialization using FastAPI cookiecutter with PostgreSQL, replacing Chakra UI frontend with fresh React 19 + Tailwind CSS build
- PostgreSQL 17.5 database setup with Row-Level Security (RLS) policies for tenant isolation on all tenant-scoped tables
- Core FastAPI application structure with health endpoints, CORS middleware, request logging, global exception handlers
- Celery worker + Redis integration for background job processing (CSV uploads, aggregation pipelines)
- CI/CD pipeline with GitHub Actions deploying backend to Railway and frontend to Render
- Environment configuration management with Pydantic BaseSettings, secure secrets storage
- Database migration strategy with Alembic, including seed data for development (demo tenant, users, companies, locations, sample transactions)
- Automated multi-tenant security audit suite with cross-tenant access tests running in CI pipeline
- Observability setup with Sentry for error tracking, performance monitoring for API/Celery, alerting for critical failures

**Out of Scope:**
- Authentication implementation (Epic 2)
- Company/Location management UI (Epic 3)
- CSV processing logic (Epic 4)
- Dashboard analytics (Epic 5)
- Benchmarking features (Epic 7)
- Billing integration (Epic 8)

## System Architecture Alignment

This epic implements the architectural decisions from [architecture.md](../../docs/architecture.md):

**ADR-001:** FastAPI cookiecutter backend + fresh Tailwind frontend - Story 1.1 generates FastAPI template, Story 1.1 deletes Chakra frontend and rebuilds with React 19 + Tailwind CSS

**ADR-002:** PostgreSQL RLS for multi-tenant isolation - Story 1.2 implements RLS policies on `tenants`, `users`, `companies`, `locations` tables, enforcing tenant_id filtering at database level

**ADR-003:** Celery + Redis for background processing - Story 1.4 configures Celery worker with Redis broker for async CSV processing and aggregation pipelines (Epic 4)

**ADR-006:** Early deployment strategy - Story 1.5 deploys to Railway (backend) + Render (frontend) immediately after basic setup to catch integration issues early

**ADR-007:** Playwright for critical path testing - Story 1.8 implements automated security tests that will be extended to E2E tests in Epic 2+

**Technology Stack Alignment:**
- Backend: FastAPI (latest from cookiecutter), PostgreSQL 17.5, SQLAlchemy 2.0.44 with asyncpg, Python ≥3.9
- Frontend: React 19 + TypeScript, Vite, Tailwind CSS (no Chakra)
- Background Jobs: Celery 5.5.3 + Redis 7.x
- Deployment: Railway (backend + PostgreSQL + Redis), Render (frontend static hosting)
- Testing: pytest + pytest-asyncio (backend), Vitest + Playwright (frontend)
- Monitoring: Sentry for error tracking, Railway logs for operations

## Detailed Design

### Services and Modules

| Module/Service | Responsibility | Inputs | Outputs | Owner |
|----------------|---------------|--------|---------|-------|
| **Backend Core (`backend/app/main.py`)** | FastAPI application entry point, middleware setup, router aggregation | HTTP requests | HTTP responses | Story 1.3 |
| **Database Session (`backend/app/db/base.py`)** | SQLAlchemy async engine, session management, RLS context setup | Database URL, tenant_id | Database sessions | Story 1.2 |
| **RLS Policy Manager (`backend/app/services/rls.py`)** | Set PostgreSQL RLS context for each request | tenant_id from JWT | PostgreSQL session variable | Story 1.2 |
| **Celery Worker (`backend/app/workers/celery_app.py`)** | Background task processing, job scheduling | Redis broker, task definitions | Task results | Story 1.4 |
| **Health Check Service (`backend/app/api/v1/endpoints/health.py`)** | API health status, database connectivity, Redis status | None | Health status JSON | Story 1.3 |
| **Migration Manager (Alembic)** | Database schema versioning, migration execution | Migration scripts | Applied schema changes | Story 1.7 |
| **Seeding Service (`backend/app/db/init_db.py`)** | Development data generation | Seed configuration | Demo tenant, users, companies | Story 1.7 |
| **Security Audit Suite (`backend/app/tests/security/`)** | Cross-tenant isolation validation | Test database | Test pass/fail results | Story 1.8 |
| **Observability Service (`backend/app/core/logging.py`)** | Structured logging, error tracking integration | Log events, errors | Sentry events, log streams | Story 1.9 |
| **Frontend App (`frontend/src/App.tsx`)** | React application root, routing, theme provider | User interactions | UI components | Story 1.1 |
| **CI/CD Pipeline (`.github/workflows/`)** | Automated testing, deployment to Railway + Render | Git push events | Deployed applications | Story 1.5 |

### Data Models and Contracts

**Core Database Tables (Story 1.2):**

```sql
-- Tenants table (root multi-tenancy table)
CREATE TABLE tenants (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Users table (references tenant)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    email VARCHAR(320) UNIQUE NOT NULL,
    hashed_password VARCHAR(1024) NOT NULL,
    role VARCHAR(20) DEFAULT 'viewer', -- owner, manager, analyst, viewer
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Row-Level Security Policy
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON users
    USING (tenant_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Companies table
CREATE TABLE companies (
    id SERIAL PRIMARY KEY,
    tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    owner_id UUID NOT NULL REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    country VARCHAR(2) NOT NULL, -- ISO 3166-1 alpha-2 (CL for Chile)
    identifier VARCHAR(50) NOT NULL, -- RUT for Chile, other for non-Chile
    industry VARCHAR(100),
    timezone VARCHAR(50) DEFAULT 'America/Santiago',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(identifier)
);

ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON companies
    USING (tenant_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Locations table (1-N per company)
CREATE TABLE locations (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    address TEXT, -- For physical stores
    website VARCHAR(500), -- For web-based businesses
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

ALTER TABLE locations ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy_via_company ON locations
    USING (company_id IN (
        SELECT id FROM companies WHERE tenant_id = current_setting('app.current_tenant', TRUE)::INTEGER
    ));
```

**Indexes (Performance):**
```sql
CREATE INDEX idx_users_tenant_id ON users(tenant_id);
CREATE INDEX idx_companies_tenant_id ON companies(tenant_id);
CREATE INDEX idx_locations_company_id ON locations(company_id);
```

**Data Integrity Constraints:**
- CASCADE DELETE: Deleting tenant → deletes all users, companies, locations
- UNIQUE constraints: email (users), identifier (companies)
- Foreign key references enforce referential integrity

### APIs and Interfaces

**Health Check Endpoints (Story 1.3):**

```python
# GET /health - Basic health check
Response 200:
{
    "status": "healthy"
}

# GET /api/v1/health - Detailed health check
Response 200:
{
    "status": "success",
    "data": {
        "api": "healthy",
        "database": "connected",
        "redis": "connected",
        "celery": "running",
        "timestamp": "2025-11-12T10:30:00Z"
    }
}
```

**API Response Format (Standard across all endpoints):**

```python
# Success Response
{
    "status": "success",
    "data": {...},
    "message": null
}

# Error Response
{
    "status": "error",
    "message": "User-friendly error message in Spanish",
    "errors": [
        {"field": "email", "message": "Invalid email format"}
    ]
}
```

**Middleware Pipeline (Story 1.3):**

1. **CORS Middleware:** Allow frontend origin (http://localhost:5173 dev, https://masmecrece.cl prod)
2. **Request Logging Middleware:** Log all requests with request_id, tenant_id, user_id, path, method, duration
3. **RLS Context Middleware:** Set PostgreSQL session variable `app.current_tenant` from JWT token (Story 1.2)
4. **Exception Handler Middleware:** Catch all unhandled exceptions, format as error response, log to Sentry

**Celery Task Interface (Story 1.4):**

```python
# Task definition
@celery_app.task(bind=True, max_retries=3)
def example_background_task(self, param1: str, param2: int):
    try:
        # Task logic here
        return {"status": "success", "result": "..."}
    except Exception as exc:
        # Exponential backoff: 60s, 120s, 240s
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))

# Task invocation from API
task = example_background_task.delay("value1", 123)
return {"task_id": task.id, "status": "processing"}
```

### Workflows and Sequencing

**Story Implementation Sequence:**

```
Story 1.1 (Project Init & Monorepo Setup)
    ↓
Story 1.2 (PostgreSQL RLS Foundation) ← Blocks ALL other epics
    ↓
Story 1.3 (Core API Structure & Health Endpoints)
    ↓
Story 1.4 (Redis + Celery Integration) ← Needed for Epic 4 (CSV processing)
    ↓
Story 1.5 (CI/CD Pipeline & Railway Deployment)
    ↓
Story 1.6 (Environment Configuration & Secrets)
    ↓
Story 1.7 (Database Seeding & Migration Strategy)
    ↓
Story 1.8 (Multi-Tenant Security Audit Suite) ← Depends on 1.2 RLS + 2.3 JWT
    ↓
Story 1.9 (Observability & Monitoring Setup)
```

**Critical Dependency Flow:**
- **Story 1.2 (RLS)** → Blocks ALL epics (no data security = no features)
- **Story 1.4 (Celery)** → Blocks Epic 4 (CSV processing requires async tasks)
- **Story 1.5 (Deployment)** → Enables early testing of Railway + Render integration
- **Story 1.8 (Security Tests)** → Prevents catastrophic tenant data leaks

**Request Processing Flow (Story 1.3):**

```
1. HTTP Request arrives at FastAPI
    ↓
2. CORS middleware validates origin
    ↓
3. Request logging middleware assigns request_id, logs start
    ↓
4. RLS Context middleware extracts tenant_id from JWT, sets PostgreSQL session variable
    ↓
5. Route handler executes (future Epic 2-8 endpoints)
    ↓
6. Database queries automatically filtered by tenant_id (RLS enforcement)
    ↓
7. Response formatted with standard wrapper {status, data, message}
    ↓
8. Request logging middleware logs completion, duration
    ↓
9. HTTP Response sent to client
```

**Database Migration Flow (Story 1.7):**

```
1. Developer creates migration: `alembic revision --autogenerate -m "description"`
    ↓
2. Alembic generates migration file in `backend/alembic/versions/`
    ↓
3. Developer reviews migration, adds manual RLS policies if needed
    ↓
4. Apply to local: `alembic upgrade head`
    ↓
5. Test migration works correctly
    ↓
6. Commit migration file to git
    ↓
7. CI/CD applies migration to Railway on deployment
```

## Non-Functional Requirements

### Performance

**API Response Time (NFR1.8):**
- Target: <500ms p95 for health check endpoints
- Implementation: Async FastAPI + asyncpg for non-blocking database queries
- Monitoring: Request logging middleware tracks response duration, alerts if p95 > 500ms

**Database Connection Pooling (NFR1.9):**
- Min connections: 5
- Max connections: 20
- Connection reuse prevents overhead of establishing new connections per request
- SQLAlchemy async engine with asyncpg driver

**Scalability Baseline (NFR1.14-1.16):**
- System SHALL establish performance baseline at 100 companies / 10M transactions
- Story 1.9 implements monitoring to track query performance from Day 1
- Dashboard load time, database query time, concurrent user capacity tracked
- Architectural review triggered if metrics exceed thresholds

### Security

**Multi-Tenant Isolation (NFR2.11-2.14 - CRITICAL):**
- PostgreSQL Row-Level Security enforces tenant isolation at database level (Story 1.2)
- RLS policies MUST be enabled on ALL tenant-scoped tables: users, companies, locations, transactions, aggregates
- RLS context set on EVERY request via middleware: `SELECT set_config('app.current_tenant', :tenant_id, false)`
- Tenant ID NEVER accepted from client requests, ALWAYS derived from authenticated JWT token
- Cross-tenant access attempts logged as security incidents (Story 1.9)

**Security Audit Suite (Story 1.8 - PREVENTS CATASTROPHIC FAILURE):**
- Automated tests attempt cross-tenant data access, verify all attempts blocked
- Tests validate RLS policies exist on ALL tables with tenant_id
- Tests verify JWT token tenant_id properly enforced in queries
- Runs in CI pipeline on every PR (blocking merge if failed)
- Test scenarios:
  - User A attempts to query User B's company data (different tenants)
  - API request with manipulated JWT tenant_id claim
  - Direct database query bypassing application layer
- Security audit report generated showing all tested scenarios

**Password Security (NFR2.2):**
- Hashing: bcrypt with cost factor 12 (Epic 2 will implement)
- Validation: Minimum 8 characters required
- Reset tokens: 1-hour expiration (Epic 2)

**Data in Transit (NFR2.1):**
- All connections use TLS 1.3
- Railway + Render provide HTTPS by default

**SQL Injection Prevention (NFR2.4):**
- SQLAlchemy parameterized queries (never string concatenation)
- All inputs validated with Pydantic schemas

### Reliability/Availability

**Uptime Target (NFR3.1):**
- 99.5% uptime (22 hours downtime/year allowance)
- Railway provides managed infrastructure with automatic failover
- Story 1.5 implements health checks for monitoring availability

**Backup & Recovery (NFR3.4-3.7):**
- Railway PostgreSQL: Daily automatic backups (included with managed service)
- 30-day retention period
- Point-in-time recovery within 24 hours
- Critical data replicated across availability zones

**Error Handling (NFR3.8-3.11):**
- Global exception handler middleware catches all unhandled errors (Story 1.3)
- User-facing errors formatted with clear Spanish guidance
- All errors logged with full context: tenant_id, user_id, request_id, stack trace
- Critical errors trigger alerts to operations team (Story 1.9 via Sentry)

**Background Job Processing (NFR3.12-3.16):**
- Celery tasks automatically retry 3 times with exponential backoff (Story 1.4)
- Failed jobs logged with full error context
- Monitoring dashboard shows queue depth, processing time, failure rate (Story 1.9)
- Users SHALL see real-time progress updates via WebSocket or polling (Epic 4)

### Observability

**Error Tracking (Story 1.9 - NFR5.9-5.12):**
- Sentry integration for error tracking
  - JavaScript errors from frontend
  - Python exceptions from backend
  - Error grouping and stack traces
- All errors logged with structured context: tenant_id, user_id, request_id, endpoint, params

**Performance Monitoring (Story 1.9 - NFR1.21-1.24):**
- Track metrics from Day 1:
  - API response times (p50, p95, p99)
  - Database query performance
  - Celery task duration (aggregation job status: running, failed, completed)
  - Task queue depth
- Railway Logs for operations monitoring (MVP)
- Datadog or NewRelic for advanced monitoring (Post-MVP)

**Alerting (Story 1.9 - NFR1.22):**
- Alerts configured for:
  - API error rate >1%
  - API p95 >500ms
  - Database CPU >70%
  - Database connection failures
  - Aggregation job failures (Epic 4)
  - Webhook delivery failures (Epic 8)
- Alert channels: Email/Slack notifications
- On-call rotation responds within 15 minutes

**Structured Logging (NFR5.9 - Story 1.9):**
- Format: Structured JSON with loguru or structlog
- Include in EVERY log:
  - timestamp, log_level, message
  - tenant_id, user_id, request_id
  - endpoint, method, duration (for API requests)
- Log levels: INFO (operations), ERROR (failures), WARNING (security events)
- Railway Logs dashboard for real-time log viewing, filtering, search

## Dependencies and Integrations

**Backend Dependencies (Python ≥3.10):**

| Package | Version | Purpose | Story |
|---------|---------|---------|-------|
| `fastapi[standard]` | >=0.114.2, <1.0.0 | Web framework, ASGI server | 1.1, 1.3 |
| `sqlmodel` | >=0.0.21, <1.0.0 | ORM (SQLAlchemy + Pydantic) | 1.2 |
| `psycopg[binary]` | >=3.1.13, <4.0.0 | PostgreSQL driver (psycopg3) | 1.2 |
| `alembic` | >=1.12.1, <2.0.0 | Database migrations | 1.7 |
| `celery[redis]` | ==5.5.3 | Background task queue | 1.4 |
| `redis` | >=5.0.0 | Cache + Celery broker | 1.4 |
| `fastapi-users[sqlalchemy]` | ==15.0.1 | User management, OAuth | Epic 2 |
| `pydantic-settings` | >=2.2.1, <3.0.0 | Environment config | 1.6 |
| `sentry-sdk[fastapi]` | >=1.40.6, <2.0.0 | Error tracking | 1.9 |
| `passlib[bcrypt]` | >=1.7.4, <2.0.0 | Password hashing | Epic 2 |
| `bcrypt` | ==4.3.0 | Cryptographic functions | Epic 2 |
| `pyjwt` | >=2.8.0, <3.0.0 | JWT token handling | Epic 2 |
| `python-multipart` | >=0.0.7, <1.0.0 | File upload handling | Epic 4 |
| `httpx` | >=0.25.1, <1.0.0 | HTTP client for OAuth | Epic 2 |
| `tenacity` | >=8.2.3, <9.0.0 | Retry logic | 1.4 |

**Note:** `gabeda-core` (CSV processing engine) will be installed from GitHub in Epic 4:
```bash
uv pip install git+https://github.com/Brownbull/gabeda_core.git
```

**Frontend Dependencies (Node.js ≥18):**

| Package | Version | Purpose | Story |
|---------|---------|---------|-------|
| `react` | ^19.2.0 | UI framework | 1.1 |
| `react-dom` | ^19.2.0 | React renderer | 1.1 |
| `vite` | ^7.2.2 | Build tool + dev server | 1.1 |
| `typescript` | ~5.9.3 | Type safety | 1.1 |
| `tailwindcss` | ^4.1.17 | CSS framework | 1.1 |
| `@tanstack/react-query` | ^5.90.7 | Server state management | Epic 2+ |
| `zustand` | ^5.0.8 | UI state management | Epic 2+ |
| `axios` | ^1.13.2 | HTTP client | Epic 2+ |
| `react-router-dom` | ^7.9.5 | Client-side routing | Epic 2+ |
| `react-i18next` | ^16.3.1 | Internationalization | Epic 8 |
| `recharts` | ^3.4.1 | Charts and graphs | Epic 5 |
| `date-fns` | ^4.1.0 | Date manipulation | Epic 3+ |

**External Services:**

| Service | Purpose | Story | Configuration |
|---------|---------|-------|---------------|
| **Railway PostgreSQL** | Managed PostgreSQL 17.5 database | 1.2, 1.5 | Connection URL in environment variables |
| **Railway Redis** | Managed Redis 7.x for Celery + caching | 1.4, 1.5 | Connection URL in environment variables |
| **Railway** | Backend deployment + managed services | 1.5 | Deploy via Railway CLI or GitHub integration |
| **Render** | Frontend static hosting + CDN | 1.5 | Deploy via GitHub integration, build command: `npm run build` |
| **Sentry** | Error tracking and performance monitoring | 1.9 | DSN in environment variables |
| **Google OAuth** | OAuth 2.0 authentication provider | Epic 2 | Client ID + secret in environment variables |

**Development Tools:**

| Tool | Purpose | Story |
|------|---------|-------|
| `pytest` | Backend testing framework | 1.8 |
| `mypy` | Python type checking | 1.1 |
| `ruff` | Python linting + formatting | 1.1 |
| `pre-commit` | Git hooks for code quality | 1.1 |
| `coverage` | Code coverage reporting | 1.8 |
| `eslint` | TypeScript linting | 1.1 |
| `playwright` | E2E testing (future) | Epic 2+ |
| `vitest` | Frontend unit testing (future) | Epic 2+ |

## Acceptance Criteria (Authoritative)

Epic 1 is considered complete when ALL of the following criteria are met:

**AC1: Project Structure Initialized (Story 1.1)**
- ✅ Backend directory exists with FastAPI structure from cookiecutter
- ✅ Frontend directory exists with React 19 + TypeScript + Tailwind CSS (NO Chakra)
- ✅ Both dev servers start successfully: `uvicorn app.main:app --reload` and `npm run dev`
- ✅ Pre-commit hooks configured for linting (ruff for Python, eslint for TypeScript)
- ✅ Project committed to git with tag `v0.1-cookiecutter` preserved

**AC2: PostgreSQL RLS Multi-Tenancy (Story 1.2)**
- ✅ PostgreSQL 17.5 database initialized with tables: `tenants`, `users`, `companies`, `locations`
- ✅ RLS policies enabled on ALL tenant-scoped tables
- ✅ RLS context set on every database session: `SELECT set_config('app.current_tenant', :tenant_id, false)`
- ✅ Alembic migrations working: `alembic upgrade head` applies schema successfully
- ✅ Connection pooling configured (min 5, max 20 connections)

**AC3: Core API Functional (Story 1.3)**
- ✅ Health endpoints respond:
  - `GET /health` returns 200 with `{"status": "healthy"}`
  - `GET /api/v1/health` returns detailed health info (database + Redis status)
- ✅ CORS middleware allows frontend origin
- ✅ Request logging middleware captures all requests with request_id
- ✅ Global exception handler catches errors and formats as `{status, message, errors}` structure
- ✅ API documentation auto-generated at `/docs` (Swagger UI)

**AC4: Celery + Redis Operational (Story 1.4)**
- ✅ Redis connection established and verified in health check
- ✅ Celery worker starts successfully: `celery -A app.workers.celery_app worker`
- ✅ Sample background task can be queued and executed successfully
- ✅ Task retry logic works: 3 retries with exponential backoff (60s, 120s, 240s)
- ✅ Caching utilities available for database query results

**AC5: CI/CD Deployed Successfully (Story 1.5)**
- ✅ Backend deployed to Railway with PostgreSQL + Redis managed services
- ✅ Frontend deployed to Render with static hosting + CDN
- ✅ GitHub Actions pipeline runs on push: backend tests + frontend tests + deployment
- ✅ Health check endpoints accessible at production URLs
- ✅ Rollback mechanism documented

**AC6: Environment Configuration Secure (Story 1.6)**
- ✅ `.env.example` files document all required variables
- ✅ Sensitive values stored in Railway/Render environment variables (NOT committed to git)
- ✅ Configuration validation fails fast on missing required variables
- ✅ Pydantic Settings loads config from environment

**AC7: Database Seeding Ready (Story 1.7)**
- ✅ Migrations apply successfully on fresh database: `alembic upgrade head`
- ✅ Seed data includes: 1 demo tenant, 2 demo users (owner, manager), 1 demo company with 2 locations, sample transactions
- ✅ Seed script documented: `python seeds.py`
- ✅ Rollback procedures tested: `alembic downgrade -1`

**AC8: Multi-Tenant Security Validated (Story 1.8)**
- ✅ Automated security test suite runs successfully
- ✅ Tests attempt cross-tenant data access, verify ALL attempts blocked
- ✅ Tests validate RLS policies exist on ALL tables with tenant_id
- ✅ Tests verify JWT token tenant_id properly enforced
- ✅ Security tests run in CI pipeline, blocking merge if failed
- ✅ Security audit report generated showing all tested scenarios

**AC9: Observability Operational (Story 1.9)**
- ✅ Sentry integration captures errors from backend + frontend
- ✅ Performance monitoring tracks API response times (p50, p95, p99)
- ✅ Celery task monitoring shows: task status, queue depth, failed task retries
- ✅ Alerts configured for: API error rate >1%, aggregation failures, database failures
- ✅ Structured logging includes: tenant_id, user_id, request_id in ALL logs
- ✅ Railway Logs dashboard accessible for real-time monitoring

## Traceability Mapping

| Acceptance Criteria | Spec Section | Component/Module | Test Idea |
|---------------------|--------------|------------------|-----------|
| **AC1: Project Init** | Services & Modules → Backend Core, Frontend App | `backend/app/main.py`, `frontend/src/App.tsx` | E2E test: Start both dev servers, verify health endpoint, verify frontend loads |
| **AC2: PostgreSQL RLS** | Data Models → Core Database Tables | `backend/app/db/base.py`, `backend/alembic/versions/*.py` | Unit test: Create 2 tenants, set RLS context to tenant 1, query should only return tenant 1 data |
| **AC3: Core API** | APIs & Interfaces → Health Check Endpoints | `backend/app/api/v1/endpoints/health.py` | Integration test: GET /health returns 200, GET /api/v1/health returns database + Redis status |
| **AC4: Celery + Redis** | Services & Modules → Celery Worker | `backend/app/workers/celery_app.py`, `backend/app/workers/tasks.py` | Integration test: Queue task → verify task executes → verify retry logic on failure |
| **AC5: CI/CD Deployed** | Workflows → Database Migration Flow | `.github/workflows/*.yml`, `railway.toml`, `render.yaml` | Manual test: Push to main → verify CI passes → verify deployed URLs accessible |
| **AC6: Environment Config** | Non-Functional Requirements → Security | `backend/app/core/config.py` | Unit test: Missing required env var → app fails to start with clear error message |
| **AC7: Database Seeding** | Services & Modules → Seeding Service | `backend/app/db/init_db.py` | Integration test: Run seeds.py → verify demo tenant + users + companies created |
| **AC8: Security Audit** | Non-Functional Requirements → Multi-Tenant Isolation | `backend/app/tests/security/*.py` | Security test suite: Attempt cross-tenant query → verify blocked, attempt JWT manipulation → verify blocked |
| **AC9: Observability** | Non-Functional Requirements → Observability | `backend/app/core/logging.py`, Sentry integration | Integration test: Trigger error → verify Sentry captures event, verify logs include tenant_id |

## Risks, Assumptions, Open Questions

**Risks:**

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| **RLS policy gaps** allowing cross-tenant data access | CRITICAL - Data breach | Medium | Story 1.8 security audit suite catches ALL gaps before production |
| **Railway deployment issues** delaying early testing | High - Blocks Epic 2+ testing | Medium | Story 1.5 deploys immediately after basic setup, troubleshoots Railway config early |
| **Celery worker failures** blocking CSV processing (Epic 4) | High - Core feature unavailable | Low | Story 1.4 implements retry logic, monitoring alerts on failures |
| **Performance degradation** as tenant count grows | Medium - User experience impact | Medium | Story 1.9 establishes performance baseline, monitors query times from Day 1 |
| **Sentry cost overrun** from excessive error logging | Low - Budget impact | Low | Configure sampling rate, filter noisy errors, alert on budget thresholds |

**Assumptions:**

1. **Railway PostgreSQL** provides sufficient performance for 100 companies / 10M transactions (MVP scale)
2. **psycopg3** (PostgreSQL driver) supports all RLS features required for multi-tenant isolation
3. **fastapi-users** library handles OAuth flows correctly (Epic 2 dependency)
4. **Tailwind CSS 4.x** is stable enough for production use (currently in beta)
5. **React 19** is production-ready (released late 2024, stable by 2025)
6. **gabeda-core** library integrates cleanly with FastAPI + Celery architecture (Epic 4 dependency)
7. Development team has access to Railway + Render accounts with billing configured

**Open Questions:**

| Question | Owner | Due By | Resolution |
|----------|-------|--------|------------|
| Do we need horizontal scaling for Celery workers in MVP? | Architect | Story 1.4 | Start with 1 worker, monitor queue depth, scale if >5 minute lag |
| Should we use Railway Database Backups or implement custom backup strategy? | Architect | Story 1.5 | Use Railway managed backups for MVP (30-day retention), custom backups post-MVP |
| What should be the RLS policy for `aggregates_*` tables added in Epic 4? | Architect | Story 1.2 | Same policy as transactions table: filter by company_id → tenant_id |
| Do we need a separate staging environment or is Railway review apps sufficient? | PM | Story 1.5 | Railway review apps for PR previews, dedicated staging env post-MVP if budget allows |
| Should Sentry capture all errors or sample at 10% to reduce costs? | Architect | Story 1.9 | Capture 100% in MVP, adjust sampling based on volume after 1 month |

## Test Strategy Summary

**Testing Philosophy (from Architecture):**
- **At most 1 mocking test** per function/component
- **At least 1 integration test** using real components/data
- **Critical paths MUST be tested** with automated security tests
- **70% overall coverage target**, 90% for critical paths (auth, RLS, CSV processing)

**Story 1.8: Security Test Suite (CRITICAL - PREVENTS CATASTROPHIC FAILURE):**

```python
# Test: Cross-Tenant Data Access Prevention
def test_rls_prevents_cross_tenant_access(test_db):
    # Setup: Create 2 tenants with companies
    tenant1 = create_tenant(name="Tenant 1")
    tenant2 = create_tenant(name="Tenant 2")
    company1 = create_company(tenant_id=tenant1.id, name="Company A")
    company2 = create_company(tenant_id=tenant2.id, name="Company B")

    # Set RLS context to tenant1
    test_db.execute(text("SELECT set_config('app.current_tenant', :tid, false)"), {"tid": tenant1.id})

    # Query companies
    companies = test_db.query(Company).all()

    # Assert: Only tenant1's company visible
    assert len(companies) == 1
    assert companies[0].id == company1.id
    assert companies[0].tenant_id == tenant1.id

# Test: JWT Tenant ID Enforcement
def test_jwt_tenant_id_cannot_be_manipulated(test_client):
    # Setup: User with tenant_id=1, attempt to access tenant_id=2 data
    token = create_jwt(user_id="user1", tenant_id=1)

    # Attempt to query tenant 2 company with manipulated request
    response = test_client.get(
        "/api/v1/companies/999",  # Company belongs to tenant 2
        headers={"Authorization": f"Bearer {token}"},
        params={"tenant_id": 2}  # Attacker tries to override
    )

    # Assert: Request blocked (404 or 403)
    assert response.status_code in [403, 404]
    assert "tenant_id" not in response.json().get("data", {})

# Test: RLS Policy Existence Validation
def test_all_tenant_tables_have_rls_policies(test_db):
    tenant_tables = ["users", "companies", "locations", "transactions", "aggregates_daily"]

    for table in tenant_tables:
        # Query PostgreSQL system catalog for RLS policies
        result = test_db.execute(text(f"""
            SELECT tablename FROM pg_policies
            WHERE tablename = '{table}' AND policyname LIKE '%tenant_isolation%'
        """)).fetchone()

        assert result is not None, f"Table {table} missing RLS policy!"
```

**Backend Unit Tests (Story 1.3, 1.4):**
- Health check endpoint returns correct structure
- Celery task retry logic executes 3 times
- Configuration validation fails on missing env vars
- Database connection pooling reuses connections

**Backend Integration Tests (Story 1.2, 1.7):**
- Alembic migrations apply successfully
- Seed data creates demo tenant + users + companies
- Database queries respect RLS context
- Celery tasks execute end-to-end

**Frontend Tests (Future - Epic 2+):**
- Vitest for component tests (login form, dashboard cards)
- Playwright E2E tests for critical paths (login → dashboard → CSV upload)
- Chrome DevTools verification (no console errors, no blank screens)

**CI/CD Tests (Story 1.5):**
- GitHub Actions pipeline runs on every push
- Backend tests must pass (pytest with coverage report)
- Security tests must pass (blocking merge if failed)
- Deployment tests verify production URLs accessible

**Manual Testing Checklist (Story 1.5):**
- [ ] Backend deployed to Railway, health endpoint accessible
- [ ] Frontend deployed to Render, React app loads
- [ ] PostgreSQL + Redis connected and healthy
- [ ] Celery worker running and processing tasks
- [ ] Sentry capturing errors
- [ ] Railway Logs showing structured logs with tenant_id
- [ ] Security audit report shows all scenarios passed

---

**Epic 1 Technical Specification Complete**

This tech spec provides the detailed technical blueprint for Epic 1: Foundation & Project Infrastructure. All 9 stories are fully specified with acceptance criteria, traceability mappings, and test strategies.

**Next Action:** Create individual user stories from this tech spec using `/bmad:bmm:workflows:create-story`
