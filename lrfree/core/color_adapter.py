"""
統一色彩空間轉換器
所有 core 模組都使用 sRGB-linear RGB float32 [0,1] 作為工作色空間
"""

import numpy as np
import cv2
from PIL import Image
from typing import Union, Tuple


def srgb_to_linear(x: np.ndarray) -> np.ndarray:
    """sRGB 到線性 RGB 轉換"""
    a = 0.055
    return np.where(x <= 0.04045, x/12.92, ((x + a)/(1+a))**2.4)


def linear_to_srgb(x: np.ndarray) -> np.ndarray:
    """線性 RGB 到 sRGB 轉換"""
    a = 0.055
    return np.where(x <= 0.0031308, 12.92*x, (1+a)*np.power(x, 1/2.4)-a)


def cv_bgr_to_linear_rgb(img_bgr: np.ndarray) -> np.ndarray:
    """OpenCV BGR uint8 轉換為 sRGB-linear RGB float32"""
    rgb = img_bgr[..., ::-1].astype(np.float32) / 255.0
    return srgb_to_linear(rgb)


def linear_rgb_to_cv_bgr(lin: np.ndarray) -> np.ndarray:
    """sRGB-linear RGB float32 轉換為 OpenCV BGR uint8"""
    sr = np.clip(linear_to_srgb(lin), 0, 1)
    return (sr[..., ::-1] * 255.0 + 0.5).astype(np.uint8)


def pil_to_linear_rgb(img_pil: Image.Image) -> np.ndarray:
    """PIL Image 轉換為 sRGB-linear RGB float32"""
    rgb = np.asarray(img_pil.convert("RGB"), dtype=np.float32) / 255.0
    return srgb_to_linear(rgb)


def linear_rgb_to_pil(lin: np.ndarray) -> Image.Image:
    """sRGB-linear RGB float32 轉換為 PIL Image"""
    sr = np.clip(linear_to_srgb(lin), 0, 1)
    arr = (sr * 255.0 + 0.5).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def read_image_to_linear(file_path: str) -> Tuple[np.ndarray, dict]:
    """
    讀取圖片並轉換為 sRGB-linear RGB float32
    
    Args:
        file_path: 圖片檔案路徑
        
    Returns:
        (image_array, metadata) - 圖片為 sRGB-linear RGB float32 [0,1]
    """
    # 使用 OpenCV 讀取
    img_bgr = cv2.imread(file_path, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise ValueError(f"Could not read image: {file_path}")
    
    # 轉換為 sRGB-linear
    img_linear = cv_bgr_to_linear_rgb(img_bgr)
    
    # 基本元數據
    metadata = {
        "shape": img_linear.shape,
        "dtype": str(img_linear.dtype),
        "range": (float(img_linear.min()), float(img_linear.max())),
        "mean": float(img_linear.mean())
    }
    
    return img_linear, metadata


def save_linear_to_image(img_linear: np.ndarray, output_path: str, quality: int = 95) -> None:
    """
    保存 sRGB-linear RGB float32 圖片
    
    Args:
        img_linear: sRGB-linear RGB float32 圖片 [0,1]
        output_path: 輸出檔案路徑
        quality: JPEG 品質 (1-100)
    """
    # 轉換為 BGR uint8
    img_bgr = linear_rgb_to_cv_bgr(img_linear)
    
    # 保存
    if output_path.lower().endswith(('.jpg', '.jpeg')):
        cv2.imwrite(output_path, img_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    else:
        cv2.imwrite(output_path, img_bgr)


def create_comparison_image(original: np.ndarray, processed: np.ndarray) -> np.ndarray:
    """
    創建對比圖片（左右並排）
    
    Args:
        original: 原始 sRGB-linear 圖片
        processed: 處理後的 sRGB-linear 圖片
        
    Returns:
        對比圖片 (BGR uint8)
    """
    # 轉換為顯示格式
    orig_display = linear_rgb_to_cv_bgr(original)
    proc_display = linear_rgb_to_cv_bgr(processed)
    
    # 創建對比圖片
    h, w = orig_display.shape[:2]
    comparison = np.hstack([orig_display, proc_display])
    
    # 添加分隔線
    comparison[:, w-1:w+1] = [255, 255, 255]
    
    return comparison


def validate_linear_image(img: np.ndarray) -> bool:
    """
    驗證圖片是否符合 sRGB-linear RGB float32 [0,1] 規範
    
    Args:
        img: 要驗證的圖片
        
    Returns:
        是否符合規範
    """
    if img.dtype != np.float32:
        return False
    
    if len(img.shape) != 3 or img.shape[2] != 3:
        return False
    
    if np.any(img < 0) or np.any(img > 1):
        return False
    
    return True


def ensure_linear_image(img: np.ndarray) -> np.ndarray:
    """
    確保圖片符合 sRGB-linear RGB float32 [0,1] 規範
    
    Args:
        img: 輸入圖片
        
    Returns:
        符合規範的圖片
    """
    # 確保 float32
    if img.dtype != np.float32:
        img = img.astype(np.float32)
    
    # 確保範圍在 [0,1]
    img = np.clip(img, 0.0, 1.0)
    
    return img



