"""
Unit tests for FormatDetector service.

Story 4.3 - Task 10: Comprehensive tests for format detection and normalization
"""

from datetime import datetime

import pytest

from app.schemas.data import ConfidenceLevel
from app.services.format_detector import FormatDetector


class TestNumberFormatDetection:
    """Test number format detection (AC#1)"""

    def test_detect_chilean_format_high_confidence(self):
        """Chilean format with >90% match → HIGH confidence"""
        detector = FormatDetector()
        samples = [
            "1.234,56",
            "2.345,67",
            "12.345,89",
            "123.456,78",
            "1.234.567,89",
        ]

        format_type, confidence = detector.detect_number_format(samples)

        assert format_type == "chilean"
        assert confidence == ConfidenceLevel.HIGH

    def test_detect_us_format_high_confidence(self):
        """US format with >90% match → HIGH confidence"""
        detector = FormatDetector()
        samples = [
            "1,234.56",
            "2,345.67",
            "12,345.89",
            "123,456.78",
            "1,234,567.89",
        ]

        format_type, confidence = detector.detect_number_format(samples)

        assert format_type == "us"
        assert confidence == ConfidenceLevel.HIGH

    def test_detect_chilean_format_medium_confidence(self):
        """Chilean format with 70-90% match → MEDIUM confidence"""
        detector = FormatDetector()
        samples = [
            "1.234,56",
            "2.345,67",
            "1234",  # No separators (ambiguous)
            "5678",
        ]

        format_type, confidence = detector.detect_number_format(samples)

        assert format_type == "chilean"
        assert confidence == ConfidenceLevel.MEDIUM

    def test_empty_samples_defaults_to_us_low(self):
        """Empty samples → Default US with LOW confidence"""
        detector = FormatDetector()
        samples = []

        format_type, confidence = detector.detect_number_format(samples)

        assert format_type == "us"
        assert confidence == ConfidenceLevel.LOW


class TestDateFormatDetection:
    """Test date format detection (AC#2)"""

    def test_detect_dd_mm_yyyy_high_confidence(self):
        """DD/MM/YYYY format → HIGH confidence"""
        detector = FormatDetector()
        samples = [
            "15/11/2025",
            "25/12/2024",
            "31/01/2025",
            "20/06/2024",
        ]

        format_type, confidence = detector.detect_date_format(samples)

        assert format_type == "DD/MM/YYYY"
        assert confidence == ConfidenceLevel.HIGH

    def test_detect_yyyy_mm_dd_high_confidence(self):
        """YYYY-MM-DD (ISO) format → HIGH confidence"""
        detector = FormatDetector()
        samples = [
            "2025-11-15",
            "2024-12-25",
            "2025-01-31",
            "2024-06-20",
        ]

        format_type, confidence = detector.detect_date_format(samples)

        assert format_type == "YYYY-MM-DD"
        assert confidence == ConfidenceLevel.HIGH

    def test_ambiguous_dates_prefer_chilean(self):
        """Ambiguous dates (01-12 range) → Prefer Chilean DD/MM"""
        detector = FormatDetector()
        samples = [
            "01/02/2025",  # Could be Jan 2 or Feb 1
            "03/04/2025",  # Could be Mar 4 or Apr 3
            "05/06/2025",  # Could be May 6 or Jun 5
        ]

        format_type, confidence = detector.detect_date_format(samples)

        # Should default to Chilean DD/MM/YYYY
        assert format_type == "DD/MM/YYYY"

    def test_unambiguous_dd_mm_yyyy(self):
        """First value > 12 → Must be DD/MM/YYYY"""
        detector = FormatDetector()
        samples = [
            "15/03/2025",  # 15 > 12, must be day
            "20/06/2024",
            "31/12/2024",
        ]

        format_type, confidence = detector.detect_date_format(samples)

        assert format_type == "DD/MM/YYYY"
        assert confidence == ConfidenceLevel.HIGH


class TestChileanNumberParsing:
    """Test Chilean number parsing (AC#3, AC#6)"""

    def test_parse_simple_chilean_number(self):
        """Parse 1.234,56 → 1234.56"""
        detector = FormatDetector()

        result = detector.parse_chilean_number("1.234,56")

        assert result == 1234.56

    def test_parse_large_chilean_number(self):
        """Parse 1.234.567,89 → 1234567.89"""
        detector = FormatDetector()

        result = detector.parse_chilean_number("1.234.567,89")

        assert result == 1234567.89

    def test_parse_chilean_percentage(self):
        """Parse 12,5% → 0.125 (AC#6)"""
        detector = FormatDetector()

        result = detector.parse_chilean_number("12,5%")

        assert result == 0.125

    def test_parse_negative_chilean_number(self):
        """Parse -1.234,56 → -1234.56 (AC#6)"""
        detector = FormatDetector()

        result = detector.parse_chilean_number("-1.234,56")

        assert result == -1234.56

    def test_parse_zero_decimal_chilean(self):
        """Parse 1.234 → 1234 (AC#6)"""
        detector = FormatDetector()

        result = detector.parse_chilean_number("1.234")

        assert result == 1234.0

    def test_parse_simple_value_no_separators_chilean(self):
        """Parse 1234,56 → 1234.56"""
        detector = FormatDetector()

        result = detector.parse_chilean_number("1234,56")

        assert result == 1234.56

    def test_parse_empty_value_raises_error(self):
        """Empty value → ValueError"""
        detector = FormatDetector()

        with pytest.raises(ValueError, match="Empty value"):
            detector.parse_chilean_number("")

    def test_parse_invalid_chilean_number_raises_error(self):
        """Invalid format → ValueError"""
        detector = FormatDetector()

        with pytest.raises(ValueError, match="Cannot parse Chilean number"):
            detector.parse_chilean_number("abc")


class TestUSNumberParsing:
    """Test US number parsing (AC#3, AC#6)"""

    def test_parse_simple_us_number(self):
        """Parse 1,234.56 → 1234.56"""
        detector = FormatDetector()

        result = detector.parse_us_number("1,234.56")

        assert result == 1234.56

    def test_parse_large_us_number(self):
        """Parse 1,234,567.89 → 1234567.89"""
        detector = FormatDetector()

        result = detector.parse_us_number("1,234,567.89")

        assert result == 1234567.89

    def test_parse_us_percentage(self):
        """Parse 12.5% → 0.125 (AC#6)"""
        detector = FormatDetector()

        result = detector.parse_us_number("12.5%")

        assert result == 0.125

    def test_parse_negative_us_number(self):
        """Parse -1,234.56 → -1234.56 (AC#6)"""
        detector = FormatDetector()

        result = detector.parse_us_number("-1,234.56")

        assert result == -1234.56

    def test_parse_zero_decimal_us(self):
        """Parse 1,234 → 1234 (AC#6)"""
        detector = FormatDetector()

        result = detector.parse_us_number("1,234")

        assert result == 1234.0

    def test_parse_empty_value_us_raises_error(self):
        """Empty value → ValueError"""
        detector = FormatDetector()

        with pytest.raises(ValueError, match="Empty value"):
            detector.parse_us_number("")


class TestDateParsing:
    """Test date parsing (AC#3)"""

    def test_parse_dd_mm_yyyy_format(self):
        """Parse 15/11/2025 with DD/MM/YYYY format"""
        detector = FormatDetector()

        result = detector.parse_date("15/11/2025", "DD/MM/YYYY")

        assert result == datetime(2025, 11, 15)

    def test_parse_yyyy_mm_dd_format(self):
        """Parse 2025-11-15 with YYYY-MM-DD format"""
        detector = FormatDetector()

        result = detector.parse_date("2025-11-15", "YYYY-MM-DD")

        assert result == datetime(2025, 11, 15)

    def test_parse_mm_dd_yyyy_format(self):
        """Parse 11/15/2025 with MM/DD/YYYY format"""
        detector = FormatDetector()

        result = detector.parse_date("11/15/2025", "MM/DD/YYYY")

        assert result == datetime(2025, 11, 15)

    def test_parse_invalid_date_raises_error(self):
        """Invalid date → ValueError"""
        detector = FormatDetector()

        with pytest.raises(ValueError, match="Cannot parse date"):
            detector.parse_date("invalid", "DD/MM/YYYY")

    def test_parse_unknown_format_raises_error(self):
        """Unknown format → ValueError"""
        detector = FormatDetector()

        with pytest.raises(ValueError, match="Unknown date format"):
            detector.parse_date("15/11/2025", "UNKNOWN")

    def test_parse_empty_date_raises_error(self):
        """Empty value → ValueError"""
        detector = FormatDetector()

        with pytest.raises(ValueError, match="Empty value"):
            detector.parse_date("", "DD/MM/YYYY")


class TestMixedFormatDetection:
    """Test mixed format detection (AC#5)"""

    def test_detect_mixed_formats(self):
        """Mixed Chilean and US formats → Warning"""
        detector = FormatDetector()
        samples = [
            "1.234,56",  # Chilean - row 1
            "2.345,67",  # Chilean - row 2
            "1,234.56",  # US - row 3
            "2,345.67",  # US - row 4
        ]

        warning = detector.detect_mixed_formats(samples, "Total")

        assert warning is not None
        assert warning["type"] == "mixed_format"
        assert warning["column"] == "Total"
        assert len(warning["rows"]) > 0
        assert "Inconsistent" in warning["message"]

    def test_consistent_format_no_warning(self):
        """All Chilean format → No warning"""
        detector = FormatDetector()
        samples = [
            "1.234,56",
            "2.345,67",
            "3.456,78",
        ]

        warning = detector.detect_mixed_formats(samples, "Total")

        assert warning is None

    def test_empty_samples_no_warning(self):
        """Empty samples → No warning"""
        detector = FormatDetector()
        samples = []

        warning = detector.detect_mixed_formats(samples, "Total")

        assert warning is None
