"""
Vibrance and Saturation processing node
"""

import numpy as np
from typing import Dict, Any
from .colour import get_luminance, rgb_to_oklab, oklab_to_rgb


def vibrance_saturation(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply vibrance and saturation adjustments - 使用保守的RGB方法
    
    Args:
        img: Image in sRGB-linear space (H, W, 3)
        params: Dictionary containing 'vibrance' and 'saturation' parameters
        
    Returns:
        Vibrance and saturation adjusted image
    """
    vibrance = params.get('vibrance', 0.0) / 100.0  # -100 to 100
    saturation = params.get('saturation', 0.0) / 100.0  # -100 to 100
    
    if vibrance == 0 and saturation == 0:
        return img
    
    # 使用保守的RGB方法，避免OKLab轉換問題
    result = img.copy()
    
    # 計算亮度（避免影響亮度）
    luma = 0.299 * result[:, :, 0] + 0.587 * result[:, :, 1] + 0.114 * result[:, :, 2]
    
    # 應用飽和度調整
    if saturation != 0:
        # 限制飽和度調整範圍
        sat_factor = 1.0 + np.clip(saturation, -0.5, 1.0)
        
        # 對每個通道應用飽和度調整
        for c in range(3):
            # 計算與中灰的距離
            diff = result[:, :, c] - luma
            # 應用飽和度調整
            result[:, :, c] = luma + diff * sat_factor
    
    # 應用自然飽和度調整
    if vibrance != 0:
        # 限制自然飽和度調整範圍
        vib_factor = 1.0 + np.clip(vibrance, -0.5, 1.0)
        
        # 計算當前飽和度
        current_sat = np.sqrt((result[:, :, 0] - luma)**2 + 
                            (result[:, :, 1] - luma)**2 + 
                            (result[:, :, 2] - luma)**2)
        
        # 創建自然飽和度遮罩（保護高飽和度區域）
        vibrance_mask = 1.0 - np.clip(current_sat * 2.0, 0.0, 1.0)
        
        # 應用自然飽和度調整
        for c in range(3):
            diff = result[:, :, c] - luma
            result[:, :, c] = luma + diff * (1.0 + (vib_factor - 1.0) * vibrance_mask)
    
    # 確保結果在有效範圍內
    result = np.clip(result, 0.0, 1.0)
    
    # Ensure float32 output
    return result.astype(np.float32)


def vibrance_advanced(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Advanced vibrance with more control parameters
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing advanced vibrance parameters
        
    Returns:
        Vibrance adjusted image
    """
    vibrance = params.get('vibrance', 0.0) / 100.0
    saturation = params.get('saturation', 0.0) / 100.0
    skin_protection = params.get('skin_protection', 0.5)  # 0-1, how much to protect skin tones
    chroma_threshold = params.get('chroma_threshold', 0.1)  # Threshold for chroma protection
    
    # Convert to OKLab
    oklab = rgb_to_oklab(img)
    
    # Apply saturation adjustment
    if saturation != 0:
        oklab[:, :, 1] *= (1.0 + saturation)
        oklab[:, :, 2] *= (1.0 + saturation)
    
    # Apply vibrance adjustment
    if vibrance != 0:
        # Calculate chroma
        chroma = np.sqrt(oklab[:, :, 1]**2 + oklab[:, :, 2]**2)
        
        # Create vibrance mask with chroma threshold
        vibrance_mask = 1.0 - np.clip((chroma - chroma_threshold) / (1.0 - chroma_threshold), 0.0, 1.0)
        
        # Apply skin tone protection
        # Simple skin tone detection based on hue
        hue = np.arctan2(oklab[:, :, 2], oklab[:, :, 1])
        skin_mask = (hue > -0.5) & (hue < 0.5)  # Rough skin tone range
        
        # Combine vibrance mask with skin protection
        final_mask = vibrance_mask * (1.0 - skin_mask * skin_protection)
        
        # Apply vibrance adjustment
        vibrance_factor = 1.0 + vibrance * final_mask
        oklab[:, :, 1] *= vibrance_factor
        oklab[:, :, 2] *= vibrance_factor
    
    # Convert back to RGB
    result = oklab_to_rgb(oklab)
    
    # Ensure float32 output
    return result.astype(np.float32)


def vibrance_selective(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Selective vibrance that only affects certain color ranges
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing selective vibrance parameters
        
    Returns:
        Vibrance adjusted image
    """
    vibrance = params.get('vibrance', 0.0) / 100.0
    saturation = params.get('saturation', 0.0) / 100.0
    color_ranges = params.get('color_ranges', [0, 1, 2, 3, 4, 5, 6, 7, 8])  # Which color bins to affect
    
    # Convert to OKLab
    oklab = rgb_to_oklab(img)
    
    # Apply saturation adjustment
    if saturation != 0:
        oklab[:, :, 1] *= (1.0 + saturation)
        oklab[:, :, 2] *= (1.0 + saturation)
    
    # Apply vibrance adjustment
    if vibrance != 0:
        # Calculate chroma and hue
        chroma = np.sqrt(oklab[:, :, 1]**2 + oklab[:, :, 2]**2)
        hue = np.arctan2(oklab[:, :, 2], oklab[:, :, 1])
        
        # Convert hue to 0-360 degrees
        hue_degrees = (hue * 180.0 / np.pi + 180.0) % 360.0
        
        # Define color ranges for 9 bins
        color_ranges_degrees = [
            (0, 40),      # Red
            (40, 80),     # Orange
            (80, 120),    # Yellow
            (120, 160),   # Green
            (160, 200),   # Cyan
            (200, 240),   # Blue
            (240, 280),   # Purple
            (280, 320),   # Magenta
            (320, 360)    # Pink
        ]
        
        # Create mask for selected color ranges
        color_mask = np.zeros_like(hue_degrees, dtype=bool)
        for i in color_ranges:
            if i < len(color_ranges_degrees):
                hue_min, hue_max = color_ranges_degrees[i]
                if hue_min < hue_max:
                    color_mask |= (hue_degrees >= hue_min) & (hue_degrees < hue_max)
                else:  # Wrap around
                    color_mask |= (hue_degrees >= hue_min) | (hue_degrees < hue_max)
        
        # Apply vibrance only to selected colors
        if np.any(color_mask):
            # Create vibrance mask
            vibrance_mask = 1.0 - np.clip(chroma * 2.0, 0.0, 1.0)
            
            # Apply to selected colors only
            final_mask = vibrance_mask * color_mask
            vibrance_factor = 1.0 + vibrance * final_mask
            
            oklab[:, :, 1] *= vibrance_factor
            oklab[:, :, 2] *= vibrance_factor
    
    # Convert back to RGB
    result = oklab_to_rgb(oklab)
    
    # Ensure float32 output
    return result.astype(np.float32)


def vibrance_luminance_based(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Luminance-based vibrance adjustment
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        params: Dictionary containing luminance-based vibrance parameters
        
    Returns:
        Vibrance adjusted image
    """
    vibrance = params.get('vibrance', 0.0) / 100.0
    saturation = params.get('saturation', 0.0) / 100.0
    shadow_vibrance = params.get('shadow_vibrance', 0.0) / 100.0
    highlight_vibrance = params.get('highlight_vibrance', 0.0) / 100.0
    
    # Convert to OKLab
    oklab = rgb_to_oklab(img)
    
    # Calculate luminance
    luminance = get_luminance(img)
    
    # Apply saturation adjustment
    if saturation != 0:
        oklab[:, :, 1] *= (1.0 + saturation)
        oklab[:, :, 2] *= (1.0 + saturation)
    
    # Apply vibrance adjustments based on luminance
    if vibrance != 0 or shadow_vibrance != 0 or highlight_vibrance != 0:
        # Calculate chroma
        chroma = np.sqrt(oklab[:, :, 1]**2 + oklab[:, :, 2]**2)
        
        # Create vibrance mask
        vibrance_mask = 1.0 - np.clip(chroma * 2.0, 0.0, 1.0)
        
        # Create luminance-based masks
        shadow_mask = luminance < 0.3
        midtone_mask = (luminance >= 0.3) & (luminance < 0.7)
        highlight_mask = luminance >= 0.7
        
        # Apply different vibrance adjustments to different luminance ranges
        vibrance_factor = np.ones_like(chroma)
        
        if np.any(shadow_mask):
            vibrance_factor[shadow_mask] = 1.0 + shadow_vibrance * vibrance_mask[shadow_mask]
        
        if np.any(midtone_mask):
            vibrance_factor[midtone_mask] = 1.0 + vibrance * vibrance_mask[midtone_mask]
        
        if np.any(highlight_mask):
            vibrance_factor[highlight_mask] = 1.0 + highlight_vibrance * vibrance_mask[highlight_mask]
        
        # Apply vibrance adjustment
        oklab[:, :, 1] *= vibrance_factor
        oklab[:, :, 2] *= vibrance_factor
    
    # Convert back to RGB
    result = oklab_to_rgb(oklab)
    
    # Ensure float32 output
    return result.astype(np.float32)
