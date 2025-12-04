"""
Core package for GabeDA Analytics.

Provides state management, configuration handling, and system constants.
"""
from __future__ import annotations

from app.lib.gabeda.core import constants
from app.lib.gabeda.core.config import ConfigManager
from app.lib.gabeda.core.context import GabedaContext
from app.lib.gabeda.core.results import (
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
