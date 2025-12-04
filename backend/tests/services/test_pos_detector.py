"""
Tests for Chilean POS Detection Service
Story 4.2 - Task 6.3
"""

from app.schemas.data import ConfidenceLevel
from app.services.pos_detector import ChileanPOSDetector


class TestChileanPOSDetector:
    """Test POS system detection logic"""

    def test_detect_defontana(self):
        """AC#7: Detect Defontana POS system"""
        headers = ["fecha venta", "total neto", "rut cliente", "folio", "sucursal"]
        sample_rows = []

        detector = ChileanPOSDetector()
        result = detector.detect(headers, sample_rows)

        assert result.system == "defontana"
        assert result.confidence == ConfidenceLevel.HIGH
        assert result.badge_eligible is True

    def test_detect_buk(self):
        """AC#7: Detect Buk POS system"""
        headers = ["fecha_transaccion", "monto_total", "rut_trabajador"]
        sample_rows = []

        detector = ChileanPOSDetector()
        result = detector.detect(headers, sample_rows)

        assert result.system == "buk"
        assert result.badge_eligible is True

    def test_detect_chilean_number_format(self):
        """AC#7: Detect generic Chilean format from number patterns"""
        headers = ["fecha", "monto"]
        sample_rows = [
            {"fecha": "01/01/2025", "monto": "1.234,56"},
            {"fecha": "02/01/2025", "monto": "2.456,78"},
            {"fecha": "03/01/2025", "monto": "3.678,90"},
        ]

        detector = ChileanPOSDetector()
        result = detector.detect(headers, sample_rows)

        # Should detect generic Chilean format
        assert result.system == "generic_chilean"
        assert result.badge_eligible is False  # Not a verified POS

    def test_no_detection_for_us_format(self):
        """Test that US format data doesn't trigger Chilean detection"""
        headers = ["date", "amount"]
        sample_rows = [
            {"date": "2025-01-01", "amount": "1,234.56"},
            {"date": "2025-01-02", "amount": "2,456.78"},
        ]

        detector = ChileanPOSDetector()
        result = detector.detect(headers, sample_rows)

        assert result.system is None
        assert result.badge_eligible is False
