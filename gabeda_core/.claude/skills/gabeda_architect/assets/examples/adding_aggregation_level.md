# Task Guide: Adding a New Aggregation Level

## Overview

This guide walks through adding a new aggregation level to the data pipeline (e.g., Level 0 → Level 1 → Level 2).

## Prerequisites

- [ ] Review [Data Flow Pipeline](../../references/data_flow_pipeline.md)
- [ ] Understand aggregation levels (0-5)
- [ ] Check [Configuration Patterns](../../references/configuration_patterns.md)

## Aggregation Levels Reference

**Level 0:** Raw transactions (CSV input)

**Level 1:** Atomic aggregations
- daily_sales_summary
- daily_product_performance
- daily_customer_activity

**Level 2:** Entity aggregations
- weekly_business_metrics
- monthly_business_metrics
- customer_behavior_profile

**Level 3:** Segment aggregations
- customer_segments
- product_category_performance
- time_based_segments

**Level 4:** Comparative analytics
- business_benchmarks
- historical_comparison

**Level 5:** Predictive features
- revenue_forecast
- churn_risk
- inventory_optimization

## Steps

### 1. Define Input Dataset

**What level does this consume?**

Example: Adding a Level 2 aggregation (monthly summary)
- **Input:** Level 0 (raw transactions) OR Level 1 (daily aggregates)
- **Output:** Level 2 (monthly aggregates)

**Verify input exists:**
```python
# Check available datasets
print(ctx.list_datasets())

# If using Level 1 as input, ensure daily model ran first
assert 'daily_attrs' in ctx.list_datasets()
```

### 2. Design Aggregation Logic

**Define:**
- **Grouping dimensions:** What to aggregate by?
  - Time: `['dt_year', 'dt_month']`
  - Entity: `['in_customer_id']`
  - Composite: `['in_product_id', 'dt_month']`

- **Metrics:** What to calculate?
  - Totals: revenue_sum, cost_sum, quantity_sum
  - Averages: avg_transaction_value, avg_daily_sales
  - Counts: transaction_count, unique_customers
  - Statistics: revenue_std, price_volatility

**SQL equivalent (for reference):**
```sql
SELECT
    dt_year,
    dt_month,
    SUM(price_total) as revenue_sum,
    SUM(cost_total) as cost_sum,
    COUNT(DISTINCT trans_id) as trans_count,
    AVG(price_total) as avg_transaction_value
FROM transactions
GROUP BY dt_year, dt_month
```

### 3. Create Feature Functions

```python
# Monthly aggregation features
def month_revenue(in_price_total: np.ndarray) -> float:
    """Total revenue for month"""
    return round(np.sum(in_price_total), 2)

def month_cost(in_cost_total: np.ndarray) -> float:
    """Total cost for month"""
    return round(np.sum(in_cost_total), 2)

def month_margin_pct(month_revenue: float, month_cost: float) -> float:
    """Margin percentage for month"""
    if month_revenue == 0:
        return 0.0
    return round(((month_revenue - month_cost) / month_revenue) * 100, 2)

def month_trans_count(in_trans_id: np.ndarray) -> int:
    """Number of transactions in month"""
    return len(np.unique(in_trans_id))

def month_avg_transaction(month_revenue: float, month_trans_count: int) -> float:
    """Average transaction value for month"""
    if month_trans_count == 0:
        return 0.0
    return round(month_revenue / month_trans_count, 2)
```

### 4. Configure Model

```python
features = {
    'month_revenue': month_revenue,
    'month_cost': month_cost,
    'month_margin_pct': month_margin_pct,
    'month_trans_count': month_trans_count,
    'month_avg_transaction': month_avg_transaction
}

cfg_monthly = {
    'model_name': 'monthly',
    'group_by': ['dt_year', 'dt_month'],  # Aggregation level
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features
}
```

### 5. Determine Save/Load Strategy

**When to save:**
- After computation completes
- Before next aggregation level uses it
- At end of pipeline for export

**Where to save:**
```python
# Execute aggregation
result = executor.execute(ctx, cfg_monthly)

# Save to context
ctx.add_dataset('monthly_attrs', result)  # For downstream models

# Persist context
ctx.save()  # Save to disk
```

**When to load:**
```python
# If running in separate session
ctx = GabedaContext.load('client_name')
monthly_df = ctx.get_dataset('monthly_attrs')
```

### 6. Update Pipeline Flow

**Add to execution sequence:**

```python
# Level 0: Raw data
df_raw = loader.load_csv(config['input_file'])
ctx.add_dataset('raw', df_raw)

# Level 1: Daily aggregation
result_daily = executor.execute(ctx, cfg_daily)
ctx.add_dataset('daily_attrs', result_daily)

# Level 2: Monthly aggregation (NEW)
result_monthly = executor.execute(ctx, cfg_monthly)
ctx.add_dataset('monthly_attrs', result_monthly)

# Level 3: Comparative analysis (uses monthly)
result_comparison = executor.execute(ctx, cfg_comparison)
ctx.add_dataset('comparison', result_comparison)

# Save all
ctx.save()
```

### 7. Document in Model Specs

**Update:** `ai/specs/model/tech_specs.md`

Add section:
```markdown
## Monthly Aggregation (Level 2)

**Input:** Raw transactions (Level 0)
**Grouping:** Year + Month
**Features:**
- month_revenue: SUM(price_total)
- month_cost: SUM(cost_total)
- month_margin_pct: ((revenue - cost) / revenue) * 100
- month_trans_count: COUNT(DISTINCT trans_id)
- month_avg_transaction: revenue / trans_count

**Output:** monthly_attrs dataset
```

### 8. Create Integration Test

**Test file:** `test/integration/test_monthly_aggregation.py`

```python
import pytest
import pandas as pd
import shutil
from pathlib import Path
from src.core.context import GabedaContext
from src.execution.executor import ModelExecutor

def test_monthly_aggregation_pipeline():
    """Test complete monthly aggregation pipeline"""
    # Setup
    ctx = GabedaContext('test_monthly', 'test')

    # Load test data
    test_df = pd.read_csv('data/tests/sample_transactions.csv')
    ctx.add_dataset('raw', test_df)

    # Configure monthly model
    features = {
        'month_revenue': lambda in_price_total: np.sum(in_price_total)
    }

    cfg_monthly = {
        'model_name': 'monthly',
        'group_by': ['dt_year', 'dt_month'],
        'row_id': 'in_trans_id',
        'output_cols': ['month_revenue'],
        'features': features
    }

    try:
        # Execute
        executor = ModelExecutor()
        result = executor.execute(ctx, cfg_monthly)

        # Assert
        assert result is not None
        assert len(result) > 0
        assert 'month_revenue' in result.columns
        assert 'dt_year' in result.columns
        assert 'dt_month' in result.columns

        # Verify aggregation
        assert result['month_revenue'].sum() == test_df['in_price_total'].sum()

    finally:
        # Cleanup
        if ctx.context_dir.exists():
            shutil.rmtree(ctx.context_dir)
```

**Update Test Manifest:** `ai/testing/TEST_MANIFEST.md`

## Example: Adding Quarterly Aggregation

### Scenario
Add Level 2 quarterly aggregation from daily data.

### Implementation

```python
# Feature functions
def quarter_revenue(daily_attrs_price_total_sum: np.ndarray) -> float:
    """Total revenue for quarter from daily aggregates"""
    return round(np.sum(daily_attrs_price_total_sum), 2)

def quarter_days_active(daily_attrs_trans_count: np.ndarray) -> int:
    """Number of days with transactions"""
    return np.sum(daily_attrs_trans_count > 0)

def quarter_peak_day(dt_date: np.ndarray,
                     daily_attrs_price_total_sum: np.ndarray) -> str:
    """Day with highest sales in quarter"""
    peak_idx = np.argmax(daily_attrs_price_total_sum)
    return dt_date[peak_idx].strftime('%Y-%m-%d')

# Features
features = {
    'quarter_revenue': quarter_revenue,
    'quarter_days_active': quarter_days_active,
    'quarter_peak_day': quarter_peak_day
}

# Configuration
cfg_quarterly = {
    'model_name': 'quarterly',
    'group_by': ['dt_year', 'dt_quarter'],
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features,
    'external_data': {
        'daily_attrs': {
            'source': 'daily_attrs',  # Uses Level 1 as input
            'join_on': ['dt_date'],
            'columns': None
        }
    }
}

# Execute
result = executor.execute(ctx, cfg_quarterly)
ctx.add_dataset('quarterly_attrs', result)
ctx.save()
```

## Checklist

- [ ] Defined input dataset (which level?)
- [ ] Designed aggregation logic (grouping + metrics)
- [ ] Created feature functions with type hints
- [ ] Configured model (group_by, features, external_data if needed)
- [ ] Determined save/load strategy
- [ ] Updated pipeline execution sequence
- [ ] Documented in model specs
- [ ] Created integration test
- [ ] Updated Test Manifest
- [ ] Updated CHANGELOG.md
- [ ] Updated FEATURE_IMPLEMENTATIONS.md

## Common Considerations

### Should this be a new level or modify existing?

**Create new level if:**
- Different aggregation dimension (e.g., daily → weekly)
- Serves different analytical purpose
- Will be reused by multiple downstream models

**Modify existing if:**
- Just adding columns to current level
- Same grouping, new metrics
- Fixing bugs or improving existing features

### Should input be Level 0 or higher level?

**Use Level 0 (raw transactions) if:**
- Need access to individual transactions
- Performing new type of aggregation
- Computing filters or row-level features first

**Use higher level (e.g., daily) if:**
- Aggregating already-aggregated data
- Performance optimization (less data)
- Building on previous computations

### SQL vs Python?

**Current implementation:** Python (pandas/numpy)

**Future consideration:** SQL for very large datasets
- Better performance at scale
- Direct database integration
- More familiar to data analysts

**Document approach in:** `ai/specs/model/aggr_arch.md`

## Related Guides

- [Implementing New Model](implementing_new_model.md)
- [Configuring External Data](configuring_external_data.md)
- [Data Flow Pipeline](../../references/data_flow_pipeline.md)

## Related Documentation

- Model specs: `ai/specs/model/tech_specs.md`
- Aggregation architecture: `ai/specs/model/aggr_arch.md`
- Data flow: `ai/specs/model/data_flow.md`
