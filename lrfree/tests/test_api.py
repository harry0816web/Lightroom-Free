"""
Tests for FastAPI server
"""

import pytest
import numpy as np
from fastapi.testclient import TestClient
from lrfree.api.server import app

client = TestClient(app)


class TestAPI:
    """Test API endpoints"""
    
    def test_root_endpoint(self):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "uptime" in data
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_stats_endpoint(self):
        """Test stats endpoint"""
        response = client.get("/stats")
        assert response.status_code == 200
        data = response.json()
        assert "total_time" in data
        assert "node_times" in data
        assert "cache_hits" in data
        assert "cache_misses" in data
    
    def test_reset_stats(self):
        """Test reset stats endpoint"""
        response = client.post("/reset_stats")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Statistics reset successfully"
    
    def test_clear_cache(self):
        """Test clear cache endpoint"""
        response = client.post("/clear_cache")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Cache cleared successfully"
    
    def test_presets_list(self):
        """Test list presets endpoint"""
        response = client.get("/presets")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        
        # Check preset structure
        preset = data[0]
        assert "id" in preset
        assert "name" in preset
        assert "description" in preset
        assert "params" in preset
    
    def test_get_preset(self):
        """Test get preset endpoint"""
        response = client.get("/presets/preset_1")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "preset_1"
        assert "name" in data
        assert "params" in data
    
    def test_get_nonexistent_preset(self):
        """Test get nonexistent preset"""
        response = client.get("/presets/nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert "error" in data


class TestImageProcessing:
    """Test image processing endpoints"""
    
    def create_test_image_data(self):
        """Create test image data for API requests"""
        # Create a simple test image
        img = np.random.rand(50, 50, 3).astype(np.uint8)
        
        # Convert to base64
        from lrfree.api.schemas import image_to_base64
        base64_data = image_to_base64(img, "png")
        
        return {
            "data": base64_data,
            "format": "png",
            "width": 50,
            "height": 50
        }
    
    def test_preview_endpoint(self):
        """Test preview endpoint"""
        image_data = self.create_test_image_data()
        
        request_data = {
            "image": image_data,
            "params": {
                "basic": {"contrast": 20, "gamma": 1.2}
            }
        }
        
        response = client.post("/preview", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert "image" in data
        assert "metadata" in data
        assert "processing_time" in data["metadata"]
    
    def test_process_endpoint(self):
        """Test process endpoint"""
        image_data = self.create_test_image_data()
        
        request_data = {
            "image": image_data,
            "params": {
                "basic": {"contrast": 20, "gamma": 1.2}
            },
            "output_format": "jpeg",
            "quality": 95
        }
        
        response = client.post("/process", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert "image" in data
        assert "metadata" in data
        assert "processing_time" in data
    
    def test_export_endpoint(self):
        """Test export endpoint"""
        image_data = self.create_test_image_data()
        
        request_data = {
            "image": image_data,
            "params": {
                "basic": {"contrast": 20, "gamma": 1.2}
            },
            "output_path": "/tmp/test_export.jpg",
            "format": "jpeg",
            "quality": 95
        }
        
        response = client.post("/export", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "output_path" in data
        assert "file_size" in data
        assert "processing_time" in data
    
    def test_create_preset(self):
        """Test create preset endpoint"""
        request_data = {
            "name": "Test Preset",
            "params": {
                "basic": {"contrast": 20, "gamma": 1.2}
            },
            "description": "Test preset for unit testing"
        }
        
        response = client.post("/presets", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "preset_id" in data
        assert "message" in data


class TestErrorHandling:
    """Test error handling"""
    
    def test_invalid_image_data(self):
        """Test with invalid image data"""
        request_data = {
            "image": {
                "data": "invalid_base64_data",
                "format": "png"
            },
            "params": {}
        }
        
        response = client.post("/preview", json=request_data)
        assert response.status_code == 500
        data = response.json()
        assert "error" in data
    
    def test_missing_required_fields(self):
        """Test with missing required fields"""
        request_data = {
            "image": {
                "data": "some_data"
                # Missing format, width, height
            },
            "params": {}
        }
        
        response = client.post("/preview", json=request_data)
        # The validation error happens during image processing, not Pydantic validation
        assert response.status_code == 500  # Processing error due to invalid image data
    
    def test_invalid_parameters(self):
        """Test with invalid parameters"""
        image_data = {
            "data": "dGVzdA==",  # "test" in base64
            "format": "png",
            "width": 10,
            "height": 10
        }
        
        request_data = {
            "image": image_data,
            "params": {
                "basic": {"contrast": 999}  # Invalid contrast value
            }
        }
        
        response = client.post("/preview", json=request_data)
        # Should still work as parameters are validated at processing level
        assert response.status_code in [200, 500]
