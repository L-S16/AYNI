# Team Notification: Updated Definition of Done

**Date:** 2025-11-20
**Effective:** Immediately for all new stories
**Story:** 3-0-10 - Update Definition of Done with Testing Requirements

---

## Summary

The Definition of Done in [CONTRIBUTING.md](../../../CONTRIBUTING.md) has been updated with enhanced testing requirements based on lessons learned from Stories 2-10, 3-0-6, and 3-0-7.

## 3 New/Enhanced Requirements

### 1. **Smoke Tests (Enhanced)**
- **Requirement**: Run `./scripts/smoke-test.sh` before marking story done
- **Why**: Catches production config issues early (would have caught Story 2-10 and 3-0-6 issues)
- **When**: After implementation, before code review, after addressing feedback

### 2. **Production Config Testing (Enhanced)**
- **Requirement**: Run integration tests with `RATE_LIMIT_ENABLED=true` for rate-limited endpoints
- **Why**: Story 2-10 missed SlowAPI Response parameter requirement because tests didn't use production config
- **Command**: `RATE_LIMIT_ENABLED=true pytest backend/tests/integration/test_your_feature.py -v`

### 3. **Framework Requirements Validation (New)**
- **Requirement**: Validate framework-specific patterns (e.g., SlowAPI Response parameter)
- **Why**: Some framework requirements aren't caught by type checking or linting
- **Example**: All `@conditional_limit` endpoints MUST have `Response` parameter

## What Changed?

### Definition of Done (Lines 94-106)
- ✅ Enhanced smoke test requirement with explicit `RATE_LIMIT_ENABLED=true` mention
- ✅ Enhanced integration test requirement with SlowAPI Response parameter validation
- ✅ Added framework requirements validation as new checklist item

### New Guidance Sections (Lines 122-203)
- ✅ **Running Local Smoke Tests**: When to run, what it tests, why it matters
- ✅ **Testing with Production-Like Configuration**: How to test with rate limiting enabled
- ✅ **Framework-Specific Requirements**: SlowAPI patterns, FastAPI dependencies, SQLModel RLS

### Code Review Checklist (Lines 509-516)
- ✅ Added smoke test verification
- ✅ Added production config testing verification
- ✅ Added framework requirements validation

## Impact

**Who:** All developers and reviewers
**When:** Effective immediately for:
- All future stories (3-1, 3-2, 3-3, etc.)
- Stories currently in-progress (optional adoption)

**Not Retroactive:** Completed stories (Epic 1, Epic 2) remain as-is.

## Why This Matters

**Story 2-10 (Rate Limiting):**
- Issue: 11 endpoints missing SlowAPI Response parameter
- Root cause: Tests didn't run with `RATE_LIMIT_ENABLED=true`
- Prevention: New DoD requires production config testing

**Story 3-0-6 (OAuth Callback):**
- Issue: Response format mismatch (HTML vs JSON)
- Root cause: Integration testing gap
- Prevention: Smoke tests would have caught this

**Story 3-0-7 (Investigation):**
- Identified: Testing gaps that allowed issues to slip through
- Result: 3 follow-up stories (3-0-8, 3-0-9, 3-0-10)
- Prevention: Updated DoD addresses root causes

## Resources

- **Updated CONTRIBUTING.md**: [/home/khujta/projects/bmad/masmecrece/CONTRIBUTING.md](../../../CONTRIBUTING.md)
- **Investigation Report**: [docs/investigations/cicd-auth-regression-2025-11-20.md](../../investigations/cicd-auth-regression-2025-11-20.md)
- **Smoke Test Script**: [scripts/smoke-test.sh](../../../scripts/smoke-test.sh)
- **Testing Strategy**: [docs/devops/testing/TESTING_STRATEGY.md](../../devops/testing/TESTING_STRATEGY.md)

## Questions?

If you have questions about the updated DoD:
- **Testing patterns**: See Testing Strategy docs
- **Smoke tests**: Check smoke test script and README
- **Story context**: Review Stories 2-10, 3-0-6, 3-0-7 for background
- **General questions**: Ask Bob (SM) or Charlie (Senior Dev)

---

**Bottom Line:** Run smoke tests and production config tests before marking stories done. This prevents production-breaking issues from slipping through.
