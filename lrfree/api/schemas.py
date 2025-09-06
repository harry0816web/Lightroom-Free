"""
API schemas for LR-Free FastAPI server
"""

from typing import Dict, Any, List, Optional, Union
from pydantic import BaseModel, Field
import base64
from io import BytesIO
from PIL import Image
import numpy as np


class ImageData(BaseModel):
    """Image data for API requests"""
    data: str = Field(description="Base64 encoded image data")
    format: str = Field(default="png", description="Image format (png, jpeg)")
    width: Optional[int] = Field(default=None, description="Image width")
    height: Optional[int] = Field(default=None, description="Image height")


class ProcessingRequest(BaseModel):
    """Request for image processing"""
    image: ImageData = Field(description="Input image data")
    params: Dict[str, Any] = Field(default_factory=dict, description="Processing parameters")
    output_format: str = Field(default="png", description="Output format")
    quality: int = Field(default=95, ge=1, le=100, description="Output quality (1-100)")


class ProcessingResponse(BaseModel):
    """Response from image processing"""
    image: ImageData = Field(description="Processed image data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Processing metadata")
    processing_time: float = Field(description="Processing time in seconds")


class PreviewRequest(BaseModel):
    """Request for image preview"""
    image: ImageData = Field(description="Input image data")
    params: Dict[str, Any] = Field(default_factory=dict, description="Processing parameters")
    size: Optional[tuple[int, int]] = Field(default=None, description="Preview size (width, height)")


class PreviewResponse(BaseModel):
    """Response from image preview"""
    image: ImageData = Field(description="Preview image data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Processing metadata")


class RawInfoRequest(BaseModel):
    """Request for RAW file information"""
    file_path: str = Field(description="Path to RAW file")


class RawInfoResponse(BaseModel):
    """Response with RAW file information"""
    metadata: Dict[str, Any] = Field(description="RAW file metadata")
    histogram: Dict[str, List[int]] = Field(description="RAW histogram data")
    white_balance: Dict[str, float] = Field(description="Estimated white balance")


class ExportRequest(BaseModel):
    """Request for image export"""
    image: ImageData = Field(description="Input image data")
    params: Dict[str, Any] = Field(default_factory=dict, description="Processing parameters")
    output_path: str = Field(description="Output file path")
    format: str = Field(default="jpeg", description="Output format")
    quality: int = Field(default=95, ge=1, le=100, description="Output quality")


class ExportResponse(BaseModel):
    """Response from image export"""
    success: bool = Field(description="Export success status")
    output_path: str = Field(description="Output file path")
    file_size: int = Field(description="Output file size in bytes")
    processing_time: float = Field(description="Processing time in seconds")


class PresetRequest(BaseModel):
    """Request for preset creation"""
    name: str = Field(description="Preset name")
    params: Dict[str, Any] = Field(description="Preset parameters")
    description: Optional[str] = Field(default=None, description="Preset description")


class PresetResponse(BaseModel):
    """Response from preset operations"""
    success: bool = Field(description="Operation success status")
    preset_id: Optional[str] = Field(default=None, description="Preset ID")
    message: Optional[str] = Field(default=None, description="Response message")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(description="Service status")
    version: str = Field(description="Service version")
    uptime: float = Field(description="Service uptime in seconds")


class ErrorResponse(BaseModel):
    """Error response"""
    error: str = Field(description="Error message")
    detail: Optional[str] = Field(default=None, description="Error details")
    code: Optional[str] = Field(default=None, description="Error code")


def image_to_base64(img: np.ndarray, format: str = "png", quality: int = 95) -> str:
    """Convert numpy image array to base64 string"""
    # Convert to PIL Image
    if img.dtype != np.uint8:
        img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    
    pil_img = Image.fromarray(img)
    
    # Convert to base64
    buffer = BytesIO()
    if format.lower() == "jpeg":
        pil_img.save(buffer, format="JPEG", quality=quality)
    else:
        pil_img.save(buffer, format="PNG")
    
    buffer.seek(0)
    img_data = buffer.getvalue()
    img_base64 = base64.b64encode(img_data).decode()
    
    return img_base64


def base64_to_image(base64_str: str) -> np.ndarray:
    """Convert base64 string to numpy image array"""
    # Decode base64
    img_data = base64.b64decode(base64_str)
    
    # Convert to PIL Image
    pil_img = Image.open(BytesIO(img_data))
    
    # Convert to numpy array
    img_array = np.array(pil_img)
    
    return img_array


def create_image_data(img: np.ndarray, format: str = "png", quality: int = 95) -> ImageData:
    """Create ImageData from numpy array"""
    base64_data = image_to_base64(img, format, quality)
    height, width = img.shape[:2]
    
    return ImageData(
        data=base64_data,
        format=format,
        width=width,
        height=height
    )


def resize_image(img: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Resize image to specified size"""
    from PIL import Image
    
    # Convert to PIL Image
    pil_img = Image.fromarray(img)
    
    # Resize
    resized = pil_img.resize(size, Image.Resampling.LANCZOS)
    
    # Convert back to numpy
    return np.array(resized)

