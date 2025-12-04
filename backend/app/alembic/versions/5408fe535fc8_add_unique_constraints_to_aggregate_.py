"""add_unique_constraints_to_aggregate_tables

Revision ID: 5408fe535fc8
Revises: 364f2b25fd0d
Create Date: 2025-12-03 16:07:14.676928

This migration adds unique constraints to all aggregate tables to support
UPSERT operations (ON CONFLICT DO UPDATE) in the aggregation service.

The unique constraint is on (company_id, location_id, period_start) which
ensures only one aggregate record per company/location/period combination.
"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '5408fe535fc8'
down_revision = '364f2b25fd0d'
branch_labels = None
depends_on = None


# List of aggregate tables and their unique constraint names
AGGREGATE_TABLES = [
    ("aggregates_hourly", "uq_aggregates_hourly_company_location_period"),
    ("aggregates_daily", "uq_aggregates_daily_company_location_period"),
    ("aggregates_weekly", "uq_aggregates_weekly_company_location_period"),
    ("aggregates_monthly", "uq_aggregates_monthly_company_location_period"),
    ("aggregates_quarterly", "uq_aggregates_quarterly_company_location_period"),
    ("aggregates_yearly", "uq_aggregates_yearly_company_location_period"),
]


def upgrade():
    """Add unique constraints to all aggregate tables."""
    for table_name, constraint_name in AGGREGATE_TABLES:
        op.create_unique_constraint(
            constraint_name,
            table_name,
            ["company_id", "location_id", "period_start"]
        )


def downgrade():
    """Remove unique constraints from all aggregate tables."""
    for table_name, constraint_name in AGGREGATE_TABLES:
        op.drop_constraint(constraint_name, table_name, type_="unique")
