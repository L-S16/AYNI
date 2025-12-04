"""add_deleted_at_to_companies

Revision ID: ffba42f35068
Revises: a1038eaa7560
Create Date: 2025-11-22 18:55:41.187813

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = 'ffba42f35068'
down_revision = 'a1038eaa7560'
branch_labels = None
depends_on = None


def upgrade():
    # Add deleted_at column to companies table for soft delete (Story 3.7: AC#4)
    op.add_column('companies', sa.Column('deleted_at', sa.TIMESTAMP(), nullable=True))

    # Add index on deleted_at for efficient filtering of deleted companies
    op.create_index('idx_companies_deleted_at', 'companies', ['deleted_at'], unique=False, postgresql_where=sa.text('deleted_at IS NOT NULL'))


def downgrade():
    # Remove index
    op.drop_index('idx_companies_deleted_at', table_name='companies', postgresql_where=sa.text('deleted_at IS NOT NULL'))

    # Remove deleted_at column
    op.drop_column('companies', 'deleted_at')
