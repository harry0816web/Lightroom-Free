"""
曝光調整模組 v2 - 使用統一色彩空間契約
工作色空間: sRGB-linear RGB float32 [0,1]
"""

import numpy as np
from typing import Dict, Any
from .color_adapter import ensure_linear_image


def exposure_adjustment(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    曝光調整 - 純曝光 (EV) 在 sRGB-linear 空間
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {"ev": float} - 曝光值，正數變亮，負數變暗
        
    Returns:
        sRGB-linear RGB float32 [0,1] - 不進行裁切，保持 HDR 範圍
    """
    img = ensure_linear_image(img)
    ev = float(params.get("ev", 0.0))
    
    # 純曝光調整: 線性乘法
    result = img * (2.0 ** ev)
    
    # 不進行裁切，保持 HDR 範圍
    return result


def exposure_with_highlights(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    曝光調整 + 高光恢復
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "ev": float,
            "highlight_recovery": float [0,1] - 高光恢復強度
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    ev = float(params.get("ev", 0.0))
    recovery = float(params.get("highlight_recovery", 0.0))
    
    # 曝光調整
    result = img * (2.0 ** ev)
    
    if recovery > 0.0:
        # 計算亮度
        luma = 0.2126 * result[..., 0] + 0.7152 * result[..., 1] + 0.0722 * result[..., 2]
        
        # 高光恢復: 使用 power curve 壓縮高光
        luma_recovered = np.power(luma, 1.0 - recovery * 0.5)
        
        # 保持色相，調整亮度
        scale = np.where(luma > 0, luma_recovered / luma, 1.0)
        result = result * scale[..., None]
    
    return result


def exposure_with_shadows(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    曝光調整 + 陰影提升
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "ev": float,
            "shadow_lift": float [0,1] - 陰影提升強度
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    ev = float(params.get("ev", 0.0))
    shadow_lift = float(params.get("shadow_lift", 0.0))
    
    # 曝光調整
    result = img * (2.0 ** ev)
    
    if shadow_lift > 0.0:
        # 陰影提升: 使用 gamma < 1 來提升暗部
        gamma = 1.0 - shadow_lift * 0.8  # 從 1.0 到 0.2
        result = np.power(result, gamma)
    
    return result


def exposure_advanced(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    進階曝光調整 - 結合高光恢復和陰影提升
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "ev": float,
            "highlight_recovery": float [0,1],
            "shadow_lift": float [0,1],
            "contrast": float - 對比度調整
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    ev = float(params.get("ev", 0.0))
    highlight_recovery = float(params.get("highlight_recovery", 0.0))
    shadow_lift = float(params.get("shadow_lift", 0.0))
    contrast = float(params.get("contrast", 0.0))
    
    # 曝光調整
    result = img * (2.0 ** ev)
    
    # 高光恢復
    if highlight_recovery > 0.0:
        luma = 0.2126 * result[..., 0] + 0.7152 * result[..., 1] + 0.0722 * result[..., 2]
        luma_recovered = np.power(luma, 1.0 - highlight_recovery * 0.5)
        scale = np.where(luma > 0, luma_recovered / luma, 1.0)
        result = result * scale[..., None]
    
    # 陰影提升
    if shadow_lift > 0.0:
        gamma = 1.0 - shadow_lift * 0.8
        result = np.power(result, gamma)
    
    # 對比度調整
    if contrast != 0.0:
        # 中灰點約為 0.18 (sRGB-linear)
        mid_gray = 0.18
        result = mid_gray + (result - mid_gray) * (1.0 + contrast)
    
    return result
