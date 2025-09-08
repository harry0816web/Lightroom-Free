"""
Parameter definitions for LR-Free processing engine
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional
import numpy as np


@dataclass
class ProcessingParams:
    """Processing parameters container"""
    # Basic adjustments
    exposure: float = 0.0
    contrast: float = 0.0
    gamma: float = 1.0
    
    # White balance
    wb_temp: float = 5200.0
    wb_tint: float = 0.0
    
    # Levels
    blacks: float = 0.0
    whites: float = 0.0
    
    # HSL
    hue: list = None
    saturation: list = None
    luminance: list = None
    
    # Grading
    shadows_hue: float = 0.0
    shadows_sat: float = 0.0
    midtones_hue: float = 0.0
    midtones_sat: float = 0.0
    highlights_hue: float = 0.0
    highlights_sat: float = 0.0
    balance: float = 0.0
    
    # Dehaze
    dehaze_strength: float = 0.0
    
    # Vibrance/Saturation
    vibrance: float = 0.0
    saturation: float = 0.0
    
    def __post_init__(self):
        """Initialize default values for lists"""
        if self.hue is None:
            self.hue = [0.0] * 9
        if self.saturation is None:
            self.saturation = [0.0] * 9
        if self.luminance is None:
            self.luminance = [0.0] * 9


@dataclass
class NodeResult:
    """Result from a single processing node"""
    image: np.ndarray
    processing_time: float
    cache_key: str
    success: bool = True
    error: Optional[str] = None


@dataclass
class GraphResult:
    """Result from the entire processing graph"""
    final_image: np.ndarray
    total_time: float
    node_results: list[NodeResult]
    success: bool = True
    error: Optional[str] = None


@dataclass
class CacheEntry:
    """Cache entry for processed results"""
    image: np.ndarray
    timestamp: float
    params_hash: str
    input_hash: str






