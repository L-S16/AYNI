"""
Core package for GabeDA Analytics.

Provides state management, configuration handling, and system constants.
"""
from __future__ import annotations

from gabeda.core import constants
from gabeda.core.config import ConfigManager
from gabeda.core.context import GabedaContext
from gabeda.core.results import (
    ExecutionMetrics,
    GroupResult,
    LoadResult,
    ModelOutput,
    OperationResult,
    SaveResult,
)

__all__ = [
    "GabedaContext",
    "ConfigManager",
    "constants",
    "OperationResult",
    "ModelOutput",
    "GroupResult",
    "LoadResult",
    "SaveResult",
    "ExecutionMetrics",
]
