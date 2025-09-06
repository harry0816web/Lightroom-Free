"""
Three-Way Color Grading processing node
"""

import numpy as np
from typing import Dict, Any
from .colour import get_luminance, rgb_to_oklab, oklab_to_rgb


def three_way_grading(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply three-way color grading (shadows, midtones, highlights)
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing grading parameters
        
    Returns:
        Color graded image
    """
    shadows = params.get('shadows', {'hue': 0, 'sat': 0})
    midtones = params.get('midtones', {'hue': 0, 'sat': 0})
    highlights = params.get('highlights', {'hue': 0, 'sat': 0})
    balance = params.get('balance', 0.0)  # -100 to 100
    
    # Convert to OKLab for better color manipulation
    oklab = rgb_to_oklab(img)
    
    # Calculate luminance for masking
    luminance = get_luminance(img)
    
    # Create masks for shadows, midtones, and highlights
    shadow_mask = luminance < 0.3
    midtone_mask = (luminance >= 0.3) & (luminance < 0.7)
    highlight_mask = luminance >= 0.7
    
    # Apply shadow grading
    if np.any(shadow_mask):
        shadow_hue = shadows.get('hue', 0) / 360.0
        shadow_sat = shadows.get('sat', 0) / 100.0
        
        # Apply hue shift
        oklab[shadow_mask, 1] += shadow_hue * 0.1
        oklab[shadow_mask, 2] += shadow_hue * 0.1
        
        # Apply saturation
        oklab[shadow_mask, 1] *= (1.0 + shadow_sat)
        oklab[shadow_mask, 2] *= (1.0 + shadow_sat)
    
    # Apply midtone grading
    if np.any(midtone_mask):
        midtone_hue = midtones.get('hue', 0) / 360.0
        midtone_sat = midtones.get('sat', 0) / 100.0
        
        # Apply hue shift
        oklab[midtone_mask, 1] += midtone_hue * 0.1
        oklab[midtone_mask, 2] += midtone_hue * 0.1
        
        # Apply saturation
        oklab[midtone_mask, 1] *= (1.0 + midtone_sat)
        oklab[midtone_mask, 2] *= (1.0 + midtone_sat)
    
    # Apply highlight grading
    if np.any(highlight_mask):
        highlight_hue = highlights.get('hue', 0) / 360.0
        highlight_sat = highlights.get('sat', 0) / 100.0
        
        # Apply hue shift
        oklab[highlight_mask, 1] += highlight_hue * 0.1
        oklab[highlight_mask, 2] += highlight_hue * 0.1
        
        # Apply saturation
        oklab[highlight_mask, 1] *= (1.0 + highlight_sat)
        oklab[highlight_mask, 2] *= (1.0 + highlight_sat)
    
    # Apply balance adjustment
    if balance != 0:
        balance_factor = balance / 100.0
        
        # Adjust the transition between shadows and highlights
        # Positive balance shifts towards highlights, negative towards shadows
        transition_mask = (luminance >= 0.2) & (luminance < 0.8)
        if np.any(transition_mask):
            # Create smooth transition based on balance
            transition_strength = np.abs(luminance - 0.5) * 2.0  # 0 at 0.5, 1 at 0 and 1
            if balance > 0:
                # Shift towards highlights
                transition_strength = 1.0 - transition_strength
            else:
                # Shift towards shadows
                transition_strength = transition_strength
            
            # Apply balance adjustment
            oklab[transition_mask, 1] *= (1.0 + balance_factor * transition_strength * 0.1)
            oklab[transition_mask, 2] *= (1.0 + balance_factor * transition_strength * 0.1)
    
    # Convert back to RGB
    result = oklab_to_rgb(oklab)
    
    # Ensure float32 output
    return result.astype(np.float32)


def three_way_grading_advanced(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Advanced three-way color grading with more control
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing advanced grading parameters
        
    Returns:
        Color graded image
    """
    shadows = params.get('shadows', {'hue': 0, 'sat': 0, 'lum': 0})
    midtones = params.get('midtones', {'hue': 0, 'sat': 0, 'lum': 0})
    highlights = params.get('highlights', {'hue': 0, 'sat': 0, 'lum': 0})
    balance = params.get('balance', 0.0)
    shadow_range = params.get('shadow_range', 0.3)
    highlight_range = params.get('highlight_range', 0.7)
    
    # Convert to OKLab
    oklab = rgb_to_oklab(img)
    
    # Calculate luminance
    luminance = get_luminance(img)
    
    # Create masks with adjustable ranges
    shadow_mask = luminance < shadow_range
    midtone_mask = (luminance >= shadow_range) & (luminance < highlight_range)
    highlight_mask = luminance >= highlight_range
    
    # Apply shadow grading
    if np.any(shadow_mask):
        shadow_hue = shadows.get('hue', 0) / 360.0
        shadow_sat = shadows.get('sat', 0) / 100.0
        shadow_lum = shadows.get('lum', 0) / 100.0
        
        # Apply hue shift
        oklab[shadow_mask, 1] += shadow_hue * 0.1
        oklab[shadow_mask, 2] += shadow_hue * 0.1
        
        # Apply saturation
        oklab[shadow_mask, 1] *= (1.0 + shadow_sat)
        oklab[shadow_mask, 2] *= (1.0 + shadow_sat)
        
        # Apply luminance
        oklab[shadow_mask, 0] *= (1.0 + shadow_lum)
    
    # Apply midtone grading
    if np.any(midtone_mask):
        midtone_hue = midtones.get('hue', 0) / 360.0
        midtone_sat = midtones.get('sat', 0) / 100.0
        midtone_lum = midtones.get('lum', 0) / 100.0
        
        # Apply hue shift
        oklab[midtone_mask, 1] += midtone_hue * 0.1
        oklab[midtone_mask, 2] += midtone_hue * 0.1
        
        # Apply saturation
        oklab[midtone_mask, 1] *= (1.0 + midtone_sat)
        oklab[midtone_mask, 2] *= (1.0 + midtone_sat)
        
        # Apply luminance
        oklab[midtone_mask, 0] *= (1.0 + midtone_lum)
    
    # Apply highlight grading
    if np.any(highlight_mask):
        highlight_hue = highlights.get('hue', 0) / 360.0
        highlight_sat = highlights.get('sat', 0) / 100.0
        highlight_lum = highlights.get('lum', 0) / 100.0
        
        # Apply hue shift
        oklab[highlight_mask, 1] += highlight_hue * 0.1
        oklab[highlight_mask, 2] += highlight_hue * 0.1
        
        # Apply saturation
        oklab[highlight_mask, 1] *= (1.0 + highlight_sat)
        oklab[highlight_mask, 2] *= (1.0 + highlight_sat)
        
        # Apply luminance
        oklab[highlight_mask, 0] *= (1.0 + highlight_lum)
    
    # Apply balance adjustment
    if balance != 0:
        balance_factor = balance / 100.0
        
        # Create smooth transition
        transition_mask = (luminance >= 0.1) & (luminance < 0.9)
        if np.any(transition_mask):
            # Create smooth transition based on balance
            transition_strength = np.abs(luminance - 0.5) * 2.0
            if balance > 0:
                transition_strength = 1.0 - transition_strength
            else:
                transition_strength = transition_strength
            
            # Apply balance adjustment
            oklab[transition_mask, 1] *= (1.0 + balance_factor * transition_strength * 0.1)
            oklab[transition_mask, 2] *= (1.0 + balance_factor * transition_strength * 0.1)
    
    # Convert back to RGB
    result = oklab_to_rgb(oklab)
    
    # Ensure float32 output
    return result.astype(np.float32)


def three_way_grading_curves(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Three-way color grading using curve-based masks
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing curve-based grading parameters
        
    Returns:
        Color graded image
    """
    shadows = params.get('shadows', {'hue': 0, 'sat': 0})
    midtones = params.get('midtones', {'hue': 0, 'sat': 0})
    highlights = params.get('highlights', {'hue': 0, 'sat': 0})
    shadow_curve = params.get('shadow_curve', 0.5)  # 0-1, controls shadow transition
    highlight_curve = params.get('highlight_curve', 0.5)  # 0-1, controls highlight transition
    
    # Convert to OKLab
    oklab = rgb_to_oklab(img)
    
    # Calculate luminance
    luminance = get_luminance(img)
    
    # Create curve-based masks
    # Shadow mask with curve control
    shadow_mask = np.power(luminance, shadow_curve) < 0.3
    
    # Highlight mask with curve control
    highlight_mask = np.power(luminance, highlight_curve) > 0.7
    
    # Midtone mask (inverse of shadows and highlights)
    midtone_mask = ~(shadow_mask | highlight_mask)
    
    # Apply grading with curve-based masks
    if np.any(shadow_mask):
        shadow_hue = shadows.get('hue', 0) / 360.0
        shadow_sat = shadows.get('sat', 0) / 100.0
        
        oklab[shadow_mask, 1] += shadow_hue * 0.1
        oklab[shadow_mask, 2] += shadow_hue * 0.1
        oklab[shadow_mask, 1] *= (1.0 + shadow_sat)
        oklab[shadow_mask, 2] *= (1.0 + shadow_sat)
    
    if np.any(midtone_mask):
        midtone_hue = midtones.get('hue', 0) / 360.0
        midtone_sat = midtones.get('sat', 0) / 100.0
        
        oklab[midtone_mask, 1] += midtone_hue * 0.1
        oklab[midtone_mask, 2] += midtone_hue * 0.1
        oklab[midtone_mask, 1] *= (1.0 + midtone_sat)
        oklab[midtone_mask, 2] *= (1.0 + midtone_sat)
    
    if np.any(highlight_mask):
        highlight_hue = highlights.get('hue', 0) / 360.0
        highlight_sat = highlights.get('sat', 0) / 100.0
        
        oklab[highlight_mask, 1] += highlight_hue * 0.1
        oklab[highlight_mask, 2] += highlight_hue * 0.1
        oklab[highlight_mask, 1] *= (1.0 + highlight_sat)
        oklab[highlight_mask, 2] *= (1.0 + highlight_sat)
    
    # Convert back to RGB
    result = oklab_to_rgb(oklab)
    
    # Ensure float32 output
    return result.astype(np.float32)
