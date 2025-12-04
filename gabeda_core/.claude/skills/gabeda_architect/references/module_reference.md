# Module Reference - GabeDA v2.1 Architecture

## Overview

The `/src` codebase consists of **34 modules** organized into **6 packages**, following the Single Responsibility Principle. Each module has ONE clear purpose and is highly testable in isolation.

## Package Structure

```
src/
├── utils/              # Utilities (7 modules)
│   ├── logger.py       # Centralized logging
│   ├── column_utils.py # Column selection & filtering
│   ├── dict_utils.py   # Dictionary access & normalization
│   ├── error_utils.py  # Error handling utilities
│   ├── file_utils.py   # File I/O operations
│   ├── log_utils.py    # Logging helper functions
│   └── validation_utils.py # Validation helpers
│
├── core/               # Core infrastructure (5 modules)
│   ├── context.py      # GabedaContext - execution state manager
│   ├── config.py       # ConfigManager
│   ├── constants.py    # System-wide constants & defaults
│   ├── persistence.py  # Context serialization & loading
│   └── results.py      # Standardized result classes
│
├── preprocessing/      # Data preparation (5 modules)
│   ├── loaders.py      # CSV/data loading
│   ├── validators.py   # Data validation
│   ├── transformers.py # Data transformations
│   ├── schema.py       # SchemaProcessor - column mapping & type conversion
│   └── synthetic.py    # SyntheticEnricher - auto-infer missing columns
│
├── features/           # Feature management (4 modules)
│   ├── detector.py     # FeatureTypeDetector - detect if aggregation
│   ├── store.py        # FeatureStore - register features
│   ├── resolver.py     # DependencyResolver - DFS resolution
│   └── analyzer.py     # FeatureAnalyzer - extract metadata
│
├── execution/          # Feature computation (5 modules)
│   ├── calculator.py   # FeatureCalculator - compute features
│   ├── groupby.py      # GroupByProcessor - 4-case logic (CRITICAL)
│   ├── executor.py     # ModelExecutor - execute single model
│   ├── orchestrator.py # ModelOrchestrator - multi-model coordination
│   └── external_data.py # External dataset management
│
└── export/             # Output generation (2 modules)
    ├── formatters.py   # Data formatting
    └── excel.py        # ExcelExporter - multi-tab exports with autofilters
```

## Utilities Package (v2.1 Enhancement)

The **utils package** provides comprehensive utility functions used across all modules.

### column_utils.py - Column Operations
- `select_columns_safe()` - Safe column selection with fallback
- `filter_columns()` - Filter columns by pattern
- `ensure_columns_exist()` - Validate required columns
- `deduplicate_columns()` - Remove duplicate column names

### dict_utils.py - Dictionary Utilities
- `safe_get()` - Safe dictionary access with defaults
- `normalize_to_list()` - Convert values to lists
- `merge_dicts()` - Deep merge dictionaries
- `get_nested()` - Access nested dictionary keys

### file_utils.py - File Operations
- Safe file reads/writes
- Path handling and validation
- Directory creation with error handling

### log_utils.py - Logging Helpers
- Structured logging formatters
- Log level management
- Context-aware logging

### validation_utils.py - Validation Helpers
- Type validation
- Range checking
- Required field validation

### error_utils.py - Error Handling
- Custom exception classes
- Error message formatting
- Exception context management

## Coverage Statistics

**Utils Package:** 88 unit tests (highest coverage at 92%)

**Total Test Coverage:**
- Total Tests: 197
- Code Coverage: 85% (target: ≥85%)
- Validation Rules: 100% (11/11 rules)

**Coverage by Module:**
- src/core: 90%
- src/preprocessing: 85%
- src/features: 88%
- src/execution: 82%
- src/export: 75%
- src/utils: 92%

## Related Files

- [Data Flow Pipeline](data_flow_pipeline.md) - How modules interact
- [4-Case Logic](4_case_logic.md) - Critical execution logic (groupby.py)
- [Testing Guidelines](testing_guidelines.md) - Test requirements and structure
