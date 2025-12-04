# Troubleshooting - Common Error Patterns

## Overview

This guide covers the most common errors encountered when implementing models and features, with detailed solutions and debugging steps.

---

## Error: "Argument 'column_name' not found for feature 'feature_name'"

### Most Common Causes

#### 1. External Column Wrong Prefix

**Problem:** Join keys should NOT be prefixed, but regular columns SHOULD be.

**Example Error:**
```
ArgumentError: Argument 'daily_attrs_dt_date' not found for feature 'peak_sales_day'
```

**Root Cause:** Join key `dt_date` was incorrectly prefixed

**Solution:**
```python
# WRONG
def peak_sales_day(daily_attrs_dt_date: np.ndarray,
                   daily_attrs_price_total_sum: np.ndarray) -> str:
    pass

# CORRECT
def peak_sales_day(dt_date: np.ndarray,  # Join key - NO prefix
                   daily_attrs_price_total_sum: np.ndarray) -> str:  # Regular - HAS prefix
    peak_idx = np.argmax(daily_attrs_price_total_sum)
    return dt_date[peak_idx].strftime('%Y-%m-%d')
```

**Reference:** [External Data Integration](external_data_integration.md)

---

#### 2. Missing External Data Config

**Problem:** Feature uses external column but config doesn't include the dataset.

**Example Error:**
```
ArgumentError: Argument 'daily_attrs_price_total_sum' not found for feature 'weekly_revenue'
```

**Root Cause:** `external_data` section missing from model config

**Solution:**
```python
# WRONG - Missing external_data
cfg_model = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'features': features  # Features use daily_attrs columns but not configured!
}

# CORRECT - Include external_data
cfg_model = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'features': features,
    'external_data': {
        'daily_attrs': {
            'source': 'daily_attrs',  # Dataset must exist in context
            'join_on': ['dt_date'],
            'columns': None
        }
    }
}
```

**Verification:**
```python
# Check dataset exists
print(ctx.list_datasets())
# Should include 'daily_attrs'
```

---

#### 3. Typo in Column Name

**Problem:** Column name spelled incorrectly or case mismatch.

**Example Error:**
```
ArgumentError: Argument 'daily_attrs_total_price' not found for feature 'weekly_revenue'
```

**Root Cause:** Column is actually named `price_total_sum`, not `total_price`

**Solution:**
```python
# Check exact column names in external dataset
ext_df = ctx.get_dataset('daily_attrs')
print(ext_df.columns.tolist())
# ['dt_date', 'price_total_sum', 'cost_total_sum', ...]

# WRONG
def weekly_revenue(daily_attrs_total_price: np.ndarray) -> float:
    pass

# CORRECT
def weekly_revenue(daily_attrs_price_total_sum: np.ndarray) -> float:
    return np.sum(daily_attrs_price_total_sum)
```

---

#### 4. Wrong Dataset Alias

**Problem:** Using wrong prefix based on config alias.

**Example Error:**
```
ArgumentError: Argument 'daily_price_total_sum' not found for feature 'weekly_revenue'
```

**Root Cause:** Config uses `'daily_attrs'` as alias, not `'daily'`

**Solution:**
```python
# Check config alias
print(cfg_model['external_data'].keys())
# ['daily_attrs']  <- This is the prefix to use

# WRONG - Using 'daily' prefix
def weekly_revenue(daily_price_total_sum: np.ndarray) -> float:
    pass

# CORRECT - Using 'daily_attrs' prefix
def weekly_revenue(daily_attrs_price_total_sum: np.ndarray) -> float:
    return np.sum(daily_attrs_price_total_sum)
```

---

### Debugging Steps

```python
# Step 1: Check input dataset columns
print("Input columns:")
print(ctx.get_dataset('transactions_filters').columns.tolist())

# Step 2: Check external dataset columns
print("\nExternal dataset columns:")
print(ctx.get_dataset('daily_attrs').columns.tolist())

# Step 3: Verify join keys in config
print("\nJoin keys:")
print(cfg_model['external_data']['daily_attrs']['join_on'])

# Step 4: Check dataset alias (prefix)
print("\nDataset aliases:")
print(list(cfg_model['external_data'].keys()))

# Step 5: Remember naming rules
print("\nNaming rules:")
print("- Join keys: NO prefix (e.g., 'dt_date')")
print("- Other columns: WITH prefix (e.g., 'daily_attrs_price_total_sum')")
```

---

## Error: "Circular dependency detected"

### Problem

Features depend on each other in a loop.

### Example Error
```
CircularDependencyError: Circular dependency detected: feature_a → feature_b → feature_a
```

### Root Cause

```python
# BAD - Circular dependency
def feature_a(feature_b: float) -> float:
    return feature_b * 2

def feature_b(feature_a: float) -> float:
    return feature_a / 2
```

### Solution

Restructure features to remove circular dependency:

```python
# GOOD - Linear dependency
def base_value(in_price_total: float) -> float:
    return in_price_total

def feature_a(base_value: float) -> float:
    return base_value * 2

def feature_b(base_value: float) -> float:
    return base_value / 2
```

---

## Error: "KeyError: 'dataset_name'"

### Problem

Trying to access dataset that doesn't exist in context.

### Example Error
```
KeyError: 'daily_attrs'
```

### Root Cause

Dataset was never added to context before model execution.

### Solution

```python
# Check what datasets exist
print(ctx.list_datasets())

# If missing, ensure it was created in previous step
# Example: Daily model must run BEFORE weekly model
result_daily = executor.execute(ctx, cfg_daily)
ctx.add_dataset('daily_attrs', result_daily)  # CRITICAL: Add to context

# Now weekly model can use it
result_weekly = executor.execute(ctx, cfg_weekly)
```

---

## Error: "ValueError: Length mismatch"

### Problem

Feature function returns wrong number of values for aggregation.

### Example Error
```
ValueError: Length mismatch: Expected 10, got 1
```

### Root Cause

Returning scalar when array expected, or vice versa.

### Solution

```python
# WRONG - Returns scalar for each row instead of aggregation
def prod_price_sum(in_price_total: np.ndarray) -> float:
    return in_price_total  # Returns array, not scalar!

# CORRECT - Returns single value per group
def prod_price_sum(in_price_total: np.ndarray) -> float:
    return np.sum(in_price_total)  # Single value

# WRONG - Returns array for filter
def is_expensive(in_price_total: float) -> bool:
    return [in_price_total > 1000]  # Returns list!

# CORRECT - Returns scalar for filter
def is_expensive(in_price_total: float) -> bool:
    return in_price_total > 1000  # Single boolean
```

---

## Error: "TypeError: unsupported operand type(s)"

### Problem

Performing operations on incompatible types (e.g., dividing by None).

### Example Error
```
TypeError: unsupported operand type(s) for /: 'float' and 'NoneType'
```

### Root Cause

Missing null checks or type validation.

### Solution

```python
# WRONG - No null check
def margin_pct(revenue: float, cost: float) -> float:
    return ((revenue - cost) / revenue) * 100

# CORRECT - Handle edge cases
def margin_pct(revenue: float, cost: float) -> float:
    if revenue == 0 or revenue is None:
        return 0.0
    if cost is None:
        cost = 0.0
    return ((revenue - cost) / revenue) * 100
```

---

## Error: "AttributeError: 'DataFrame' object has no attribute 'strftime'"

### Problem

Calling method on wrong object type.

### Example Error
```
AttributeError: 'DataFrame' object has no attribute 'strftime'
```

### Root Cause

Treating array as single value.

### Solution

```python
# WRONG - Calling scalar method on array
def peak_sales_day(dt_date: np.ndarray) -> str:
    return dt_date.strftime('%Y-%m-%d')  # dt_date is array!

# CORRECT - Extract single value first
def peak_sales_day(dt_date: np.ndarray, daily_attrs_price_total_sum: np.ndarray) -> str:
    peak_idx = np.argmax(daily_attrs_price_total_sum)
    peak_date = dt_date.iloc[peak_idx] if hasattr(dt_date, 'iloc') else dt_date[peak_idx]
    return peak_date.strftime('%Y-%m-%d')
```

---

## Error: "ModuleNotFoundError: No module named 'src'"

### Problem

Import path incorrect.

### Root Cause

Running from wrong directory or PYTHONPATH not set.

### Solution

```bash
# Ensure you're in project root
cd /path/to/khujta_ai_business

# Or set PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:/path/to/khujta_ai_business"
```

---

## Error: "FileNotFoundError: Context directory not found"

### Problem

Trying to load context that doesn't exist.

### Root Cause

Context was never saved or wrong client name used.

### Solution

```python
# Check what contexts exist
import os
contexts = os.listdir('contexts/')
print(contexts)

# WRONG - Typo in client name
ctx = GabedaContext.load('auto_parte')  # Missing 's'

# CORRECT
ctx = GabedaContext.load('auto_partes')

# Or create new context if needed
ctx = GabedaContext('auto_partes', 'transactions')
```

---

## Debugging Checklist

When encountering errors, systematically check:

### 1. Configuration
- [ ] All required fields present in base config
- [ ] Model config includes necessary `external_data` section
- [ ] Dataset aliases match between config and feature functions
- [ ] Join keys correctly specified

### 2. Data Availability
- [ ] Input dataset exists and loaded
- [ ] External datasets exist in context
- [ ] Column names match exactly (case-sensitive)
- [ ] Data types are correct

### 3. Feature Functions
- [ ] Type hints are correct (scalar vs array)
- [ ] Return types match expectations
- [ ] Null checks for edge cases
- [ ] Dependencies exist and resolvable

### 4. Execution Order
- [ ] Dependencies run before dependent features
- [ ] External datasets created before use
- [ ] Context saved between steps

### 5. Column Naming
- [ ] Join keys NOT prefixed
- [ ] Regular external columns ARE prefixed
- [ ] Prefix matches dataset alias in config

---

## Getting Help

### Enable Debug Logging

```python
# Set log level to DEBUG for verbose output
base_cfg = {
    'log_level': 'DEBUG',  # Instead of 'INFO'
    # ... rest of config
}
```

### Inspect Intermediate Results

```python
# After each step, check what's in context
print(ctx.list_datasets())

# Check dataset contents
df = ctx.get_dataset('dataset_name')
print(df.head())
print(df.columns.tolist())
print(df.dtypes)
```

### Use Try-Except for Detailed Errors

```python
try:
    result = executor.execute(ctx, cfg_model)
except Exception as e:
    print(f"Error type: {type(e).__name__}")
    print(f"Error message: {str(e)}")
    import traceback
    traceback.print_exc()
```

---

## Related Files

- [External Data Integration](external_data_integration.md) - Column naming rules
- [4-Case Logic](4_case_logic.md) - Execution model
- [Configuration Patterns](configuration_patterns.md) - Config structure
- [Feature Types](feature_types.md) - Filter vs attribute signatures
- [Testing Guidelines](testing_guidelines.md) - How to write tests to prevent errors
