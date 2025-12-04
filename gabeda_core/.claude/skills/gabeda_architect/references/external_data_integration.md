# External Data Integration - Column Naming Rules

## Overview

When external datasets are joined via the `external_data` configuration, columns follow specific naming conventions. Understanding these rules is **CRITICAL** for writing correct feature functions.

## Column Naming Rules

### The Rule

| Column Type | Original Name | After Merge | Prefixed? |
|-------------|---------------|-------------|-----------|
| **Join key** | `dt_date` | `dt_date` | ❌ NO |
| **Regular column** | `price_total_sum` | `daily_attrs_price_total_sum` | ✅ YES |

### Why Join Keys Aren't Prefixed

1. **Needed for the join operation** - Can't rename before the merge
2. **Shared across datasets** - Both datasets have the same column after merge
3. **No naming conflict** - Only one `dt_date` column exists after merge

### Why Regular Columns ARE Prefixed

1. **Prevent naming conflicts** - Multiple datasets may have same column names
2. **Clear data provenance** - Know which dataset each column came from
3. **Enable multi-source joins** - Can join multiple datasets safely

---

## Configuration Example

```python
cfg_product = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features,

    'external_data': {
        'daily_attrs': {                    # This is the PREFIX
            'source': 'daily_attrs',         # Dataset name in context
            'join_on': ['dt_date'],          # Join key (NOT prefixed)
            'columns': None                  # None = ALL columns (will be prefixed)
        }
    }
}
```

### What Happens During Merge

**Before merge:**
- Input data has: `dt_date`, `in_trans_id`, `in_product_id`, etc.
- External data (`daily_attrs`) has: `dt_date`, `price_total_sum`, `cost_total_sum`, `trans_count`

**After merge:**
- Join key: `dt_date` (unchanged)
- External columns: `daily_attrs_price_total_sum`, `daily_attrs_cost_total_sum`, `daily_attrs_trans_count`

---

## Feature Function Examples

### Example 1: Using External Columns

```python
def average_daily_sales(daily_attrs_price_total_sum: np.ndarray) -> float:
    """
    Calculate average of daily sales totals

    Column naming:
    - Original: price_total_sum
    - After merge: daily_attrs_price_total_sum (prefixed)
    """
    return round(np.mean(daily_attrs_price_total_sum), 2)
```

### Example 2: Using Join Key and External Column

```python
def peak_sales_day(dt_date: np.ndarray, daily_attrs_price_total_sum: np.ndarray) -> str:
    """
    Find the day with highest sales

    Column naming:
    - dt_date: NO prefix (it's the join key)
    - daily_attrs_price_total_sum: HAS prefix (regular external column)
    """
    peak_idx = np.argmax(daily_attrs_price_total_sum)
    peak_date = dt_date.iloc[peak_idx] if hasattr(dt_date, 'iloc') else dt_date[peak_idx]
    return peak_date.strftime('%Y-%m-%d')
```

### Example 3: Multiple External Columns

```python
def week_margin_pct(daily_attrs_price_total_sum: np.ndarray,
                    daily_attrs_cost_total_sum: np.ndarray) -> float:
    """
    Calculate weekly margin percentage from daily aggregates

    Both columns are prefixed with 'daily_attrs_'
    """
    total_revenue = np.sum(daily_attrs_price_total_sum)
    total_cost = np.sum(daily_attrs_cost_total_sum)

    if total_revenue == 0:
        return 0.0

    return round(((total_revenue - total_cost) / total_revenue) * 100, 2)
```

### Example 4: Mixing Input and External Data

```python
def weekly_growth_rate(in_price_total: np.ndarray,
                       daily_attrs_price_total_sum: np.ndarray) -> float:
    """
    Compare weekly total to average daily total

    Column naming:
    - in_price_total: Input column (starts with 'in_')
    - daily_attrs_price_total_sum: External column (prefixed)
    """
    weekly_total = np.sum(in_price_total)
    avg_daily = np.mean(daily_attrs_price_total_sum)

    if avg_daily == 0:
        return 0.0

    return round((weekly_total / (avg_daily * 7) - 1) * 100, 2)
```

---

## Multiple External Datasets

### Configuration

```python
cfg_model = {
    'external_data': {
        'daily': {
            'source': 'daily_attrs',
            'join_on': ['dt_date'],
            'columns': None
        },
        'product': {
            'source': 'product_catalog',
            'join_on': ['in_product_id'],
            'columns': ['category', 'brand']
        }
    }
}
```

### Resulting Column Names

**From 'daily' dataset:**
- Join key: `dt_date` (no prefix)
- Columns: `daily_price_total_sum`, `daily_trans_count`, etc.

**From 'product' dataset:**
- Join key: `in_product_id` (no prefix)
- Columns: `product_category`, `product_brand`

### Feature Function Using Both

```python
def category_daily_avg(daily_price_total_sum: np.ndarray,
                       product_category: np.ndarray) -> float:
    """
    Average daily sales for product category

    Columns from two different external datasets:
    - daily_price_total_sum: from 'daily' dataset
    - product_category: from 'product' dataset
    """
    return round(np.mean(daily_price_total_sum), 2)
```

---

## Implementation Reference

### Module Location
`src/execution/groupby.py:239`

### Key Code

```python
# Line 239 in groupby.py
cols_to_merge = [c for c in ext_df.columns if c not in join_cols]

# This line excludes join keys from prefixing
# Only regular columns get the dataset prefix
```

### Merge Process

1. Extract join keys from external dataset
2. Identify regular columns (all except join keys)
3. Prefix regular columns with dataset alias
4. Merge on join keys (unprefixed)

---

## Debugging Column Naming Issues

### Error: "Argument 'column_name' not found"

**Most common causes:**

1. **Wrong prefix on join key**
   ```python
   # WRONG
   def my_feature(daily_attrs_dt_date: np.ndarray) -> float:
       pass

   # CORRECT
   def my_feature(dt_date: np.ndarray) -> float:
       pass
   ```

2. **Missing prefix on regular column**
   ```python
   # WRONG
   def my_feature(price_total_sum: np.ndarray) -> float:
       pass

   # CORRECT
   def my_feature(daily_attrs_price_total_sum: np.ndarray) -> float:
       pass
   ```

3. **Wrong dataset alias**
   ```python
   # Config uses 'daily_attrs' as alias
   'external_data': {
       'daily_attrs': {...}
   }

   # WRONG
   def my_feature(daily_price_total_sum: np.ndarray) -> float:
       pass

   # CORRECT
   def my_feature(daily_attrs_price_total_sum: np.ndarray) -> float:
       pass
   ```

### Debugging Steps

```python
# 1. List all datasets in context
print(ctx.list_datasets())

# 2. Check input dataset columns
print(ctx.get_dataset('transactions_filters').columns.tolist())

# 3. Check external dataset columns
print(ctx.get_dataset('daily_attrs').columns.tolist())

# 4. Verify join keys in config
print(cfg_model['external_data']['daily_attrs']['join_on'])

# 5. Check merged dataset columns (after execution)
result_df = ctx.get_dataset('your_model_name')
print(result_df.columns.tolist())
```

---

## Best Practices

### 1. Use Descriptive Aliases

```python
# GOOD - Clear what data this is
'external_data': {
    'daily_summary': {...},
    'product_catalog': {...},
    'customer_profile': {...}
}

# BAD - Ambiguous
'external_data': {
    'data1': {...},
    'ext': {...}
}
```

### 2. Document Column Sources

```python
def my_feature(daily_summary_revenue: np.ndarray,
               product_catalog_category: np.ndarray) -> float:
    """
    Calculate category revenue

    Args:
        daily_summary_revenue: Total revenue per day (from daily_summary)
        product_catalog_category: Product category (from product_catalog)
    """
    pass
```

### 3. Verify Columns Exist

```python
# Before execution
ext_df = ctx.get_dataset('daily_attrs')
required_cols = ['price_total_sum', 'cost_total_sum', 'trans_count']

for col in required_cols:
    if col not in ext_df.columns:
        raise ValueError(f"Required column '{col}' not found in daily_attrs")
```

---

## Related Files

- [Configuration Patterns](configuration_patterns.md) - How to configure external data
- [Feature Types](feature_types.md) - Writing feature functions
- [Troubleshooting](troubleshooting.md) - Common error patterns
- [4-Case Logic](4_case_logic.md) - How external data fits into execution
