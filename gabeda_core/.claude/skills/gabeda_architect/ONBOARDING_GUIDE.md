# Architect Skill - Onboarding Guide for New Users

**Welcome!** This guide will teach you everything you need to know about using the Architect skill effectively.

---

## Table of Contents

1. [What is the Architect Skill?](#what-is-the-architect-skill)
2. [When Should I Use This Skill?](#when-should-i-use-this-skill)
3. [How Does It Work?](#how-does-it-work)
4. [Understanding the GabeDA Codebase](#understanding-the-gabeda-codebase)
5. [Step-by-Step Workflows](#step-by-step-workflows)
6. [Real-World Examples](#real-world-examples)
7. [Common Mistakes to Avoid](#common-mistakes-to-avoid)
8. [Quick Reference Cheat Sheet](#quick-reference-cheat-sheet)

---

## What is the Architect Skill?

The Architect skill is your **technical implementation expert** for the GabeDA codebase. It helps you:
- Implement new features in `/src`
- Debug the 4-case logic system
- Add new models (aggregation levels)
- Integrate external data
- Test and validate code

### Think of it as your Senior Software Engineer

```
┌─────────────────────────────────────────────────────────────┐
│                     ARCHITECT SKILL                          │
│                                                              │
│  💻 Implement       🐛 Debug          🧪 Test               │
│  • New features    • 4-case logic    • Unit tests          │
│  • New models      • Dependencies    • Integration tests   │
│  • External data   • Errors          • Validation          │
│                                                              │
│  Expert in: /src codebase (34 modules in 6 packages)        │
└─────────────────────────────────────────────────────────────┘
```

### What It Does

- **Implements features** (dead stock detection, reorder recommendations)
- **Adds models** (weekly aggregation, customer profile, product analysis)
- **Debugs errors** ("argument not found", dependency issues)
- **Integrates external data** (column naming, join keys)
- **Tests code** (197 tests, 85% coverage target)
- **Maintains architecture** (9 core principles, DO NOT BREAK)

### What It Does NOT Do

❌ **Define requirements** (use **business** skill instead)
❌ **Create visualizations** (use **insights** skill instead)
❌ **Write marketing content** (use **marketing** skill instead)
❌ **Design UI** (use **ux-design** skill instead)

---

## When Should I Use This Skill?

### Decision Tree: Do I Need Architect Skill?

```
START: What do you need?
│
├─ "I need to implement a feature"
│   └─ ✅ USE ARCHITECT SKILL
│
├─ "I'm getting an 'argument not found' error"
│   └─ ✅ USE ARCHITECT SKILL (debug 4-case logic)
│
├─ "I need to add a new aggregation level"
│   └─ ✅ USE ARCHITECT SKILL (add model)
│
├─ "I need to integrate external data"
│   └─ ✅ USE ARCHITECT SKILL (column naming rules)
│
├─ "I need to define what feature to build"
│   └─ ❌ USE BUSINESS SKILL (requirements)
│
├─ "I need to create a dashboard"
│   └─ ❌ USE INSIGHTS SKILL (visualization)
│
└─ "I need to design the UI"
    └─ ❌ USE UX-DESIGN SKILL (visual design)
```

### Use Architect Skill When You Need:

| Task | Example |
|------|---------|
| **💻 Feature Implementation** | "Implement dead stock detection filter" |
| **🐛 Debug Errors** | "Fix 'argument prod_price_avg not found' error" |
| **📊 Add Model** | "Add weekly aggregation level" |
| **🔗 External Data** | "Integrate supplier cost data" |
| **🧪 Testing** | "Run test suite and fix failures" |
| **📚 Architecture Questions** | "How does dependency resolution work?" |

---

## How Does It Work?

### The Architect Skill Process

```
┌──────────────────────────────────────────────────────────────┐
│                  HOW ARCHITECT SKILL WORKS                    │
└──────────────────────────────────────────────────────────────┘

   INPUT                    PROCESS                   OUTPUT
   ─────                    ───────                   ──────

1. YOU ASK              → Architect reviews:      → FEATURE CODE
   "Implement dead        • module_reference.md
   stock detection"       • 4_case_logic.md         ✓ Filter function
                         • feature_types.md         ✓ Unit test
                         • testing_guidelines.md    ✓ Documentation

2. YOU REPORT           → Architect debugs:       → ERROR FIX
   "Error: argument       • troubleshooting.md
   not found"            • 4_case_logic.md          ✓ Root cause found
                         • Checks if Case 2         ✓ Config updated
                                                    ✓ Test passes

3. YOU REQUEST          → Architect designs:      → NEW MODEL
   "Add weekly            • implementing_new_model
   aggregation"           • configuration_patterns   ✓ config_weekly.py
                         • Creates group_by=['week'] ✓ Weekly features
                                                     ✓ Tests pass
```

### Behind the Scenes: What Happens

When you invoke the architect skill:

1. **Loads core Skill.md** (388 lines)
2. **References relevant bundled resources:**
   - `module_reference.md` (34 modules in 6 packages)
   - `4_case_logic.md` (KEY: Case 2 innovation)
   - `troubleshooting.md` (common errors and fixes)
   - `testing_guidelines.md` (197 tests, 85% coverage)
   - `examples/` (4 implementation guides)
3. **Analyzes** your request through technical lens
4. **Implements** code following GabeDA architecture
5. **Tests** to ensure quality (unit + integration)

**Result:** Working, tested code that follows architecture principles.

---

## Understanding the GabeDA Codebase

### The `/src` Architecture (34 Modules in 6 Packages)

```
┌──────────────────────────────────────────────────────────────┐
│                    /SRC ARCHITECTURE                          │
└──────────────────────────────────────────────────────────────┘

src/
├── utils/          (1 module)
│   └── logger.py   → Logging configuration
│
├── core/           (2 modules)
│   ├── context.py  → GabedaContext (project workspace)
│   └── config.py   → Base configuration
│
├── preprocessing/  (4 modules)
│   ├── loaders.py      → DataLoader (CSV → DataFrame)
│   ├── schema.py       → SchemaProcessor (validate + clean)
│   ├── enricher.py     → SyntheticEnricher (auto-infer 17 cols)
│   └── validator.py    → DataValidator (11 validation rules)
│
├── features/       (4 modules)
│   ├── store.py        → FeatureStore (register all features)
│   ├── resolver.py     → DependencyResolver (DFS ordering)
│   ├── filters.py      → Filter functions (row-level)
│   └── attributes.py   → Attribute functions (aggregated)
│
├── execution/      (4 modules)
│   ├── executor.py     → ModelExecutor (run pipeline)
│   ├── groupby.py      → GroupByProcessor (4-case logic ⭐)
│   ├── aggregator.py   → Aggregator (apply agg functions)
│   └── resolver.py     → Feature dependency resolution
│
└── export/         (2 modules)
    ├── excel.py        → ExcelExporter (save to Excel)
    └── formatter.py    → Formatters (dates, currency)

TOTAL: 17 modules in 6 packages
```

**Most Important Module:** `execution/groupby.py` - Implements 4-case logic (KEY INNOVATION)

---

### The Data Flow Pipeline (7 Stages)

```
┌──────────────────────────────────────────────────────────────┐
│                    DATA FLOW PIPELINE                         │
└──────────────────────────────────────────────────────────────┘

STAGE 1: CSV FILE
    transactions.csv (raw data)
        ↓
STAGE 2: DATA LOADER
    DataLoader.load()
    → DataFrame with original columns
        ↓
STAGE 3: SCHEMA PROCESSOR
    SchemaProcessor.process()
    → Validates required columns
    → Cleans data (dedupe, missing values)
    → Parses dates
        ↓
STAGE 4: SYNTHETIC ENRICHER
    SyntheticEnricher.enrich()
    → Auto-infers 17 columns:
      • time columns (hour, weekday, month, etc.)
      • derived columns (year_month, year_week)
      • IDs (trans_id if missing)
        ↓
STAGE 5: FEATURE STORE
    FeatureStore.register_features()
    → Registers all filters + attributes
    → DependencyResolver orders features (DFS)
        ↓
STAGE 6: MODEL EXECUTOR
    ModelExecutor.execute()
    → GroupByProcessor runs 4-case logic
    → Applies filters (Case 1 & 2)
    → Computes attributes (Case 3 & 4)
        ↓
STAGE 7: EXCEL EXPORTER
    ExcelExporter.export()
    → Saves filtered DataFrame to Excel
    → Formats dates, currency

RESULT: Excel file with insights
```

---

### The 4-Case Logic (KEY INNOVATION ⭐)

This is **the most important concept** in the GabeDA architecture.

```
┌──────────────────────────────────────────────────────────────┐
│                    4-CASE EXECUTION LOGIC                     │
│         (GroupByProcessor - execution/groupby.py)             │
└──────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ CASE 1: Standard Filter                                     │
│ ───────────────────────                                     │
│ Reads: data_in columns only                                 │
│ Example: def price_above_1000(price_total: float) -> bool:  │
│              return price_total > 1000                       │
│                                                             │
│ Use when: Filter based on raw transaction data             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ CASE 2: Filter Using Attributes (⭐ KEY INNOVATION)          │
│ ──────────────────────────────                              │
│ Reads: data_in columns + agg_results (attributes)           │
│ Example: def price_above_avg(                               │
│              price_total: float,                            │
│              prod_price_avg: float  # ← attribute!          │
│          ) -> bool:                                         │
│              return price_total > prod_price_avg            │
│                                                             │
│ Use when: Filter needs aggregated data as input            │
│ Common error: Forgetting to declare attribute in config    │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ CASE 3: Attribute with Aggregation                          │
│ ───────────────────────────────                             │
│ Reads: data_in, applies aggregation function                │
│ Example: def prod_revenue_total(                            │
│              price_total: pd.Series                         │
│          ) -> float:                                        │
│              return price_total.sum()                       │
│                                                             │
│ Use when: Need aggregated metric (sum, mean, count, etc.)  │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ CASE 4: Attribute Composition                               │
│ ───────────────────────                                     │
│ Reads: Other attributes only (no data_in)                   │
│ Example: def profit_margin(                                 │
│              prod_revenue_total: float,                     │
│              prod_cost_total: float                         │
│          ) -> float:                                        │
│              return (prod_revenue_total - prod_cost_total)  │
│                     / prod_revenue_total                    │
│                                                             │
│ Use when: Combine multiple attributes into new metric      │
└─────────────────────────────────────────────────────────────┘

EXECUTION ORDER:
1. Compute all Case 3 attributes (base aggregations)
2. Compute all Case 4 attributes (compositions)
3. Apply Case 1 filters (standard row filters)
4. Apply Case 2 filters (filters using attributes)
```

**Most Common Error:** Using Case 2 (filter with attribute) but not declaring the attribute in model config.

---

## Step-by-Step Workflows

### Workflow 1: Implement New Feature

**When to use:** Business skill defined requirement, now need to implement

```
┌─────────────────────────────────────────────────────────────┐
│  WORKFLOW: IMPLEMENT NEW FEATURE                             │
└─────────────────────────────────────────────────────────────┘

EXAMPLE REQUEST:
"Implement dead stock detection feature"

ARCHITECT SKILL PROCESS:

STEP 1: UNDERSTAND REQUIREMENT
From business skill:
• Feature: FR-01 Dead Stock Detection
• Definition: Products not sold in 30+ days
• User: Operations Manager
• Impact: Prevent $3K/month waste

STEP 2: DESIGN SOLUTION
Architect decides:
• Type: Filter (row-level, returns bool)
• Input: days_since_last_sale (from data)
• Logic: days_since_last_sale > 30
• Package: features/filters.py

STEP 3: CHECK DEPENDENCIES
• Does "days_since_last_sale" exist in data?
  - Not in raw transactions
  - Need to compute: max(date_parsed) - current_date
• Solution: Create attribute first, then filter

STEP 4: IMPLEMENT ATTRIBUTE
File: src/features/attributes.py

```python
def prod_days_since_last_sale(date_parsed: pd.Series) -> int:
    """
    Calculate days since product's last sale.

    Args:
        date_parsed: Transaction dates (pd.Series of datetime)

    Returns:
        int: Days since most recent sale
    """
    from datetime import datetime

    most_recent_sale = date_parsed.max()
    today = datetime.now()
    days_since = (today - most_recent_sale).days

    return days_since
```

STEP 5: IMPLEMENT FILTER
File: src/features/filters.py

```python
def dead_stock_filter(prod_days_since_last_sale: int) -> bool:
    """
    Identify dead stock (products not sold in 30+ days).

    Args:
        prod_days_since_last_sale: Days since last sale (from attribute)

    Returns:
        bool: True if dead stock (30+ days), False otherwise
    """
    return prod_days_since_last_sale > 30
```

STEP 6: UPDATE MODEL CONFIG
File: models/config_product.py

```python
# Add attribute to model config
model_config = {
    'aggregation': 'product',
    'group_by': ['producto'],
    'attributes': [
        'prod_revenue_total',
        'prod_transactions_count',
        'prod_days_since_last_sale',  # ← New attribute
    ],
    'filters': [
        'dead_stock_filter',  # ← New filter (Case 2!)
    ]
}
```

STEP 7: WRITE UNIT TEST
File: test/unit/features/test_filters.py

```python
def test_dead_stock_filter():
    """Test dead stock detection filter."""
    # Test dead stock (35 days)
    assert dead_stock_filter(35) == True

    # Test active stock (10 days)
    assert dead_stock_filter(10) == False

    # Test boundary (exactly 30 days - not dead yet)
    assert dead_stock_filter(30) == False

    # Test boundary (31 days - dead stock)
    assert dead_stock_filter(31) == True
```

STEP 8: RUN TESTS
```bash
cd test/unit/features
pytest test_filters.py::test_dead_stock_filter -v
```

Expected output:
```
test_filters.py::test_dead_stock_filter PASSED ✓
```

STEP 9: VALIDATE INTEGRATION
Run full model:
```python
from src.execution.executor import ModelExecutor
from models.config_product import model_config

executor = ModelExecutor(context, model_config)
result = executor.execute()

# Verify dead stock filter worked
dead_stock_count = len(result)  # Should only include dead stock
print(f"Dead stock items: {dead_stock_count}")
```

TIME: 1-2 hours for complete implementation + testing
```

**Template:** See `assets/examples/implementing_new_feature.md`

---

### Workflow 2: Debug "Argument Not Found" Error

**When to use:** Getting error like "Argument 'prod_price_avg' not found in data_in"

```
┌─────────────────────────────────────────────────────────────┐
│  WORKFLOW: DEBUG "ARGUMENT NOT FOUND" ERROR                  │
└─────────────────────────────────────────────────────────────┘

EXAMPLE ERROR:
```
KeyError: "Argument 'prod_price_avg' not found in data_in columns"

Function: price_above_avg
Parameters: price_total, prod_price_avg
```

ARCHITECT SKILL DEBUGGING:

STEP 1: IDENTIFY ERROR TYPE
Architect recognizes pattern:
• Function has 2 parameters: price_total, prod_price_avg
• Error says prod_price_avg not in data_in
• This is Case 2 (filter using attribute)

STEP 2: CHECK IF IT'S AN ATTRIBUTE
Architect checks:
• Is prod_price_avg in raw CSV? NO (not a column)
• Is prod_price_avg an aggregation? YES (average price per product)
• Conclusion: prod_price_avg is an ATTRIBUTE, not data_in column

STEP 3: VERIFY ATTRIBUTE EXISTS
Architect checks: src/features/attributes.py

```python
def prod_price_avg(price_total: pd.Series) -> float:
    """Calculate average price for product."""
    return price_total.mean()
```

✓ Attribute function exists!

STEP 4: CHECK MODEL CONFIG
Architect checks: models/config_product.py

```python
model_config = {
    'aggregation': 'product',
    'group_by': ['producto'],
    'attributes': [
        'prod_revenue_total',
        'prod_transactions_count',
        # ❌ prod_price_avg NOT LISTED!
    ],
    'filters': [
        'price_above_avg',  # ← Uses prod_price_avg
    ]
}
```

**ROOT CAUSE FOUND:** prod_price_avg attribute NOT declared in model config!

STEP 5: FIX - ADD ATTRIBUTE TO CONFIG
```python
model_config = {
    'aggregation': 'product',
    'group_by': ['producto'],
    'attributes': [
        'prod_revenue_total',
        'prod_transactions_count',
        'prod_price_avg',  # ✓ Added!
    ],
    'filters': [
        'price_above_avg',  # Now can use prod_price_avg
    ]
}
```

STEP 6: RE-RUN
```python
executor = ModelExecutor(context, model_config)
result = executor.execute()
# ✓ No error! Filter now has access to prod_price_avg
```

STEP 7: UNDERSTAND WHY THIS HAPPENED
Architect explains the 4-case logic:

```
Case 2: Filter Using Attributes
───────────────────────────────

When filter function has attribute as parameter:
1. Attribute MUST be in model config 'attributes' list
2. GroupByProcessor computes attributes FIRST
3. Then passes attribute values to filter function
4. This enables filters to use aggregated data!

If attribute not in config → Error: "not found in data_in"
```

TIME: 10-15 minutes to debug and fix
```

**Reference:** See `references/troubleshooting.md` and `references/4_case_logic.md`

---

### Workflow 3: Add New Model (Aggregation Level)

**When to use:** Need new aggregation level like weekly, customer, etc.

```
┌─────────────────────────────────────────────────────────────┐
│  WORKFLOW: ADD NEW MODEL (AGGREGATION LEVEL)                 │
└─────────────────────────────────────────────────────────────┘

EXAMPLE REQUEST:
"Add weekly aggregation level to track revenue trends by week"

ARCHITECT SKILL PROCESS:

STEP 1: UNDERSTAND REQUIREMENT
• Aggregation: Week (year + week number)
• Group by: year_week column
• Metrics needed:
  - week_revenue_total
  - week_transactions_count
  - week_product_count
  - week_revenue_growth (vs previous week)

STEP 2: CHECK IF WEEK COLUMN EXISTS
Architect checks: src/preprocessing/enricher.py

```python
# SyntheticEnricher auto-creates:
- 'year_week' ✓ Already exists!
```

Great! Week column auto-generated during enrichment.

STEP 3: CREATE MODEL CONFIG
File: models/config_weekly.py

```python
"""
Weekly aggregation model configuration.
Analyzes revenue trends, transaction patterns by week.
"""

model_config = {
    # Core configuration
    'name': 'weekly',
    'aggregation': 'week',
    'group_by': ['year_week'],

    # Attributes (aggregated metrics)
    'attributes': [
        # Revenue metrics
        'week_revenue_total',
        'week_cost_total',
        'week_profit_total',

        # Activity metrics
        'week_transactions_count',
        'week_product_count',
        'week_customer_count',

        # Growth metrics
        'week_revenue_growth_pct',
    ],

    # Filters (optional - usually not needed for weekly)
    'filters': [],

    # Feature definitions
    'feature_definitions': {
        'week_revenue_total': {
            'source': 'price_total',
            'agg_func': 'sum',
            'description': 'Total revenue for week'
        },
        'week_transactions_count': {
            'source': 'trans_id',
            'agg_func': 'count',
            'description': 'Number of transactions'
        },
        'week_product_count': {
            'source': 'producto',
            'agg_func': 'nunique',
            'description': 'Unique products sold'
        },
    }
}
```

STEP 4: IMPLEMENT ATTRIBUTE FUNCTIONS
File: src/features/attributes.py

```python
def week_revenue_total(price_total: pd.Series) -> float:
    """Total revenue for week."""
    return price_total.sum()

def week_transactions_count(trans_id: pd.Series) -> int:
    """Count transactions in week."""
    return trans_id.count()

def week_product_count(producto: pd.Series) -> int:
    """Count unique products sold in week."""
    return producto.nunique()

def week_revenue_growth_pct(
    week_revenue_total: float,
    prev_week_revenue_total: float = None
) -> float:
    """
    Calculate week-over-week revenue growth percentage.

    Note: This requires previous week's revenue (Case 4 attribute composition)
    Implementation: Compute outside of model, join as external data
    """
    if prev_week_revenue_total is None or prev_week_revenue_total == 0:
        return 0.0

    growth = (week_revenue_total - prev_week_revenue_total) / prev_week_revenue_total
    return growth * 100
```

STEP 5: REGISTER FEATURES
File: src/features/store.py

```python
from src.features.attributes import (
    week_revenue_total,
    week_transactions_count,
    week_product_count,
    week_revenue_growth_pct,
)

feature_store = FeatureStore()

# Register weekly attributes
feature_store.register_attribute('week_revenue_total', week_revenue_total)
feature_store.register_attribute('week_transactions_count', week_transactions_count)
feature_store.register_attribute('week_product_count', week_product_count)
feature_store.register_attribute('week_revenue_growth_pct', week_revenue_growth_pct)
```

STEP 6: TEST THE MODEL
File: test/integration/test_weekly_model.py

```python
import pytest
from src.core.context import GabedaContext
from src.execution.executor import ModelExecutor
from models.config_weekly import model_config

def test_weekly_model():
    """Test weekly aggregation model."""
    # Setup
    context = GabedaContext(project_name='test_weekly')
    context.add_dataset('transactions', 'test_data/transactions.csv')

    # Execute
    executor = ModelExecutor(context, model_config)
    result = executor.execute()

    # Validate structure
    assert 'year_week' in result.columns
    assert 'week_revenue_total' in result.columns
    assert 'week_transactions_count' in result.columns

    # Validate data
    assert len(result) > 0  # Has weeks
    assert result['week_revenue_total'].sum() > 0  # Has revenue

    print(f"✓ Weekly model test passed! {len(result)} weeks analyzed")
```

STEP 7: RUN INTEGRATION TEST
```bash
cd test/integration
pytest test_weekly_model.py -v
```

STEP 8: CREATE EXAMPLE NOTEBOOK
File: notebooks/02_1_week.ipynb (already exists!)

```python
# See existing notebook for complete example
from src.execution.executor import ModelExecutor
from models.config_weekly import model_config

executor = ModelExecutor(context, model_config)
weekly_data = executor.execute()

# Visualize weekly trends
import matplotlib.pyplot as plt
plt.plot(weekly_data['year_week'], weekly_data['week_revenue_total'])
plt.title('Weekly Revenue Trend')
plt.xlabel('Week')
plt.ylabel('Revenue (CLP)')
plt.xticks(rotation=45)
plt.show()
```

STEP 9: DOCUMENT
Update: ai/specs/model/README.md

Add entry:
```
| weekly | year_week | Weekly revenue trends | week_revenue_total, week_transactions_count |
```

TIME: 2-3 hours for complete model implementation
```

**Template:** See `assets/examples/adding_aggregation_level.md`

---

## Real-World Examples

### Example 1: "Implement Reorder Recommendations"

**User Request:**
```
"Implement feature that recommends products to reorder based on
 predicted stockout date"
```

**Architect Skill Response:**

```
ANALYSIS:
This is a Case 3 attribute (aggregation with custom logic)

DESIGN:
1. Attribute: prod_days_until_stockout
   - Input: sales velocity (units/day), current stock level
   - Logic: stock_level / velocity = days until stockout
   - Output: int (days)

2. Filter: needs_reorder_soon
   - Input: prod_days_until_stockout (attribute - Case 2!)
   - Logic: days_until_stockout <= 7 (reorder if <1 week left)
   - Output: bool

IMPLEMENTATION:

```python
# src/features/attributes.py
def prod_sales_velocity(cantidad: pd.Series, date_parsed: pd.Series) -> float:
    """Calculate units sold per day."""
    days_in_period = (date_parsed.max() - date_parsed.min()).days
    if days_in_period == 0:
        return 0.0
    total_units = cantidad.sum()
    return total_units / days_in_period

def prod_days_until_stockout(
    prod_sales_velocity: float,
    prod_stock_level: int  # From external data
) -> int:
    """Predict days until stockout."""
    if prod_sales_velocity == 0:
        return 999  # No sales, never runs out
    return int(prod_stock_level / prod_sales_velocity)

# src/features/filters.py
def needs_reorder_soon(prod_days_until_stockout: int) -> bool:
    """Flag products needing reorder within 7 days."""
    return prod_days_until_stockout <= 7
```

MODEL CONFIG:
```python
model_config = {
    'aggregation': 'product',
    'group_by': ['producto'],
    'attributes': [
        'prod_sales_velocity',
        'prod_days_until_stockout',  # Depends on external stock_level
    ],
    'filters': [
        'needs_reorder_soon',  # Case 2: uses attribute
    ],
    'external_data': {
        'file': 'data/inventory_levels.csv',
        'join_on': 'producto',  # Join key (NOT prefixed)
        'columns': ['stock_level']  # Will become prod_stock_level
    }
}
```

EXTERNAL DATA FORMAT:
```csv
producto,stock_level
Widget A,50
Widget B,25
Widget C,100
```

RESULT:
• Products with <7 days until stockout flagged
• Operations manager gets reorder list daily
• Prevents stockouts proactively
```

**Time:** 2-3 hours including external data integration

---

### Example 2: "Why Is My Filter Not Working?"

**User Report:**
```
"I created a filter to flag high-value transactions, but it's not
 including any rows even though I know some exist."
```

**Filter Code:**
```python
def high_value_transaction(price_total: float, prod_price_avg: float) -> bool:
    """Flag transactions above product's average price."""
    return price_total > prod_price_avg * 1.5
```

**Architect Skill Debug:**

```
STEP 1: IDENTIFY CASE
This is Case 2 (filter using attribute prod_price_avg)

STEP 2: CHECK IF ATTRIBUTE DECLARED
Architect reviews model config:

model_config = {
    'attributes': [
        'prod_revenue_total',
        # ❌ prod_price_avg NOT HERE!
    ],
    'filters': [
        'high_value_transaction',
    ]
}

ROOT CAUSE: prod_price_avg attribute not in config!

STEP 3: FIX
Add attribute to config:

model_config = {
    'attributes': [
        'prod_revenue_total',
        'prod_price_avg',  # ✓ Added
    ],
    'filters': [
        'high_value_transaction',
    ]
}

STEP 4: VALIDATE
Re-run model:
• Before: 0 rows (filter couldn't access prod_price_avg)
• After: 47 rows flagged as high-value ✓

EXPLANATION:
Case 2 filters MUST have their attribute dependencies
declared in model config. Otherwise, GroupByProcessor
can't compute them before applying the filter.
```

**Time:** 5-10 minutes to debug and fix

---

## Common Mistakes to Avoid

### ❌ Mistake 1: Using Architect Skill for Requirements

**Wrong:**
```
"Architect skill, what features should we build?"
```

**Why wrong:** Architect implements, doesn't define requirements

**Right:**
```
1. Use "business" skill: "Define requirements for inventory optimization"
2. Get: FR-01 Dead Stock Detection, FR-02 Reorder Recommendations
3. Use "architect" skill: "Implement FR-01 Dead Stock Detection"
```

---

### ❌ Mistake 2: Forgetting to Declare Attributes in Config

**Wrong:**
```python
# Filter uses prod_price_avg attribute
def price_above_avg(price_total: float, prod_price_avg: float) -> bool:
    return price_total > prod_price_avg

# But config doesn't declare it
model_config = {
    'attributes': ['prod_revenue_total'],  # ❌ Missing prod_price_avg!
    'filters': ['price_above_avg'],
}
```

**Error:** "Argument 'prod_price_avg' not found"

**Right:**
```python
model_config = {
    'attributes': [
        'prod_revenue_total',
        'prod_price_avg',  # ✓ Declared!
    ],
    'filters': ['price_above_avg'],
}
```

---

### ❌ Mistake 3: Prefixing Join Keys in External Data

**Wrong:**
```python
# External data file
producto,stock_level  # ❌ Should be just 'producto', not 'prod_producto'

model_config = {
    'external_data': {
        'file': 'inventory.csv',
        'join_on': 'producto',  # Correct
        'columns': ['stock_level']  # Will become prod_stock_level (prefixed automatically)
    }
}
```

**Rule:** Join keys are NOT prefixed, regular columns ARE prefixed

**Reference:** `references/external_data_integration.md`

---

### ❌ Mistake 4: Not Running Tests

**Wrong:**
```
Implement feature → Deploy to production (no testing)
```

**Why wrong:** Breaks existing functionality, introduces bugs

**Right:**
```
1. Implement feature
2. Write unit test
3. Run: pytest test/unit/features/test_your_feature.py
4. Run full suite: pytest test/
5. Verify 85%+ coverage maintained
6. THEN deploy
```

---

## Quick Reference Cheat Sheet

### When to Use Architect Skill

| YOU WANT | USE ARCHITECT SKILL | EXAMPLE |
|----------|---------------------|---------|
| 💻 Implement feature | ✅ YES | "Implement dead stock detection" |
| 🐛 Debug error | ✅ YES | "Fix 'argument not found' error" |
| 📊 Add model | ✅ YES | "Add weekly aggregation level" |
| 🔗 External data | ✅ YES | "Integrate supplier cost data" |
| 🧪 Run tests | ✅ YES | "Run test suite and check coverage" |
| 📚 Architecture questions | ✅ YES | "How does 4-case logic work?" |
| 📋 Define requirements | ❌ NO | Use **business** skill |
| 📊 Create visualizations | ❌ NO | Use **insights** skill |
| 🎨 Design UI | ❌ NO | Use **ux-design** skill |

---

### Key Resources Inside Architect Skill

| RESOURCE | WHAT'S INSIDE | WHEN TO REFERENCE |
|----------|---------------|-------------------|
| **module_reference.md** | 34 modules in 6 packages | Understanding codebase structure |
| **4_case_logic.md** | Case 2: filters using attributes ⭐ | Implementing Case 2 filters |
| **data_flow_pipeline.md** | 7-stage pipeline (CSV → Excel) | Understanding data flow |
| **troubleshooting.md** | Common errors and fixes | Debugging errors |
| **testing_guidelines.md** | 197 tests, 85% coverage | Writing tests |
| **external_data_integration.md** | Column naming rules | Integrating external data |
| **core_principles.md** | 9 DO NOT BREAK rules | Maintaining architecture |
| **examples/** (4 files) | Implementation guides | Learning by example |

---

### Quick Command Examples

**Implementation:**
```
"Implement dead stock detection filter"
"Add customer retention feature (RFM segmentation)"
"Create weekly aggregation model"
```

**Debugging:**
```
"Help debug: 'argument prod_price_avg not found'"
"Why is my filter not working?"
"Fix dependency resolution error"
```

**External Data:**
```
"Integrate supplier cost data from costs.csv"
"Add inventory levels to product model"
"Configure customer demographic data"
```

**Testing:**
```
"Run test suite and show results"
"Write unit test for dead_stock_filter"
"Check code coverage percentage"
```

**Architecture Questions:**
```
"How does 4-case logic work?"
"What's the difference between filter and attribute?"
"How does dependency resolution work?"
```

---

## Visual Summary

```
┌──────────────────────────────────────────────────────────────────┐
│                   ARCHITECT SKILL AT A GLANCE                     │
└──────────────────────────────────────────────────────────────────┘

WHAT IT DOES                          WHAT IT DOESN'T DO
─────────────                         ──────────────────
✓ Implement features (code)           ✗ Define requirements (business)
✓ Debug 4-case logic errors           ✗ Create visualizations (insights)
✓ Add new models (aggregations)       ✗ Write marketing content (marketing)
✓ Integrate external data             ✗ Design UI (ux-design)
✓ Test and validate code

                      WHEN TO USE
                      ───────────
                 ┌──────────────────┐
                 │  Need technical  │
                 │  implementation? │
                 └────────┬─────────┘
                          │
           ┌──────────────┼──────────────┐
           │              │              │
       Implement?     Debug?         Test?
           │              │              │
           ↓              ↓              ↓
       ✅ USE         ✅ USE          ✅ USE
       ARCHITECT      ARCHITECT       ARCHITECT
       (code)         (troubleshoot)  (validate)

                      KEY CONCEPTS
                      ────────────
     📦 34 modules in 6 packages
     🔄 7-stage data flow pipeline
     ⭐ 4-case logic (Case 2 = KEY INNOVATION)
     🧪 197 tests, 85% coverage target
     📚 9 DO NOT BREAK principles

                      OUTPUTS
                      ───────
     💻 Working code            🐛 Bug fixes
     📊 New models              🔗 External data integration
     🧪 Unit tests              📚 Documentation updates
```

**Ready to start?** Invoke architect skill for implementation, debugging, or architecture questions!
