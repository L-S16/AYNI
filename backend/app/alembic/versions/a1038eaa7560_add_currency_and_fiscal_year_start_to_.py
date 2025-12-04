"""add_currency_and_fiscal_year_start_to_companies

Story 3.5: Company Settings & Configuration
Adds currency and fiscal_year_start fields to companies table.

Revision ID: a1038eaa7560
Revises: a1b2c3d4e5f6
Create Date: 2025-11-22 17:50:54.210512

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = 'a1038eaa7560'
down_revision = 'a1b2c3d4e5f6'
branch_labels = None
depends_on = None


def upgrade():
    # Add currency field with default CLP
    op.add_column(
        'companies',
        sa.Column('currency', sa.String(length=3), nullable=False, server_default='CLP')
    )

    # Add fiscal_year_start field with default 1 (January)
    op.add_column(
        'companies',
        sa.Column('fiscal_year_start', sa.Integer(), nullable=False, server_default='1')
    )

    # Add check constraints
    op.create_check_constraint(
        'companies_fiscal_year_start_check',
        'companies',
        'fiscal_year_start >= 1 AND fiscal_year_start <= 12'
    )


def downgrade():
    # Drop check constraint first
    op.drop_constraint('companies_fiscal_year_start_check', 'companies', type_='check')

    # Drop columns
    op.drop_column('companies', 'fiscal_year_start')
    op.drop_column('companies', 'currency')
