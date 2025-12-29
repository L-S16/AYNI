# Historical Lessons (Retrospectives)

> Section 6 of Atlas Memory
> Last Sync: 2025-12-18

## What Worked

| Lesson | Context | Source |
|--------|---------|--------|
| Multi-tenant security is rock solid | RLS + automated security audit suite | Epic 1 |
| Observability from Day 1 pays off | Sentry + Flower + metrics catch issues early | Epic 1 |
| Local testing with cleanup scripts | Pattern-based deletion enabled rapid iteration | Epic 2 |
| Code review catches test quality issues | Found 60% actual vs 90% reported passing | Epic 2 |
| Developer → Reviewer workflow | Consistently high-quality code across stories | Epic 5 |
| RUT validation implementation | Chilean Modulo 11 with comprehensive tests | Epic 3 |
| Testing documentation (10 docs, 2,419+ lines) | CI performance improved 90% | Epic 3 |

## What Failed

| Failure | Root Cause | Prevention | Source |
|---------|------------|------------|--------|
| Health endpoint always returned 200 | Only tested response body, not status code | Always test HTTP status codes first | Epic 1 |
| RBAC testing underestimated | 4 roles × 10 permissions = combinatorial complexity | Estimate N sub-stories for N variants | Epic 2 |
| Test infrastructure not planned | Focus on features, not test setup | Plan "Five Story Types" for every epic | Epic 2 |
| Production deployment not scoped | Assumed CI/CD = deployment handled | Always include Story X.N: Deployment | Epic 2 |
| Testing infrastructure consumed too much time | pytest-asyncio event loop issues, SlowAPI conflicts | Create TESTING_PRIORITY_MATRIX | Epic 3 |
| Post-deployment smoke test missing | Deployed app that didn't load login page | Add automated post-deploy verification | Epic 5 |
| Cross-story component duplication | Story 5-2 created component before Story 5-5's shared version | Add integration checklist | Epic 5 |
| Direct push to main bypassing PR | Urgent CI fix pushed without feature branch | Even urgent fixes should use feature/* branch + PR | Epic 6 (CI-FIX) |

## Hard-Won Wisdom

### Epic 1: "Test HTTP Status Codes"
```python
# ❌ Wrong:
assert response.json()["status"] == "healthy"

# ✅ Right:
assert response.status_code == 200
assert response.json()["status"] == "healthy"
```

### Epic 2: "Five Story Types for Every Epic"

> "We need to plan FIVE story types for every epic: (1) Feature Implementation, (2) Test Infrastructure, (3) Comprehensive Testing, (4) E2E Testing, (5) Deployment & Production Validation."
> — Gabe, Epic 2 Retrospective

### Epic 3: "Testing Prioritization Matrix"

> "Something that may have helped was some kind of document that tells us 'this testing is critical', 'this is high', 'this is medium', 'this is low' so we can prioritize and proceed with feature creation."
> — Gabe, Epic 3 Retrospective

### Epic 5: "Post-Deployment Verification"

> "We deployed some version of the software that didn't actually work on the login level page. At least the login page should load."
> — Gabe, Epic 5 Retrospective

## Patterns to Avoid

1. **Only mocked tests** - Always have integration tests alongside mocks
2. **Testing response body only** - Always test status codes first
3. **Deferring observability** - Set it up in Epic 1
4. **Planning features without test stories** - Include all 5 story types
5. **Assuming production = local deployed** - Document constraints upfront
6. **Creating components without checking existing ones** - Use integration checklist
7. **Single-entity test data** - Distribute across all locations/users
8. **Direct push to main** - Even urgent/small fixes must use feature/* branch + PR

## Patterns to Follow

1. **Mock + Integration pairing** - Both for every critical test
2. **Pattern-based cleanup scripts** - Email patterns, preserve production users
3. **Security tests on every PR** - RLS isolation tests block merge
4. **Developer → Reviewer workflow** - Code review before marking done
5. **Dynamic dates in test data** - Use `datetime.now().year`
6. **Two-environment strategy** - Local (comprehensive) + Production (smoke tests)
7. **E2E for critical workflows** - Written alongside features, not after
8. **Cleanup scripts before features** - Story X.0 for test infrastructure

## Technical Debt Tracked

| Item | Priority | Status |
|------|----------|--------|
| Rate limiting for auth endpoints | HIGH | ⬜ Not started |
| datetime.utcnow deprecation (557 warnings) | LOW | ⬜ Not started |
| 26 business logic test failures | LOW | ⬜ Deferred |
| React 19 version conflict in CI | LOW | ⬜ Pre-existing |
| gabeda_core ADR documentation | MEDIUM | ⬜ Pending |

---

## Sync Notes

Last lessons sync: 2025-12-18
Retrospectives reviewed: Epic 1, 2, 3, 4.5, 5
