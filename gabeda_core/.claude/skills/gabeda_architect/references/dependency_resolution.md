# Dependency Resolution - DFS Traversal

## Overview

The **DependencyResolver** (`src/features/resolver.py`) uses Depth-First Search (DFS) to automatically determine the correct execution order for features based on their dependencies.

## How It Works

### 1. Dependency Detection

The resolver inspects function signatures to extract dependencies:

```python
def margin_pct(prod_revenue_sum: float, prod_cost_sum: float) -> float:
    """
    margin_pct depends on:
    - prod_revenue_sum
    - prod_cost_sum
    """
    return ((prod_revenue_sum - prod_cost_sum) / prod_revenue_sum) * 100
```

**Detected dependencies:** `['prod_revenue_sum', 'prod_cost_sum']`

### 2. DFS Traversal

The resolver builds a dependency graph and traverses it depth-first:

```
margin_pct
  ├── prod_revenue_sum (attribute)
  │     └── in_price_total (input column - base case)
  └── prod_cost_sum (attribute)
        └── in_cost_total (input column - base case)
```

### 3. Execution Order

DFS ensures dependencies are computed before dependent features:

**Execution order:**
1. `prod_revenue_sum` (no dependencies)
2. `prod_cost_sum` (no dependencies)
3. `margin_pct` (depends on #1 and #2)

## Example: Complex Dependency Chain

### Feature Definitions

```python
# Base attributes
def prod_price_sum(in_price_total: np.ndarray) -> float:
    return np.sum(in_price_total)

def prod_cost_sum(in_cost_total: np.ndarray) -> float:
    return np.sum(in_cost_total)

def prod_trans_count(in_trans_id: np.ndarray) -> int:
    return len(in_trans_id)

# Composed attributes (Case 4)
def margin_total(prod_price_sum: float, prod_cost_sum: float) -> float:
    return prod_price_sum - prod_cost_sum

def avg_trans_value(prod_price_sum: float, prod_trans_count: int) -> float:
    if prod_trans_count == 0:
        return 0.0
    return prod_price_sum / prod_trans_count

# Higher-level composition
def efficiency_score(margin_total: float, avg_trans_value: float) -> float:
    if avg_trans_value == 0:
        return 0.0
    return (margin_total / avg_trans_value) * 100
```

### Dependency Graph

```
efficiency_score
  ├── margin_total
  │     ├── prod_price_sum
  │     │     └── in_price_total (input)
  │     └── prod_cost_sum
  │           └── in_cost_total (input)
  └── avg_trans_value
        ├── prod_price_sum (already computed)
        └── prod_trans_count
              └── in_trans_id (input)
```

### DFS Execution Order

1. `prod_price_sum` (base)
2. `prod_cost_sum` (base)
3. `prod_trans_count` (base)
4. `margin_total` (depends on #1, #2)
5. `avg_trans_value` (depends on #1, #3)
6. `efficiency_score` (depends on #4, #5)

**Note:** `prod_price_sum` is only computed ONCE, even though it's used by both `margin_total` and `avg_trans_value`.

## Benefits of DFS Resolution

### 1. Automatic Ordering
No need to manually specify execution order - the system figures it out.

### 2. Circular Dependency Detection
The resolver detects and reports circular dependencies:

```python
# BAD - Circular dependency
def feature_a(feature_b: float) -> float:
    return feature_b * 2

def feature_b(feature_a: float) -> float:
    return feature_a / 2
```

**Error:** "Circular dependency detected: feature_a → feature_b → feature_a"

### 3. Optimization
Features are computed exactly once, even if used by multiple downstream features.

### 4. Validation
The resolver validates that all dependencies exist before execution.

## Base Cases (Stopping Conditions)

DFS traversal stops when it reaches:

1. **Input columns** - Columns from raw data (start with `in_`)
2. **External columns** - Columns from external datasets
3. **Group-by columns** - Aggregation keys (e.g., `dt_date`, `in_product_id`)

These are the "leaf nodes" of the dependency tree.

## Edge Cases

### Missing Dependencies

If a feature references a non-existent column/feature:

```python
def bad_feature(nonexistent_column: float) -> float:
    return nonexistent_column * 2
```

**Error:** "Dependency 'nonexistent_column' not found for feature 'bad_feature'"

### Self-Referential Features

Features cannot depend on themselves:

```python
def recursive_feature(recursive_feature: float) -> float:  # BAD
    return recursive_feature * 2
```

**Error:** "Feature 'recursive_feature' cannot depend on itself"

## Implementation Details

### Module Location
`src/features/resolver.py`

### Key Methods
- `DependencyResolver.resolve()` - Main resolution method
- `DependencyResolver._build_graph()` - Builds dependency graph
- `DependencyResolver._dfs()` - Depth-first traversal

### Algorithm Complexity
- **Time:** O(V + E) where V = features, E = dependencies
- **Space:** O(V) for recursion stack and visited set

## Related Files

- [4-Case Logic](4_case_logic.md) - How resolved features are executed
- [Feature Types](feature_types.md) - Filter vs attribute dependencies
- [Configuration Patterns](configuration_patterns.md) - How to define features
- [Troubleshooting](troubleshooting.md) - Common dependency errors
