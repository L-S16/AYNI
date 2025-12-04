# Configuration Patterns

## Overview

GabeDA uses a two-level configuration pattern:
1. **Base Config** - Project-wide settings (data schema, client info, logging)
2. **Model Config** - Model-specific settings (group_by, features, external data)

## Base Configuration

### Template

```python
base_cfg = {
    # Project identification
    'input_file': 'path/to/data.csv',
    'client': 'project_name',
    'analysis_dt': 'YYYY-MM-DD',  # or 'current'

    # System settings
    'log_level': 'INFO',  # DEBUG, INFO, WARNING, ERROR

    # Data schema mapping
    'data_schema': {
        'in_dt': {
            'source_column': 'Fecha venta',
            'dtype': 'date',
            'format': '%d-%m-%Y %H:%M'
        },
        'in_trans_id': {
            'source_column': 'ID Transacción',
            'dtype': 'str'
        },
        'in_product_id': {
            'source_column': 'SKU',
            'dtype': 'str'
        },
        'in_product_desc': {
            'source_column': 'Descripción',
            'dtype': 'str'
        },
        'in_price_total': {
            'source_column': 'Total neto',
            'dtype': 'float'
        },
        'in_quantity': {
            'source_column': 'Cantidad',
            'dtype': 'int'
        },
        'in_cost_total': {
            'source_column': 'Costo total',
            'dtype': 'float'
        }
    }
}
```

### Key Fields

**input_file** (str, required)
- Path to CSV data file
- Can be absolute or relative path
- Example: `'data/auto_partes/auto_partes_transactions.csv'`

**client** (str, required)
- Project identifier
- Used for context folder naming
- Example: `'auto_partes'`

**analysis_dt** (str, required)
- Analysis reference date
- Format: `'YYYY-MM-DD'` or `'current'`
- Example: `'2024-01-15'`

**log_level** (str, optional)
- Logging verbosity
- Options: `'DEBUG'`, `'INFO'`, `'WARNING'`, `'ERROR'`
- Default: `'INFO'`

**data_schema** (dict, required)
- Maps source columns to standardized names
- Each entry has: `source_column`, `dtype`, optional `format`
- See: Schema Processor documentation

---

## Model Configuration

### Basic Model Config

```python
cfg_model = {
    # Model identification
    'model_name': 'daily',

    # Aggregation definition
    'group_by': ['dt_date'],  # Group by daily date

    # Row identification
    'row_id': 'in_trans_id',

    # Output specification
    'output_cols': ['margin_unit', 'prod_price_sum', 'prod_quantity_avg'],

    # Feature definitions
    'features': {
        'margin_unit': margin_unit_func,
        'prod_price_sum': prod_price_sum_func,
        'prod_quantity_avg': prod_quantity_avg_func
    }
}
```

### Model Config with External Data

```python
cfg_product = {
    # Model identification
    'model_name': 'weekly',

    # Aggregation definition
    'group_by': ['dt_year', 'dt_weekofyear'],

    # Row identification
    'row_id': 'in_trans_id',

    # Output specification
    'output_cols': list(features.keys()),

    # Feature definitions
    'features': features,

    # External data configuration
    'external_data': {
        'daily_attrs': {
            'source': 'daily_attrs',           # Dataset name in context
            'join_on': ['dt_date'],            # Join key(s)
            'columns': None                    # None = ALL, or ['col1', 'col2']
        }
    }
}
```

### Model Config with Multiple External Datasets

```python
cfg_model = {
    'model_name': 'customer_profile',
    'group_by': ['in_customer_id'],
    'row_id': 'in_trans_id',
    'output_cols': list(features.keys()),
    'features': features,

    # Multiple external datasets
    'external_data': {
        'daily_summary': {
            'source': 'daily_summary',
            'join_on': ['dt_date'],
            'columns': ['revenue_sum', 'trans_count']  # Specific columns only
        },
        'product_catalog': {
            'source': 'product_catalog',
            'join_on': ['in_product_id'],
            'columns': None  # All columns
        }
    }
}
```

---

## Configuration Fields Explained

### Model Config Fields

**model_name** (str, required)
- Unique identifier for the model
- Used for dataset naming in context
- Example: `'daily'`, `'weekly'`, `'product_performance'`

**group_by** (list, required)
- Columns to group by for aggregation
- Examples:
  - `['dt_date']` - Daily aggregation
  - `['dt_year', 'dt_weekofyear']` - Weekly aggregation
  - `['in_product_id']` - By product
  - `['in_customer_id', 'dt_month']` - By customer per month

**row_id** (str, required)
- Column containing unique row identifier
- Usually `'in_trans_id'` for transaction data
- Used for data validation and debugging

**output_cols** (list, required)
- Features to include in final output
- Must be subset of features defined in `features` dict
- Order matters - defines column order in output
- Tip: Use `list(features.keys())` to include all

**features** (dict, required)
- Dictionary mapping feature names to functions
- Key: feature name (str)
- Value: feature function (callable)
- Example:
  ```python
  features = {
      'margin_unit': margin_unit,
      'prod_price_sum': prod_price_sum
  }
  ```

**external_data** (dict, optional)
- Configuration for joining external datasets
- Key: dataset alias (used in column prefixes)
- Value: dict with `source`, `join_on`, `columns`
- See: [External Data Integration](external_data_integration.md)

---

## External Data Configuration

### Structure

```python
'external_data': {
    'dataset_alias': {
        'source': 'dataset_name_in_context',
        'join_on': ['column1', 'column2'],
        'columns': None  # or ['col1', 'col2']
    }
}
```

### Fields

**source** (str, required)
- Name of dataset in context
- Verify with: `ctx.list_datasets()`
- Must exist before model execution

**join_on** (list, required)
- Columns to join on
- Must exist in both input data and external dataset
- Can be single column: `['dt_date']`
- Can be composite: `['in_customer_id', 'dt_date']`

**columns** (list or None, optional)
- Columns to merge from external dataset
- `None` = merge ALL columns (default)
- List = merge only specified columns
- Examples:
  - `None` - All columns
  - `['revenue_sum', 'trans_count']` - Only these two

### Column Naming with External Data

**CRITICAL:** Columns from external data are prefixed with the dataset alias:

```python
'external_data': {
    'daily_attrs': {  # This is the alias
        'source': 'daily_attrs',
        'join_on': ['dt_date'],  # NOT prefixed (it's the join key)
        'columns': None
    }
}
```

**Result:**
- Join key: `dt_date` (no prefix)
- Regular column: `price_total_sum` → `daily_attrs_price_total_sum`

See: [External Data Integration](external_data_integration.md) for complete details.

---

## Complete Example

### Base Config

```python
base_cfg = {
    'input_file': 'data/auto_partes/auto_partes_transactions.csv',
    'client': 'auto_partes',
    'analysis_dt': '2024-01-15',
    'log_level': 'INFO',
    'data_schema': {
        'in_dt': {'source_column': 'Fecha venta', 'dtype': 'date', 'format': '%d-%m-%Y %H:%M'},
        'in_trans_id': {'source_column': 'ID Transacción', 'dtype': 'str'},
        'in_product_id': {'source_column': 'SKU', 'dtype': 'str'},
        'in_price_total': {'source_column': 'Total neto', 'dtype': 'float'},
        'in_quantity': {'source_column': 'Cantidad', 'dtype': 'int'},
        'in_cost_total': {'source_column': 'Costo total', 'dtype': 'float'}
    }
}
```

### Model Config

```python
cfg_weekly = {
    'model_name': 'weekly',
    'group_by': ['dt_year', 'dt_weekofyear'],
    'row_id': 'in_trans_id',
    'output_cols': [
        'week_revenue',
        'week_margin_pct',
        'peak_sales_day',
        'avg_daily_sales'
    ],
    'features': {
        'week_revenue': week_revenue,
        'week_margin_pct': week_margin_pct,
        'peak_sales_day': peak_sales_day,
        'avg_daily_sales': avg_daily_sales
    },
    'external_data': {
        'daily': {
            'source': 'daily_attrs',
            'join_on': ['dt_date'],
            'columns': ['price_total_sum', 'cost_total_sum']
        }
    }
}
```

---

## Related Files

- [External Data Integration](external_data_integration.md) - Column naming rules
- [Data Flow Pipeline](data_flow_pipeline.md) - How configs are used
- [Feature Types](feature_types.md) - Defining feature functions
- [Module Reference](module_reference.md) - ConfigManager module details
