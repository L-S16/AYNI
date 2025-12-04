# Data Flow Pipeline

## Standard Flow

The GabeDA architecture follows a linear data flow through 7 key stages:

```
CSV → DataLoader → SchemaProcessor → SyntheticEnricher →
FeatureStore → DependencyResolver → ModelExecutor → ExcelExporter
```

## Key Stages Explained

### 1. Load - DataLoader
**Module:** `src/preprocessing/loaders.py`

- Reads CSV files
- Performs initial data ingestion
- Handles file path validation

### 2. Schema - SchemaProcessor
**Module:** `src/preprocessing/schema.py`

- Maps source columns to standardized names
- Converts data types (date, float, str, int)
- Handles column renaming
- Example: `'Fecha venta'` → `'in_dt'`

### 3. Enrich - SyntheticEnricher
**Module:** `src/preprocessing/synthetic.py`

- Auto-infers missing columns if applicable
- Calculates derived columns (e.g., `in_cost_unit` from `in_cost_total` / `in_quantity`)
- Optional step - skipped if not needed
- See: [Synthetic Enrichment](synthetic_enrichment.md)

### 4. Features - FeatureStore
**Module:** `src/features/store.py`

- Holds feature definitions (filters and attributes)
- Registers feature functions
- Maintains feature metadata
- Supports external data configuration

### 5. Resolve - DependencyResolver
**Module:** `src/features/resolver.py`

- Orders features via DFS (Depth-First Search) traversal
- Ensures dependencies are computed before dependent features
- Detects circular dependencies
- See: [Dependency Resolution](dependency_resolution.md)

### 6. Execute - ModelExecutor & GroupByProcessor
**Modules:** `src/execution/executor.py`, `src/execution/groupby.py`

- Runs 4-case logic for feature computation
- Handles aggregations and filtering
- Manages external data joins
- See: [4-Case Logic](4_case_logic.md)

### 7. Export - ExcelExporter
**Module:** `src/export/excel.py`

- Creates multi-tab Excel workbooks
- Applies autofilters
- Formats output data
- Generates timestamped output files

## Data Persistence Strategy

### When to Save

- **Raw ingestion**: Always save raw transactions
- **Cleaned data**: After validation, before aggregations
- **Base aggregations**: Daily/product/customer summaries
- **Derived aggregations**: Trends, comparisons, segments
- **Final insights**: API-ready outputs

### Key Principle

- Each model receives **exactly 1 input dataframe**
- Save at every major transformation
- Load only what you need for next step

## Aggregation Levels (from model specs)

**Level 0**: Raw transactions (CSV input)

**Level 1**: Atomic aggregations
- daily_sales_summary
- daily_product_performance
- daily_customer_activity

**Level 2**: Entity aggregations
- weekly_business_metrics
- monthly_business_metrics
- customer_behavior_profile

**Level 3**: Segment aggregations
- customer_segments
- product_category_performance
- time_based_segments

**Level 4**: Comparative analytics
- business_benchmarks
- historical_comparison

**Level 5**: Predictive features
- revenue_forecast
- churn_risk
- inventory_optimization

## Related Files

- [Module Reference](module_reference.md) - Complete module catalog
- [4-Case Logic](4_case_logic.md) - Execution engine details
- [Configuration Patterns](configuration_patterns.md) - Config examples
