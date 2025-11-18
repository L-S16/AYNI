# CI/CD Pipeline Documentation

**Generated**: 2025-11-18
**Platform**: GitHub Actions
**Project**: MasMeCrece

---

## Overview

This document describes the comprehensive CI/CD pipeline for MasMeCrece, implementing the test strategy defined in [test-design-system.md](./test-design-system.md). The pipeline ensures code quality, security, and performance through automated testing at multiple levels.

---

## Pipeline Architecture

### Test Pyramid Implementation

```
┌─────────────────────┐
│    E2E Tests (10%)  │  Playwright - Critical paths only
├─────────────────────┤
│ Integration (30%)   │  API contracts, RLS, DB operations
├─────────────────────┤
│   Unit Tests (60%)  │  Business logic, validation, calculations
└─────────────────────┘
```

### Workflow Files

| Workflow | File | Purpose | Triggers |
|----------|------|---------|----------|
| Backend Tests | `backend-ci.yml` | Python unit/integration tests | Push, PR |
| Frontend Tests | `frontend-ci.yml` | TypeScript/React tests | Push, PR |
| E2E Tests | `e2e-ci.yml` | Playwright browser tests | Push, PR, Nightly |
| Performance | `performance-ci.yml` | k6 load testing | Push to main, PR, Nightly |
| RLS Security | `rls-multi-tenant-ci.yml` | Multi-tenant isolation | Push, PR, Daily |
| RBAC Audit | `rbac-audit.yml` | Role-based access audit | Push, PR |
| Burn-In | `burn-in-ci.yml` | Flakiness detection | PR to main, Weekly |
| Comprehensive | `test-all.yml` | Orchestrates all tests | Push to main, PR |

---

## Test Execution Strategy

### 1. Pull Request Tests (Required to Pass)

**Execution Time**: ~15-20 minutes

- ✅ Backend unit/integration tests
- ✅ Frontend unit tests
- ✅ RBAC audit (warning mode)
- ✅ E2E smoke tests (critical paths)
- ✅ RLS isolation tests
- ⚠️ Performance tests (recommended)

### 2. Main Branch Tests

**Execution Time**: ~45 minutes

All PR tests plus:
- Full E2E test suite (all browsers)
- Performance load testing
- Burn-in loop (10 iterations)

### 3. Nightly Tests

**Execution Time**: ~2 hours

- Full regression suite
- Performance stress testing
- Security scanning
- Accessibility testing

---

## Workflow Details

### E2E Tests (Playwright)

**File**: `.github/workflows/e2e-ci.yml`

**Features:**
- Browser matrix: Chromium, Firefox, WebKit
- Test sharding: 4 parallel shards
- Critical path coverage:
  - Login/authentication flow
  - Dashboard loading
  - CSV upload and processing
  - Multi-tenant switching
  - RBAC enforcement
- Accessibility testing (WCAG 2.1 AA)

**Configuration:**
```yaml
strategy:
  matrix:
    browser: [chromium, firefox, webkit]
    shard: [1, 2, 3, 4]
```

### Performance Tests (k6)

**File**: `.github/workflows/performance-ci.yml`

**Test Types:**
- **Smoke**: Basic functionality (10 VUs, 30s)
- **Load**: Expected load (1000 VUs, 5m)
- **Stress**: Breaking point (2000 VUs, 10m)
- **Spike**: Sudden traffic (100→2000→100 VUs)
- **Soak**: Memory leaks (500 VUs, 60m)

**SLO Targets:**
```javascript
thresholds: {
  http_req_duration: ['p(95)<2000'], // Dashboard <2s
  http_req_failed: ['rate<0.01'],    // Error rate <1%
}
```

### RLS Security Tests

**File**: `.github/workflows/rls-multi-tenant-ci.yml`

**Coverage:**
- Company isolation verification
- Transaction data isolation
- Cross-tenant operation blocking
- SQL injection prevention
- API endpoint enforcement
- Context switching validation

**Test Example:**
```python
# Set context to Company A
await db.execute(
    text("SELECT set_config('app.current_tenant', :tenant, false)"),
    {"tenant": str(company_a.id)}
)
# Verify Company B data is not accessible
```

### Burn-In Tests (Flakiness Detection)

**File**: `.github/workflows/burn-in-ci.yml`

**Strategy:**
- Run tests 10 times (configurable)
- Detect intermittent failures
- Generate flakiness report
- Block merge if flaky tests detected

**Iterations:**
- PR to main: 10 iterations
- Weekly scheduled: 25 iterations
- Manual trigger: 3-100 iterations

---

## Quality Gates

### Mandatory (Blocking)

| Gate | Criteria | Implementation |
|------|----------|----------------|
| Security | No critical vulnerabilities | RBAC audit, RLS tests |
| Multi-tenant | 100% isolation | RLS penetration tests |
| Performance | Dashboard <2s p95 | k6 thresholds |
| Coverage | >80% critical paths | Codecov integration |

### Recommended (Non-blocking)

| Gate | Criteria | Implementation |
|------|----------|----------------|
| Maintainability | <5% duplication | ESLint, Ruff |
| Accessibility | WCAG 2.1 AA | Playwright + axe-core |
| Browser Support | 3 major browsers | Browser matrix testing |

---

## Parallel Execution & Sharding

### Test Sharding Strategy

```yaml
# 4-way parallel execution
strategy:
  matrix:
    shard: [1, 2, 3, 4]

# Shard assignment
- Shard 1: Critical paths (login, dashboard)
- Shard 2: RBAC matrix validation
- Shard 3: Multi-tenant isolation
- Shard 4: Data processing (CSV, aggregation)
```

### Performance Impact

- Sequential execution: ~120 minutes
- With sharding (4x): ~30 minutes
- **Speedup: 4x faster**

---

## Caching Strategy

### Dependency Caching

```yaml
# Python dependencies
- uses: actions/cache@v4
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-pip-${{ hashFiles('requirements*.txt') }}

# Node dependencies
- uses: actions/cache@v4
  with:
    path: ~/.npm
    key: ${{ runner.os }}-node-${{ hashFiles('package-lock.json') }}

# Playwright browsers
- uses: actions/cache@v4
  with:
    path: ~/.cache/ms-playwright
    key: ${{ runner.os }}-playwright-${{ hashFiles('package-lock.json') }}
```

**Cache Impact:**
- First run: ~5 minutes setup
- Cached runs: ~30 seconds setup
- **Savings: 4.5 minutes per run**

---

## Artifact Collection

### Failure-Only Artifacts

Artifacts are only uploaded on test failure to save storage:

```yaml
- name: Upload test results
  if: failure()
  uses: actions/upload-artifact@v4
  with:
    name: test-results-${{ matrix.shard }}
    path: |
      test-results/
      playwright-report/
    retention-days: 30
```

### Artifact Types

| Type | Size | Purpose |
|------|------|---------|
| Playwright traces | 5-10 MB | Full interaction replay |
| Screenshots | 100-500 KB | Visual evidence |
| Videos | 2-5 MB | Test execution recording |
| HTML reports | 1-2 MB | Detailed results |
| k6 results | 500 KB | Performance metrics |

---

## Running Tests Locally

### Mirror CI Environment

```bash
# Run all tests as CI would
./scripts/ci-local.sh

# Run specific test suite
npm run test:e2e          # Frontend E2E
pytest tests/             # Backend tests
k6 run k6-tests/dashboard-load.js  # Performance

# Run burn-in locally (3 iterations)
./scripts/burn-in-local.sh
```

### Docker Compose for Testing

```bash
# Start test environment
docker-compose -f docker-compose.test.yml up -d

# Run tests against containers
pytest --docker tests/

# Cleanup
docker-compose -f docker-compose.test.yml down -v
```

---

## Secrets Configuration

### Required Secrets

Add these in GitHub repository settings:

| Secret | Purpose | Required |
|--------|---------|----------|
| `CODECOV_TOKEN` | Coverage reporting | ✅ Yes |
| `K6_CLOUD_TOKEN` | k6 cloud results | ⚠️ Optional |
| `SLACK_WEBHOOK` | Failure notifications | ⚠️ Optional |

### Environment Variables

Set in workflow files:

```yaml
env:
  DATABASE_URL: postgresql://masmecrece:masmecrece@localhost:5432/test_masmecrece
  REDIS_URL: redis://localhost:6379
  JWT_SECRET_KEY: test-secret-key-for-ci
  ENVIRONMENT: test
```

---

## Monitoring & Alerts

### GitHub Status Badges

Add to README.md:

```markdown
![Backend Tests](https://github.com/Brownbull/ayni/workflows/Backend%20Tests/badge.svg)
![Frontend Tests](https://github.com/Brownbull/ayni/workflows/Frontend%20Tests/badge.svg)
![E2E Tests](https://github.com/Brownbull/ayni/workflows/E2E%20Tests/badge.svg)
```

### PR Comments

Automated comments on every PR with:
- Test results summary
- Quality gate status
- Coverage changes
- Performance impact

### Failure Notifications

Optional Slack/Discord notifications:

```yaml
- name: Notify on failure
  if: failure()
  uses: 8398a7/action-slack@v3
  with:
    status: ${{ job.status }}
    webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| Flaky E2E tests | Check burn-in results, add retries or waits |
| Slow CI runs | Check caching, increase parallelism |
| RLS tests failing | Verify database migrations, check context setting |
| Performance regression | Compare with baseline, check for N+1 queries |

### Debugging Failed CI Runs

1. **Check workflow logs**: Click on failed job in GitHub Actions
2. **Download artifacts**: Get traces, screenshots, reports
3. **Run locally**: Use `./scripts/ci-local.sh` to reproduce
4. **Check specific test**: `pytest tests/failing_test.py -vvs`

### Analyzing Flaky Tests

```bash
# Check burn-in results
cat burn-in-results/flaky-tests.json

# Run single test repeatedly
pytest tests/flaky_test.py --count=10

# Add debugging
PWDEBUG=1 npx playwright test failing.spec.ts
```

---

## Best Practices

### 1. Test First Development

- Write tests before implementation
- Ensure tests fail initially (red)
- Implement until tests pass (green)
- Refactor with confidence

### 2. Fail Fast

- Run fastest tests first
- Use `fail-fast: false` for complete results
- Short timeouts to catch hanging tests

### 3. Deterministic Tests

- No hard-coded waits
- Use proper assertions
- Mock external services
- Clean up test data

### 4. Parallel Safety

- Tests must be independent
- Use unique test data (faker)
- Proper transaction isolation
- No shared state

---

## Maintenance

### Weekly Tasks

- Review flaky test report from burn-in
- Check performance baseline trends
- Update browser versions
- Review and merge Dependabot PRs

### Monthly Tasks

- Analyze test execution times
- Optimize slow tests
- Review artifact storage usage
- Update test documentation

### Quarterly Tasks

- Review and update quality gates
- Benchmark against industry standards
- Plan test infrastructure improvements
- Security audit of CI configuration

---

## References

- [Test Design System](./test-design-system.md)
- [GitHub Actions Documentation](https://docs.github.com/actions)
- [k6 Documentation](https://k6.io/docs/)
- [Playwright Documentation](https://playwright.dev/docs)
- [pytest Documentation](https://docs.pytest.org/)

---

*Generated by Test Architect (tea) - CI/CD Pipeline Scaffold*
*Based on BMad Method v6.0 Test Architecture Framework*
