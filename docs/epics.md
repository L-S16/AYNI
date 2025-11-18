# masmecrece - Epic Breakdown

**Author:** Gabe
**Date:** 2025-11-18
**Project Level:** Method (Multi-location retail analytics SaaS)
**Target Scale:** MVP → 50 customers in 6 months

---

## Overview

This document provides the complete epic and story breakdown for masmecrece, decomposing the requirements from the [PRD](./PRD/) into implementable stories.

**Living Document Notice:** This document incorporates context from PRD, UX Design, and Architecture workflows. It provides detailed implementation guidance for Phase 4 development.

### Epic Summary

- **Epic 1:** Foundation & Infrastructure Setup (9 stories)
- **Epic 2:** Authentication & User Management (8 stories)
- **Epic 3:** Company & Multi-Location Management (7 stories)
- **Epic 4:** Data Upload & Processing Pipeline (10 stories)
- **Epic 5:** Dashboard Analytics & Visualizations (9 stories)
- **Epic 6:** Performance Index & Cross-Tenant Benchmarking (8 stories)
- **Epic 7:** Localization, Billing & Polish (6 stories)

**Total:** 7 epics, 57 stories

---

## Functional Requirements Inventory

**1. User Management & Authentication:**
- FR1.1: Email/password OR Google OAuth 2.0 authentication
- FR1.2: User profile with email verification
- FR1.3: 30-day session via refresh tokens
- FR1.4: Multiple users per company with roles
- FR1.5: 4 roles (Owner, Manager, Analyst, Viewer)
- FR1.6-1.9: Role-based permissions

**2. Company & Multi-Tenancy:**
- FR2.1: Multiple companies per user
- FR2.2-2.5: Company creation with unique identifier (RUT/string)
- FR2.6: Company switcher
- FR2.7: Isolated data (no cross-contamination)
- FR2.8: Configurable company settings
- FR2.9-2.12: Playground demo
- FR2.13-2.18: Multi-location management
- FR2.20-2.28: Data retention & processing model

**3. Data Pipeline & Processing:**
- FR3.1-3.3: CSV upload with drag-drop, Replace/Append modes, column mapping
- FR3.4-3.7: Column mapping (required, optional, inferable)
- FR3.8-3.13: Validation & mapping templates
- FR3.14-3.17: Multi-temporal aggregation (6 dimensions)
- FR3.18-3.21: Data storage & lineage
- FR3.19-3.30: Chilean POS format intelligence

**4. Dashboard & Analytics:**
- FR4.1-4.4: Annual dashboard (12 monthly cards)
- FR4.5-4.12: Monthly dashboard & navigation
- FR4.13-4.26: Multi-location dashboard
- FR4.27-4.31: Hybrid time granularity navigation
- FR4.32-4.42: Opinionated analytics philosophy

**5. Performance Index & Gamification:**
- FR5.1-5.3: Performance score calculation
- FR5.4-5.6: Visual ranking system

**6. Cross-Tenant Benchmarking:**
- FR6.1-6.48: Sector comparison, data privacy, multi-level benchmarking, opt-in incentive model, cold start strategy, percentile educational context, conversion funnel, re-engagement campaigns, sector consolidation, privacy model

**7. Localization & Accessibility:**
- FR7.1-7.10: Multi-language, currency, theme support

**8. Billing & Subscription:**
- FR8.1-8.8: Stripe integration, usage tracking

**9. AI & Future Capabilities:**
- FR9.1-9.3: AI-ready dataset architecture

**10. Launch Validation & Risk Mitigation:**
- FR10.1-FR10.26: Acquisition validation, engagement monitoring, aha moment optimization, competitive monitoring, partnership strategy, hyper-growth contingency, multi-POS positioning

---

## FR Coverage Map

| Epic | Functional Requirements Covered |
|------|--------------------------------|
| **Epic 1: Foundation** | Infrastructure for all FRs (deployment, testing, project structure) |
| **Epic 2: Authentication** | FR1.1-1.9 (User Management & Authentication) |
| **Epic 3: Company Management** | FR2.1-2.28 (Company, Multi-Tenancy, Locations, Demo, Data Retention) |
| **Epic 4: Data Pipeline** | FR3.1-3.30 (CSV Upload, Validation, Column Mapping, Aggregation, Chilean POS) |
| **Epic 5: Dashboard Analytics** | FR4.1-4.42 (Annual/Monthly/Location Dashboards, Navigation, Analytics Philosophy) |
| **Epic 6: Benchmarking** | FR5.1-5.6 (Performance Index), FR6.1-6.48 (Cross-Tenant Benchmarking) |
| **Epic 7: Localization & Billing** | FR7.1-7.10 (Localization), FR8.1-8.8 (Billing), FR10.1-10.26 (Launch Validation) |

---

## Epic 1: Foundation & Infrastructure Setup

**Goal:** Establish technical foundation with FastAPI backend, React frontend, PostgreSQL database, and deployment pipeline to Railway + Render. Users can verify the platform is operational through health endpoints.

**Epic Value:** Infrastructure foundation enabling all subsequent development (greenfield project exception)

**FRs Covered:** Infrastructure needs for all functional requirements

---

### Story 1.1: Project Initialization & Monorepo Setup

**As a** developer,
**I want** the project initialized with FastAPI backend and React frontend in a monorepo structure,
**So that** I have a solid foundation for all subsequent development.

**Acceptance Criteria:**

**Given** I am starting a new greenfield project
**When** I run the cookiecutter command and delete the Chakra frontend
**Then** I have a FastAPI backend with SQLAlchemy, and a fresh React + TypeScript + Tailwind frontend

**And** the project structure matches the architecture document:
- `/backend` with FastAPI app, models, API endpoints, tests
- `/frontend` with React + Vite + Tailwind (no Chakra)
- `/docs` with PRD, UX, Architecture documents
- `docker-compose.yml` for local development
- Git repository initialized with proper `.gitignore`

**And** I can run `docker-compose up -d` to start PostgreSQL + Redis locally

**And** backend starts with `uvicorn app.main:app --reload` on port 8000

**And** frontend starts with `npm run dev` on port 5173

**Prerequisites:** None (first story)

**Technical Notes:**
- Use `tiangolo/full-stack-fastapi-postgresql` cookiecutter
- Tag commit as `v0.1-cookiecutter` before deleting frontend
- Delete entire `/frontend` from cookiecutter
- Create fresh React app: `npm create vite@latest frontend -- --template react-ts`
- Install Tailwind CSS, PostCSS, Autoprefixer
- Configure `tailwind.config.js` with content paths
- Add Tailwind directives to `src/index.css`
- Install core dependencies: axios, react-router-dom, @tanstack/react-query, zustand
- Verify both backend and frontend run locally without errors

---

### Story 1.2: PostgreSQL Database Setup with RLS Foundation

**As a** developer,
**I want** PostgreSQL 17.5 configured with Row-Level Security policies for multi-tenant isolation,
**So that** tenant data is isolated at the database level and cannot be bypassed in application code.

**Acceptance Criteria:**

**Given** I have a running PostgreSQL instance (via docker-compose or Railway)
**When** I run Alembic migrations
**Then** the database schema is created with these core tables:
- `users` (managed by fastapi-users)
- `companies` with RLS enabled
- `locations` with RLS enabled
- RLS policies created: `tenant_isolation_policy` on both tables

**And** I can execute SQL: `SELECT set_config('app.current_tenant', '123', false);`

**And** subsequent queries on `companies` and `locations` are automatically filtered by `company_id = 123`

**And** I can verify RLS by creating two companies and confirming cross-tenant queries return no results

**And** database connection string is configured in `.env` file

**And** SQLAlchemy async engine connects successfully with asyncpg driver

**Prerequisites:** Story 1.1 (project structure exists)

**Technical Notes:**
- PostgreSQL version: 17.5 (Railway managed or local Docker)
- Create initial Alembic migration for `users`, `companies`, `locations` tables
- Enable RLS: `ALTER TABLE companies ENABLE ROW LEVEL SECURITY;`
- Create policy: `CREATE POLICY tenant_isolation_policy ON companies USING (id = current_setting('app.current_tenant', TRUE)::INTEGER);`
- Add RLS helper function in `app/services/rls.py` to set tenant context
- Write test in `tests/test_rls.py` to verify tenant isolation
- Document RLS setup in migration file comments
- Connection string format: `postgresql+asyncpg://user:pass@localhost:5432/masmecrece`

---

### Story 1.3: Core API Structure & Health Endpoints

**As a** developer,
**I want** the FastAPI application structured with versioned API routes and health check endpoints,
**So that** I can verify the backend is running and ready for feature development.

**Acceptance Criteria:**

**Given** I have the FastAPI backend running
**When** I navigate to `http://localhost:8000/docs`
**Then** I see the auto-generated Swagger UI with API documentation

**And** I can access `GET /health` endpoint returning:
```json
{
  "status": "success",
  "data": {
    "service": "masmecrece-api",
    "version": "1.0.0",
    "environment": "development"
  }
}
```

**And** I can access `GET /api/v1/health` endpoint returning database connection status:
```json
{
  "status": "success",
  "data": {
    "database": "connected",
    "redis": "connected"
  }
}
```

**And** all API responses follow the wrapped format: `{status, data, message}`

**And** error responses follow the format: `{status, message, errors: []}`

**Prerequisites:** Story 1.1, 1.2 (database configured)

**Technical Notes:**
- Create `app/api/v1/router.py` to aggregate all v1 endpoints
- Create `app/api/v1/endpoints/health.py` with health check logic
- Implement database ping: `await session.execute(text("SELECT 1"))`
- Implement Redis ping: `await redis.ping()`
- Create response wrapper schema in `app/schemas/response.py`
- Add middleware to wrap all responses in standard format
- Configure CORS for frontend (allow localhost:5173 in development)
- Set up structured logging with tenant_id context
- Return proper HTTP status codes (200 for success, 500 for service errors)

---

### Story 1.4: Redis Integration for Caching & Background Jobs

**As a** developer,
**I want** Redis configured for caching and as a message broker for Celery,
**So that** I can cache dashboard data and process CSV uploads asynchronously.

**Acceptance Criteria:**

**Given** I have Redis running (via docker-compose or Railway)
**When** I configure the Redis connection in the backend
**Then** I can store and retrieve cached values using Redis client

**And** I can verify Redis connection via health endpoint: `GET /api/v1/health` shows `"redis": "connected"`

**And** Celery worker starts successfully with command: `celery -A app.workers.celery_app worker --loglevel=info`

**And** I can create a test Celery task and verify it executes:
```python
@celery_app.task
def test_task():
    return "Task executed successfully"
```

**And** Redis is configured as both cache backend and Celery broker

**And** environment variables include `REDIS_URL` with connection string

**Prerequisites:** Story 1.1, 1.3 (core API structure exists)

**Technical Notes:**
- Install dependencies: `celery[redis]==5.5.3`, `redis`
- Create `app/workers/celery_app.py` with Celery configuration
- Configure broker: `broker_url = os.getenv("REDIS_URL")`
- Configure result backend: `result_backend = os.getenv("REDIS_URL")`
- Create Redis client singleton in `app/core/cache.py`
- Implement cache decorator for dashboard endpoints (future use)
- Set up separate Celery process in docker-compose
- Add Celery worker health check (verify worker is consuming tasks)
- Document Celery task patterns in architecture notes
- Test task retry with exponential backoff (3 retries max)

---

### Story 1.5: CI/CD Pipeline & Deployment to Railway

**As a** developer,
**I want** automated CI/CD pipeline deploying backend to Railway and frontend to Render,
**So that** I can verify deployments work early and catch integration issues before building features.

**Acceptance Criteria:**

**Given** I have Railway and Render accounts configured
**When** I push code to the main branch on GitHub
**Then** GitHub Actions runs backend tests and deploys to Railway

**And** GitHub Actions builds frontend and deploys to Render

**And** I can access the deployed backend at `https://<app-name>.railway.app/health`

**And** I can access the deployed frontend at `https://<app-name>.onrender.com`

**And** Frontend connects to backend API via environment variable `VITE_API_URL`

**And** Railway PostgreSQL database is provisioned and migrations run automatically

**And** Railway Redis is provisioned and accessible from backend

**And** Deployment status is visible in GitHub Actions (passing/failing)

**Prerequisites:** Story 1.1, 1.2, 1.3, 1.4 (all core infrastructure complete)

**Technical Notes:**
- Create `.github/workflows/backend-deploy.yml` for Railway deployment
- Create `.github/workflows/frontend-deploy.yml` for Render deployment
- Configure Railway:
  - Add PostgreSQL service
  - Add Redis service
  - Set environment variables: `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`
  - Configure start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - Run migrations on deploy: `railway run alembic upgrade head`
- Configure Render:
  - Set build command: `cd frontend && npm install && npm run build`
  - Set publish directory: `frontend/dist`
  - Add environment variable: `VITE_API_URL=https://<backend>.railway.app`
  - Configure SPA routing: rewrite `/*` to `/index.html`
- Test deployed health endpoints
- Document deployment URLs in README.md
- Set up Railway CLI for local testing: `railway run <command>`

---

### Story 1.6: Environment Configuration & Secrets Management

**As a** developer,
**I want** secure environment variable management for development, testing, and production,
**So that** secrets are never committed to Git and configuration is environment-specific.

**Acceptance Criteria:**

**Given** I am working in development, testing, or production environments
**When** I configure environment variables
**Then** development uses `.env` file (not committed to Git)

**And** testing uses `.env.test` file with test database credentials

**And** production uses Railway/Render environment variables UI

**And** `.env.example` file is committed showing required variables (without secrets):
```
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/masmecrece_dev
REDIS_URL=redis://localhost:6379
SECRET_KEY=<generate-random-secret>
GOOGLE_OAUTH_CLIENT_ID=<your-google-client-id>
GOOGLE_OAUTH_CLIENT_SECRET=<your-google-secret>
ENVIRONMENT=development
```

**And** Pydantic `BaseSettings` loads configuration from environment variables

**And** sensitive values (passwords, API keys) are never logged

**And** configuration validation fails fast on startup if required variables are missing

**Prerequisites:** Story 1.1, 1.5 (deployment configured)

**Technical Notes:**
- Create `app/core/config.py` with Pydantic `BaseSettings`
- Add `.env` to `.gitignore`
- Create `.env.example` with placeholder values
- Generate `SECRET_KEY` using: `openssl rand -hex 32`
- Configure different database URLs for dev/test/prod
- Implement config validation on app startup
- Document environment setup in README.md
- Add environment checks in tests (skip integration tests if no test DB)

---

### Story 1.7: Database Seeding & Migration Strategy

**As a** developer,
**I want** database seeding scripts for demo data and a clear migration strategy,
**So that** I can quickly test features with realistic data and safely evolve the schema.

**Acceptance Criteria:**

**Given** I have a fresh database
**When** I run `python -m app.db.seed` command
**Then** demo data is created:
- 1 demo user (`demo@masmecrece.cl`)
- 1 demo company ("Restaurante Demo") with Chilean RUT
- 3 demo locations (Casa Matriz, Sucursal 1, Sucursal 2)
- 12 months of synthetic transaction data (10,000 transactions)
- Pre-calculated aggregates (daily, monthly, yearly)

**And** I can log in with demo credentials and see populated dashboards

**And** I can run Alembic migrations forward: `alembic upgrade head`

**And** I can rollback migrations: `alembic downgrade -1`

**And** migrations include both schema changes AND data migrations when needed

**And** RLS policies are created via migrations (not manual SQL)

**And** migration files are documented with comments explaining changes

**Prerequisites:** Story 1.2 (database structure exists)

**Technical Notes:**
- Create `app/db/seed.py` with seeding logic
- Use `faker` library for realistic Chilean demo data
- Generate transactions with realistic Chilean business patterns:
  - Restaurant: Higher sales 12pm-3pm, 7pm-10pm
  - Seasonal variation (December higher sales)
  - Chilean holidays (September 18 spike)
- Implement idempotent seeding (check if demo user exists, skip if present)
- Create Alembic migration template for RLS policies
- Document migration best practices in `alembic/README.md`
- Add `--reset` flag to seed script to drop and recreate demo data
- Test migrations: create migration → apply → rollback → verify schema
- Seed data should NOT be in production (only dev/testing)

---

### Story 1.8: Multi-Tenant Security Audit Suite

**As a** developer,
**I want** comprehensive security tests validating multi-tenant isolation,
**So that** I have confidence that tenant data cannot leak across companies.

**Acceptance Criteria:**

**Given** I have the RLS policies configured
**When** I run the security test suite: `pytest tests/security/ -v`
**Then** all tenant isolation tests pass:

**Test 1: Cross-tenant query prevention**
- Create 2 companies (Tenant A, Tenant B)
- Set RLS context to Tenant A
- Query companies table → only Tenant A visible
- Query locations table → only Tenant A locations visible
- Query transactions table → only Tenant A transactions visible

**Test 2: JWT token tenant isolation**
- User from Tenant A logs in → JWT contains `tenant_id: A`
- API request with Tenant A JWT → RLS context set to A
- Attempt to access Tenant B data via API → 403 Forbidden

**Test 3: Tenant context bypass prevention**
- Attempt to set RLS context from client request → rejected
- Tenant ID always derived from authenticated JWT token
- No endpoint accepts `tenant_id` as request parameter

**Test 4: SQL injection attack resistance**
- Attempt SQL injection in company name, identifier fields
- All queries use parameterized SQLAlchemy statements
- No raw SQL string concatenation

**And** security test report documents all attack vectors tested

**And** tests run automatically in CI/CD pipeline

**Prerequisites:** Story 1.2, 1.3 (RLS and API structure complete)

**Technical Notes:**
- Create `tests/security/test_rls_isolation.py`
- Create `tests/security/test_jwt_tenant_context.py`
- Create `tests/security/test_sql_injection.py`
- Use pytest fixtures to create isolated test companies
- Implement negative tests (verify failures when expected)
- Test with real database (not mocked)
- Document security assumptions in test docstrings
- Add security regression tests for any discovered vulnerabilities
- Run security tests in separate CI job with badge in README
- Target: 100% pass rate on all security tests

---

### Story 1.9: Observability & Monitoring Setup

**As a** developer,
**I want** structured logging and basic monitoring configured,
**So that** I can debug issues and understand system health in development and production.

**Acceptance Criteria:**

**Given** the application is running in any environment
**When** I view application logs
**Then** all logs are structured JSON format with these fields:
```json
{
  "timestamp": "2025-11-18T10:30:00-03:00",
  "level": "INFO",
  "message": "User registered successfully",
  "tenant_id": 123,
  "user_id": "uuid",
  "request_id": "uuid",
  "environment": "production"
}
```

**And** I can filter logs by:
- `tenant_id` (all actions for a specific company)
- `user_id` (all actions for a specific user)
- `request_id` (trace full request lifecycle)
- `level` (ERROR, WARNING, INFO)

**And** errors include stack traces and context for debugging

**And** Railway logs show structured logs in dashboard

**And** I can query logs via Railway CLI: `railway logs --filter "tenant_id=123"`

**And** critical errors trigger alerts (email to developer)

**And** performance metrics are logged:
- Request duration (p50, p95, p99)
- Database query time
- Celery task execution time

**Prerequisites:** Story 1.3, 1.5 (API and deployment configured)

**Technical Notes:**
- Install `structlog` or `loguru` for structured logging
- Create `app/core/logging.py` with logger configuration
- Add middleware to inject `request_id`, `tenant_id`, `user_id` into all logs
- Configure log levels per environment (DEBUG in dev, INFO in prod)
- Implement request duration middleware with Prometheus histogram
- Configure Railway to retain logs for 30 days
- Set up log-based alerts in Railway for ERROR-level logs
- Add logging best practices to architecture document
- Document log query examples in README.md
- Test logging by triggering errors and verifying structured output

---

## Epic 2: Authentication & User Management

**Goal:** Users can register, log in securely with email/password or Google OAuth, verify their email, reset passwords, manage sessions with JWT tokens, and access role-based features.

**Epic Value:** Users can ACCESS the platform securely

**FRs Covered:** FR1.1-1.9 (User Management & Authentication)

---

### Story 2.1: Email/Password Registration & Login

**As a** new user,
**I want** to register with email and password and log in securely,
**So that** I can create an account and access the platform.

**Acceptance Criteria:**

**Given** I am a new user
**When** I navigate to `/register` page
**Then** I see a registration form with email field (RFC 5322 validation), password field (8+ chars, 1 uppercase, 1 number, 1 special), password confirmation, password strength meter, and "Register" button

**And** when I submit valid credentials, backend creates user account using fastapi-users, sends verification email, returns JWT tokens (access: 24h, refresh: 30d), and redirects to onboarding

**And** when I navigate to `/login` page and submit valid credentials, I receive JWT tokens and redirect to dashboard

**And** login attempts are rate-limited to 5 per 15 minutes per IP

**And** failed login shows: "Invalid email or password" (no user enumeration)

**Prerequisites:** Story 1.2, 1.3

**Technical Notes:** fastapi-users[sqlalchemy]==15.0.1, bcrypt cost factor 12, JWT HS256, access token payload: {sub, tenant_id, role, exp}, refresh token in httpOnly cookie, frontend: Tailwind components, slowapi rate limiting

---

### Story 2.2: Email Verification Flow

**As a** registered user,
**I want** to verify my email address via a verification link,
**So that** the platform confirms my email is valid.

**Acceptance Criteria:**

**Given** I just registered, **When** registration completes, **Then** I receive email with verification link expiring in 24 hours

**And** when I click link, backend validates token, marks user verified, shows success message, redirects to dashboard

**And** unverified users see banner: "Por favor verifica tu email" and cannot create companies

**Prerequisites:** Story 2.1

**Technical Notes:** SendGrid/AWS SES, HTML email templates, JWT verification token {sub, type: "email_verification", exp: 24h}, frontend: VerifyEmail.tsx page

---

### Story 2.3: JWT Token Generation & Refresh

**As a** logged-in user,
**I want** my session to remain active for 30 days with automatic token refresh,
**So that** I don't have to log in repeatedly.

**Acceptance Criteria:**

**Given** I am logged in, **When** access token expires (24h), **Then** frontend auto-requests new token using refresh token

**And** backend validates refresh token, issues new access token, rotates refresh token (invalidates old), returns new tokens

**And** if refresh token invalid/expired, user logged out and redirected to login

**And** all API requests include Authorization: Bearer header, 401 triggers auto-refresh

**Prerequisites:** Story 2.1

**Technical Notes:** Access token in memory (Zustand), refresh token httpOnly cookie, /api/v1/auth/refresh endpoint, axios interceptor for 401, token blacklist in Redis

---

### Story 2.4: Password Reset Flow

**As a** user who forgot my password,
**I want** to reset it via email link,
**So that** I can regain access securely.

**Acceptance Criteria:**

**Given** I forgot password, **When** I click "¿Olvidaste tu contraseña?" and submit email, **Then** I receive reset email with link expiring in 1 hour

**And** when I click link, I see form with new password field, confirm field, strength meter

**And** when I submit, backend validates token, updates password (bcrypt), invalidates token, shows success, redirects to login

**Prerequisites:** Story 2.1, 2.2

**Technical Notes:** JWT reset token {sub, type: "password_reset", exp: 1h}, store used tokens in Redis, /api/v1/auth/forgot-password and /api/v1/auth/reset-password endpoints

---

### Story 2.5: Google OAuth 2.0 Integration

**As a** user,
**I want** to sign up/login using my Google account,
**So that** I can access without creating a password.

**Acceptance Criteria:**

**Given** I'm on login/register page, **When** I click "Continuar con Google", **Then** redirected to Google OAuth consent

**And** when I authorize, Google redirects to /auth/google/callback, backend exchanges code for token, retrieves email/profile, creates user (if new) or logs in, user marked verified, I receive JWT tokens and redirect to dashboard

**And** I can link/unlink Google from existing account

**Prerequisites:** Story 2.1, 2.2

**Technical Notes:** httpx-oauth (fastapi-users), Google Cloud Console OAuth app, scopes: openid/email/profile, oauth_accounts table, /api/v1/auth/google/authorize and /callback endpoints

---

### Story 2.6: Role-Based Access Control (RBAC) Implementation

**As a** company owner,
**I want** to assign roles to team members with specific permissions,
**So that** I can control access to billing, dashboards, and management features.

**Acceptance Criteria:**

**Given** I am Owner, **When** I invite team member, **Then** I assign role: Owner (full access), Manager (dashboards/reports, no billing), Analyst (read-only, exports), or Viewer (limited dashboards, no exports)

**And** role permissions enforced at API level: billing endpoints Owner-only, upload Owner/Manager/Analyst, dashboards all roles

**And** non-authorized access returns 403 Forbidden: "No tienes permisos para esta acción"

**And** frontend hides UI based on role, user role in JWT payload, role changes effective on next login

**Prerequisites:** Story 2.1, 2.3

**Technical Notes:** role enum in users table, company_users association table, require_role dependency, @require_role decorator, usePermissions hook, <ProtectedRoute> component

---

### Story 2.7: User Invitation System

**As a** company owner,
**I want** to invite team members to join my company,
**So that** multiple users can collaborate.

**Acceptance Criteria:**

**Given** I am Owner, **When** I navigate to Settings → Team Members and click "+ Invite Team Member", **Then** I see form with email, role dropdown, optional message

**And** when I submit, backend creates invitation with unique token, sends email with accept link expiring in 7 days

**And** when invitee clicks link: if existing account, add to company with role; if new, redirect to registration with pre-filled email

**And** Owner can revoke pending invitations and remove team members (except last owner)

**Prerequisites:** Story 2.1, 2.6

**Technical Notes:** invitations table {company_id, email, role, token, inviter_id, status, expires_at}, /api/v1/users/invite POST, /api/v1/invitations/accept POST, JWT invitation token {company_id, email, role, exp: 7d}

---

### Story 2.8: Frontend Auth UI Components

**As a** user,
**I want** a polished, mobile-first authentication experience,
**So that** logging in feels professional and effortless.

**Acceptance Criteria:**

**Given** I use auth UI, **When** I view any auth page, **Then** I see Chilean-localized interface (Spanish labels, "Iniciar sesión"), mobile-responsive (48x48px touch targets, single-column, thumb-friendly buttons)

**And** forms have excellent UX: autofocus, tab navigation, Enter submits, inline validation, password toggle, loading states, success animations

**And** auth layout includes: MasMeCrece logo, tagline, gradient background, card-style form, footer links

**And** error handling is user-friendly with Spanish messages, auth state persists, protected routes redirect to login

**Prerequisites:** All previous Epic 2 stories

**Technical Notes:** AuthLayout.tsx, FormInput.tsx, PasswordInput.tsx, GoogleOAuthButton.tsx components, Tailwind mobile-first, shadcn/ui, react-hook-form + zod validation, useAuth hook, Zustand persistence, <ProtectedRoute>

---

## Epic 3: Company & Multi-Location Management

**Goal:** Users can create companies with RUT validation, manage multiple companies, add/edit locations, use playground demo, and switch between companies seamlessly.

**Epic Value:** Users can ORGANIZE their multi-location businesses

**FRs Covered:** FR2.1-2.28 (Company, Multi-Tenancy, Locations, Demo, Data Retention)

---

### Story 3.1: Company Creation with RUT Validation

**As a** verified user,
**I want** to create a company with Chilean RUT or other identifier,
**So that** I can start managing my business data.

**Acceptance Criteria:**

**Given** I am verified user, **When** I click "Create Company", **Then** I see form: name, country dropdown (Chile/Other), identifier field (RUT if Chile, text if Other), industry dropdown, timezone

**And** when country=Chile, identifier field validates RUT format (XX.XXX.XXX-X), checks digit calculation, prevents duplicates

**And** when I submit valid data, backend creates company with auto-generated primary location (name from company name + " - Casa Matriz"), I'm set as Owner, tenant_id added to my JWT, redirected to onboarding

**And** company creation triggers RLS context setup, I can immediately query my company data

**Prerequisites:** Story 2.1, 2.2, 1.2 (auth + RLS)

**Technical Notes:** /api/v1/companies POST, RUT validation algorithm (Chilean DV calculation), companies table with UNIQUE(identifier), auto-create first location, set RLS context, frontend: CompanyCreate.tsx with RUT input mask (XX.XXX.XXX-X formatting)

---

### Story 3.2: Company Switcher & Multi-Company Support

**As a** user with multiple companies,
**I want** to easily switch between my companies,
**So that** I can manage different businesses from one account.

**Acceptance Criteria:**

**Given** I belong to multiple companies, **When** I view the main navigation, **Then** I see company switcher dropdown showing current company name with chevron icon

**And** when I click switcher, I see list of all my companies (Owner/Manager/Analyst roles), each showing: company name, role badge, location count

**And** when I select different company, backend updates RLS context (set_config app.current_tenant), frontend refreshes dashboard data, JWT refreshed with new tenant_id, URL updates: /dashboard?company_id=123

**And** selected company persists across page refreshes (stored in Zustand + localStorage)

**And** I can create unlimited companies per user account

**Prerequisites:** Story 3.1, 2.6 (company creation + RBAC)

**Technical Notes:** user_companies junction table {user_id, company_id, role}, /api/v1/users/me/companies GET, RLS context switch on company change, Zustand selectedCompanyId state, CompanySwitcher.tsx dropdown component, persist to localStorage

---

### Story 3.3: Location Management (Add/Edit/Delete)

**As a** company user,
**I want** to add, edit, and delete locations within my company,
**So that** I can track performance across multiple stores/sites.

**Acceptance Criteria:**

**Given** I'm in company settings, **When** I navigate to Locations tab, **Then** I see list of all locations with: name, address/website, is_primary badge, edit/delete actions

**And** when I click "+ Add Location", I see form: name (required), address (for physical stores), website (for web businesses), one of address/website required

**And** when I submit, backend creates location linked to current company, CSV uploads can now be tagged to this location, location appears in dashboard filters

**And** when I edit location, I can update name/address/website, cannot change is_primary (only via "Set as Primary" action)

**And** when I delete location: if 2+ locations exist, confirm deletion and remove; if last location, prevent deletion with error: "No puedes eliminar la última ubicación"

**And** first location is auto-marked as_primary during company creation

**Prerequisites:** Story 3.1 (company exists)

**Technical Notes:** locations table {company_id, name, address, website, is_primary}, /api/v1/companies/{id}/locations CRUD endpoints, RLS policy on locations, frontend: LocationsList.tsx, LocationForm.tsx, validation: address OR website required

---

### Story 3.4: Playground Demo Company with Synthetic Data

**As a** new user,
**I want** an auto-created demo company with realistic data,
**So that** I can explore features before uploading my own data.

**Acceptance Criteria:**

**Given** I complete registration, **When** first login occurs, **Then** backend auto-creates demo company: name="Demo - [Industry]", industry selected from 5 options (Restaurant/Distributor/Clothing/Electronics/Medical), 12 months synthetic transactions (10,000 rows), 3 demo locations, pre-calculated aggregates

**And** demo banner persists on all pages: "Estás usando datos de demostración. [Crea tu empresa real →]", banner dismissible per session

**And** I can explore full platform: view dashboards, see performance index, test benchmarking (simulated sector data), navigate between locations

**And** I can create real company anytime (demo remains accessible via company switcher)

**And** demo company cannot upload real data (CSV upload blocked with: "This is a demo account")

**Prerequisites:** Story 3.1, 1.7 (company creation + seeding)

**Technical Notes:** Auto-create on first login (check user.demo_created flag), use seed.py logic for synthetic data, demo transactions follow realistic patterns (restaurant: lunch/dinner peaks, Chilean holidays), is_demo boolean on companies table, DemoBanner.tsx component, block /api/v1/data/upload for demo companies

---

### Story 3.5: Company Settings & Configuration

**As a** company owner,
**I want** to configure company settings,
**So that** dashboards and features work correctly for my business.

**Acceptance Criteria:**

**Given** I am Owner, **When** I navigate to Settings → Company, **Then** I see editable fields: company name, industry, country, timezone (Santiago/Chile default), currency (CLP for Chile), fiscal year start month

**And** when I update settings, backend validates changes, updates company record, dashboard displays reflect new timezone/currency, I see success: "Configuración actualizada"

**And** settings include data retention policy info: "Archivos CSV se eliminan a los 15 días. Datos procesados se conservan indefinidamente."

**And** I can view company identifier (RUT) but cannot edit (immutable after creation)

**And** only Owner can access company settings, other roles see 403

**Prerequisites:** Story 3.1, 2.6 (company + RBAC)

**Technical Notes:** /api/v1/companies/{id} PUT endpoint (Owner only), settings: name, industry, country, timezone, currency, fiscal_year_start, frontend: CompanySettings.tsx form, timezone dropdown (pytz timezones), currency dropdown (CLP/USD/EUR), validation: prevent duplicate company names within same user

---

### Story 3.6: Multi-Location Dashboard View Toggle

**As a** user with multiple locations,
**I want** to view aggregated company metrics or drill into specific locations,
**So that** I can understand both overall and location-specific performance.

**Acceptance Criteria:**

**Given** my company has 2+ locations, **When** I view dashboard, **Then** I see: company-level aggregated view (default), location breakdown panel showing each location's metrics, clickable location cards to drill into location-specific view

**And** when I click location card, dashboard filters to that location only, breadcrumb shows: Dashboard > Company > [Location Name], all charts/metrics filtered to location, "View All Locations" button returns to company view

**And** if company has 1 location, no location breakdown panel shown (simpler UI)

**And** location filter persists in URL: /dashboard?location_id=5, shareable URLs maintain location context

**Prerequisites:** Story 3.3 (locations exist)

**Technical Notes:** Dashboard detects location count, show/hide location panel, /api/v1/analytics/dashboard?company_id=X&location_id=Y endpoint, frontend: LocationBreakdownPanel.tsx, LocationCard.tsx, breadcrumb navigation, URL state management via react-router-dom

---

### Story 3.7: Data Retention & Privacy Compliance Display

**As a** company owner,
**I want** to understand how my data is stored and retained,
**So that** I'm confident the platform complies with Chilean data protection laws.

**Acceptance Criteria:**

**Given** I am reviewing company settings, **When** I view Data & Privacy section, **Then** I see clear explanation: "CSV files deleted after 15 days", "Processed transaction data retained indefinitely (anonymized)", "PII removed during processing", "Data localization: Chile (if applicable)"

**And** I see data processing timeline visualization showing: Upload → Process (15 days) → Delete CSV → Retain aggregated data

**And** I can download my company's data (GDPR-like export): all transactions, aggregates, user data in JSON format

**And** I can request full data deletion (with confirmation: "This cannot be undone"), deletion removes all company data including users, transactions, aggregates

**And** privacy page links to: Chilean Data Protection Law 19.628 compliance statement, data processor classification explanation

**Prerequisites:** Story 3.5 (company settings)

**Technical Notes:** /api/v1/companies/{id}/export GET (generates ZIP with JSON files), /api/v1/companies/{id}/delete DELETE (soft delete with cascade), frontend: DataPrivacy.tsx page, timeline visualization component, CSV deletion scheduled Celery task (runs nightly, deletes files older than 15 days), document data retention in privacy policy

---

## Epic 4: Data Upload & Processing Pipeline

**Goal:** Users can upload CSV files with intelligent column mapping, Chilean POS format detection, validation, and automatic multi-temporal aggregation, seeing their data transform into actionable insights.

**Epic Value:** Users can GET THEIR DATA into the system effortlessly

**FRs Covered:** FR3.1-3.30 (CSV Upload, Validation, Column Mapping, Aggregation, Chilean POS Intelligence)

---

### Story 4.1: CSV File Upload UI with Drag & Drop

**As a** user,
**I want** to upload CSV files easily via drag-and-drop or file picker,
**So that** I can import my transaction data quickly.

**Acceptance Criteria:**

**Given** I navigate to /upload page, **When** I see upload zone, **Then** I can drag CSV file and drop, OR click "Select File" to browse, file must be .csv extension, max size 10MB

**And** when file selected, frontend reads first 10 rows client-side, displays preview table showing detected columns and sample data, shows file info: name, size, row count estimate

**And** I see mode selector: "Replace (overwrite existing)" or "Append (add to existing)", location selector dropdown (if 2+ locations), "Continue to Mapping →" button

**And** preview validates: file is readable CSV, has headers, has data rows, size within limit, if validation fails, shows error with retry option

**Prerequisites:** Story 3.3 (locations exist)

**Technical Notes:** Frontend: CSVUploadZone.tsx with drag-drop handlers, file reader API for preview, papaparse.js for CSV parsing, preview limited to 10 rows for performance, /api/v1/data/preview POST endpoint returns: columns[], preview_rows[], row_count, file_size_mb, UploadPreview.tsx table component

---

### Story 4.2: Smart Column Mapping Interface

**As a** user,
**I want** to map my CSV columns to system fields with auto-detection,
**So that** I don't have to manually configure every upload.

**Acceptance Criteria:**

**Given** I've selected CSV file and viewed preview, **When** I click "Continue to Mapping", **Then** I see column mapping interface: left side shows my CSV columns, right side shows required system columns (in_dt, in_trans_id, in_product_id, in_quantity, in_price_total)

**And** system auto-detects likely mappings using Chilean POS patterns: "Fecha"→in_dt, "Total"/"Monto"→in_price_total, "Producto"→in_product_id, "Cantidad"→in_quantity, shows confidence scores (High/Medium/Low)

**And** I can confirm auto-mapping or override with dropdowns, each system column shows: data type (date/number/text), format selector (date: DD/MM/YYYY vs YYYY-MM-DD, number: 1.234,56 vs 1,234.56), first 3 sample values from my CSV

**And** validation shows: required fields mapped (green check), optional fields (blue info), unmapped fields (gray)

**And** I can save mapping as template: name it, reuse for future uploads from same POS system

**Prerequisites:** Story 4.1 (file uploaded)

**Technical Notes:** Frontend: ColumnMapper.tsx component, auto-detection algorithm (keyword matching + regex patterns), Chilean POS patterns in constants, format preview (show how "1.234,56" will be parsed), /api/v1/mapping-templates CRUD endpoints, mapping_templates table {company_id, name, mapping_json, is_default}, MappingTemplateSelector.tsx dropdown

---

### Story 4.3: Chilean POS Format Detection & Validation

**As a** user with Chilean POS system,
**I want** automatic detection of Chilean number/date formats,
**So that** my data is parsed correctly without manual configuration.

**Acceptance Criteria:**

**Given** I'm mapping columns, **When** system analyzes my CSV, **Then** it auto-detects: number format (Chilean: 1.234,56 vs US: 1,234.56), date format (DD/MM/YYYY vs YYYY-MM-DD vs MM/DD/YYYY), shows detection results: "Detected Chilean format (1.234,56) ✅"

**And** if format ambiguous, I can manually select from dropdown, format preview shows: "Example: 1.234.567,89 CLP"

**And** system recognizes common Chilean POS exports: Defontana, Buk, Nubox, Siigo, generic POS, shows badge: "Chilean POS Tested ✅" if recognized

**And** if unsupported format detected, shows: "Custom format - please map carefully" with manual format selectors

**And** format settings save with mapping template for future uploads

**Prerequisites:** Story 4.2 (column mapping)

**Technical Notes:** Auto-detection: analyze 100 rows for patterns, number format: check for dot thousands vs comma decimal, date format: parse with multiple formats and validate, Chilean POS patterns database (keyword lists per system), frontend: FormatDetector.tsx component showing confidence and preview, backend: /api/v1/data/detect-format POST endpoint returns {number_format, date_format, confidence, recognized_system}

---

### Story 4.4: CSV Validation with Detailed Error Reporting

**As a** user,
**I want** comprehensive validation before processing,
**So that** I know exactly what needs fixing if my CSV has errors.

**Acceptance Criteria:**

**Given** I've completed column mapping and clicked "Upload & Process", **When** backend validates CSV, **Then** Phase 1 validation runs: required columns present, data types match (dates parseable, numbers valid), no duplicate transaction IDs, row count reasonable (<1M rows)

**And** if validation fails, I see detailed error report: error type, affected column, row numbers, sample values, suggested fix, e.g., "Invalid date format in row 15: 'invalid-date' (expected DD/MM/YYYY)"

**And** I can download rejected rows CSV with: original data, error reason column, fix suggestions

**And** I can fix issues and retry upload without losing mapping configuration

**And** if validation succeeds, I see summary: "✓ 3,421 rows validated", "Processing started...", task_id for status tracking

**Prerequisites:** Story 4.2, 4.3 (mapping + format detection)

**Technical Notes:** Backend: gabeda_core DataValidator.validate_all(), validation checks: column existence, data types, date parsing, numeric parsing, duplicate detection, return ValidationResult {is_valid, errors[], warnings[]}, frontend: ValidationErrorReport.tsx showing errors table, DownloadRejectedRows button, RetryUpload preserves mapping, /api/v1/data/upload POST returns {task_id, status: "validating"/"processing"/"completed"/"failed"}

---

### Story 4.5: Background CSV Processing with Celery

**As a** user,
**I want** large CSV uploads to process asynchronously,
**So that** I can continue using the platform while data is imported.

**Acceptance Criteria:**

**Given** validation passed and processing started, **When** backend queues Celery task, **Then** I receive task_id immediately, upload page shows: "Processing 3,421 transactions...", progress indicator (indeterminate or percentage if trackable), estimated time: "~30 seconds", cancel button

**And** backend Celery worker: loads validated CSV, processes with gabeda_core (single-loop execution), inserts transactions in batches (1,000 rows/batch), logs progress, triggers aggregation pipeline on completion, updates task status

**And** I can poll task status: /api/v1/data/status/{task_id} returns {status: "processing"/"completed"/"failed", progress_pct, rows_processed, errors[]}

**And** when complete, I see: "✓ Data uploaded successfully!", "3,421 transactions processed", "View Dashboard →" button, notification if errors occurred

**And** if task fails, I see error details, option to download error report, retry button

**Prerequisites:** Story 4.4, 1.4 (validation + Celery)

**Technical Notes:** Celery task: process_csv_task.delay(file_path, company_id, location_id, mapping_id), gabeda_core integration: process_data(file_path, mapping), batch inserts: SQLAlchemy bulk_insert_mappings, task retry: 3 attempts with exponential backoff, frontend: ProcessingStatus.tsx component, polling every 2 seconds, WebSocket alternative for real-time updates (optional), toast notification on completion

---

### Story 4.6: Mapping Template Management

**As a** user who uploads regularly,
**I want** to save and reuse column mappings,
**So that** future uploads are faster and consistent.

**Acceptance Criteria:**

**Given** I've successfully mapped columns, **When** I click "Save as Template", **Then** I see dialog: template name field, "Set as default for this location" checkbox, save button

**And** when I save, template stored with: column mappings, format settings (date/number), location_id (if location-specific), is_default flag

**And** next time I upload CSV from same location, system auto-loads default template if exists, pre-fills all mappings, I can adjust if needed

**And** I can view all saved templates: Settings → Data Templates, see list showing: template name, location, last used date, edit/delete actions

**And** I can edit template: update mappings, rename, change default status, delete template (with confirmation if default)

**Prerequisites:** Story 4.2, 4.5 (mapping + processing)

**Technical Notes:** mapping_templates table {company_id, location_id, name, mapping_json, format_settings_json, is_default, last_used_at}, /api/v1/mapping-templates CRUD, auto-load logic: query templates WHERE location_id AND is_default, frontend: SaveMappingDialog.tsx, TemplatesList.tsx in settings, TemplateEditor.tsx for editing

---

### Story 4.7: Multi-Temporal Aggregation Pipeline

**As a** user,
**I want** my transaction data automatically aggregated into time dimensions,
**So that** dashboards load instantly without recalculating every time.

**Acceptance Criteria:**

**Given** transactions uploaded successfully, **When** aggregation pipeline triggers, **Then** Celery task calculates 6 time dimensions: hourly (last 7 days), daily (last 90 days), weekly (last year), monthly (all time), quarterly (all time), yearly (all time)

**And** for each dimension, aggregates calculate: revenue (sum price_total), transaction count, average transaction value, growth % vs previous period, margin (if cost data available)

**And** aggregates stored in separate tables: aggregates_hourly, aggregates_daily, aggregates_weekly, aggregates_monthly, aggregates_quarterly, aggregates_yearly, each partitioned by company_id and location_id

**And** aggregation completes within 5 minutes for 1M transactions (NFR1.6), pipeline runs: on-demand after CSV upload, nightly scheduled job (recalc last 30 days)

**And** dashboard queries use pre-calculated aggregates (not raw transactions), Redis caches aggregate results (1 hour TTL)

**Prerequisites:** Story 4.5 (CSV processing complete)

**Technical Notes:** Celery task: trigger_aggregation.delay(company_id, location_id, date_range), aggregation SQL: window functions for growth %, CTEs for multi-level rollups, indexes: (company_id, date DESC), materialized views for complex aggregations (optional), scheduled task: @periodic_task(cron='0 2 * * *'), gabeda_core aggregation logic reuse, frontend: no direct UI, aggregates power dashboards (Epic 5)

---

### Story 4.8: Upload History & Data Lineage Tracking

**As a** user,
**I want** to view all my past uploads and their processing status,
**So that** I can track data lineage and troubleshoot issues.

**Acceptance Criteria:**

**Given** I navigate to Data → Upload History, **When** I view the list, **Then** I see all uploads with: upload date/time, file name, location, rows processed, status (completed/failed/processing), uploaded by (user name)

**And** I can filter by: date range, location, status, user (if multiple team members)

**And** I can click upload to view details: original file name, row count, validation results, processing time, mapping template used, errors (if any), download original CSV (if within 15-day retention)

**And** for failed uploads, I see: error details, rejected rows download, retry button (re-uploads with same mapping)

**And** data lineage shows: CSV → transactions → aggregates pipeline, audit trail for compliance

**Prerequisites:** Story 4.5, 4.6 (processing + templates)

**Technical Notes:** uploads table {id, company_id, location_id, user_id, file_name, file_size, row_count, status, mapping_template_id, uploaded_at, processed_at, error_log, file_path}, /api/v1/data/uploads GET with filters, frontend: UploadHistory.tsx table, UploadDetail.tsx modal, file_path stored in uploads table (S3 or local), cleanup Celery task deletes files after 15 days, audit_logs table for compliance tracking

---

### Story 4.9: Data Quality Metrics & Reporting

**As a** user,
**I want** to understand the quality of my uploaded data,
**So that** I can improve data collection and trust the insights.

**Acceptance Criteria:**

**Given** I've uploaded data, **When** processing completes, **Then** I see data quality report: total rows uploaded, clean rows processed, rejected rows (with reasons), rejection rate %, data completeness: % of optional fields populated, data anomalies detected: outliers, suspicious values

**And** report shows quality score: Excellent (>95%), Good (85-95%), Fair (70-85%), Poor (<70%), calculated from: rejection rate, completeness, anomaly count

**And** I can view quality trends over time: chart showing quality score per upload, identify degrading data quality early

**And** quality alerts trigger if: rejection rate >10%, sudden drop in quality score, critical fields missing

**And** recommendations shown: "23% of transactions missing cost data - add in_cost_total column", "15 outlier prices detected - review row 45, 67, 89..."

**Prerequisites:** Story 4.5, 4.8 (processing + history)

**Technical Notes:** Quality metrics calculated during validation/processing, store in uploads table: {rows_total, rows_clean, rows_rejected, rejection_rate, completeness_score, anomaly_count, quality_score}, anomaly detection: price/quantity outliers (>3 std deviations), gabeda_core validation warnings, frontend: DataQualityReport.tsx dashboard, QualityTrendChart.tsx, alert thresholds configurable per company

---

### Story 4.10: Replace vs Append Upload Modes

**As a** user,
**I want** to choose whether to replace or append data,
**So that** I can correct mistakes or add incremental updates.

**Acceptance Criteria:**

**Given** I'm uploading CSV, **When** I select upload mode, **Then** I see two options: "Replace (overwrite all data for this location)", "Append (add to existing data)"

**And** if I select Replace: confirmation dialog: "This will delete all existing transactions for [Location]. Continue?", upon confirmation, backend deletes existing transactions for location, inserts new data, recalculates all aggregates

**And** if I select Append: backend validates no duplicate transaction IDs, appends new rows to existing data, updates aggregates incrementally (only affected date ranges)

**And** Replace recommended for: full data re-import, fixing systemic errors, Append recommended for: daily/weekly incremental updates, new transaction batches

**And** upload history shows mode used: "Replace" or "Append" badge

**Prerequisites:** Story 4.5, 4.7 (processing + aggregation)

**Technical Notes:** Upload mode parameter: /api/v1/data/upload POST {mode: "replace"/"append"}, Replace: DELETE FROM transactions WHERE company_id AND location_id, then INSERT, Append: validate unique transaction_ids, INSERT new rows, aggregation optimization: for Append, only recalculate dates >= MIN(new transaction dates), frontend: UploadModeSelector.tsx radio buttons with explanations, confirmation dialog for Replace mode

---

## Epic 5: Dashboard Analytics & Visualizations

**Goal:** Users can view comprehensive dashboards showing annual/monthly/location performance with interactive charts, drill-down navigation, and opinionated analytics designed for non-technical business owners.

**Epic Value:** Users can SEE actionable insights from their data

**FRs Covered:** FR4.1-4.42 (Annual/Monthly/Location Dashboards, Navigation, Analytics Philosophy)

---

### Story 5.1: Annual Dashboard with Monthly Cards

**As a** user,
**I want** to view my company's annual performance at a glance,
**So that** I can quickly assess business health across the year.

**Acceptance Criteria:**

**Given** I navigate to /dashboard, **When** page loads, **Then** I see: year selector dropdown (default: current year), 12 monthly cards in 4x3 grid layout, current month highlighted with border

**And** each monthly card shows: month name (Enero, Febrero...), total revenue: $1.234.567, growth % vs previous month: ↑ 12.5% (green) or ↓ 8.2% (red), performance alert: ✅ (good), ⚠️ (warning), ❌ (critical), calculated from: revenue vs target, growth trends

**And** when I click monthly card, drills into Monthly Dashboard (Story 5.2)

**And** dashboard loads in <2 seconds (NFR1.1), data from pre-calculated aggregates, cached in Redis (5 min TTL)

**And** if company has 2+ locations, location breakdown panel shows below monthly grid (Story 5.3)

**Prerequisites:** Story 4.7, 3.1 (aggregation + company)

**Technical Notes:** /api/v1/analytics/dashboard GET {company_id, year, view: "annual"}, response: {months: [{month, revenue, growth_pct, alert_level}]}, frontend: AnnualDashboard.tsx, MonthlyCard.tsx component, Recharts for sparklines, Chilean formatting: $1.234.567, growth arrows with color coding, skeleton loading states

---

### Story 5.2: Monthly Dashboard with Daily Breakdown

**As a** user,
**I want** to view detailed metrics for a specific month,
**So that** I can understand daily performance patterns and product-level insights.

**Acceptance Criteria:**

**Given** I clicked a monthly card from annual dashboard, **When** monthly dashboard loads, **Then** I see: breadcrumb: Dashboard > 2025 > Enero, month summary: total revenue, avg daily revenue, peak day, worst day, daily revenue chart: 30/31 day line chart showing revenue per day, hover shows: date, revenue, growth vs previous day

**And** product performance section: top 10 products by revenue (table), columns: product name, quantity sold, revenue, margin %, option to expand "View All Products"

**And** if company has 2+ locations, location comparison: side-by-side bars comparing locations for this month

**And** navigation: ESC key returns to annual view, month selector dropdown to switch months, "View Daily Details →" button for day-level drill (Story 5.4)

**Prerequisites:** Story 5.1 (annual dashboard)

**Technical Notes:** /api/v1/analytics/dashboard GET {company_id, year, month, view: "monthly"}, aggregates_daily for chart data, transactions grouped by product_id for product performance, frontend: MonthlyDashboard.tsx, DailyRevenueChart.tsx (Recharts LineChart), ProductPerformanceTable.tsx, breadcrumb navigation component

---

### Story 5.3: Multi-Location Dashboard & Comparison

**As a** user with multiple locations,
**I want** to compare performance across my locations,
**So that** I can identify top performers and troubleshoot underperformers.

**Acceptance Criteria:**

**Given** my company has 2+ locations, **When** I view dashboard, **Then** location breakdown panel shows: one card per location with: location name, revenue (period: current month), growth % vs previous month, performance rank: #1, #2, #3 badges, clickable to drill into location-specific view

**And** location comparison chart: horizontal bar chart, all locations side-by-side, sorted by revenue descending, color-coded by performance tier

**And** when I click location card, filters entire dashboard to that location: breadcrumb: Dashboard > Company > [Location Name], all metrics scoped to location only, monthly/daily charts show location data, "View All Locations" button returns to company view

**And** I can compare 2 locations side-by-side: select checkbox on 2 location cards, click "Compare", see split-screen view: charts, metrics, top products for each location

**Prerequisites:** Story 3.3, 5.1 (locations + annual dashboard)

**Technical Notes:** /api/v1/analytics/dashboard GET {company_id, location_id, year}, aggregates filtered by location_id, frontend: LocationBreakdownPanel.tsx, LocationCard.tsx, LocationComparisonView.tsx, URL state: /dashboard?location_id=5, Recharts BarChart for comparison, performance rank calculation based on revenue percentiles within company

---

### Story 5.4: Hybrid Time Granularity Navigation

**As a** user,
**I want** flexible time navigation without strict hierarchy,
**So that** I can quickly jump between annual/monthly/daily/hourly views.

**Acceptance Criteria:**

**Given** I'm viewing any dashboard level, **When** I see time navigation, **Then** I have parallel access: tabs: Annual | Monthly | Daily | Hourly, quick action buttons: "Today's Performance" (jumps to current day), "This Month" (current month), "This Year" (annual view)

**And** breadcrumb shows current path but doesn't enforce strict drill-down: I can jump from Annual → Daily directly without going through Monthly

**And** dashboard displays both: "Last Month" card (monthly aggregate), "Last Day" card (daily aggregate), visible simultaneously on annual view

**And** URL reflects current view: /dashboard?view=daily&date=2025-11-18, shareable URLs maintain exact view state

**And** navigation preserves filters: if viewing specific location, time navigation keeps location filter active

**Prerequisites:** Story 5.1, 5.2 (annual + monthly dashboards)

**Technical Notes:** Frontend: TimNavigationTabs.tsx, QuickActionButtons.tsx, URL state management with react-router-dom, /api/v1/analytics/dashboard supports view parameter: annual/monthly/daily/hourly, breadcrumb component with jump links, state preservation: Zustand stores selected filters (location, date range)

---

### Story 5.5: Opinionated Analytics with Contextual Help

**As a** non-technical business owner,
**I want** curated views with explanations,
**So that** I understand what metrics mean and why they matter.

**Acceptance Criteria:**

**Given** I'm viewing dashboard, **When** I see any metric, **Then** I can hover/click info icon (ℹ️) to see tooltip: metric definition, why it matters, how it's calculated, example: "Growth %: Compares this month to last month. Positive = growing, negative = declining."

**And** dashboard provides 10-15 fixed views (no custom dashboards): Annual Overview, Monthly Deep Dive, Location Comparison, Product Performance, Daily Trends, Hour-by-Hour (restaurant patterns), Growth Analysis, Margin Analysis, Customer Insights (if customer_id available), Benchmarking (Epic 6)

**And** I can rank/favorite views: star icon on each view, favorites appear at top of navigation, drag-to-reorder favorites

**And** I can hide unused views (minimum 3 must remain visible): Settings → Dashboard Views, toggle visibility per view, personalization synced across devices

**And** NO custom date ranges beyond presets: Today, This Week, This Month, This Quarter, This Year, Last 30/60/90 Days

**And** NO drag-and-drop dashboard builders, SQL interfaces, or "analyst mode"

**Prerequisites:** Story 5.1, 5.2, 5.3 (core dashboards)

**Technical Notes:** Frontend: InfoTooltip.tsx component, predefined view list in constants, ViewSelector.tsx with favorites, DashboardPersonalization.tsx in settings, user_preferences table {user_id, favorite_views[], hidden_views[]}, /api/v1/users/preferences GET/PUT, contextual help content in i18n files (Spanish/English), view feedback: "Useful"/"Not Useful" buttons (analytics)

---

### Story 5.6: Performance Index Calculation & Display

**As a** user,
**I want** to see my performance index score,
**So that** I understand how efficiently I'm performing relative to my own baseline.

**Acceptance Criteria:**

**Given** I have uploaded data, **When** dashboard calculates performance index, **Then** formula used: (Current Month Revenue / Company Average Monthly Revenue) × 100

**And** score displayed prominently: large number with color coding: 90-100 (Green - Elite), 75-89 (Blue - Strong), 50-74 (Purple - Average), 0-49 (Grey - Needs Improvement)

**And** performance index card shows: current score: 85, tier badge: "Strong", trend arrow: ↑ +5 vs last month, historical chart: 12-month performance index trend

**And** score updates nightly after aggregation pipeline completes

**And** historical scores stored for trend analysis: performance_scores table {company_id, location_id, period_date, score, tier}

**And** if insufficient data (<3 months), shows: "Calculating baseline... Need 3+ months of data"

**Prerequisites:** Story 4.7, 5.1 (aggregation + annual dashboard)

**Technical Notes:** Celery nightly task: calculate_performance_index.delay(), formula: current_month_revenue / avg(last_12_months_revenue) * 100, tier thresholds in config, performance_scores table, /api/v1/analytics/performance-index GET, frontend: PerformanceIndexCard.tsx with color gradients, trend sparkline (Recharts), tier badge component

---

### Story 5.7: Interactive Charts with Chilean Formatting

**As a** user,
**I want** beautiful, interactive charts with Chilean number formats,
**So that** data visualization feels familiar and professional.

**Acceptance Criteria:**

**Given** I view any chart, **When** I interact with it, **Then** charts render at 60fps (smooth animations), hover tooltips show: formatted values: $1.234.567 CLP, percentages: 12,5%, dates: 15/11/2025

**And** chart types used: Line charts: revenue trends over time, Bar charts: location comparisons, product rankings, Area charts: cumulative metrics, Pie/Donut charts: category breakdowns (limited use)

**And** charts are responsive: desktop: full-width, tablet: 2-column grid, mobile: single column, stack vertically

**And** color palette: primary: trust blue (#0ea5e9), performance tiers: green/blue/purple/grey, semantic: success green, warning amber, error red

**And** charts accessible: keyboard navigation, screen reader labels, high contrast mode support

**Prerequisites:** Story 5.1, 5.2 (dashboards with charts)

**Technical Notes:** Recharts library (v3.4.1), Chilean formatting: Intl.NumberFormat('es-CL'), custom Recharts tooltip component, color palette from Tailwind config, responsive: CSS media queries + Recharts responsiveContainer, accessibility: ARIA labels, focusable chart elements, chart data limited to 1000 points (aggregate if more), loading skeletons while fetching

---

### Story 5.8: Dashboard Export & Sharing

**As a** user,
**I want** to export dashboard data and share reports,
**So that** I can present insights to stakeholders or investors.

**Acceptance Criteria:**

**Given** I'm viewing dashboard, **When** I click "Export" button, **Then** I see export options: PDF Report: formatted dashboard as PDF document, Excel: raw data in .xlsx format, Image: PNG screenshot of current view, CSV: data table export

**And** PDF report includes: company logo/name, date range, selected metrics/charts, professional formatting with MasMeCrece branding, footer: "Generated with MasMeCrece"

**And** I can share dashboard via: WhatsApp: generates image card + pre-formatted message, Email: sends PDF report to specified recipients, Link: shareable URL (requires login to view)

**And** export respects role permissions: Analyst/Manager/Owner can export, Viewer cannot (403 error)

**And** exported files include data timestamp: "Exported on 18/11/2025 10:30 CLT"

**Prerequisites:** Story 5.1, 5.2, 2.6 (dashboards + RBAC)

**Technical Notes:** Backend: /api/v1/analytics/export POST {format: "pdf"/"excel"/"csv", view, filters}, PDF generation: reportlab or WeasyPrint, Excel: openpyxl, frontend: ExportButton.tsx with dropdown menu, WhatsApp Web API for sharing, screenshot: html2canvas for image generation, rate limit exports: 10/hour per user, background Celery task for large exports

---

### Story 5.9: Real-Time Dashboard Updates & Notifications

**As a** user,
**I want** dashboards to update when new data is processed,
**So that** I always see current insights without manual refresh.

**Acceptance Criteria:**

**Given** I'm viewing dashboard with stale data, **When** new CSV upload completes processing, **Then** I see notification toast: "New data available. [Refresh Dashboard]" button

**And** when I click refresh, dashboard refetches data via React Query, charts update smoothly (animated transitions), Redis cache invalidated for affected company/location

**And** if I'm actively viewing dashboard during upload, auto-refresh after processing (with 5-second delay)

**And** "Last updated" timestamp shown: "Updated 2 minutes ago", auto-refresh option in settings: toggle auto-refresh every 5/15/30 mins

**And** real-time updates optional: WebSocket connection for live updates (post-MVP), polling fallback if WebSocket unavailable

**Prerequisites:** Story 4.5, 5.1 (processing + dashboard)

**Technical Notes:** React Query cache invalidation: queryClient.invalidateQueries(['dashboard']), notification: react-hot-toast, polling interval: React Query refetchInterval option, WebSocket (optional): Socket.IO for real-time events, backend event: emit('dashboard_updated', {company_id}), frontend: LastUpdated.tsx component, auto-refresh setting in user_preferences

---

## Epic 6: Performance Index & Cross-Tenant Benchmarking

**Goal:** Users can see their competitive ranking via percentile-based cross-tenant benchmarking, opt into data sharing, and understand how they compare to sector peers through k-anonymity protected aggregates.

**Epic Value:** Users can UNDERSTAND where they stand vs competitors (killer feature)

**FRs Covered:** FR5.1-5.6 (Performance Index), FR6.1-6.48 (Benchmarking, Privacy, Opt-in Model)

---

### Story 6.1: Sector Average Calculation (Nightly Aggregation)

**As a** system administrator,
**I want** nightly calculation of anonymized sector averages,
**So that** benchmarking data is current and privacy-protected.

**Acceptance Criteria:**

**Given** nightly Celery task runs at 2 AM, **When** calculating sector averages, **Then** for each sector (Retail/Food Service/Distribution/Professional Services/Other) × country (CL/Other), aggregate monthly revenue across all opt-in companies, calculate: average, median, 25th/50th/75th/90th percentiles, company count

**And** only include sectors with ≥10 opt-in companies (k-anonymity k=10), store in sector_averages table: {industry, country, period_type, period_date, avg_revenue, median_revenue, p25, p50, p75, p90, company_count}

**And** no individual company data exposed: simple aggregates only (sum, average, percentiles), no noise injection needed (aggregation = anonymization), complies with Chilean Data Protection Law 19.628

**And** calculation completes in <10 seconds nightly (NFR1.7), results cached in Redis (24h TTL)

**Prerequisites:** Story 3.1, 4.7 (companies + aggregation)

**Technical Notes:** Celery periodic task: @periodic_task(cron='0 2 * * *'), query: SELECT industry, country, AVG(revenue) FROM companies JOIN aggregates_monthly WHERE opt_in_benchmarking=true GROUP BY industry, country HAVING COUNT(*)>=10, sector_averages table, k-anonymity validation: skip sectors with <10 companies, log skipped sectors for monitoring

---

### Story 6.2: Opt-In Benchmarking During Onboarding

**As a** new user,
**I want** to opt-in to benchmarking during onboarding,
**So that** I can unlock competitive insights from day one.

**Acceptance Criteria:**

**Given** I'm completing company creation, **When** I reach onboarding step 3, **Then** I see opt-in prompt: headline: "Unlock Your Competitive Insights", explanation: "Contribute your anonymized data to sector benchmarks and see how you rank", toggle: "Contribute my anonymized data and unlock full comparisons", benefits listed: "See your percentile ranking (e.g., 68th percentile)", "Compare against sector averages", "Identify performance gaps", privacy guarantee: "Your data is aggregated with 10+ companies - impossible to reverse engineer"

**And** default state: opt-in recommended (toggle ON by default), I can opt-out by toggling OFF

**And** if I opt-in: opt_in_benchmarking=true stored in companies table, full benchmarking features enabled immediately (simulated data until sector has 10+ companies)

**And** if I opt-out: opt_in_benchmarking=false, limited benchmarking: see basic sector averages only, no percentile rankings or performance index comparisons, greyed-out comparison indicators with "Opt-in to unlock ⭐" tooltip

**Prerequisites:** Story 3.1, 2.1 (company creation + auth)

**Technical Notes:** Onboarding flow: multi-step wizard, opt-in step shows value proposition, opt_in_benchmarking boolean column in companies table (default: true), /api/v1/companies POST includes opt_in_benchmarking, frontend: BenchmarkingOptIn.tsx component, toggle with clear labeling, privacy explanation modal: "How we protect your data"

---

### Story 6.3: Percentile Ranking Calculation & Display

**As an** opt-in user,
**I want** to see my percentile ranking in my sector,
**So that** I know exactly where I stand competitively.

**Acceptance Criteria:**

**Given** I'm opt-in user viewing dashboard, **When** percentile ranking calculates, **Then** formula: percentile = (number of companies with lower revenue / total companies in sector) × 100, displayed as: "You rank in the 68th percentile", meaning: "Better than 68% of similar businesses"

**And** percentile shown on: Percentile Hero Card (large, animated number), color-coded tier background: Green (75-100th), Blue (50-75th), Purple (25-50th), Grey (0-25th), trend arrow: ↑ +5 percentile vs last month (or ↓ -3)

**And** percentile updates nightly after sector averages recalculated, historical percentiles stored for trending: percentile_history table {company_id, period_date, percentile, tier}

**And** if sector has <10 companies, show: "Sector benchmarking available when 10+ companies join your sector", use simulated data for demo/preview

**Prerequisites:** Story 6.1, 6.2 (sector averages + opt-in)

**Technical Notes:** Calculate: SELECT COUNT(*) FROM sector_averages WHERE revenue < my_revenue / COUNT(*) total * 100, /api/v1/analytics/percentile GET {company_id, period}, frontend: PercentileHeroCard.tsx with gradient background, animated number reveal (count-up animation), tier badge, WhatsApp share button pre-filled: "¡Estoy en el percentil 68! 🎉"

---

### Story 6.4: Benchmarking Cold Start with Demo Data

**As a** user in early-stage sector,
**I want** to see benchmarking features with demo data,
**So that** I understand the value before my sector reaches critical mass.

**Acceptance Criteria:**

**Given** my sector has <10 opt-in companies, **When** I view benchmarking features, **Then** system uses hardcoded demo dataset: 12+ months synthetic sector data, realistic revenue distributions, Chilean business patterns (seasonal variation, holiday spikes)

**And** demo data clearly marked: "Using demo data - your sector has X companies (need 10)", badge: "Demo Preview 👁️", sector reaches 10 companies → seamlessly switch to real data (no UI change, just data source swap)

**And** opt-in users see demo benchmarking immediately (no "coming soon" messages), opt-out users see: "Opt-in to unlock sector comparisons" (no demo data shown)

**And** demo data NOT in production database (in-memory or config file), live calculations run continuously (hidden until threshold met)

**Prerequisites:** Story 6.1, 6.2, 6.3 (sector calculation + opt-in + percentile)

**Technical Notes:** Demo data: hardcoded in backend config (demo_sectors.json), 5 sectors × 12 months × realistic distributions, backend checks: if sector company_count < 10, use demo data, else use real sector_averages, frontend: DemoBadge.tsx component, seamless transition: React Query refetch when threshold met, no "coming soon" messaging

---

### Story 6.5: Sector Comparison Details & Insights

**As an** opt-in user,
**I want** detailed sector comparison analytics,
**So that** I can understand performance gaps and improvement opportunities.

**Acceptance Criteria:**

**Given** I'm opt-in user viewing benchmarking section, **When** I see sector comparison, **Then** detailed breakdown shows: my average: $1.234.567, sector average: $987.654, difference: +$246.913 (+25%), my percentile: 68th, sector median: $950.000 (50th percentile)

**And** percentile distribution chart: bell curve showing my position, peer performance bands: Bottom 25% (<$800K), Middle 50% ($800K-$1.2M), Top 25% (>$1.2M), my position marked on curve

**And** insights generated: "You're outperforming 68% of peers", "To reach top 25% (75th percentile): increase revenue by $150K/month", "Your growth rate (+12%) exceeds sector average (+8%)"

**And** comparison metrics: revenue (primary), growth rate, transaction count, average transaction value (if sector data available)

**And** comparison scope: same industry + country (e.g., "Chilean Retail"), granularity: monthly, yearly

**Prerequisites:** Story 6.3, 6.4 (percentile + demo data)

**Technical Notes:** /api/v1/analytics/benchmarks GET {company_id, period}, response: {your_revenue, sector_avg, sector_median, percentile, peer_bands, insights[]}, frontend: SectorComparisonCard.tsx, PercentileDistributionChart.tsx (Recharts area chart), insight generation: rule-based (if percentile > 75 → "Top performer", if growth > sector_growth → "Outpacing sector"), Spanish insights via i18n

---

### Story 6.6: Opt-In Conversion Funnel for Opt-Out Users

**As a** product manager,
**I want** to convert opt-out users to opt-in,
**So that** we grow the benchmarking network effect.

**Acceptance Criteria:**

**Given** I'm opt-out user viewing dashboard, **When** I see benchmarking features, **Then** greyed-out comparison indicators shown with tooltip: "Opt-in to unlock ⭐", "View demo companies" link (shows demo benchmarking experience), modal appears on sector statistics view: "Want to see how YOU compare? Opt-in →"

**And** opt-in prompt includes: value proposition refresh, social proof: "120 businesses contributing to Retail sector benchmarks", privacy reassurance: "Your data aggregated with 10+ companies", one-click opt-in button

**And** after opt-in: immediate access to full benchmarking, percentile calculated next day, email: "You're now part of the benchmarking network!"

**And** re-engagement campaigns: Week 2 email: "See how other [Sector] businesses perform", Week 4 email: "You're missing personalized insights", in-app notifications: "80% of [Sector] users opted in"

**Prerequisites:** Story 6.2, 6.4 (opt-in flow + demo data)

**Technical Notes:** Frontend: GreyedOutIndicator.tsx with hover tooltip, OptInModal.tsx with social proof counters, /api/v1/companies/{id}/opt-in PUT endpoint, email campaigns: SendGrid templates, scheduled sends, conversion tracking: opt_in_conversion_events table {user_id, trigger, converted_at}, target: 70% opt-in rate within 90 days

---

### Story 6.7: Multi-Level Benchmarking (Company & Location)

**As a** multi-location user,
**I want** to benchmark both company-wide and location-specific performance,
**So that** I can compare my overall business and individual locations to peers.

**Acceptance Criteria:**

**Given** I have multiple locations, **When** I view benchmarking, **Then** two comparison levels available: Company-to-company: aggregates all my locations, compares to other companies' aggregates, Location-to-location: compares individual locations to peer locations of similar companies

**And** I can compare my own locations against each other: Location A vs Location B performance gap, percentile ranking within my own company, identifies best/worst performers

**And** multi-company owners can compare between their own companies: if I own Company X and Company Y, side-by-side comparison dashboard, separate percentile rankings per company

**And** benchmarking scope selector: "All Locations (Company)", "This Location Only", "My Locations Comparison", "My Companies Comparison"

**Prerequisites:** Story 3.3, 5.3, 6.3 (locations + multi-location dashboard + percentile)

**Technical Notes:** /api/v1/analytics/benchmarks GET supports location_id parameter, company-level: SUM(location revenues), location-level: individual location vs peer locations, frontend: BenchmarkingScopeSelector.tsx dropdown, IntraCompanyComparison.tsx component, percentile calculation per scope level

---

### Story 6.8: Percentile Educational Context & Help

**As a** user unfamiliar with percentiles,
**I want** clear explanations of what percentile rankings mean,
**So that** I can interpret and act on benchmarking insights.

**Acceptance Criteria:**

**Given** I view percentile ranking, **When** I click "What does this mean?" tooltip, **Then** I see clear explanation: "Percentile ranking: If you're in the 68th percentile, you're performing better than 68% of similar businesses", "Higher percentile = better performance relative to peers"

**And** tier-specific insights shown: Top 25% (75th+ percentile): "You're outperforming peers - what's working?", Middle 50% (25th-75th): "You're on track - explore optimization opportunities", Bottom 25% (<25th): "Investigate: Seasonal factors or operational issues?"

**And** help article linked: "Understanding Your Performance Index", includes: percentile definition, how it's calculated, privacy safeguards (k-anonymity), actionable next steps based on tier

**And** first-time users see onboarding tooltip: "This is your competitive ranking - higher is better!", dismissible, doesn't show again

**Prerequisites:** Story 6.3 (percentile display)

**Technical Notes:** Frontend: PercentileHelpTooltip.tsx, tier-based insights in i18n files, /help/percentile-ranking article (markdown), first-time user: check user_preferences.seen_percentile_onboarding, onboarding tooltip: react-joyride library, Spanish educational content

---

## Epic 7: Localization, Billing & Polish

**Goal:** Platform supports Spanish/English localization, Chilean currency/date formats, Stripe billing with usage tracking, dark/light themes, and launch validation features ensuring product-market fit.

**Epic Value:** Users get PROFESSIONAL, localized experience with payment options

**FRs Covered:** FR7.1-7.10 (Localization), FR8.1-8.8 (Billing), FR10.1-10.26 (Launch Validation)

---

### Story 7.1: Multi-Language Support (Spanish/English)

**As a** user,
**I want** to switch between Spanish and English,
**So that** I can use the platform in my preferred language.

**Acceptance Criteria:**

**Given** I'm using the platform, **When** I access language toggle, **Then** I see selector in main navigation (header): "ES | EN" toggle, current language highlighted

**And** when I switch language: all UI text updates immediately (no reload), numbers/currency format to selected locale: Spanish: $1.234.567,89, English: $1,234,567.89, dates format: Spanish: 18/11/2025, English: 11/18/2025

**And** language preference persists: stored in user_preferences table, synchronized across devices, applied on next login

**And** content properly localized (not machine translated): Spanish: native Chilean Spanish terminology, English: clear business English, error messages, help text, email templates all localized

**And** default language: Chile users → Spanish, Other countries → English, browser locale detection for new users

**Prerequisites:** Story 2.1 (user accounts)

**Technical Notes:** Frontend: react-i18next library, translation files: /locales/es.json, /locales/en.json, LanguageToggle.tsx component, Intl.NumberFormat for number formatting, Intl.DateTimeFormat for dates, backend API responses in English (frontend translates), email templates: separate files per language

---

### Story 7.2: Chilean Currency & Regional Settings

**As a** Chilean user,
**I want** Chilean Peso (CLP) formatting and Santiago timezone,
**So that** all numbers and dates match my local conventions.

**Acceptance Criteria:**

**Given** my company country = Chile, **When** I view any currency value, **Then** format: $1.234.567 CLP (no decimals for CLP), thousands separator: dot (.), currency symbol: $ (before number)

**And** all dates display in Chilean format: DD/MM/YYYY (18/11/2025), time: 24-hour format (14:30), timezone: America/Santiago (UTC-3, UTC-4 during DST)

**And** fiscal year configuration: default: January-December, configurable in company settings, Chilean financial year option: January-December vs custom

**And** regional defaults applied: country=Chile → currency=CLP, timezone=America/Santiago, date format=DD/MM/YYYY, number format=1.234,56

**And** non-Chilean companies: USD/EUR currency options, appropriate timezone selection, localized formats per country

**Prerequisites:** Story 3.5, 7.1 (company settings + localization)

**Technical Notes:** Companies table: {currency, timezone, date_format, number_format}, Intl.NumberFormat('es-CL', {style: 'currency', currency: 'CLP'}), date-fns for timezone conversions, formatInTimeZone('America/Santiago'), frontend: RegionalSettings.tsx in company config, currency dropdown with symbols: CLP ($), USD ($), EUR (€)

---

### Story 7.3: Dark/Light Theme Toggle

**As a** user,
**I want** to switch between dark and light modes,
**So that** I can use the platform comfortably in different lighting conditions.

**Acceptance Criteria:**

**Given** I'm using the platform, **When** I access theme toggle, **Then** I see sun/moon icon in header (always visible)

**And** when I click toggle: theme switches instantly (no page reload), all UI components update: background, text, borders, charts, persistence: stored in localStorage, synced to user_preferences

**And** dark mode (default per UX design): background: #0a0a0a, surface: #111111, text: #ffffff, charts maintain readability

**And** light mode: background: #ffffff, surface: #f9fafb, text: #111827, charts invert to light theme colors

**And** system preference detection: default to OS dark/light mode setting, user override persists

**Prerequisites:** Story 2.1 (user accounts)

**Technical Notes:** Frontend: Tailwind CSS dark mode (class strategy), ThemeToggle.tsx component, Zustand theme state, localStorage persistence, CSS variables for theme colors, Recharts theme prop for chart colors, system detection: window.matchMedia('(prefers-color-scheme: dark)')

---

### Story 7.4: Stripe Billing Integration

**As a** company owner,
**I want** to subscribe to paid plans via Stripe,
**So that** I can unlock premium features and support the platform.

**Acceptance Criteria:**

**Given** I'm on Free plan (300 transactions/month), **When** I navigate to Billing page, **Then** I see plan comparison: Free: 1 user, 300 trans/month, basic dashboards, Starter ($39/mo): 3 users, 1K trans, all dashboards, Professional ($79/mo): 10 users, unlimited trans, benchmarking, Business ($149/mo): unlimited users, API access, white-label

**And** I can click "Upgrade to Starter", redirects to Stripe Checkout, I enter payment details (Chilean credit cards + Mercado Pago supported), upon successful payment: plan upgraded immediately, email confirmation sent, billing dashboard shows: current plan, next billing date, payment method

**And** I can upgrade/downgrade plans: no data loss on downgrade, prorated billing for mid-cycle changes, grace period if payment fails (3 retry attempts)

**And** annual plans: 20% discount automatically applied, billed yearly instead of monthly

**Prerequisites:** Story 3.1, 2.6 (company + RBAC Owner only)

**Technical Notes:** Stripe API integration, subscriptions table {company_id, stripe_subscription_id, plan, status, current_period_end}, /api/v1/billing/checkout POST creates Stripe session, webhook handler /api/v1/billing/webhook for subscription events, frontend: BillingPage.tsx, PlanComparison.tsx, Stripe Checkout (hosted), Chilean payment methods: enable cards + Mercado Pago in Stripe dashboard

---

### Story 7.5: Usage Tracking & Limit Enforcement

**As a** system,
**I want** to track monthly transaction uploads per company,
**So that** I can enforce plan limits and prompt upgrades.

**Acceptance Criteria:**

**Given** I'm on Free plan (300 trans/month limit), **When** I upload transactions, **Then** system counts transactions uploaded this billing cycle, displays usage bar: "245 / 300 transactions used (82%)", resets on billing cycle start date (monthly)

**And** when I reach 80% of limit (240 transactions), I see warning banner: "You've used 240/300 transactions. Upgrade to continue uploading.", email sent: "Approaching transaction limit"

**And** when I reach 100% of limit, upload blocked with error: "Transaction limit reached. [Upgrade Plan →]", existing data remains accessible (read-only), can still view dashboards (no feature lockout except upload)

**And** upon upgrade: limit increases immediately, can upload additional transactions, usage counter continues from current count

**And** usage resets monthly: on subscription renewal date, counter resets to 0, new monthly allowance

**Prerequisites:** Story 4.5, 7.4 (CSV upload + billing)

**Technical Notes:** usage_tracking table {company_id, billing_cycle_start, transactions_count}, increment on each successful upload, /api/v1/billing/usage GET, frontend: UsageBar.tsx component in upload page, plan limits in config, enforcement: middleware checks usage before upload, email alerts: SendGrid templates at 80%/100%, usage reset: Celery periodic task on subscription renewal

---

### Story 7.6: Launch Validation Metrics Dashboard

**As a** product manager,
**I want** to track launch validation metrics,
**So that** I can monitor product-market fit and trigger strategy pivots if needed.

**Acceptance Criteria:**

**Given** I'm admin user, **When** I access /admin/metrics, **Then** I see launch validation dashboard tracking FR10 metrics: acquisition: CAC by channel (content/partnerships/paid), target: <$300, kill criteria: >$500 for 3 months, engagement: weekly login rate by cohort, target: >50% by Month 3, feature usage: dashboard views per user, target: >3 views by 80% of users

**And** aha moment optimization: time-to-first-insight tracking, goal: <15 minutes signup → actionable dashboard, conversion funnel: signup → verify email → create company → upload CSV → view dashboard

**And** competitive monitoring: manual entry of competitor launches, alert triggers if major competitor ships analytics, partnership tracking: outreach status to Defontana/Buk/Nubox, goal: integration/reseller within 6 months

**And** hyper-growth contingency: if 150+ customers by Month 6 (3x target), trigger alert: "Hyper-growth threshold reached - initiate scaling plan"

**And** metrics exported: CSV download for analysis, weekly email summary to stakeholders

**Prerequisites:** Story 2.1, 4.5, 5.1 (user tracking data)

**Technical Notes:** Admin-only dashboard: /admin/metrics (RBAC: superuser), analytics_events table {event_type, user_id, company_id, timestamp, metadata}, track events: user_registered, company_created, csv_uploaded, dashboard_viewed, CAC calculation: marketing_spend / new_users, frontend: AdminMetrics.tsx dashboard, charts: Recharts, export: CSV generation, email: SendGrid scheduled reports

---

## FR Coverage Matrix

| FR | Description | Epic | Story |
|----|-------------|------|-------|
| **Epic 1: Foundation** |
| Infrastructure | Project initialization, monorepo setup | Epic 1 | 1.1 |
| Infrastructure | PostgreSQL with RLS for multi-tenant isolation | Epic 1 | 1.2 |
| Infrastructure | Core API structure, health endpoints | Epic 1 | 1.3 |
| Infrastructure | Redis for caching & Celery background jobs | Epic 1 | 1.4 |
| Infrastructure | CI/CD pipeline, deployment to Railway/Render | Epic 1 | 1.5 |
| Infrastructure | Environment configuration, secrets management | Epic 1 | 1.6 |
| Infrastructure | Database seeding, migration strategy | Epic 1 | 1.7 |
| Infrastructure | Multi-tenant security audit suite | Epic 1 | 1.8 |
| Infrastructure | Observability, structured logging | Epic 1 | 1.9 |
| **Epic 2: Authentication** |
| FR1.1 | Email/password OR Google OAuth authentication | Epic 2 | 2.1, 2.5 |
| FR1.2 | User profile with email verification | Epic 2 | 2.2 |
| FR1.3 | 30-day session via refresh tokens | Epic 2 | 2.3 |
| FR1.4 | Multiple users per company with roles | Epic 2 | 2.6, 2.7 |
| FR1.5-1.9 | 4 roles with permissions (Owner/Manager/Analyst/Viewer) | Epic 2 | 2.6 |
| FR1.6-1.9 | Role-based access control | Epic 2 | 2.6 |
| Auth UX | Password reset flow | Epic 2 | 2.4 |
| Auth UX | Frontend auth UI components | Epic 2 | 2.8 |
| **Epic 3: Company Management** |
| FR2.1 | Multiple companies per user | Epic 3 | 3.2 |
| FR2.2-2.5 | Company creation with RUT/identifier validation | Epic 3 | 3.1 |
| FR2.6 | Company switcher | Epic 3 | 3.2 |
| FR2.7 | Isolated data (RLS) | Epic 1, 3 | 1.2, 3.1 |
| FR2.8 | Configurable company settings | Epic 3 | 3.5 |
| FR2.9-2.12 | Playground demo with synthetic data | Epic 3 | 3.4 |
| FR2.13-2.18 | Multi-location management | Epic 3 | 3.3, 3.6 |
| FR2.20-2.28 | Data retention & processing model | Epic 3 | 3.7 |
| **Epic 4: Data Pipeline** |
| FR3.1-3.3 | CSV upload (drag-drop, Replace/Append, column mapping) | Epic 4 | 4.1, 4.10 |
| FR3.4-3.7 | Column mapping (required, optional, inferable) | Epic 4 | 4.2 |
| FR3.8-3.13 | Validation & mapping templates | Epic 4 | 4.4, 4.6 |
| FR3.14-3.17 | Multi-temporal aggregation (6 dimensions) | Epic 4 | 4.7 |
| FR3.18-3.21 | Data storage & lineage | Epic 4 | 4.8 |
| FR3.19-3.30 | Chilean POS format intelligence | Epic 4 | 4.3 |
| CSV Processing | Background processing with Celery | Epic 4 | 4.5 |
| Data Quality | Data quality metrics & reporting | Epic 4 | 4.9 |
| **Epic 5: Dashboard Analytics** |
| FR4.1-4.4 | Annual dashboard (12 monthly cards) | Epic 5 | 5.1 |
| FR4.5-4.12 | Monthly dashboard & navigation | Epic 5 | 5.2 |
| FR4.13-4.26 | Multi-location dashboard | Epic 5 | 5.3 |
| FR4.27-4.31 | Hybrid time granularity navigation | Epic 5 | 5.4 |
| FR4.32-4.42 | Opinionated analytics philosophy | Epic 5 | 5.5 |
| Dashboard UX | Interactive charts with Chilean formatting | Epic 5 | 5.7 |
| Dashboard UX | Dashboard export & sharing | Epic 5 | 5.8 |
| Dashboard UX | Real-time updates & notifications | Epic 5 | 5.9 |
| **Epic 6: Benchmarking** |
| FR5.1-5.3 | Performance score calculation | Epic 5 | 5.6 |
| FR5.4-5.6 | Visual ranking system | Epic 6 | 6.3 |
| FR6.1-6.8 | Sector comparison, privacy (k-anonymity) | Epic 6 | 6.1, 6.5 |
| FR6.9-6.12 | Multi-level benchmarking | Epic 6 | 6.7 |
| FR6.13-6.19 | Opt-in incentive model | Epic 6 | 6.2, 6.6 |
| FR6.20-6.25 | Benchmarking cold start with demo data | Epic 6 | 6.4 |
| FR6.26-6.29 | Percentile educational context | Epic 6 | 6.8 |
| FR6.30-6.48 | Opt-in conversion, sector consolidation | Epic 6 | 6.6 |
| **Epic 7: Localization & Billing** |
| FR7.1-7.4 | Multi-language (Spanish/English), localization | Epic 7 | 7.1 |
| FR7.5-7.7 | Chilean currency (CLP), dates, timezone | Epic 7 | 7.2 |
| FR7.8-7.10 | Dark/light theme support | Epic 7 | 7.3 |
| FR8.1-8.4 | Stripe billing, Chilean payment methods | Epic 7 | 7.4 |
| FR8.5-8.8 | Usage tracking, limit enforcement | Epic 7 | 7.5 |
| FR10.1-10.26 | Launch validation metrics dashboard | Epic 7 | 7.6 |

---

## Epic Breakdown Summary

### Complete Epic & Story Breakdown

**Epic 1: Foundation & Infrastructure Setup** (9 stories)
- Establishes FastAPI + React + PostgreSQL + Redis technical foundation
- CI/CD deployment to Railway + Render
- Multi-tenant security with PostgreSQL RLS
- Observability and monitoring

**Epic 2: Authentication & User Management** (8 stories)
- Email/password + Google OAuth authentication
- Email verification and password reset
- JWT token management with refresh
- Role-based access control (Owner/Manager/Analyst/Viewer)
- User invitation system
- Polished auth UI

**Epic 3: Company & Multi-Location Management** (7 stories)
- Company creation with Chilean RUT validation
- Company switcher for multi-company users
- Location management (add/edit/delete)
- Playground demo with synthetic data
- Company settings and configuration
- Multi-location dashboard views
- Data retention and privacy compliance

**Epic 4: Data Upload & Processing Pipeline** (10 stories)
- CSV upload UI with drag-and-drop
- Smart column mapping with auto-detection
- Chilean POS format intelligence
- Comprehensive validation with error reporting
- Background processing with Celery + gabeda_core
- Mapping template management
- Multi-temporal aggregation (hourly/daily/weekly/monthly/quarterly/yearly)
- Upload history and data lineage tracking
- Data quality metrics and reporting
- Replace vs Append upload modes

**Epic 5: Dashboard Analytics & Visualizations** (9 stories)
- Annual dashboard with 12 monthly cards
- Monthly dashboard with daily breakdown
- Multi-location dashboard and comparison
- Hybrid time granularity navigation
- Opinionated analytics with contextual help
- Performance index calculation
- Interactive charts with Chilean formatting
- Dashboard export and sharing (PDF/Excel/WhatsApp)
- Real-time updates and notifications

**Epic 6: Performance Index & Cross-Tenant Benchmarking** (8 stories)
- Nightly sector average calculation (k-anonymity protected)
- Opt-in benchmarking during onboarding
- Percentile ranking calculation and display
- Benchmarking cold start with demo data
- Sector comparison details and insights
- Opt-in conversion funnel for network growth
- Multi-level benchmarking (company/location)
- Percentile educational context and help

**Epic 7: Localization, Billing & Polish** (6 stories)
- Multi-language support (Spanish/English)
- Chilean currency and regional settings
- Dark/light theme toggle
- Stripe billing integration
- Usage tracking and limit enforcement
- Launch validation metrics dashboard

---

**Total Stories: 57 across 7 epics**

**All 90 Functional Requirements covered**
**All Non-Functional Requirements addressed**
**Zero architectural gaps for MVP**

---

_For implementation: Use the `create-story` workflow to generate individual story implementation plans from this epic breakdown._

_This document serves as the complete blueprint for Phase 4 implementation._
