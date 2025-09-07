"""
HSL/Color Mixer processing node

Contract: expects and returns sRGB-linear RGB float32 [0,1].
Note: Previous comment mentioning ACEScg was incorrect; our core pipeline uses
      sRGB-linear (see color_adapter.ensure_linear_image and related loaders).
"""

import numpy as np
from typing import Dict, Any, List
from .colour import rgb_to_oklab, oklab_to_rgb
from .color_adapter import linear_to_srgb, srgb_to_linear


def hsl_mixer(img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
    """
    Apply HSL color mixer adjustments
    
    Args:
        img: Image in sRGB-linear space (H, W, 3), float32 in [0,1]
        params: Dictionary containing HSL parameters
        
    Returns:
        HSL adjusted image
    """
    mode = params.get('mode', 'oklab')  # 'oklab' or 'hsv'
    hue = params.get('hue', [0] * 9)    # 9 color bins
    sat = params.get('sat', [0] * 9)    # 9 color bins
    lum = params.get('lum', [0] * 9)    # 9 color bins

    # No-op diagnostic: if all params are zero, test roundtrip and return img unchanged
    if all(abs(x) < 1e-9 for x in hue + sat + lum):
        try:
            oklab = rgb_to_oklab(img)
            roundtrip = oklab_to_rgb(oklab)
            diff = np.abs(roundtrip - img)
            print("[HSL noop] max abs diff:", float(diff.max()))
            print("[HSL noop] mean abs diff:", float(diff.mean()))
        except Exception as e:
            print("[HSL noop] roundtrip error:", e)
        return img
    
    if mode == 'oklab':
        return hsl_mixer_oklab(img, hue, sat, lum, params)
    else:
        return hsl_mixer_hsv(img, hue, sat, lum)


def hsl_mixer_oklab(img: np.ndarray, hue: List[float], sat: List[float], lum: List[float], params: Dict[str, Any]) -> np.ndarray:
    """
    Apply HSL mixer using OKLab color space
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        hue: Hue adjustments for 9 color bins
        sat: Saturation adjustments for 9 color bins
        lum: Luminance adjustments for 9 color bins
        
    Returns:
        HSL adjusted image
    """
    # Step 1: Contract checks (diagnostic)
    assert img.dtype == np.float32, f"dtype={img.dtype}"
    m, M = float(img.min()), float(img.max())
    assert m >= -1e-6 and M <= 1.0 + 1e-6, f"range=({m},{M})"

    # Convert to OKLab
    oklab = rgb_to_oklab(img)

    # Step 2: Smoke test prints (diagnostic)
    try:
        h, w = img.shape[:2]
        sample_idx = [
            (h // 4, w // 4),
            (h // 2, w // 2),
            (3 * h // 4, 3 * w // 4),
        ]
        for (yy, xx) in sample_idx:
            Ls, as_, bs_ = oklab[yy, xx]
            Csample = float((as_ * as_ + bs_ * bs_) ** 0.5)
            print(f"[OKLab sample] L={Ls:.3f} a={as_:.3f} b={bs_:.3f} C={Csample:.3f}")
    except Exception:
        pass

    # Extract channels
    L = oklab[:, :, 0]
    a = oklab[:, :, 1]
    b = oklab[:, :, 2]

    # Compute LCH (h in radians and degrees)
    hue_rad = np.arctan2(b, a)  # (-pi, pi]
    hue_deg = (np.degrees(hue_rad) + 360.0) % 360.0
    chroma = np.sqrt(a * a + b * b) + 1e-12

    # 9 bin centers and widths
    bin_centers = np.array([20, 60, 100, 140, 180, 220, 260, 300, 340], dtype=np.float32)
    bin_half_width = float(params.get('bin_width_deg', 30.0))

    # Helper for angular distance
    def ang_dist(a_deg, b_deg):
        d = np.abs((a_deg - b_deg + 180.0) % 360.0 - 180.0)
        return d

    # Precompute lightness and chroma weights
    chroma_threshold = 0.005
    chroma_weight = np.clip((chroma - chroma_threshold) / (0.25 - chroma_threshold), 0.0, 1.0)
    light_weight = np.clip((L - 0.05) / (0.95 - 0.05), 0.0, 1.0)
    # Use average instead of product to avoid over-suppressing
    base_weight = 0.5 * chroma_weight + 0.5 * light_weight

    # For each bin, apply weighted H/S/L
    for i, center in enumerate(bin_centers):
        # Smooth cosine weight over hue
        d = ang_dist(hue_deg, center)
        w_hue = np.where(d <= bin_half_width, 0.5 * (1.0 + np.cos(np.pi * d / bin_half_width)), 0.0)
        # Re-enable base weighting with a small baseline to ensure visibility
        w = (0.2 + 0.8 * base_weight) * w_hue
        if not np.any(w > 1e-6):
            continue

        # Hue delta in degrees (weighted)
        delta_h = (hue[i] / 100.0) * 45.0
        if delta_h != 0.0:
            hue_rad = hue_rad + np.radians(delta_h) * w

        # Saturation: scale chroma (LCH)
        s_adj = sat[i] / 100.0
        if s_adj != 0.0:
            chroma = chroma * (1.0 + s_adj * w)

        # Luminance: additive (lerp-like)
        l_adj = (lum[i] / 100.0) * 0.2  # map to ~[-0.2, 0.2]
        if l_adj != 0.0:
            L = L + w * l_adj

    # Recombine a,b from updated LCH
    a = chroma * np.cos(hue_rad)
    b = chroma * np.sin(hue_rad)
    oklab[:, :, 0] = L
    oklab[:, :, 1] = a
    oklab[:, :, 2] = b

    # Convert back to linear RGB
    result = oklab_to_rgb(oklab)
    # Simple gamut compression: per-pixel scale if any channel > 1
    max_chan = np.maximum(np.maximum(result[..., 0], result[..., 1]), result[..., 2])
    over = max_chan > 1.0
    if np.any(over):
        scale = (1.0 / (max_chan[over] + 1e-12)).astype(np.float32)
        result[over, 0] *= scale
        result[over, 1] *= scale
        result[over, 2] *= scale
    result = np.clip(result, 0.0, 1.0)
    
    # Ensure float32 output
    return result.astype(np.float32)


def hsl_mixer_hsv(img: np.ndarray, hue: List[float], sat: List[float], lum: List[float]) -> np.ndarray:
    """
    Apply HSL mixer using HSV color space
    
    Args:
        img: Image in ACEScg linear space (H, W, 3)
        hue: Hue adjustments for 9 color bins
        sat: Saturation adjustments for 9 color bins
        lum: Luminance adjustments for 9 color bins
        
    Returns:
        HSL adjusted image
    """
    # Convert to HSV in sRGB gamma space
    sr = np.clip(linear_to_srgb(img), 0.0, 1.0)
    hsv = rgb_to_hsv(sr)
    
    # Define color ranges for 9 bins (degrees 0..360)
    color_ranges = [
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
    
    # Apply adjustments for each color bin
    for i, (hue_min, hue_max) in enumerate(color_ranges):
        # Create mask for this color range
        if i < 8:  # First 8 bins
            mask = (hsv[:, :, 0] >= hue_min) & (hsv[:, :, 0] < hue_max)
        else:  # Last bin wraps around
            mask = (hsv[:, :, 0] >= hue_min) | (hsv[:, :, 0] < 20)
        
        if np.any(mask):
            # Apply hue adjustment
            hue_adj = hue[i] / 100.0
            hsv[mask, 0] = (hsv[mask, 0] + hue_adj * 30.0) % 360.0
            
            # Apply saturation adjustment
            sat_adj = sat[i] / 100.0
            hsv[mask, 1] = np.clip(hsv[mask, 1] * (1.0 + sat_adj), 0.0, 1.0)
            
            # Apply luminance adjustment
            lum_adj = lum[i] / 100.0
            hsv[mask, 2] = np.clip(hsv[mask, 2] * (1.0 + lum_adj), 0.0, 1.0)
    
    # Convert back to linear RGB
    sr2 = hsv_to_rgb(hsv)
    result = srgb_to_linear(np.clip(sr2, 0.0, 1.0))
    
    # Ensure float32 output
    return result.astype(np.float32)


def rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    """Convert RGB to HSV"""
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    
    # Find max and min values
    max_val = np.maximum(np.maximum(r, g), b)
    min_val = np.minimum(np.minimum(r, g), b)
    delta = max_val - min_val
    
    # Initialize HSV
    hsv = np.zeros_like(rgb)
    
    # Value (brightness)
    hsv[:, :, 2] = max_val
    
    # Saturation
    hsv[:, :, 1] = np.where(max_val > 0, delta / max_val, 0)
    
    # Hue
    hue = np.zeros_like(delta)
    hue = np.where(delta > 0, 
                   np.where(max_val == r, ((g - b) / delta) % 6, 
                           np.where(max_val == g, (b - r) / delta + 2,
                                   (r - g) / delta + 4)), 0)
    hsv[:, :, 0] = hue * 60.0
    
    return hsv


def hsv_to_rgb(hsv: np.ndarray) -> np.ndarray:
    """Convert HSV to RGB"""
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    
    # Normalize hue to 0-1
    h = h / 360.0
    
    # Calculate chroma
    c = v * s
    
    # Calculate intermediate values
    x = c * (1 - np.abs((h * 6) % 2 - 1))
    m = v - c
    
    # Calculate RGB based on hue sector
    rgb = np.zeros_like(hsv)
    
    # Red sector
    mask1 = (h >= 0) & (h < 1/6)
    rgb[mask1, 0] = c[mask1]
    rgb[mask1, 1] = x[mask1]
    rgb[mask1, 2] = 0
    
    # Yellow sector
    mask2 = (h >= 1/6) & (h < 2/6)
    rgb[mask2, 0] = x[mask2]
    rgb[mask2, 1] = c[mask2]
    rgb[mask2, 2] = 0
    
    # Green sector
    mask3 = (h >= 2/6) & (h < 3/6)
    rgb[mask3, 0] = 0
    rgb[mask3, 1] = c[mask3]
    rgb[mask3, 2] = x[mask3]
    
    # Cyan sector
    mask4 = (h >= 3/6) & (h < 4/6)
    rgb[mask4, 0] = 0
    rgb[mask4, 1] = x[mask4]
    rgb[mask4, 2] = c[mask4]
    
    # Blue sector
    mask5 = (h >= 4/6) & (h < 5/6)
    rgb[mask5, 0] = x[mask5]
    rgb[mask5, 1] = 0
    rgb[mask5, 2] = c[mask5]
    
    # Magenta sector
    mask6 = (h >= 5/6) & (h < 1)
    rgb[mask6, 0] = c[mask6]
    rgb[mask6, 1] = 0
    rgb[mask6, 2] = x[mask6]
    
    # Add offset
    rgb += m[:, :, np.newaxis]
    
    return rgb
