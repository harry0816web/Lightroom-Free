"""
LDR (JPEG/PNG) file I/O for LR-Free
"""

import numpy as np
from typing import Dict, Any, Optional
import cv2
from PIL import Image
from .colour import read_ldr_to_acescg


def read_ldr_metadata(ldr_path: str) -> Dict[str, Any]:
    """
    Read LDR file metadata
    
    Args:
        ldr_path: Path to LDR file
        
    Returns:
        Dictionary containing LDR metadata
    """
    with Image.open(ldr_path) as img:
        metadata = {
            "format": img.format,
            "mode": img.mode,
            "size": img.size,
            "width": img.width,
            "height": img.height,
            "has_transparency": img.mode in ("RGBA", "LA") or "transparency" in img.info,
            "exif": img.getexif() if hasattr(img, 'getexif') else {},
            "info": img.info
        }
        
        # Extract EXIF data if available
        if hasattr(img, '_getexif') and img._getexif() is not None:
            exif = img._getexif()
            exif_data = {}
            for tag_id, value in exif.items():
                tag = Image.ExifTags.TAGS.get(tag_id, tag_id)
                exif_data[tag] = value
            metadata["exif_parsed"] = exif_data
        
        return metadata


def read_ldr_to_acescg_with_metadata(ldr_path: str) -> tuple[np.ndarray, Dict[str, Any]]:
    """
    Read LDR file and convert to ACEScg with metadata
    
    Args:
        ldr_path: Path to LDR file
        
    Returns:
        Tuple of (image_array, metadata)
    """
    image = read_ldr_to_acescg(ldr_path)
    metadata = read_ldr_metadata(ldr_path)
    
    return image, metadata


def get_ldr_histogram(ldr_path: str) -> Dict[str, np.ndarray]:
    """
    Get LDR histogram data
    
    Args:
        ldr_path: Path to LDR file
        
    Returns:
        Dictionary with histogram data for each channel
    """
    img = cv2.imread(ldr_path, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Could not read image: {ldr_path}")
    
    # Convert BGR to RGB
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    # Calculate histogram for each channel
    histograms = {}
    channels = ['red', 'green', 'blue']
    for i, channel in enumerate(channels):
        histograms[channel] = cv2.calcHist([img], [i], None, [256], [0, 256]).flatten()
    
    return histograms


def detect_image_type(file_path: str) -> str:
    """
    Detect image type from file path
    
    Args:
        file_path: Path to image file
        
    Returns:
        Image type: 'raw', 'ldr', or 'unknown'
    """
    file_ext = file_path.lower().split('.')[-1]
    
    raw_extensions = {'cr2', 'cr3', 'nef', 'arw', 'dng', 'raf', 'orf', 'rw2', 'pef', 'srw', 'x3f'}
    ldr_extensions = {'jpg', 'jpeg', 'png', 'tiff', 'tif', 'bmp', 'webp'}
    
    if file_ext in raw_extensions:
        return 'raw'
    elif file_ext in ldr_extensions:
        return 'ldr'
    else:
        return 'unknown'


def read_image_to_acescg(file_path: str, wb_temp: float = 5200.0, wb_tint: float = 0.0) -> tuple[np.ndarray, Dict[str, Any]]:
    """
    Read any supported image format to ACEScg
    
    Args:
        file_path: Path to image file
        wb_temp: White balance temperature (for RAW files)
        wb_tint: White balance tint (for RAW files)
        
    Returns:
        Tuple of (image_array, metadata)
    """
    image_type = detect_image_type(file_path)
    
    if image_type == 'raw':
        return read_raw_to_acescg_with_metadata(file_path, wb_temp, wb_tint)
    elif image_type == 'ldr':
        return read_ldr_to_acescg_with_metadata(file_path)
    else:
        raise ValueError(f"Unsupported image format: {file_path}")


def save_image_from_acescg(image: np.ndarray, output_path: str, quality: int = 95) -> None:
    """
    Save ACEScg image to file
    
    Args:
        image: Image in ACEScg linear space
        output_path: Output file path
        quality: JPEG quality (1-100)
    """
    from .colour import acescg_to_display
    
    # Convert to display-ready format
    display_image = acescg_to_display(image)
    
    # Save using OpenCV
    cv2.imwrite(output_path, cv2.cvtColor(display_image, cv2.COLOR_RGB2BGR), 
                [cv2.IMWRITE_JPEG_QUALITY, quality] if output_path.lower().endswith(('.jpg', '.jpeg')) else None)

