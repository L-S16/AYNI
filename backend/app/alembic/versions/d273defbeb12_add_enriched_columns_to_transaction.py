"""add_enriched_columns_to_transaction

Revision ID: d273defbeb12
Revises: 5408fe535fc8
Create Date: 2025-12-03

This migration adds enriched columns to the transaction table for storing
gabeda_core calculated features. These columns enable fast filtering and
querying on derived time and margin features.

Columns added:
- Time features: hour, dt_weekday, dt_weekday_name, dt_quarter, dt_weekofyear
- Time period flags: is_morning, is_afternoon, is_evening, is_night, is_weekend,
                     is_month_start, is_month_end
- Margin features: margin_unit, margin_unit_pct, margin_total_pct
- Metadata: enriched_at
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd273defbeb12'
down_revision = '5408fe535fc8'
branch_labels = None
depends_on = None


def upgrade():
    """Add enriched columns to transaction table."""
    # Time features (extracted from transaction_dt)
    op.add_column('transaction', sa.Column('hour', sa.Integer(), nullable=True))
    op.add_column('transaction', sa.Column('dt_weekday', sa.Integer(), nullable=True))
    op.add_column('transaction', sa.Column('dt_weekday_name', sa.String(length=10), nullable=True))
    op.add_column('transaction', sa.Column('dt_quarter', sa.Integer(), nullable=True))
    op.add_column('transaction', sa.Column('dt_weekofyear', sa.Integer(), nullable=True))

    # Time period flags (boolean features for filtering)
    op.add_column('transaction', sa.Column('is_morning', sa.Boolean(), nullable=True))
    op.add_column('transaction', sa.Column('is_afternoon', sa.Boolean(), nullable=True))
    op.add_column('transaction', sa.Column('is_evening', sa.Boolean(), nullable=True))
    op.add_column('transaction', sa.Column('is_night', sa.Boolean(), nullable=True))
    op.add_column('transaction', sa.Column('is_weekend', sa.Boolean(), nullable=True))
    op.add_column('transaction', sa.Column('is_month_start', sa.Boolean(), nullable=True))
    op.add_column('transaction', sa.Column('is_month_end', sa.Boolean(), nullable=True))

    # Margin features (profitability calculations)
    op.add_column('transaction', sa.Column('margin_unit', sa.Float(), nullable=True))
    op.add_column('transaction', sa.Column('margin_unit_pct', sa.Float(), nullable=True))
    op.add_column('transaction', sa.Column('margin_total_pct', sa.Float(), nullable=True))

    # Enrichment metadata
    op.add_column('transaction', sa.Column('enriched_at', sa.DateTime(), nullable=True))

    # Add indexes for commonly filtered columns
    op.create_index('ix_transaction_hour', 'transaction', ['hour'])
    op.create_index('ix_transaction_dt_weekday', 'transaction', ['dt_weekday'])
    op.create_index('ix_transaction_is_weekend', 'transaction', ['is_weekend'])
    op.create_index('ix_transaction_enriched_at', 'transaction', ['enriched_at'])


def downgrade():
    """Remove enriched columns from transaction table."""
    # Drop indexes first
    op.drop_index('ix_transaction_enriched_at', table_name='transaction')
    op.drop_index('ix_transaction_is_weekend', table_name='transaction')
    op.drop_index('ix_transaction_dt_weekday', table_name='transaction')
    op.drop_index('ix_transaction_hour', table_name='transaction')

    # Drop columns
    op.drop_column('transaction', 'enriched_at')
    op.drop_column('transaction', 'margin_total_pct')
    op.drop_column('transaction', 'margin_unit_pct')
    op.drop_column('transaction', 'margin_unit')
    op.drop_column('transaction', 'is_month_end')
    op.drop_column('transaction', 'is_month_start')
    op.drop_column('transaction', 'is_weekend')
    op.drop_column('transaction', 'is_night')
    op.drop_column('transaction', 'is_evening')
    op.drop_column('transaction', 'is_afternoon')
    op.drop_column('transaction', 'is_morning')
    op.drop_column('transaction', 'dt_weekofyear')
    op.drop_column('transaction', 'dt_quarter')
    op.drop_column('transaction', 'dt_weekday_name')
    op.drop_column('transaction', 'dt_weekday')
    op.drop_column('transaction', 'hour')
