"""add_file_deleted_at_to_uploads

Revision ID: 2d1a4c395da5
Revises: f410cbe35d01
Create Date: 2025-12-04 12:43:12.855026

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = '2d1a4c395da5'
down_revision = 'f410cbe35d01'
branch_labels = None
depends_on = None


def upgrade():
    # Add file_deleted_at column to uploads table (Story 4.7 - CSV File Retention)
    # This tracks when a CSV file was deleted for retention policy compliance
    # Using IF NOT EXISTS to make migration idempotent
    conn = op.get_bind()
    result = conn.execute(
        sa.text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'uploads' AND column_name = 'file_deleted_at'"
        )
    )
    if result.fetchone() is None:
        op.add_column(
            "uploads",
            sa.Column("file_deleted_at", sa.DateTime(), nullable=True),
        )


def downgrade():
    op.drop_column("uploads", "file_deleted_at")
