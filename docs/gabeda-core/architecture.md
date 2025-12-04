# gabeda_core Architecture Document

**Version:** 0.1.0
**Analysis Date:** 2025-12-02
**Story:** 4.5-1
**Author:** Dev Agent (Claude Opus 4.5)

---

## Executive Summary

`gabeda_core` is a Python analytics calculation engine designed for single-loop data processing with an innovative 4-case logic system. The engine processes transaction data through filters and aggregations, enabling complex analytics calculations in a single pass through the data.

**Key Findings:**
- 6 packages, 34 modules following Single Responsibility Principle
- Python ≥3.9 compatible (backend uses 3.11+ ✅)
- Core dependencies (pandas, numpy) already in backend ✅
- 2 issues to fix before integration: unused matplotlib import, missing openpyxl

**Development Approach:**
- gabeda_core lives in `/gabeda_core/` as part of the monorepo codebase
- Backend imports via PYTHONPATH (not as installed package)
- Allows direct code changes without package reinstallation
- Future: Once stable, can be extracted as installable package

---

## 1. Package Structure (AC#1)

### 1.1 Directory Tree Visualization

```
gabeda_core/
├── src/gabeda/                    # Main package source
│   ├── __init__.py                # Package exports (15 public classes)
│   ├── core/                      # 5 modules - State management, configuration
│   │   ├── __init__.py
│   │   ├── config.py              # ConfigManager
│   │   ├── constants.py           # System constants, COLUMN_SCHEMA
│   │   ├── context.py             # GabedaContext (central state)
│   │   ├── persistence.py         # State save/load
│   │   └── results.py             # Result dataclasses
│   ├── execution/                 # 5 modules - Calculation engine
│   │   ├── __init__.py
│   │   ├── calculator.py          # FeatureCalculator
│   │   ├── executor.py            # ModelExecutor
│   │   ├── external_data.py       # ExternalDataManager
│   │   ├── groupby.py             # GroupByProcessor (4-CASE LOGIC)
│   │   └── orchestrator.py        # ExecutionOrchestrator
│   ├── preprocessing/             # 5 modules - Data loading & validation
│   │   ├── __init__.py
│   │   ├── loaders.py             # DataLoader (CSV, Excel, DataFrame)
│   │   ├── schema.py              # SchemaProcessor
│   │   ├── synthetic.py           # SyntheticEnricher
│   │   ├── transformers.py        # ColumnMapper, TypeConverter
│   │   └── validators.py          # DataValidator
│   ├── features/                  # 4 modules - Feature definitions & resolution
│   │   ├── __init__.py
│   │   ├── analyzer.py            # FeatureAnalyzer
│   │   ├── detector.py            # FeatureTypeDetector
│   │   ├── resolver.py            # DependencyResolver (DFS algorithm)
│   │   └── store.py               # FeatureStore
│   ├── export/                    # 2 modules - Excel export
│   │   ├── __init__.py
│   │   ├── excel.py               # ExcelExporter
│   │   └── formatters.py          # ExcelFormatter
│   └── utils/                     # 7 modules - Utilities
│       ├── __init__.py
│       ├── column_utils.py        # Column operations
│       ├── dict_utils.py          # Dictionary helpers
│       ├── error_utils.py         # Error handling
│       ├── file_utils.py          # File operations
│       ├── log_utils.py           # Logging helpers
│       ├── logger.py              # Logger setup
│       └── validation_utils.py    # Validation helpers
├── tests/                         # Test suite (27+ test files)
├── notebooks/                     # Jupyter notebooks (20+ notebooks)
├── feature_store/                 # Saved feature definitions
└── pyproject.toml                 # Package configuration
```

### 1.2 Module Count by Package

| Package | Modules | Responsibility |
|---------|---------|----------------|
| core | 5 | State management, configuration, constants |
| execution | 5 | Calculation engine, 4-case logic |
| preprocessing | 5 | Data loading, validation, schema processing |
| features | 4 | Feature definitions, dependency resolution |
| export | 2 | Excel export with formatting |
| utils | 7 | Logging, file operations, utilities |
| **Total** | **28** | (+ 6 `__init__.py` = 34 files) |

### 1.3 Public Exports

From `gabeda/__init__.py`:

```python
# Core exports
GabedaContext          # Central state manager
ConfigManager          # Configuration handling
constants              # System constants module
OperationResult        # Result dataclass
ModelOutput            # Model output dataclass
GroupResult            # Group result dataclass
LoadResult             # Load result dataclass
SaveResult             # Save result dataclass
ExecutionMetrics       # Metrics dataclass

# Execution exports
ExecutionOrchestrator  # Multi-model pipeline
ModelExecutor          # Single model execution
FeatureCalculator      # Feature calculation
GroupByProcessor       # 4-CASE LOGIC processor
ExternalDataManager    # External data handling

# Export
ExcelExporter          # Excel file export

# Features
FeatureAnalyzer        # Feature analysis
FeatureTypeDetector    # Type detection
FeatureStore           # Feature storage
DependencyResolver     # DFS dependency resolution
```

---

## 2. The 4-Case Logic (AC#2)

### 2.1 Overview

The 4-case logic is the **KEY INNOVATION** of gabeda_core. It enables filters to use aggregated attributes as inputs by processing features in a single loop per group.

**Location:** `src/gabeda/execution/groupby.py` - `GroupByProcessor` class

### 2.2 The Four Cases

Each feature is classified based on three flags:
- `in_flg`: Does the feature read from input data (data_in)?
- `out_flg`: Does the feature read from aggregated results (agg_results)?
- `groupby_flg`: Does the feature use aggregation keywords?

**Decision Logic:**
```python
if in_flg and not groupby_flg:
    → FILTER (Cases 1 & 2)
else:
    → ATTRIBUTE (Cases 3 & 4)
```

#### Case 1: Standard Filter
- **Flags:** `in_flg=True, out_flg=False, groupby_flg=False`
- **Reads from:** `data_in` ONLY
- **Stored in:** `data_in` (row-level column)
- **Example:** Calculate margin percentage from price and cost columns

```python
# Example: margin_pct reads from data_in columns only
margin_pct = (in_price_total - in_cost_total) / in_price_total * 100
# Result: stored as new column in data_in
```

#### Case 2: Filter Using Attributes (KEY INNOVATION)
- **Flags:** `in_flg=True, out_flg=True, groupby_flg=False`
- **Reads from:** BOTH `data_in` AND `agg_results`
- **Stored in:** `data_in` (row-level column)
- **Why it's special:** Enables row-level calculations that use group aggregates
- **Execution:** Runs AFTER Case 3 (when attributes are available)

```python
# Example: is_above_avg reads row value AND group average
is_above_avg = in_price_total > avg_price  # avg_price from agg_results
# Result: boolean column added to data_in
```

#### Case 3: Attribute with Aggregation
- **Flags:** `groupby_flg=True` (regardless of in_flg/out_flg)
- **Uses:** Aggregation keywords (sum, avg, count, min, max)
- **Stored in:** `agg_results` (one value per group)
- **Example:** Calculate total sales per product

```python
# Example: total_sales uses aggregation
total_sales = sum(in_price_total)  # per group
# Result: stored in agg_results dict
```

#### Case 4: Attribute Composition
- **Flags:** `in_flg=False, groupby_flg=False`
- **Reads from:** `agg_results` ONLY (other attributes)
- **Stored in:** `agg_results`
- **Example:** Calculate margin from other aggregated values

```python
# Example: profit_margin uses only other attributes
profit_margin = (total_sales - total_costs) / total_sales * 100
# Result: stored in agg_results
```

### 2.3 Execution Order

**CRITICAL:** The execution order matters!

```
1. Cases 1 & 3 can run in any order (no dependencies)
2. Case 4 runs after Case 3 (needs agg_results)
3. Case 2 runs LAST (needs both data_in AND agg_results)
```

The single-loop execution in `process_group()` handles this naturally:
- Features are processed in `exec_seq` order (resolved by DependencyResolver)
- `agg_results` dict accumulates during the loop
- Case 2 features find their attribute arguments in `agg_results`

### 2.4 Code Example from groupby.py

```python
def process_group(self, group_df, cfg_model):
    data_in = group_df.copy()
    agg_results = {}
    filters_calculated = []

    # CRITICAL: Single loop through exec_seq
    for feature in cfg_model['exec_seq']:
        # Skip if already in input data
        if feature in data_in.columns:
            continue

        func = cfg_model['feature_funcs'][feature]
        args = cfg_model['feature_args'][feature]
        groupby_flg = cfg_model['feature_groupby_flg'][feature]

        # Prepare arguments from BOTH data_in AND agg_results
        args_data = []
        in_flg = False
        out_flg = False

        for arg in args:
            if arg in agg_results:
                out_flg = True
                args_data.append(agg_results[arg])
            elif arg in data_in.columns:
                in_flg = True
                args_data.append(data_in[arg].values)

        # 4-Case Decision Logic
        if in_flg and not groupby_flg:
            # Cases 1 & 2: FILTER
            data_in[feature] = self.calculator.calculate_filter(...)
            filters_calculated.append(feature)
        else:
            # Cases 3 & 4: ATTRIBUTE
            agg_results[feature] = self.calculator.calculate_attribute(...)

    return {'data_in': data_in, 'agg_results': agg_results, 'filters_calculated': filters_calculated}
```

### 2.5 Performance Characteristics

| Characteristic | Value |
|----------------|-------|
| Time Complexity | O(n × f) where n=rows, f=features |
| Memory | Holds one group in memory at a time |
| Parallelization | Groups can be processed in parallel |
| Limitation | All features for a group must fit in memory |

---

## 3. Preprocessing Pipeline (AC#3)

### 3.1 Data Flow

```
CSV/Excel/DataFrame
        ↓
    DataLoader.load_from_source()
        ↓
    DataValidator.validate_all()
        ↓ (optional)
    DataValidator.validate_row_level_required_fields()
        ↓
    SchemaProcessor.process_schema()
        ↓ (optional)
    SyntheticEnricher.enrich()
        ↓
    GabedaContext.set_dataset('preprocessed', df)
```

### 3.2 DataLoader

**Location:** `src/gabeda/preprocessing/loaders.py`

```python
class DataLoader:
    def load_from_source(source: Union[str, Path, DataFrame]) -> DataFrame
    def load_csv(path: str) -> DataFrame
    def load_excel(path: str) -> DataFrame
    def load_dataframe(df: DataFrame) -> DataFrame  # Returns copy
```

**Features:**
- Auto-detects source type (CSV, Excel, DataFrame)
- Logs data shape on load
- Returns copy to prevent mutation

### 3.3 DataValidator

**Location:** `src/gabeda/preprocessing/validators.py`

```python
class DataValidator:
    def __init__(base_case_path: Optional[str] = None)  # DEPRECATED

    def validate_date_format(df, date_column, expected_format) -> ValidationResult
    def validate_required_columns(df, required: List[str]) -> ValidationResult
    def validate_data_quality(df, check_cols: List[str]) -> ValidationResult
    def validate_row_level_required_fields(df, data_schema) -> Tuple[DataFrame, ValidationResult]
    def validate_all(df, required_cols, data_schema, default_formats) -> ValidationResult
```

**Validation Rules (from COLUMN_SCHEMA):**

| Column | Required? | Inferable? | Description |
|--------|-----------|------------|-------------|
| in_dt | YES | NO | Transaction datetime |
| in_trans_id | YES | NO | Unique transaction ID |
| in_product_id | YES | NO | Product identifier |
| in_quantity | YES | NO | Quantity |
| in_price_total | YES | NO | Total price/revenue |
| in_customer_id | NO | NO | Customer identifier |
| in_category | NO | NO | Product category |
| in_cost_unit | NO | YES | Cost per unit |
| in_cost_total | NO | YES | Total cost |
| in_price_unit | NO | YES | Price per unit |
| in_margin | NO | YES | Profit margin |

### 3.4 SchemaProcessor

**Location:** `src/gabeda/preprocessing/schema.py`

```python
class SchemaProcessor:
    def process_schema(df: DataFrame, config: Dict) -> ProcessedSchema
```

**ProcessedSchema dataclass:**
```python
@dataclass
class ProcessedSchema:
    df: pd.DataFrame          # Processed DataFrame
    available_cols: List[str] # Columns successfully mapped
    missing_cols: List[str]   # Columns not found
    config: Dict              # Original configuration
```

### 3.5 SyntheticEnricher

**Location:** `src/gabeda/preprocessing/synthetic.py`

```python
class SyntheticEnricher:
    def __init__(synthetic_model_name: str = 'synthetic')
    def detect_applicable_features(available_columns, target_columns) -> Tuple[List, List]
    def enrich(data: DataFrame, target_columns: Optional[List]) -> DataFrame
    def get_lucky_score(data: DataFrame) -> Dict  # % of columns that can be inferred
```

**ALLOWED_COLUMNS (output whitelist):**
```python
ALLOWED_COLUMNS = {
    'in_dt', 'in_trans_id', 'in_trans_type', 'in_customer_id',
    'in_product_id', 'in_description', 'in_category', 'in_unit_type',
    'in_stock', 'in_quantity', 'in_cost_unit', 'in_cost_total',
    'in_price_unit', 'in_price_total', 'in_discount_total',
    'in_commission_total', 'in_margin'
}
```

---

## 4. Output & Export Capabilities (AC#4)

### 4.1 Output Data Structures

**From GroupByProcessor.process_all_groups():**

```python
def process_all_groups(data_in, cfg_model, context) -> Tuple[DataFrame, DataFrame]:
    # Returns:
    # - filters_df: DataFrame with group_by + row_id + filter columns
    # - attrs_df: DataFrame with group_by + attribute columns
```

**Filter DataFrame Schema:**
- All input columns preserved
- Calculated filter columns appended
- Indexed by row_id (if available)

**Attribute DataFrame Schema:**
- group_by column(s) as identifier
- One row per unique group
- Aggregated values as columns

### 4.2 Context Storage

```python
context.set_model_output(model_name, {
    'filters': filters_df,      # Row-level results
    'attrs': attrs_df,          # Aggregated results
    'exec_fltrs': [...],        # List of filter columns calculated
    'exec_attrs': [...],        # List of attribute columns calculated
    'input_dataset_name': '...' # For chaining models
})
```

**Retrieval:**
```python
filters_df = context.get_model_filters('product_stats')
attrs_df = context.get_model_attrs('product_stats')
input_df = context.get_model_input('product_stats')
```

### 4.3 ExcelExporter

**Location:** `src/gabeda/export/excel.py`

```python
class ExcelExporter:
    def __init__(context: GabedaContext, formatter: ExcelFormatter = None)

    def export_model(model_name, output_path, include_input=True) -> str
    def export_all_models(output_path, include_unique_inputs=True) -> Optional[str]
```

**Tabs created:**
- Input dataset (if `include_input=True`)
- `{model_name}_filters` - Filter results
- `{model_name}_attrs` - Attribute results

**Note:** Requires `openpyxl` package (not in backend dependencies yet)

### 4.4 Dashboard Data Requirements

For MasMeCrece dashboards, we need:

| Dashboard | Required Data | gabeda_core Output |
|-----------|---------------|-------------------|
| Annual Overview | Monthly aggregates | attrs_df grouped by month |
| Monthly Details | Daily aggregates | attrs_df grouped by day |
| Product Performance | Product metrics | attrs_df grouped by product_id |
| Location Breakdown | Location metrics | attrs_df grouped by location_id |

**Integration Point:** The aggregation service (`backend/app/services/aggregation_service.py`) should consume `attrs_df` and store in aggregate tables.

---

## 5. Core State Management (AC#1, AC#4)

### 5.1 GabedaContext

**Location:** `src/gabeda/core/context.py`

```python
class GabedaContext:
    def __init__(user_config: Dict[str, Any])

    # Attributes
    user_config: Dict          # Immutable user config
    datasets: Dict[str, DataFrame]  # Named DataFrames
    models: Dict[str, Dict]    # Model outputs with metadata
    history: List[Dict]        # Execution log
    run_id: str                # Unique run identifier

    # Dataset Management
    def set_dataset(name, df, metadata=None) -> None
    def get_dataset(name) -> Optional[DataFrame]
    def list_datasets() -> List[str]

    # Model Output Management
    def set_model_output(model_name, outputs, cfg_model=None) -> None
    def get_model_output(model_name) -> Optional[Dict]
    def get_model_filters(model_name) -> Optional[DataFrame]
    def get_model_attrs(model_name) -> Optional[DataFrame]
    def get_model_input(model_name) -> Optional[DataFrame]
    def list_models() -> List[str]

    # Persistence
    def save_state(output_base: str) -> str
    @classmethod
    def load_state(state_dir: str) -> Tuple[GabedaContext, Dict]
```

### 5.2 ConfigManager

**Location:** `src/gabeda/core/config.py`

```python
class ConfigManager:
    def __init__(user_config: Dict[str, Any])

    # User Config (immutable)
    def get_user_config(key, default=None) -> Any
    def get_all_user_config() -> Dict

    # Runtime Config (per-model)
    def set_runtime_config(model_name, config) -> None
    def merge_runtime_config(model_name, updates) -> None
    def get_runtime_config(model_name) -> Optional[Dict]

    # Combined Access
    def get_effective_config(model_name) -> Dict  # user + runtime merged
```

### 5.3 Initialization Sequence

```python
# 1. Create user configuration
user_config = {
    'client': 'masmecrece',
    'data_schema': {...},
    'default_formats': {'date': '%Y-%m-%d'},
}

# 2. Initialize context and config manager
context = GabedaContext(user_config)
config_manager = ConfigManager(user_config)

# 3. Load and preprocess data
loader = DataLoader()
raw_df = loader.load_csv('transactions.csv')

validator = DataValidator()
result = validator.validate_all(raw_df, required_cols=['in_dt', 'in_trans_id', ...])

schema_processor = SchemaProcessor()
processed = schema_processor.process_schema(raw_df, {'data_schema': {...}})

# 4. Store preprocessed data
context.set_dataset('preprocessed', processed.df)

# 5. Optional: Enrich with synthetic features
enricher = SyntheticEnricher()
enriched_df = enricher.enrich(processed.df)
context.set_dataset('enriched', enriched_df)

# 6. Execute models
executor = ModelExecutor(...)
orchestrator = ExecutionOrchestrator(executor, context)
orchestrator.execute_single_model('product_stats', cfg_model, 'enriched')

# 7. Access results
attrs_df = context.get_model_attrs('product_stats')
```

---

## 6. Dependencies & Compatibility (AC#5)

### 6.1 Capability Matrix

| Package | gabeda_core Requires | Backend Has | Status |
|---------|---------------------|-------------|--------|
| Python | ≥3.9 | 3.11+ | ✅ Compatible |
| pandas | ≥2.1.0 | 2.3.3 | ✅ Compatible |
| numpy | ≥1.24.0 | 2.3.5 | ✅ Compatible |
| openpyxl | ≥3.1.0 | Not installed | ⚠️ MISSING |
| typing-extensions | ≥4.5.0 | (implicit) | ✅ Available |
| matplotlib | Not declared | Not installed | ❌ UNDECLARED |

### 6.2 Issues Found

#### Issue 1: Unused matplotlib Import (CRITICAL)

**File:** `src/gabeda/execution/groupby.py:10`
```python
from matplotlib.pylab import f  # UNUSED - causes import error
```

**Impact:** Package fails to import without matplotlib
**Fix:** Remove the unused import (Story 4.5-3)

#### Issue 2: Missing openpyxl

**Required by:** Excel export functionality
**Fix options:**
1. Add to backend dependencies (if Excel export needed)
2. Skip Excel export, use context directly (recommended for API)

### 6.3 Backend pyproject.toml Note

Line 28-29 in `backend/pyproject.toml`:
```toml
# NOTE: gabeda-core from GitHub - install with: uv pip install git+https://github.com/Brownbull/gabeda_core.git
# "gabeda-core @ git+https://github.com/Brownbull/gabeda_core.git",
```

**Recommendation:** Install as local package instead (see Integration Recommendations)

---

## 7. Tests & Notebooks (AC#6)

### 7.1 Test Structure

```
gabeda_core/tests/
├── unit/
│   ├── core/               # Context, config tests
│   ├── execution/          # Multi-groupby tests
│   ├── features/           # Resolver, store, inheritance tests
│   ├── utils/              # Utility function tests
│   └── export/             # Excel export tests
├── integration/
│   └── test_refactored_architecture.py
├── validation/
│   ├── test_runner.py
│   └── test_data_generator.py
├── notebooks/              # Notebook-based tests
│   └── test_*.py
└── data_generators/        # Test data generation
    └── generate_*.py
```

**Estimated test count:** 27+ test files

### 7.2 Notebook Categories

| Category | Count | Purpose |
|----------|-------|---------|
| development/ | 10 | Core development notebooks |
| from_store/ | 2 | Feature store usage examples |
| by_user/ | 3 | User persona examples |
| insights/ | 4 | Business analysis examples |
| synthetic/ | 1 | Synthetic feature development |

### 7.3 Test Data Available

**Location:** `tests/data_generators/`

| Generator | Output |
|-----------|--------|
| `generate_test_cases.py` | Standard test transactions |
| `generate_key_test_cases.py` | Edge case transactions |
| `generate_lucky_test_cases.py` | Column inference tests |
| `generate_test_transactions.py` | Volume test data |

**Sample data format:** Uses COLUMN_SCHEMA with required columns:
- `in_dt`, `in_trans_id`, `in_product_id`, `in_quantity`, `in_price_total`

---

## 8. Data Flow Diagram (AC#1)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           gabeda_core Data Flow                             │
└─────────────────────────────────────────────────────────────────────────────┘

                                    CSV/Excel/DataFrame
                                           │
                                           ▼
                               ┌───────────────────────┐
                               │      DataLoader       │
                               │  load_from_source()   │
                               └───────────────────────┘
                                           │
                                           ▼
                               ┌───────────────────────┐
                               │    DataValidator      │
                               │    validate_all()     │
                               │    (reject bad rows)  │
                               └───────────────────────┘
                                           │
                                           ▼
                               ┌───────────────────────┐
                               │   SchemaProcessor     │
                               │   process_schema()    │
                               │   (map columns/types) │
                               └───────────────────────┘
                                           │
                              ┌────────────┴────────────┐
                              ▼                         ▼
                    ┌─────────────────┐     ┌─────────────────┐
                    │ SyntheticEnricher│     │  Skip Enrichment │
                    │     enrich()    │     │  (minimal data)  │
                    └─────────────────┘     └─────────────────┘
                              │                         │
                              └──────────┬──────────────┘
                                         ▼
                               ┌───────────────────────┐
                               │    GabedaContext      │
                               │  set_dataset('prep')  │
                               └───────────────────────┘
                                         │
                                         ▼
                               ┌───────────────────────┐
                               │  DependencyResolver   │
                               │ resolve_dependencies()│
                               │   (build exec_seq)    │
                               └───────────────────────┘
                                         │
                                         ▼
                               ┌───────────────────────┐
                               │    ModelExecutor      │
                               │   execute_model()     │
                               └───────────────────────┘
                                         │
                                         ▼
                               ┌───────────────────────┐
                               │  GroupByProcessor     │
                               │ process_all_groups()  │
                               │   ┌─────────────────┐ │
                               │   │ 4-CASE LOGIC    │ │
                               │   │ per group loop  │ │
                               │   └─────────────────┘ │
                               └───────────────────────┘
                                         │
                              ┌──────────┴──────────┐
                              ▼                     ▼
                    ┌─────────────────┐   ┌─────────────────┐
                    │   filters_df    │   │    attrs_df     │
                    │  (row-level)    │   │  (aggregated)   │
                    └─────────────────┘   └─────────────────┘
                              │                     │
                              └──────────┬──────────┘
                                         ▼
                               ┌───────────────────────┐
                               │    GabedaContext      │
                               │  set_model_output()   │
                               └───────────────────────┘
                                         │
                              ┌──────────┴──────────┐
                              ▼                     ▼
                    ┌─────────────────┐   ┌─────────────────┐
                    │  ExcelExporter  │   │ Backend Service │
                    │   (optional)    │   │ (API response)  │
                    └─────────────────┘   └─────────────────┘
```

---

## 9. Integration Recommendations (AC#6)

### 9.1 Development Approach: In-Codebase Integration

**Decision:** Keep gabeda_core as part of the monorepo codebase (not as installed package).

**Rationale:**
- Active development phase - code changes are expected
- No need for package versioning, upload, reinstall cycle
- Direct code modifications in `/gabeda_core/` immediately available
- Future: Extract as installable package once stable

**Setup for Backend:**

```bash
# Option 1: PYTHONPATH in development
export PYTHONPATH=/path/to/masmecrece/gabeda_core/src:$PYTHONPATH

# Option 2: In Celery worker startup (celery_app.py)
import sys
sys.path.insert(0, '/path/to/masmecrece/gabeda_core/src')

# Option 3: In pytest conftest.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'gabeda_core' / 'src'))
```

### 9.2 Wrapper Service Pattern

Create `GabedaService` in `backend/app/services/gabeda_service.py`:

```python
# backend/app/services/gabeda_service.py
import sys
from pathlib import Path

# Add gabeda_core to path (in-codebase approach)
GABEDA_PATH = Path(__file__).parent.parent.parent.parent.parent / 'gabeda_core' / 'src'
if str(GABEDA_PATH) not in sys.path:
    sys.path.insert(0, str(GABEDA_PATH))

from gabeda import (
    GabedaContext,
    DataLoader,
    DataValidator,
    SchemaProcessor,
    ModelExecutor,
    GroupByProcessor,
    FeatureCalculator,
    FeatureAnalyzer,
    FeatureTypeDetector,
    FeatureStore,
)

class GabedaService:
    """Wrapper service for gabeda_core engine."""

    def __init__(self):
        self.feature_store = FeatureStore()
        self.detector = FeatureTypeDetector()
        self.analyzer = FeatureAnalyzer(self.feature_store, self.detector)
        self.calculator = FeatureCalculator()
        self.groupby_processor = GroupByProcessor(self.calculator, self.detector)
        self.executor = ModelExecutor(self.analyzer, self.groupby_processor)

    async def enrich_transactions(
        self,
        df: pd.DataFrame,
        company_id: str,
        mapping_config: dict
    ) -> pd.DataFrame:
        """Enrich transactions with calculated features."""
        # ... implementation

    def get_aggregates(
        self,
        context: GabedaContext,
        model_name: str
    ) -> pd.DataFrame:
        """Get aggregated results for dashboard."""
        return context.get_model_attrs(model_name)
```

### 9.3 Risks and Mitigations

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| matplotlib import error | HIGH | BLOCKING | Remove unused import in Story 4.5-3 |
| openpyxl missing | MEDIUM | LOW | Skip Excel export, use DataFrames |
| Memory for large datasets | MEDIUM | MEDIUM | Process in chunks, use Celery |
| Feature store path issues | LOW | MEDIUM | Configure absolute paths |
| Column name mismatches | LOW | HIGH | Validate mapping templates |

### 9.4 Story Complexity Estimates

| Story | Description | Estimate | Notes |
|-------|-------------|----------|-------|
| 4.5-2 | Standalone test suite | 4-6 hours | pytest + notebooks |
| 4.5-3 | Code quality & optimization | 4-6 hours | Fix matplotlib, add types |
| 4.5-4 | Backend integration layer | 6-8 hours | GabedaService + deps |
| 4.5-5 | Enrichment Celery task | 6-8 hours | enrich_data_task + progress |
| 4.5-6 | Re-enable aggregation | 4-6 hours | Connect to Story 4-6 |

### 9.5 Test Data Requirements for Story 4.5-2

1. **Sample transactions CSV** with all required columns:
   - `in_dt`, `in_trans_id`, `in_product_id`, `in_quantity`, `in_price_total`

2. **Edge case data:**
   - Missing optional columns (to test inference)
   - Invalid dates (to test validation)
   - Duplicate rows (to test quality checks)

3. **Volume test data:**
   - 1,000 rows for unit tests
   - 10,000 rows for performance tests

**Source:** Reuse `gabeda_core/tests/data_generators/`

---

## 10. Appendix: Module Reference

### 10.1 Entry Points for Backend Integration

| Class | Module | Purpose |
|-------|--------|---------|
| `GabedaContext` | core.context | State management (REQUIRED) |
| `DataLoader` | preprocessing.loaders | CSV/Excel loading |
| `DataValidator` | preprocessing.validators | Data validation |
| `SchemaProcessor` | preprocessing.schema | Column mapping |
| `SyntheticEnricher` | preprocessing.synthetic | Column inference |
| `ModelExecutor` | execution.executor | Model execution |
| `GroupByProcessor` | execution.groupby | 4-case logic |
| `FeatureStore` | features.store | Feature definitions |

### 10.2 Constants Reference

From `core/constants.py`:

```python
# Default values
DEFAULT_FLOAT = -16.0
DEFAULT_INT = -16
DEFAULT_STRING = "UNKNOWN"

# Business thresholds
MARGIN_THRESHOLD_PCT = 10.0
LOW_STOCK_THRESHOLD = 10
DEAD_STOCK_DAYS = 30

# Required columns
REQUIRED_COLUMNS = ['in_dt', 'in_trans_id', 'in_product_id', 'in_quantity', 'in_price_total']

# Inferable columns
INFERABLE_COLUMNS = ['in_cost_unit', 'in_cost_total', 'in_price_unit',
                     'in_discount_total', 'in_commission_total', 'in_margin']
```

---

## Change Log

| Date | Author | Description |
|------|--------|-------------|
| 2025-12-02 | Dev Agent | Initial architecture document created |
