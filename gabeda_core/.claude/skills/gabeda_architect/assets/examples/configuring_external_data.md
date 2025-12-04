# Task Guide: Configuring External Data

## Overview

This guide walks through configuring external datasets for joining with your model's input data.

## Prerequisites

- [ ] Review [External Data Integration](../../references/external_data_integration.md)
- [ ] Understand [Configuration Patterns](../../references/configuration_patterns.md)
- [ ] Know [Column Naming Rules](../../references/external_data_integration.md#column-naming-rules)

## Steps

### 1. Verify External Dataset Exists

**Check context datasets:**
```python
# List all available datasets
print(ctx.list_datasets())

# Expected output:
# ['raw', 'transactions_filters', 'daily_attrs', ...]
```

**If dataset doesn't exist:**
- Create it first by running the appropriate model
- Example: Daily model must run BEFORE weekly model that uses `daily_attrs`

```python
# Create daily aggregation first
result_daily = executor.execute(ctx, cfg_daily)
ctx.add_dataset('daily_attrs', result_daily)

# Now weekly model can use it
result_weekly = executor.execute(ctx, cfg_weekly)
```

### 2. Inspect External Dataset Columns

```python
# Get the dataset
ext_df = ctx.get_dataset('daily_attrs')

# Check columns
print(ext_df.columns.tolist())

# Check data types
print(ext_df.dtypes)

# Preview data
print(ext_df.head())
```

### 3. Identify Join Keys

**What columns link the datasets?**

Common join keys:
- `dt_date` - For time-based joins
- `in_product_id` - For product-level joins
- `in_customer_id` - For customer-level joins
- Composite: `['in_product_id', 'dt_date']` - Product per day

**Verify join keys exist in BOTH datasets:**
```python
# Input dataset
input_df = ctx.get_dataset('transactions_filters')
print("Input columns:", input_df.columns.tolist())

# External dataset
ext_df = ctx.get_dataset('daily_attrs')
print("External columns:", ext_df.columns.tolist())

# Check overlap
join_key = 'dt_date'
assert join_key in input_df.columns, f"{join_key} not in input"
assert join_key in ext_df.columns, f"{join_key} not in external"
```

### 4. Configure external_data Section

**Basic configuration:**
```python
cfg_model = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features,

    # External data configuration
    'external_data': {
        'daily_attrs': {                    # Dataset alias (used as prefix)
            'source': 'daily_attrs',         # Dataset name in context
            'join_on': ['dt_date'],          # Join key(s)
            'columns': None                  # None = ALL columns
        }
    }
}
```

**With specific columns only:**
```python
'external_data': {
    'daily_attrs': {
        'source': 'daily_attrs',
        'join_on': ['dt_date'],
        'columns': ['price_total_sum', 'cost_total_sum', 'trans_count']
    }
}
```

**Multiple external datasets:**
```python
'external_data': {
    'daily': {
        'source': 'daily_attrs',
        'join_on': ['dt_date'],
        'columns': None
    },
    'product_catalog': {
        'source': 'product_master',
        'join_on': ['in_product_id'],
        'columns': ['category', 'brand', 'supplier']
    }
}
```

### 5. Understand Column Naming After Merge

**CRITICAL:** Column names change after merge based on type.

**Naming rules:**

| Column Type | Original | After Merge | Prefixed? |
|-------------|----------|-------------|-----------|
| **Join key** | `dt_date` | `dt_date` | ❌ NO |
| **Regular** | `price_total_sum` | `daily_attrs_price_total_sum` | ✅ YES |

**Why:**
- **Join keys:** Needed for merge, shared by both datasets → no prefix
- **Regular columns:** Prevent naming conflicts, show data source → prefixed with dataset alias

### 6. Write Feature Functions with Correct Names

**Using join key (NOT prefixed):**
```python
def peak_sales_day(dt_date: np.ndarray,
                   daily_attrs_price_total_sum: np.ndarray) -> str:
    """
    Find day with highest sales

    Args:
        dt_date: NO prefix (it's the join key)
        daily_attrs_price_total_sum: HAS prefix (regular column)
    """
    peak_idx = np.argmax(daily_attrs_price_total_sum)
    peak_date = dt_date.iloc[peak_idx] if hasattr(dt_date, 'iloc') else dt_date[peak_idx]
    return peak_date.strftime('%Y-%m-%d')
```

**Using regular columns (ARE prefixed):**
```python
def weekly_margin(daily_attrs_price_total_sum: np.ndarray,
                  daily_attrs_cost_total_sum: np.ndarray) -> float:
    """
    Calculate weekly margin from daily totals

    Args:
        daily_attrs_price_total_sum: Total daily revenue (prefixed)
        daily_attrs_cost_total_sum: Total daily cost (prefixed)
    """
    total_revenue = np.sum(daily_attrs_price_total_sum)
    total_cost = np.sum(daily_attrs_cost_total_sum)

    if total_revenue == 0:
        return 0.0

    return round(((total_revenue - total_cost) / total_revenue) * 100, 2)
```

**Multiple external datasets:**
```python
def category_performance(daily_price_total_sum: np.ndarray,
                        product_catalog_category: np.ndarray) -> float:
    """
    Columns from different external datasets:
    - daily_price_total_sum: from 'daily' dataset
    - product_catalog_category: from 'product_catalog' dataset
    """
    return round(np.mean(daily_price_total_sum), 2)
```

### 7. Debug Column Naming Issues

**If you get "Argument not found" error:**

```python
# Step 1: List input columns
input_df = ctx.get_dataset('transactions_filters')
print("Input columns:")
print(input_df.columns.tolist())

# Step 2: List external columns
ext_df = ctx.get_dataset('daily_attrs')
print("\nExternal columns:")
print(ext_df.columns.tolist())

# Step 3: Check join keys
print("\nJoin keys:")
print(cfg_model['external_data']['daily_attrs']['join_on'])

# Step 4: Check dataset alias
print("\nDataset alias (prefix):")
print(list(cfg_model['external_data'].keys()))

# Step 5: Verify naming
print("\nExpected column names after merge:")
print("- Join key: dt_date (NO prefix)")
print("- Regular: daily_attrs_price_total_sum (HAS prefix)")
```

**Common mistakes:**
```python
# WRONG - Prefixing join key
def my_feature(daily_attrs_dt_date: np.ndarray) -> float:
    pass

# CORRECT - Join key NOT prefixed
def my_feature(dt_date: np.ndarray) -> float:
    pass

# WRONG - Missing prefix on regular column
def my_feature(price_total_sum: np.ndarray) -> float:
    pass

# CORRECT - Regular column HAS prefix
def my_feature(daily_attrs_price_total_sum: np.ndarray) -> float:
    pass

# WRONG - Wrong dataset alias
def my_feature(daily_price_total_sum: np.ndarray) -> float:  # Config uses 'daily_attrs'
    pass

# CORRECT - Matches config alias
def my_feature(daily_attrs_price_total_sum: np.ndarray) -> float:
    pass
```

### 8. Test External Data Join

```python
# Execute model
result = executor.execute(ctx, cfg_model)

# Verify merge worked
print(f"Result shape: {result.shape}")
print(f"Result columns: {result.columns.tolist()}")

# Check if external columns present
assert 'daily_attrs_price_total_sum' in result.columns
print("✓ External data merged successfully")

# Verify no nulls from join (if expecting full match)
assert result['daily_attrs_price_total_sum'].notna().all()
print("✓ No missing values from join")
```

## Example: Complete Configuration

### Scenario
Create a weekly model that uses daily aggregates for comparison.

### External Dataset (daily_attrs)
```
Columns: ['dt_date', 'price_total_sum', 'cost_total_sum', 'trans_count']
```

### Configuration

```python
# Feature functions
def weekly_revenue(daily_attrs_price_total_sum: np.ndarray) -> float:
    """Total revenue for week"""
    return round(np.sum(daily_attrs_price_total_sum), 2)

def weekly_margin_pct(daily_attrs_price_total_sum: np.ndarray,
                      daily_attrs_cost_total_sum: np.ndarray) -> float:
    """Margin percentage for week"""
    total_revenue = np.sum(daily_attrs_price_total_sum)
    total_cost = np.sum(daily_attrs_cost_total_sum)
    if total_revenue == 0:
        return 0.0
    return round(((total_revenue - total_cost) / total_revenue) * 100, 2)

def peak_sales_day(dt_date: np.ndarray,
                   daily_attrs_price_total_sum: np.ndarray) -> str:
    """Day with highest sales"""
    peak_idx = np.argmax(daily_attrs_price_total_sum)
    return dt_date[peak_idx].strftime('%Y-%m-%d')

def avg_daily_sales(daily_attrs_price_total_sum: np.ndarray) -> float:
    """Average daily sales"""
    return round(np.mean(daily_attrs_price_total_sum), 2)

# Features dictionary
features = {
    'weekly_revenue': weekly_revenue,
    'weekly_margin_pct': weekly_margin_pct,
    'peak_sales_day': peak_sales_day,
    'avg_daily_sales': avg_daily_sales
}

# Model configuration
cfg_weekly = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features,
    'external_data': {
        'daily_attrs': {
            'source': 'daily_attrs',
            'join_on': ['dt_date'],
            'columns': None
        }
    }
}

# Execute
result = executor.execute(ctx, cfg_weekly)
```

## Checklist

- [ ] External dataset exists in context
- [ ] Inspected external dataset columns
- [ ] Identified correct join keys
- [ ] Join keys exist in both datasets
- [ ] Configured external_data section
- [ ] Used correct dataset alias
- [ ] Feature functions use correct column names:
  - [ ] Join keys NOT prefixed
  - [ ] Regular columns ARE prefixed
  - [ ] Prefix matches config alias
- [ ] Tested merge works (no errors)
- [ ] Verified output columns present
- [ ] Checked for unexpected nulls from join

## Common Errors

### "Argument 'column_name' not found"
- **Cause:** Wrong prefix (join key prefixed or regular column not prefixed)
- **Solution:** Check naming rules, verify with debugging steps

### "KeyError: 'dataset_name'"
- **Cause:** External dataset doesn't exist in context
- **Solution:** Create dataset first, verify with `ctx.list_datasets()`

### "ValueError: Join keys not found"
- **Cause:** Join key column missing from one of the datasets
- **Solution:** Verify join keys exist in both input and external datasets

## Related Guides

- [Implementing New Model](implementing_new_model.md)
- [Adding New Feature](adding_new_feature.md)
- [Troubleshooting](../../references/troubleshooting.md)

## Implementation Reference

**Module:** `src/execution/groupby.py:239`

```python
# Line 239: Excludes join keys from prefixing
cols_to_merge = [c for c in ext_df.columns if c not in join_cols]
```
