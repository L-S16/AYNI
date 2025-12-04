# Core Principles - DO NOT BREAK

## Overview

These are the fundamental architectural principles that MUST be maintained. Breaking these principles will compromise the integrity of the GabeDA system.

## The 9 Core Principles

### ✅ 1. Single Responsibility Principle

**Rule:** Each module does ONE thing and does it well.

**Why:** Simplifies testing, debugging, and maintenance. Makes code predictable and reusable.

**Example:**
- `DataLoader` loads data (doesn't validate or transform)
- `SchemaProcessor` maps columns (doesn't load or enrich)
- `SyntheticEnricher` infers columns (doesn't load or validate)

**DO NOT:**
- Add validation logic to DataLoader
- Add enrichment logic to SchemaProcessor
- Mix concerns across modules

---

### ✅ 2. Single Input Per Model

**Rule:** Each model receives exactly 1 input dataframe.

**Why:** Simplifies data flow, makes debugging easier, enables clear checkpointing.

**Example:**
```python
# CORRECT - Single input
result = executor.execute(ctx, cfg_model)

# WRONG - Multiple inputs
result = executor.execute(ctx, df1, df2, df3)
```

**External data is joined via configuration, not passed as separate inputs.**

---

### ✅ 3. DFS-Based Dependency Resolution

**Rule:** Features are automatically ordered by dependencies using Depth-First Search traversal.

**Why:** Eliminates manual ordering errors, ensures dependencies computed before dependents, optimizes execution.

**Example:**
```python
# Define features in ANY order
features = {
    'margin_pct': margin_pct,           # Depends on next two
    'prod_revenue_sum': prod_revenue,    # No dependencies
    'prod_cost_sum': prod_cost          # No dependencies
}

# DFS resolver automatically orders: [prod_revenue_sum, prod_cost_sum, margin_pct]
```

**DO NOT:**
- Manually specify execution order
- Assume features run in definition order
- Create circular dependencies

---

### ✅ 4. 4-Case Logic Execution

**Rule:** GroupByProcessor implements 4 distinct execution cases to handle all feature types.

**Why:** Enables filters to use attributes (KEY INNOVATION), maintains single-loop efficiency.

**The 4 Cases:**
- **Case 1:** Standard filter (row-level, data_in only)
- **Case 2:** Filter using attributes (row-level, data_in + agg_results) ⭐
- **Case 3:** Attribute with aggregation (group-level)
- **Case 4:** Attribute composition (attribute-only inputs)

**DO NOT:**
- Bypass 4-case logic with custom execution
- Modify case detection logic without architectural review
- Assume all features are treated the same

**Reference:** [4-Case Logic](4_case_logic.md)

---

### ✅ 5. Immutable User Configuration

**Rule:** User-provided config never changes during execution. System may add defaults or computed values, but never modifies user inputs.

**Why:** Ensures reproducibility, prevents unexpected behavior, makes debugging possible.

**Example:**
```python
# CORRECT - Config stays unchanged
base_cfg = {'client': 'test', 'input_file': 'data.csv'}
ctx = GabedaContext(base_cfg)
# base_cfg is still {'client': 'test', 'input_file': 'data.csv'}

# WRONG - Modifying user config
base_cfg['processed'] = True  # Don't do this
```

**System can create internal config copies with additions:**
```python
internal_cfg = base_cfg.copy()
internal_cfg['_computed_timestamp'] = datetime.now()  # OK - internal use
```

---

### ✅ 6. Save Checkpoints After Transformations

**Rule:** Save data after every major transformation to enable recovery and inspection.

**Why:** Enables debugging, supports incremental execution, allows pipeline restarts.

**When to Save:**
- After raw data ingestion
- After schema processing
- After synthetic enrichment
- After each aggregation level
- After final computations

**Example:**
```python
# Load and save
df_raw = loader.load_csv(file_path)
ctx.add_dataset('raw', df_raw)

# Process and save
df_schema = schema_processor.process(df_raw)
ctx.add_dataset('cleaned', df_schema)

# Aggregate and save
result = executor.execute(ctx, cfg_daily)
ctx.add_dataset('daily_attrs', result)

# Save context
ctx.save()
```

---

### ✅ 7. Type Annotations on All Functions

**Rule:** All functions MUST have type hints for parameters and return values.

**Why:** Enables automatic feature type detection, improves IDE support, documents expected inputs/outputs.

**Example:**
```python
# CORRECT - Full type hints
def margin_pct(prod_revenue_sum: float, prod_cost_sum: float) -> float:
    """Calculate margin percentage"""
    if prod_revenue_sum == 0:
        return 0.0
    return ((prod_revenue_sum - prod_cost_sum) / prod_revenue_sum) * 100

# WRONG - Missing type hints
def margin_pct(prod_revenue_sum, prod_cost_sum):  # Can't detect feature type!
    return ((prod_revenue_sum - prod_cost_sum) / prod_revenue_sum) * 100
```

**Type hints are CRITICAL for:**
- Feature type detection (filter vs attribute)
- Dependency resolution
- Validation
- Case assignment (4-case logic)

---

### ✅ 8. Logging in Every Module

**Rule:** Every module uses `get_logger(__name__)` for consistent logging.

**Why:** Enables debugging, provides execution audit trail, allows log level control.

**Example:**
```python
# CORRECT - Module-level logger
from src.utils.logger import get_logger

logger = get_logger(__name__)

def process_data(df):
    logger.info(f"Processing {len(df)} rows")
    # ... processing
    logger.debug("Processing complete")
    return result

# WRONG - Print statements
def process_data(df):
    print(f"Processing {len(df)} rows")  # Don't use print
    return result
```

**Log Levels:**
- `DEBUG` - Detailed execution info
- `INFO` - Key milestones
- `WARNING` - Recoverable issues
- `ERROR` - Failures

---

### ✅ 9. Tests in /test Folder, Must Be Repeatable

**Rule:** All tests live in `/test` folder and MUST be idempotent (repeatable).

**Why:** Ensures test reliability, enables CI/CD, allows development iteration.

**Requirements:**
- Tests in `/test` folder (organized by package)
- Tests clean up after themselves
- Tests don't depend on external state
- Tests produce same results on multiple runs
- Always append to [Test Manifest](../../../ai/testing/TEST_MANIFEST.md)

**Example:**
```python
# CORRECT - Repeatable test
def test_context_creation():
    ctx = GabedaContext('test_client', 'test')
    assert ctx.client == 'test_client'

    # Cleanup
    import shutil
    if ctx.context_dir.exists():
        shutil.rmtree(ctx.context_dir)

# WRONG - Non-repeatable test
def test_with_random_data():
    df = pd.DataFrame({'value': np.random.rand(100)})  # Different every time!
    result = calculate_mean(df['value'])
    # How to assert?
```

**Reference:** [Testing Guidelines](testing_guidelines.md)

---

## Living Documents (9 Append-Only Files)

**CRITICAL:** These documents are continuously updated. **APPEND** to these instead of creating new files.

| Document | Location | Purpose | When to Use |
|----------|----------|---------|-------------|
| **CHANGELOG.md** | `ai/` | All code changes | After modifying `.py` files |
| **ISSUES.md** | `ai/` | Bug fixes and resolutions | After fixing bugs |
| **PROJECT_STATUS.md** | `ai/` | Current sprint status | Weekly updates |
| **FEATURE_IMPLEMENTATIONS.md** | `ai/` | New features added | After implementing features |
| **TESTING_RESULTS.md** | `ai/` | Test execution results | After running tests |
| **ARCHITECTURE_DECISIONS.md** | `ai/architect/` | Design decisions (ADRs) | When making architectural choices |
| **NOTEBOOK_IMPROVEMENTS.md** | `ai/guides/` | Notebook refactoring | When improving notebooks |
| **FUTURE_ENHANCEMENTS.md** | `ai/planning/` | Future TODOs | When proposing enhancements |
| **TEST_MANIFEST.md** | `ai/testing/` | Complete test catalog | When adding/modifying tests ⭐ |
| **CLEANUP_LOG.md** | `ai/cleanup/` | Cleanup operations | After cleanup operations |
| **SKILLS_MANAGEMENT.md** | `ai/` | Skills tracking | When creating/updating skills |

### Documentation Workflow

1. Check if your change fits one of these 9 living documents
2. If YES → **APPEND** to that document (do NOT create new file)
3. If NO → Check [Documentation Guidelines](../../../ai/standards/DOCUMENTATION_STANDARD.md)
4. **NEVER create documentation files without checking guidelines first**

---

## Enforcement

### Code Reviews

All code changes should verify:
- [ ] Module follows Single Responsibility
- [ ] Model accepts single input
- [ ] Dependencies resolvable via DFS
- [ ] 4-case logic not bypassed
- [ ] Config not mutated
- [ ] Checkpoints saved appropriately
- [ ] Type hints present
- [ ] Logging used (not print)
- [ ] Tests created in `/test`
- [ ] Tests are repeatable
- [ ] Living documents updated

### Architectural Red Flags

**STOP and reconsider if:**
- Creating new execution path outside 4-case logic
- Adding multiple inputs to a model
- Manually specifying feature execution order
- Modifying user config during execution
- Skipping checkpoint saves
- Using print instead of logging
- Creating tests outside `/test`
- Creating new documentation files without checking guidelines

---

## Related Files

- [Module Reference](module_reference.md) - Single Responsibility in practice
- [Data Flow Pipeline](data_flow_pipeline.md) - Checkpoint strategy
- [4-Case Logic](4_case_logic.md) - Execution model
- [Dependency Resolution](dependency_resolution.md) - DFS traversal
- [Testing Guidelines](testing_guidelines.md) - Test requirements
- [Configuration Patterns](configuration_patterns.md) - Immutable config pattern
