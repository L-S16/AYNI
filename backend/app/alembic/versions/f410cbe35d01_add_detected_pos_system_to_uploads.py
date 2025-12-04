"""add_detected_pos_system_to_uploads

Revision ID: f410cbe35d01
Revises: d273defbeb12
Create Date: 2025-12-03

Story 4-10: Chilean POS Detection Badge
Adds detected_pos_system column to uploads table to persist the POS system
detected during CSV processing. This enables displaying POS badges in
Upload History and filtering by POS system.

Values: defontana, buk, nubox, siigo, generic_chilean, or null
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f410cbe35d01'
down_revision = 'd273defbeb12'
branch_labels = None
depends_on = None


def upgrade():
    """Add detected_pos_system column to uploads table."""
    op.add_column(
        'uploads',
        sa.Column('detected_pos_system', sa.String(length=100), nullable=True)
    )
    # Add index for filtering by POS system
    op.create_index(
        'ix_uploads_detected_pos_system',
        'uploads',
        ['detected_pos_system']
    )


def downgrade():
    """Remove detected_pos_system column from uploads table."""
    op.drop_index('ix_uploads_detected_pos_system', table_name='uploads')
    op.drop_column('uploads', 'detected_pos_system')
