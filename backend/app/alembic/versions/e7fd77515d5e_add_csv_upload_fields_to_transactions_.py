"""add_csv_upload_fields_to_transactions_table

Revision ID: e7fd77515d5e
Revises: c1fabbc3e525
Create Date: 2025-11-26 15:09:59.249185

Story 4.5: Background CSV Processing with Celery & Transactions Table Import
Updates transactions table with full schema for CSV upload processing (AC#8)
"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = 'e7fd77515d5e'
down_revision = 'c1fabbc3e525'
branch_labels = None
depends_on = None


def upgrade():
    # Step 1: Add upload_id foreign key
    op.add_column('transaction', sa.Column('upload_id', sa.Integer(), nullable=True))
    op.create_index(op.f('ix_transaction_upload_id'), 'transaction', ['upload_id'], unique=False)
    op.create_foreign_key('fk_transaction_upload_id', 'transaction', 'uploads', ['upload_id'], ['id'])

    # Step 2: Rename transaction_datetime to transaction_dt (for consistency with model)
    op.alter_column('transaction', 'transaction_datetime', new_column_name='transaction_dt')

    # Step 3: Add optional CSV fields
    op.add_column('transaction', sa.Column('trans_type', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=True))
    op.add_column('transaction', sa.Column('description', sqlmodel.sql.sqltypes.AutoString(), nullable=True))
    op.add_column('transaction', sa.Column('unit_type', sqlmodel.sql.sqltypes.AutoString(length=50), nullable=True))
    op.add_column('transaction', sa.Column('stock_level', sa.Integer(), nullable=True))

    # Step 4: Add inferable/calculated fields
    op.add_column('transaction', sa.Column('cost_unit', sa.Numeric(), nullable=True))
    op.add_column('transaction', sa.Column('price_unit', sa.Numeric(), nullable=True))
    op.add_column('transaction', sa.Column('discount_total', sa.Numeric(), nullable=False, server_default='0'))
    op.add_column('transaction', sa.Column('commission_total', sa.Numeric(), nullable=False, server_default='0'))

    # Step 5: Convert existing Float columns to Numeric for financial accuracy
    # (quantity, price_total, cost_total, margin)
    op.alter_column('transaction', 'quantity', type_=sa.Numeric(), existing_type=sa.Float())
    op.alter_column('transaction', 'price_total', type_=sa.Numeric(), existing_type=sa.Float())
    op.alter_column('transaction', 'cost_total', type_=sa.Numeric(), existing_type=sa.Float(), existing_nullable=True)
    op.alter_column('transaction', 'margin', type_=sa.Numeric(), existing_type=sa.Float(), existing_nullable=True)

    # Step 6: Increase string field lengths for CSV flexibility
    op.alter_column('transaction', 'transaction_id', type_=sqlmodel.sql.sqltypes.AutoString(length=255), existing_type=sa.String(length=100))
    op.alter_column('transaction', 'product_id', type_=sqlmodel.sql.sqltypes.AutoString(length=255), existing_type=sa.String(length=100))
    op.alter_column('transaction', 'customer_id', type_=sqlmodel.sql.sqltypes.AutoString(length=255), existing_type=sa.String(length=100), existing_nullable=True)
    op.alter_column('transaction', 'category', type_=sqlmodel.sql.sqltypes.AutoString(length=255), existing_type=sa.String(length=100), existing_nullable=True)

    # Step 7: Add composite unique constraint for UPSERT deduplication (AC#6, AC#7)
    # Prevents duplicate transactions based on (company_id, transaction_id, transaction_dt)
    op.create_unique_constraint(
        'uq_transaction_company_tid_dt',
        'transaction',
        ['company_id', 'transaction_id', 'transaction_dt']
    )

    # Step 8: Add RLS policy for tenant isolation
    op.execute("""
        ALTER TABLE transaction ENABLE ROW LEVEL SECURITY;

        CREATE POLICY tenant_isolation_policy ON transaction
        FOR ALL
        TO PUBLIC
        USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
    """)


def downgrade():
    # Drop RLS policy
    op.execute("""
        DROP POLICY IF EXISTS tenant_isolation_policy ON transaction;
        ALTER TABLE transaction DISABLE ROW LEVEL SECURITY;
    """)

    # Drop unique constraint
    op.drop_constraint('uq_transaction_company_tid_dt', 'transaction', type_='unique')

    # Revert string field lengths
    op.alter_column('transaction', 'category', type_=sa.String(length=100), existing_type=sqlmodel.sql.sqltypes.AutoString(length=255), existing_nullable=True)
    op.alter_column('transaction', 'customer_id', type_=sa.String(length=100), existing_type=sqlmodel.sql.sqltypes.AutoString(length=255), existing_nullable=True)
    op.alter_column('transaction', 'product_id', type_=sa.String(length=100), existing_type=sqlmodel.sql.sqltypes.AutoString(length=255))
    op.alter_column('transaction', 'transaction_id', type_=sa.String(length=100), existing_type=sqlmodel.sql.sqltypes.AutoString(length=255))

    # Revert Numeric columns back to Float
    op.alter_column('transaction', 'margin', type_=sa.Float(), existing_type=sa.Numeric(), existing_nullable=True)
    op.alter_column('transaction', 'cost_total', type_=sa.Float(), existing_type=sa.Numeric(), existing_nullable=True)
    op.alter_column('transaction', 'price_total', type_=sa.Float(), existing_type=sa.Numeric())
    op.alter_column('transaction', 'quantity', type_=sa.Float(), existing_type=sa.Numeric())

    # Drop inferable/calculated fields
    op.drop_column('transaction', 'commission_total')
    op.drop_column('transaction', 'discount_total')
    op.drop_column('transaction', 'price_unit')
    op.drop_column('transaction', 'cost_unit')

    # Drop optional CSV fields
    op.drop_column('transaction', 'stock_level')
    op.drop_column('transaction', 'unit_type')
    op.drop_column('transaction', 'description')
    op.drop_column('transaction', 'trans_type')

    # Rename transaction_dt back to transaction_datetime
    op.alter_column('transaction', 'transaction_dt', new_column_name='transaction_datetime')

    # Drop upload_id foreign key and column
    op.drop_constraint('fk_transaction_upload_id', 'transaction', type_='foreignkey')
    op.drop_index(op.f('ix_transaction_upload_id'), table_name='transaction')
    op.drop_column('transaction', 'upload_id')
