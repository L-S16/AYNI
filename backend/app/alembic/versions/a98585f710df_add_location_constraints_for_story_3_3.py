"""add_location_constraints_for_story_3_3

Story 3.3: Multi-Location Management (Progressive Enhancement)
- Add unique partial index to ensure only one primary location per company (AC#7)
- Add CHECK constraint to ensure address OR website is provided (AC#2)

Revision ID: a98585f710df
Revises: b22e76a87f03
Create Date: 2025-11-21 12:37:03.825948

"""

from alembic import op
from sqlalchemy import text


# revision identifiers, used by Alembic.
revision = "a98585f710df"
down_revision = "b22e76a87f03"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # AC#7: Add unique partial index to ensure only one primary location per company
    # This prevents race conditions when setting primary location
    conn.execute(
        text(
            """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_one_primary_location_per_company
        ON locations(company_id)
        WHERE is_primary = TRUE AND deleted_at IS NULL
        """
        )
    )

    # AC#2: Add CHECK constraint to ensure address OR website is provided
    # Note: This only applies to non-deleted locations
    conn.execute(
        text(
            """
        ALTER TABLE locations
        ADD CONSTRAINT chk_address_or_website
        CHECK (deleted_at IS NOT NULL OR address IS NOT NULL OR website IS NOT NULL)
        """
        )
    )


def downgrade():
    conn = op.get_bind()

    # Remove CHECK constraint
    conn.execute(
        text(
            """
        ALTER TABLE locations
        DROP CONSTRAINT IF EXISTS chk_address_or_website
        """
        )
    )

    # Remove unique partial index
    conn.execute(
        text(
            """
        DROP INDEX IF EXISTS idx_one_primary_location_per_company
        """
        )
    )
