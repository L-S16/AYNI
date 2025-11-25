"""add_mapping_templates_table

Revision ID: 8fe4c2d707f2
Revises: ffba42f35068
Create Date: 2025-11-25 17:36:47.817402

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import text
from sqlalchemy.dialects import postgresql
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = '8fe4c2d707f2'
down_revision = 'ffba42f35068'
branch_labels = None
depends_on = None


def upgrade():
    """
    Create mapping_templates table for storing CSV column mapping configurations.

    Story 4.2: Column Mapping Interface with Chilean POS Intelligence (AC#16)
    """
    # Create mapping_templates table
    op.create_table(
        'mapping_templates',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=True),
        sa.Column('name', sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column('mapping_config', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('format_config', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('detected_pos_system', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=True),
        sa.Column('is_default', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('last_used_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes
    op.create_index('idx_mapping_templates_company_id', 'mapping_templates', ['company_id'])
    op.create_index('idx_mapping_templates_location_id', 'mapping_templates', ['location_id'])
    op.create_index('idx_mapping_templates_is_default', 'mapping_templates', ['is_default'],
                    postgresql_where=sa.text('is_default = true'))

    # Create unique constraint on (company_id, name)
    op.create_unique_constraint(
        'uq_mapping_templates_company_name',
        'mapping_templates',
        ['company_id', 'name']
    )

    # Enable Row-Level Security
    conn = op.get_bind()
    conn.execute(text('ALTER TABLE mapping_templates ENABLE ROW LEVEL SECURITY'))

    # Create RLS policy for tenant isolation
    conn.execute(text("""
        CREATE POLICY tenant_isolation_policy ON mapping_templates
        USING (company_id IN (
            SELECT id FROM companies
            WHERE tenant_id = NULLIF(current_setting('app.current_tenant', TRUE), '')::INTEGER
        ))
    """))


def downgrade():
    """Remove mapping_templates table and associated objects"""
    # Drop RLS policy first
    conn = op.get_bind()
    conn.execute(text('DROP POLICY IF EXISTS tenant_isolation_policy ON mapping_templates'))

    # Drop indexes
    op.drop_index('idx_mapping_templates_is_default', table_name='mapping_templates',
                  postgresql_where=sa.text('is_default = true'))
    op.drop_index('idx_mapping_templates_location_id', table_name='mapping_templates')
    op.drop_index('idx_mapping_templates_company_id', table_name='mapping_templates')

    # Drop unique constraint
    op.drop_constraint('uq_mapping_templates_company_name', 'mapping_templates', type_='unique')

    # Drop table
    op.drop_table('mapping_templates')
