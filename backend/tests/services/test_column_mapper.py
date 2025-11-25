"""
Tests for Column Mapping Service
Story 4.2 - Task 6.2
"""

from app.schemas.data import ConfidenceLevel, SystemColumn
from app.services.column_mapper import ColumnMappingService


class TestColumnMappingService:
    """Test column mapping suggestion logic"""

    def test_suggest_mappings_with_perfect_matches(self):
        """AC#11: Test high-confidence suggestions for exact keyword matches"""
        headers = ["fecha", "producto", "cantidad", "total"]
        sample_rows = [
            {
                "fecha": "2025-01-01",
                "producto": "SKU123",
                "cantidad": "5",
                "total": "10000",
            }
        ]

        service = ColumnMappingService()
        suggestions = service.suggest_mappings(headers, sample_rows)

        assert len(suggestions) == 4

        # Check fecha -> in_dt
        fecha_sugg = next(s for s in suggestions if s.csv_column == "fecha")
        assert fecha_sugg.system_column == SystemColumn.IN_DT
        assert fecha_sugg.confidence == ConfidenceLevel.HIGH

        # Check producto -> in_product_id
        producto_sugg = next(s for s in suggestions if s.csv_column == "producto")
        assert producto_sugg.system_column == SystemColumn.IN_PRODUCT_ID
        assert producto_sugg.confidence in [
            ConfidenceLevel.HIGH,
            ConfidenceLevel.MEDIUM,
        ]

    def test_suggest_mappings_with_partial_matches(self):
        """AC#2: Test medium-confidence suggestions for partial keyword matches"""
        headers = ["dt", "item", "qty"]
        sample_rows = [{"dt": "2025-01-01", "item": "ABC", "qty": "3"}]

        service = ColumnMappingService()
        suggestions = service.suggest_mappings(headers, sample_rows)

        assert len(suggestions) >= 2  # At least dt and qty should match

        # dt should match in_dt with medium confidence
        dt_sugg = next((s for s in suggestions if s.csv_column == "dt"), None)
        assert dt_sugg is not None
        assert dt_sugg.system_column == SystemColumn.IN_DT

    def test_extract_sample_values(self):
        """AC#13: Test sample value extraction (first 3 non-empty)"""
        headers = ["total"]
        sample_rows = [
            {"total": "1000"},
            {"total": "2000"},
            {"total": "3000"},
            {"total": "4000"},  # Should not be included (only first 3)
        ]

        service = ColumnMappingService()
        suggestions = service.suggest_mappings(headers, sample_rows)

        total_sugg = suggestions[0]
        assert len(total_sugg.sample_values) == 3
        assert total_sugg.sample_values == ["1000", "2000", "3000"]

    def test_no_suggestions_for_unmapped_columns(self):
        """Test that columns without matches don't get suggestions"""
        headers = ["random_column_xyz"]
        sample_rows = [{"random_column_xyz": "data"}]

        service = ColumnMappingService()
        suggestions = service.suggest_mappings(headers, sample_rows)

        assert len(suggestions) == 0  # No valid mappings found
