"""
Levels processing node
"""

import numpy as np
from typing import Dict, Any
from .colour import get_luminance


def levels(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply levels adjustment (blacks and whites)
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'blacks' and 'whites' parameters
        
    Returns:
        Levels adjusted image
    """
    blacks = params.get('blacks', 0.0)  # -100 to 100
    whites = params.get('whites', 0.0)  # -100 to 100
    
    # Convert to 0-1 range
    blacks_norm = blacks / 100.0
    whites_norm = whites / 100.0
    
    # Calculate input and output levels
    input_black = 0.0 + blacks_norm
    input_white = 1.0 - whites_norm
    output_black = 0.0
    output_white = 1.0
    
    # Ensure input_white > input_black
    if input_white <= input_black:
        input_white = input_black + 0.001
    
    # Apply levels adjustment
    result = np.clip((img - input_black) / (input_white - input_black), 0.0, 1.0)
    result = result * (output_white - output_black) + output_black
    
    return result


def levels_per_channel(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply levels adjustment per channel
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing per-channel level parameters
        
    Returns:
        Levels adjusted image
    """
    result = img.copy()
    
    # Apply levels to each channel separately
    for channel in range(3):
        channel_name = ['red', 'green', 'blue'][channel]
        blacks = params.get(f'{channel_name}_blacks', 0.0)
        whites = params.get(f'{channel_name}_whites', 0.0)
        
        # Convert to 0-1 range
        blacks_norm = blacks / 100.0
        whites_norm = whites / 100.0
        
        # Calculate input and output levels
        input_black = 0.0 + blacks_norm
        input_white = 1.0 - whites_norm
        output_black = 0.0
        output_white = 1.0
        
        # Ensure input_white > input_black
        if input_white <= input_black:
            input_white = input_black + 0.001
        
        # Apply levels adjustment to this channel
        channel_data = result[:, :, channel]
        channel_data = np.clip((channel_data - input_black) / (input_white - input_black), 0.0, 1.0)
        channel_data = channel_data * (output_white - output_black) + output_black
        result[:, :, channel] = channel_data
    
    return result


def levels_luminance(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply levels adjustment based on luminance
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing 'blacks' and 'whites' parameters
        
    Returns:
        Levels adjusted image
    """
    blacks = params.get('blacks', 0.0)
    whites = params.get('whites', 0.0)
    
    # Convert to 0-1 range
    blacks_norm = blacks / 100.0
    whites_norm = whites / 100.0
    
    # Calculate luminance
    luminance = get_luminance(img)
    
    # Create adjustment factor based on luminance
    input_black = 0.0 + blacks_norm
    input_white = 1.0 - whites_norm
    
    # Ensure input_white > input_black
    if input_white <= input_black:
        input_white = input_black + 0.001
    
    # Calculate adjustment factor
    adjustment = np.clip((luminance - input_black) / (input_white - input_black), 0.0, 1.0)
    
    # Apply adjustment to all channels
    result = img * adjustment
    
    return result

