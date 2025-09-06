"""
Gamma processing node
"""

import numpy as np
from typing import Dict, Any


def gamma(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply gamma adjustment
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'gamma' parameter
        
    Returns:
        Gamma adjusted image
    """
    gamma = params.get('gamma', 1.0)
    
    # Apply gamma correction
    # For gamma > 1: brightens midtones, darkens highlights
    # For gamma < 1: darkens midtones, brightens highlights
    result = np.power(img, 1.0 / gamma)
    
    return result


def gamma_advanced(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Advanced gamma adjustment with offset and gain
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'gamma', 'offset', and 'gain' parameters
        
    Returns:
        Gamma adjusted image
    """
    gamma = params.get('gamma', 1.0)
    offset = params.get('offset', 0.0)
    gain = params.get('gain', 1.0)
    
    # Apply offset first
    result = img + offset
    
    # Apply gain
    result = result * gain
    
    # Apply gamma correction
    result = np.power(np.clip(result, 0.0, 1.0), 1.0 / gamma)
    
    return result


def gamma_per_channel(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply gamma adjustment per channel
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing per-channel gamma parameters
        
    Returns:
        Gamma adjusted image
    """
    result = img.copy()
    
    # Apply gamma to each channel separately
    for channel in range(3):
        channel_name = ['red', 'green', 'blue'][channel]
        gamma = params.get(f'{channel_name}_gamma', 1.0)
        
        # Apply gamma correction to this channel
        result[:, :, channel] = np.power(result[:, :, channel], 1.0 / gamma)
    
    return result


def gamma_curves(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply gamma using different curve types
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'gamma' and 'curve_type' parameters
        
    Returns:
        Gamma adjusted image
    """
    gamma = params.get('gamma', 1.0)
    curve_type = params.get('curve_type', 'power')  # 'power', 'log', 'exp'
    
    if curve_type == 'power':
        # Standard power curve
        result = np.power(img, 1.0 / gamma)
        
    elif curve_type == 'log':
        # Logarithmic curve
        # More natural for brightening shadows
        result = np.log(1.0 + img * (np.exp(gamma) - 1.0)) / gamma
        
    elif curve_type == 'exp':
        # Exponential curve
        # More natural for darkening highlights
        result = (np.exp(img * gamma) - 1.0) / (np.exp(gamma) - 1.0)
        
    else:
        # Default to power curve
        result = np.power(img, 1.0 / gamma)
    
    return result


def gamma_with_highlights(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply gamma with highlight protection
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'gamma' and 'highlight_protection' parameters
        
    Returns:
        Gamma adjusted image
    """
    gamma = params.get('gamma', 1.0)
    highlight_protection = params.get('highlight_protection', 0.0)
    
    # Apply gamma correction
    result = np.power(img, 1.0 / gamma)
    
    # Apply highlight protection if specified
    if highlight_protection > 0:
        # Protect highlights by reducing the effect of gamma on bright areas
        highlight_mask = img > 0.8
        protection_factor = 1.0 - highlight_protection
        
        # Blend original and gamma-corrected versions
        result = np.where(highlight_mask, 
                         result * protection_factor + img * (1.0 - protection_factor),
                         result)
    
    return result

