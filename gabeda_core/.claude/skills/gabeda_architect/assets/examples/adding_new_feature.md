# Task Guide: Adding a New Feature

## Overview

This guide walks through adding a new filter (row-level) or attribute (aggregated) to an existing or new model.

## Prerequisites

- [ ] Understand [Feature Types](../../references/feature_types.md)
- [ ] Review [4-Case Logic](../../references/4_case_logic.md)
- [ ] Check [Dependency Resolution](../../references/dependency_resolution.md)

## Steps

### 1. Determine Feature Type

**Is it a Filter or Attribute?**

**Choose Filter if:**
- Operates on individual rows/transactions
- Extracts components from raw data
- Applies business rules per transaction
- Compares row value to aggregated value (Case 2)

**Choose Attribute if:**
- Summarizes across multiple transactions
- Calculates totals, averages, counts
- Computes statistics (std, min, max, median)
- Builds on other attributes (Case 4)

### 2. Define Function with Type Hints

**Filter Example:**
```python
def is_weekend(in_dt: datetime) -> bool:
    """Check if transaction occurred on weekend"""
    return in_dt.weekday() >= 5  # Saturday=5, Sunday=6
```

**Attribute Example:**
```python
def prod_price_std(in_price_total: np.ndarray) -> float:
    """Standard deviation of transaction prices"""
    return np.std(in_price_total)
```

**Case 2 Filter (using attribute):**
```python
def above_product_avg(in_price_total: float, prod_price_avg: float) -> bool:
    """Flag if transaction price exceeds product average"""
    return in_price_total > prod_price_avg
```

**Case 4 Attribute (composition):**
```python
def margin_pct(prod_revenue_sum: float, prod_cost_sum: float) -> float:
    """Calculate margin percentage from revenue and cost"""
    if prod_revenue_sum == 0:
        return 0.0
    return ((prod_revenue_sum - prod_cost_sum) / prod_revenue_sum) * 100
```

**CRITICAL:** Always include type hints - the system uses them to detect feature type!

### 3. Identify Dependencies

**What does your feature need as inputs?**

**Input columns (base case):**
- Columns from raw data: `in_price_total`, `in_quantity`, `in_dt`, etc.
- Automatically available

**Other features (dependencies):**
- Must be computed first
- Example: `margin_pct` depends on `prod_revenue_sum` and `prod_cost_sum`

**External columns (from external_data):**
- Must configure external_data in model config
- Remember naming rules: join keys NOT prefixed, others ARE prefixed
- Example: `daily_attrs_price_total_sum`

### 4. Register Feature in Dictionary

```python
features = {
    # Existing features
    'prod_price_sum': prod_price_sum,
    'prod_quantity_avg': prod_quantity_avg,

    # New feature
    'prod_price_std': prod_price_std,  # Add here
}
```

### 5. Add to output_cols

```python
cfg_model = {
    'model_name': 'product_analysis',
    'group_by': ['in_product_id'],
    'row_id': 'in_trans_id',
    'output_cols': [
        'prod_price_sum',
        'prod_quantity_avg',
        'prod_price_std'  # Add here
    ],
    'features': features
}
```

### 6. Test Dependency Resolution

```python
from src.features.resolver import DependencyResolver

# Create resolver
resolver = DependencyResolver(features)

# Check dependencies
deps = resolver.get_dependencies('prod_price_std')
print(f"Dependencies: {deps}")

# Get execution order
order = resolver.resolve()
print(f"Execution order: {order}")
```

Expected output:
```
Dependencies: ['in_price_total']
Execution order: ['prod_price_sum', 'prod_quantity_avg', 'prod_price_std']
```

### 7. Handle Edge Cases

**Always handle division by zero:**
```python
def avg_price_per_unit(prod_price_sum: float, prod_quantity_sum: int) -> float:
    """Average price per unit sold"""
    if prod_quantity_sum == 0:
        return 0.0
    return prod_price_sum / prod_quantity_sum
```

**Handle null values:**
```python
def margin_pct(revenue: float, cost: float) -> float:
    """Margin percentage"""
    if revenue is None or revenue == 0:
        return 0.0
    if cost is None:
        cost = 0.0
    return ((revenue - cost) / revenue) * 100
```

**Handle empty arrays (for attributes):**
```python
def prod_price_avg(in_price_total: np.ndarray) -> float:
    """Average transaction price"""
    if len(in_price_total) == 0:
        return 0.0
    return np.mean(in_price_total)
```

### 8. Test the Feature

**Create test file:** `test/unit/features/test_my_feature.py`

```python
import pytest
import numpy as np

def test_prod_price_std():
    """Test price standard deviation calculation"""
    # Setup
    prices = np.array([10.0, 20.0, 30.0, 40.0, 50.0])

    # Execute
    result = prod_price_std(prices)

    # Assert
    expected = np.std(prices)
    assert abs(result - expected) < 0.01

def test_prod_price_std_single_value():
    """Test with single value (edge case)"""
    prices = np.array([10.0])
    result = prod_price_std(prices)
    assert result == 0.0  # Std of single value is 0

def test_prod_price_std_empty():
    """Test with empty array (edge case)"""
    prices = np.array([])
    result = prod_price_std(prices)
    assert result == 0.0 or np.isnan(result)
```

**Update Test Manifest:**
Add entry to `ai/testing/TEST_MANIFEST.md`

## If Using External Data

### Configure External Data in Model

```python
cfg_model = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features,

    # Add this section
    'external_data': {
        'daily_attrs': {
            'source': 'daily_attrs',  # Dataset name in context
            'join_on': ['dt_date'],   # Join key (NOT prefixed)
            'columns': None           # All columns (will be prefixed)
        }
    }
}
```

### Use Correct Column Names

**Remember:**
- Join keys: NO prefix (e.g., `dt_date`)
- Regular columns: WITH prefix (e.g., `daily_attrs_price_total_sum`)

```python
def weekly_avg(daily_attrs_price_total_sum: np.ndarray) -> float:
    """
    Average daily sales for the week

    Column naming:
    - daily_attrs_price_total_sum: prefixed (regular column)
    """
    return round(np.mean(daily_attrs_price_total_sum), 2)

def peak_day(dt_date: np.ndarray, daily_attrs_price_total_sum: np.ndarray) -> str:
    """
    Find day with highest sales

    Column naming:
    - dt_date: NOT prefixed (join key)
    - daily_attrs_price_total_sum: prefixed (regular column)
    """
    peak_idx = np.argmax(daily_attrs_price_total_sum)
    return dt_date[peak_idx].strftime('%Y-%m-%d')
```

**Reference:** [External Data Integration](../../references/external_data_integration.md)

## Checklist

- [ ] Determined feature type (filter vs attribute)
- [ ] Defined function with proper type hints
- [ ] Identified all dependencies
- [ ] Registered in features dictionary
- [ ] Added to output_cols list
- [ ] Tested dependency resolution
- [ ] Handled edge cases (division by zero, nulls, empty arrays)
- [ ] Created unit tests
- [ ] Tests are repeatable
- [ ] Updated Test Manifest
- [ ] If using external data: configured external_data section
- [ ] If using external data: verified column naming (prefix rules)
- [ ] Updated CHANGELOG.md
- [ ] Updated FEATURE_IMPLEMENTATIONS.md

## Common Pitfalls

1. **Missing type hints** - System can't detect feature type
2. **Wrong type hint** - Using `float` instead of `np.ndarray` for attribute
3. **No edge case handling** - Division by zero crashes execution
4. **Wrong external column prefix** - Join keys should NOT be prefixed
5. **Circular dependency** - Feature depends on itself directly or indirectly
6. **Missing external_data config** - Feature uses external column but not configured

## Related Guides

- [Implementing New Model](implementing_new_model.md)
- [Configuring External Data](configuring_external_data.md)
- [Troubleshooting](../../references/troubleshooting.md)

## Examples

See working examples in:
- `notebooks/from_store/02_1_week.ipynb` - Cell 13 (feature definitions)
- `notebooks/from_store/03_consolidated_all_models.ipynb` - Multiple feature examples
- `notebooks/development/` - Feature development notebooks
