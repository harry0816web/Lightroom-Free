"""
LR-Free: A Python-first, non-destructive photo processing engine
"""

__version__ = "0.2.0"
__author__ = "LR-Free Team"

from .engine.graph import ProcessingGraph
from .engine.params import ProcessingParams

__all__ = ["ProcessingGraph", "ProcessingParams"]
