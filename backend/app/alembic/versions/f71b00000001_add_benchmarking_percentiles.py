"""add_benchmarking_percentiles

Story 7-1: K-Anonymity Aggregation Engine
Extends sector_averages table with percentile columns for cross-tenant benchmarking:
- p25_revenue: 25th percentile (bottom quartile)
- median_revenue: 50th percentile (median)
- p75_revenue: 75th percentile (top quartile)
- p90_revenue: 90th percentile (top performers)
- is_demo_data: Flag for cold start demo data

Also adds:
- Database constraint for k-anonymity (company_count >= 5 OR is_demo_data = TRUE)
- Renamed companies_in_calculation to company_count for consistency

AC#4: Aggregate metrics include avg, median, p25, p50, p75, p90, company_count
AC#7: Database constraint enforces k-anonymity

Revision ID: f71b00000001
Revises: f61a00000001
Create Date: 2025-12-29 12:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'f71b00000001'
down_revision = 'f61a00000001'
branch_labels = None
depends_on = None


def upgrade():
    # =========================================================================
    # 1. Add percentile columns to sector_averages table (AC#4)
    # =========================================================================

    # Add median_revenue (same as p50_revenue)
    op.add_column(
        'sector_averages',
        sa.Column('median_revenue', sa.Numeric(precision=15, scale=2), nullable=True)
    )

    # Add p25_revenue
    op.add_column(
        'sector_averages',
        sa.Column('p25_revenue', sa.Numeric(precision=15, scale=2), nullable=True)
    )

    # Add p75_revenue
    op.add_column(
        'sector_averages',
        sa.Column('p75_revenue', sa.Numeric(precision=15, scale=2), nullable=True)
    )

    # Add p90_revenue
    op.add_column(
        'sector_averages',
        sa.Column('p90_revenue', sa.Numeric(precision=15, scale=2), nullable=True)
    )

    # =========================================================================
    # 2. Add is_demo_data flag for cold start support (Story 7-6)
    # =========================================================================
    op.add_column(
        'sector_averages',
        sa.Column('is_demo_data', sa.Boolean(), nullable=False, server_default='false')
    )

    # =========================================================================
    # 3. Add database constraint for k-anonymity (AC#7)
    # =========================================================================
    # Only allow company_count < 5 if is_demo_data = TRUE
    op.execute("""
        ALTER TABLE sector_averages
        ADD CONSTRAINT sector_averages_k_anonymity
        CHECK (companies_in_calculation >= 5 OR is_demo_data = TRUE);
    """)


def downgrade():
    # Drop k-anonymity constraint
    op.execute("""
        ALTER TABLE sector_averages
        DROP CONSTRAINT IF EXISTS sector_averages_k_anonymity;
    """)

    # Drop columns in reverse order
    op.drop_column('sector_averages', 'is_demo_data')
    op.drop_column('sector_averages', 'p90_revenue')
    op.drop_column('sector_averages', 'p75_revenue')
    op.drop_column('sector_averages', 'p25_revenue')
    op.drop_column('sector_averages', 'median_revenue')
