# Epic Technical Specification: User Authentication and Authorization

Date: 2025-11-14
Author: Gabe
Epic ID: 2
Status: Draft

---

## Overview

Epic 2 delivers secure authentication and authorization infrastructure for MasMeCrece, enabling users to register, log in via email/password or Google OAuth, manage team members with role-based permissions, and handle password resets and email verification. This epic establishes the security foundation required for a multi-tenant B2B SaaS platform.

**Context from PRD:**
The platform requires JWT-based authentication with 24-hour access tokens and 30-day refresh tokens. Users must be able to register with email/password or Google OAuth, verify their email addresses, reset passwords securely, and invite team members with role-based permissions (Owner, Manager, Analyst, Viewer).

**Goals:**
1. Enable secure user registration and authentication
2. Implement Google OAuth 2.0 as an optional login method
3. Support email verification and password reset flows
4. Establish role-based access control (RBAC) for team collaboration
5. Provide user invitation system for team member onboarding
6. Create intuitive frontend authentication UI components

**Alignment with Architecture:**
Epic 2 implements the authentication layer defined in the architecture document using fastapi-users library for backend (FR1.1-1.9 from PRD). The frontend uses React 19 with Tailwind CSS, replacing Chakra UI from the cookiecutter template to avoid framework conflicts.

## Objectives and Scope

### In Scope

**Authentication Functionality:**
- Email/password registration with bcrypt hashing (cost factor 12)
- Email/password login with JWT token generation
- Google OAuth 2.0 integration
- Email verification flow with time-limited tokens (24 hours)
- Password reset flow with time-limited tokens (1 hour)
- JWT token management (access + refresh tokens)
- Token refresh mechanism with rotation

**Authorization & Team Management:**
- Role-based access control (Owner, Manager, Analyst, Viewer)
- Permission enforcement at API level using FastAPI dependencies
- User invitation system with email notifications
- Invitation status tracking (pending, accepted, expired)

**Frontend Components:**
- Login page with email/password and Google OAuth
- Registration page with validation
- Email verification confirmation page
- Password reset request and confirmation pages
- User invitation interface for owners
- Authentication state management

**Security Requirements:**
- JWT tokens with tenant_id claims for multi-tenancy
- Password validation (minimum 8 characters)
- Rate limiting on login attempts (5 per 15 minutes)
- Secure token storage (httpOnly cookies for refresh tokens)
- Protection against SQL injection, XSS, CSRF

### Out of Scope

**Deferred to Future Phases:**
- Multi-factor authentication (MFA)
- Social login beyond Google (Facebook, Microsoft)
- Single Sign-On (SSO) for enterprises
- Advanced password policies (complexity requirements, expiration)
- Audit logging of authentication events (covered in Epic 1 Story 1.9)
- Account lockout after failed attempts (basic rate limiting only)

**Explicitly Not Included:**
- Custom authentication providers
- LDAP/Active Directory integration
- Biometric authentication
- Device trust/fingerprinting

## System Architecture Alignment

**Components from Architecture:**

**Backend Services:**
- `api/v1/endpoints/auth.py` - fastapi-users authentication routes
- `core/security.py` - JWT token generation, password hashing
- `models/user.py` - User model with fastapi-users base
- `schemas/user.py` - Pydantic schemas for request/response
- `api/deps.py` - Authentication dependencies (get_current_user, get_current_active_user)

**Frontend Components:**
- `pages/Login.tsx` - Login page with email/password + Google OAuth
- `pages/Register.tsx` - Registration page
- `pages/ForgotPassword.tsx` - Password reset request
- `pages/ResetPassword.tsx` - Password reset confirmation
- `hooks/useAuth.ts` - Authentication state management hook
- `api/auth.ts` - Authentication API client functions

**Database Tables:**
- `users` (managed by fastapi-users): id (UUID), email, hashed_password, is_active, is_superuser, is_verified, created_at, updated_at
- `user_invitations`: id, email, token, company_id, role, invited_by, status, expires_at, created_at

**External Services:**
- Google OAuth 2.0 API for OAuth authentication
- SMTP service for email verification and password reset emails

**Integration Points:**
- JWT tokens include `tenant_id` claim for multi-tenancy (Epic 1 RLS)
- Authentication middleware sets PostgreSQL RLS context
- User roles link to company ownership (Epic 3)
- RBAC permissions protect company/location management endpoints

**Architectural Constraints:**
- Must use PostgreSQL RLS for tenant isolation
- JWT secret must be 64+ character random string stored in environment variables
- Refresh tokens stored in httpOnly cookies to prevent XSS
- All authentication endpoints must use HTTPS in production
- Rate limiting implemented via slowapi middleware

## Detailed Design

### Services and Modules

**Authentication Service (`services/auth_service.py`)**
- **Responsibilities:**
  - User registration with email verification
  - Login credential validation
  - JWT token generation and validation
  - Password reset token generation
  - Email verification token generation
- **Inputs:** User credentials, OAuth tokens, verification tokens
- **Outputs:** JWT access/refresh tokens, user objects, success/error responses
- **Owner:** Backend team

**User Management Service (`services/user_service.py`)**
- **Responsibilities:**
  - User CRUD operations
  - User invitation creation and management
  - Role assignment and validation
  - User profile updates
- **Inputs:** User data, invitation data, role assignments
- **Outputs:** User records, invitation records, validation results
- **Owner:** Backend team

**OAuth Service (`services/oauth_service.py`)**
- **Responsibilities:**
  - Google OAuth authorization URL generation
  - OAuth callback handling
  - User info retrieval from Google
  - Account linking (OAuth to existing email)
- **Inputs:** OAuth authorization codes, Google user info
- **Outputs:** User objects, JWT tokens
- **Owner:** Backend team

**Email Service (`services/email_service.py`)**
- **Responsibilities:**
  - Email verification email sending
  - Password reset email sending
  - User invitation email sending
  - Email template rendering
- **Inputs:** User email, verification tokens, invitation links
- **Outputs:** Email delivery status
- **Owner:** Backend team (integrates with SMTP provider)

**Authentication Frontend Module (`frontend/src/features/auth/`)**
- **Responsibilities:**
  - Login/register form handling
  - OAuth flow initiation
  - Token storage and refresh
  - Protected route management
  - Auth state management
- **Inputs:** User input, OAuth callbacks, API responses
- **Outputs:** UI components, auth state updates, navigation
- **Owner:** Frontend team

### Data Models and Contracts

**User Model (`models/user.py`)**
```python
from fastapi_users.db import SQLAlchemyBaseUserTableUUID
from sqlalchemy import Column, String, DateTime, Enum
import enum

class UserRole(enum.Enum):
    OWNER = "owner"
    MANAGER = "manager"
    ANALYST = "analyst"
    VIEWER = "viewer"

class User(SQLAlchemyBaseUserTableUUID):
    """User model with fastapi-users base"""
    # Inherited from fastapi-users:
    # id: UUID (PK)
    # email: String(320) UNIQUE NOT NULL
    # hashed_password: String(1024) NOT NULL
    # is_active: Boolean DEFAULT TRUE
    # is_superuser: Boolean DEFAULT FALSE
    # is_verified: Boolean DEFAULT FALSE

    # Custom fields:
    tenant_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.VIEWER, nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
```

**User Invitation Model (`models/user_invitation.py`)**
```python
from sqlalchemy import Column, Integer, String, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
import enum
import uuid

class InvitationStatus(enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

class UserInvitation(Base):
    __tablename__ = "user_invitations"

    id = Column(Integer, primary_key=True)
    email = Column(String(320), nullable=False)
    token = Column(String(255), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    invited_by = Column(UUID, ForeignKey("users.id"), nullable=False)
    status = Column(Enum(InvitationStatus), default=InvitationStatus.PENDING)
    expires_at = Column(DateTime, nullable=False)  # 7 days from creation
    created_at = Column(DateTime, default=func.now())

    # Relationships
    company = relationship("Company", back_populates="invitations")
    inviter = relationship("User", foreign_keys=[invited_by])
```

**JWT Token Payload Structure**
```json
{
  "sub": "uuid-of-user",
  "tenant_id": 123,
  "role": "owner",
  "email": "user@example.com",
  "exp": 1731441000,
  "iat": 1731354600,
  "type": "access"
}
```

**Pydantic Schemas**

User Schemas (`schemas/user.py`):
```python
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
from datetime import datetime

class UserRead(BaseModel):
    id: UUID
    email: EmailStr
    role: str
    is_active: bool
    is_verified: bool
    first_name: str | None
    last_name: str | None
    created_at: datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    first_name: str | None = None
    last_name: str | None = None

class UserUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None

class UserInvitationCreate(BaseModel):
    email: EmailStr
    role: str = Field(pattern="^(manager|analyst|viewer)$")

class UserInvitationRead(BaseModel):
    id: int
    email: EmailStr
    role: str
    status: str
    expires_at: datetime
    created_at: datetime
```

### APIs and Interfaces

**Authentication Endpoints**

```
POST /api/v1/auth/register
Body: {
  "email": "user@example.com",
  "password": "SecurePass123!"
}
Response: {
  "status": "success",
  "data": {
    "id": "uuid",
    "email": "user@example.com",
    "is_verified": false
  },
  "message": "Registration successful. Please check your email to verify your account."
}
Error Codes: 400 (validation error), 409 (email exists)
```

```
POST /api/v1/auth/login
Body: {
  "username": "user@example.com",  # fastapi-users uses 'username' field
  "password": "SecurePass123!"
}
Response: {
  "status": "success",
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "token_type": "bearer",
    "expires_in": 86400
  }
}
Error Codes: 400 (invalid credentials), 401 (unverified email), 429 (rate limit)
```

```
GET /api/v1/auth/google/authorize
Response: {
  "status": "success",
  "data": {
    "authorization_url": "https://accounts.google.com/o/oauth2/v2/auth?..."
  }
}
```

```
GET /api/v1/auth/google/callback?code={auth_code}
Response: {
  "status": "success",
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "token_type": "bearer",
    "user": {
      "id": "uuid",
      "email": "user@example.com"
    }
  }
}
Error Codes: 400 (invalid code), 500 (OAuth error)
```

```
POST /api/v1/auth/verify-email
Body: {
  "token": "verification-token-from-email"
}
Response: {
  "status": "success",
  "message": "Email verified successfully. You can now log in."
}
Error Codes: 400 (invalid token), 410 (expired token)
```

```
POST /api/v1/auth/reset-password
Body: {
  "email": "user@example.com"
}
Response: {
  "status": "success",
  "message": "Password reset email sent. Check your inbox."
}
```

```
POST /api/v1/auth/confirm-reset
Body: {
  "token": "reset-token-from-email",
  "new_password": "NewSecurePass123!"
}
Response: {
  "status": "success",
  "message": "Password reset successful. You can now log in."
}
Error Codes: 400 (invalid token), 410 (expired token)
```

```
POST /api/v1/auth/refresh
Headers: {
  "Cookie": "refresh_token=..."
}
Response: {
  "status": "success",
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "token_type": "bearer",
    "expires_in": 86400
  }
}
Error Codes: 401 (invalid refresh token)
```

**User Management Endpoints**

```
GET /api/v1/users/me
Headers: Authorization: Bearer {access_token}
Response: {
  "status": "success",
  "data": {
    "id": "uuid",
    "email": "user@example.com",
    "role": "owner",
    "first_name": "John",
    "last_name": "Doe"
  }
}
```

```
POST /api/v1/users/invite
Headers: Authorization: Bearer {access_token}
Body: {
  "email": "newuser@example.com",
  "role": "manager"
}
Response: {
  "status": "success",
  "data": {
    "id": 123,
    "email": "newuser@example.com",
    "status": "pending",
    "expires_at": "2025-11-21T10:30:00Z"
  }
}
Permissions: Owner only
Error Codes: 403 (not owner), 409 (user already exists)
```

```
GET /api/v1/users/invitations
Headers: Authorization: Bearer {access_token}
Response: {
  "status": "success",
  "data": [
    {
      "id": 123,
      "email": "newuser@example.com",
      "role": "manager",
      "status": "pending",
      "expires_at": "2025-11-21T10:30:00Z"
    }
  ]
}
Permissions: Owner only
```

```
DELETE /api/v1/users/invitations/{id}
Headers: Authorization: Bearer {access_token}
Response: {
  "status": "success",
  "message": "Invitation cancelled."
}
Permissions: Owner only
```

```
PUT /api/v1/users/{id}/role
Headers: Authorization: Bearer {access_token}
Body: {
  "role": "analyst"
}
Response: {
  "status": "success",
  "data": {
    "id": "uuid",
    "email": "user@example.com",
    "role": "analyst"
  }
}
Permissions: Owner only
Error Codes: 403 (not owner), 400 (invalid role), 404 (user not found)
```

### Workflows and Sequencing

**Registration Flow**
```
1. User → POST /api/v1/auth/register
2. Backend → Validate email format and password strength
3. Backend → Hash password with bcrypt (cost factor 12)
4. Backend → Create user record (is_verified=false, is_active=true)
5. Backend → Generate verification token (JWT, 24h expiration)
6. Backend → Send verification email via email service
7. Backend → Return success response
8. User → Check email inbox
9. User → Click verification link
10. Frontend → GET /api/v1/auth/verify-email?token={token}
11. Backend → Validate token, mark user as verified
12. Frontend → Redirect to login with success message
```

**Login Flow**
```
1. User → Enter email + password
2. Frontend → POST /api/v1/auth/login
3. Backend → Query user by email
4. Backend → Verify password with bcrypt
5. Backend → Check is_verified flag
6. Backend → Generate JWT access token (24h) + refresh token (30d)
7. Backend → Set refresh token in httpOnly cookie
8. Backend → Return access token in response
9. Frontend → Store access token in memory
10. Frontend → Fetch user profile → GET /api/v1/users/me
11. Frontend → Set tenant_id in PostgreSQL RLS context
12. Frontend → Redirect to dashboard
```

**Google OAuth Flow**
```
1. User → Click "Sign in with Google"
2. Frontend → GET /api/v1/auth/google/authorize
3. Backend → Generate OAuth URL with state parameter
4. Frontend → Redirect to Google authorization URL
5. Google → User authorizes app
6. Google → Redirect to callback URL with code
7. Frontend → GET /api/v1/auth/google/callback?code={code}
8. Backend → Exchange code for Google access token
9. Backend → Fetch user info from Google API
10. Backend → Check if email exists in database
    - If exists: Link OAuth account, generate JWT
    - If not: Create user (is_verified=true), generate JWT
11. Backend → Return JWT tokens
12. Frontend → Store tokens, redirect to dashboard
```

**Password Reset Flow**
```
1. User → Click "Forgot Password"
2. Frontend → Display email input form
3. User → Enter email → POST /api/v1/auth/reset-password
4. Backend → Check if email exists
5. Backend → Generate reset token (JWT, 1h expiration)
6. Backend → Send password reset email
7. Backend → Return success (even if email not found - security)
8. User → Check email, click reset link
9. Frontend → Display new password form
10. User → Enter new password → POST /api/v1/auth/confirm-reset
11. Backend → Validate token, hash new password
12. Backend → Update user password, invalidate old sessions
13. Backend → Send password changed confirmation email
14. Frontend → Redirect to login with success message
```

**Token Refresh Flow**
```
1. Frontend → Detects access token expiring soon (<5 min remaining)
2. Frontend → POST /api/v1/auth/refresh (refresh token in cookie)
3. Backend → Validate refresh token
4. Backend → Generate new access token
5. Backend → Rotate refresh token (invalidate old, issue new)
6. Backend → Set new refresh token in cookie
7. Backend → Return new access token
8. Frontend → Update stored access token
9. Frontend → Retry failed request with new token
```

**User Invitation Flow**
```
1. Owner → Navigate to team settings
2. Owner → Enter email + select role → POST /api/v1/users/invite
3. Backend → Validate owner permission
4. Backend → Check email not already user
5. Backend → Generate invitation token
6. Backend → Create invitation record (expires in 7 days)
7. Backend → Send invitation email with signup link
8. Backend → Return invitation object
9. Invitee → Click link in email
10. Frontend → Pre-fill registration form with email
11. Invitee → Complete registration
12. Backend → Mark invitation as accepted, add to company
13. Frontend → Redirect to company dashboard
```

**Role Check Workflow**
```
1. Request → API endpoint with @require_role decorator
2. Middleware → Extract JWT from Authorization header
3. Middleware → Validate JWT signature and expiration
4. Middleware → Extract user_id and tenant_id from claims
5. Middleware → Set PostgreSQL RLS context: set_config('app.current_tenant', tenant_id)
6. Dependency → Query user by user_id
7. Dependency → Check user.role in allowed_roles
8. If authorized:
   - Continue to endpoint handler
9. If unauthorized:
   - Return 403 Forbidden with error message
```

## Non-Functional Requirements

### Performance Requirements

**Authentication Response Times:**
- Login endpoint: <500ms p95 response time
- Registration endpoint: <1s p95 (includes email sending)
- Token refresh: <200ms p95
- OAuth callback processing: <2s p95 (includes Google API calls)
- User profile fetch (/users/me): <300ms p95

**Scalability Targets:**
- Support 10,000 concurrent authenticated users
- Handle 1,000 login requests per minute
- Process 100 registration requests per minute
- Database connection pooling: 20 connections per instance

**Caching Strategy:**
- User profile data cached for 5 minutes
- JWT public keys cached for 1 hour
- Rate limit counters stored in Redis with TTL

### Security Requirements

**Authentication Security (NFR2.6-2.10 from PRD):**
- Password hashing: bcrypt with cost factor 12
- JWT secret: 64+ character random string, quarterly rotation
- JWT access tokens: 24-hour expiration
- JWT refresh tokens: 30-day expiration with rotation
- Refresh tokens stored in httpOnly, secure, SameSite=Strict cookies
- All auth endpoints require HTTPS in production

**Rate Limiting (NFR2.8):**
- Login endpoint: 5 attempts per 15 minutes per IP
- Registration endpoint: 3 attempts per hour per IP
- Password reset: 3 requests per hour per email
- OAuth endpoints: 10 requests per minute per IP
- Implement using slowapi middleware with Redis backend

**Protection Against Common Attacks:**
- SQL Injection: Parameterized queries via SQLAlchemy ORM
- XSS: Pydantic validation, Content Security Policy headers
- CSRF: SameSite cookie attribute, state parameter in OAuth
- Timing attacks: Constant-time password comparison via bcrypt
- Email enumeration: Same response for existing/non-existing emails in password reset

**Session Management:**
- Invalidate all sessions on password change
- Logout endpoint revokes refresh token
- Automatic session cleanup for expired tokens
- Track refresh token usage to detect stolen tokens

**OWASP Top 10 Compliance:**
- A01 (Broken Access Control): RBAC with @require_role decorators
- A02 (Cryptographic Failures): bcrypt, HTTPS, secure cookies
- A03 (Injection): SQLAlchemy ORM, Pydantic validation
- A07 (Identification & Auth Failures): JWT, rate limiting, MFA-ready

### Reliability Requirements

**Availability:**
- Authentication service: 99.9% uptime (8.76 hours downtime/year)
- Graceful degradation: OAuth failure doesn't block email/password auth
- Email service failures don't block registration (queue for retry)

**Error Handling:**
- All endpoints return consistent error format:
  ```json
  {
    "status": "error",
    "error": {
      "code": "INVALID_CREDENTIALS",
      "message": "Email or password is incorrect.",
      "details": {}
    }
  }
  ```
- Failed email deliveries logged and retried (3 attempts with exponential backoff)
- Database connection failures trigger circuit breaker pattern

**Monitoring & Alerting (Epic 1 Story 1.9):**
- Track authentication success/failure rates
- Alert on login failure rate >10%
- Monitor token generation latency
- Track OAuth callback failures
- Alert on email delivery failures >5%

### Data Requirements

**Multi-Tenancy (NFR2.11-2.14 from PRD):**
- All user data includes tenant_id foreign key
- JWT tokens contain tenant_id claim
- PostgreSQL RLS automatically filters by tenant
- Automated tests verify tenant isolation (Epic 1 Story 1.8)

**Data Retention:**
- User accounts: Retained until explicitly deleted by owner
- User invitations: Auto-deleted 30 days after expiration
- Verification tokens: Deleted after use or 24h expiration
- Password reset tokens: Deleted after use or 1h expiration
- Failed login attempts: Logged for 90 days

**Privacy & Compliance:**
- User can delete their account (GDPR right to erasure)
- Export user data on request (GDPR right to portability)
- Email opt-out for non-essential notifications
- Chilean data protection law compliance (data processor status)

### Usability Requirements

**Frontend UX (from UX Design Spec):**
- Login form: Auto-focus email field, show password toggle
- Registration: Real-time validation feedback
- Password reset: Clear instructions, countdown timer for token expiration
- OAuth: Loading state during redirect flow
- Error messages: User-friendly, actionable Spanish translations

**Accessibility (NFR4.1-4.4 from PRD):**
- WCAG 2.1 Level AA compliance
- Keyboard navigation for all forms
- Screen reader labels for form fields
- 4.5:1 color contrast for error messages
- Focus indicators on interactive elements

**Mobile Experience:**
- Touch-friendly inputs (48x48px minimum)
- Password managers supported (autocomplete attributes)
- Biometric login for PWA (future enhancement)
- Offline detection for auth failures

### Observability Requirements

**Logging:**
- Authentication events: login success/failure, registration, logout
- Authorization events: role checks, permission denials
- Token lifecycle: generation, refresh, revocation
- OAuth events: authorization, callback, account linking
- PII exclusion: Never log passwords or tokens

**Metrics:**
- Authentication latency (p50, p95, p99)
- Login success/failure rates
- Registration conversion rate
- Token refresh rate
- OAuth success rate
- Active user sessions count

**Tracing:**
- Distributed tracing for auth flows
- Track request_id through all auth services
- Correlate frontend → backend → database operations

## Dependencies and Integrations

### Internal Dependencies

**Epic 1: Foundation & Project Infrastructure (HARD DEPENDENCY)**
- **Story 1.2:** PostgreSQL database with RLS configuration
  - User table must exist with tenant_id column
  - RLS policies must be configured for tenant isolation
  - Blocking: Cannot create users without database schema
- **Story 1.3:** Core API structure with middleware
  - FastAPI application with CORS and error handling
  - Blocking: Auth endpoints need API foundation
- **Story 1.4:** Redis integration for caching
  - Rate limiting counters storage
  - Session data caching
  - Blocking: Rate limiting cannot function without Redis

**Epic 3: Company & Multi-Location Setup (SOFT DEPENDENCY)**
- **Story 3.1:** Company creation flow
  - First user needs company association (tenant_id)
  - Workaround: Allow user creation without company initially
  - Impact: Users must create company before accessing features

**Cross-Story Dependencies Within Epic 2:**
- Story 2.1 (Registration) → Story 2.2 (Email Verification)
- Story 2.1 (Registration) → Story 2.3 (JWT Tokens)
- Story 2.3 (JWT) → Story 2.6 (RBAC) - Roles in JWT payload
- Story 2.6 (RBAC) → Story 2.7 (Invitations) - Owner role required
- Story 2.1-2.5 → Story 2.8 (Frontend UI) - UI consumes all auth endpoints

### External Dependencies

**Third-Party Services:**

1. **Google OAuth 2.0 API**
   - Purpose: OAuth authentication (Story 2.5)
   - Credentials: Client ID + Client Secret from Google Cloud Console
   - APIs: oauth2.googleapis.com, people.googleapis.com
   - Rate Limits: 10,000 requests/day (free tier)
   - Failure Impact: OAuth login unavailable, email/password unaffected
   - Mitigation: Display error message, fallback to email/password

2. **SMTP Email Service (Resend, SendGrid, or AWS SES)**
   - Purpose: Email verification, password reset, invitations
   - Configuration: SMTP credentials in environment variables
   - Rate Limits: Depends on provider (e.g., Resend: 3,000/month free)
   - Failure Impact: Users cannot verify email or reset password
   - Mitigation: Queue emails for retry (3 attempts, exponential backoff)

3. **Railway PostgreSQL**
   - Purpose: User data storage
   - Configuration: DATABASE_URL from Railway environment
   - SLA: 99.9% uptime
   - Failure Impact: Complete authentication failure
   - Mitigation: Database connection pooling, circuit breaker, retry logic

4. **Railway Redis**
   - Purpose: Rate limiting, session caching
   - Configuration: REDIS_URL from Railway environment
   - Failure Impact: Rate limiting disabled, cache miss performance hit
   - Mitigation: Graceful degradation (skip rate limiting if Redis unavailable)

### Integration Points

**Database Integration:**
```python
# SQLAlchemy models integrate with Epic 1 database schema
from app.db.base_class import Base
from app.models.company import Company  # Epic 3 dependency

class User(SQLAlchemyBaseUserTableUUID, Base):
    tenant_id = Column(Integer, ForeignKey("companies.id"))
    # RLS policy automatically filters by tenant_id
```

**Redis Integration:**
```python
# Rate limiting via slowapi + Redis
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address, storage_uri=REDIS_URL)

@router.post("/login")
@limiter.limit("5/15minutes")
async def login(request: Request):
    # Login logic
```

**Email Service Integration:**
```python
# Email service abstraction layer
from app.core.config import settings

async def send_verification_email(email: str, token: str):
    # Uses configured SMTP provider (Resend, SendGrid, etc.)
    # Implements retry logic with exponential backoff
```

**Frontend-Backend Integration:**
```typescript
// Frontend auth API client
import axios from 'axios';

const authAPI = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  withCredentials: true, // For httpOnly cookies
});

// Automatic token refresh interceptor
authAPI.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Try token refresh
      await refreshAccessToken();
      return authAPI.request(error.config);
    }
    return Promise.reject(error);
  }
);
```

### Data Flow Between Systems

**Registration Flow:**
```
User Input → Frontend Validation → API /auth/register →
Database (User table) → Email Service (verification email) →
User Email Inbox → Verification Link → API /auth/verify-email →
Database Update (is_verified=true) → Frontend Redirect
```

**Login Flow with Multi-Tenancy:**
```
User Credentials → API /auth/login → Database Query (users table) →
bcrypt Verification → JWT Generation (with tenant_id) →
Redis Cache (session data) → Response to Frontend →
Frontend Stores Token → API /users/me →
PostgreSQL RLS Context Set (tenant_id) → User Profile Response
```

**OAuth Flow:**
```
Frontend → API /auth/google/authorize → Google OAuth URL →
User Authorizes → Google Callback → API /auth/google/callback →
Google API (user info) → Database Query/Insert →
JWT Generation → Response to Frontend
```

### Environment Configuration

**Required Environment Variables:**
```bash
# Database
DATABASE_URL=postgresql://user:password@host:5432/masmecrece

# Redis
REDIS_URL=redis://host:6379/0

# JWT Security
JWT_SECRET=<64+ character random string>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440  # 24 hours
REFRESH_TOKEN_EXPIRE_DAYS=30

# Google OAuth
GOOGLE_CLIENT_ID=<from Google Cloud Console>
GOOGLE_CLIENT_SECRET=<from Google Cloud Console>
GOOGLE_REDIRECT_URI=https://masmecrece.app/auth/google/callback

# Email Service (Resend example)
RESEND_API_KEY=<from Resend dashboard>
FROM_EMAIL=noreply@masmecrece.app

# CORS
FRONTEND_URL=https://masmecrece.app
CORS_ORIGINS=["https://masmecrece.app", "http://localhost:5173"]

# Rate Limiting
RATE_LIMIT_ENABLED=true

# Environment
ENVIRONMENT=production  # or development, staging
```

### Migration Strategy

**From Cookiecutter Chakra to Tailwind Frontend:**
1. Keep backend auth endpoints unchanged
2. Delete frontend/ directory after cookiecutter generation
3. Create new React + Vite + Tailwind frontend
4. Copy auth logic patterns from cookiecutter (useAuth hook, API client)
5. Rebuild UI components with Tailwind + shadcn/ui
6. Test auth flows end-to-end before deploying

**Database Migration:**
```bash
# Alembic migration for User and UserInvitation tables
alembic revision --autogenerate -m "Add User and UserInvitation models"
alembic upgrade head
```

## Acceptance Criteria and Traceability

### Story-Level Acceptance Criteria

**Story 2.1: Email/Password Registration & Login**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| User Registration | User can register with email + password (min 8 chars) | FR1.1 | Unit + Integration |
| Password Hashing | Password hashed with bcrypt cost factor 12 | NFR2.6 | Unit |
| Verification Email | Email verification sent immediately after registration | FR1.2 | Integration |
| Login Functionality | User can log in with email + password | FR1.3 | Integration |
| JWT Generation | Access token (24h) + refresh token (30d) generated | FR1.3, NFR2.7 | Unit |
| Rate Limiting | 5 login attempts per 15 minutes per IP | NFR2.8 | Integration |
| Error Handling | Clear error messages for invalid credentials | NFR3.12 | Unit |

**Story 2.2: Email Verification Flow**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| Verification Token | JWT token with 24h expiration sent in email | NFR2.10 | Unit |
| Email Click | Clicking link marks user as verified | FR1.2 | Integration |
| Token Expiration | Expired tokens return 410 error | NFR2.10 | Unit |
| Resend Verification | User can request new verification email | FR1.2 | Integration |
| Login Block | Unverified users cannot log in (401 error) | FR1.2 | Integration |

**Story 2.3: JWT Token Generation & Refresh**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| Token Payload | JWT includes user_id, tenant_id, role, email | FR1.3 | Unit |
| Access Token | 24-hour expiration | NFR2.7 | Unit |
| Refresh Token | 30-day expiration, stored in httpOnly cookie | NFR2.7 | Integration |
| Token Rotation | Refresh token rotated on each use | NFR2.7 | Integration |
| RLS Context | JWT tenant_id used for PostgreSQL RLS | NFR2.11-2.14 | Integration |
| Secret Strength | JWT secret must be 64+ characters | NFR2.6 | Config validation |

**Story 2.4: Password Reset Flow**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| Reset Request | User can request password reset via email | FR1.1, NFR2.9 | Integration |
| Reset Token | JWT token with 1-hour expiration | NFR2.9 | Unit |
| Password Update | User can set new password with token | FR1.1 | Integration |
| Session Invalidation | All sessions invalidated after password change | NFR2.9 | Integration |
| Confirmation Email | User receives email after password changed | NFR2.9 | Integration |
| Email Enumeration Prevention | Same response for existing/non-existing emails | Security best practice | Unit |

**Story 2.5: Google OAuth 2.0 Integration**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| OAuth Authorization | "Sign in with Google" button redirects to Google | FR1.1 | Integration |
| Callback Handling | OAuth callback creates/links user account | FR1.1 | Integration |
| Account Linking | Existing email users can link Google account | FR1.1 | Integration |
| Auto-Verification | OAuth users are automatically verified | FR1.2 | Unit |
| JWT Generation | JWT tokens generated after OAuth success | FR1.3 | Integration |
| Error Handling | OAuth failures don't block email/password login | Reliability | Integration |

**Story 2.6: Role-Based Access Control (RBAC) Implementation**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| Role Assignment | Users have one of: Owner, Manager, Analyst, Viewer | FR1.5-1.9 | Unit |
| Permission Enforcement | @require_role decorator blocks unauthorized access | FR1.5-1.9 | Integration |
| Owner Permissions | Owner can access billing, user management, all dashboards | FR1.5 | Integration |
| Manager Permissions | Manager can access all dashboards, no billing | FR1.6 | Integration |
| Analyst Permissions | Analyst can read dashboards, export reports | FR1.7 | Integration |
| Viewer Permissions | Viewer has limited dashboard access, no exports | FR1.8 | Integration |
| 403 Errors | Unauthorized actions return 403 Forbidden | NFR3.12 | Integration |

**Story 2.6.1: RBAC Endpoint Security Audit Tool**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| Endpoint Scanning | Tool scans all FastAPI routes for missing @require_role | Security | Unit |
| Audit Report | Generated markdown report lists protected/unprotected endpoints | Security | Integration |
| CI Integration | Tool runs in CI pipeline, warns on missing permissions | Security | CI config |
| Exception List | Intentionally public endpoints can be documented | Security | Config |
| Blocking Mode | After Month 1, tool fails CI if critical endpoints unprotected | Security | CI config |

**Story 2.7: User Invitation System**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| Invitation Creation | Owner can invite users via email | FR1.4, FR2.4 | Integration |
| Role Selection | Owner specifies role (Manager, Analyst, Viewer) for invitee | FR1.4 | Integration |
| Invitation Email | Invitee receives email with signup link (7-day expiration) | FR1.4 | Integration |
| Status Tracking | Invitation status: pending, accepted, expired, cancelled | FR1.4 | Unit |
| Auto-Association | Accepted invitation automatically adds user to company | FR2.4 | Integration |
| Resend/Cancel | Owner can resend or cancel pending invitations | FR1.4 | Integration |

**Story 2.8: Frontend Auth UI Components**

| Requirement | Acceptance Criteria | PRD Reference | Test Coverage |
|-------------|---------------------|---------------|---------------|
| Login Page | Clean form with email/password + Google OAuth button | NFR4.1-4.2 | E2E |
| Registration Page | Form with validation, email/password fields | NFR4.1-4.2 | E2E |
| Forgot Password | Email input form with clear instructions | NFR4.1-4.2 | E2E |
| Reset Password | New password form with token validation | NFR4.1-4.2 | E2E |
| Real-time Validation | Form errors displayed as user types | UX Design | E2E |
| Loading States | Spinners/loading indicators during API calls | UX Design | E2E |
| Accessibility | WCAG 2.1 Level AA, keyboard navigation | NFR4.1-4.4 | E2E |
| Mobile-Friendly | Touch-friendly inputs (48x48px), responsive design | UX Design | E2E |

### Traceability Matrix: PRD → Epic → Stories

| PRD Requirement | Epic 2 Stories | Implementation Status |
|-----------------|----------------|----------------------|
| **FR1.1:** Email/Password Registration | 2.1, 2.5 | ⏳ Planned |
| **FR1.2:** Email Verification | 2.2 | ⏳ Planned |
| **FR1.3:** JWT Authentication | 2.3 | ⏳ Planned |
| **FR1.4:** User Invitations | 2.7 | ⏳ Planned |
| **FR1.5-1.9:** Role-Based Permissions | 2.6, 2.6.1 | ⏳ Planned |
| **NFR2.6-2.10:** Auth Security | 2.1, 2.3, 2.4 | ⏳ Planned |
| **NFR2.11-2.14:** Multi-Tenancy | 2.3 (JWT tenant_id) | ⏳ Planned |
| **NFR3.12-3.15:** Error Handling | All stories | ⏳ Planned |
| **NFR4.1-4.4:** Accessibility | 2.8 | ⏳ Planned |

### Definition of Done (DoD) Checklist

For each story in Epic 2 to be considered complete:

**Code Quality:**
- [ ] All acceptance criteria met
- [ ] Code follows FastAPI/React best practices
- [ ] No linting errors (Ruff for Python, ESLint for TypeScript)
- [ ] Code review completed and approved

**Testing (FROM EPIC 1 RETROSPECTIVE):**
- [ ] Unit tests with mocking (fast, isolated)
- [ ] At least 1 integration test without mocking (comprehensive, real behavior)
- [ ] Test coverage ≥70% for new code
- [ ] All tests passing in CI pipeline
- [ ] HTTP status codes tested (not just response bodies)
- [ ] Security tests passing (for Stories 2.6.1, 2.3)

**Security:**
- [ ] No hardcoded secrets or credentials
- [ ] Input validation via Pydantic schemas
- [ ] OWASP Top 10 vulnerabilities addressed
- [ ] Rate limiting implemented on auth endpoints
- [ ] JWT tokens properly secured (httpOnly cookies for refresh)

**Documentation:**
- [ ] API endpoints documented in OpenAPI/Swagger
- [ ] Environment variables added to .env.example
- [ ] README updated with new dependencies
- [ ] Migration scripts included (if database changes)

**Deployment:**
- [ ] CI/CD pipeline passing (GitHub Actions)
- [ ] Deployed to Railway (backend) or Render (frontend)
- [ ] Health checks passing
- [ ] Sentry monitoring configured (Epic 1)

**User Experience:**
- [ ] UI components responsive (mobile + desktop)
- [ ] Error messages user-friendly and actionable
- [ ] Loading states implemented
- [ ] Accessibility requirements met (WCAG 2.1 AA)

## Risks and Mitigation Strategies

### Technical Risks

**Risk 1: Brevo Email Service Integration Complexity**
- **Severity:** HIGH (BLOCKER from Epic 1 Retrospective)
- **Probability:** MEDIUM
- **Impact:** Stories 2.2, 2.4, 2.7 cannot function without email delivery
- **Mitigation:**
  - Set up Brevo account and API key BEFORE starting Epic 2
  - Create email templates in Brevo dashboard
  - Test email sending in development environment
  - Implement retry logic (3 attempts, exponential backoff)
  - Queue failed emails for manual review
- **Fallback:** Store verification tokens in database, allow manual verification by admin
- **Owner:** Backend team
- **From Epic 1 Retrospective:** "Set up Brevo email service (BLOCKER for Epic 2)"

**Risk 2: JWT Secret Leakage**
- **Severity:** CRITICAL
- **Probability:** LOW
- **Impact:** Complete authentication compromise, all user accounts vulnerable
- **Mitigation:**
  - Generate 64+ character random secret using cryptographically secure method
  - Store in Railway environment variables only (never commit to code)
  - Implement secret scanning in CI pipeline (detect accidentally committed secrets)
  - Quarterly secret rotation procedure documented
  - Use separate secrets for development/staging/production
- **Detection:** CI secret scanning tool (gitleaks or trufflehog)
- **Response:** Immediate secret rotation, invalidate all JWT tokens, force user re-login
- **Owner:** DevOps/Security team

**Risk 3: Rate Limiting Bypass**
- **Severity:** HIGH
- **Probability:** MEDIUM
- **Impact:** Brute force attacks on login/registration endpoints
- **Mitigation:**
  - Implement rate limiting via slowapi + Redis (5 attempts per 15 min)
  - Use IP + email combination for login rate limiting (prevents single IP with multiple emails)
  - Add CAPTCHA after 3 failed attempts (future enhancement)
  - Monitor failed login attempts via Sentry (Epic 1 Story 1.9)
  - Alert on unusual patterns (>100 failed logins from single IP)
- **Fallback:** If Redis unavailable, use in-memory rate limiting (less effective but better than none)
- **Owner:** Backend team

**Risk 4: Multi-Tenant Data Leakage via JWT Manipulation**
- **Severity:** CATASTROPHIC
- **Probability:** LOW
- **Impact:** Users can access other tenants' data
- **Mitigation:**
  - JWT tokens are signed and validated (cannot be tampered)
  - PostgreSQL RLS enforces tenant isolation at database level (Epic 1 Story 1.2)
  - Security audit suite tests cross-tenant access (Epic 1 Story 1.8)
  - Never trust client-provided tenant_id, always use JWT claim
  - All API endpoints validate tenant_id matches JWT claim
- **Detection:** Security audit tests run on every PR (blocking merge)
- **Response:** Immediate investigation, disable affected accounts, force logout all sessions
- **Owner:** Backend team + Security team

**Risk 5: OAuth State Parameter CSRF Attack**
- **Severity:** HIGH
- **Probability:** LOW
- **Impact:** Attackers can link their Google account to victim's email
- **Mitigation:**
  - Generate cryptographically secure random state parameter
  - Store state in Redis with 5-minute TTL
  - Validate state matches on OAuth callback
  - Use httpOnly, secure, SameSite=Strict cookies
- **Detection:** Log OAuth state mismatches to Sentry
- **Owner:** Backend team

### Integration Risks

**Risk 6: Google OAuth API Rate Limits**
- **Severity:** MEDIUM
- **Probability:** LOW
- **Impact:** Users cannot log in with Google during rate limit period
- **Mitigation:**
  - Free tier: 10,000 requests/day (sufficient for MVP)
  - Monitor OAuth usage via Google Cloud Console
  - Display clear error message: "Google login temporarily unavailable, please use email/password"
  - Email/password auth remains functional (graceful degradation)
- **Escalation:** Upgrade to paid tier if approaching limits
- **Owner:** Backend team

**Risk 7: Database Connection Pool Exhaustion**
- **Severity:** HIGH
- **Probability:** MEDIUM
- **Impact:** New users cannot register/login
- **Mitigation:**
  - Configure connection pooling (20 connections per instance)
  - Implement connection timeouts (30 seconds)
  - Monitor connection usage via Sentry (Epic 1 Story 1.9)
  - Auto-scale Railway instances based on connection usage
  - Circuit breaker pattern for database failures
- **Detection:** Health check endpoint reports degraded status when connections low
- **Owner:** Backend team + DevOps

### Security Risks

**Risk 8: Weak Password Policy Exploitation**
- **Severity:** MEDIUM
- **Probability:** MEDIUM
- **Impact:** User accounts compromised via brute force or dictionary attacks
- **Mitigation:**
  - Minimum 8 character password requirement
  - Rate limiting on login attempts (5 per 15 min)
  - bcrypt cost factor 12 (slow enough to prevent brute force)
  - Future enhancement: password strength meter, common password blacklist
- **Detection:** Monitor failed login attempts, alert on patterns
- **Owner:** Backend team

**Risk 9: Session Hijacking via XSS**
- **Severity:** HIGH
- **Probability:** LOW
- **Impact:** Attackers steal refresh tokens, impersonate users
- **Mitigation:**
  - Refresh tokens in httpOnly cookies (not accessible to JavaScript)
  - SameSite=Strict cookie attribute (prevents CSRF)
  - Content Security Policy headers (prevents XSS injection)
  - Pydantic validation on all inputs (prevents malicious scripts)
- **Detection:** Sentry captures XSS attempts
- **Owner:** Frontend + Backend teams

### Testing Risks (FROM EPIC 1 RETROSPECTIVE)

**Risk 10: Over-Reliance on Mocked Tests**
- **Severity:** MEDIUM
- **Probability:** HIGH (happened in Epic 1 Story 1.4)
- **Impact:** Tests pass but real integration fails
- **Mitigation (Gabe's Testing Philosophy):**
  - "For every mocking test should be at least 1 test without mocking checking for that functionality also"
  - Enforce pattern in code reviews
  - Add testing guideline to README
  - Integration tests run in CI with real PostgreSQL + Redis containers
- **Example from Epic 1:** Story 1.4 Celery retry logic tested with mocks but no integration test
- **Owner:** All developers

**Risk 11: Missing HTTP Status Code Assertions**
- **Severity:** LOW
- **Probability:** MEDIUM (happened in Epic 1 Story 1.3)
- **Impact:** Bugs slip through tests (health endpoint returning 200 when unhealthy)
- **Mitigation:**
  - Always assert HTTP status code first, then response body
  - Add to test templates and code review checklist
  - Automated linter rule (future enhancement)
- **From Epic 1 Lesson Learned:** "Always test HTTP status codes, not just response body"
- **Owner:** All developers

### Operational Risks

**Risk 12: Email Delivery Failures**
- **Severity:** HIGH
- **Probability:** MEDIUM
- **Impact:** Users cannot verify email or reset password
- **Mitigation:**
  - Implement retry logic (3 attempts, exponential backoff: 1m, 5m, 15m)
  - Queue failed emails in database for manual inspection
  - Monitor email delivery rates via Brevo dashboard
  - Alert on delivery failure rate >5% (Epic 1 Story 1.9)
  - Provide manual verification option for support team
- **Detection:** Sentry alerts on email service errors
- **Owner:** Backend team + Support team

**Risk 13: Deployment Configuration Errors**
- **Severity:** HIGH
- **Probability:** MEDIUM
- **Impact:** Authentication broken in production after deployment
- **Mitigation:**
  - Environment variables validated at startup (Pydantic Settings)
  - .env.example files kept up to date
  - Deployment checklist includes environment variable review
  - Staging environment tests before production deployment
  - Health check endpoint validates critical dependencies (Epic 1)
- **Detection:** Health check fails after deployment
- **Rollback:** Railway supports instant rollback to previous deployment
- **Owner:** DevOps team

### Risk Priority Matrix

| Risk | Severity | Probability | Priority | Status |
|------|----------|-------------|----------|--------|
| JWT Secret Leakage | CRITICAL | LOW | P1 | Mitigation planned |
| Multi-Tenant Data Leakage | CATASTROPHIC | LOW | P1 | Addressed in Epic 1 |
| Brevo Email Integration | HIGH | MEDIUM | P1 | BLOCKER - must complete before Epic 2 |
| Rate Limiting Bypass | HIGH | MEDIUM | P2 | Mitigation planned |
| Database Pool Exhaustion | HIGH | MEDIUM | P2 | Monitoring in place (Epic 1) |
| Email Delivery Failures | HIGH | MEDIUM | P2 | Retry logic planned |
| Deployment Config Errors | HIGH | MEDIUM | P2 | Health checks in place (Epic 1) |
| OAuth State CSRF | HIGH | LOW | P3 | Mitigation planned |
| Session Hijacking XSS | HIGH | LOW | P3 | httpOnly cookies planned |
| Weak Password Policy | MEDIUM | MEDIUM | P3 | Rate limiting planned |
| Google OAuth Rate Limits | MEDIUM | LOW | P4 | Graceful degradation planned |
| Over-Reliance on Mocks | MEDIUM | HIGH | P2 | Testing guideline update |
| Missing Status Code Tests | LOW | MEDIUM | P4 | Code review checklist |

## Test Strategy

### Testing Approach (Informed by Epic 1 Retrospective)

**Gabe's Testing Philosophy (FROM EPIC 1):**
> "For every mocking test should be at least 1 test without mocking checking for that functionality also, so we don't blindsight ourselves testing pieces only with mocking tests."

**Applied to Epic 2:**
- Every authentication flow must have both mocked + integration tests
- Integration tests use real PostgreSQL + Redis (service containers in CI)
- HTTP status codes tested explicitly (lesson from Epic 1 Story 1.3)

### Unit Tests (Fast, Isolated)

**Story 2.1: Registration & Login**
```python
# Unit test with mocking
def test_password_hashing_with_mock(mock_bcrypt):
    """Test password hashing logic in isolation"""
    password = "SecurePass123!"
    hashed = hash_password(password)
    assert mock_bcrypt.hashpw.called
    assert hashed != password

# Integration test without mocking
def test_registration_end_to_end(test_db, test_client):
    """Test actual registration with real database"""
    response = test_client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "password": "SecurePass123!"
    })
    assert response.status_code == 200  # Test status code first
    assert response.json()["data"]["email"] == "test@example.com"

    # Verify user actually created in database
    user = test_db.query(User).filter_by(email="test@example.com").first()
    assert user is not None
    assert user.is_verified == False
```

**Story 2.3: JWT Token Generation**
```python
# Unit test with mocking
def test_jwt_token_payload_structure(mock_jwt):
    """Test JWT payload structure"""
    payload = generate_jwt_payload(user_id="uuid", tenant_id=123, role="owner")
    assert payload["sub"] == "uuid"
    assert payload["tenant_id"] == 123
    assert payload["role"] == "owner"

# Integration test without mocking
def test_jwt_token_validation_end_to_end(test_client, real_user):
    """Test JWT generation and validation with real tokens"""
    # Login to get real JWT
    response = test_client.post("/api/v1/auth/login", json={
        "username": "test@example.com",
        "password": "SecurePass123!"
    })
    assert response.status_code == 200
    token = response.json()["data"]["access_token"]

    # Use token to access protected endpoint
    me_response = test_client.get("/api/v1/users/me", headers={
        "Authorization": f"Bearer {token}"
    })
    assert me_response.status_code == 200
    assert me_response.json()["data"]["email"] == "test@example.com"
```

### Integration Tests (Comprehensive, Real Services)

**Story 2.2: Email Verification**
```python
def test_email_verification_flow_integration(test_db, test_client, brevo_mock):
    """Test complete email verification with real database"""
    # Register user
    register_response = test_client.post("/api/v1/auth/register", json={
        "email": "verify@example.com",
        "password": "SecurePass123!"
    })
    assert register_response.status_code == 200

    # Verify email was queued (use mock for Brevo in tests)
    assert brevo_mock.send_email.called
    email_args = brevo_mock.send_email.call_args
    verification_token = extract_token_from_email(email_args)

    # Verify email with token
    verify_response = test_client.post("/api/v1/auth/verify-email", json={
        "token": verification_token
    })
    assert verify_response.status_code == 200

    # Check user is now verified in database
    user = test_db.query(User).filter_by(email="verify@example.com").first()
    assert user.is_verified == True

    # Try to login (should succeed now)
    login_response = test_client.post("/api/v1/auth/login", json={
        "username": "verify@example.com",
        "password": "SecurePass123!"
    })
    assert login_response.status_code == 200
```

**Story 2.6: RBAC Integration**
```python
def test_rbac_permission_enforcement_integration(test_client, test_db):
    """Test role-based access control with real database and middleware"""
    # Create owner and viewer users
    owner = create_user(role="owner", email="owner@example.com")
    viewer = create_user(role="viewer", email="viewer@example.com")

    # Owner can invite users
    owner_token = login_and_get_token(test_client, "owner@example.com")
    invite_response = test_client.post("/api/v1/users/invite",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"email": "new@example.com", "role": "manager"}
    )
    assert invite_response.status_code == 200

    # Viewer cannot invite users (403 Forbidden)
    viewer_token = login_and_get_token(test_client, "viewer@example.com")
    forbidden_response = test_client.post("/api/v1/users/invite",
        headers={"Authorization": f"Bearer {viewer_token}"},
        json={"email": "another@example.com", "role": "manager"}
    )
    assert forbidden_response.status_code == 403  # Test status code
    assert "permission" in forbidden_response.json()["error"]["message"].lower()
```

### Security Tests

**Multi-Tenant Isolation (Leveraging Epic 1 Story 1.8)**
```python
def test_jwt_tenant_isolation_security(test_client, test_db):
    """Test users cannot access other tenants' data via JWT manipulation"""
    # Create two users in different tenants
    tenant1_user = create_user(tenant_id=1, email="user1@tenant1.com")
    tenant2_user = create_user(tenant_id=2, email="user2@tenant2.com")

    # User 1 logs in, gets JWT with tenant_id=1
    token1 = login_and_get_token(test_client, "user1@tenant1.com")

    # User 1 tries to access User 2's profile (different tenant)
    # Should be blocked by RLS at database level
    response = test_client.get(f"/api/v1/users/{tenant2_user.id}",
        headers={"Authorization": f"Bearer {token1}"}
    )
    assert response.status_code in [403, 404]  # Forbidden or Not Found
```

**Rate Limiting Tests**
```python
def test_login_rate_limiting_security(test_client, real_redis):
    """Test rate limiting prevents brute force attacks"""
    # Attempt 6 logins rapidly (limit is 5 per 15 min)
    for i in range(6):
        response = test_client.post("/api/v1/auth/login", json={
            "username": "test@example.com",
            "password": "wrong_password"
        })

        if i < 5:
            assert response.status_code in [400, 401]  # Invalid credentials
        else:
            assert response.status_code == 429  # Rate limited
            assert "rate limit" in response.json()["error"]["message"].lower()
```

### End-to-End Tests (Story 2.8: Frontend)

**Complete Authentication Flow**
```typescript
// Using Playwright for E2E testing
test('User registration and login flow', async ({ page }) => {
  // Navigate to registration page
  await page.goto('/register');

  // Fill registration form
  await page.fill('[name="email"]', 'e2e@example.com');
  await page.fill('[name="password"]', 'SecurePass123!');
  await page.click('button[type="submit"]');

  // Verify success message
  await expect(page.locator('.success-message')).toContainText('Check your email');

  // Simulate email verification (get token from test email service)
  const verificationToken = await getTestEmailToken('e2e@example.com');
  await page.goto(`/verify-email?token=${verificationToken}`);

  // Verify redirect to login
  await expect(page).toHaveURL('/login');

  // Login with verified account
  await page.fill('[name="email"]', 'e2e@example.com');
  await page.fill('[name="password"]', 'SecurePass123!');
  await page.click('button[type="submit"]');

  // Verify redirect to dashboard
  await expect(page).toHaveURL('/dashboard');
  await expect(page.locator('h1')).toContainText('Dashboard');
});
```

### Test Coverage Requirements

**Minimum Coverage (Enforced in CI):**
- Overall: 70% (inherited from Epic 1)
- Authentication services: 85% (critical security component)
- RBAC decorators: 95% (security-critical)
- JWT token generation: 90% (security-critical)

**Coverage by Story:**
- Story 2.1: 10 unit + 5 integration tests
- Story 2.2: 6 unit + 3 integration tests
- Story 2.3: 8 unit + 4 integration tests + 2 security tests
- Story 2.4: 6 unit + 3 integration tests
- Story 2.5: 5 unit + 3 integration tests
- Story 2.6: 8 unit + 6 integration tests + 3 security tests
- Story 2.6.1: Tool tests (scanning, reporting)
- Story 2.7: 6 unit + 4 integration tests
- Story 2.8: 8 E2E tests (Playwright)

### CI/CD Testing Pipeline

**GitHub Actions Workflow:**
```yaml
test-epic-2:
  runs-on: ubuntu-latest
  services:
    postgres:
      image: postgres:15
      env:
        POSTGRES_PASSWORD: postgres
      options: >-
        --health-cmd pg_isready
        --health-interval 10s
    redis:
      image: redis:7
      options: >-
        --health-cmd "redis-cli ping"
        --health-interval 10s

  steps:
    - name: Run Unit Tests (with mocking)
      run: pytest tests/unit/ -v

    - name: Run Integration Tests (real services)
      run: pytest tests/integration/ -v
      env:
        DATABASE_URL: postgresql://postgres:postgres@localhost/test
        REDIS_URL: redis://localhost:6379/0

    - name: Run Security Tests
      run: pytest tests/security/ -v

    - name: Check Test Coverage
      run: pytest --cov=app --cov-report=xml --cov-fail-under=70

    - name: Run RBAC Audit Tool (Story 2.6.1)
      run: python scripts/rbac_audit.py --fail-if-unprotected
```

### Testing Best Practices (From Epic 1 Lessons)

**1. Always Test HTTP Status Codes First**
```python
# ✅ Correct pattern
assert response.status_code == 200
assert response.json()["status"] == "success"

# ❌ Wrong - only tests body
assert response.json()["status"] == "success"
```

**2. Mock for Speed, Integration for Reality**
```python
# ✅ Correct - both mocked and integration tests
def test_email_sending_mock():
    # Fast test with mocked Brevo
    ...

def test_email_sending_integration():
    # Comprehensive test with real email queuing
    ...
```

**3. Test Security-Critical Paths Thoroughly**
- JWT token validation: 10+ test cases (valid, expired, invalid signature, missing claims)
- RBAC permissions: Test all role combinations
- Multi-tenant isolation: Cross-tenant access attempts must be blocked

## Implementation Notes

### Pre-Epic 2 Checklist (CRITICAL from Epic 1 Retrospective)

**MUST BE COMPLETED BEFORE STARTING EPIC 2:**

- [ ] **Set up Brevo email service** (BLOCKER)
  - Create account at www.brevo.com
  - Get API key and add to Railway: `BREVO_API_KEY`
  - Configure sender email and verify domain
  - Create email templates in Brevo dashboard:
    - Email verification template
    - Password reset template
    - User invitation template
  - Test email sending in development environment
  - **Blocking Stories:** 2.2, 2.4, 2.7

- [ ] **Create Google OAuth credentials**
  - Create project in Google Cloud Console
  - Enable OAuth 2.0 API
  - Get client ID and secret
  - Add to Railway: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`
  - Configure redirect URI: `https://{backend-url}/api/v1/auth/google/callback`
  - **Blocking Story:** 2.5

- [ ] **Generate and secure JWT secret**
  - Generate 64+ character cryptographically secure random string
  - Add to Railway: `JWT_SECRET`
  - Document quarterly rotation procedure
  - **Blocking Stories:** 2.1, 2.3

- [ ] **Update testing guidelines in README**
  - Add Gabe's testing philosophy: "Mock for speed, integration for reality"
  - Document HTTP status code testing requirement
  - Add code examples from this tech spec
  - **Applies to:** All stories

### Development Sequence

**Recommended Story Order:**
1. **Story 2.1:** Email/Password Registration & Login (foundation)
2. **Story 2.3:** JWT Token Generation & Refresh (needed by other stories)
3. **Story 2.2:** Email Verification Flow (depends on 2.1, Brevo)
4. **Story 2.4:** Password Reset Flow (depends on 2.1, Brevo)
5. **Story 2.6:** RBAC Implementation (depends on 2.3 for JWT roles)
6. **Story 2.6.1:** RBAC Audit Tool (depends on 2.6, runs in CI)
7. **Story 2.7:** User Invitation System (depends on 2.6 for Owner role, Brevo)
8. **Story 2.5:** Google OAuth Integration (can be done in parallel with 2.6-2.7)
9. **Story 2.8:** Frontend Auth UI Components (depends on all backend stories)

**Rationale:**
- Stories 2.1 and 2.3 are foundational - everything depends on them
- Stories 2.2, 2.4, 2.7 all need Brevo, can be done after email service setup
- Story 2.6 RBAC is needed before 2.7 (invitations require Owner role)
- Story 2.5 OAuth can be developed independently
- Story 2.8 Frontend waits for all backend APIs to be ready

### Technology Stack Confirmation

**Backend:**
- **Framework:** FastAPI with fastapi-users library
- **Database ORM:** SQLAlchemy with async support
- **Authentication:** JWT via python-jose, bcrypt for password hashing
- **Rate Limiting:** slowapi with Redis backend
- **Email:** Brevo API (www.brevo.com) - confirmed by Gabe
- **Validation:** Pydantic v2 schemas
- **Testing:** pytest with pytest-async, service containers for PostgreSQL/Redis

**Frontend:**
- **Framework:** React 19 with TypeScript
- **Styling:** Tailwind CSS + shadcn/ui (DELETE Chakra UI from cookiecutter)
- **State Management:** React Context API or Zustand
- **HTTP Client:** axios with interceptors for token refresh
- **Forms:** React Hook Form with Zod validation
- **Testing:** Playwright for E2E, Vitest for unit tests
- **Router:** React Router v6 with protected routes

**DevOps:**
- **CI/CD:** GitHub Actions (already configured in Epic 1)
- **Deployment:** Railway (backend), Render (frontend)
- **Monitoring:** Sentry (configured in Epic 1 Story 1.9)
- **Health Checks:** Epic 1 Story 1.3 infrastructure

### Key Implementation Patterns

**1. fastapi-users Integration**
```python
# backend/app/users.py
from fastapi_users import FastAPIUsers
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy,
)

bearer_transport = BearerTransport(tokenUrl="api/v1/auth/login")

def get_jwt_strategy() -> JWTStrategy:
    return JWTStrategy(
        secret=settings.JWT_SECRET,
        lifetime_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        algorithm="HS256",
    )

auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)

fastapi_users = FastAPIUsers[User, UUID](
    get_user_manager,
    [auth_backend],
)

# Use in endpoints
current_active_user = fastapi_users.current_user(active=True)
current_verified_user = fastapi_users.current_user(active=True, verified=True)
```

**2. Custom JWT Claims for Multi-Tenancy**
```python
# backend/app/core/security.py
def create_access_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "tenant_id": user.tenant_id,  # CRITICAL for RLS
        "role": user.role.value,
        "email": user.email,
        "type": "access",
        "exp": datetime.utcnow() + timedelta(hours=24),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")

# Middleware to set RLS context
@app.middleware("http")
async def set_rls_context(request: Request, call_next):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if token:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
        tenant_id = payload.get("tenant_id")
        # Set PostgreSQL RLS context
        await db.execute(text("SET app.current_tenant = :tenant_id"), {"tenant_id": tenant_id})
    response = await call_next(request)
    return response
```

**3. RBAC Decorator Pattern**
```python
# backend/app/api/deps.py
from functools import wraps
from fastapi import HTTPException, status

def require_role(*allowed_roles: UserRole):
    """Decorator to enforce role-based access control"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User, **kwargs):
            if current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required roles: {[r.value for r in allowed_roles]}"
                )
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator

# Usage
@router.post("/users/invite")
@require_role(UserRole.OWNER)
async def invite_user(
    invitation: UserInvitationCreate,
    current_user: User = Depends(current_verified_user)
):
    # Only owners can reach this code
    ...
```

**4. Brevo Email Integration**
```python
# backend/app/services/email_service.py
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException

configuration = sib_api_v3_sdk.Configuration()
configuration.api_key['api-key'] = settings.BREVO_API_KEY
api_instance = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))

async def send_verification_email(email: str, token: str):
    """Send email verification using Brevo"""
    verification_url = f"{settings.FRONTEND_URL}/verify-email?token={token}"

    send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
        to=[{"email": email}],
        template_id=1,  # Brevo template ID
        params={"VERIFICATION_URL": verification_url},
        sender={"email": settings.FROM_EMAIL, "name": "MasMeCrece"}
    )

    try:
        api_response = api_instance.send_transac_email(send_smtp_email)
        logger.info(f"Verification email sent to {email}: {api_response}")
        return True
    except ApiException as e:
        logger.error(f"Failed to send verification email: {e}")
        # Queue for retry via Celery (Epic 1 Story 1.4)
        send_verification_email_task.apply_async(
            args=[email, token],
            countdown=60  # Retry after 1 minute
        )
        return False
```

**5. Frontend Auth Context**
```typescript
// frontend/src/contexts/AuthContext.tsx
interface AuthContextType {
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  isAuthenticated: boolean;
  isLoading: boolean;
}

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Check if user is already logged in on mount
    const checkAuth = async () => {
      try {
        const response = await axios.get('/api/v1/users/me');
        setUser(response.data.data);
      } catch {
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    };
    checkAuth();
  }, []);

  const login = async (email: string, password: string) => {
    const response = await axios.post('/api/v1/auth/login', {
      username: email,  // fastapi-users uses 'username' field
      password,
    });
    localStorage.setItem('access_token', response.data.data.access_token);
    const userResponse = await axios.get('/api/v1/users/me');
    setUser(userResponse.data.data);
  };

  const logout = () => {
    localStorage.removeItem('access_token');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, isAuthenticated: !!user, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
};
```

### Database Migrations

**User Model Migration:**
```bash
# Create migration
alembic revision --autogenerate -m "Add User model with fastapi-users base"

# Migration file will include:
# - UUID primary key
# - email (unique, indexed)
# - hashed_password
# - is_active, is_superuser, is_verified booleans
# - tenant_id foreign key to companies
# - role enum
# - first_name, last_name
# - created_at, updated_at timestamps

# Run migration
alembic upgrade head
```

**User Invitations Migration:**
```bash
# Create migration
alembic revision --autogenerate -m "Add UserInvitation model"

# Run migration
alembic upgrade head
```

### Environment Variables Checklist

Add to Railway (backend) and `.env.example`:
```bash
# From Epic 1 (already configured)
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
SENTRY_DSN=...

# New for Epic 2
JWT_SECRET=<64+ char random string>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
REFRESH_TOKEN_EXPIRE_DAYS=30

# Brevo (www.brevo.com)
BREVO_API_KEY=xkeysib-...
FROM_EMAIL=noreply@masmecrece.app

# Google OAuth
GOOGLE_CLIENT_ID=...apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-...
GOOGLE_REDIRECT_URI=https://api.masmecrece.app/api/v1/auth/google/callback

# Rate Limiting
RATE_LIMIT_ENABLED=true

# CORS
FRONTEND_URL=https://masmecrece.app
CORS_ORIGINS=["https://masmecrece.app","http://localhost:5173"]
```

Add to Render (frontend) and `.env.example`:
```bash
VITE_API_URL=https://api.masmecrece.app
```

### Common Pitfalls and Solutions

**Pitfall 1: fastapi-users uses 'username' not 'email'**
- **Problem:** Login endpoint expects `username` field, not `email`
- **Solution:** Document clearly, update frontend to use `username: email`

**Pitfall 2: Refresh tokens must be in httpOnly cookies**
- **Problem:** Storing in localStorage exposes to XSS
- **Solution:** Backend sets httpOnly cookie, frontend includes credentials: 'include'

**Pitfall 3: RLS context not set before database queries**
- **Problem:** Users see data from all tenants
- **Solution:** Middleware sets RLS context from JWT before any endpoint logic

**Pitfall 4: Email verification blocks login**
- **Problem:** User cannot login until verified, but token might expire
- **Solution:** Provide "resend verification email" endpoint, 24h token expiration

**Pitfall 5: Rate limiting depends on Redis**
- **Problem:** If Redis down, rate limiting fails and app crashes
- **Solution:** Graceful degradation - log error, skip rate limiting, continue

### Epic 2 Success Criteria Summary

Epic 2 is complete when:
- [x] All 9 stories (2.1-2.8 including 2.6.1) are Done per DoD checklist
- [x] Users can register, verify email, and login with email/password
- [x] Users can login with Google OAuth
- [x] JWT tokens include tenant_id and integrate with Epic 1 RLS
- [x] RBAC enforces Owner/Manager/Analyst/Viewer permissions
- [x] Owners can invite team members via email
- [x] Frontend auth UI is responsive and accessible
- [x] All tests passing (unit + integration + security + E2E)
- [x] Deployed to Railway (backend) and Render (frontend)
- [x] Brevo email service is operational
- [x] No security vulnerabilities (Sentry, RBAC audit tool)

**Next Epic:** Epic 3 - Company & Multi-Location Setup (depends on Epic 2 user authentication)
