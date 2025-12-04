# gabeda_core Documentation

This folder contains documentation for the `gabeda_core` analytics calculation engine.

## Development Approach

gabeda_core is maintained as part of the MasMeCrece monorepo codebase:
- **Location:** `/gabeda_core/`
- **Import via:** PYTHONPATH (not as installed package)
- **Rationale:** Active development phase - allows direct code changes without package reinstall cycle
- **Future:** Once stable, can be extracted as installable package

## Documentation Index

| Document | Description |
|----------|-------------|
| [architecture.md](./architecture.md) | Full architecture documentation with 4-case logic, data flow, module map |
| [module-map.md](./module-map.md) | Module dependency graph and import hierarchy |
| [execution-approaches.md](./execution-approaches.md) | **Hardcoded vs Feature Store** - decision record and migration path |
| [backend-integration.md](./backend-integration.md) | **MasMeCrece Integration** - GabedaService, column mapping flow, CSV→Dashboard pipeline |

## Quick Reference

### Package Structure (6 packages, 34 modules)

```
gabeda_core/src/gabeda/
├── core/           # 5 modules - State management, configuration
├── execution/      # 5 modules - Calculation engine, 4-case logic
├── preprocessing/  # 5 modules - Data loading, validation
├── features/       # 4 modules - Feature definitions, resolution
├── export/         # 2 modules - Excel export
└── utils/          # 7 modules - Logging, utilities
```

### Key Entry Points

```python
from gabeda import GabedaContext, ExecutionOrchestrator, DataLoader
```

### The 4-Case Logic (KEY INNOVATION)

| Case | Flags | Reads From | Stored In |
|------|-------|------------|-----------|
| 1: Standard Filter | in=T, out=F, groupby=F | data_in only | data_in |
| 2: Filter Using Attributes | in=T, out=T, groupby=F | data_in + agg_results | data_in |
| 3: Attribute with Aggregation | groupby=T | data_in | agg_results |
| 4: Attribute Composition | in=F, groupby=F | agg_results only | agg_results |

**Decision logic:** `if in_flg and not groupby_flg → FILTER else → ATTRIBUTE`

### Known Issues

| Issue | Location | Status |
|-------|----------|--------|
| Unused matplotlib import | `groupby.py:10` | Fix in Story 4.5-3 |
| Missing openpyxl | Backend deps | Add if Excel export needed |

## Integration Decision

**Current Approach:** Hardcoded Features (Option A)

Features are defined directly in `GabedaService` for:
- Direct control and easy modification
- Simple debugging with IDE support
- Version control with backend code

See [execution-approaches.md](./execution-approaches.md) for:
- Full comparison of approaches
- Migration path to Feature Store (future)
- Development environment plans

## Related Stories

- **Story 4.5-1:** Analysis (DONE) - Created this documentation
- **Story 4.5-2:** Standalone test suite (DONE) - 160 tests passing
- **Story 4.5-3:** Code quality & optimization (DONE) - 0 ruff/mypy errors
- **Story 4.5-4:** Backend integration layer (DONE) - GabedaService + 46 tests
- **Story 4.5-5:** Enrichment Celery task
- **Story 4.5-6:** Re-enable aggregation
