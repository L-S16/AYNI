"""
Chilean POS System Detection Service

Story 4.2 - Task 7.3
Detects Chilean POS systems (Defontana, Buk, Nubox, Siigo) from CSV patterns (AC#2, AC#7)
"""

from app.schemas.data import ConfidenceLevel

# Chilean POS system keyword patterns (retail sales focused)
CHILEAN_POS_PATTERNS = {
    "defontana": {
        "keywords": ["fecha venta", "total neto", "rut cliente", "folio", "sucursal"],
        "confidence_threshold": 3,  # Need 3+ matches for HIGH confidence
    },
    "softland": {
        # Softland retail POS (replaced Buk which is HR-focused)
        "keywords": ["fecha_venta", "total_venta", "cod_cliente", "boleta", "local"],
        "confidence_threshold": 2,
    },
    "nubox": {
        "keywords": ["fecha", "monto", "documento", "rut"],
        "confidence_threshold": 2,
    },
    "siigo": {
        "keywords": ["fecha_documento", "valor_total", "nit"],
        "confidence_threshold": 2,
    },
}


class POSDetectionResult:
    """Result of POS system detection"""

    def __init__(
        self,
        system: str | None,
        confidence: ConfidenceLevel,
        badge_eligible: bool,
        matched_keywords: list[str] | None = None,
    ):
        self.system = system
        self.confidence = confidence
        self.badge_eligible = badge_eligible
        self.matched_keywords = matched_keywords or []


class ChileanPOSDetector:
    """
    Detects Chilean POS systems from CSV headers and sample data.
    Story 4.2 - Task 7.3 (AC#2, AC#7)
    """

    def detect(
        self, headers: list[str], sample_rows: list[dict[str, str]]
    ) -> POSDetectionResult:
        """
        Detect Chilean POS system from CSV headers.

        Args:
            headers: List of column names from CSV
            sample_rows: First 100 rows of data for format analysis

        Returns:
            POSDetectionResult with system name, confidence, and badge eligibility
        """
        headers_lower = [h.lower().strip() for h in headers]

        # Check each POS system pattern
        best_match = None
        best_confidence = ConfidenceLevel.LOW
        best_keyword_count = 0

        for system, patterns in CHILEAN_POS_PATTERNS.items():
            keyword_matches = []
            for keyword in patterns["keywords"]:
                if any(keyword in h for h in headers_lower):
                    keyword_matches.append(keyword)

            keyword_count = len(keyword_matches)

            if keyword_count >= 2:  # At least 2 keywords match
                if keyword_count >= patterns["confidence_threshold"]:
                    confidence = ConfidenceLevel.HIGH
                else:
                    confidence = ConfidenceLevel.MEDIUM

                # Keep best match
                if keyword_count > best_keyword_count:
                    best_match = system
                    best_confidence = confidence
                    best_keyword_count = keyword_count

        if best_match:
            return POSDetectionResult(
                system=best_match,
                confidence=best_confidence,
                badge_eligible=True,
                matched_keywords=None,  # Could track which keywords matched
            )

        # Check for generic Chilean format patterns in sample data
        if self._detect_chilean_number_format(sample_rows):
            return POSDetectionResult(
                system="generic_chilean",
                confidence=ConfidenceLevel.MEDIUM,
                badge_eligible=False,
            )

        # No Chilean patterns detected
        return POSDetectionResult(
            system=None, confidence=ConfidenceLevel.LOW, badge_eligible=False
        )

    def _detect_chilean_number_format(self, sample_rows: list[dict[str, str]]) -> bool:
        """
        Detect Chilean number format (1.234,56) in sample data.

        Args:
            sample_rows: Sample data rows to analyze

        Returns:
            True if Chilean number format detected
        """
        if not sample_rows:
            return False

        chilean_format_count = 0
        total_numeric_cells = 0

        # Check first 20 rows for numeric columns
        for row in sample_rows[:20]:
            for value in row.values():
                if not value or len(value) < 3:
                    continue

                # Look for patterns like "1.234,56" (Chilean) vs "1,234.56" (US)
                # Chilean: period for thousands, comma for decimal
                if "." in value and "," in value:
                    total_numeric_cells += 1
                    # If period comes before comma, likely Chilean format
                    if value.index(".") < value.index(","):
                        chilean_format_count += 1

        # If >50% of numeric cells use Chilean format
        return (
            total_numeric_cells > 5 and chilean_format_count / total_numeric_cells > 0.5
        )
