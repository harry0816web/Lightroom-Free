"""
對比度調整模組 v2 - 使用統一色彩空間契約
工作色空間: sRGB-linear RGB float32 [0,1]
"""

import numpy as np
from typing import Dict, Any
from .color_adapter import ensure_linear_image


def contrast_adjustment(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    對比度調整 - 線性對比度調整
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {"contrast": float} - 對比度值，正數增強對比，負數降低對比
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    contrast = float(params.get("contrast", 0.0))
    
    if contrast == 0.0:
        return img
    
    # 中灰點約為 0.18 (sRGB-linear)
    mid_gray = 0.18
    
    # 線性對比度調整
    result = mid_gray + (img - mid_gray) * (1.0 + contrast)
    
    return result


def contrast_s_curve(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    S 曲線對比度調整
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "contrast": float - 對比度強度 [0,1]
            "midpoint": float - 中點位置 [0,1]，預設 0.18
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    contrast = float(params.get("contrast", 0.0))
    midpoint = float(params.get("midpoint", 0.18))
    
    if contrast == 0.0:
        return img
    
    # S 曲線: 使用 power curve
    # 將圖片映射到 [0,1]，應用 S 曲線，再映射回原範圍
    normalized = img / (img.max() + 1e-8)
    
    # S 曲線: 使用 sigmoid 函數
    s_curve = 1.0 / (1.0 + np.exp(-contrast * 10 * (normalized - midpoint)))
    
    # 映射回原範圍
    result = s_curve * img.max()
    
    return result


def contrast_luminance_based(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    基於亮度的對比度調整 - 保持色相不變
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "contrast": float - 對比度值
            "preserve_hue": bool - 是否保持色相，預設 True
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    contrast = float(params.get("contrast", 0.0))
    preserve_hue = params.get("preserve_hue", True)
    
    if contrast == 0.0:
        return img
    
    if preserve_hue:
        # 計算亮度
        luma = 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]
        
        # 對比度調整
        mid_gray = 0.18
        luma_adjusted = mid_gray + (luma - mid_gray) * (1.0 + contrast)
        
        # 保持色相，調整亮度
        scale = np.where(luma > 1e-8, luma_adjusted / luma, 1.0)
        result = img * scale[..., None]
    else:
        # 直接調整所有通道
        mid_gray = 0.18
        result = mid_gray + (img - mid_gray) * (1.0 + contrast)
    
    return result


def contrast_curves(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    曲線對比度調整 - 使用自定義曲線
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "curve_type": str - 曲線類型: "linear", "s_curve", "reverse_s"
            "strength": float - 強度 [0,1]
            "midpoint": float - 中點 [0,1]
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    curve_type = params.get("curve_type", "linear")
    strength = float(params.get("strength", 0.5))
    midpoint = float(params.get("midpoint", 0.18))
    
    if strength == 0.0:
        return img
    
    # 正規化到 [0,1]
    img_norm = img / (img.max() + 1e-8)
    
    if curve_type == "linear":
        # 線性對比度
        result_norm = midpoint + (img_norm - midpoint) * (1.0 + strength * 2.0)
    elif curve_type == "s_curve":
        # S 曲線
        result_norm = 1.0 / (1.0 + np.exp(-strength * 10 * (img_norm - midpoint)))
    elif curve_type == "reverse_s":
        # 反 S 曲線
        result_norm = 1.0 - 1.0 / (1.0 + np.exp(-strength * 10 * (img_norm - midpoint)))
    else:
        result_norm = img_norm
    
    # 映射回原範圍
    result = result_norm * img.max()
    
    return result


def contrast_advanced(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    進階對比度調整 - 結合多種方法
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "contrast": float - 基本對比度
            "highlights": float - 高光對比度
            "shadows": float - 陰影對比度
            "clarity": float - 清晰度 (局部對比度)
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    contrast = float(params.get("contrast", 0.0))
    highlights = float(params.get("highlights", 0.0))
    shadows = float(params.get("shadows", 0.0))
    clarity = float(params.get("clarity", 0.0))
    
    result = img.copy()
    
    # 基本對比度
    if contrast != 0.0:
        result = contrast_adjustment(result, {"contrast": contrast})
    
    # 高光對比度
    if highlights != 0.0:
        # 創建高光遮罩
        luma = 0.2126 * result[..., 0] + 0.7152 * result[..., 1] + 0.0722 * result[..., 2]
        highlight_mask = np.clip((luma - 0.5) * 2, 0, 1)
        
        # 應用高光對比度
        mid_gray = 0.18
        highlight_adjustment = mid_gray + (result - mid_gray) * (1.0 + highlights)
        result = result * (1 - highlight_mask[..., None]) + highlight_adjustment * highlight_mask[..., None]
    
    # 陰影對比度
    if shadows != 0.0:
        # 創建陰影遮罩
        luma = 0.2126 * result[..., 0] + 0.7152 * result[..., 1] + 0.0722 * result[..., 2]
        shadow_mask = np.clip((0.5 - luma) * 2, 0, 1)
        
        # 應用陰影對比度
        mid_gray = 0.18
        shadow_adjustment = mid_gray + (result - mid_gray) * (1.0 + shadows)
        result = result * (1 - shadow_mask[..., None]) + shadow_adjustment * shadow_mask[..., None]
    
    # 清晰度 (簡化版)
    if clarity != 0.0:
        # 使用簡單的高通濾波器
        from scipy import ndimage
        kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
        for c in range(3):
            result[..., c] = result[..., c] + clarity * ndimage.convolve(result[..., c], kernel)
    
    return result



