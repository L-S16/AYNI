# Enum Migration Pitfall - PostgreSQL Enum Sync

**Date Discovered:** 2025-12-05
**Story:** 4.5-8 Wire Enrichment Trigger in Production
**Severity:** CRITICAL (Silent failure in production)

---

## The Problem

When you add new values to a Python `Enum` class (SQLAlchemy/SQLModel), the corresponding PostgreSQL `enum` type is NOT automatically updated. This causes silent failures when code tries to use the new enum values.

### Example (What Happened)

In Epic 4.5, we added new status values to `UploadStatus`:

```python
# backend/app/models.py
class UploadStatus(str, Enum):
    PENDING = "PENDING"
    VALIDATING = "VALIDATING"
    PROCESSING = "PROCESSING"
    AGGREGATING = "AGGREGATING"
    COMPLETED = "COMPLETED"
    ENRICHING = "ENRICHING"         # <-- NEW in Epic 4.5
    ENRICHED = "ENRICHED"           # <-- NEW in Epic 4.5
    ENRICHMENT_FAILED = "ENRICHMENT_FAILED"  # <-- NEW in Epic 4.5
    FAILED = "FAILED"
```

But no migration was created to add these values to the PostgreSQL `uploadstatus` enum type.

### The Error

In production logs:
```
sqlalchemy.exc.DataError: (psycopg.errors.InvalidTextRepresentation)
invalid input value for enum uploadstatus: "ENRICHING"
```

### Why It's Silent

- **Local development works** because SQLAlchemy can recreate the database from scratch with `create_all()`, which creates the enum with all values.
- **Production fails** because the existing database enum type doesn't have the new values.
- **The error only appears in Celery worker logs**, not in the API response - making it hard to detect during testing.

---

## The Solution

### 1. Always Create a Migration for Enum Changes

When adding new enum values, create an Alembic migration:

```bash
cd backend
uv run alembic revision -m "add_NEW_VALUE_to_ENUM_NAME"
```

### 2. Migration Template for Adding Enum Values

```python
"""add_enrichment_enum_values_to_uploadstatus

Revision ID: 2494092621ea
"""
from alembic import op
import sqlalchemy as sa

revision = '2494092621ea'
down_revision = 'previous_revision'
branch_labels = None
depends_on = None


def upgrade():
    """Add new enum values to PostgreSQL enum type.

    PostgreSQL requires ALTER TYPE ... ADD VALUE for new enum values.
    The AFTER clause positions the value in the correct order.
    """
    conn = op.get_bind()

    # Check existing enum values (make migration idempotent)
    result = conn.execute(
        sa.text("""
            SELECT enumlabel FROM pg_enum
            WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'uploadstatus')
        """)
    )
    existing_values = {row[0] for row in result}

    # Add each new value if it doesn't exist
    if 'ENRICHING' not in existing_values:
        op.execute(sa.text("ALTER TYPE uploadstatus ADD VALUE 'ENRICHING' AFTER 'COMPLETED'"))

    if 'ENRICHED' not in existing_values:
        op.execute(sa.text("ALTER TYPE uploadstatus ADD VALUE 'ENRICHED' AFTER 'ENRICHING'"))

    if 'ENRICHMENT_FAILED' not in existing_values:
        op.execute(sa.text("ALTER TYPE uploadstatus ADD VALUE 'ENRICHMENT_FAILED' AFTER 'ENRICHED'"))


def downgrade():
    """Cannot remove enum values in PostgreSQL without recreating the type.

    PostgreSQL doesn't support DROP VALUE for enums.
    The extra values are harmless if not used.
    """
    pass  # No-op: cannot easily remove enum values
```

### 3. Important Notes

- **`sa.text()` is required** for raw SQL in Alembic (SQLAlchemy 2.0+)
- **Idempotent pattern** - Check if value exists before adding (safe for re-runs)
- **AFTER clause** - Position new values correctly in the enum order
- **Downgrade is no-op** - PostgreSQL doesn't support removing enum values easily

---

## Prevention Checklist

Add this to your code review checklist:

### When Adding New Enum Values

- [ ] **Created Alembic migration?** Check for corresponding migration file
- [ ] **Migration uses `ALTER TYPE ... ADD VALUE`?** Not just Python enum change
- [ ] **Migration is idempotent?** Checks if value exists before adding
- [ ] **Tested migration locally?** Run `alembic upgrade head` before pushing
- [ ] **Verified in CI logs?** Check migration runs during deployment

### When Reviewing PRs with Enum Changes

1. Search for enum class changes in `models.py`
2. Check if there's a corresponding migration file
3. Verify migration uses correct PostgreSQL syntax
4. Confirm local testing was done

---

## Debugging Commands

### Check Current Enum Values in Production

```bash
# Via Python
source .venv/bin/activate
python -c "
import psycopg
conn = psycopg.connect('postgresql://user:pass@host:port/db')
cur = conn.cursor()
cur.execute('''
    SELECT enumlabel FROM pg_enum
    WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'uploadstatus')
    ORDER BY enumsortorder
''')
for row in cur.fetchall():
    print(f'  - {row[0]}')
"
```

### Check Celery Worker Logs for Enum Errors

```bash
# Railway
railway logs --service ayni-celery-worker --filter "enum"
railway logs --service ayni-celery-worker --filter "DataError"

# Local
celery -A app.workers.celery_app worker --loglevel=debug 2>&1 | grep -i "enum\|DataError"
```

### Verify Migration Applied

```bash
# Check current Alembic revision
cd backend
uv run alembic current

# View migration history
uv run alembic history
```

---

## Related Documentation

- [PostgreSQL Enum Types](https://www.postgresql.org/docs/current/datatype-enum.html)
- [Alembic Operations](https://alembic.sqlalchemy.org/en/latest/ops.html)
- [Story 4.5-8](../sprint-artifacts/stories/epic4.5/4.5-8-wire-enrichment-trigger-production.md)

---

## Incident Timeline

| Time (UTC) | Event |
|------------|-------|
| 2025-12-05 18:01 | CSV uploaded, processed to COMPLETED, enrichment task dispatched |
| 2025-12-05 18:01 | `enrich_data_task` fails with `DataError: invalid input value for enum uploadstatus: "ENRICHING"` |
| 2025-12-05 16:09 | Migration `2494092621ea` created after root cause analysis |
| 2025-12-05 19:13 | Migration deployed to production via commit `927679f` |
| 2025-12-05 19:14 | All Railway services (backend, celery, flower) restarted successfully |
| 2025-12-05 19:30 | Enum values verified in production DB: ENRICHING, ENRICHED, ENRICHMENT_FAILED present |

**Resolution:** Created idempotent migration to add missing enum values. Deployed directly to main branch. Verified via production DB query.

**Root Cause:** No migration was created when new enum values were added to Python `UploadStatus` in Epic 4.5 stories.
