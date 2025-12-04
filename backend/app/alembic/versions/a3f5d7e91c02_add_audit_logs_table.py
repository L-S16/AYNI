"""add_audit_logs_table

Revision ID: a3f5d7e91c02
Revises: e7fd77515d5e
Create Date: 2025-11-30 10:00:00.000000

Story 4.5.1: Data Deletion by Time Period
Creates audit_logs table for compliance tracking (AC#7)
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'a3f5d7e91c02'
down_revision = 'e7fd77515d5e'
branch_labels = None
depends_on = None


def upgrade():
    # Create audit_logs table for compliance tracking (Story 4.5.1 AC#7)
    # Stores audit trail for data deletion operations
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('action', sa.String(length=50), nullable=False),  # e.g., 'data_deletion'
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),  # SET NULL on user delete
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=True),  # SET NULL on location delete
        sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        # Foreign keys with appropriate ON DELETE behavior per AC#7
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes for efficient querying
    op.create_index('ix_audit_logs_company_id', 'audit_logs', ['company_id'], unique=False)
    op.create_index('ix_audit_logs_user_id', 'audit_logs', ['user_id'], unique=False)
    op.create_index('ix_audit_logs_action', 'audit_logs', ['action'], unique=False)
    op.create_index('ix_audit_logs_created_at', 'audit_logs', ['created_at'], unique=False)

    # Enable RLS for tenant isolation (Story 4.5.1 AC#7)
    # Audit logs are scoped to company_id for multi-tenant access control
    op.execute("""
        ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

        CREATE POLICY tenant_isolation_policy ON audit_logs
        FOR ALL
        TO PUBLIC
        USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
    """)


def downgrade():
    # Drop RLS policy first
    op.execute("""
        DROP POLICY IF EXISTS tenant_isolation_policy ON audit_logs;
        ALTER TABLE audit_logs DISABLE ROW LEVEL SECURITY;
    """)

    # Drop indexes
    op.drop_index('ix_audit_logs_created_at', table_name='audit_logs')
    op.drop_index('ix_audit_logs_action', table_name='audit_logs')
    op.drop_index('ix_audit_logs_user_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_company_id', table_name='audit_logs')

    # Drop table
    op.drop_table('audit_logs')
