# Synthetic Enrichment - Auto-Inferring Missing Columns

## Overview

The **SyntheticEnricher** (`src/preprocessing/synthetic.py`) can automatically infer missing columns from existing data. This reduces manual data preparation and makes the system more flexible.

## What Can Be Inferred?

The SyntheticEnricher can auto-calculate **17 different columns**:

### Cost Columns (3)
1. `in_cost_unit` - from `in_cost_total` / `in_quantity`
2. `in_cost_total` - from `in_cost_unit` * `in_quantity`
3. Cost-related calculations when partial data exists

### Price Columns (3)
4. `in_price_unit` - from `in_price_total` / `in_quantity`
5. `in_price_total` - from `in_price_unit` * `in_quantity`
6. Price-related calculations when partial data exists

### Margin Columns (4)
7. `in_margin` - from `in_price_total` - `in_cost_total`
8. `in_margin_unit` - from `in_price_unit` - `in_cost_unit`
9. `in_margin_pct` - from `(in_margin / in_price_total) * 100`
10. Margin calculations when price and cost data exists

### Revenue Columns (2)
11. `in_revenue` - alias for `in_price_total`
12. `in_revenue_unit` - alias for `in_price_unit`

### Time Columns (5)
13. `dt_date` - extract date from `in_dt` datetime
14. `dt_year` - extract year from `in_dt`
15. `dt_month` - extract month number from `in_dt`
16. `dt_weekofyear` - extract week number from `in_dt`
17. `dt_dayofweek` - extract day of week from `in_dt`

---

## Usage Pattern

### 1. Check Luck Score

```python
from src.preprocessing.synthetic import SyntheticEnricher

# Create enricher
enricher = SyntheticEnricher('synthetic')

# Check what can be inferred
luck_info = enricher.get_lucky_score(df)

print(f"Luck Score: {luck_info['luck_score']}/17")
print(f"Can infer: {luck_info['can_infer']}")
print(f"Missing: {luck_info['missing']}")
```

### 2. Apply Enrichment (if beneficial)

```python
if luck_info['luck_score'] > 0:
    print(f"🎲 Lucky! Can infer {luck_info['luck_score']} columns")
    enriched_df = enricher.enrich(df)
else:
    print("No columns can be inferred")
    enriched_df = df
```

---

## Example: Inferring Unit Prices

### Input Data

```csv
trans_id,product_id,quantity,price_total
T001,P001,5,100.00
T002,P002,3,75.00
T003,P001,2,40.00
```

### Missing Column
- `in_price_unit` is missing

### Enrichment

```python
enricher = SyntheticEnricher('synthetic')
luck_info = enricher.get_lucky_score(df)

# luck_info = {
#     'luck_score': 1,
#     'can_infer': ['in_price_unit'],
#     'missing': []
# }

enriched_df = enricher.enrich(df)
```

### Output Data

```csv
trans_id,product_id,quantity,price_total,in_price_unit
T001,P001,5,100.00,20.00
T002,P002,3,75.00,25.00
T003,P001,2,40.00,20.00
```

---

## Example: Inferring Margins

### Input Data

```csv
trans_id,product_id,price_total,cost_total
T001,P001,100.00,60.00
T002,P002,75.00,45.00
T003,P001,50.00,30.00
```

### Missing Columns
- `in_margin`
- `in_margin_pct`

### Enrichment

```python
enricher = SyntheticEnricher('synthetic')
luck_info = enricher.get_lucky_score(df)

# luck_info = {
#     'luck_score': 2,
#     'can_infer': ['in_margin', 'in_margin_pct'],
#     'missing': []
# }

enriched_df = enricher.enrich(df)
```

### Output Data

```csv
trans_id,product_id,price_total,cost_total,in_margin,in_margin_pct
T001,P001,100.00,60.00,40.00,40.0
T002,P002,75.00,45.00,30.00,40.0
T003,P001,50.00,30.00,20.00,40.0
```

---

## Example: Time Columns

### Input Data

```csv
trans_id,in_dt,product_id
T001,2024-01-15 14:30:00,P001
T002,2024-01-16 09:15:00,P002
T003,2024-01-17 16:45:00,P001
```

### Missing Columns
- `dt_date`
- `dt_year`
- `dt_month`
- `dt_weekofyear`
- `dt_dayofweek`

### Enrichment

```python
enricher = SyntheticEnricher('synthetic')
luck_info = enricher.get_lucky_score(df)

# luck_info = {
#     'luck_score': 5,
#     'can_infer': ['dt_date', 'dt_year', 'dt_month', 'dt_weekofyear', 'dt_dayofweek'],
#     'missing': []
# }

enriched_df = enricher.enrich(df)
```

### Output Data

```csv
trans_id,in_dt,product_id,dt_date,dt_year,dt_month,dt_weekofyear,dt_dayofweek
T001,2024-01-15 14:30:00,P001,2024-01-15,2024,1,3,0
T002,2024-01-16 09:15:00,P002,2024-01-16,2024,1,3,1
T003,2024-01-17 16:45:00,P001,2024-01-17,2024,1,3,2
```

---

## Luck Score Interpretation

**Luck Score = Number of columns that can be inferred**

| Score | Meaning | Action |
|-------|---------|--------|
| 0 | Nothing can be inferred | Use data as-is |
| 1-5 | Some columns can be added | Consider enriching |
| 6-10 | Many columns can be added | Definitely enrich |
| 11-17 | Most columns can be added | Heavy enrichment possible |

---

## Integration in Data Pipeline

### Standard Flow

```python
from src.preprocessing.loaders import DataLoader
from src.preprocessing.schema import SchemaProcessor
from src.preprocessing.synthetic import SyntheticEnricher

# 1. Load data
loader = DataLoader()
df_raw = loader.load_csv(config['input_file'])

# 2. Apply schema
schema_processor = SchemaProcessor(config['data_schema'])
df_schema = schema_processor.process(df_raw)

# 3. Check if enrichment is beneficial
enricher = SyntheticEnricher('synthetic')
luck_info = enricher.get_lucky_score(df_schema)

# 4. Enrich if possible
if luck_info['luck_score'] > 0:
    print(f"🎲 Enriching with {luck_info['luck_score']} inferred columns")
    df_final = enricher.enrich(df_schema)
else:
    df_final = df_schema
```

---

## Inference Rules

### Unit Calculations

```python
# If have total and quantity
in_price_unit = in_price_total / in_quantity
in_cost_unit = in_cost_total / in_quantity

# If have unit and quantity
in_price_total = in_price_unit * in_quantity
in_cost_total = in_cost_unit * in_quantity
```

### Margin Calculations

```python
# Basic margin
in_margin = in_price_total - in_cost_total

# Unit margin
in_margin_unit = in_price_unit - in_cost_unit

# Margin percentage
in_margin_pct = (in_margin / in_price_total) * 100
```

### Time Extractions

```python
# From datetime column (in_dt)
dt_date = in_dt.date()
dt_year = in_dt.year
dt_month = in_dt.month
dt_weekofyear = in_dt.isocalendar().week
dt_dayofweek = in_dt.weekday()  # 0=Monday, 6=Sunday
```

---

## Limitations

### Cannot Infer

1. **Customer ID** - No way to derive from other columns
2. **Product descriptions** - Requires external catalog
3. **Categories** - Requires business logic or external data
4. **Discounts** - Requires original price information
5. **Taxes** - Requires tax rules and jurisdictions

### Requires Complete Data

- Unit price/cost calculations require **non-zero quantities**
- Margin calculations require **both price and cost**
- Time extractions require **valid datetime column**

### Quality Depends on Input

- Garbage in, garbage out
- If `in_price_total` is wrong, `in_price_unit` will be wrong
- Validates data types but not business logic

---

## Best Practices

### 1. Always Check Luck Score First

```python
# Don't blindly enrich
luck_info = enricher.get_lucky_score(df)
if luck_info['luck_score'] == 0:
    print("No enrichment possible")
```

### 2. Log What Was Inferred

```python
if luck_info['luck_score'] > 0:
    logger.info(f"Inferred columns: {luck_info['can_infer']}")
    enriched_df = enricher.enrich(df)
```

### 3. Validate After Enrichment

```python
# Check that inferred columns make sense
assert (enriched_df['in_price_unit'] >= 0).all(), "Negative unit prices detected"
assert (enriched_df['in_margin_pct'] >= -100).all(), "Invalid margin percentages"
```

### 4. Document Dependencies

```python
# If your model depends on enriched columns, document it
"""
This model requires:
- in_margin_pct (can be inferred if price_total and cost_total exist)
- dt_weekofyear (can be inferred from in_dt)
"""
```

---

## Related Files

- [Data Flow Pipeline](data_flow_pipeline.md) - Where enrichment fits
- [Module Reference](module_reference.md) - SyntheticEnricher module details
- [Configuration Patterns](configuration_patterns.md) - Data schema configuration
