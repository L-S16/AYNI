# gabeda_core Execution Approaches

**Created:** 2025-12-02
**Decision:** Use Hardcoded Features (Option A) for initial integration

---

## Overview

gabeda_core supports two approaches for defining and executing features (aggregations, filters, calculations). This document explains both approaches and our decision for MasMeCrece.

---

## Approach 1: Inline/Hardcoded Features (CURRENT CHOICE)

### Description

Define feature functions directly in Python code within the backend service. Features are part of the codebase and version-controlled with the application.

### Implementation Pattern

```python
# backend/app/services/gabeda_service.py
import numpy as np
from gabeda import GabedaContext, ModelExecutor, GroupByProcessor, ...

class GabedaService:
    """Wrapper service for gabeda_core with hardcoded features."""

    def get_monthly_aggregation_features(self) -> dict:
        """
        Define monthly aggregation features.
        These are hardcoded for direct control and easy modification.
        """
        def total_sales(price_total):
            """Sum of all sales revenue."""
            return np.sum(price_total)

        def total_transactions(trans_id):
            """Count of unique transactions."""
            return len(np.unique(trans_id))

        def avg_ticket(total_sales, total_transactions):
            """Average transaction value."""
            if total_transactions == 0:
                return 0.0
            return round(total_sales / total_transactions, 2)

        def total_quantity(quantity):
            """Total units sold."""
            return np.sum(quantity)

        def unique_products(product_id):
            """Count of unique products sold."""
            return len(np.unique(product_id))

        def unique_customers(customer_id):
            """Count of unique customers."""
            return len(np.unique(customer_id))

        return {
            'total_sales': total_sales,
            'total_transactions': total_transactions,
            'avg_ticket': avg_ticket,
            'total_quantity': total_quantity,
            'unique_products': unique_products,
            'unique_customers': unique_customers,
        }

    def get_daily_aggregation_features(self) -> dict:
        """Define daily aggregation features."""
        # Similar pattern...
        pass

    def get_product_aggregation_features(self) -> dict:
        """Define product-level aggregation features."""
        # Similar pattern...
        pass

    def build_model_config(
        self,
        model_name: str,
        features: dict,
        group_by: list,
        input_columns: list
    ) -> dict:
        """Build cfg_model for execution."""
        return {
            'model_name': model_name,
            'features': features,
            'output_cols': list(features.keys()),
            'group_by': group_by,
            'in_cols': input_columns,
            # exec_seq will be resolved by DependencyResolver
        }
```

### Workflow

```
1. Define features in GabedaService methods
2. Build cfg_model with features dict
3. Resolve dependencies (get exec_seq)
4. Execute with ModelExecutor
5. Get attrs_df (aggregated results)
6. Store in database aggregate tables
```

### Pros

| Advantage | Description |
|-----------|-------------|
| Direct control | Modify any feature directly in code |
| Easy debugging | Set breakpoints, add logging |
| Version controlled | Features tracked in git with backend |
| No file I/O | No reading from feature_store filesystem |
| Simple deployment | No separate feature files to manage |
| IDE support | Full autocomplete, type hints, refactoring |

### Cons

| Disadvantage | Description |
|--------------|-------------|
| Code changes required | Must redeploy to change features |
| No runtime flexibility | Can't add features without code change |
| Duplicated across environments | Same features defined in each env |

---

## Approach 2: Feature Store (FUTURE OPTION)

### Description

Features are pre-saved as Python files in `feature_store/{model_name}/` directory. The engine loads and compiles them at runtime.

### Implementation Pattern

```python
# Using feature_store.load_model()
feature_store = FeatureStore(fidx_config={
    'type': 'local',
    'path': '/path/to/feature_store'
})

# Single call loads everything
model = feature_store.load_model('monthly_aggregation')
cfg_model = model['master_cfg']

# Resolve in_cols and execute
in_cols, exec_seq, _ = resolver.resolve_dependencies(...)
cfg_model['in_cols'] = in_cols
output = executor.execute_model(cfg_model, ...)
```

### Feature Store Structure

```
feature_store/
├── monthly_aggregation/
│   ├── master_cfg.json           # Model config
│   ├── total_sales/
│   │   ├── total_sales.py        # def total_sales(price_total): ...
│   │   └── metadata.json         # {"args": ["price_total"]}
│   ├── avg_ticket/
│   │   ├── avg_ticket.py
│   │   └── metadata.json
│   └── ...
├── daily_aggregation/
│   └── ...
├── product_stats/
│   └── ...
└── common/                       # Shared features
    └── ...
```

### Pros

| Advantage | Description |
|-----------|-------------|
| Runtime flexibility | Add features without code deploy |
| Reusable | Same features across environments |
| Separation of concerns | Features separate from app code |
| Per-company customization | Different feature sets possible |

### Cons

| Disadvantage | Description |
|--------------|-------------|
| File management | Must sync feature_store files |
| Compilation overhead | Features compiled at load time |
| Debugging harder | Code in strings, not direct Python |
| More moving parts | Additional failure points |

---

## Decision Record

### Decision: Use Hardcoded Features (Approach 1)

**Date:** 2025-12-02
**Context:** Initial gabeda_core integration into MasMeCrece backend

### Rationale

1. **Active development phase** - Features will likely change as we iterate
2. **Same aggregations for all companies** - No per-company customization needed
3. **Simplicity** - Fewer moving parts, easier debugging
4. **Control** - Direct access to modify any calculation
5. **Transparency** - All logic visible in backend codebase

### When to Reconsider

Migrate to Feature Store when:
- [ ] Multiple aggregation models needed per company
- [ ] Non-developers need to modify features
- [ ] Feature versioning/rollback becomes important
- [ ] A/B testing different feature sets
- [ ] Features stable enough to externalize

---

## Future Migration Path

### Phase 1: Current (Hardcoded)

```
backend/app/services/gabeda_service.py
├── get_monthly_aggregation_features()
├── get_daily_aggregation_features()
├── get_product_aggregation_features()
└── get_location_aggregation_features()
```

### Phase 2: Hybrid (Optional Intermediate Step)

Keep hardcoded as default, but allow feature_store override:

```python
class GabedaService:
    def get_features(self, model_name: str) -> dict:
        # Try feature_store first (if configured)
        if self.feature_store_enabled:
            try:
                return self.load_from_store(model_name)
            except FileNotFoundError:
                pass

        # Fallback to hardcoded
        return self.hardcoded_features[model_name]
```

### Phase 3: Full Feature Store (Production)

All features in `feature_store/` with:
- Admin UI to edit features
- Feature versioning
- Rollback capability
- Per-company feature sets

---

## Development Environment (Future)

### Goal

Create an environment where developers can:
1. Define/modify features interactively
2. Test against production-like data
3. See results immediately
4. Save working features to codebase

### Proposed Solution: Jupyter Notebook Workflow

```
gabeda_core/notebooks/development/
├── feature_playground.ipynb      # Interactive feature development
├── test_with_sample_data.ipynb   # Test with anonymized prod data
└── validate_before_deploy.ipynb  # Validation checks
```

**Workflow:**
1. Load sample transaction data (anonymized from prod)
2. Define/modify feature functions
3. Execute and see results
4. Validate against expected outputs
5. Copy working features to `gabeda_service.py`

### Sample Data Strategy

```python
# Create anonymized sample from production
def create_dev_sample(company_id: str, month: str) -> pd.DataFrame:
    """
    Export anonymized transaction sample for development.
    - Randomize customer_id, product_id
    - Keep realistic distributions
    - ~1000 rows for quick iteration
    """
    pass
```

---

## References

- [architecture.md](./architecture.md) - Full architecture documentation
- [module-map.md](./module-map.md) - Module dependency graph
- Story 4.5-1 - Analysis that led to this decision
- Story 4.5-4 - Backend integration (will implement hardcoded approach)
