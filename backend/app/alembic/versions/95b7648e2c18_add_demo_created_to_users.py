"""add_demo_created_to_users

Revision ID: 95b7648e2c18
Revises: da382216077d
Create Date: 2025-11-20 18:12:06.023055

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = '95b7648e2c18'
down_revision = 'da382216077d'
branch_labels = None
depends_on = None


def upgrade():
    # Add demo_created column to users table (default FALSE)
    op.add_column('user', sa.Column('demo_created', sa.Boolean(), nullable=False, server_default='false'))


def downgrade():
    # Remove demo_created column from users table
    op.drop_column('user', 'demo_created')
