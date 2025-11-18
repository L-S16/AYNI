# System-Level Test Design - MasMeCrece

**Generated**: 2025-11-18
**Architect**: Murat (Master Test Architect)
**Phase**: Solutioning (Phase 3)
**Purpose**: System-level testability assessment before implementation

---

## Executive Summary

This document provides a comprehensive testability assessment of the MasMeCrece architecture, identifying testing strategies, risks, and recommendations for the implementation phase. The system demonstrates **strong testability** with well-defined boundaries, comprehensive testing frameworks, and clear performance targets.

**Overall Assessment**: **PASS with CONCERNS**
- ✅ **Controllability**: PASS - Strong dependency injection, mockable interfaces, test data factories
- ✅ **Observability**: PASS - Structured logging, metrics, distributed tracing
- ⚠️ **Reliability**: CONCERNS - Multi-tenant isolation complexity, async testing challenges

---

## 1. Testability Assessment

### 1.1 Controllability: **PASS** ✅

**Strengths:**
- **Dependency Injection**: FastAPI's dependency injection enables easy mocking of services
- **Database Control**: Alembic migrations + test fixtures provide deterministic state
- **RLS Context Control**: `set_config('app.current_tenant')` enables tenant isolation testing
- **External Service Mocking**: Redis/Celery can be replaced with test doubles
- **Feature Flags**: Environment-based configuration allows test scenario control
- **CSV Test Data**: gabeda_core accepts test CSV files with controllable formats

**Evidence:**
```python
# Example from architecture: Injectable dependencies
async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session

# RLS context control for testing
await db.execute("SELECT set_config('app.current_tenant', :tenant_id, false)", {"tenant_id": "123"})
```

**Recommendations:**
- Implement test data factories using Factory Boy or Pytest factories
- Create CSV test file generator for various Chilean/US format combinations
- Build RLS context manager for automatic tenant switching in tests

### 1.2 Observability: **PASS** ✅

**Strengths:**
- **Structured Logging**: JSON logs with tenant_id, user_id, request_id tracing
- **Metrics Collection**: Prometheus metrics for API latency, CSV processing time
- **Error Tracking**: Sentry integration for production error monitoring
- **Health Endpoints**: `/health` endpoint for readiness checks
- **Audit Logging**: All cross-tenant attempts logged for security audit
- **Performance Monitoring**: Datadog/NewRelic alerts for SLO violations

**Evidence:**
```python
# Structured logging example from architecture
logger.info("CSV processing started", extra={
    "tenant_id": tenant_id,
    "user_id": user_id,
    "file_size": file_size,
    "request_id": request_id
})
```

**Recommendations:**
- Implement distributed tracing with OpenTelemetry
- Add synthetic monitoring for critical user journeys
- Create dashboard for test execution metrics

### 1.3 Reliability: **CONCERNS** ⚠️

**Concerns:**
- **Multi-Tenant Complexity**: RLS requires careful context management in every test
- **Async Testing**: pytest-asyncio complexity with database transactions
- **Background Jobs**: Celery task testing requires special fixtures
- **Network Dependencies**: External services (SendGrid, Stripe) need reliable mocks
- **State Pollution**: Parallel test execution risks with shared PostgreSQL

**Mitigation Strategies:**
```python
# Recommended test fixture pattern
@pytest.fixture
async def tenant_context(db_session):
    """Automatically set and cleanup tenant context"""
    tenant_id = str(uuid4())
    await db_session.execute(f"SELECT set_config('app.current_tenant', '{tenant_id}', false)")
    yield tenant_id
    # Cleanup happens automatically with transaction rollback
```

**Recommendations:**
- Implement transaction-based test isolation with automatic rollback
- Create Celery test fixtures that use eager execution
- Build mock services for external dependencies
- Use testcontainers for isolated PostgreSQL instances

---

## 2. Architecturally Significant Requirements (ASRs)

Requirements that drive architecture decisions and pose testability challenges:

### 2.1 Multi-Tenant Data Isolation (Critical)

**Requirement**: Complete data isolation between tenants at code + database level
**Risk Score**: **9** (Probability: 3 × Impact: 3) - **CRITICAL**
**Testing Challenge**: Every database operation must respect RLS policies

**Test Strategy:**
- Create cross-tenant penetration tests
- Validate RLS policies with multiple tenant contexts
- Audit log verification for unauthorized attempts
- Performance testing with 1000+ tenants

### 2.2 CSV Processing Performance (High)

**Requirement**: Process 100K transactions in <30 seconds
**Risk Score**: **6** (Probability: 2 × Impact: 3) - **HIGH**
**Testing Challenge**: Large dataset generation and timing validation

**Test Strategy:**
- Generate test CSVs with various Chilean/US formats
- Use pytest-benchmark for performance regression testing
- Test batch size optimization (1000 rows/batch)
- Validate memory usage during processing

### 2.3 Dashboard Load Performance (High)

**Requirement**: Annual dashboard loads in <2 seconds (p95)
**Risk Score**: **6** (Probability: 2 × Impact: 3) - **HIGH**
**Testing Challenge**: Realistic data volumes and aggregation testing

**Test Strategy:**
- Load testing with k6 (1000 concurrent users)
- Pre-aggregation validation with time-series data
- Cache hit/miss ratio monitoring
- CDN effectiveness testing

### 2.4 Cross-Tenant Benchmarking Privacy (Critical)

**Requirement**: k-anonymity (k=10) for sector averages
**Risk Score**: **9** (Probability: 3 × Impact: 3) - **CRITICAL**
**Testing Challenge**: Reverse-engineering resistance validation

**Test Strategy:**
- Create de-anonymization attack tests
- Validate k=10 enforcement logic
- Test sector calculation with <10 companies
- Privacy preservation across aggregation levels

### 2.5 Authentication & Authorization (High)

**Requirement**: JWT-based auth with 4-tier RBAC
**Risk Score**: **6** (Probability: 2 × Impact: 3) - **HIGH**
**Testing Challenge**: Token manipulation and role enforcement

**Test Strategy:**
- JWT token tampering tests
- Role-based access matrix validation
- Token refresh flow testing
- Rate limiting effectiveness (5 attempts/15 min)

---

## 3. Test Levels Strategy

Based on the architecture analysis, recommended test distribution:

### 3.1 Test Pyramid Distribution

```
┌─────────────────────┐
│    E2E Tests (10%)  │  Critical paths only
├─────────────────────┤
│ Integration (30%)   │  API contracts, DB ops
├─────────────────────┤
│   Unit Tests (60%)  │  Business logic, validation
└─────────────────────┘
```

**Rationale:**
- **60% Unit Tests**: Heavy business logic (CSV validation, aggregations, calculations)
- **30% Integration**: Critical API contracts and RLS validation
- **10% E2E**: Critical user journeys with Playwright

### 3.2 Technology Mapping

| Test Level | Backend | Frontend | Tools |
|------------|---------|----------|-------|
| **Unit** | pytest, pytest-asyncio | Vitest, @testing-library | Factory Boy, Faker |
| **Integration** | pytest + TestClient | React Query tests | Docker, testcontainers |
| **E2E** | - | Playwright + Chrome | Playwright, k6 |
| **Performance** | pytest-benchmark | - | k6, locust |
| **Security** | - | - | OWASP ZAP, sqlmap |

### 3.3 Test Environment Requirements

**Local Development:**
- Docker Compose with PostgreSQL 17.5, Redis 7
- Isolated test database with RLS enabled
- Mock external services (SendGrid, Stripe)

**CI/CD Pipeline:**
- GitHub Actions with matrix testing
- Parallel execution with 4+ workers
- Test sharding for E2E tests
- Coverage reporting to codecov

**Staging Environment:**
- Railway deployment for integration testing
- Synthetic data generation
- Performance baseline establishment

---

## 4. NFR Testing Approach

### 4.1 Security Testing

**Approach:** Defense-in-depth with automated security tests

| Requirement | Test Method | Tools | Target |
|-------------|-------------|-------|--------|
| Multi-tenant isolation | RLS penetration tests | pytest + custom fixtures | 100% isolation |
| Authentication | Token manipulation | pytest + httpx | No bypass possible |
| Authorization | RBAC matrix validation | Playwright E2E | 100% enforcement |
| Input validation | Fuzzing, injection | OWASP ZAP | No vulnerabilities |
| Rate limiting | Threshold testing | k6 | 5/15min enforced |

**Test Example:**
```python
async def test_rls_isolation():
    # Create two tenants
    tenant_a = await create_company("Tenant A")
    tenant_b = await create_company("Tenant B")

    # Set context to Tenant A
    await db.execute(f"SELECT set_config('app.current_tenant', '{tenant_a.id}', false)")

    # Try to access Tenant B data
    result = await db.execute("SELECT * FROM companies WHERE id = :id", {"id": tenant_b.id})

    # Should return empty (RLS blocks access)
    assert len(result.fetchall()) == 0
```

### 4.2 Performance Testing

**Approach:** Continuous performance regression testing with k6

| Requirement | SLO Target | Test Method | Frequency |
|-------------|------------|-------------|-----------|
| Dashboard load | <2s p95 | k6 browser test | Every PR |
| API response | <500ms p95 | k6 API test | Every PR |
| CSV processing | 100K in 30s | pytest-benchmark | Nightly |
| Aggregation | 1M in 5min | Load test | Weekly |
| Concurrent users | 1000 | k6 stress test | Pre-release |

**k6 Test Script:**
```javascript
import http from 'k6/http';
import { check } from 'k6';

export let options = {
  stages: [
    { duration: '2m', target: 100 },
    { duration: '5m', target: 1000 },
    { duration: '2m', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<2000'], // 95% of requests under 2s
    http_req_failed: ['rate<0.01'],    // Error rate under 1%
  },
};

export default function () {
  let response = http.get('https://api.masmecrece.com/dashboard/annual');
  check(response, {
    'status is 200': (r) => r.status === 200,
    'response time < 2s': (r) => r.timings.duration < 2000,
  });
}
```

### 4.3 Reliability Testing

**Approach:** Chaos engineering and failure injection

| Scenario | Test Method | Validation |
|----------|-------------|------------|
| Database failure | Kill PostgreSQL container | Graceful degradation |
| Redis failure | Disconnect Redis | Fallback to database |
| Celery failure | Stop workers | Queue persistence |
| Network latency | tc/netem injection | Timeout handling |
| Disk full | Fill /tmp | Error messages |

### 4.4 Maintainability Testing

**Approach:** Automated quality gates in CI

| Metric | Target | Tool | Gate |
|--------|--------|------|------|
| Code coverage | >80% | pytest-cov | Required |
| Duplication | <5% | jscpd | Required |
| Complexity | <10 | radon | Warning |
| Dependencies | No critical | npm audit | Required |
| Type coverage | 100% | mypy/tsc | Required |

---

## 5. Test Environment Requirements

### 5.1 Infrastructure Needs

**Local Development:**
```yaml
# docker-compose.test.yml
services:
  test-db:
    image: postgres:17.5
    environment:
      POSTGRES_DB: test_masmecrece
      POSTGRES_USER: test_user
    ports:
      - "5433:5432"

  test-redis:
    image: redis:7-alpine
    ports:
      - "6380:6379"
```

**CI Pipeline:**
```yaml
# .github/workflows/test.yml
test:
  runs-on: ubuntu-latest
  services:
    postgres:
      image: postgres:17.5
      options: >-
        --health-cmd pg_isready
        --health-interval 10s
  strategy:
    matrix:
      shard: [1, 2, 3, 4]
  steps:
    - run: pytest --shard-id=${{ matrix.shard }} --shard-total=4
```

### 5.2 Test Data Requirements

**Synthetic Data Generation:**
- 10 Chilean companies with RUT validation
- 100K transactions per company
- 12 months historical data
- Multiple Chilean POS formats
- Sector distribution for benchmarking

**Test Fixtures:**
```python
@pytest.fixture
async def sample_company():
    """Create company with Chilean RUT"""
    return await CompanyFactory.create(
        rut=generate_valid_rut(),
        name=faker.company(),
        sector="restaurant",
        country="CL"
    )

@pytest.fixture
async def csv_file_chilean():
    """Generate CSV with Chilean format"""
    return generate_csv(
        rows=1000,
        date_format="DD/MM/YYYY",
        number_format="1.234,56",
        currency="CLP"
    )
```

---

## 6. Testability Concerns & Recommendations

### 6.1 Critical Concerns

| Concern | Impact | Recommendation | Priority |
|---------|--------|----------------|----------|
| RLS complexity | Test reliability | Implement RLS test framework | **HIGH** |
| Async testing | Flaky tests | Use pytest-asyncio best practices | **HIGH** |
| External dependencies | Test isolation | Build comprehensive mocks | **MEDIUM** |
| Performance targets | False positives | Establish baselines early | **HIGH** |
| Multi-tenant state | Parallel failures | Transaction isolation | **HIGH** |

### 6.2 Recommendations for Sprint 0

**Testing Infrastructure Setup (Story 3-0):**

1. **Test Framework Setup**
   ```bash
   # Backend
   pip install pytest pytest-asyncio pytest-benchmark pytest-cov httpx factory-boy faker

   # Frontend
   npm install -D vitest @testing-library/react @playwright/test
   ```

2. **RLS Test Utilities**
   ```python
   # tests/utils/rls.py
   class RLSTestContext:
       async def set_tenant(self, tenant_id):
           await self.db.execute(f"SELECT set_config('app.current_tenant', '{tenant_id}', false)")

       async def clear_tenant(self):
           await self.db.execute("SELECT set_config('app.current_tenant', '', false)")
   ```

3. **Performance Baseline**
   - Run k6 tests against current implementation
   - Establish p50, p95, p99 baselines
   - Set up Prometheus + Grafana dashboards

4. **CI/CD Pipeline**
   - GitHub Actions with parallel test execution
   - Coverage reporting to codecov
   - Performance regression detection
   - Security scanning with OWASP

5. **Mock Service Layer**
   - SendGrid mock for email testing
   - Stripe mock for payment testing
   - Chilean POS format simulators

### 6.3 Test Execution Strategy

**Continuous Testing:**
```mermaid
graph LR
    A[Commit] --> B[Unit Tests<br/>~2 min]
    B --> C[Integration Tests<br/>~5 min]
    C --> D[E2E Smoke Tests<br/>~3 min]
    D --> E{Merge to main?}
    E -->|Yes| F[Full E2E Suite<br/>~15 min]
    E -->|No| G[Done]
    F --> H[Performance Tests<br/>~10 min]
    H --> I[Security Scan<br/>~20 min]
```

**Test Stages:**
1. **PR Tests** (10 min): Unit + Integration + Smoke E2E
2. **Main Branch** (30 min): Full E2E + Performance baseline
3. **Nightly** (2 hours): Full regression + Security scan
4. **Pre-release** (4 hours): Load test + Chaos engineering

---

## 7. Quality Gate Criteria

### 7.1 Mandatory Gates (BLOCKING)

| Gate | Criteria | Evidence |
|------|----------|----------|
| **Security** | No critical vulnerabilities | OWASP scan clean |
| **Multi-tenant** | 100% RLS isolation | Penetration tests pass |
| **Performance** | Dashboard <2s p95 | k6 test results |
| **Reliability** | Graceful degradation | Chaos tests pass |
| **Coverage** | >80% critical paths | Coverage report |

### 7.2 Recommended Gates

| Gate | Criteria | Evidence |
|------|----------|----------|
| **Maintainability** | <5% duplication | jscpd report |
| **Accessibility** | WCAG 2.1 AA | axe-core scan |
| **Browser Support** | All target browsers | Playwright matrix |
| **Localization** | 100% translated | i18n coverage |

---

## 8. Risk Summary

### 8.1 High-Risk Areas Requiring Special Attention

| Risk | Score | Category | Mitigation | Owner |
|------|-------|----------|------------|-------|
| Multi-tenant data leak | 9 | SEC | RLS penetration testing | Security Team |
| k-anonymity breach | 9 | DATA | Privacy attack testing | Data Team |
| Performance degradation | 6 | PERF | Continuous benchmarking | Platform Team |
| CSV processing timeout | 6 | PERF | Load testing with 1M rows | Backend Team |
| Auth bypass | 6 | SEC | Token manipulation tests | Security Team |

### 8.2 Test Coverage Requirements by Risk

**Critical Risks (Score 9):**
- 100% test coverage required
- Dedicated security review
- Penetration testing mandatory

**High Risks (Score 6-8):**
- 90% test coverage required
- Performance benchmarks established
- Monitoring alerts configured

**Medium Risks (Score 4-5):**
- 70% test coverage acceptable
- Basic integration tests
- Manual testing acceptable

---

## 9. Recommendations for Implementation Phase

### 9.1 Epic 3: Test Infrastructure Setup

**Priority Actions:**

1. **Create Story 3-0: Test Infrastructure Setup**
   - Install test frameworks and dependencies
   - Configure RLS test utilities
   - Set up performance baselines
   - Create mock service layer

2. **Enhance CONTRIBUTING.md**
   - Add test-first development guidelines
   - Document RLS testing patterns
   - Include async testing best practices
   - Define coverage requirements

3. **Implement Test Data Factories**
   - Chilean company generator with valid RUTs
   - CSV format generators (Chilean/US)
   - Multi-tenant test scenarios
   - Sector benchmark test data

### 9.2 Test Automation Priorities

**Sprint 1 (Foundation):**
- RLS isolation test suite
- Authentication flow E2E tests
- Performance baseline establishment

**Sprint 2 (Critical Paths):**
- CSV upload and validation tests
- Dashboard load performance tests
- Multi-tenant switching tests

**Sprint 3 (Comprehensive):**
- Cross-tenant benchmarking tests
- Complete RBAC matrix validation
- Chaos engineering scenarios

### 9.3 Monitoring & Observability

**Test Metrics Dashboard:**
- Test execution time trends
- Flakiness rate by test
- Coverage trends
- Performance regression detection
- Failed test root cause analysis

---

## Summary

The MasMeCrece architecture demonstrates **strong testability** with:

✅ **Strengths:**
- Well-defined component boundaries
- Comprehensive testing framework selection
- Clear performance targets with measurable SLOs
- Strong observability with structured logging
- Explicit security requirements

⚠️ **Concerns to Address:**
- Multi-tenant RLS complexity requires dedicated test framework
- Async testing patterns need careful implementation
- External service dependencies need reliable mocks
- Performance baselines must be established early

**Overall Recommendation:** **PROCEED TO IMPLEMENTATION** with the following conditions:
1. Implement Story 3-0 (Test Infrastructure) as first priority in Epic 3
2. Establish performance baselines before feature development
3. Create RLS test framework with automatic tenant context management
4. Build comprehensive mock layer for external services

**Next Steps:**
1. Review this assessment with the team
2. Create Story 3-0 with test infrastructure requirements
3. Update CONTRIBUTING.md with testing guidelines
4. Begin Epic 3 implementation with test-first approach

---

*Generated by Test Architect (tea) - Master Test Architect*
*Framework: BMad Method v6.0*
*Knowledge Base: System-Level Testability Review*
