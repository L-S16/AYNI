"""add_unique_constraints_to_aggregate_tables

Revision ID: 5408fe535fc8
Revises: 364f2b25fd0d
Create Date: 2025-12-03 16:07:14.676928

NOTE: This migration is now a NO-OP because the unique constraints were
already added in the previous migration (364f2b25fd0d) that creates the
aggregate tables. The constraints are created as part of the table definition.

This migration exists for historical reasons and to maintain alembic version
chain integrity. It does nothing on upgrade/downgrade.
"""

# revision identifiers, used by Alembic.
revision = '5408fe535fc8'
down_revision = '364f2b25fd0d'
branch_labels = None
depends_on = None


def upgrade():
    """No-op: constraints already exist from previous migration."""
    # The unique constraints were already created in migration 364f2b25fd0d
    # as part of the CREATE TABLE statement (see UniqueConstraint in that file)
    pass


def downgrade():
    """No-op: constraints will be dropped when tables are dropped."""
    # The unique constraints are part of the table definition and will be
    # dropped automatically when the tables are dropped in 364f2b25fd0d downgrade
    pass
