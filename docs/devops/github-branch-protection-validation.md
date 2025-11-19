# GitHub Branch Protection Validation Checklist

**Date:** 2025-11-18
**Story:** 3-0 - Test Infrastructure Setup
**Status:** ✅ Workflows Re-enabled | ⚠️ Awaiting Branch Protection Verification

---

## Current Workflow Status

### Enabled Workflows

All workflows have been **re-enabled** after completing Story 3-0:

- ✅ **backend-ci.yml** - Backend tests with cleanup
- ✅ **frontend-ci.yml** - Frontend tests
- ✅ **rbac-audit.yml** - RBAC security audit
- ✅ **e2e-ci.yml** - E2E tests (Playwright)
- ✅ **performance-ci.yml** - Performance tests (k6)
- ✅ **rls-multi-tenant-ci.yml** - RLS isolation tests
- ✅ **burn-in-ci.yml** - Burn-in stress tests (PRs only)
- ✅ **test-all.yml** - Orchestration workflow

---

## Branch Protection Verification

Based on the screenshot provided and [docs/ci-secrets-checklist.md](../ci-secrets-checklist.md), verify the following settings are configured on GitHub:

### Main Branch Protection Settings

**Navigate to:** Repository Settings → Branches → Branch protection rules → `main`

#### ✅ General Protection

- [x] **Require a pull request before merging** - ✅ CONFIRMED (from screenshot)
- [x] **Require status checks to pass before merging** - ✅ CONFIRMED (from screenshot)
- [x] **Require branches to be up to date before merging** - ✅ CONFIRMED (from screenshot)

#### ⚠️ Required Status Checks

**Status checks that ARE required** (from screenshot):
- [x] E2E Test Summary (GitHub Actions)
- [x] resilient-flow - ayni-backend (Railway App)
- [x] resilient-flow - ayni-frontend (Railway App)
- [x] RLS Isolation Tests (GitHub Actions)

**Status checks that SHOULD be required** (from ci-secrets-checklist.md):
- [ ] **backend-tests** - ⚠️ NOT VISIBLE in screenshot
- [ ] **frontend-tests** - ⚠️ NOT VISIBLE in screenshot
- [ ] **e2e-tests** - ✅ CONFIRMED (as "E2E Test Summary")
- [ ] **rls-security** - ✅ CONFIRMED (as "RLS Isolation Tests")

#### ❓ Missing/Unclear Status Checks

The screenshot shows Railway deployments are required, but we need to verify:

1. **backend-tests** job from backend-ci.yml
2. **frontend-tests** job from frontend-ci.yml

These might be missing from required checks or might be named differently.

---

## Action Items

### Immediate - Verify Status Check Names

Run a test push to see what status check names GitHub Actions reports:

```bash
# Create a test branch
git checkout -b test-ci-validation

# Make a trivial change
echo "# CI Test" >> docs/ci-test.md

# Commit and push
git add docs/ci-test.md
git commit -m "test: verify CI status check names"
git push origin test-ci-validation

# Create a PR and check what status checks appear
gh pr create --title "Test: Verify CI Status Checks" --body "Testing to verify status check names for branch protection"
```

Then check the PR to see the actual status check names that appear.

### If Status Checks Are Missing

If `backend-tests` and `frontend-tests` don't appear:

1. Check if they're named differently in the workflow
2. They might be reported as sub-jobs under `test-all` workflow
3. Update branch protection to use the correct names

### Recommended Additional Settings

Consider enabling (not shown in screenshot):

- [ ] **Require approvals** - At least 1 approval before merge
- [ ] **Dismiss stale pull request approvals when new commits are pushed**
- [ ] **Require review from Code Owners** (if you create a CODEOWNERS file)
- [ ] **Do not allow bypassing the above settings** - Enforces rules for admins too

---

## Expected Workflow Behavior

### On Push to Main

When code is pushed to `main` branch:

1. `test-all.yml` workflow runs
2. Triggers all sub-workflows in parallel:
   - backend-ci.yml (with cleanup)
   - frontend-ci.yml
   - rbac-audit.yml
   - e2e-ci.yml
   - performance-ci.yml
   - rls-multi-tenant-ci.yml
3. `quality-gates` job waits for all above to complete
4. Posts summary to GitHub Actions summary

### On Pull Request

When a PR is created targeting `main`:

1. All workflows from "Push to Main" run
2. **Additionally:** burn-in-ci.yml runs (10 iterations)
3. Branch protection blocks merge if required checks fail
4. Quality gates posts a comment to the PR with results

### Failed Tests

If any **required** test fails:
- ❌ PR cannot be merged (branch protection)
- ❌ Quality gates job exits with code 1
- 📝 PR comment shows which tests failed

If only **recommended** tests fail (performance):
- ⚠️ PR can still merge (warning only)
- ⚠️ Quality gates shows "PASSED WITH WARNINGS"
- 📝 PR comment indicates non-blocking failure

---

## Debugging Failing Workflows

If workflows are failing after re-enabling, check:

### Common Issues

1. **Missing test files** - E2E/Performance tests might not exist yet
   - Solution: Temporarily make them optional or skip if no tests found

2. **Environment variables** - Workflows need proper secrets
   - Check: Repository Settings → Secrets and variables → Actions
   - Required: See [docs/ci-secrets-checklist.md](../ci-secrets-checklist.md)

3. **Playwright dependencies** - E2E tests need browsers
   - Fix: Ensure `npx playwright install --with-deps` runs in workflow

4. **K6 installation** - Performance tests need k6
   - Fix: Ensure k6 is installed in workflow steps

### How to Check Workflow Logs

```bash
# Using GitHub CLI
gh run list --workflow=test-all.yml --limit 5

# View specific run
gh run view <run-id> --log

# Watch live run
gh run watch
```

---

## Testing the Full CI Pipeline

### Manual Test

1. Create a feature branch
2. Make a small change
3. Push to GitHub
4. Create PR targeting `main`
5. Observe all status checks run
6. Verify branch protection blocks merge if tests fail
7. Fix any issues
8. Verify merge is allowed once all required checks pass

### Automated Test

Use the test branch approach above, then:

```bash
# Force a test failure
echo "def test_fail(): assert False" >> backend/tests/test_ci.py
git add backend/tests/test_ci.py
git commit -m "test: force CI failure"
git push

# Verify PR is blocked

# Fix the failure
git revert HEAD
git push

# Verify PR is now mergeable
```

---

## Success Criteria

Story 3-0 is fully complete when:

- ✅ All 16 files created/modified
- ✅ All 6 acceptance criteria met
- ✅ All CI/CD workflows re-enabled
- ✅ All workflows passing on `main` branch
- ✅ Branch protection configured correctly
- ✅ Required status checks verified
- ✅ At least one successful PR merged with all checks passing

---

## Next Steps

1. **Immediate:** Push current work and verify workflows run
2. **Validation:** Create a test PR to verify status checks
3. **Adjustment:** Update branch protection if status check names differ
4. **Documentation:** Update this file with actual status check names found
5. **Story Completion:** Mark Story 3-0 as DONE once all checks pass

---

## References

- [CI Secrets Checklist](../ci-secrets-checklist.md)
- [Test Design System](../test-design-system.md)
- [Story 3-0](../sprint-artifacts/stories/3-0-test-infrastructure-setup.md)
- [Epic 3 Testing Guide](./testing/epic3-company-location-testing.md)
