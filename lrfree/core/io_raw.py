"""
RAW file I/O for LR-Free
"""

import numpy as np
from typing import Dict, Any, Optional
import rawpy
from .colour import read_raw_to_acescg


def read_raw_metadata(raw_path: str) -> Dict[str, Any]:
    """
    Read RAW file metadata
    
    Args:
        raw_path: Path to RAW file
        
    Returns:
        Dictionary containing RAW metadata
    """
    with rawpy.imread(raw_path) as raw:
        metadata = {
            "make": raw.metadata.get("make", "Unknown"),
            "model": raw.metadata.get("model", "Unknown"),
            "iso": raw.metadata.get("iso", 0),
            "f_number": raw.metadata.get("f_number", 0.0),
            "exposure_time": raw.metadata.get("exposure_time", 0.0),
            "focal_length": raw.metadata.get("focal_length", 0.0),
            "white_balance": raw.camera_whitebalance.tolist(),
            "black_level": raw.black_level,
            "white_level": raw.white_level,
            "color_matrix": raw.color_matrix.tolist() if hasattr(raw, 'color_matrix') else None,
            "raw_size": raw.raw_image.shape,
            "raw_image_visible": raw.raw_image_visible.shape,
            "color_description": raw.color_description,
            "raw_pattern": raw.raw_pattern.tolist() if hasattr(raw, 'raw_pattern') else None
        }
        
        return metadata


def read_raw_to_acescg_with_metadata(raw_path: str, wb_temp: float = 5200.0, wb_tint: float = 0.0) -> tuple[np.ndarray, Dict[str, Any]]:
    """
    Read RAW file and convert to ACEScg with metadata
    
    Args:
        raw_path: Path to RAW file
        wb_temp: White balance temperature
        wb_tint: White balance tint
        
    Returns:
        Tuple of (image_array, metadata)
    """
    image = read_raw_to_acescg(raw_path, wb_temp, wb_tint)
    metadata = read_raw_metadata(raw_path)
    
    return image, metadata


def get_raw_histogram(raw_path: str) -> Dict[str, np.ndarray]:
    """
    Get RAW histogram data
    
    Args:
        raw_path: Path to RAW file
        
    Returns:
        Dictionary with histogram data for each channel
    """
    with rawpy.imread(raw_path) as raw:
        # Get raw data
        raw_data = raw.raw_image_visible
        
        # Calculate histogram for each channel
        histograms = {}
        for i in range(raw_data.shape[2]):
            histograms[f"channel_{i}"] = np.histogram(raw_data[:, :, i], bins=256, range=(0, 65535))[0]
        
        return histograms


def estimate_white_balance(raw_path: str) -> tuple[float, float]:
    """
    Estimate white balance from RAW file
    
    Args:
        raw_path: Path to RAW file
        
    Returns:
        Tuple of (temperature, tint)
    """
    with rawpy.imread(raw_path) as raw:
        # Use camera's auto white balance as starting point
        wb = raw.camera_whitebalance
        
        # Simple estimation based on channel ratios
        # This is a simplified approach - real implementation would be more sophisticated
        r_g_ratio = wb[0] / wb[1]
        b_g_ratio = wb[2] / wb[1]
        
        # Estimate temperature (very rough approximation)
        temp = 6500.0 * (1.0 / r_g_ratio) ** 0.5
        
        # Estimate tint (very rough approximation)
        tint = (b_g_ratio - 1.0) * 100.0
        
        return float(temp), float(tint)
