"""create_aggregate_tables

Story 4.6: Multi-Temporal Aggregation Pipeline (The Moat)
Creates 6 aggregate tables for pre-calculated metrics:
- aggregates_hourly: Last 7 days (168 hours)
- aggregates_daily: Last 90 days
- aggregates_weekly: Last 52 weeks
- aggregates_monthly: All time
- aggregates_quarterly: All time
- aggregates_yearly: All time

Each table has:
- RLS policy for tenant isolation
- Indexes for fast dashboard queries
- Foreign key constraints to companies and locations

AC#4: Data stored in 6 separate aggregate tables with indexes and partitioning

Revision ID: 364f2b25fd0d
Revises: 169412529db5
Create Date: 2025-12-02 09:55:45.938036
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '364f2b25fd0d'
down_revision = '169412529db5'
branch_labels = None
depends_on = None


# Table definitions for all 6 aggregate tables
AGGREGATE_TABLES = [
    "aggregates_hourly",
    "aggregates_daily",
    "aggregates_weekly",
    "aggregates_monthly",
    "aggregates_quarterly",
    "aggregates_yearly",
]


def create_aggregate_table(table_name: str) -> None:
    """Create a single aggregate table with all metrics and constraints."""
    op.create_table(
        table_name,
        # Primary key
        sa.Column('id', sa.BigInteger(), nullable=False, autoincrement=True),

        # Foreign keys
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),

        # Period timestamp (varies by granularity)
        sa.Column('period_start', sa.DateTime(timezone=True), nullable=False),

        # Metrics (AC#3)
        sa.Column('revenue_sum', sa.Numeric(precision=15, scale=2), nullable=False, server_default='0'),
        sa.Column('transaction_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('avg_transaction_value', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('quantity_sum', sa.Numeric(precision=15, scale=4), nullable=True),
        sa.Column('cost_sum', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('margin_sum', sa.Numeric(precision=15, scale=2), nullable=True),

        # Growth metrics (vs previous period) - calculated with SQL window functions
        sa.Column('revenue_growth_pct', sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column('transaction_growth_pct', sa.Numeric(precision=8, scale=4), nullable=True),

        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),

        # Primary key constraint
        sa.PrimaryKeyConstraint('id'),

        # Foreign key constraints (AC#4: FK to companies and locations)
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id'], ondelete='CASCADE'),

        # Unique constraint for UPSERT pattern (AC#10)
        sa.UniqueConstraint('company_id', 'location_id', 'period_start', name=f'uq_{table_name}_company_location_period'),
    )

    # Create indexes (AC#4: indexes on company_id, location_id, period_start DESC)
    op.create_index(
        f'idx_{table_name}_lookup',
        table_name,
        ['company_id', 'location_id', sa.text('period_start DESC')],
        unique=False
    )

    # Create index on company_id alone for fast filtering
    op.create_index(
        f'idx_{table_name}_company',
        table_name,
        ['company_id'],
        unique=False
    )


def enable_rls_for_table(table_name: str) -> None:
    """Enable RLS and create tenant isolation policy for a table (AC#6)."""
    # Enable RLS
    op.execute(f'ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY')

    # Create tenant isolation policy
    # Uses current_setting('app.current_tenant', TRUE) to get tenant from session context
    # TRUE parameter means return NULL instead of error if setting doesn't exist
    op.execute(f'''
        CREATE POLICY tenant_isolation_policy ON {table_name}
        USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER)
    ''')


def drop_rls_for_table(table_name: str) -> None:
    """Drop RLS policy and disable RLS for a table."""
    op.execute(f'DROP POLICY IF EXISTS tenant_isolation_policy ON {table_name}')
    op.execute(f'ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY')


def upgrade():
    """Create all 6 aggregate tables with RLS policies and indexes."""
    for table_name in AGGREGATE_TABLES:
        # Create the table with all columns, constraints, and indexes
        create_aggregate_table(table_name)

        # Enable RLS and create tenant isolation policy
        enable_rls_for_table(table_name)


def downgrade():
    """Drop all 6 aggregate tables."""
    for table_name in reversed(AGGREGATE_TABLES):
        # Drop RLS policy first
        drop_rls_for_table(table_name)

        # Drop indexes
        op.drop_index(f'idx_{table_name}_lookup', table_name=table_name)
        op.drop_index(f'idx_{table_name}_company', table_name=table_name)

        # Drop table
        op.drop_table(table_name)
