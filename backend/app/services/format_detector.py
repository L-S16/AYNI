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
