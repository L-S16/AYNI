"""add_transactions_table_for_demo_data

Revision ID: b22e76a87f03
Revises: 95b7648e2c18
Create Date: 2025-11-20 18:18:39.566201

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = 'b22e76a87f03'
down_revision = '95b7648e2c18'
branch_labels = None
depends_on = None


def upgrade():
    # Create transactions table for demo data (Story 3.2)
    op.create_table(
        'transaction',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('transaction_datetime', sa.DateTime(), nullable=False),
        sa.Column('transaction_id', sa.String(length=100), nullable=False),
        sa.Column('product_id', sa.String(length=100), nullable=False),
        sa.Column('quantity', sa.Float(), nullable=False),
        sa.Column('price_total', sa.Float(), nullable=False),
        sa.Column('cost_total', sa.Float(), nullable=True),
        sa.Column('margin', sa.Float(), nullable=True),
        sa.Column('customer_id', sa.String(length=100), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes for performance
    op.create_index('ix_transaction_company_id', 'transaction', ['company_id'])
    op.create_index('ix_transaction_location_id', 'transaction', ['location_id'])
    op.create_index('ix_transaction_transaction_datetime', 'transaction', ['transaction_datetime'])
    op.create_index('ix_transaction_transaction_id', 'transaction', ['transaction_id'])


def downgrade():
    # Drop indexes
    op.drop_index('ix_transaction_transaction_id', table_name='transaction')
    op.drop_index('ix_transaction_transaction_datetime', table_name='transaction')
    op.drop_index('ix_transaction_location_id', table_name='transaction')
    op.drop_index('ix_transaction_company_id', table_name='transaction')

    # Drop table
    op.drop_table('transaction')
