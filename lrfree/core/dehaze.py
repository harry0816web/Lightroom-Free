"""
Dehaze processing node
"""

import numpy as np
from typing import Dict, Any
from scipy import ndimage
from .colour import get_luminance


def dehaze(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply dehaze effect using Dark Channel Prior
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'strength' parameter (0-100)
        
    Returns:
        Dehazed image
    """
    strength = params.get('strength', 0.0) / 100.0
    
    if strength <= 0:
        return img
    
    # Convert to linear RGB for processing
    # (assuming input is already in linear space)
    
    # Calculate dark channel
    dark_channel = get_dark_channel(img)
    
    # Estimate atmospheric light
    atmospheric_light = estimate_atmospheric_light(img, dark_channel)
    
    # Calculate transmission map
    transmission = calculate_transmission(img, atmospheric_light, dark_channel)
    
    # Refine transmission map
    transmission_refined = refine_transmission(transmission)
    
    # Apply dehazing
    result = apply_dehazing(img, transmission_refined, atmospheric_light)
    
    # Blend with original based on strength
    result = img * (1.0 - strength) + result * strength
    
    return result


def get_dark_channel(img: np.ndarray, patch_size: int = 15) -> np.ndarray:
    """
    Calculate dark channel of the image
    
    Args:
        img: Input image
        patch_size: Size of the patch for minimum filtering
        
    Returns:
        Dark channel image
    """
    # Get minimum value across color channels
    min_channel = np.min(img, axis=2)
    
    # Apply minimum filter to get dark channel
    dark_channel = ndimage.minimum_filter(min_channel, size=patch_size)
    
    return dark_channel


def estimate_atmospheric_light(img: np.ndarray, dark_channel: np.ndarray, percentile: float = 0.1) -> np.ndarray:
    """
    Estimate atmospheric light from the image
    
    Args:
        img: Input image
        dark_channel: Dark channel of the image
        percentile: Percentile of brightest pixels to consider
        
    Returns:
        Atmospheric light vector
    """
    # Get the number of pixels to consider
    num_pixels = int(img.shape[0] * img.shape[1] * percentile)
    
    # Flatten the image and dark channel
    img_flat = img.reshape(-1, 3)
    dark_flat = dark_channel.flatten()
    
    # Get indices of brightest pixels in dark channel
    brightest_indices = np.argsort(dark_flat)[-num_pixels:]
    
    # Get corresponding pixels in original image
    brightest_pixels = img_flat[brightest_indices]
    
    # Calculate atmospheric light as the mean of brightest pixels
    atmospheric_light = np.mean(brightest_pixels, axis=0)
    
    return atmospheric_light


def calculate_transmission(img: np.ndarray, atmospheric_light: np.ndarray, dark_channel: np.ndarray, omega: float = 0.95) -> np.ndarray:
    """
    Calculate transmission map
    
    Args:
        img: Input image
        atmospheric_light: Atmospheric light vector
        dark_channel: Dark channel of the image
        omega: Parameter to control dehazing strength
        
    Returns:
        Transmission map
    """
    # Normalize image by atmospheric light
    img_norm = img / (atmospheric_light + 1e-8)
    
    # Calculate dark channel of normalized image
    dark_channel_norm = get_dark_channel(img_norm)
    
    # Calculate transmission
    transmission = 1.0 - omega * dark_channel_norm
    
    # Clamp transmission to valid range
    transmission = np.clip(transmission, 0.1, 1.0)
    
    return transmission


def refine_transmission(transmission: np.ndarray, radius: int = 3) -> np.ndarray:
    """
    Refine transmission map using guided filter or bilateral filter
    
    Args:
        transmission: Raw transmission map
        radius: Filter radius
        
    Returns:
        Refined transmission map
    """
    # Simple Gaussian blur for refinement
    # In a real implementation, you would use guided filter or bilateral filter
    from scipy.ndimage import gaussian_filter
    
    transmission_refined = gaussian_filter(transmission, sigma=radius)
    
    return transmission_refined


def apply_dehazing(img: np.ndarray, transmission: np.ndarray, atmospheric_light: np.ndarray) -> np.ndarray:
    """
    Apply dehazing using transmission map
    
    Args:
        img: Input image
        transmission: Transmission map
        atmospheric_light: Atmospheric light vector
        
    Returns:
        Dehazed image
    """
    # Expand transmission to 3 channels
    transmission_3d = np.stack([transmission] * 3, axis=2)
    
    # Apply dehazing formula
    result = (img - atmospheric_light) / (transmission_3d + 1e-8) + atmospheric_light
    
    # Clamp to valid range
    result = np.clip(result, 0.0, 1.0)
    
    return result


def dehaze_advanced(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Advanced dehaze with more control parameters
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing advanced dehaze parameters
        
    Returns:
        Dehazed image
    """
    strength = params.get('strength', 0.0) / 100.0
    patch_size = params.get('patch_size', 15)
    omega = params.get('omega', 0.95)
    refine_radius = params.get('refine_radius', 3)
    
    if strength <= 0:
        return img
    
    # Calculate dark channel
    dark_channel = get_dark_channel(img, patch_size)
    
    # Estimate atmospheric light
    atmospheric_light = estimate_atmospheric_light(img, dark_channel)
    
    # Calculate transmission map
    transmission = calculate_transmission(img, atmospheric_light, dark_channel, omega)
    
    # Refine transmission map
    transmission_refined = refine_transmission(transmission, refine_radius)
    
    # Apply dehazing
    result = apply_dehazing(img, transmission_refined, atmospheric_light)
    
    # Blend with original based on strength
    result = img * (1.0 - strength) + result * strength
    
    return result


def dehaze_selective(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Selective dehaze that only affects certain areas
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing selective dehaze parameters
        
    Returns:
        Dehazed image
    """
    strength = params.get('strength', 0.0) / 100.0
    threshold = params.get('threshold', 0.5)  # Only dehaze areas above this threshold
    
    if strength <= 0:
        return img
    
    # Calculate dark channel
    dark_channel = get_dark_channel(img)
    
    # Create mask for areas that need dehazing
    dehaze_mask = dark_channel > threshold
    
    if not np.any(dehaze_mask):
        return img
    
    # Apply dehaze only to selected areas
    result = img.copy()
    
    # Estimate atmospheric light from selected areas
    atmospheric_light = estimate_atmospheric_light(img, dark_channel)
    
    # Calculate transmission map
    transmission = calculate_transmission(img, atmospheric_light, dark_channel)
    
    # Refine transmission map
    transmission_refined = refine_transmission(transmission)
    
    # Apply dehazing
    dehazed = apply_dehazing(img, transmission_refined, atmospheric_light)
    
    # Apply only to masked areas
    result[dehaze_mask] = img[dehaze_mask] * (1.0 - strength) + dehazed[dehaze_mask] * strength
    
    return result

