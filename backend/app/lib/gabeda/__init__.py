"""
GabeDA Core - Analytics Calculation Engine

A powerful analytics engine for feature processing and model execution
with intelligent 4-case logic for single-loop data processing.

Main Components:
- core: State management, configuration, and constants
- execution: Orchestration and calculation engine
- export: Excel export with formatting
- features: Feature analysis and detection
- preprocessing: Data preprocessing utilities
- utils: Logger and helper functions

Example Usage:
    from app.lib.gabeda.core import GabedaContext, ConfigManager
    from app.lib.gabeda.execution import ExecutionOrchestrator

    config_manager = ConfigManager(user_config={...})
    context = GabedaContext(config_manager=config_manager)
    orchestrator = ExecutionOrchestrator(context)
    results = orchestrator.execute_all()
"""
from __future__ import annotations

__version__ = "0.1.0"
__author__ = "Gabe C"
__email__ = "carcamo.gabriel@gmail.com"

# Core exports
from app.lib.gabeda.core import (
    ConfigManager,
    ExecutionMetrics,
    GabedaContext,
    GroupResult,
    LoadResult,
    ModelOutput,
    OperationResult,
    SaveResult,
    constants,
)

# Execution exports
from app.lib.gabeda.execution import (
    ExecutionOrchestrator,
    ExternalDataManager,
    FeatureCalculator,
    GroupByProcessor,
    ModelExecutor,
)

# Export utilities
from app.lib.gabeda.export import ExcelExporter

# Features
from app.lib.gabeda.features import (
    DependencyResolver,
    FeatureAnalyzer,
    FeatureStore,
    FeatureTypeDetector,
)

__all__ = [
    # Version info
    "__version__",
    # Core
    "GabedaContext",
    "ConfigManager",
    "constants",
    "OperationResult",
    "ModelOutput",
    "GroupResult",
    "LoadResult",
    "SaveResult",
    "ExecutionMetrics",
    # Execution
    "ExecutionOrchestrator",
    "ModelExecutor",
    "FeatureCalculator",
    "GroupByProcessor",
    "ExternalDataManager",
    # Export
    "ExcelExporter",
    # Features
    "FeatureAnalyzer",
    "FeatureTypeDetector",
    "FeatureStore",
    "DependencyResolver",
]
