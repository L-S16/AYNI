# Sprint Change Proposal: gabeda_core Integration

**Date:** 2025-12-02
**Author:** Gabe (via correct-course workflow)
**Status:** APPROVED
**Scope Classification:** Moderate

---

## 1. Issue Summary

### Problem Statement
During implementation of **Story 4-6 (Multi-Temporal Aggregation Pipeline)**, it was discovered that the aggregation logic was aggregating directly from raw CSV transaction data. However, the correct data flow requires an **enrichment step** before aggregation can produce meaningful business metrics.

### Context
- **Triggering Story:** 4-6-multi-temporal-aggregation-pipeline-the-moat
- **Discovery Date:** 2025-12-02
- **Issue Type:** Technical limitation - missing data enrichment pipeline

### Evidence
1. An existing feature engine (`gabeda_core`) already handles the full enrichment pipeline
2. The engine was previously tested in Jupyter notebooks and produced working business insights
3. Story 4-6 aggregation code was already disabled as a temporary measure
4. The architecture documents already reference `gabeda_core` as a dependency (ADR-005)

---

## 2. Impact Analysis

### Epic Impact

| Epic | Impact Level | Description |
|------|--------------|-------------|
| **Epic 4** | LOW | Core CSV upload complete; aggregation stories blocked |
| **Epic 4.5** | NEW | Created to integrate gabeda_core |
| **Epic 5** | MEDIUM | Dashboards depend on aggregated data - delayed until 4.5 complete |
| **Epic 6** | MEDIUM | Performance Index needs enriched data |
| **Epic 7+** | LOW | No immediate impact |

### Story Impact

| Story | Current Status | New Status | Notes |
|-------|----------------|------------|-------|
| 4-6 | blocked | blocked-by-4.5-6 | Code preserved, will re-enable |
| 4-6-1 | draft | blocked-by-4.5-6 | Depends on 4-6 |
| 4-7 | drafted | drafted | Can proceed independently (file retention) |

### Artifact Updates Required

| Artifact | Change Type | Priority |
|----------|-------------|----------|
| sprint-status.yaml | Add Epic 4.5, update 4-6 status | HIGH |
| architecture.md | Update gabeda_core references | MEDIUM |
| Story 4-6 doc | Update course correction section | MEDIUM |
| backend/pyproject.toml | Add gabeda_core dependency (in 4.5-4) | LOW (future) |

---

## 3. Recommended Approach

### Selected Path: Create Epic 4.5

**Decision:** Create a dedicated epic for gabeda_core integration, positioned after Epic 4 and before Epic 5.

### Rationale
1. **Clean separation** - Epic 4 (raw data) → Epic 4.5 (enrichment) → Epic 5 (dashboards)
2. **Proper analysis** - Engine deserves dedicated study, testing, and optimization
3. **Code quality** - Apply project Python standards before integration
4. **Risk mitigation** - Standalone testing before backend integration
5. **Reuse existing work** - Story 4-6 aggregation code is preserved and ready

### Effort Estimate
- **Epic 4.5:** 6 stories, estimated 1-2 sprints
- **Risk Level:** LOW (engine already tested in notebooks)
- **Timeline Impact:** Adds ~1 sprint before Epic 5 dashboards

---

## 4. Detailed Change Proposals

### 4.1 Sprint Status Updates

**Add Epic 4.5:**
```yaml
# Epic 4.5: gabeda_core Integration (Course Correction 2025-12-02)
epic-4.5: backlog

# Phase 1: Analysis & Understanding
4.5-1-analyze-gabeda-core-codebase: backlog

# Phase 2: Standalone Testing (NO backend integration yet)
4.5-2-standalone-engine-test-suite: backlog

# Phase 3: Code Quality & Optimization
4.5-3-code-quality-optimization: backlog

# Phase 4: Backend Integration
4.5-4-create-backend-integration-layer: backlog

# Phase 5: Enrichment Pipeline
4.5-5-implement-enrichment-celery-task: backlog

# Phase 6: Connect Aggregation
4.5-6-re-enable-aggregation-with-enriched-data: backlog

epic-4.5-retrospective: optional
```

**Update Story 4-6:**
```yaml
4-6-multi-temporal-aggregation-pipeline-the-moat: blocked-by-4.5-6
4-6-1-incremental-aggregation-strategy: blocked-by-4.5-6
```

### 4.2 Architecture Updates

- Update `gabeda_core` location reference to `/gabeda_core/`
- Add `gabeda_service.py` to project structure
- Update Python version to 3.11+

### 4.3 gabeda_core Consolidation (COMPLETED)

**Action Taken:** Merged useful content from `ayni_core` into `gabeda_core`:
- ✅ Copied `notebooks/` (examples, insights)
- ✅ Copied `tests/` (unit tests)
- ✅ Copied `docs/` (vision, architecture, standards)
- ✅ Removed `ayni_core/` folder

**Final Location:** `/gabeda_core/` with:
```
gabeda_core/
├── src/gabeda/          # Package source code
├── notebooks/           # Jupyter examples (from ayni_core)
├── tests/               # Unit tests (from ayni_core)
├── docs/                # Documentation (from ayni_core)
├── pyproject.toml       # Package configuration
├── setup.py             # Installation script
├── INTEGRATION_GUIDE.md # Backend integration guide
└── README.md            # Package documentation
```

---

## 5. Implementation Handoff

### Scope Classification: Moderate

This change requires backlog reorganization but not fundamental replan.

### Handoff Recipients

| Role | Responsibility |
|------|----------------|
| **Scrum Master (SM)** | Create Epic 4.5 stories, update sprint-status.yaml |
| **Product Owner (PO)** | Prioritize Epic 4.5 before Epic 5 |
| **Developer (Dev)** | Implement Epic 4.5 stories |
| **Architect** | Review gabeda_core integration approach |

### Immediate Actions

1. **SM:** Update `sprint-status.yaml` with Epic 4.5 and story status changes
2. **SM:** Update Story 4-6 document with resolution details
3. **Dev:** Begin Story 4.5-1 (analyze gabeda_core codebase)

### Success Criteria

- [ ] Epic 4.5 added to sprint-status.yaml
- [ ] Story 4-6 marked as blocked-by-4.5-6
- [ ] gabeda_core consolidated in `/gabeda_core/` ✅ DONE
- [ ] All 6 Epic 4.5 stories drafted with acceptance criteria
- [ ] Full pipeline working: CSV → enrichment → aggregation → dashboard

---

## 6. Epic 4.5 Story Summaries

### 4.5-1: Analyze gabeda_core Codebase
**Goal:** Deep understanding of engine architecture
**Deliverables:** Architecture doc, module map, dependency graph, capability matrix

### 4.5-2: Standalone Engine Test Suite
**Goal:** Validate engine works correctly in isolation
**Deliverables:** pytest suite, Jupyter validation notebooks, test data samples

### 4.5-3: Code Quality & Optimization
**Goal:** Apply project Python standards
**Deliverables:** Type hints, linting clean (ruff), optimizations, proper logging

### 4.5-4: Create Backend Integration Layer
**Goal:** Install gabeda_core in backend
**Deliverables:** GabedaService wrapper, package dependency, integration tests

### 4.5-5: Implement Enrichment Celery Task
**Goal:** Raw transactions → enriched data pipeline
**Deliverables:** Celery task, progress tracking, error handling with retry

### 4.5-6: Re-enable Aggregation with Enriched Data
**Goal:** Connect Story 4-6 to enriched data
**Deliverables:** Re-enabled aggregation, full E2E pipeline validation

---

## 7. Appendix

### Corrected Data Flow

```
BEFORE (Incorrect):
CSV Upload → Raw Transactions → Aggregation (WRONG)

AFTER (Correct):
CSV Upload → Raw Transactions → Enrichment (gabeda_core) → Aggregation
     Epic 4          Epic 4           Epic 4.5              Epic 4.5-6
```

### gabeda_core Key Capabilities

| Module | Purpose |
|--------|---------|
| `gabeda.preprocessing` | Data loading, validation, schema mapping |
| `gabeda.features` | Feature store, dependency resolution |
| `gabeda.execution` | 4-case logic (KEY INNOVATION), group-by processing |
| `gabeda.export` | Excel export with formatting |
| `gabeda.core` | Context management, configuration |

### The 4-Case Logic (Unique Feature)
- **Case 1:** Filter (standard)
- **Case 2:** Filter using attributes (KEY INNOVATION - filters can use aggregation values at same level)
- **Case 3:** Attribute (aggregation)
- **Case 4:** Attribute (composition)

---

**Workflow Completed:** 2025-12-02
**Approved By:** Gabe
**Next Action:** Update sprint-status.yaml and begin Epic 4.5
