"""
Column Validation Service

Story 4.2 - Dynamic Validation Enhancement
Validates CSV data against selected system column types and returns
confidence scores and expected format information.
"""

import re
from datetime import datetime

from app.schemas.data import ConfidenceLevel, SystemColumn


class ColumnValidator:
    """
    Validates CSV column data against expected system column types.
    Returns confidence scores and format expectations.
    """

    # Expected format descriptions for each system column
    EXPECTED_FORMATS = {
        # Required columns
        SystemColumn.IN_DT: {
            "label": "Fecha de Transacción",
            "format": "DD/MM/YYYY o YYYY-MM-DD (con hora opcional)",
            "example": "15/01/2025 14:30",
            "type": "date",
        },
        SystemColumn.IN_TRANS_ID: {
            "label": "ID de Transacción",
            "format": "Texto o número único",
            "example": "TRX-2025-001",
            "type": "string",
        },
        SystemColumn.IN_PRODUCT_ID: {
            "label": "ID de Producto",
            "format": "Código de producto (texto/número)",
            "example": "SKU-123",
            "type": "string",
        },
        SystemColumn.IN_QUANTITY: {
            "label": "Cantidad",
            "format": "Número entero positivo",
            "example": "5",
            "type": "integer",
        },
        SystemColumn.IN_PRICE_TOTAL: {
            "label": "Precio Total",
            "format": "Número decimal (1.234,56 o 1234.56)",
            "example": "6.172,80",
            "type": "decimal",
        },
        # Optional columns
        SystemColumn.IN_TRANS_TYPE: {
            "label": "Tipo de Transacción",
            "format": "Texto (venta, devolución, etc.)",
            "example": "Venta",
            "type": "string",
        },
        SystemColumn.IN_CUSTOMER_ID: {
            "label": "ID de Cliente",
            "format": "RUT chileno o código de cliente",
            "example": "12.345.678-9",
            "type": "string",
        },
        SystemColumn.IN_DESCRIPTION: {
            "label": "Descripción",
            "format": "Texto libre",
            "example": "Producto de ejemplo",
            "type": "string",
        },
        SystemColumn.IN_CATEGORY: {
            "label": "Categoría",
            "format": "Texto",
            "example": "Electrónica",
            "type": "string",
        },
        SystemColumn.IN_UNIT_TYPE: {
            "label": "Tipo de Unidad",
            "format": "Texto (kg, unidades, litros)",
            "example": "unidades",
            "type": "string",
        },
        SystemColumn.IN_STOCK: {
            "label": "Stock",
            "format": "Número entero",
            "example": "100",
            "type": "integer",
        },
        # Inferable columns
        SystemColumn.IN_COST_UNIT: {
            "label": "Costo Unitario",
            "format": "Número decimal",
            "example": "1.234,56",
            "type": "decimal",
        },
        SystemColumn.IN_COST_TOTAL: {
            "label": "Costo Total",
            "format": "Número decimal",
            "example": "6.172,80",
            "type": "decimal",
        },
        SystemColumn.IN_PRICE_UNIT: {
            "label": "Precio Unitario",
            "format": "Número decimal (1.234,56 o 1234.56)",
            "example": "1.234,56",
            "type": "decimal",
        },
        SystemColumn.IN_DISCOUNT_TOTAL: {
            "label": "Descuento Total",
            "format": "Número decimal",
            "example": "500,00",
            "type": "decimal",
        },
        SystemColumn.IN_COMMISSION_TOTAL: {
            "label": "Comisión Total",
            "format": "Número decimal",
            "example": "250,00",
            "type": "decimal",
        },
        SystemColumn.IN_MARGIN: {
            "label": "Margen",
            "format": "Número decimal o porcentaje",
            "example": "25,5",
            "type": "decimal",
        },
    }

    def validate_column(
        self, system_column: SystemColumn, sample_values: list[str]
    ) -> tuple[ConfidenceLevel | None, str]:
        """
        Validate CSV sample values against expected system column type.

        Args:
            system_column: The system column type selected by user
            sample_values: Sample values from the CSV column

        Returns:
            Tuple of (confidence_level, reason_message)
            confidence_level can be None if validation fails completely
        """
        if not sample_values:
            return None, "Sin datos para validar"

        expected = self.EXPECTED_FORMATS.get(system_column)
        if not expected:
            return ConfidenceLevel.LOW, "Tipo de columna desconocido"

        column_type = expected["type"]

        # Validate based on expected type
        if column_type == "date":
            return self._validate_date_column(sample_values)
        elif column_type == "integer":
            return self._validate_integer_column(sample_values)
        elif column_type == "decimal":
            return self._validate_decimal_column(sample_values)
        else:  # string type
            return self._validate_string_column(sample_values)

    def _validate_date_column(
        self, sample_values: list[str]
    ) -> tuple[ConfidenceLevel | None, str]:
        """Validate date format (with optional timestamp)"""
        valid_count = 0
        total_count = len(sample_values)

        date_patterns = [
            (
                r"\d{2}[-/]\d{2}[-/]\d{4}(\s+\d{1,2}:\d{2}(:\d{2})?)?",
                "DD/MM/YYYY",
            ),  # Chilean with optional time
            (
                r"\d{4}[-/]\d{2}[-/]\d{2}([\sT]\d{1,2}:\d{2}(:\d{2})?)?",
                "YYYY-MM-DD",
            ),  # ISO with optional time
            (
                r"\d{1,2}[-/]\d{1,2}[-/]\d{2,4}(\s+\d{1,2}:\d{2}(:\d{2})?)?",
                "Formato de fecha",
            ),  # Generic with optional time
        ]

        for value in sample_values:
            clean = value.strip()
            for pattern, _ in date_patterns:
                if re.match(pattern, clean):
                    # Try parsing to confirm it's a valid date
                    try:
                        # Try multiple parse formats (with and without time)
                        for fmt in [
                            "%d/%m/%Y %H:%M:%S",  # DD/MM/YYYY HH:MM:SS
                            "%d/%m/%Y %H:%M",  # DD/MM/YYYY HH:MM
                            "%d/%m/%Y",  # DD/MM/YYYY
                            "%Y-%m-%d %H:%M:%S",  # YYYY-MM-DD HH:MM:SS
                            "%Y-%m-%dT%H:%M:%S",  # ISO 8601 with T separator
                            "%Y-%m-%d %H:%M",  # YYYY-MM-DD HH:MM
                            "%Y-%m-%d",  # YYYY-MM-DD
                            "%d-%m-%Y",  # DD-MM-YYYY
                            "%m/%d/%Y",  # MM/DD/YYYY
                        ]:
                            try:
                                datetime.strptime(clean, fmt)
                                valid_count += 1
                                break
                            except ValueError:
                                continue
                        break
                    except Exception:
                        continue

        if valid_count == 0:
            return None, "Error: Los datos no parecen fechas válidas"

        ratio = valid_count / total_count
        if ratio >= 0.8:
            return (
                ConfidenceLevel.HIGH,
                f"Formato de fecha válido ({valid_count}/{total_count} valores)",
            )
        elif ratio >= 0.5:
            return (
                ConfidenceLevel.MEDIUM,
                f"Formato de fecha parcial ({valid_count}/{total_count} valores)",
            )
        else:
            return (
                ConfidenceLevel.LOW,
                f"Advertencia: Solo {valid_count}/{total_count} valores son fechas válidas",
            )

    def _validate_integer_column(
        self, sample_values: list[str]
    ) -> tuple[ConfidenceLevel | None, str]:
        """Validate integer format"""
        valid_count = 0
        total_count = len(sample_values)

        for value in sample_values:
            clean = value.strip().replace(" ", "")
            # Remove currency symbols if present
            clean = clean.replace("$", "").replace("CLP", "").replace("USD", "")

            # Check if it's a valid integer (no decimal point)
            if re.match(r"^\d+$", clean):
                valid_count += 1
            # Allow thousands separators
            elif re.match(r"^\d{1,3}([.,]\d{3})*$", clean):
                # Make sure it doesn't have decimal part
                if "," in clean and clean.split(",")[-1] not in ["00", "0"]:
                    continue  # Has decimal part
                valid_count += 1

        if valid_count == 0:
            return None, "Error: Los datos no son números enteros válidos"

        ratio = valid_count / total_count
        if ratio >= 0.8:
            return (
                ConfidenceLevel.HIGH,
                f"Números enteros válidos ({valid_count}/{total_count})",
            )
        elif ratio >= 0.5:
            return (
                ConfidenceLevel.MEDIUM,
                f"Parcialmente numérico ({valid_count}/{total_count})",
            )
        else:
            return (
                ConfidenceLevel.LOW,
                f"Advertencia: Solo {valid_count}/{total_count} son números válidos",
            )

    def _validate_decimal_column(
        self, sample_values: list[str]
    ) -> tuple[ConfidenceLevel | None, str]:
        """Validate decimal/float format"""
        valid_count = 0
        total_count = len(sample_values)

        for value in sample_values:
            clean = value.strip().replace(" ", "")
            # Remove currency symbols
            clean = clean.replace("$", "").replace("CLP", "").replace("USD", "")

            # Check for Chilean format (1.234,56) or US format (1,234.56) or simple decimals
            if re.match(r"^\d+([.,]\d+)?$", clean):
                valid_count += 1
            elif re.match(r"^\d{1,3}([.,]\d{3})*[.,]\d{1,2}$", clean):
                valid_count += 1

        if valid_count == 0:
            return None, "Error: Los datos no son números decimales válidos"

        ratio = valid_count / total_count
        if ratio >= 0.8:
            return (
                ConfidenceLevel.HIGH,
                f"Números decimales válidos ({valid_count}/{total_count})",
            )
        elif ratio >= 0.5:
            return (
                ConfidenceLevel.MEDIUM,
                f"Parcialmente numérico ({valid_count}/{total_count})",
            )
        else:
            return (
                ConfidenceLevel.LOW,
                f"Advertencia: Solo {valid_count}/{total_count} son números válidos",
            )

    def _validate_string_column(
        self, sample_values: list[str]
    ) -> tuple[ConfidenceLevel | None, str]:
        """Validate string/text format - checks if data looks like other types"""
        non_empty_count = sum(1 for v in sample_values if v and v.strip())

        if non_empty_count == 0:
            return ConfidenceLevel.LOW, "Advertencia: Todos los valores están vacíos"

        # Check if values look like dates (potential mismatch)
        date_like_count = 0
        for value in sample_values:
            clean = value.strip()
            # Check for date patterns
            if re.match(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}", clean):
                date_like_count += 1

        # Check if values look like numbers (potential mismatch)
        number_like_count = 0
        for value in sample_values:
            clean = value.strip().replace(" ", "").replace("$", "").replace("CLP", "")
            # Check for numeric patterns
            if re.match(r"^-?\d+([.,]\d+)*$", clean):
                number_like_count += 1

        # If most values look like dates, warn user
        if date_like_count >= len(sample_values) * 0.7:
            return (
                ConfidenceLevel.LOW,
                f"Advertencia: Los datos parecen fechas ({date_like_count}/{len(sample_values)}). ¿Debería ser 'Fecha de Transacción'?",
            )

        # If most values look like numbers, warn user
        if number_like_count >= len(sample_values) * 0.7:
            return (
                ConfidenceLevel.LOW,
                f"Advertencia: Los datos parecen números ({number_like_count}/{len(sample_values)}). ¿Debería ser un campo numérico?",
            )

        # Otherwise, standard text validation
        ratio = non_empty_count / len(sample_values)
        if ratio >= 0.8:
            return (
                ConfidenceLevel.HIGH,
                f"Datos de texto válidos ({non_empty_count}/{len(sample_values)})",
            )
        else:
            return (
                ConfidenceLevel.MEDIUM,
                f"Algunos valores vacíos ({non_empty_count}/{len(sample_values)})",
            )

    def get_expected_format(self, system_column: SystemColumn) -> dict:
        """Get expected format information for a system column"""
        return self.EXPECTED_FORMATS.get(
            system_column,
            {
                "label": "Desconocido",
                "format": "N/A",
                "example": "N/A",
                "type": "string",
            },
        )
