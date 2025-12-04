"""
Format Detection Service

Story 4.2 - Task 7.4
Detects number and date formats from CSV sample data (AC#7)
"""

import re
from datetime import datetime

from app.schemas.data import ConfidenceLevel


class FormatDetector:
    """
    Detects number and date formats in CSV data.
    Story 4.2 - Task 7.4 (AC#7)
    """

    def detect_number_format(
        self, sample_values: list[str]
    ) -> tuple[str, ConfidenceLevel]:
        """
        Detect Chilean vs US number format from sample numeric values.

        Chilean format: 1.234,56 (period thousands, comma decimal)
        US format: 1,234.56 (comma thousands, period decimal)

        Args:
            sample_values: List of string values from numeric columns

        Returns:
            Tuple of (format_name, confidence) where format is 'chilean' or 'us'
        """
        chilean_count = 0
        us_count = 0
        total_count = 0

        for value in sample_values:
            if not value or len(value) < 3:
                continue

            # Clean value (remove currency symbols, spaces)
            clean = value.strip().replace("$", "").replace(" ", "")

            # Pattern: Chilean uses period before comma (1.234,56)
            chilean_pattern = re.search(r"\d{1,3}(\.\d{3})+,\d{1,2}", clean)
            if chilean_pattern:
                chilean_count += 1
                total_count += 1
                continue

            # Pattern: US uses comma before period (1,234.56)
            us_pattern = re.search(r"\d{1,3}(,\d{3})+\.\d{1,2}", clean)
            if us_pattern:
                us_count += 1
                total_count += 1
                continue

            # Simple case: Just one separator
            if "," in clean and "." not in clean:
                # Could be decimal comma (Chilean) or thousands comma (US)
                # If comma has 2 digits after, likely Chilean decimal
                if re.search(r",\d{2}$", clean):
                    chilean_count += 1
                    total_count += 1
            elif "." in clean and "," not in clean:
                # Could be decimal period (US) or thousands period (Chilean)
                # If period has 2 digits after, likely US decimal
                if re.search(r"\.\d{2}$", clean):
                    us_count += 1
                    total_count += 1

        # Determine format based on counts
        if total_count == 0:
            return "us", ConfidenceLevel.LOW  # Default to US if no patterns found

        chilean_ratio = chilean_count / total_count
        us_ratio = us_count / total_count

        if chilean_ratio > 0.7:
            return "chilean", ConfidenceLevel.HIGH
        elif chilean_ratio > 0.5:
            return "chilean", ConfidenceLevel.MEDIUM
        elif us_ratio > 0.7:
            return "us", ConfidenceLevel.HIGH
        elif us_ratio > 0.5:
            return "us", ConfidenceLevel.MEDIUM
        else:
            return "us", ConfidenceLevel.LOW  # Default to US if ambiguous

    def detect_date_format(
        self, sample_values: list[str]
    ) -> tuple[str, ConfidenceLevel]:
        """
        Detect date format from sample date values.

        Supported formats:
        - DD/MM/YYYY (Chilean standard)
        - YYYY-MM-DD (ISO 8601)
        - MM/DD/YYYY (US standard)

        Args:
            sample_values: List of string values from date columns

        Returns:
            Tuple of (format_name, confidence)
        """
        dd_mm_yyyy_count = 0
        yyyy_mm_dd_count = 0
        mm_dd_yyyy_count = 0
        total_count = 0

        for value in sample_values:
            if not value or len(value) < 8:
                continue

            clean = value.strip()

            # Try parsing with different formats
            # YYYY-MM-DD (ISO) - Most unambiguous
            if re.match(r"\d{4}[-/]\d{2}[-/]\d{2}", clean):
                try:
                    datetime.strptime(clean[:10].replace("/", "-"), "%Y-%m-%d")
                    yyyy_mm_dd_count += 1
                    total_count += 1
                    continue
                except ValueError:
                    pass

            # DD/MM/YYYY or MM/DD/YYYY - Need heuristics
            if re.match(r"\d{2}[-/]\d{2}[-/]\d{4}", clean):
                parts = re.split(r"[-/]", clean)
                if len(parts) >= 3:
                    first = int(parts[0])
                    second = int(parts[1])

                    # If first > 12, must be DD/MM/YYYY (Chilean)
                    if first > 12:
                        dd_mm_yyyy_count += 1
                        total_count += 1
                    # If second > 12, must be MM/DD/YYYY (US)
                    elif second > 12:
                        mm_dd_yyyy_count += 1
                        total_count += 1
                    # Ambiguous - use regional default (Chilean)
                    else:
                        dd_mm_yyyy_count += 1
                        total_count += 1

        # Determine format based on counts
        if total_count == 0:
            return "DD/MM/YYYY", ConfidenceLevel.LOW  # Default to Chilean

        # Calculate ratios
        if dd_mm_yyyy_count > max(yyyy_mm_dd_count, mm_dd_yyyy_count):
            confidence = (
                ConfidenceLevel.HIGH
                if dd_mm_yyyy_count / total_count > 0.7
                else ConfidenceLevel.MEDIUM
            )
            return "DD/MM/YYYY", confidence
        elif yyyy_mm_dd_count > max(dd_mm_yyyy_count, mm_dd_yyyy_count):
            confidence = (
                ConfidenceLevel.HIGH
                if yyyy_mm_dd_count / total_count > 0.7
                else ConfidenceLevel.MEDIUM
            )
            return "YYYY-MM-DD", confidence
        elif mm_dd_yyyy_count > max(dd_mm_yyyy_count, yyyy_mm_dd_count):
            confidence = (
                ConfidenceLevel.HIGH
                if mm_dd_yyyy_count / total_count > 0.7
                else ConfidenceLevel.MEDIUM
            )
            return "MM/DD/YYYY", confidence
        else:
            return "DD/MM/YYYY", ConfidenceLevel.LOW  # Default to Chilean

    def parse_chilean_number(self, value: str) -> float:
        """
        Parse Chilean number format to float.

        Chilean format: 1.234,56 (period thousands, comma decimal)
        Also handles percentages: 12,5% → 0.125

        Args:
            value: String value in Chilean format

        Returns:
            Parsed float value

        Raises:
            ValueError: If value cannot be parsed
        """
        if not value:
            raise ValueError("Empty value")

        # Clean value
        clean = value.strip().replace("$", "").replace(" ", "")

        # Handle percentage
        is_percentage = clean.endswith("%")
        if is_percentage:
            clean = clean[:-1]

        # Replace period (thousands) with empty string
        # Replace comma (decimal) with period
        clean = clean.replace(".", "").replace(",", ".")

        try:
            result = float(clean)
            return result / 100 if is_percentage else result
        except ValueError as e:
            raise ValueError(f"Cannot parse Chilean number: {value}") from e

    def parse_us_number(self, value: str) -> float:
        """
        Parse US number format to float.

        US format: 1,234.56 (comma thousands, period decimal)
        Also handles percentages: 12.5% → 0.125

        Args:
            value: String value in US format

        Returns:
            Parsed float value

        Raises:
            ValueError: If value cannot be parsed
        """
        if not value:
            raise ValueError("Empty value")

        # Clean value
        clean = value.strip().replace("$", "").replace(" ", "")

        # Handle percentage
        is_percentage = clean.endswith("%")
        if is_percentage:
            clean = clean[:-1]

        # Remove comma (thousands separator)
        clean = clean.replace(",", "")

        try:
            result = float(clean)
            return result / 100 if is_percentage else result
        except ValueError as e:
            raise ValueError(f"Cannot parse US number: {value}") from e

    def parse_date(self, value: str, format: str) -> datetime:
        """
        Parse date string using specified format.

        Supported formats:
        - DD/MM/YYYY (Chilean standard)
        - YYYY-MM-DD (ISO 8601)
        - MM/DD/YYYY (US standard)

        Also handles datetime values with time component (HH:MM or HH:MM:SS).

        Args:
            value: Date string (optionally with time component)
            format: Format string ('DD/MM/YYYY', 'YYYY-MM-DD', 'MM/DD/YYYY')

        Returns:
            Parsed datetime object

        Raises:
            ValueError: If date cannot be parsed
        """
        if not value:
            raise ValueError("Empty value")

        clean = value.strip()

        # Base format patterns (date only)
        format_patterns = {
            "DD/MM/YYYY": "%d/%m/%Y",
            "YYYY-MM-DD": "%Y-%m-%d",
            "MM/DD/YYYY": "%m/%d/%Y",
        }

        pattern = format_patterns.get(format)
        if not pattern:
            raise ValueError(f"Unknown date format: {format}")

        # Try patterns in order: with seconds, with minutes, date only
        patterns_to_try = [
            f"{pattern} %H:%M:%S",  # DD/MM/YYYY HH:MM:SS
            f"{pattern} %H:%M",  # DD/MM/YYYY HH:MM
            pattern,  # DD/MM/YYYY (date only)
        ]

        for p in patterns_to_try:
            try:
                return datetime.strptime(clean, p)
            except ValueError:
                continue

        raise ValueError(f"Cannot parse date '{value}' with format {format}")

    def detect_mixed_formats(
        self, sample_values: list[str], column_name: str
    ) -> dict | None:
        """
        Detect inconsistent formats within a column.

        Args:
            sample_values: List of string values from a column
            column_name: Name of the column being analyzed

        Returns:
            Warning dict with type, column, rows, message if mixed formats detected,
            None if formats are consistent
        """
        chilean_rows = []
        us_rows = []

        for idx, value in enumerate(sample_values, start=1):
            if not value or len(value) < 3:
                continue

            clean = value.strip().replace("$", "").replace(" ", "")

            # Check for Chilean pattern (1.234,56)
            if re.search(r"\d{1,3}(\.\d{3})+,\d{1,2}", clean):
                chilean_rows.append(idx)
            # Check for US pattern (1,234.56)
            elif re.search(r"\d{1,3}(,\d{3})+\.\d{1,2}", clean):
                us_rows.append(idx)

        # If both patterns found, it's a mixed format
        if chilean_rows and us_rows:
            return {
                "type": "mixed_format",
                "column": column_name,
                "rows": chilean_rows[:5] + us_rows[:5],  # First 5 of each
                "message": f"Inconsistent number formats detected in column '{column_name}'",
            }

        return None
