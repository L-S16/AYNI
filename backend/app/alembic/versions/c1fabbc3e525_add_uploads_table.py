"""add_uploads_table

Revision ID: c1fabbc3e525
Revises: 839dd4161452
Create Date: 2025-11-26 15:09:33.556249

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from sqlalchemy.dialects.postgresql import JSON


# revision identifiers, used by Alembic.
revision = 'c1fabbc3e525'
down_revision = '839dd4161452'
branch_labels = None
depends_on = None


def upgrade():
    # Create uploads table for tracking CSV uploads (Story 4.5: AC#1, #4, #5)
    op.create_table(
        'uploads',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('mapping_template_id', sa.Integer(), nullable=True),

        # File info
        sa.Column('file_name', sqlmodel.sql.sqltypes.AutoString(length=500), nullable=False),
        sa.Column('file_size_bytes', sa.Integer(), nullable=False),
        sa.Column('file_path', sqlmodel.sql.sqltypes.AutoString(length=1000), nullable=True),

        # Processing info
        sa.Column('mode', sa.Enum('REPLACE', 'APPEND', name='uploadmode'), nullable=False),
        sa.Column('status', sa.Enum('PENDING', 'VALIDATING', 'PROCESSING', 'AGGREGATING', 'COMPLETED', 'FAILED', name='uploadstatus'), nullable=False),
        sa.Column('task_id', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=True),
        sa.Column('mapping_config', JSON, nullable=True),  # JSON column mapping (Story 4.2)
        sa.Column('format_config', JSON, nullable=True),   # JSON format settings (Story 4.3)

        # Results
        sa.Column('rows_total', sa.Integer(), nullable=True),
        sa.Column('rows_processed', sa.Integer(), nullable=True),
        sa.Column('rows_rejected', sa.Integer(), nullable=True),
        sa.Column('rejection_rate', sa.Numeric(), nullable=True),
        sa.Column('processing_time_ms', sa.Integer(), nullable=True),
        sa.Column('error_log', sqlmodel.sql.sqltypes.AutoString(), nullable=True),

        # Quality metrics
        sa.Column('completeness_score', sa.Numeric(), nullable=True),
        sa.Column('anomaly_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('quality_score', sa.Enum('EXCELLENT', 'GOOD', 'FAIR', 'POOR', name='qualityscore'), nullable=True),

        # Timestamps
        sa.Column('uploaded_at', sa.DateTime(), nullable=True),
        sa.Column('validated_at', sa.DateTime(), nullable=True),
        sa.Column('processed_at', sa.DateTime(), nullable=True),
        sa.Column('aggregated_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),

        # Primary and foreign keys
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['mapping_template_id'], ['mapping_templates.id'], ondelete='SET NULL'),
    )

    # Create indexes for query performance
    op.create_index(op.f('ix_uploads_company_id'), 'uploads', ['company_id'], unique=False)
    op.create_index(op.f('ix_uploads_location_id'), 'uploads', ['location_id'], unique=False)
    op.create_index(op.f('ix_uploads_user_id'), 'uploads', ['user_id'], unique=False)
    op.create_index(op.f('ix_uploads_status'), 'uploads', ['status'], unique=False)
    op.create_index('ix_uploads_company_status', 'uploads', ['company_id', 'status'], unique=False)

    # Add RLS policy for tenant isolation
    op.execute("""
        ALTER TABLE uploads ENABLE ROW LEVEL SECURITY;

        CREATE POLICY tenant_isolation_policy ON uploads
        FOR ALL
        TO PUBLIC
        USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
    """)


def downgrade():
    # Drop RLS policy
    op.execute("""
        DROP POLICY IF EXISTS tenant_isolation_policy ON uploads;
        ALTER TABLE uploads DISABLE ROW LEVEL SECURITY;
    """)

    # Drop indexes
    op.drop_index('ix_uploads_company_status', table_name='uploads')
    op.drop_index(op.f('ix_uploads_status'), table_name='uploads')
    op.drop_index(op.f('ix_uploads_user_id'), table_name='uploads')
    op.drop_index(op.f('ix_uploads_location_id'), table_name='uploads')
    op.drop_index(op.f('ix_uploads_company_id'), table_name='uploads')

    # Drop table
    op.drop_table('uploads')

    # Drop enums
    op.execute('DROP TYPE IF EXISTS uploadmode')
    op.execute('DROP TYPE IF EXISTS uploadstatus')
    op.execute('DROP TYPE IF EXISTS qualityscore')
