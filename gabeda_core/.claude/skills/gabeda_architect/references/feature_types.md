# Feature Types - Filters vs Attributes

## Overview

GabeDA has two fundamental feature types: **Filters** (row-level) and **Attributes** (aggregated). Understanding the difference is critical for correct implementation.

## Filters (Row-Level Features)

### Definition
Filters operate on individual rows/transactions. They transform or classify each record independently.

### Execution
- Executed with `np.vectorize(func)` for performance
- Run BEFORE aggregation
- Can read raw input columns (`in_*` columns)
- Can read aggregated attributes (Case 2 - KEY INNOVATION)

### Characteristics
- **Input:** Single values (one row at a time)
- **Output:** Single value per row
- **Return type:** Scalar (int, float, bool, str, datetime)

### Examples

**Time extraction:**
```python
def hour(in_dt: datetime) -> int:
    """Extract hour from transaction datetime"""
    return in_dt.hour

def weekday(in_dt: datetime) -> str:
    """Extract weekday name"""
    return in_dt.strftime('%A')

def is_weekend(in_dt: datetime) -> bool:
    """Check if transaction occurred on weekend"""
    return in_dt.weekday() >= 5
```

**Business logic:**
```python
def margin_unit(in_price_total: float, in_cost_total: float, in_quantity: int) -> float:
    """Calculate per-unit margin"""
    if in_quantity == 0:
        return 0.0
    revenue_unit = in_price_total / in_quantity
    cost_unit = in_cost_total / in_quantity
    return revenue_unit - cost_unit

def is_high_value(in_price_total: float) -> bool:
    """Flag high-value transactions (>$1000)"""
    return in_price_total > 1000
```

**Context-aware filtering (Case 2):**
```python
def price_above_avg(in_price_total: float, prod_price_avg: float) -> bool:
    """
    Flag transactions above product average
    - in_price_total: row-level data
    - prod_price_avg: aggregated attribute
    """
    return in_price_total > prod_price_avg
```

---

## Attributes (Aggregated Features)

### Definition
Attributes perform aggregations across grouped data. They summarize multiple rows into single values.

### Execution
- Executed directly on grouped data
- Run AFTER grouping (group_by operation)
- Use numpy aggregation functions
- Can compose other attributes (Case 4)

### Characteristics
- **Input:** Arrays/series (multiple rows)
- **Output:** Single aggregated value per group
- **Return type:** Scalar (int, float, str, datetime)
- **Common operations:** sum, mean, std, min, max, count, median

### Examples

**Basic aggregations:**
```python
def prod_price_sum(in_price_total: np.ndarray) -> float:
    """Total revenue for product"""
    return np.sum(in_price_total)

def prod_quantity_avg(in_quantity: np.ndarray) -> float:
    """Average quantity sold per transaction"""
    return np.mean(in_quantity)

def prod_trans_count(in_trans_id: np.ndarray) -> int:
    """Number of transactions for product"""
    return len(in_trans_id)
```

**Statistical aggregations:**
```python
def prod_price_std(in_price_total: np.ndarray) -> float:
    """Price standard deviation (volatility measure)"""
    return np.std(in_price_total)

def prod_price_max(in_price_total: np.ndarray) -> float:
    """Maximum transaction value"""
    return np.max(in_price_total)

def prod_price_median(in_price_total: np.ndarray) -> float:
    """Median transaction value"""
    return np.median(in_price_total)
```

**Composed attributes (Case 4):**
```python
def margin_pct(prod_revenue_sum: float, prod_cost_sum: float) -> float:
    """
    Calculate margin percentage from two attributes
    - prod_revenue_sum: aggregated attribute
    - prod_cost_sum: aggregated attribute
    """
    if prod_revenue_sum == 0:
        return 0.0
    return ((prod_revenue_sum - prod_cost_sum) / prod_revenue_sum) * 100

def price_volatility(prod_price_std: float, prod_price_avg: float) -> float:
    """
    Coefficient of variation (normalized volatility)
    - prod_price_std: aggregated attribute
    - prod_price_avg: aggregated attribute
    """
    if prod_price_avg == 0:
        return 0.0
    return (prod_price_std / prod_price_avg) * 100
```

---

## How to Choose

### Use a Filter when:
- Operating on individual transactions
- Extracting components from raw data (hour, weekday, etc.)
- Applying business rules per transaction
- Classifying/categorizing individual records
- Need to compare row value to aggregated value (Case 2)

### Use an Attribute when:
- Summarizing across multiple transactions
- Calculating totals, averages, counts
- Computing statistics (std, min, max, median)
- Building KPIs from grouped data
- Composing multiple aggregated values (Case 4)

---

## Type Hints are Critical

The system uses function signatures to automatically detect feature types:

**Filter signature:**
```python
def my_filter(in_column: float) -> bool:
    # Takes scalar, returns scalar
```

**Attribute signature:**
```python
def my_attribute(in_column: np.ndarray) -> float:
    # Takes array, returns scalar
```

**ALWAYS include proper type hints** - the resolver depends on them!

---

## Related Files

- [4-Case Logic](4_case_logic.md) - How filters and attributes interact
- [Dependency Resolution](dependency_resolution.md) - Execution order determination
- [Configuration Patterns](configuration_patterns.md) - How to register features
- [External Data Integration](external_data_integration.md) - Using external data in features
