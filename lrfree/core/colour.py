"""
Color management and transforms for LR-Free
"""

import numpy as np
from typing import Tuple, Optional
import colour
from colour import RGB_COLOURSPACES, RGB_to_XYZ, XYZ_to_RGB
from colour.models import RGB_COLOURSPACE_ACESCG, RGB_COLOURSPACE_sRGB
from colour.utilities import as_float_array


def read_raw_to_acescg(raw_path: str, wb_temp: float = 5200.0, wb_tint: float = 0.0) -> np.ndarray:
    """
    Read RAW file and convert to ACEScg linear space
    
    Args:
        raw_path: Path to RAW file
        wb_temp: White balance temperature in Kelvin
        wb_tint: White balance tint adjustment
        
    Returns:
        Image array in ACEScg linear space (H, W, 3), float32
    """
    import rawpy
    
    with rawpy.imread(raw_path) as raw:
        # Get raw data in camera RGB space
        rgb = raw.postprocess(
            use_camera_wb=False,
            use_auto_wb=False,
            half_size=False,
            no_auto_bright=True,
            output_bps=16
        ).astype(np.float32) / 65535.0
        
        # Apply white balance
        wb = raw.camera_whitebalance
        if wb_temp != 5200.0 or wb_tint != 0.0:
            # Simple white balance adjustment
            wb_multipliers = raw.camera_whitebalance
            temp_factor = wb_temp / 5200.0
            wb_multipliers = wb_multipliers * temp_factor
            rgb = rgb * wb_multipliers
        
        # Convert to XYZ using camera profile
        camera_to_xyz = np.array([
            [0.4124564, 0.3575761, 0.1804375],
            [0.2126729, 0.7151522, 0.0721750],
            [0.0193339, 0.1191920, 0.9503041]
        ])
        
        # Reshape for matrix multiplication
        h, w, c = rgb.shape
        rgb_flat = rgb.reshape(-1, 3)
        xyz_flat = rgb_flat @ camera_to_xyz.T
        xyz = xyz_flat.reshape(h, w, 3)
        
        # Convert XYZ to ACEScg
        acescg = xyz_to_acescg(xyz)
        
        return acescg.astype(np.float32)


def read_ldr_to_acescg(ldr_path: str) -> np.ndarray:
    """
    Read LDR (JPEG/PNG) file and convert to ACEScg linear space
    
    Args:
        ldr_path: Path to LDR file
        
    Returns:
        Image array in ACEScg linear space (H, W, 3), float32
    """
    import cv2
    
    # Read image
    img = cv2.imread(ldr_path, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Could not read image: {ldr_path}")
    
    # Convert BGR to RGB
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = img.astype(np.float32) / 255.0
    
    # Apply sRGB gamma correction to linearize
    img_linear = srgb_to_linear(img)
    
    # Convert sRGB to ACEScg
    acescg = srgb_to_acescg(img_linear)
    
    return acescg.astype(np.float32)


def srgb_to_linear(srgb: np.ndarray) -> np.ndarray:
    """Convert sRGB to linear RGB"""
    srgb = np.clip(srgb, 0.0, 1.0)
    linear = np.where(
        srgb <= 0.04045,
        srgb / 12.92,
        ((srgb + 0.055) / 1.055) ** 2.4
    )
    return linear


def linear_to_srgb(linear: np.ndarray) -> np.ndarray:
    """Convert linear RGB to sRGB"""
    linear = np.clip(linear, 0.0, 1.0)
    srgb = np.where(
        linear <= 0.0031308,
        linear * 12.92,
        1.055 * (linear ** (1.0 / 2.4)) - 0.055
    )
    return srgb


def srgb_to_acescg(srgb: np.ndarray) -> np.ndarray:
    """Convert sRGB to ACEScg"""
    # sRGB -> XYZ
    xyz = RGB_to_XYZ(srgb, RGB_COLOURSPACE_sRGB)
    
    # XYZ -> ACEScg
    acescg = XYZ_to_RGB(xyz, RGB_COLOURSPACE_ACESCG)
    
    return acescg


def acescg_to_srgb(acescg: np.ndarray) -> np.ndarray:
    """Convert ACEScg to sRGB"""
    # ACEScg -> XYZ
    xyz = RGB_to_XYZ(acescg, RGB_COLOURSPACE_ACESCG)
    
    # XYZ -> sRGB
    srgb = XYZ_to_RGB(xyz, RGB_COLOURSPACE_sRGB)
    
    return srgb


def xyz_to_acescg(xyz: np.ndarray) -> np.ndarray:
    """Convert XYZ to ACEScg"""
    # ACEScg transformation matrix (XYZ to ACEScg)
    xyz_to_acescg_matrix = np.array([
        [1.0498110175, 0.0000000000, -0.0000974845],
        [0.0000000000, 1.0000000000, 0.0000000000],
        [-0.0000000000, 0.0000000000, 0.9509040340]
    ])
    
    # Apply matrix transformation
    h, w, c = xyz.shape
    xyz_flat = xyz.reshape(-1, 3)
    acescg_flat = xyz_flat @ xyz_to_acescg_matrix.T
    acescg = acescg_flat.reshape(h, w, 3)
    
    return acescg


def acescg_to_display(acescg: np.ndarray, output_gamma: float = 2.2) -> np.ndarray:
    """
    Convert ACEScg to display-ready sRGB
    
    Args:
        acescg: Image in ACEScg linear space
        output_gamma: Output gamma correction
        
    Returns:
        Display-ready sRGB image (0-255, uint8)
    """
    # Convert to sRGB
    srgb = acescg_to_srgb(acescg)
    
    # Check if image is overexposed (values > 1.0)
    max_val = np.max(srgb)
    is_overexposed = max_val > 1.0
    
    if is_overexposed:
        # For overexposed images, use more aggressive tone mapping
        # First, normalize to a reasonable range but preserve the overexposure
        srgb = srgb / max(1.0, max_val)
        
        # Apply Reinhard tone mapping for HDR compression
        srgb = srgb / (1.0 + srgb)
        
        # For overexposed images, use a more aggressive curve to show the effect
        srgb = np.power(srgb, 0.6)  # More aggressive compression
        
        # Boost the result to make overexposure more visible
        srgb = srgb * 1.5  # Stronger boost to show overexposure
        
    else:
        # For normal images, use gentle tone mapping
        # Use 99th percentile to avoid extreme outliers
        max_val = np.percentile(srgb, 99.0)
        if max_val > 0:
            srgb = srgb / (max_val * 1.1)
        
        # Apply gentle power curve
        srgb = np.power(srgb, 0.9)
    
    # Apply gamma correction
    srgb = srgb ** (1.0 / output_gamma)
    
    # Clamp and convert to uint8
    srgb = np.clip(srgb, 0.0, 1.0)
    srgb_uint8 = (srgb * 255.0).astype(np.uint8)
    
    return srgb_uint8


def get_luminance(rgb: np.ndarray) -> np.ndarray:
    """Calculate luminance using Rec. 709 weights"""
    weights = np.array([0.2126, 0.7152, 0.0722])
    return np.sum(rgb * weights, axis=2)


def rgb_to_oklab(rgb: np.ndarray) -> np.ndarray:
    """Convert RGB to OKLab color space"""
    # Convert to linear RGB first
    linear = srgb_to_linear(rgb)
    
    # OKLab transformation matrix
    lms = np.array([
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005]
    ])
    
    # Apply matrix and cube root
    h, w, c = linear.shape
    linear_flat = linear.reshape(-1, 3)
    lms_flat = linear_flat @ lms.T
    lms_flat = lms_flat ** (1.0 / 3.0)
    lms = lms_flat.reshape(h, w, 3)
    
    # Convert to OKLab
    oklab_matrix = np.array([
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660]
    ])
    
    oklab_flat = lms_flat @ oklab_matrix.T
    oklab = oklab_flat.reshape(h, w, 3)
    
    return oklab


def oklab_to_rgb(oklab: np.ndarray) -> np.ndarray:
    """Convert OKLab to RGB"""
    # OKLab to LMS
    lms_matrix = np.array([
        [1.0000000000, 0.3963377774, 0.2158037573],
        [1.0000000000, -0.1055613458, -0.0638541728],
        [1.0000000000, -0.0894841775, -1.2914855480]
    ])
    
    h, w, c = oklab.shape
    oklab_flat = oklab.reshape(-1, 3)
    lms_flat = oklab_flat @ lms_matrix.T
    lms = lms_flat.reshape(h, w, 3)
    
    # Cube and convert to linear RGB
    lms = lms ** 3.0
    
    # LMS to RGB
    rgb_matrix = np.array([
        [4.0767416621, -3.3077115913, 0.2309699292],
        [-1.2684380046, 2.6097574011, -0.3413193965],
        [-0.0041960863, -0.7034186147, 1.7076147010]
    ])
    
    rgb_flat = lms_flat @ rgb_matrix.T
    rgb = rgb_flat.reshape(h, w, 3)
    
    # Convert to sRGB
    rgb = linear_to_srgb(rgb)
    
    return rgb
