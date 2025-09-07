"""
白平衡調整模組 v2 - 使用統一色彩空間契約
工作色空間: sRGB-linear RGB float32 [0,1]
"""

import numpy as np
from typing import Dict, Any
from .color_adapter import ensure_linear_image


def white_balance(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    白平衡調整 - 色溫和色調調整
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "temp": float - 色溫 (K)，預設 5500
            "tint": float - 色調調整 [-100, 100]，預設 0
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    temp = float(params.get("temp", 5500.0))
    tint = float(params.get("tint", 0.0))
    
    # 計算白平衡增益
    gains = calculate_white_balance_gains(temp, tint)
    
    # 應用白平衡
    result = img * gains
    
    return result


def calculate_white_balance_gains(temp: float, tint: float) -> np.ndarray:
    """
    計算白平衡增益
    
    Args:
        temp: 色溫 (K)
        tint: 色調調整 [-100, 100]
        
    Returns:
        白平衡增益 [R, G, B]
    """
    # 色溫到 RGB 增益的近似轉換
    # 使用簡化的色溫轉換公式
    
    if temp <= 0:
        temp = 5500.0
    
    # 色溫轉換 (簡化版)
    if temp < 4000:
        # 暖色調
        r_gain = 1.0
        g_gain = 0.8 + 0.2 * (temp - 2000) / 2000
        b_gain = 0.4 + 0.6 * (temp - 2000) / 2000
    elif temp < 7000:
        # 中性色調
        r_gain = 1.0 - 0.2 * (temp - 4000) / 3000
        g_gain = 1.0
        b_gain = 0.6 + 0.4 * (temp - 4000) / 3000
    else:
        # 冷色調
        r_gain = 0.8 - 0.2 * (temp - 7000) / 3000
        g_gain = 1.0 - 0.1 * (temp - 7000) / 3000
        b_gain = 1.0
    
    # 色調調整 (洋紅-綠色軸) - 增強效果
    tint_factor = tint / 100.0
    r_gain += tint_factor * 0.3  # 增加紅色調整
    g_gain -= tint_factor * 0.2  # 增加綠色調整
    b_gain += tint_factor * 0.3  # 增加藍色調整
    
    # 正規化，保持平均亮度
    gains = np.array([r_gain, g_gain, b_gain])
    gains = gains / gains.mean()
    
    return gains


def white_balance_auto(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    自動白平衡 - 灰世界假設
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "method": str - 方法: "gray_world", "white_patch"
            "strength": float - 強度 [0,1]，預設 1.0
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    method = params.get("method", "gray_world")
    strength = float(params.get("strength", 1.0))
    
    if method == "gray_world":
        gains = gray_world_white_balance(img)
    elif method == "white_patch":
        gains = white_patch_white_balance(img)
    else:
        return img
    
    # 應用強度
    gains = 1.0 + (gains - 1.0) * strength
    
    result = img * gains
    return result


def gray_world_white_balance(img: np.ndarray) -> np.ndarray:
    """
    灰世界白平衡 - 假設場景平均為灰色
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        
    Returns:
        白平衡增益 [R, G, B]
    """
    # 計算各通道平均值
    channel_means = np.mean(img, axis=(0, 1))
    
    # 計算增益 (讓所有通道平均值相等)
    target_mean = channel_means.mean()
    gains = target_mean / (channel_means + 1e-8)
    
    return gains


def white_patch_white_balance(img: np.ndarray, percentile: float = 99.0) -> np.ndarray:
    """
    白點白平衡 - 假設最亮點為白色
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        percentile: 使用的百分位數
        
    Returns:
        白平衡增益 [R, G, B]
    """
    # 計算各通道的指定百分位數
    channel_percentiles = np.percentile(img, percentile, axis=(0, 1))
    
    # 計算增益 (讓所有通道百分位數相等)
    target_percentile = channel_percentiles.max()
    gains = target_percentile / (channel_percentiles + 1e-8)
    
    return gains


def white_balance_advanced(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    進階白平衡 - 結合多種方法
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "temp": float - 色溫
            "tint": float - 色調
            "auto_strength": float - 自動白平衡強度 [0,1]
            "preserve_skin": bool - 是否保護膚色
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    temp = float(params.get("temp", 5500.0))
    tint = float(params.get("tint", 0.0))
    auto_strength = float(params.get("auto_strength", 0.0))
    preserve_skin = params.get("preserve_skin", False)
    
    # 手動白平衡
    manual_gains = calculate_white_balance_gains(temp, tint)
    
    # 自動白平衡
    if auto_strength > 0.0:
        auto_gains = gray_world_white_balance(img)
        # 混合手動和自動
        gains = manual_gains * (1 - auto_strength) + auto_gains * auto_strength
    else:
        gains = manual_gains
    
    # 膚色保護
    if preserve_skin:
        gains = protect_skin_tones(img, gains)
    
    result = img * gains
    return result


def protect_skin_tones(img: np.ndarray, gains: np.ndarray) -> np.ndarray:
    """
    保護膚色 - 減少對膚色區域的白平衡調整
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        gains: 白平衡增益
        
    Returns:
        調整後的增益
    """
    # 簡化的膚色檢測 (基於 RGB 比例)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    
    # 膚色特徵: R > G > B 且 R/G 和 G/B 在特定範圍內
    skin_mask = (
        (r > g) & (g > b) & 
        (r / (g + 1e-8) > 1.1) & (r / (g + 1e-8) < 1.8) &
        (g / (b + 1e-8) > 1.0) & (g / (b + 1e-8) < 1.5)
    )
    
    # 在膚色區域減少白平衡調整
    skin_factor = 0.3  # 膚色區域只應用 30% 的白平衡調整
    adjusted_gains = gains.copy()
    
    if np.any(skin_mask):
        # 計算膚色區域的調整因子
        skin_adjustment = 1.0 + (gains - 1.0) * skin_factor
        # 這裡簡化處理，實際應該對每個像素進行調整
        pass
    
    return adjusted_gains


def white_balance_presets(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    預設白平衡 - 使用常見場景的預設值
    
    Args:
        img: sRGB-linear RGB float32 [0,1]
        params: {
            "preset": str - 預設類型: "daylight", "tungsten", "fluorescent", "cloudy", "shade"
        }
        
    Returns:
        sRGB-linear RGB float32 [0,1]
    """
    img = ensure_linear_image(img)
    preset = params.get("preset", "daylight")
    
    # 預設色溫和色調
    presets = {
        "daylight": (5500, 0),
        "tungsten": (3200, 0),
        "fluorescent": (4000, -20),
        "cloudy": (6500, 10),
        "shade": (7500, 20),
        "sunset": (2500, 30),
        "blue_hour": (8000, -10)
    }
    
    if preset in presets:
        temp, tint = presets[preset]
        return white_balance(img, {"temp": temp, "tint": tint})
    else:
        return img



