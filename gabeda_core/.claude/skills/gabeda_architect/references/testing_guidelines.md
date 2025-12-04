# Testing Guidelines - Requirements and Best Practices

## Overview

All tests MUST be created in the `/test` folder, be repeatable (idempotent), and follow established patterns. Testing is mandatory for all new features and modules.

## Test Statistics (Current)

**Total Tests:** 197
- Integration Tests: 6 tests
- Unit Tests: 108 tests
- Validation Suite: 69 test cases (100% rule coverage, 11/11 rules)
- Notebook Tests: 14 tests

**Code Coverage:** 85% (target: ≥85%)

**Coverage by Module:**
- src/core: 90%
- src/preprocessing: 85%
- src/features: 88%
- src/execution: 82%
- src/export: 75%
- src/utils: 92%

---

## Test Location Rules

### Where Tests Live

**MUST use `/test` folder** - organized by package structure:

```
test/
├── integration/           # End-to-end workflow tests (6 tests)
│   ├── test_persistence.py
│   ├── test_load_save.py
│   └── test_multi_model.py
│
├── unit/                  # Module-level tests (108 tests)
│   ├── core/             # Core module tests
│   │   ├── test_context.py
│   │   ├── test_config.py
│   │   └── test_persistence.py
│   ├── features/         # Feature module tests
│   │   ├── test_store.py
│   │   └── test_resolver.py
│   ├── execution/        # Execution module tests
│   │   ├── test_calculator.py
│   │   └── test_groupby.py
│   ├── export/           # Export module tests
│   │   └── test_excel.py
│   └── utils/            # Utility module tests
│       └── test_column_utils.py
│
├── validation/           # Data validation suite (69 test cases)
│   ├── test_runner.py
│   └── validation_rules/
│
├── notebooks/            # Notebook execution tests (14 tests)
│   ├── test_notebook_execution.py
│   └── test_notebook_outputs.py
│
└── data_generators/      # Test data generation scripts
    └── generate_test_data.py
```

### Naming Conventions

**Test Files:**
- Pattern: `test_{module_name}.py` or `test_{feature_name}.py`
- Examples: `test_context.py`, `test_groupby.py`, `test_pdf_export.py`

**Test Functions:**
- Pattern: `test_{what_is_being_tested}()`
- Examples: `test_context_creation()`, `test_dependency_resolution()`, `test_external_data_merge()`

---

## Test Repeatability Requirements

### Idempotency

Tests MUST produce the same results when run multiple times:

```python
# GOOD - Repeatable
def test_feature_calculation():
    """Test produces same result every time"""
    test_data = pd.DataFrame({
        'value': [1, 2, 3, 4, 5]
    })
    result = calculate_mean(test_data['value'])
    assert result == 3.0  # Always true

# BAD - Non-repeatable
def test_with_random_data():
    """Test result varies each run"""
    test_data = pd.DataFrame({
        'value': np.random.rand(100)  # Different every time!
    })
    result = calculate_mean(test_data['value'])
    # How do you assert?
```

### Self-Contained

Tests MUST NOT depend on external state or previous test runs:

```python
# GOOD - Self-contained
def test_save_context():
    """Creates its own test data"""
    # Setup
    ctx = GabedaContext('test_client', 'test')
    test_df = pd.DataFrame({'col': [1, 2, 3]})
    ctx.add_dataset('test_data', test_df)

    # Execute
    ctx.save()

    # Cleanup
    shutil.rmtree(ctx.context_dir)

# BAD - Depends on external state
def test_load_context():
    """Assumes context already exists"""
    ctx = GabedaContext.load('test_client')  # What if it doesn't exist?
    assert ctx is not None
```

### Cleanup

Tests MUST clean up after themselves:

```python
import pytest
import shutil
from pathlib import Path

def test_context_persistence():
    """Test with proper cleanup"""
    # Setup
    test_dir = Path('test_contexts/test_123')

    try:
        # Execute
        ctx = GabedaContext('test_123', 'test')
        ctx.save()

        # Assert
        assert test_dir.exists()

    finally:
        # Cleanup - ALWAYS runs
        if test_dir.exists():
            shutil.rmtree(test_dir)
```

---

## Test Structure Template

### Basic Test

```python
# test/unit/features/test_example.py
import pytest
import pandas as pd
import numpy as np
from pathlib import Path

def test_feature_calculation():
    """
    Test description: What this test validates

    Test case: Specific scenario being tested
    """
    # Setup - Create test data
    test_data = pd.DataFrame({
        'price': [10.0, 20.0, 30.0],
        'quantity': [1, 2, 3]
    })

    # Execute - Run the function
    result = calculate_total(test_data['price'], test_data['quantity'])

    # Assert - Verify results
    expected = np.array([10.0, 40.0, 90.0])
    np.testing.assert_array_equal(result, expected)

    # Cleanup - Remove any test artifacts
    # (if applicable)
```

### Test with Fixtures

```python
# test/conftest.py
import pytest
import pandas as pd

@pytest.fixture
def sample_transactions():
    """Reusable test data fixture"""
    return pd.DataFrame({
        'trans_id': ['T001', 'T002', 'T003'],
        'price': [100.0, 200.0, 150.0],
        'quantity': [1, 2, 1]
    })

# test/unit/features/test_with_fixture.py
def test_using_fixture(sample_transactions):
    """Test using fixture data"""
    result = aggregate_revenue(sample_transactions)
    assert result == 450.0
```

### Test with Parametrization

```python
@pytest.mark.parametrize("input_val,expected", [
    (0, 0),
    (10, 100),
    (5, 25),
    (-3, 9),
])
def test_square_function(input_val, expected):
    """Test square function with multiple inputs"""
    result = square(input_val)
    assert result == expected
```

---

## Test Coverage Requirements

### Unit Tests

**What to test:**
- Individual functions in isolation
- Edge cases (empty data, nulls, zeros)
- Error handling
- Type conversions
- Boundary conditions

**Example:**
```python
def test_calculate_margin_edge_cases():
    """Test margin calculation with edge cases"""
    # Zero revenue
    assert calculate_margin(0, 100) == 0

    # Zero cost
    assert calculate_margin(100, 0) == 100

    # Negative values
    with pytest.raises(ValueError):
        calculate_margin(-100, 50)
```

### Integration Tests

**What to test:**
- Multi-module workflows
- Data flow through pipeline stages
- Context save/load cycles
- External data merges
- End-to-end scenarios

**Example:**
```python
def test_daily_aggregation_pipeline():
    """Test complete daily aggregation workflow"""
    # Load
    df = load_test_data('transactions.csv')

    # Process
    ctx = create_context_with_data(df)
    result = execute_daily_model(ctx)

    # Validate
    assert 'daily_attrs' in ctx.list_datasets()
    assert len(result) > 0
    assert 'price_total_sum' in result.columns
```

### Validation Tests

**What to test:**
- Data validation rules
- Schema compliance
- Business rule enforcement
- Input sanitization

---

## Running Tests

### All Tests

```bash
# Run all tests with verbose output
pytest test/ -v

# Run with coverage report
pytest test/ --cov=src --cov-report=html

# Run specific test category
pytest test/unit/ -v
pytest test/integration/ -v
pytest test/validation/ -v
```

### Specific Tests

```bash
# Run single test file
pytest test/unit/core/test_context.py -v

# Run single test function
pytest test/unit/core/test_context.py::test_context_creation -v

# Run tests matching pattern
pytest test/ -k "test_external" -v
```

### With Output

```bash
# Show print statements
pytest test/ -v -s

# Show detailed assertion info
pytest test/ -vv
```

---

## Test Documentation

### When Adding Tests

**ALWAYS append to [Test Manifest](../../../ai/testing/TEST_MANIFEST.md)** with:

1. Test file name
2. Number of tests
3. Purpose/description
4. Date added
5. Coverage area

**Example entry:**
```markdown
### test/unit/features/test_resolver.py
- **Tests:** 12
- **Purpose:** Dependency resolution and DFS traversal
- **Added:** 2024-01-15
- **Coverage:** src/features/resolver.py (95%)
```

### Test Statistics

Update test counts in:
1. Test Manifest
2. This file (Testing Guidelines)
3. Project README if applicable

---

## Best Practices

### 1. Test One Thing Per Test

```python
# GOOD - Single concern
def test_context_creation():
    """Test context is created correctly"""
    ctx = GabedaContext('test', 'test')
    assert ctx.client == 'test'

def test_context_add_dataset():
    """Test adding dataset to context"""
    ctx = GabedaContext('test', 'test')
    df = pd.DataFrame({'col': [1, 2, 3]})
    ctx.add_dataset('test', df)
    assert 'test' in ctx.list_datasets()

# BAD - Multiple concerns
def test_context_everything():
    """Test all context operations"""  # Too broad!
    ctx = GabedaContext('test', 'test')
    assert ctx.client == 'test'
    df = pd.DataFrame({'col': [1, 2, 3]})
    ctx.add_dataset('test', df)
    assert 'test' in ctx.list_datasets()
    ctx.save()
    # ... 50 more lines
```

### 2. Use Descriptive Names

```python
# GOOD
def test_external_data_merge_preserves_join_keys():
    """Test that join keys are not prefixed after merge"""
    pass

# BAD
def test_merge():
    """Test merge"""  # What about the merge?
    pass
```

### 3. Use Sample Data from data/tests/

```python
# GOOD - Use shared test data
test_file = Path('data/tests/sample_transactions.csv')
df = pd.read_csv(test_file)

# OK - Generate inline for simple cases
df = pd.DataFrame({
    'col1': [1, 2, 3],
    'col2': ['a', 'b', 'c']
})
```

### 4. Assert with Context

```python
# GOOD - Clear failure messages
assert len(result) == 10, f"Expected 10 rows, got {len(result)}"
assert 'price' in result.columns, f"Missing 'price' column. Found: {result.columns.tolist()}"

# OK - Basic assertion
assert len(result) == 10
```

### 5. Test Error Cases

```python
def test_context_load_nonexistent():
    """Test loading non-existent context raises error"""
    with pytest.raises(FileNotFoundError):
        GabedaContext.load('nonexistent_client')
```

---

## Related Files

- [Test Manifest](../../../ai/testing/TEST_MANIFEST.md) - Complete test catalog (9th Living Document)
- [Module Reference](module_reference.md) - What to test in each module
- [Data Flow Pipeline](data_flow_pipeline.md) - Integration test scenarios
- [4-Case Logic](4_case_logic.md) - Execution logic to test
