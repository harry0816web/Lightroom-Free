"""
Tests for processing pipeline
"""

import pytest
import numpy as np
from lrfree.engine.graph import create_default_pipeline
from lrfree.engine.params import ProcessingParams, InputParams


class TestProcessingGraph:
    """Test processing graph functionality"""
    
    def test_create_default_pipeline(self):
        """Test creating default pipeline"""
        graph = create_default_pipeline()
        
        # Check that graph has nodes
        assert len(graph.nodes) > 0
        
        # Check execution order
        order = graph.get_execution_order()
        assert len(order) == len(graph.nodes)
        assert len(set(order)) == len(order)  # No duplicates
    
    def test_process_image(self):
        """Test processing an image through the pipeline"""
        # Create test image
        test_img = np.random.rand(50, 50, 3).astype(np.float32)
        
        # Create processing parameters
        params = ProcessingParams(
            input=InputParams(path="test.jpg", type="ldr")
        )
        
        # Create graph
        graph = create_default_pipeline()
        
        # Process image
        result = graph.process(test_img, params)
        
        # Check result
        assert result.image.shape == test_img.shape
        assert result.image.dtype == np.float32
        assert result.total_time > 0
        assert len(result.node_results) > 0
    
    def test_cache_functionality(self):
        """Test caching functionality"""
        # Create test image
        test_img = np.random.rand(30, 30, 3).astype(np.float32)
        
        # Create processing parameters
        params = ProcessingParams(
            input=InputParams(path="test.jpg", type="ldr")
        )
        
        # Create graph
        graph = create_default_pipeline()
        
        # Process image twice
        result1 = graph.process(test_img, params)
        result2 = graph.process(test_img, params)
        
        # Second processing should be faster due to caching
        assert result2.total_time <= result1.total_time
        
        # Check cache stats
        stats = graph.get_stats()
        assert stats['cache_hits'] > 0
    
    def test_node_enable_disable(self):
        """Test enabling/disabling nodes"""
        # Create test image
        test_img = np.random.rand(20, 20, 3).astype(np.float32)
        
        # Create processing parameters
        params = ProcessingParams(
            input=InputParams(path="test.jpg", type="ldr")
        )
        
        # Create graph
        graph = create_default_pipeline()
        
        # Disable a node
        graph.disable_node('contrast')
        
        # Process image
        result = graph.process(test_img, params)
        
        # Check that disabled node is not in results
        assert 'contrast' not in result.node_results
        
        # Re-enable node
        graph.enable_node('contrast')
        
        # Process again
        result2 = graph.process(test_img, params)
        
        # Check that node is now in results
        assert 'contrast' in result2.node_results


class TestProcessingNodes:
    """Test individual processing nodes"""
    
    def test_white_balance(self):
        """Test white balance node"""
        from lrfree.core.wb import white_balance
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {'temp': 6000.0, 'tint': 10.0}
        result = white_balance(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
    
    def test_exposure(self):
        """Test exposure node"""
        from lrfree.core.exposure import exposure
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {'ev': 1.0}
        result = exposure(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
        
        # Check that exposure was applied
        assert not np.allclose(result, test_img)
    
    def test_contrast(self):
        """Test contrast node"""
        from lrfree.core.contrast import contrast
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {'contrast': 20.0}
        result = contrast(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
    
    def test_gamma(self):
        """Test gamma node"""
        from lrfree.core.gamma import gamma
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {'gamma': 1.2}
        result = gamma(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
    
    def test_levels(self):
        """Test levels node"""
        from lrfree.core.levels import levels
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {'blacks': 10.0, 'whites': -10.0}
        result = levels(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
    
    def test_tone_curve(self):
        """Test tone curve node"""
        from lrfree.core.tonecurve import tone_curve
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {'points': [[0, 0], [0.5, 0.5], [1, 1]]}
        result = tone_curve(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
    
    def test_hsl_mixer(self):
        """Test HSL mixer node"""
        from lrfree.core.hsl import hsl_mixer
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {
            'mode': 'oklab',
            'hue': [0] * 9,
            'sat': [10] * 9,
            'lum': [0] * 9
        }
        result = hsl_mixer(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
    
    def test_three_way_grading(self):
        """Test three-way grading node"""
        from lrfree.core.grading import three_way_grading
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {
            'shadows': {'hue': 45, 'sat': 10},
            'midtones': {'hue': 0, 'sat': 0},
            'highlights': {'hue': -45, 'sat': 5},
            'balance': 0.0
        }
        result = three_way_grading(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
    
    def test_dehaze(self):
        """Test dehaze node"""
        from lrfree.core.dehaze import dehaze
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {'strength': 50.0}
        result = dehaze(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype
    
    def test_vibrance_saturation(self):
        """Test vibrance and saturation node"""
        from lrfree.core.vibrance import vibrance_saturation
        
        # Create test image
        test_img = np.random.rand(10, 10, 3).astype(np.float32)
        
        # Test with different parameters
        params = {'vibrance': 20.0, 'saturation': 10.0}
        result = vibrance_saturation(test_img, params)
        
        # Check output
        assert result.shape == test_img.shape
        assert result.dtype == test_img.dtype

