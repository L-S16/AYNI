"""
Performance Index Service

Story 6-1: Performance Index Calculation Engine
Story 6-4: Performance Index Historical Trends

Provides business logic for retrieving and formatting performance index data.

AC#1-AC#5 (6-1): Full implementation including:
- Tier lookup and formatting
- Historical trend calculation
- Graceful degradation for missing data
- RLS-aware queries

AC#1 (6-4): 12-month historical data for sparkline visualization
AC#3-4 (6-4): Month-over-month trend calculation with direction
"""
import logging
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy import select
from sqlmodel import Session

from app.models import Company, PerformanceScore, Sector, SectorAverage
from app.schemas.analytics import (
    PerformanceHistoryPoint,
    PerformanceIndexData,
    PerformanceIndexNotAvailable,
    PerformanceIndexResponse,
    PerformanceTier,
    SectorInfo,
    TierInfo,
)

logger = logging.getLogger(__name__)

# Tier configuration with display info
TIER_CONFIG = {
    PerformanceTier.TOP_10: {
        "label_es": "Top 10%",
        "label_en": "Top 10%",
        "color": "#22c55e",  # Green
        "position_text_es": "Estás en el top 10% de tu sector",
        "position_text_en": "You're in the top 10% of your sector",
    },
    PerformanceTier.TOP_25: {
        "label_es": "Top 25%",
        "label_en": "Top 25%",
        "color": "#3b82f6",  # Blue
        "position_text_es": "Estás en el top 25% de tu sector",
        "position_text_en": "You're in the top 25% of your sector",
    },
    PerformanceTier.TOP_50: {
        "label_es": "Top 50%",
        "label_en": "Top 50%",
        "color": "#f59e0b",  # Amber
        "position_text_es": "Estás en el top 50% de tu sector",
        "position_text_en": "You're in the top 50% of your sector",
    },
    PerformanceTier.REST: {
        "label_es": "Por debajo del promedio",
        "label_en": "Below Average",
        "color": "#6b7280",  # Gray
        "position_text_es": "Tienes oportunidad de mejorar en tu sector",
        "position_text_en": "You have room to improve in your sector",
    },
}


class PerformanceService:
    """
    Service for retrieving performance index data.

    Handles:
    - Fetching current performance score
    - Building tier information for UI
    - Calculating historical trends
    - Graceful degradation when data is unavailable
    """

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def get_tier_info(self, tier: PerformanceTier) -> TierInfo:
        """
        Get display information for a tier.

        Args:
            tier: Performance tier enum value

        Returns:
            TierInfo with labels, colors, and position text
        """
        config = TIER_CONFIG[tier]
        return TierInfo(
            tier=tier,
            label_es=config["label_es"],
            label_en=config["label_en"],
            color=config["color"],
            position_text_es=config["position_text_es"],
            position_text_en=config["position_text_en"],
        )

    def _calculate_trend(
        self, history: list[PerformanceHistoryPoint]
    ) -> tuple[Literal["up", "down", "flat"] | None, float | None]:
        """
        Calculate trend direction and percentage from history.

        Args:
            history: List of historical scores (oldest first)

        Returns:
            Tuple of (trend_direction, trend_pct)
        """
        if len(history) < 2:
            return None, None

        # Compare current (last) with previous
        current_score = history[-1].score
        previous_score = history[-2].score

        if previous_score == 0:
            return "flat", 0.0

        trend_pct = ((current_score - previous_score) / previous_score) * 100

        if trend_pct > 1:
            direction: Literal["up", "down", "flat"] = "up"
        elif trend_pct < -1:
            direction = "down"
        else:
            direction = "flat"

        return direction, round(trend_pct, 2)

    async def get_performance_index(self, company_id: int) -> PerformanceIndexResponse:
        """
        Get performance index for a company (AC#1-AC#5).

        This is the main entry point for the API endpoint.
        Handles all cases including graceful degradation.

        Args:
            company_id: Company ID to get performance for

        Returns:
            PerformanceIndexResponse with data or not_available message
        """
        # Get company with sector info
        company = await self.session.get(Company, company_id)

        if not company:
            logger.warning(f"Company {company_id} not found")
            return PerformanceIndexResponse(
                status="error",
                not_available=PerformanceIndexNotAvailable(
                    reason="no_company_data",
                    message_es="Empresa no encontrada",
                    message_en="Company not found",
                    action_required=None,
                ),
            )

        # AC#5: Graceful degradation - no sector selected
        if company.sector_id is None:
            return PerformanceIndexResponse(
                status="success",
                not_available=PerformanceIndexNotAvailable(
                    reason="no_sector_selected",
                    message_es="Selecciona tu sector para ver tu desempeño",
                    message_en="Select your sector to see your performance",
                    action_required="select_sector",
                ),
            )

        # Get sector info
        sector = await self.session.get(Sector, company.sector_id)
        if not sector:
            logger.error(
                f"Sector {company.sector_id} not found for company {company_id}"
            )
            return PerformanceIndexResponse(
                status="error",
                not_available=PerformanceIndexNotAvailable(
                    reason="no_sector_selected",
                    message_es="Sector no encontrado",
                    message_en="Sector not found",
                    action_required="select_sector",
                ),
            )

        # Get the most recent performance score for this company
        latest_score_query = (
            select(PerformanceScore)
            .where(PerformanceScore.company_id == company_id)
            .order_by(PerformanceScore.period_month.desc())
            .limit(1)
        )
        latest_score = (
            await self.session.execute(latest_score_query)
        ).scalar_one_or_none()

        if not latest_score:
            # Check if sector has enough companies
            sector_avg_query = (
                select(SectorAverage)
                .where(SectorAverage.sector_id == company.sector_id)
                .order_by(SectorAverage.period_month.desc())
                .limit(1)
            )
            sector_avg = (
                await self.session.execute(sector_avg_query)
            ).scalar_one_or_none()

            if not sector_avg or sector_avg.companies_in_calculation < 5:
                return PerformanceIndexResponse(
                    status="success",
                    not_available=PerformanceIndexNotAvailable(
                        reason="insufficient_sector_data",
                        message_es=f"Se necesitan al menos 5 empresas en tu sector para calcular el índice. Actualmente hay {sector_avg.companies_in_calculation if sector_avg else 0}.",
                        message_en=f"At least 5 companies in your sector are needed to calculate the index. Currently there are {sector_avg.companies_in_calculation if sector_avg else 0}.",
                        action_required=None,
                    ),
                )

            return PerformanceIndexResponse(
                status="success",
                not_available=PerformanceIndexNotAvailable(
                    reason="no_company_data",
                    message_es="Aún no hay datos suficientes para calcular tu índice de desempeño",
                    message_en="Not enough data yet to calculate your performance index",
                    action_required=None,
                ),
            )

        # Get historical scores (last 12 months) - Story 6-4 AC#1
        # Extended from 6 months to 12 months for sparkline visualization
        twelve_months_ago = datetime.combine(
            (datetime.utcnow().date().replace(day=1) - timedelta(days=365)),
            datetime.min.time(),
        )

        history_query = (
            select(PerformanceScore)
            .where(
                PerformanceScore.company_id == company_id,
                PerformanceScore.period_month >= twelve_months_ago,
            )
            .order_by(PerformanceScore.period_month.asc())
        )
        history_scores = (await self.session.execute(history_query)).scalars().all()

        history = [
            PerformanceHistoryPoint(
                period_month=score.period_month.strftime("%Y-%m-%d"),
                score=score.score,
                tier=PerformanceTier(score.tier),
            )
            for score in history_scores
        ]

        # Calculate trend
        trend_direction, trend_pct = self._calculate_trend(history)

        # Get current sector average for company count
        current_sector_avg_query = select(SectorAverage).where(
            SectorAverage.sector_id == company.sector_id,
            SectorAverage.period_month == latest_score.period_month,
        )
        current_sector_avg = (
            await self.session.execute(current_sector_avg_query)
        ).scalar_one_or_none()

        companies_count = (
            current_sector_avg.companies_in_calculation
            if current_sector_avg
            else latest_score.companies_in_sector
        )

        # Build response
        tier = PerformanceTier(latest_score.tier)

        performance_data = PerformanceIndexData(
            company_id=company_id,
            period_month=latest_score.period_month.strftime("%Y-%m-%d"),
            score=latest_score.score,
            tier=tier,
            tier_info=self.get_tier_info(tier),
            company_avg_revenue=latest_score.company_avg_revenue,
            sector_avg_revenue=latest_score.sector_avg_revenue,
            companies_in_sector=latest_score.companies_in_sector,
            sector=SectorInfo(
                id=sector.id,
                code=sector.code,
                name_es=sector.name_es,
                name_en=sector.name_en,
                companies_count=companies_count,
            ),
            history=history,
            trend_direction=trend_direction,
            trend_pct=trend_pct,
            is_sufficient_data=True,
            calculated_at=latest_score.calculated_at,
        )

        return PerformanceIndexResponse(
            status="success",
            data=performance_data,
        )

    async def get_available_sectors(self) -> list[SectorInfo]:
        """
        Get list of available sectors for company selection.

        Returns:
            List of SectorInfo with company counts
        """
        sectors = (await self.session.execute(select(Sector))).scalars().all()

        result = []
        for sector in sectors:
            # Count companies in this sector
            from sqlalchemy import func

            company_count_query = select(func.count(Company.id)).where(
                Company.sector_id == sector.id,
                Company.opt_in_benchmarking == True,  # noqa: E712
                Company.deleted_at.is_(None),
            )
            company_count = (
                await self.session.execute(company_count_query)
            ).scalar() or 0

            result.append(
                SectorInfo(
                    id=sector.id,
                    code=sector.code,
                    name_es=sector.name_es,
                    name_en=sector.name_en,
                    companies_count=company_count,
                )
            )

        return result
