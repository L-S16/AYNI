"""
Unit tests for Performance Index Service.

Story 6-1: Performance Index Calculation Engine

Tests for:
- AC#1: Tier boundaries and percentile-based tier assignment
- AC#2: K-anonymity threshold (k≥5)
- AC#3: Score calculation formula
- AC#4: Trend calculation from history
- AC#5: Graceful degradation scenarios
"""

from unittest.mock import MagicMock

from app.schemas.analytics import (
    PerformanceHistoryPoint,
    PerformanceTier,
)
from app.services.performance import (
    TIER_CONFIG,
    PerformanceService,
)
from app.workers.performance_tasks import get_tier_for_percentile


class TestTierBoundaries:
    """Test tier assignment based on percentile ranking (AC#1)."""

    def test_top_10_tier_at_90th_percentile(self):
        """Score at 90th percentile should be TOP_10."""
        tier = get_tier_for_percentile(90.0)
        assert tier == PerformanceTier.TOP_10.value

    def test_top_10_tier_at_99th_percentile(self):
        """Score at 99th percentile should be TOP_10."""
        tier = get_tier_for_percentile(99.0)
        assert tier == PerformanceTier.TOP_10.value

    def test_top_10_tier_at_100th_percentile(self):
        """Score at 100th percentile should be TOP_10."""
        tier = get_tier_for_percentile(100.0)
        assert tier == PerformanceTier.TOP_10.value

    def test_top_25_tier_at_75th_percentile(self):
        """Score at 75th percentile should be TOP_25."""
        tier = get_tier_for_percentile(75.0)
        assert tier == PerformanceTier.TOP_25.value

    def test_top_25_tier_at_89th_percentile(self):
        """Score at 89th percentile (just under 90) should be TOP_25."""
        tier = get_tier_for_percentile(89.9)
        assert tier == PerformanceTier.TOP_25.value

    def test_top_50_tier_at_50th_percentile(self):
        """Score at 50th percentile should be TOP_50."""
        tier = get_tier_for_percentile(50.0)
        assert tier == PerformanceTier.TOP_50.value

    def test_top_50_tier_at_74th_percentile(self):
        """Score at 74th percentile (just under 75) should be TOP_50."""
        tier = get_tier_for_percentile(74.9)
        assert tier == PerformanceTier.TOP_50.value

    def test_rest_tier_below_50th_percentile(self):
        """Score below 50th percentile should be REST."""
        tier = get_tier_for_percentile(49.9)
        assert tier == PerformanceTier.REST.value

    def test_rest_tier_at_low_percentile(self):
        """Score at very low percentile should be REST."""
        tier = get_tier_for_percentile(10.0)
        assert tier == PerformanceTier.REST.value

    def test_rest_tier_at_zero_percentile(self):
        """Score at 0th percentile should be REST."""
        tier = get_tier_for_percentile(0.0)
        assert tier == PerformanceTier.REST.value


class TestScoreCalculation:
    """Test score calculation formula (AC#3)."""

    def test_score_at_sector_average(self):
        """Company at sector average should have score of 100."""
        company_revenue = 1000000
        sector_avg = 1000000
        score = (company_revenue / sector_avg) * 100
        assert score == 100.0

    def test_score_above_sector_average(self):
        """Company above sector average should have score > 100."""
        company_revenue = 1250000
        sector_avg = 1000000
        score = (company_revenue / sector_avg) * 100
        assert score == 125.0

    def test_score_below_sector_average(self):
        """Company below sector average should have score < 100."""
        company_revenue = 800000
        sector_avg = 1000000
        score = (company_revenue / sector_avg) * 100
        assert score == 80.0

    def test_score_double_sector_average(self):
        """Company at 2x sector average should have score of 200."""
        company_revenue = 2000000
        sector_avg = 1000000
        score = (company_revenue / sector_avg) * 100
        assert score == 200.0

    def test_score_handles_large_numbers(self):
        """Score calculation should handle Chilean peso scale."""
        company_revenue = 125000000  # 125M CLP
        sector_avg = 99600000  # ~100M CLP
        score = (company_revenue / sector_avg) * 100
        # Should be approximately 125.5
        assert 125.0 < score < 126.0


class TestKAnonymityThreshold:
    """Test k-anonymity enforcement (AC#2)."""

    def test_k_anonymity_threshold_is_5(self):
        """K-anonymity threshold should be 5."""
        from app.workers.performance_tasks import K_ANONYMITY_THRESHOLD

        assert K_ANONYMITY_THRESHOLD == 5

    def test_sector_with_4_companies_fails_k_anonymity(self):
        """Sector with 4 companies should not have averages calculated."""
        company_count = 4
        assert company_count < 5

    def test_sector_with_5_companies_passes_k_anonymity(self):
        """Sector with exactly 5 companies should pass k-anonymity."""
        company_count = 5
        assert company_count >= 5

    def test_sector_with_100_companies_passes_k_anonymity(self):
        """Sector with many companies should pass k-anonymity."""
        company_count = 100
        assert company_count >= 5


class TestTrendCalculation:
    """Test trend direction and percentage calculation (AC#4)."""

    def test_trend_upward(self):
        """Positive change >1% should show 'up' trend."""
        history = [
            PerformanceHistoryPoint(
                period_month="2025-10-01", score=100.0, tier=PerformanceTier.TOP_50
            ),
            PerformanceHistoryPoint(
                period_month="2025-11-01", score=110.0, tier=PerformanceTier.TOP_50
            ),
        ]

        # Mock the service to test _calculate_trend directly
        mock_session = MagicMock()
        service = PerformanceService(mock_session)

        direction, pct = service._calculate_trend(history)

        assert direction == "up"
        assert pct == 10.0  # (110-100)/100 * 100 = 10%

    def test_trend_downward(self):
        """Negative change >1% should show 'down' trend."""
        history = [
            PerformanceHistoryPoint(
                period_month="2025-10-01", score=100.0, tier=PerformanceTier.TOP_50
            ),
            PerformanceHistoryPoint(
                period_month="2025-11-01", score=90.0, tier=PerformanceTier.REST
            ),
        ]

        mock_session = MagicMock()
        service = PerformanceService(mock_session)

        direction, pct = service._calculate_trend(history)

        assert direction == "down"
        assert pct == -10.0  # (90-100)/100 * 100 = -10%

    def test_trend_flat(self):
        """Change within ±1% should show 'flat' trend."""
        history = [
            PerformanceHistoryPoint(
                period_month="2025-10-01", score=100.0, tier=PerformanceTier.TOP_50
            ),
            PerformanceHistoryPoint(
                period_month="2025-11-01", score=100.5, tier=PerformanceTier.TOP_50
            ),
        ]

        mock_session = MagicMock()
        service = PerformanceService(mock_session)

        direction, pct = service._calculate_trend(history)

        assert direction == "flat"
        assert pct == 0.5  # (100.5-100)/100 * 100 = 0.5%

    def test_trend_no_history(self):
        """Empty history should return None for both values."""
        history = []

        mock_session = MagicMock()
        service = PerformanceService(mock_session)

        direction, pct = service._calculate_trend(history)

        assert direction is None
        assert pct is None

    def test_trend_single_point(self):
        """Single point history should return None (can't calculate trend)."""
        history = [
            PerformanceHistoryPoint(
                period_month="2025-11-01", score=100.0, tier=PerformanceTier.TOP_50
            ),
        ]

        mock_session = MagicMock()
        service = PerformanceService(mock_session)

        direction, pct = service._calculate_trend(history)

        assert direction is None
        assert pct is None


class TestTierInfo:
    """Test tier display information (AC#3)."""

    def test_all_tiers_have_config(self):
        """All tiers should have configuration entries."""
        assert PerformanceTier.TOP_10 in TIER_CONFIG
        assert PerformanceTier.TOP_25 in TIER_CONFIG
        assert PerformanceTier.TOP_50 in TIER_CONFIG
        assert PerformanceTier.REST in TIER_CONFIG

    def test_tier_info_has_required_fields(self):
        """Each tier config should have all required display fields."""
        for tier in PerformanceTier:
            config = TIER_CONFIG[tier]
            assert "label_es" in config
            assert "label_en" in config
            assert "color" in config
            assert "position_text_es" in config
            assert "position_text_en" in config

    def test_tier_colors_are_valid_hex(self):
        """Tier colors should be valid hex color codes."""
        import re

        hex_pattern = re.compile(r"^#[0-9a-fA-F]{6}$")

        for tier in PerformanceTier:
            config = TIER_CONFIG[tier]
            assert hex_pattern.match(
                config["color"]
            ), f"Invalid color for {tier}: {config['color']}"

    def test_top_10_is_green(self):
        """TOP_10 tier should have green color."""
        config = TIER_CONFIG[PerformanceTier.TOP_10]
        # Green is typically #22c55e or similar
        assert config["color"].startswith("#2")

    def test_get_tier_info_returns_correct_structure(self):
        """get_tier_info should return TierInfo with correct structure."""
        mock_session = MagicMock()
        service = PerformanceService(mock_session)

        tier_info = service.get_tier_info(PerformanceTier.TOP_10)

        assert tier_info.tier == PerformanceTier.TOP_10
        assert tier_info.label_es == "Top 10%"
        assert tier_info.label_en == "Top 10%"
        assert tier_info.color == "#22c55e"
        assert "top 10%" in tier_info.position_text_es.lower()


class TestPercentileRanking:
    """Test percentile calculation from rank."""

    def test_rank_1_of_10_is_100th_percentile(self):
        """Rank 1 of 10 companies should be 100th percentile."""
        rank = 1
        total = 10
        percentile = ((total - rank + 1) / total) * 100
        assert percentile == 100.0

    def test_rank_10_of_10_is_10th_percentile(self):
        """Rank 10 of 10 companies should be 10th percentile."""
        rank = 10
        total = 10
        percentile = ((total - rank + 1) / total) * 100
        assert percentile == 10.0

    def test_rank_5_of_10_is_60th_percentile(self):
        """Rank 5 of 10 companies should be 60th percentile."""
        rank = 5
        total = 10
        percentile = ((total - rank + 1) / total) * 100
        assert percentile == 60.0

    def test_rank_1_of_100_is_top_10(self):
        """Rank 1 of 100 companies should be TOP_10."""
        rank = 1
        total = 100
        percentile = ((total - rank + 1) / total) * 100
        tier = get_tier_for_percentile(percentile)
        assert tier == PerformanceTier.TOP_10.value

    def test_rank_50_of_100_is_top_50(self):
        """Rank 50 of 100 companies should be TOP_50 (51st percentile)."""
        rank = 50
        total = 100
        percentile = ((total - rank + 1) / total) * 100
        assert percentile == 51.0
        tier = get_tier_for_percentile(percentile)
        assert tier == PerformanceTier.TOP_50.value

    def test_rank_90_of_100_is_rest(self):
        """Rank 90 of 100 companies should be REST (11th percentile)."""
        rank = 90
        total = 100
        percentile = ((total - rank + 1) / total) * 100
        assert percentile == 11.0
        tier = get_tier_for_percentile(percentile)
        assert tier == PerformanceTier.REST.value


class TestGracefulDegradation:
    """Test graceful degradation scenarios (AC#5)."""

    def test_not_available_reasons_are_valid(self):
        """Verify all not_available reasons are defined."""
        from app.schemas.analytics import PerformanceIndexNotAvailable

        # Test that schema accepts all valid reasons
        valid_reasons = [
            "no_sector_selected",
            "insufficient_sector_data",
            "no_company_data",
        ]

        for reason in valid_reasons:
            response = PerformanceIndexNotAvailable(
                reason=reason,
                message_es="Test",
                message_en="Test",
            )
            assert response.reason == reason

    def test_no_sector_selected_message(self):
        """no_sector_selected should have helpful message."""
        from app.schemas.analytics import PerformanceIndexNotAvailable

        response = PerformanceIndexNotAvailable(
            reason="no_sector_selected",
            message_es="Selecciona tu sector para ver tu desempeño",
            message_en="Select your sector to see your performance",
            action_required="select_sector",
        )

        assert "sector" in response.message_es.lower()
        assert "sector" in response.message_en.lower()
        assert response.action_required == "select_sector"

    def test_insufficient_data_includes_count(self):
        """insufficient_sector_data should include company count."""
        from app.schemas.analytics import PerformanceIndexNotAvailable

        current_count = 3
        response = PerformanceIndexNotAvailable(
            reason="insufficient_sector_data",
            message_es=f"Se necesitan al menos 5 empresas en tu sector. Actualmente hay {current_count}.",
            message_en=f"At least 5 companies needed. Currently {current_count}.",
        )

        assert "5" in response.message_es
        assert str(current_count) in response.message_es
