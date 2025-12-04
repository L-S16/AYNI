# gabeda_core Backend Integration

This document describes how gabeda_core integrates with the MasMeCrece backend, including the complete data flow from CSV upload to analytics dashboard.

## Overview

The integration layer (`GabedaService`) bridges raw transaction data from CSV uploads to the gabeda_core analytics engine. The key innovation is a **two-stage column mapping** system that allows users to upload CSV files with ANY column names while ensuring data reaches gabeda_core in the expected format.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           CSV UPLOAD FLOW                                   │
└─────────────────────────────────────────────────────────────────────────────┘

┌──────────────────┐    ┌──────────────────┐    ┌──────────────────────────────┐
│   CSV FILE       │    │   UPLOAD UI      │    │   UPLOAD RECORD              │
│                  │    │   (Story 4-2)    │    │   (models.Upload)            │
│ "Fecha Venta"    │───▶│                  │───▶│                              │
│ "Monto Total"    │    │ User maps:       │    │ mapping_config: JSON         │
│ "Código SKU"     │    │ Fecha→in_dt      │    │ format_config: JSON          │
│                  │    │ Monto→in_price   │    │ (Chilean/US formats)         │
└──────────────────┘    └──────────────────┘    └──────────────────────────────┘
                                                              │
                                                              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         CELERY TASK (process_csv_task)                      │
│                                                                             │
│  1. Load mapping_config from Upload record                                  │
│  2. Create reverse_mapping: {"in_dt": "Fecha Venta", ...}                   │
│  3. For each CSV row:                                                       │
│     - Extract: row.get(reverse_mapping.get("in_dt"))  → "2024-01-15"       │
│     - Parse: detector.parse_date("2024-01-15", "DD/MM/YYYY")               │
│     - Store: Transaction(transaction_dt=datetime(2024,1,15))               │
│                                                                             │
│  Result: Data stored with BACKEND column names (transaction_dt, price_total)│
└─────────────────────────────────────────────────────────────────────────────┘
                                                              │
                                                              ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                       TRANSACTION TABLE (models.Transaction)                 │
│                                                                              │
│  Backend column names (consistent, normalized):                              │
│  - transaction_dt   (datetime)                                               │
│  - transaction_id   (string)                                                 │
│  - product_id       (string)                                                 │
│  - quantity         (decimal)                                                │
│  - price_total      (decimal)                                                │
│  - customer_id      (optional string)                                        │
│  - category         (optional string)                                        │
└──────────────────────────────────────────────────────────────────────────────┘
                                                              │
                                                              ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                         GABEDA SERVICE (Story 4.5-4)                         │
│                                                                              │
│  GabedaService.enrich_transactions(df, company_id)                           │
│                                                                              │
│  1. Receives DataFrame with BACKEND column names                             │
│  2. Maps using DEFAULT_COLUMN_MAPPING:                                       │
│     - transaction_dt  → in_dt                                                │
│     - transaction_id  → in_trans_id                                          │
│     - product_id      → in_product_id                                        │
│     - quantity        → in_quantity                                          │
│     - price_total     → in_price_total                                       │
│  3. Creates GabedaContext with data                                          │
│  4. Returns DataFrame with gabeda_core column names (in_*)                   │
└──────────────────────────────────────────────────────────────────────────────┘
                                                              │
                                                              ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                           GABEDA_CORE ENGINE                                 │
│                                                                              │
│  Expects columns: in_dt, in_trans_id, in_product_id, in_quantity, in_price  │
│                                                                              │
│  4-Case Logic Processing:                                                    │
│  - Case 1: Standard Filter (in=T, out=F, groupby=F)                         │
│  - Case 2: Filter Using Attributes (in=T, out=T, groupby=F)                 │
│  - Case 3: Attribute with Aggregation (groupby=T)                           │
│  - Case 4: Attribute Composition (in=F, groupby=F)                          │
│                                                                              │
│  Output: Aggregated metrics (total_sales, avg_ticket, etc.)                 │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Column Name Transformations

The system uses three different column naming conventions at different stages:

| Stage | Convention | Example | Purpose |
|-------|------------|---------|---------|
| CSV File | User's original | `Fecha Venta`, `Monto` | Whatever the POS system exports |
| Transaction Table | Backend model | `transaction_dt`, `price_total` | Consistent storage schema |
| gabeda_core | Engine format | `in_dt`, `in_price_total` | Engine's expected input |

### Mapping Flow Example

**Input CSV (Chilean POS - Defontana):**
```csv
Fecha Venta,Número Boleta,Código Producto,Unidades,Monto Total
15/01/2024,BOL-001,SKU-123,5,25.000
```

**Step 1: UI Mapping (mapping_config)**
```python
{
    "Fecha Venta": "in_dt",
    "Número Boleta": "in_trans_id",
    "Código Producto": "in_product_id",
    "Unidades": "in_quantity",
    "Monto Total": "in_price_total"
}
```

**Step 2: Celery Task Processing**
```python
# Reverse mapping for value extraction
reverse_mapping = {"in_dt": "Fecha Venta", "in_trans_id": "Número Boleta", ...}

# Extract value using user's column name
fecha_str = row.get("Fecha Venta")  # "15/01/2024"

# Parse using Chilean format
fecha = parse_date(fecha_str, "DD/MM/YYYY")  # datetime(2024, 1, 15)

# Store with backend column name
Transaction(transaction_dt=fecha, ...)
```

**Step 3: GabedaService Mapping**
```python
# DEFAULT_COLUMN_MAPPING (backend → gabeda_core)
{
    "transaction_dt": "in_dt",
    "transaction_id": "in_trans_id",
    "product_id": "in_product_id",
    "quantity": "in_quantity",
    "price_total": "in_price_total",
}

# Result: DataFrame with in_* columns ready for gabeda_core
```

## Key Files

| File | Purpose |
|------|---------|
| `backend/app/services/gabeda_service.py` | GabedaService wrapper class |
| `backend/app/workers/tasks.py` | CSV processing Celery task |
| `backend/app/models.py` | Transaction, Upload, MappingTemplate models |
| `backend/app/schemas/data.py` | SystemColumn enum, mapping schemas |
| `gabeda_core/src/gabeda/constants.py` | REQUIRED_COLUMNS definition |

## MappingTemplate vs Upload.mapping_config

Two places store column mappings:

### 1. MappingTemplate (Reusable)
```python
class MappingTemplate(SQLModel, table=True):
    """Saved templates for repeated uploads from same POS system"""
    company_id: int
    name: str  # "Defontana Template"
    mapping_config: dict  # {"Fecha Venta": "in_dt", ...}
    format_config: dict   # {"number_format": "chilean", ...}
    detected_pos_system: str  # "defontana"
    is_default: bool
```

### 2. Upload.mapping_config (Per-Upload)
```python
class Upload(SQLModel, table=True):
    """Each upload stores its own mapping"""
    mapping_config: dict  # Copied from template or created new
    format_config: dict
```

**Relationship:**
- User can save a MappingTemplate for reuse
- Each Upload gets its own copy of mapping_config
- Celery task reads from Upload.mapping_config (not MappingTemplate)

## GabedaService API

### Main Entry Point
```python
from app.services.gabeda_service import GabedaService, get_gabeda_service

# Option 1: Direct instantiation
service = GabedaService()

# Option 2: FastAPI dependency injection
@router.get("/analytics")
def get_analytics(service: GabedaService = Depends(get_gabeda_service)):
    ...
```

### Core Methods

#### enrich_transactions()
```python
def enrich_transactions(
    self,
    df: pd.DataFrame,           # DataFrame with backend column names
    company_id: str,            # For logging context
    mapping_config: dict = None # Optional custom mapping overrides
) -> pd.DataFrame:
    """
    Transform raw transactions to gabeda_core format.

    1. Maps backend columns to gabeda_core columns (in_*)
    2. Validates required columns exist
    3. Returns DataFrame ready for gabeda_core processing
    """
```

#### get_monthly_aggregation_features()
```python
def get_monthly_aggregation_features(self) -> dict[str, Callable]:
    """
    Return hardcoded feature definitions for monthly aggregation.

    Features:
    - total_sales: Sum of price_total
    - total_transactions: Count of unique transaction_id
    - avg_ticket: total_sales / total_transactions
    - total_quantity: Sum of quantity
    - unique_products: Count of unique product_id
    - unique_customers: Count of unique customer_id (handles NaN)
    """
```

#### build_model_config()
```python
def build_model_config(
    self,
    model_name: str,
    features: dict,
    group_by: list[str],
    input_columns: list[str] = None
) -> dict:
    """
    Build configuration dict for gabeda_core model execution.

    Returns:
        {
            "model_name": "monthly_stats",
            "features": {...},
            "output_cols": ["total_sales", "avg_ticket"],
            "group_by": ["in_product_id"],
            "in_cols": REQUIRED_COLUMNS
        }
    """
```

## Error Handling

### Custom Exceptions
```python
class GabedaValidationError(Exception):
    """Input validation failed before processing"""
    message: str
    missing_columns: list[str]  # Which columns are missing

class GabedaProcessingError(Exception):
    """gabeda_core processing failed"""
    message: str
    original_error: Exception  # Wrapped original exception
```

### Usage Example
```python
try:
    result = service.enrich_transactions(df, company_id)
except GabedaValidationError as e:
    logger.error(f"Missing columns: {e.missing_columns}")
    raise HTTPException(400, f"Invalid data: {e.message}")
except GabedaProcessingError as e:
    logger.error(f"Processing failed: {e.original_error}")
    raise HTTPException(500, "Analytics processing failed")
```

## Future Integration (Story 4.5-5, 4.5-6)

### Enrichment Pipeline (Story 4.5-5)
```python
@celery_app.task
def enrich_data_task(company_id: int, location_id: int):
    """
    Background task to enrich stored transactions.

    1. Query Transaction table for unprocessed data
    2. Call GabedaService.enrich_transactions()
    3. Store enriched features (margins, time features)
    4. Update progress in Redis
    """
```

### Aggregation Pipeline (Story 4.5-6)
```python
def trigger_aggregation(company_id: int, location_id: int):
    """
    Re-enable aggregation after enrichment.

    1. Ensure data is enriched first
    2. Call GabedaService with features
    3. Store aggregates in aggregate tables
    """
```

## Testing

### Unit Tests (33 tests)
```bash
cd backend
uv run pytest tests/services/test_gabeda_service.py -v
```

### Integration Tests (13 tests)
```bash
cd backend
uv run pytest tests/services/test_gabeda_integration.py -v
```

### Test Coverage
- Service initialization
- Column mapping (default and custom)
- Feature calculation accuracy
- Edge cases (empty DataFrame, NaN values)
- Error handling paths
- FastAPI dependency injection

## Related Documentation

- [architecture.md](./architecture.md) - gabeda_core internal architecture
- [execution-approaches.md](./execution-approaches.md) - Hardcoded vs Feature Store decision
- [module-map.md](./module-map.md) - Module dependencies

## Change Log

| Date | Description |
|------|-------------|
| 2025-12-03 | Initial documentation created (Story 4.5-4) |
