"""
GabeDA Preprocessing Package

Modules:
- loaders: Data loading from CSV, Excel, DataFrame
- validators: Data validation (columns, quality) - NO date range validation
- transformers: Column mapping and type conversion
- schema: Schema processing coordinator
"""
from __future__ import annotations

from gabeda.preprocessing.loaders import DataLoader
from gabeda.preprocessing.schema import ProcessedSchema, SchemaProcessor
from gabeda.preprocessing.transformers import ColumnMapper, TypeConverter
from gabeda.preprocessing.validators import DataValidator, ValidationResult

__all__ = [
    "DataLoader",
    "DataValidator",
    "ValidationResult",
    "ColumnMapper",
    "TypeConverter",
    "SchemaProcessor",
    "ProcessedSchema",
]
