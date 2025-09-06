"""
HSL/Color Mixer processing node
"""

import numpy as np
from typing import Dict, Any, List
from .colour import rgb_to_oklab, oklab_to_rgb


def hsl_mixer(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply HSL color mixer adjustments
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing HSL parameters
        
    Returns:
        HSL adjusted image
    """
    mode = params.get('mode', 'oklab')  # 'oklab' or 'hsv'
    hue = params.get('hue', [0] * 9)    # 9 color bins
    sat = params.get('sat', [0] * 9)    # 9 color bins
    lum = params.get('lum', [0] * 9)    # 9 color bins
    
    if mode == 'oklab':
        return hsl_mixer_oklab(img, hue, sat, lum)
    else:
        return hsl_mixer_hsv(img, hue, sat, lum)


def hsl_mixer_oklab(img: np.ndarray, hue: List[float], sat: List[float], lum: List[float]) -> np.ndarray:
    """
    Apply HSL mixer using OKLab color space
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        hue: Hue adjustments for 9 color bins
        sat: Saturation adjustments for 9 color bins
        lum: Luminance adjustments for 9 color bins
        
    Returns:
        HSL adjusted image
    """
    # Convert to OKLab
    oklab = rgb_to_oklab(img)
    
    # Define color ranges for 9 bins
    # This is a simplified mapping - real implementation would be more sophisticated
    color_ranges = [
        (0, 20),      # Red
        (20, 40),     # Orange
        (40, 60),     # Yellow
        (60, 80),     # Green
        (80, 100),    # Cyan
        (100, 120),   # Blue
        (120, 140),   # Purple
        (140, 160),   # Magenta
        (160, 180)    # Pink
    ]
    
    # Convert hue to degrees
    hue_degrees = oklab[:, :, 1] * 180.0  # a* channel represents green-red
    sat_channel = oklab[:, :, 2]          # b* channel represents blue-yellow
    
    # Apply adjustments for each color bin
    for i, (hue_min, hue_max) in enumerate(color_ranges):
        # Create mask for this color range
        if i < 8:  # First 8 bins
            mask = (hue_degrees >= hue_min) & (hue_degrees < hue_max)
        else:  # Last bin wraps around
            mask = (hue_degrees >= hue_min) | (hue_degrees < 20)
        
        if np.any(mask):
            # Apply hue adjustment
            hue_adj = hue[i] / 100.0
            oklab[mask, 1] += hue_adj * 0.1
            
            # Apply saturation adjustment
            sat_adj = sat[i] / 100.0
            oklab[mask, 2] *= (1.0 + sat_adj)
            
            # Apply luminance adjustment
            lum_adj = lum[i] / 100.0
            oklab[mask, 0] *= (1.0 + lum_adj)
    
    # Convert back to RGB
    result = oklab_to_rgb(oklab)
    
    # Ensure float32 output
    return result.astype(np.float32)


def hsl_mixer_hsv(img: np.ndarray, hue: List[float], sat: List[float], lum: List[float]) -> np.ndarray:
    """
    Apply HSL mixer using HSV color space
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        hue: Hue adjustments for 9 color bins
        sat: Saturation adjustments for 9 color bins
        lum: Luminance adjustments for 9 color bins
        
    Returns:
        HSL adjusted image
    """
    # Convert to HSV
    hsv = rgb_to_hsv(img)
    
    # Define color ranges for 9 bins
    color_ranges = [
        (0, 20),      # Red
        (20, 40),     # Orange
        (40, 60),     # Yellow
        (60, 80),     # Green
        (80, 100),    # Cyan
        (100, 120),   # Blue
        (120, 140),   # Purple
        (140, 160),   # Magenta
        (160, 180)    # Pink
    ]
    
    # Apply adjustments for each color bin
    for i, (hue_min, hue_max) in enumerate(color_ranges):
        # Create mask for this color range
        if i < 8:  # First 8 bins
            mask = (hsv[:, :, 0] >= hue_min) & (hsv[:, :, 0] < hue_max)
        else:  # Last bin wraps around
            mask = (hsv[:, :, 0] >= hue_min) | (hsv[:, :, 0] < 20)
        
        if np.any(mask):
            # Apply hue adjustment
            hue_adj = hue[i] / 100.0
            hsv[mask, 0] = (hsv[mask, 0] + hue_adj * 10.0) % 360.0
            
            # Apply saturation adjustment
            sat_adj = sat[i] / 100.0
            hsv[mask, 1] = np.clip(hsv[mask, 1] * (1.0 + sat_adj), 0.0, 1.0)
            
            # Apply luminance adjustment
            lum_adj = lum[i] / 100.0
            hsv[mask, 2] = np.clip(hsv[mask, 2] * (1.0 + lum_adj), 0.0, 1.0)
    
    # Convert back to RGB
    result = hsv_to_rgb(hsv)
    
    # Ensure float32 output
    return result.astype(np.float32)


def rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    """Convert RGB to HSV"""
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    
    # Find max and min values
    max_val = np.maximum(np.maximum(r, g), b)
    min_val = np.minimum(np.minimum(r, g), b)
    delta = max_val - min_val
    
    # Initialize HSV
    hsv = np.zeros_like(rgb)
    
    # Value (brightness)
    hsv[:, :, 2] = max_val
    
    # Saturation
    hsv[:, :, 1] = np.where(max_val > 0, delta / max_val, 0)
    
    # Hue
    hue = np.zeros_like(delta)
    hue = np.where(delta > 0, 
                   np.where(max_val == r, ((g - b) / delta) % 6, 
                           np.where(max_val == g, (b - r) / delta + 2,
                                   (r - g) / delta + 4)), 0)
    hsv[:, :, 0] = hue * 60.0
    
    return hsv


def hsv_to_rgb(hsv: np.ndarray) -> np.ndarray:
    """Convert HSV to RGB"""
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    
    # Normalize hue to 0-1
    h = h / 360.0
    
    # Calculate chroma
    c = v * s
    
    # Calculate intermediate values
    x = c * (1 - np.abs((h * 6) % 2 - 1))
    m = v - c
    
    # Calculate RGB based on hue sector
    rgb = np.zeros_like(hsv)
    
    # Red sector
    mask1 = (h >= 0) & (h < 1/6)
    rgb[mask1, 0] = c[mask1]
    rgb[mask1, 1] = x[mask1]
    rgb[mask1, 2] = 0
    
    # Yellow sector
    mask2 = (h >= 1/6) & (h < 2/6)
    rgb[mask2, 0] = x[mask2]
    rgb[mask2, 1] = c[mask2]
    rgb[mask2, 2] = 0
    
    # Green sector
    mask3 = (h >= 2/6) & (h < 3/6)
    rgb[mask3, 0] = 0
    rgb[mask3, 1] = c[mask3]
    rgb[mask3, 2] = x[mask3]
    
    # Cyan sector
    mask4 = (h >= 3/6) & (h < 4/6)
    rgb[mask4, 0] = 0
    rgb[mask4, 1] = x[mask4]
    rgb[mask4, 2] = c[mask4]
    
    # Blue sector
    mask5 = (h >= 4/6) & (h < 5/6)
    rgb[mask5, 0] = x[mask5]
    rgb[mask5, 1] = 0
    rgb[mask5, 2] = c[mask5]
    
    # Magenta sector
    mask6 = (h >= 5/6) & (h < 1)
    rgb[mask6, 0] = c[mask6]
    rgb[mask6, 1] = 0
    rgb[mask6, 2] = x[mask6]
    
    # Add offset
    rgb += m[:, :, np.newaxis]
    
    return rgb
