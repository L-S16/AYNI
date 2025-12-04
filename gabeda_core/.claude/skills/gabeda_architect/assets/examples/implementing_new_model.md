# Task Guide: Implementing a New Model

## Overview

This guide walks through implementing a new aggregation model (e.g., daily, weekly, monthly, customer profile).

## Prerequisites

- [ ] Read [Feature Implementation Guide](../../../../ai/architect/feature_implementation_guide.md)
- [ ] Check model specifications in `ai/specs/model/tech_specs.md`
- [ ] Understand [4-Case Logic](../../references/4_case_logic.md)
- [ ] Review [Configuration Patterns](../../references/configuration_patterns.md)

## Steps

### 1. Define Model Scope

**Questions to answer:**
- What aggregation level is this? (daily, weekly, product, customer, etc.)
- What is the input dataset?
- What features/metrics are needed?
- Does it require external data?

**Example:**
```
Model: weekly_sales_summary
Input: transactions_filters (raw transactions with filters applied)
Aggregation: By year and week
External data: daily_attrs (for comparative metrics)
Features: weekly revenue, margin %, peak sales day, avg daily sales
```

### 2. Define Feature Functions (Cell 13 in notebooks)

**Filters (row-level):**
```python
def hour(in_dt: datetime) -> int:
    """Extract hour from transaction datetime"""
    return in_dt.hour

def is_high_value(in_price_total: float) -> bool:
    """Flag transactions over $1000"""
    return in_price_total > 1000
```

**Attributes (aggregated):**
```python
def prod_price_sum(in_price_total: np.ndarray) -> float:
    """Total revenue for product"""
    return np.sum(in_price_total)

def prod_quantity_avg(in_quantity: np.ndarray) -> float:
    """Average quantity per transaction"""
    return np.mean(in_quantity)
```

**Composed attributes (using external data):**
```python
def week_margin_pct(daily_attrs_price_total_sum: np.ndarray,
                    daily_attrs_cost_total_sum: np.ndarray) -> float:
    """Weekly margin from daily aggregates"""
    total_revenue = np.sum(daily_attrs_price_total_sum)
    total_cost = np.sum(daily_attrs_cost_total_sum)
    if total_revenue == 0:
        return 0.0
    return round(((total_revenue - total_cost) / total_revenue) * 100, 2)
```

**Reference:** [Feature Types](../../references/feature_types.md)

### 3. Create Features Dictionary (Cell 16)

```python
features = {
    'week_revenue': week_revenue,
    'week_margin_pct': week_margin_pct,
    'peak_sales_day': peak_sales_day,
    'avg_daily_sales': avg_daily_sales
}
```

### 4. Configure Model (Cell 18)

**Basic model (no external data):**
```python
cfg_model = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features
}
```

**Model with external data:**
```python
cfg_model = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features,
    'external_data': {
        'daily_attrs': {
            'source': 'daily_attrs',
            'join_on': ['dt_date'],
            'columns': None  # or specific list
        }
    }
}
```

**Reference:** [Configuration Patterns](../../references/configuration_patterns.md)

### 5. Verify External Data Column Naming

**CRITICAL:** If using external data, verify column naming rules:

- **Join keys:** NOT prefixed (e.g., `dt_date`)
- **Regular columns:** ARE prefixed with dataset alias (e.g., `daily_attrs_price_total_sum`)

**Debugging:**
```python
# Check dataset exists
print(ctx.list_datasets())

# Check column names
ext_df = ctx.get_dataset('daily_attrs')
print(ext_df.columns.tolist())

# Verify join keys
print(cfg_model['external_data']['daily_attrs']['join_on'])
```

**Reference:** [External Data Integration](../../references/external_data_integration.md)

### 6. Execute Model

```python
from src.execution.executor import ModelExecutor

executor = ModelExecutor()
result = executor.execute(ctx, cfg_model)

# Verify output
print(f"Result shape: {result.shape}")
print(f"Columns: {result.columns.tolist()}")
print(result.head())
```

### 7. Save Results to Context

```python
# Add to context for downstream models
ctx.add_dataset('weekly_attrs', result)

# Save context
ctx.save()
```

### 8. Create Tests

**Test file:** `test/integration/test_weekly_model.py`

```python
import pytest
import pandas as pd
from pathlib import Path
import shutil
from src.core.context import GabedaContext
from src.execution.executor import ModelExecutor

def test_weekly_model_execution():
    """Test weekly aggregation model"""
    # Setup
    ctx = GabedaContext('test_weekly', 'test')

    # Load test data
    test_df = pd.read_csv('data/tests/sample_transactions.csv')
    ctx.add_dataset('transactions_filters', test_df)

    # Configure model
    cfg_model = {
        'model_name': 'weekly',
        'group_by': ['dt_year', 'dt_weekofyear'],
        'row_id': 'in_trans_id',
        'output_cols': ['week_revenue'],
        'features': {'week_revenue': lambda in_price_total: np.sum(in_price_total)}
    }

    try:
        # Execute
        executor = ModelExecutor()
        result = executor.execute(ctx, cfg_model)

        # Assert
        assert result is not None
        assert len(result) > 0
        assert 'week_revenue' in result.columns

    finally:
        # Cleanup
        if ctx.context_dir.exists():
            shutil.rmtree(ctx.context_dir)
```

**Update Test Manifest:**
Append entry to `ai/testing/TEST_MANIFEST.md`

**Reference:** [Testing Guidelines](../../references/testing_guidelines.md)

## Checklist

- [ ] Feature functions defined with type hints
- [ ] Features dictionary created
- [ ] Model config complete (group_by, features, external_data if needed)
- [ ] External data column naming verified (join keys vs regular columns)
- [ ] Model executed successfully
- [ ] Results saved to context
- [ ] Tests created in `/test` folder
- [ ] Tests are repeatable (cleanup after themselves)
- [ ] Test Manifest updated
- [ ] Living documents updated (CHANGELOG.md, FEATURE_IMPLEMENTATIONS.md)

## Common Pitfalls

1. **Wrong external column prefix** - Join keys should NOT be prefixed
2. **Missing external_data config** - Features use external columns but config doesn't include them
3. **Wrong aggregation function** - Using scalar operation on array
4. **Missing type hints** - System can't detect feature type
5. **Circular dependencies** - Features depend on each other
6. **Not saving to context** - Downstream models can't access results

## Related Guides

- [Adding a New Feature](adding_new_feature.md)
- [Configuring External Data](configuring_external_data.md)
- [Troubleshooting](../../references/troubleshooting.md)

## Examples

Working notebook examples:
- `notebooks/from_store/02_1_week.ipynb` - Weekly model with external data
- `notebooks/from_store/01_1_1_day.ipynb` - Daily aggregation
- `notebooks/from_store/03_consolidated_all_models.ipynb` - Multi-model pipeline
