"""
Tests for I/O modules
"""

import pytest
import numpy as np
import tempfile
import os
from PIL import Image

from lrfree.core.io_ldr import read_ldr_to_acescg, save_image_from_acescg
from lrfree.core.colour import acescg_to_display


class TestLDRIO:
    """Test LDR I/O functionality"""
    
    def test_read_ldr_to_acescg(self):
        """Test reading LDR image to ACEScg"""
        # Create a test image
        test_img = np.random.rand(100, 100, 3).astype(np.float32)
        test_img_uint8 = (test_img * 255).astype(np.uint8)
        
        # Save as temporary PNG
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            pil_img = Image.fromarray(test_img_uint8)
            pil_img.save(tmp.name)
            
            try:
                # Read image
                result = read_ldr_to_acescg(tmp.name)
                
                # Check shape and type
                assert result.shape == (100, 100, 3)
                assert result.dtype == np.float32
                assert np.all(result >= 0.0)
                
            finally:
                os.unlink(tmp.name)
    
    def test_save_image_from_acescg(self):
        """Test saving ACEScg image"""
        # Create test image
        test_img = np.random.rand(50, 50, 3).astype(np.float32)
        
        # Save image
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            try:
                save_image_from_acescg(test_img, tmp.name, quality=95)
                
                # Check file exists
                assert os.path.exists(tmp.name)
                
                # Check file size
                assert os.path.getsize(tmp.name) > 0
                
            finally:
                os.unlink(tmp.name)
    
    def test_acescg_to_display(self):
        """Test ACEScg to display conversion"""
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Convert to display
        display_img = acescg_to_display(test_img)
        
        # Check output
        assert display_img.shape == (10, 10, 3)
        assert display_img.dtype == np.uint8
        assert np.all(display_img >= 0)
        assert np.all(display_img <= 255)


class TestColorTransforms:
    """Test color transformation functions"""
    
    def test_srgb_to_linear(self):
        """Test sRGB to linear conversion"""
        from lrfree.core.colour import srgb_to_linear, linear_to_srgb
        
        # Test round trip
        srgb = np.random.rand(10, 10, 3).astype(np.float32)
        linear = srgb_to_linear(srgb)
        srgb_back = linear_to_srgb(linear)
        
        # Should be close to original
        assert np.allclose(srgb, srgb_back, atol=1e-6)
    
    def test_acescg_conversion(self):
        """Test ACEScg conversion"""
        from lrfree.core.colour import srgb_to_acescg, acescg_to_srgb
        
        # Test round trip
        srgb = np.random.rand(10, 10, 3).astype(np.float32)
        acescg = srgb_to_acescg(srgb)
        srgb_back = acescg_to_srgb(acescg)
        
        # Should be close to original
        assert np.allclose(srgb, srgb_back, atol=1e-3)

