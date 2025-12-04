"""
GabeDA Features Package

Modules:
- detector: Feature type detection (aggregation keywords)
- store: Feature storage and filesystem loading
- resolver: Dependency resolution (DFS algorithm)
- analyzer: Feature analysis and execution preparation
"""
from __future__ import annotations

from app.lib.gabeda.features.analyzer import FeatureAnalyzer
from app.lib.gabeda.features.detector import FeatureTypeDetector
from app.lib.gabeda.features.resolver import DependencyResolver
from app.lib.gabeda.features.store import FeatureStore

__all__ = [
    "FeatureTypeDetector",
    "FeatureStore",
    "DependencyResolver",
    "FeatureAnalyzer",
]
