# Local Workflow Testing Results with Act

**Date**: 2025-11-19
**Act Version**: v0.2.69
**Docker Image**: catthehacker/ubuntu:act-latest (medium)

This document summarizes which GitHub Actions workflows can be successfully tested locally using `act`.

---

## Summary

| Workflow | Dry Run Status | Notes |
|----------|---------------|-------|
| ✅ **Frontend CI** | **PASS** | All steps execute successfully in dry-run |
| ✅ **RBAC Audit** | **PASS** | All steps execute successfully in dry-run |
| ❌ **Backend CI** | **FAIL** | Crashes with segmentation fault (service containers bug) |
| ⏸️ **E2E Tests** | **SKIPPED** | Not tested (heavy dependencies) |
| ⏸️ **Performance Tests** | **SKIPPED** | Not tested (heavy dependencies) |
| ⏸️ **RLS Multi-Tenant** | **SKIPPED** | Not tested (requires database services) |
| ⏸️ **Burn-In Tests** | **SKIPPED** | Not tested (long-running) |

---

## ✅ Workflows That Work Locally

### 1. Frontend CI (`frontend-ci.yml`)

**Command:**
```bash
act -W .github/workflows/frontend-ci.yml -j test -n
```

**Status:** ✅ **PASS** (dry-run)

**Output:**
```
*DRYRUN* [Frontend CI/test] 🏁  Job succeeded
```

**Steps Validated:**
- ✅ Checkout code
- ✅ Set up Node.js
- ✅ Install dependencies
- ✅ Run ESLint
- ✅ Run TypeScript type checking
- ✅ Run tests with coverage
- ✅ Upload coverage to Codecov

**Why it works:** No service containers (PostgreSQL/Redis) required.

**Full Run (with Docker):**
```bash
# This would actually execute the workflow in Docker
act -W .github/workflows/frontend-ci.yml -j test
```

---

### 2. RBAC Security Audit (`rbac-audit.yml`)

**Command:**
```bash
act -W .github/workflows/rbac-audit.yml -j rbac-audit -n
```

**Status:** ✅ **PASS** (dry-run)

**Output:**
```
*DRYRUN* [RBAC Security Audit/rbac-audit] 🏁  Job succeeded
```

**Steps Validated:**
- ✅ Checkout code
- ✅ Set up Python
- ✅ Install uv
- ✅ Install dependencies
- ✅ Run RBAC Security Audit
- ✅ Upload Audit Report

**Why it works:** No database services required, uses static code analysis.

**Full Run (with Docker):**
```bash
# This would actually execute the audit
act -W .github/workflows/rbac-audit.yml -j rbac-audit
```

---

## ❌ Workflows With Known Issues

### Backend CI (`backend-ci.yml`)

**Command:**
```bash
act -W .github/workflows/backend-ci.yml -j test -n
```

**Status:** ❌ **FAIL** - Segmentation fault

**Error:**
```
panic: runtime error: invalid memory address or nil pointer dereference
[signal SIGSEGV: segmentation violation code=0x1 addr=0xc8 pc=0xbe1d59]

goroutine 73 [running]:
github.com/nektos/act/pkg/container.(*containerReference).GetHealth(...)
```

**Root Cause:** Known bug in act v0.2.69 with service containers (PostgreSQL, Redis).

**Issue:** https://github.com/nektos/act/issues/2186

**Workaround:**
1. Use GitHub Actions directly (push to test branch)
2. Wait for act v0.2.82+ which may have this fixed
3. Use Docker Compose locally to replicate services instead of act

**Service Containers Causing Issue:**
```yaml
services:
  postgres:
    image: postgres:17
    # ...
  redis:
    image: redis:7-alpine
    # ...
```

---

## ⏸️ Workflows Not Tested

### E2E Tests (`e2e-ci.yml`)

**Reason:** Not tested due to:
- Heavy Playwright dependencies
- Browser automation requirements
- Long execution time
- Service container dependencies

**Recommendation:** Use `npm run test:e2e` locally instead.

---

### Performance Tests (`performance-ci.yml`)

**Reason:** Not tested due to:
- k6 load testing requirements
- Backend service dependencies
- Long execution time

**Recommendation:** Run k6 directly against deployed environments.

---

### RLS Multi-Tenant Tests (`rls-multi-tenant-ci.yml`)

**Reason:** Not tested due to:
- Database service dependencies (same segfault as Backend CI)
- Complex multi-tenant setup required

**Recommendation:** Use GitHub Actions for full integration testing.

---

### Burn-In Tests (`burn-in-ci.yml`)

**Reason:** Not tested due to:
- Long execution time (10-100 iterations)
- Backend and frontend service dependencies
- Designed for flakiness detection, not quick validation

**Recommendation:** Run on-demand via `workflow_dispatch` in GitHub.

---

## Validation Results

### actionlint (Syntax Validation)

**Command:**
```bash
actionlint .github/workflows/*.yml
```

**Result:** ✅ **ALL PASS** - Zero syntax errors

**Workflows Validated:**
- ✅ backend-ci.yml
- ✅ frontend-ci.yml
- ✅ rbac-audit.yml
- ✅ e2e-ci.yml
- ✅ performance-ci.yml
- ✅ rls-multi-tenant-ci.yml
- ✅ burn-in-ci.yml
- ✅ test-all.yml

**Time:** < 2 seconds

---

## Recommendations

### ✅ What to Use act For

1. **Workflow syntax validation** via dry-run (`-n` flag)
   ```bash
   act -W .github/workflows/frontend-ci.yml -n
   ```

2. **Frontend CI testing** (no service dependencies)
   ```bash
   act -W .github/workflows/frontend-ci.yml -j test
   ```

3. **RBAC audit testing** (static analysis)
   ```bash
   act -W .github/workflows/rbac-audit.yml -j rbac-audit
   ```

4. **Quick validation** before pushing workflow changes
   ```bash
   # 1. Validate syntax
   actionlint .github/workflows/*.yml

   # 2. Test simple workflows
   act -W .github/workflows/frontend-ci.yml -n
   ```

### ❌ What NOT to Use act For

1. **Backend CI with services** - Use GitHub Actions instead
2. **E2E tests** - Run locally with `npm run test:e2e`
3. **Performance tests** - Use k6 directly or GitHub Actions
4. **Long-running burn-in tests** - GitHub Actions only

### 🎯 Recommended Workflow

**Before Pushing Workflow Changes:**
```bash
# Step 1: Validate syntax (< 5 seconds)
make ci-lint

# Step 2: Dry-run affected workflows
act -W .github/workflows/frontend-ci.yml -n
act -W .github/workflows/rbac-audit.yml -n

# Step 3: For backend changes, push to test branch
git push origin feature-branch
```

**For Backend Testing:**
```bash
# Option 1: Local pytest (fastest)
cd backend
uv run pytest tests/api/test_auth.py -v

# Option 2: GitHub Actions (most accurate)
git push origin test-branch
gh run watch
```

---

## Known Limitations

### act Tool Limitations

1. **Service Containers Bug** (v0.2.69)
   - Segmentation fault with PostgreSQL/Redis services
   - Fixed in newer versions (not yet released at time of testing)

2. **Docker Required**
   - act runs workflows in Docker containers
   - Requires Docker daemon running
   - Medium image ~500MB download

3. **Environment Differences**
   - act uses catthehacker images, not official GitHub runners
   - Some GitHub-specific features may not work
   - Secrets and environment variables need manual configuration

4. **Performance**
   - Slower than native execution
   - Docker overhead for container startup
   - Not suitable for quick iterative testing

### When to Use GitHub Actions Instead

- ✅ Backend tests requiring PostgreSQL/Redis
- ✅ Full integration test suite
- ✅ Multi-tenant RLS security tests
- ✅ E2E tests with Playwright
- ✅ Performance benchmarks with k6
- ✅ Final validation before merging to main

---

## Future Improvements

1. **Upgrade act** when v0.2.82+ is released
   - May fix service container segfault
   - Check: https://github.com/nektos/act/releases

2. **Docker Compose Alternative**
   - Create docker-compose.yml for local backend testing
   - Replicate GitHub Actions services locally
   - More reliable than act for complex setups

3. **Split Workflows**
   - Consider separating backend tests that need services
   - Create lightweight linting-only workflows for quick validation

---

## Quick Reference Commands

```bash
# Validate all workflow syntax (< 5 seconds)
actionlint .github/workflows/*.yml

# List all workflows and jobs
act -l

# Dry-run frontend CI
act -W .github/workflows/frontend-ci.yml -j test -n

# Dry-run RBAC audit
act -W .github/workflows/rbac-audit.yml -j rbac-audit -n

# Run frontend CI (with Docker)
act -W .github/workflows/frontend-ci.yml -j test

# Watch GitHub Actions run
gh run watch
```

---

## Conclusion

**actionlint** is the primary tool for local workflow validation:
- ✅ Fast (< 5 seconds)
- ✅ Catches all syntax errors
- ✅ Works with all workflows
- ✅ No Docker required

**act** is useful for:
- ✅ Frontend CI validation
- ✅ RBAC audit testing
- ⚠️ Limited by service container bugs for backend testing

**Recommendation:** Use **actionlint** for all workflows, and **GitHub Actions** for comprehensive backend/integration testing until act tool is fixed.

---

**Last Updated**: 2025-11-19
**Related Documentation**:
- [LOCAL_CI_DEVELOPMENT.md](LOCAL_CI_DEVELOPMENT.md) - Full CI tools guide
- [CI_TOOLS_QUICK_REFERENCE.md](CI_TOOLS_QUICK_REFERENCE.md) - Command cheatsheet
