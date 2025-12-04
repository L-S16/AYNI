# Epic Technical Specification: gabeda_core Integration

Date: 2025-12-02
Author: Gabe
Epic ID: 4.5
Status: Contexted

---

## Overview

Epic 4.5 integrates the gabeda_core analytics calculation engine into the MasMeCrece backend. This is a **course correction epic** created to properly analyze, test, optimize, and integrate the existing gabeda_core engine before enabling the aggregation pipeline in Story 4-6.

**gabeda_core** is a Python feature calculation engine that implements:
- **4-Case Logic** for processing filters and aggregations in a single loop per group
- **Feature Store** pattern for defining and executing calculations
- Dependency resolution with topological sorting
- Support for both hardcoded and file-based feature definitions

This epic establishes the foundation for all analytics features in Epics 5-7.

## Core Documentation Reference

All detailed documentation for gabeda_core is maintained in `/docs/gabeda-core/`:

| Document | Description | Required Reading |
|----------|-------------|------------------|
| [README.md](/docs/gabeda-core/README.md) | Documentation index and quick reference | YES |
| [architecture.md](/docs/gabeda-core/architecture.md) | Full architecture with 4-case logic deep dive, package structure, data flow | YES |
| [module-map.md](/docs/gabeda-core/module-map.md) | Module dependency graph and import hierarchy | YES |
| [execution-approaches.md](/docs/gabeda-core/execution-approaches.md) | Hardcoded vs Feature Store decision record | YES |

**IMPORTANT:** These documents are authoritative for gabeda_core architecture. All stories in this epic should reference them.

## Objectives and Scope

**In Scope:**
- Analyze gabeda_core codebase structure and dependencies
- Create standalone test suite for engine validation
- Apply code quality standards (type hints, linting, optimization)
- Create GabedaService wrapper for backend integration
- Implement enrichment Celery task for processing raw transactions
- Re-enable aggregation pipeline with enriched data

**Out of Scope:**
- Modifying gabeda_core's core 4-case logic
- Feature Store filesystem persistence (using hardcoded approach)
- Excel export functionality (API-only usage)
- Performance benchmarking beyond basic validation

## Key Technical Decisions

### 1. Development Approach
gabeda_core is maintained as part of the monorepo codebase:
- **Location:** `/gabeda_core/`
- **Import via:** PYTHONPATH (not as installed package)
- **Rationale:** Active development phase - allows direct code changes without package reinstall cycle
- **Future:** Once stable, can be extracted as installable package

### 2. Feature Definition Approach
Using **Hardcoded Features** (Option A) as decided in Story 4.5-1:
- Features defined directly in `GabedaService` Python class
- Direct control and easy modification
- Simple debugging with IDE support
- Version controlled with backend code
- Migration path to Feature Store documented for future

See [execution-approaches.md](/docs/gabeda-core/execution-approaches.md) for full comparison.

## The 4-Case Logic (KEY INNOVATION)

gabeda_core's differentiating feature is processing 4 types of features in a single loop per group:

| Case | Flags | Reads From | Stored In | Example |
|------|-------|------------|-----------|---------|
| 1: Standard Filter | in=T, out=F, groupby=F | data_in only | data_in | `is_high_value(price_total) → boolean` |
| 2: Filter Using Attributes | in=T, out=T, groupby=F | data_in + agg_results | data_in | `is_above_avg(price, avg_price) → boolean` |
| 3: Attribute with Aggregation | groupby=T | data_in | agg_results | `total_sales(price_total) → sum` |
| 4: Attribute Composition | in=F, groupby=F | agg_results only | agg_results | `margin_pct(revenue, cost) → ratio` |

**Decision Logic:** `if in_flg and not groupby_flg → FILTER else → ATTRIBUTE`

**Key Innovation (Case 2):** Filters can depend on aggregated results, enabling patterns like "flag transactions above average for this customer" in a single pass.

## Package Structure

```
gabeda_core/src/gabeda/
├── core/           # 5 modules - State management, configuration
│   ├── context.py      # GabedaContext - central state manager
│   ├── config.py       # ConfigManager - settings/paths
│   └── constants.py    # System-wide constants
├── execution/      # 5 modules - Calculation engine, 4-case logic
│   ├── orchestrator.py # ExecutionOrchestrator - multi-model coordination
│   ├── executor.py     # ModelExecutor - single model execution
│   └── groupby.py      # GroupByProcessor - THE 4-CASE LOGIC
├── preprocessing/  # 5 modules - Data loading, validation
│   ├── loaders.py      # DataLoader - CSV reading
│   ├── validators.py   # Validation rules
│   └── schema.py       # SchemaProcessor - column mapping
├── features/       # 4 modules - Feature definitions, resolution
│   ├── store.py        # FeatureStore - persistence
│   ├── resolver.py     # DependencyResolver - topological sort
│   └── analyzer.py     # FeatureAnalyzer - metadata extraction
├── export/         # 2 modules - Excel export (optional)
└── utils/          # 7 modules - Logging, utilities
```

## Known Issues

Identified in Story 4.5-1 analysis:

| Issue | Location | Impact | Resolution |
|-------|----------|--------|------------|
| Unused matplotlib import | `groupby.py:10` | Import failure when matplotlib not installed | Fix in Story 4.5-3 |
| Missing openpyxl | Backend dependencies | Excel export fails | Skip Excel export for API-only usage, or add dependency if needed |

## Integration Pattern

The backend will use a wrapper service pattern:

```python
# backend/app/services/gabeda_service.py
import numpy as np
from gabeda import GabedaContext, ModelExecutor, GroupByProcessor

class GabedaService:
    """Wrapper service for gabeda_core with hardcoded features."""

    def get_monthly_aggregation_features(self) -> dict:
        """Define monthly aggregation features."""
        def total_sales(price_total):
            return np.sum(price_total)

        def total_transactions(trans_id):
            return len(np.unique(trans_id))

        def avg_ticket(total_sales, total_transactions):
            if total_transactions == 0:
                return 0.0
            return round(total_sales / total_transactions, 2)

        return {
            'total_sales': total_sales,
            'total_transactions': total_transactions,
            'avg_ticket': avg_ticket,
        }

    def enrich_transactions(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process raw transactions through gabeda_core."""
        # Implementation in Story 4.5-5
        pass
```

## Stories

### Phase 1: Analysis & Understanding
- **4.5-1: Analyze gabeda_core Codebase** ✅ DONE
  - Deep-dive into engine architecture
  - Document all modules and 4-case logic
  - Create architecture documentation
  - Deliverables: `/docs/gabeda-core/` documentation

### Phase 2: Standalone Testing
- **4.5-2: Standalone Engine Test Suite**
  - Create pytest suite for engine validation
  - Test each module independently
  - Validate 4-case logic with sample data
  - Deliverables: pytest suite, validation notebooks

### Phase 3: Code Quality
- **4.5-3: Code Quality & Optimization**
  - Fix matplotlib import issue
  - Apply project Python standards
  - Add type hints, fix linting
  - Deliverables: Clean code, optimization report

### Phase 4: Backend Integration
- **4.5-4: Create Backend Integration Layer**
  - Create GabedaService wrapper (hardcoded approach)
  - Add to pyproject.toml as local path dependency
  - Integration tests with FastAPI
  - Deliverables: GabedaService, integration tests

### Phase 5: Enrichment Pipeline
- **4.5-5: Implement Enrichment Celery Task**
  - Celery task: raw transactions → gabeda_core → enriched data
  - Store enriched results
  - Progress tracking in Redis
  - Deliverables: enrich_data_task, progress API

### Phase 6: Connect Aggregation (UNBLOCKS Story 4-6)
- **4.5-6: Re-enable Aggregation with Enriched Data**
  - Modify Story 4-6 to use enriched data
  - Re-enable trigger_aggregation()
  - Validate full pipeline end-to-end
  - Deliverables: Working aggregation, E2E tests

## Dependencies

### gabeda_core Dependencies
- Python ≥3.9 (backend uses 3.11+) ✅
- pandas ≥2.1.0 (backend has 2.3.3) ✅
- numpy ≥1.24.0 (backend has 2.3.5) ✅
- openpyxl ≥3.1.0 (not in backend - skip Excel export)

### Upstream Dependencies
- Story 4-5 (Transactions Table Data Import) ✅ DONE
- Story 4-5-1 (Data Deletion by Time Period) ✅ DONE

### Downstream Dependents
- Story 4-6 (Multi-Temporal Aggregation Pipeline) - BLOCKED until 4.5-6
- Story 4-6-1 (Incremental Aggregation Strategy) - BLOCKED until 4.5-6
- Epic 5 (Dashboards) - requires enriched data from gabeda_core
- Epic 6 (Performance Index) - requires aggregated data
- Epic 7 (Benchmarking) - requires aggregated data

## Testing Strategy

| Level | Location | Tools | Responsibility |
|-------|----------|-------|----------------|
| Unit Tests | `gabeda_core/tests/` | pytest | Validate 4-case logic, feature execution |
| Integration Tests | `backend/tests/services/` | pytest + FastAPI TestClient | GabedaService wrapper |
| E2E Tests | `frontend/e2e/` | Playwright | Full pipeline: upload → enrich → aggregate |
| Notebooks | `gabeda_core/notebooks/` | Jupyter | Interactive validation, development |

## Change Log

| Date | Author | Description |
|------|--------|-------------|
| 2025-12-02 | Gabe | Initial tech-spec created from Story 4.5-1 analysis |
