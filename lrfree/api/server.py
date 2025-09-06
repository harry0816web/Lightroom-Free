"""
FastAPI server for LR-Free
"""

import time
import os
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import ValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from PIL import Image
import io

from .schemas import *
from ..engine.graph import ProcessingGraph, create_default_pipeline
from ..engine.params import SidecarV1, ProcessingParams
from ..core.io_raw import read_raw_metadata, get_raw_histogram, estimate_white_balance
from ..core.io_ldr import read_image_to_acescg, save_image_from_acescg
from ..core.colour import acescg_to_display

# Create FastAPI app
app = FastAPI(
    title="LR-Free API",
    description="A Python-first, non-destructive photo processing engine",
    version="0.2.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global processing graph
processing_graph: Optional[ProcessingGraph] = None
start_time = time.time()

# Initialize processing graph
@app.on_event("startup")
async def startup_event():
    global processing_graph
    processing_graph = create_default_pipeline()

# Ensure processing graph is initialized
def get_processing_graph():
    global processing_graph
    if processing_graph is None:
        processing_graph = create_default_pipeline()
    return processing_graph


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint with health check"""
    return HealthResponse(
        status="healthy",
        version="0.2.0",
        uptime=time.time() - start_time
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        version="0.2.0",
        uptime=time.time() - start_time
    )


@app.post("/preview", response_model=PreviewResponse)
async def create_preview(request: PreviewRequest):
    """Create a preview of processed image"""
    try:
        # Convert base64 image to numpy array
        img = base64_to_image(request.image.data)
        
        # Resize if requested
        if request.size:
            img = resize_image(img, request.size)
        
        # Convert to ACEScg (assuming input is already in sRGB)
        from lrfree.core.colour import srgb_to_acescg, srgb_to_linear
        img_linear = srgb_to_linear(img.astype(np.float32) / 255.0)
        acescg_img = srgb_to_acescg(img_linear)
        
        # Create processing parameters
        params = ProcessingParams(
            input={"path": "lrfree/tests/temp.JPG", "type": "ldr"},
            **request.params
        )
        
        # Process image
        graph = get_processing_graph()
        result = graph.process(acescg_img, params)
        
        # Convert to display format
        display_img = acescg_to_display(result.image)
        
        # Create response
        response = PreviewResponse(
            image=create_image_data(display_img, request.image.format),
            metadata={
                "processing_time": result.total_time,
                "node_results": {name: {"time": node.processing_time} 
                               for name, node in result.node_results.items()}
            }
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preview generation failed: {str(e)}")


@app.post("/process", response_model=ProcessingResponse)
async def process_image(request: ProcessingRequest):
    """Process image with given parameters"""
    try:
        # Convert base64 image to numpy array
        img = base64_to_image(request.image.data)
        
        # Convert to ACEScg (assuming input is already in sRGB)
        from lrfree.core.colour import srgb_to_acescg, srgb_to_linear
        img_linear = srgb_to_linear(img.astype(np.float32) / 255.0)
        acescg_img = srgb_to_acescg(img_linear)
        
        # Create processing parameters
        params = ProcessingParams(
            input={"path": "uploaded_image", "type": "ldr"},
            **request.params
        )
        
        # Process image
        graph = get_processing_graph()
        result = graph.process(acescg_img, params)
        
        # Convert to display format
        display_img = acescg_to_display(result.image)
        
        # Create response
        response = ProcessingResponse(
            image=create_image_data(display_img, request.output_format, request.quality),
            metadata={
                "processing_time": result.total_time,
                "node_results": {name: {"time": node.processing_time} 
                               for name, node in result.node_results.items()}
            },
            processing_time=result.total_time
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image processing failed: {str(e)}")


@app.post("/analyze/raw_info", response_model=RawInfoResponse)
async def analyze_raw_info(request: RawInfoRequest):
    """Analyze RAW file and return metadata"""
    try:
        if not os.path.exists(request.file_path):
            raise HTTPException(status_code=404, detail="RAW file not found")
        
        # Get RAW metadata
        metadata = read_raw_metadata(request.file_path)
        
        # Get histogram
        histogram = get_raw_histogram(request.file_path)
        
        # Estimate white balance
        temp, tint = estimate_white_balance(request.file_path)
        
        return RawInfoResponse(
            metadata=metadata,
            histogram=histogram,
            white_balance={"temperature": temp, "tint": tint}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAW analysis failed: {str(e)}")


@app.post("/export", response_model=ExportResponse)
async def export_image(request: ExportRequest):
    """Export processed image to file"""
    try:
        # Convert base64 image to numpy array
        img = base64_to_image(request.image.data)
        
        # Convert to ACEScg (assuming input is already in sRGB)
        from lrfree.core.colour import srgb_to_acescg, srgb_to_linear
        img_linear = srgb_to_linear(img.astype(np.float32) / 255.0)
        acescg_img = srgb_to_acescg(img_linear)
        
        # Create processing parameters
        params = ProcessingParams(
            input={"path": "uploaded_image", "type": "ldr"},
            **request.params
        )
        
        # Process image
        graph = get_processing_graph()
        result = graph.process(acescg_img, params)
        
        # Convert to display format
        display_img = acescg_to_display(result.image)
        
        # Save image
        save_image_from_acescg(result.image, request.output_path, request.quality)
        
        # Get file size
        file_size = os.path.getsize(request.output_path)
        
        return ExportResponse(
            success=True,
            output_path=request.output_path,
            file_size=file_size,
            processing_time=result.total_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image export failed: {str(e)}")


@app.post("/presets", response_model=PresetResponse)
async def create_preset(request: PresetRequest):
    """Create a new preset"""
    try:
        # In a real implementation, you would save the preset to a database
        preset_id = f"preset_{int(time.time())}"
        
        return PresetResponse(
            success=True,
            preset_id=preset_id,
            message="Preset created successfully"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preset creation failed: {str(e)}")


@app.get("/presets", response_model=List[Dict[str, Any]])
async def list_presets():
    """List available presets"""
    # In a real implementation, you would fetch from a database
    return [
        {
            "id": "preset_1",
            "name": "Vintage",
            "description": "Vintage film look",
            "params": {
                "basic": {"contrast": 20, "gamma": 1.2},
                "grading": {"shadows": {"hue": 45, "sat": 10}}
            }
        },
        {
            "id": "preset_2", 
            "name": "High Contrast",
            "description": "High contrast black and white",
            "params": {
                "basic": {"contrast": 50, "gamma": 1.1},
                "hsl": {"mode": "oklab", "lum": [0, 0, 0, 0, 0, 0, 0, 0, 0]}
            }
        }
    ]


@app.get("/presets/{preset_id}", response_model=Dict[str, Any])
async def get_preset(preset_id: str):
    """Get a specific preset"""
    # In a real implementation, you would fetch from a database
    if preset_id == "preset_1":
        return {
            "id": "preset_1",
            "name": "Vintage",
            "description": "Vintage film look",
            "params": {
                "basic": {"contrast": 20, "gamma": 1.2},
                "grading": {"shadows": {"hue": 45, "sat": 10}}
            }
        }
    else:
        raise HTTPException(status_code=404, detail="Preset not found")


@app.get("/stats", response_model=Dict[str, Any])
async def get_stats():
    """Get processing statistics"""
    graph = get_processing_graph()
    return graph.get_stats()


@app.post("/reset_stats")
async def reset_stats():
    """Reset processing statistics"""
    graph = get_processing_graph()
    graph.reset_stats()
    return {"message": "Statistics reset successfully"}


@app.post("/clear_cache")
async def clear_cache():
    """Clear processing cache"""
    graph = get_processing_graph()
    graph.clear_cache()
    return {"message": "Cache cleared successfully"}


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail,
            code=str(exc.status_code)
        ).dict()
    )


@app.exception_handler(ValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            error="Validation error",
            detail=str(exc),
            code="422"
        ).dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            detail=str(exc),
            code="500"
        ).dict()
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
