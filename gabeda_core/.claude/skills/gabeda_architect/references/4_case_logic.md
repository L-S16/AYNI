# 4-Case Logic - The GroupByProcessor

## Overview

The **GroupByProcessor** (`src/execution/groupby.py`) implements single-loop execution with 4 distinct cases. This is the **KEY INNOVATION** of the GabeDA architecture - enabling filters to use aggregated attributes as inputs.

## The Four Cases

### Case 1: Standard Filter
**Definition:** Row-level calculation that reads `data_in` only

**Execution:** Vectorized with `np.vectorize(func)`

**Example:**
```python
def hour(in_dt: datetime) -> int:
    """Extract hour from datetime"""
    return in_dt.hour
```

**Signature:** Uses only input columns (columns starting with `in_`)

---

### Case 2: Filter Using Attributes ⭐ KEY INNOVATION
**Definition:** Row-level calculation that reads both `data_in` AND `agg_results`

**Execution:** Vectorized with `np.vectorize(func)`, but has access to aggregated values

**Example:**
```python
def price_above_avg(price_total: float, prod_price_avg: float) -> bool:
    """
    Filter that uses an attribute as input
    - price_total: from data_in (row-level)
    - prod_price_avg: from agg_results (aggregated attribute)
    """
    return price_total > prod_price_avg
```

**Why this matters:**
- Enables context-aware filtering
- Allows business rules like "flag transactions above average"
- Combines row-level and group-level information
- No other analytics framework does this efficiently

---

### Case 3: Attribute with Aggregation
**Definition:** Aggregated calculation using group-by operations

**Execution:** Directly on grouped data using numpy aggregations

**Example:**
```python
def prod_price_sum(in_price_total: np.ndarray) -> float:
    """Sum of prices for a product"""
    return np.sum(in_price_total)

def prod_quantity_avg(in_quantity: np.ndarray) -> float:
    """Average quantity sold per transaction"""
    return np.mean(in_quantity)
```

**Signature:** Takes numpy arrays, returns scalar values

---

### Case 4: Attribute Composition
**Definition:** Calculation using ONLY other attributes (no raw data)

**Execution:** Direct computation on aggregated results

**Example:**
```python
def margin_pct(prod_revenue_sum: float, prod_cost_sum: float) -> float:
    """
    Margin percentage calculated from two attributes
    - prod_revenue_sum: aggregated attribute
    - prod_cost_sum: aggregated attribute
    """
    if prod_revenue_sum == 0:
        return 0.0
    return ((prod_revenue_sum - prod_cost_sum) / prod_revenue_sum) * 100
```

**Signature:** Uses only other computed attributes

---

## Implementation Details

### Module Location
`src/execution/groupby.py`

### Key Method
`GroupByProcessor.process()` - Orchestrates all 4 cases

### Single-Loop Execution
All cases are computed in a single pass through the data:
1. Standard filters (Case 1)
2. Standard attributes (Case 3)
3. Composed attributes (Case 4)
4. Filters using attributes (Case 2) - executed AFTER attributes are available

### Type Detection
The system automatically detects which case applies based on function signature inspection.

See: `src/features/detector.py` - `FeatureTypeDetector`

## Why 4-Case Logic is Critical

1. **Efficiency**: Single-loop execution - data processed once
2. **Flexibility**: Filters can be context-aware (Case 2)
3. **Composability**: Attributes can build on other attributes (Case 4)
4. **Maintainability**: Clear separation of concerns
5. **Innovation**: No other framework combines row-level and aggregated data this way

## Related Files

- [Feature Types](feature_types.md) - Detailed filter vs attribute guide
- [Dependency Resolution](dependency_resolution.md) - How execution order is determined
- [Module Reference](module_reference.md) - GroupByProcessor module details
- [Troubleshooting](troubleshooting.md) - Common execution errors
