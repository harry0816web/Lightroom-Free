"""
Tone Curve processing node
"""

import numpy as np
from typing import Dict, Any, List, Tuple
from scipy.interpolate import interp1d


def tone_curve(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply tone curve adjustment
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'points' parameter (list of [x, y] pairs)
        
    Returns:
        Tone curve adjusted image
    """
    points = params.get('points', [[0, 0], [0.25, 0.23], [0.5, 0.5], [0.75, 0.78], [1, 1]])
    
    # Convert points to numpy arrays
    input_points = np.array([p[0] for p in points])
    output_points = np.array([p[1] for p in points])
    
    # Create interpolation function
    # Use appropriate interpolation based on number of points
    if len(points) < 4:
        # Use linear interpolation for few points
        interp_func = interp1d(input_points, output_points, kind='linear', 
                              bounds_error=False, fill_value='extrapolate')
    else:
        # Use cubic interpolation for smooth curves
        interp_func = interp1d(input_points, output_points, kind='cubic', 
                              bounds_error=False, fill_value='extrapolate')
    
    # Apply tone curve to each channel
    result = img.copy()
    for channel in range(3):
        channel_data = img[:, :, channel]
        result[:, :, channel] = interp_func(channel_data)
    
    return result


def tone_curve_per_channel(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply tone curve adjustment per channel
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing per-channel tone curve points
        
    Returns:
        Tone curve adjusted image
    """
    result = img.copy()
    
    # Apply tone curve to each channel separately
    for channel in range(3):
        channel_name = ['red', 'green', 'blue'][channel]
        points = params.get(f'{channel_name}_points', [[0, 0], [1, 1]])
        
        # Convert points to numpy arrays
        input_points = np.array([p[0] for p in points])
        output_points = np.array([p[1] for p in points])
        
        # Create interpolation function
        interp_func = interp1d(input_points, output_points, kind='cubic',
                              bounds_error=False, fill_value='extrapolate')
        
        # Apply to this channel
        channel_data = img[:, :, channel]
        result[:, :, channel] = interp_func(channel_data)
    
    return result


def tone_curve_luminance(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply tone curve based on luminance
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'points' parameter
        
    Returns:
        Tone curve adjusted image
    """
    from .colour import get_luminance
    
    points = params.get('points', [[0, 0], [0.25, 0.23], [0.5, 0.5], [0.75, 0.78], [1, 1]])
    
    # Convert points to numpy arrays
    input_points = np.array([p[0] for p in points])
    output_points = np.array([p[1] for p in points])
    
    # Create interpolation function
    interp_func = interp1d(input_points, output_points, kind='cubic',
                          bounds_error=False, fill_value='extrapolate')
    
    # Calculate luminance
    luminance = get_luminance(img)
    
    # Apply tone curve to luminance
    luminance_adj = interp_func(luminance)
    
    # Calculate adjustment factor
    adjustment = luminance_adj / (luminance + 1e-8)
    
    # Apply to all channels
    result = img * adjustment
    
    return result


def tone_curve_parametric(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply parametric tone curve
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing parametric curve parameters
        
    Returns:
        Tone curve adjusted image
    """
    # Common parametric curve parameters
    shadows = params.get('shadows', 0.0)  # -100 to 100
    darks = params.get('darks', 0.0)      # -100 to 100
    lights = params.get('lights', 0.0)    # -100 to 100
    highlights = params.get('highlights', 0.0)  # -100 to 100
    
    # Convert to 0-1 range
    shadows_norm = shadows / 100.0
    darks_norm = darks / 100.0
    lights_norm = lights / 100.0
    highlights_norm = highlights / 100.0
    
    # Create parametric curve
    # This is a simplified implementation
    x = np.linspace(0, 1, 256)
    
    # Apply adjustments to different tonal ranges
    y = x.copy()
    
    # Shadows (0-0.25)
    shadow_mask = x <= 0.25
    y[shadow_mask] += shadows_norm * 0.1
    
    # Darks (0.25-0.5)
    dark_mask = (x > 0.25) & (x <= 0.5)
    y[dark_mask] += darks_norm * 0.1
    
    # Lights (0.5-0.75)
    light_mask = (x > 0.5) & (x <= 0.75)
    y[light_mask] += lights_norm * 0.1
    
    # Highlights (0.75-1.0)
    highlight_mask = x > 0.75
    y[highlight_mask] += highlights_norm * 0.1
    
    # Clamp to valid range
    y = np.clip(y, 0.0, 1.0)
    
    # Create interpolation function
    interp_func = interp1d(x, y, kind='linear', bounds_error=False, fill_value='extrapolate')
    
    # Apply to image
    result = img.copy()
    for channel in range(3):
        channel_data = img[:, :, channel]
        result[:, :, channel] = interp_func(channel_data)
    
    return result


def tone_curve_spline(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply tone curve using spline interpolation
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'points' parameter
        
    Returns:
        Tone curve adjusted image
    """
    from scipy.interpolate import UnivariateSpline
    
    points = params.get('points', [[0, 0], [0.25, 0.23], [0.5, 0.5], [0.75, 0.78], [1, 1]])
    
    # Convert points to numpy arrays
    input_points = np.array([p[0] for p in points])
    output_points = np.array([p[1] for p in points])
    
    # Create spline interpolation
    spline = UnivariateSpline(input_points, output_points, s=0, k=3)
    
    # Apply tone curve to each channel
    result = img.copy()
    for channel in range(3):
        channel_data = img[:, :, channel]
        result[:, :, channel] = spline(channel_data)
    
    return result
