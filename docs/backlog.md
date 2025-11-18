# Engineering Backlog

This backlog collects cross-cutting or future action items that emerge from reviews and planning.

Routing guidance:

- Use this file for non-urgent optimizations, refactors, or follow-ups that span multiple stories/epics.
- Must-fix items to ship a story belong in that story's `Tasks / Subtasks`.
- Same-epic improvements may also be captured under the epic Tech Spec `Post-Review Follow-ups` section.

| Date | Story | Epic | Type | Severity | Owner | Status | Notes |
| ---- | ----- | ---- | ---- | -------- | ----- | ------ | ----- |
| 2025-11-14 | 2.1 | 2 | Bug | High | TBD | Open | Implement refresh token logic and POST /api/auth/refresh endpoint (AC #4) - backend/app/api/routes/auth.py |
| 2025-11-14 | 2.1 | 2 | Bug | High | TBD | Open | Add server-side password validation (min 8 chars) in UserRegister Pydantic model - backend/app/models.py |
| 2025-11-14 | 2.1 | 2 | Bug | Med | TBD | Open | Re-enable email verification check in login endpoint after email service setup (AC #4) - backend/app/api/routes/auth.py:138-144 |
| 2025-11-14 | 2.1 | 2 | Test | Med | TBD | Open | Add integration test: login with unverified email should return 401 - backend/tests/api/test_auth.py |
| 2025-11-14 | 2.1 | 2 | Test | Med | TBD | Open | Add integration test: registration with invalid email format returns 400 - backend/tests/api/test_auth.py |
| 2025-11-14 | 2.1 | 2 | Test | Med | TBD | Open | Add integration test: registration with password <8 chars returns 422 - backend/tests/api/test_auth.py |
| 2025-11-14 | 2.1 | 2 | Test | Med | TBD | Open | Add unit test: JWT token payload structure validation (verify tenant_id, role, email claims) - backend/tests/core/test_security.py |
| 2025-11-14 | 2.1 | 2 | Enhancement | Med | TBD | Open | Implement rate limiting on login endpoint using slowapi (5 attempts per 15 min) - backend/app/api/routes/auth.py:93 |
| 2025-11-14 | 2.1 | 2 | Enhancement | Low | TBD | Open | Add structured logging for authentication events (failed logins, registrations) using Sentry breadcrumbs |
| 2025-11-14 | 2.2 | 2 | Refactor | Low | TBD | Open | Extract email verification constants to settings (RESEND_RATE_LIMIT_SECONDS, VERIFICATION_TOKEN_EXPIRE_HOURS) - backend/app/core/config.py |
| 2025-11-14 | 2.2 | 2 | Enhancement | Low | TBD | Open | Add i18n support for email verification pages (when project adds internationalization) - frontend/src/pages/VerifyEmail.tsx, EmailVerification.tsx |
| 2025-11-14 | 2.2 | 2 | Enhancement | Low | TBD | Open | Consider removing verification token prefix from production logs or add environment flag - backend/app/api/routes/auth.py:491 |
| 2025-11-14 | 2.2 | 2 | Test | Med | TBD | Open | Add Playwright E2E test for full verification flow: register → email → click link → verify → login - frontend/tests/e2e/ |
| 2025-11-15 | 2.4 | 2 | Bug | High | TBD | Open | Implement password changed confirmation email (AC5) - create generate_password_changed_email function and send after reset - backend/app/api/routes/auth.py:1128-1133, backend/app/utils.py |
| 2025-11-15 | 2.4 | 2 | Test | High | TBD | Open | Add test for password changed confirmation email - test_password_reset_sends_confirmation_email - backend/tests/api/test_auth.py |
| 2025-11-15 | 2.4 | 2 | Docs | Med | TBD | Open | Update README with password reset flow documentation (endpoints, security, rate limiting) - README.md |
| 2025-11-15 | 2.4 | 2 | Refactor | Med | TBD | Open | Update story task checkboxes to reflect actual completion (mark Tasks 2,4,5,6,7,8,9 as complete) - .bmad-ephemeral/stories/2-4-password-reset-flow.md |
| 2025-11-15 | 2.4 | 2 | Test | Low | TBD | Open | Add E2E test for complete password reset flow (request → email → confirm → login with new password, verify old password fails) - backend/tests/integration/ |
| 2025-11-15 | 2.4 | 2 | Enhancement | Low | TBD | Open | Consider adding password strength indicator to frontend for better UX (not blocking) - frontend/src/pages/ResetPassword.tsx |
| 2025-11-15 | 2.4 | 2 | Enhancement | Low | TBD | Open | Consider moving email sending to background task/queue for production scale (Celery/Redis) - backend/app/api/routes/auth.py email sending operations |
| 2025-11-17 | 2.7 | 2 | Test | High | TBD | Open | Write integration test for full invitation flow (invite → email → register → accept) - backend/tests/api/test_invitations.py |
| 2025-11-17 | 2.7 | 2 | Test | High | TBD | Open | Write test for expired invitation returning 410 error - backend/tests/api/test_invitations.py |
| 2025-11-17 | 2.7 | 2 | Test | High | TBD | Open | Write test for RBAC enforcement (non-owner cannot invite) - backend/tests/api/test_invitations.py |
| 2025-11-17 | 2.7 | 2 | Test | High | TBD | Open | Write test for tenant isolation (owner can't see other tenant's invitations) - backend/tests/api/test_invitations.py |
| 2025-11-17 | 2.7 | 2 | Test | High | TBD | Open | Write test for resend with expiration reset verification - backend/tests/api/test_invitations.py |
| 2025-11-17 | 2.7 | 2 | Bug | High | TBD | Open | Queue invitation emails via Celery async task instead of synchronous call - backend/app/utils.py:236 |
| 2025-11-17 | 2.7 | 2 | Enhancement | Med | TBD | Open | Add database index on invited_by column for join performance - backend/app/alembic/versions/13dd9b4afaab_add_user_invitations_table.py |
| 2025-11-17 | 2.7 | 2 | Refactor | Med | TBD | Open | Resolve tenant vs company naming inconsistency (update tech spec OR add comment explaining) - backend/app/models.py:251 |
| 2025-11-17 | 2.7 | 2 | Enhancement | Low | TBD | Open | Extract hardcoded 7-day expiration to config constant settings.INVITATION_EXPIRATION_DAYS - backend/app/core/config.py |
| 2025-11-17 | 2.8 | 2 | Test | Low | TBD | Open | Fix E2E test selector ambiguity - Change `page.getByLabel(/password\|contraseña/i)` to `page.getByRole('textbox', { name: /password/i })` - frontend/e2e/auth-login.spec.ts:28,67,43,55 |
| 2025-11-17 | 2.8 | 2 | Test | Low | TBD | Open | Fix integration test mock setup - Review Vitest mocking patterns for Zustand stores (`vi.mocked(...).mockReturnValue is not a function` error) - frontend/src/pages/__tests__/Login.integration.test.tsx:124 |
| 2025-11-17 | 2.8 | 2 | Refactor | Low | TBD | Open | Update task checkboxes in story file to reflect actual completion state (mark completed tasks as [x]) - .bmad-ephemeral/stories/2-8-frontend-auth-ui-components.md:31-327 |
