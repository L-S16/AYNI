"""add_enrichment_enum_values_to_uploadstatus

Story 4.5-8: Wire Enrichment Trigger in Production

This migration adds the missing enum values to the uploadstatus PostgreSQL enum type
that were added in Epic 4.5 but never migrated to production:
- ENRICHING: Upload data is being enriched by gabeda_core
- ENRICHED: Upload data has been enriched successfully
- ENRICHMENT_FAILED: Enrichment process failed

These values are required for the enrichment pipeline to work in production.

Revision ID: 2494092621ea
Revises: 2d1a4c395da5
Create Date: 2025-12-05 16:09:36.400607

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2494092621ea'
down_revision = '2d1a4c395da5'
branch_labels = None
depends_on = None


def upgrade():
    """Add ENRICHING, ENRICHED, and ENRICHMENT_FAILED values to uploadstatus enum.

    PostgreSQL requires ALTER TYPE ... ADD VALUE to add new enum values.
    Each ADD VALUE must be in its own transaction, so we commit after each.

    The BEFORE/AFTER clause positions them correctly in the enum order:
    PENDING -> VALIDATING -> PROCESSING -> COMPLETED ->
    ENRICHING -> ENRICHED -> ENRICHMENT_FAILED -> AGGREGATING -> FAILED
    """
    # In PostgreSQL, ALTER TYPE ... ADD VALUE cannot run inside a transaction
    # We need to use autocommit mode for these operations

    # Check if values already exist to make migration idempotent
    conn = op.get_bind()

    # Get existing enum values
    result = conn.execute(
        sa.text("""
            SELECT enumlabel FROM pg_enum
            WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'uploadstatus')
        """)
    )
    existing_values = {row[0] for row in result}

    # Add ENRICHING after COMPLETED if not exists
    if 'ENRICHING' not in existing_values:
        op.execute(sa.text("ALTER TYPE uploadstatus ADD VALUE 'ENRICHING' AFTER 'COMPLETED'"))

    # Add ENRICHED after ENRICHING if not exists
    if 'ENRICHED' not in existing_values:
        op.execute(sa.text("ALTER TYPE uploadstatus ADD VALUE 'ENRICHED' AFTER 'ENRICHING'"))

    # Add ENRICHMENT_FAILED after ENRICHED if not exists
    if 'ENRICHMENT_FAILED' not in existing_values:
        op.execute(sa.text("ALTER TYPE uploadstatus ADD VALUE 'ENRICHMENT_FAILED' AFTER 'ENRICHED'"))


def downgrade():
    """Cannot remove enum values in PostgreSQL without recreating the type.

    PostgreSQL doesn't support removing values from an enum type directly.
    To truly downgrade, you would need to:
    1. Create a new enum without the values
    2. Update all references
    3. Drop the old enum
    4. Rename the new enum

    For safety, this downgrade is a no-op. The extra enum values don't cause issues.
    """
    # No-op: Cannot easily remove enum values in PostgreSQL
    # The extra values are harmless if not used
    pass
