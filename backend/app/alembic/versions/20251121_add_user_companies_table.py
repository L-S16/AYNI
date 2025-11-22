"""add_user_companies_table

Story 3.4: Company Switcher for Multi-Company Users
Creates user_companies junction table for multi-company access control.

Revision ID: a1b2c3d4e5f6
Revises: 95b7648e2c18
Create Date: 2025-11-21
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1b2c3d4e5f6'
down_revision = 'a98585f710df'
branch_labels = None
depends_on = None


def upgrade():
    # Create user_companies junction table
    op.create_table(
        'user_companies',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('user_id', 'company_id', name='uq_user_company'),
    )

    # Create indexes for faster lookups
    op.create_index('ix_user_companies_user_id', 'user_companies', ['user_id'])
    op.create_index('ix_user_companies_company_id', 'user_companies', ['company_id'])

    # Backfill existing users: Add entry for users who have a tenant_id
    # This migrates existing data to the new junction table
    op.execute("""
        INSERT INTO user_companies (user_id, company_id, role, created_at)
        SELECT
            u.id as user_id,
            c.id as company_id,
            COALESCE(u.role, 'viewer') as role,
            NOW() as created_at
        FROM "user" u
        JOIN companies c ON c.tenant_id = u.tenant_id
        WHERE u.tenant_id IS NOT NULL
        ON CONFLICT (user_id, company_id) DO NOTHING;
    """)


def downgrade():
    # Drop indexes first
    op.drop_index('ix_user_companies_company_id', table_name='user_companies')
    op.drop_index('ix_user_companies_user_id', table_name='user_companies')

    # Drop the table
    op.drop_table('user_companies')
