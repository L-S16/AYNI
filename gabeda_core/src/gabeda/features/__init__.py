"""
GabeDA Features Package

Modules:
- detector: Feature type detection (aggregation keywords)
- store: Feature storage and filesystem loading
- resolver: Dependency resolution (DFS algorithm)
- analyzer: Feature analysis and execution preparation
"""
from __future__ import annotations

from gabeda.features.analyzer import FeatureAnalyzer
from gabeda.features.detector import FeatureTypeDetector
from gabeda.features.resolver import DependencyResolver
from gabeda.features.store import FeatureStore

__all__ = [
    "FeatureTypeDetector",
    "FeatureStore",
    "DependencyResolver",
    "FeatureAnalyzer",
]
