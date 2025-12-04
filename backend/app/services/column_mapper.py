"""
Column Mapping Service

Story 4.2 - Task 7.2
Auto-detects column mappings using keyword pattern matching (AC#2, AC#7)
"""

from app.schemas.data import (
    ColumnMappingSuggestion,
    ConfidenceLevel,
    SystemColumn,
)

# Column mapping keyword patterns
# Maps system columns to keyword patterns (case-insensitive)
COLUMN_PATTERNS = {
    SystemColumn.IN_DT: {
        "keywords": ["fecha", "date", "dt", "timestamp", "hora"],
        "high_confidence": ["fecha", "date"],
    },
    SystemColumn.IN_TRANS_ID: {
        "keywords": ["transaccion", "transaction", "trans", "id", "folio", "boleta"],
        "high_confidence": ["trans_id", "transaccion", "folio"],
    },
    SystemColumn.IN_PRODUCT_ID: {
        "keywords": ["producto", "product", "item", "sku", "codigo"],
        "high_confidence": ["producto", "product", "sku"],
    },
    SystemColumn.IN_QUANTITY: {
        "keywords": ["cantidad", "quantity", "qty", "unidades"],
        "high_confidence": ["cantidad", "quantity"],
    },
    SystemColumn.IN_PRICE_TOTAL: {
        "keywords": ["total", "monto", "precio", "amount", "value"],
        "high_confidence": ["total", "monto_total", "precio_total"],
    },
    SystemColumn.IN_TRANS_TYPE: {
        "keywords": ["tipo", "type", "categoria"],
        "high_confidence": ["tipo_transaccion", "trans_type"],
    },
    SystemColumn.IN_CUSTOMER_ID: {
        "keywords": ["cliente", "customer", "rut_cliente", "client"],
        "high_confidence": ["cliente", "customer", "rut_cliente"],
    },
    SystemColumn.IN_DESCRIPTION: {
        "keywords": ["descripcion", "description", "desc", "detalle"],
        "high_confidence": ["descripcion", "description"],
    },
    SystemColumn.IN_CATEGORY: {
        "keywords": ["categoria", "category", "grupo"],
        "high_confidence": ["categoria", "category"],
    },
}


class ColumnMappingService:
    """
    Suggests column mappings based on CSV header analysis.
    Story 4.2 - Task 7.2 (AC#2, AC#7)
    """

    def suggest_mappings(
        self,
        headers: list[str],
        sample_rows: list[dict[str, str]],
        pos_system: str | None = None,
    ) -> list[ColumnMappingSuggestion]:
        """
        Generate column mapping suggestions with confidence scores.

        Args:
            headers: CSV column names
            sample_rows: First few rows for sample value extraction
            pos_system: Detected POS system for enhanced matching

        Returns:
            List of ColumnMappingSuggestion objects with confidence scores
        """
        suggestions = []

        for csv_col in headers:
            csv_col_lower = csv_col.lower().strip()

            # Find best matching system column
            best_match = None
            best_confidence = ConfidenceLevel.LOW
            best_reason = ""

            for system_col, patterns in COLUMN_PATTERNS.items():
                # Check if any keywords match
                matched_keywords = []
                for keyword in patterns["keywords"]:
                    if keyword in csv_col_lower:
                        matched_keywords.append(keyword)

                if matched_keywords:
                    # Determine confidence level
                    if any(
                        kw in patterns["high_confidence"] for kw in matched_keywords
                    ):
                        confidence = ConfidenceLevel.HIGH
                        reason = f"Keyword exact match: '{matched_keywords[0]}'"
                    else:
                        confidence = ConfidenceLevel.MEDIUM
                        reason = f"Keyword partial match: '{matched_keywords[0]}'"

                    # Keep best match (highest confidence, then earliest match)
                    if (
                        best_match is None
                        or self._compare_confidence(confidence, best_confidence) > 0
                    ):
                        best_match = system_col
                        best_confidence = confidence
                        best_reason = reason

            # Only suggest if we found a match
            if best_match:
                # Extract sample values
                sample_values = self._extract_sample_values(csv_col, sample_rows)

                suggestions.append(
                    ColumnMappingSuggestion(
                        csv_column=csv_col,
                        system_column=best_match,
                        confidence=best_confidence,
                        sample_values=sample_values,
                        reason=best_reason,
                    )
                )

        return suggestions

    def _compare_confidence(self, a: ConfidenceLevel, b: ConfidenceLevel) -> int:
        """Compare two confidence levels. Returns 1 if a > b, -1 if a < b, 0 if equal"""
        confidence_order = {
            ConfidenceLevel.HIGH: 3,
            ConfidenceLevel.MEDIUM: 2,
            ConfidenceLevel.LOW: 1,
        }
        return confidence_order[a] - confidence_order[b]

    def _extract_sample_values(
        self, column_name: str, sample_rows: list[dict[str, str]]
    ) -> list[str]:
        """
        Extract first 3 non-empty sample values from column.

        Args:
            column_name: Column to extract from
            sample_rows: Data rows

        Returns:
            List of up to 3 sample values (strings)
        """
        samples = []
        for row in sample_rows:
            if column_name in row:
                value = row[column_name]
                if value and value.strip():  # Non-empty
                    samples.append(value.strip())
                    if len(samples) >= 3:
                        break
        return samples
