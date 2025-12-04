# gabeda_core Module Map

**Story:** 4.5-1
**Created:** 2025-12-02

## Module Dependency Graph

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                          MODULE DEPENDENCY MAP                                │
│                                                                               │
│   ┌─────────────┐                                                             │
│   │   UTILS     │  (No external deps - Foundation layer)                      │
│   │  7 modules  │                                                             │
│   └──────┬──────┘                                                             │
│          │                                                                    │
│          ▼                                                                    │
│   ┌─────────────┐                                                             │
│   │    CORE     │  depends on: utils                                          │
│   │  5 modules  │  provides: GabedaContext, ConfigManager, constants          │
│   └──────┬──────┘                                                             │
│          │                                                                    │
│          ├──────────────────────┬─────────────────────┐                       │
│          ▼                      ▼                     ▼                       │
│   ┌─────────────┐       ┌─────────────┐       ┌─────────────┐                │
│   │  FEATURES   │       │ PREPROCESS  │       │   EXPORT    │                │
│   │  4 modules  │       │  5 modules  │       │  2 modules  │                │
│   └──────┬──────┘       └──────┬──────┘       └─────────────┘                │
│          │                     │                                              │
│          ├─────────────────────┤                                              │
│          ▼                     ▼                                              │
│   ┌─────────────────────────────────┐                                         │
│   │          EXECUTION              │                                         │
│   │           5 modules             │                                         │
│   │  (GroupByProcessor = 4-CASE)    │                                         │
│   └─────────────────────────────────┘                                         │
│                                                                               │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Module Details

### Layer 0: UTILS (No Dependencies)

| Module | Functions | Used By |
|--------|-----------|---------|
| `logger.py` | setup_logging, get_logger | All modules |
| `dict_utils.py` | safe_get, normalize_to_list, merge_dicts | core, features |
| `file_utils.py` | ensure_path_exists, save_json, load_json | core, features |
| `column_utils.py` | select_columns_safe, filter_columns | preprocessing |
| `log_utils.py` | log_operation_start, log_progress | execution |
| `validation_utils.py` | validate_dataframe, validate_all | preprocessing |
| `error_utils.py` | safe_execute, error_context | all |

### Layer 1: CORE (Depends on utils)

| Module | Classes | Purpose |
|--------|---------|---------|
| `context.py` | GabedaContext | Central state management |
| `config.py` | ConfigManager | Configuration handling |
| `constants.py` | COLUMN_SCHEMA, defaults | System constants |
| `results.py` | OperationResult, ModelOutput | Result dataclasses |
| `persistence.py` | save_context_state, load_context_state | State persistence |

### Layer 2a: FEATURES (Depends on core, utils)

| Module | Classes | Purpose |
|--------|---------|---------|
| `store.py` | FeatureStore | Feature storage and loading |
| `detector.py` | FeatureTypeDetector | Aggregation keyword detection |
| `resolver.py` | DependencyResolver | DFS dependency resolution |
| `analyzer.py` | FeatureAnalyzer | Feature analysis for execution |

### Layer 2b: PREPROCESSING (Depends on core, utils)

| Module | Classes | Purpose |
|--------|---------|---------|
| `loaders.py` | DataLoader | CSV/Excel/DataFrame loading |
| `validators.py` | DataValidator, ValidationResult | Data validation |
| `transformers.py` | ColumnMapper, TypeConverter | Data transformation |
| `schema.py` | SchemaProcessor, ProcessedSchema | Schema processing |
| `synthetic.py` | SyntheticEnricher | Column inference |

### Layer 2c: EXPORT (Depends on core, utils)

| Module | Classes | Purpose |
|--------|---------|---------|
| `excel.py` | ExcelExporter | Excel file generation |
| `formatters.py` | ExcelFormatter | Excel formatting |

### Layer 3: EXECUTION (Depends on core, features, preprocessing)

| Module | Classes | Purpose |
|--------|---------|---------|
| `calculator.py` | FeatureCalculator | Feature calculation |
| `groupby.py` | GroupByProcessor | 4-CASE LOGIC (KEY!) |
| `executor.py` | ModelExecutor | Single model execution |
| `orchestrator.py` | ExecutionOrchestrator | Multi-model pipeline |
| `external_data.py` | ExternalDataManager | External data joins |

---

## Import Hierarchy

```python
# Level 0: No imports from gabeda
from gabeda.utils import get_logger, safe_get, ensure_path_exists

# Level 1: Imports from utils only
from gabeda.core import GabedaContext, ConfigManager
from gabeda.core.constants import COLUMN_SCHEMA

# Level 2: Imports from core and utils
from gabeda.features import FeatureStore, DependencyResolver
from gabeda.preprocessing import DataLoader, DataValidator
from gabeda.export import ExcelExporter

# Level 3: Imports from all lower levels
from gabeda.execution import ModelExecutor, GroupByProcessor
```

---

## Cross-Package Dependencies

| From Package | To Package | Dependency Reason |
|--------------|------------|-------------------|
| core → | utils | Logging, file operations |
| features → | core | constants.COLUMN_SCHEMA |
| features → | utils | Logging, dict operations |
| preprocessing → | core | constants.COLUMN_SCHEMA |
| preprocessing → | features | FeatureStore for synthetic enricher |
| execution → | core | GabedaContext for state |
| execution → | features | FeatureAnalyzer, FeatureTypeDetector |
| export → | core | GabedaContext for data access |

---

## Circular Dependency Prevention

**Rule:** Higher layers can import from lower layers, but not vice versa.

```
execution → features → core → utils
     ↓          ↓        ↓
export   preprocessing   ↓
     ↓          ↓        ↓
     └──────────┴────────┘
```

**TYPE_CHECKING trick for hints:**

```python
# In groupby.py - avoids circular import
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gabeda.core.context import GabedaContext
```

---

## Public API Surface

**From `gabeda/__init__.py`:**

```python
# Tier 1: Most Commonly Used
GabedaContext              # State management
ExecutionOrchestrator      # Pipeline execution
ModelExecutor              # Single model execution

# Tier 2: Configuration & Setup
ConfigManager              # Configuration handling
constants                  # System constants

# Tier 3: Data Processing
DataLoader                 # Data loading (preprocessing)
DataValidator              # Data validation
SchemaProcessor            # Column mapping

# Tier 4: Feature Management
FeatureStore               # Feature storage
FeatureAnalyzer            # Feature analysis
DependencyResolver         # Dependency resolution

# Tier 5: Output
ExcelExporter              # Excel export
GroupByProcessor           # 4-case logic (advanced usage)
```

---

## Backend Integration Entry Points

For MasMeCrece backend, import order:

```python
# Step 1: Core imports
from gabeda import GabedaContext, ConfigManager

# Step 2: Data processing
from gabeda.preprocessing import DataLoader, DataValidator, SchemaProcessor

# Step 3: Execution (most complex)
from gabeda import (
    FeatureStore,
    FeatureAnalyzer,
    FeatureTypeDetector,
    FeatureCalculator,
    GroupByProcessor,
    ModelExecutor,
)

# Step 4: Optional - Export (requires openpyxl)
# from gabeda import ExcelExporter  # Skip for API-only usage
```
