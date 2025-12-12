"""add_performance_index_tables

Story 6-1: Performance Index Calculation Engine
Creates tables for sector-based performance scoring:
- sectors: Industry sectors with Chilean defaults
- sector_averages: Monthly sector revenue averages (k-anonymized)
- performance_scores: Company monthly performance scores
- Adds sector_id FK to companies table

AC#1: Sector averages computed nightly from opt-in companies
AC#2: k-anonymity (k≥5) enforced at aggregation time, not schema
AC#3: Score formula = (company_avg / sector_avg) * 100
AC#4: Each record stores sector_avg, company_avg, score, companies_in_sector

Revision ID: f61a00000001
Revises: 2494092621ea
Create Date: 2025-12-11 12:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'f61a00000001'
down_revision = '2494092621ea'
branch_labels = None
depends_on = None

# Chilean sector seed data (Tech Spec Section 5.1)
CHILEAN_SECTORS = [
    {"code": "retail", "name_es": "Retail / Comercio", "name_en": "Retail"},
    {"code": "food_service", "name_es": "Gastronomía", "name_en": "Food Service"},
    {"code": "professional_services", "name_es": "Servicios Profesionales", "name_en": "Professional Services"},
    {"code": "health_wellness", "name_es": "Salud y Bienestar", "name_en": "Health & Wellness"},
    {"code": "education", "name_es": "Educación", "name_en": "Education"},
    {"code": "manufacturing", "name_es": "Manufactura", "name_en": "Manufacturing"},
    {"code": "construction", "name_es": "Construcción", "name_en": "Construction"},
    {"code": "agriculture", "name_es": "Agricultura", "name_en": "Agriculture"},
    {"code": "other", "name_es": "Otro", "name_en": "Other"},
]


def upgrade():
    # =========================================================================
    # 1. Create sectors table (reference data)
    # =========================================================================
    op.create_table(
        'sectors',
        sa.Column('id', sa.Integer(), nullable=False, autoincrement=True),
        sa.Column('code', sa.String(50), nullable=False, unique=True),
        sa.Column('name_es', sa.String(100), nullable=False),  # Spanish name
        sa.Column('name_en', sa.String(100), nullable=False),  # English name
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    # Index on code for fast lookup
    op.create_index('ix_sectors_code', 'sectors', ['code'], unique=True)

    # Seed Chilean sectors
    sectors_table = sa.table(
        'sectors',
        sa.column('code', sa.String),
        sa.column('name_es', sa.String),
        sa.column('name_en', sa.String),
    )
    op.bulk_insert(sectors_table, CHILEAN_SECTORS)

    # =========================================================================
    # 2. Add sector_id FK to companies table
    # =========================================================================
    op.add_column(
        'companies',
        sa.Column('sector_id', sa.Integer(), nullable=True)
    )
    op.create_foreign_key(
        'fk_companies_sector_id',
        'companies',
        'sectors',
        ['sector_id'],
        ['id'],
        ondelete='SET NULL'
    )
    op.create_index('ix_companies_sector_id', 'companies', ['sector_id'])

    # =========================================================================
    # 3. Create sector_averages table (AC#1, AC#2)
    # =========================================================================
    # Stores monthly sector averages calculated nightly
    # Only includes sectors with k≥5 opt-in companies (k-anonymity)
    op.create_table(
        'sector_averages',
        sa.Column('id', sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column('sector_id', sa.Integer(), nullable=False),
        sa.Column('period_month', sa.Date(), nullable=False),  # First day of month
        sa.Column('avg_monthly_revenue', sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column('companies_in_calculation', sa.Integer(), nullable=False),  # For k-anonymity tracking
        sa.Column('total_revenue_sum', sa.Numeric(precision=20, scale=2), nullable=False),  # For incremental updates
        sa.Column('calculated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['sector_id'], ['sectors.id'], ondelete='CASCADE'),
        # Unique constraint for upsert pattern
        sa.UniqueConstraint('sector_id', 'period_month', name='uq_sector_averages_sector_period'),
    )

    # Indexes for fast dashboard queries
    op.create_index(
        'idx_sector_averages_lookup',
        'sector_averages',
        ['sector_id', sa.text('period_month DESC')],
    )

    # =========================================================================
    # 4. Create performance_scores table (AC#3, AC#4)
    # =========================================================================
    # Stores monthly performance scores per company
    op.create_table(
        'performance_scores',
        sa.Column('id', sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('sector_id', sa.Integer(), nullable=False),
        sa.Column('period_month', sa.Date(), nullable=False),  # First day of month
        # Score components (AC#4: store all components)
        sa.Column('company_avg_revenue', sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column('sector_avg_revenue', sa.Numeric(precision=15, scale=2), nullable=False),
        sa.Column('score', sa.Numeric(precision=8, scale=2), nullable=False),  # (company/sector)*100
        sa.Column('companies_in_sector', sa.Integer(), nullable=False),  # For display
        # Tier assignment (calculated from score)
        sa.Column('tier', sa.String(20), nullable=False),  # 'top_10', 'top_25', 'top_50', 'rest'
        # Timestamps
        sa.Column('calculated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['sector_id'], ['sectors.id'], ondelete='CASCADE'),
        # Unique constraint for upsert pattern
        sa.UniqueConstraint('company_id', 'period_month', name='uq_performance_scores_company_period'),
    )

    # Indexes for fast dashboard queries
    op.create_index(
        'idx_performance_scores_company_lookup',
        'performance_scores',
        ['company_id', sa.text('period_month DESC')],
    )
    op.create_index(
        'idx_performance_scores_sector',
        'performance_scores',
        ['sector_id', 'period_month'],
    )

    # =========================================================================
    # 5. Enable RLS for tenant isolation (AC#5 - security)
    # =========================================================================
    # performance_scores needs RLS since it contains company-specific data
    op.execute("""
        ALTER TABLE performance_scores ENABLE ROW LEVEL SECURITY;

        CREATE POLICY tenant_isolation_policy ON performance_scores
        FOR ALL
        TO PUBLIC
        USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
    """)

    # sector_averages is aggregated anonymous data - no RLS needed
    # sectors is reference data - no RLS needed


def downgrade():
    # Drop RLS policies first
    op.execute("""
        DROP POLICY IF EXISTS tenant_isolation_policy ON performance_scores;
        ALTER TABLE performance_scores DISABLE ROW LEVEL SECURITY;
    """)

    # Drop performance_scores table
    op.drop_index('idx_performance_scores_sector', table_name='performance_scores')
    op.drop_index('idx_performance_scores_company_lookup', table_name='performance_scores')
    op.drop_table('performance_scores')

    # Drop sector_averages table
    op.drop_index('idx_sector_averages_lookup', table_name='sector_averages')
    op.drop_table('sector_averages')

    # Remove sector_id from companies
    op.drop_index('ix_companies_sector_id', table_name='companies')
    op.drop_constraint('fk_companies_sector_id', 'companies', type_='foreignkey')
    op.drop_column('companies', 'sector_id')

    # Drop sectors table
    op.drop_index('ix_sectors_code', table_name='sectors')
    op.drop_table('sectors')
