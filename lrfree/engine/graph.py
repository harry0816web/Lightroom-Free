"""
Processing graph engine for LR-Free
"""

import numpy as np
from typing import Dict, Any, List, Optional, Protocol, Callable
import time
import hashlib
import json
from dataclasses import dataclass
from .params import ProcessingParams, GraphResult, NodeResult, CacheEntry


class Node(Protocol):
    """Protocol for processing nodes"""
    def run(self, img: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Run the node processing"""
        ...


@dataclass
class GraphNode:
    """Graph node definition"""
    name: str
    function: Callable[[np.ndarray, Dict[str, Any]], np.ndarray]
    params: Dict[str, Any]
    dependencies: List[str] = None
    enabled: bool = True


class ProcessingGraph:
    """Directed acyclic graph for image processing"""
    
    def __init__(self, cache_size: int = 100):
        self.nodes: Dict[str, GraphNode] = {}
        self.cache: Dict[str, CacheEntry] = {}
        self.cache_size = cache_size
        self.stats = {
            'total_time': 0.0,
            'node_times': {},
            'cache_hits': 0,
            'cache_misses': 0,
            'memory_usage': 0.0
        }
    
    def add_node(self, name: str, function: Callable, params: Dict[str, Any], 
                 dependencies: List[str] = None, enabled: bool = True) -> None:
        """Add a node to the graph"""
        self.nodes[name] = GraphNode(
            name=name,
            function=function,
            params=params,
            dependencies=dependencies or [],
            enabled=enabled
        )
    
    def remove_node(self, name: str) -> None:
        """Remove a node from the graph"""
        if name in self.nodes:
            del self.nodes[name]
    
    def enable_node(self, name: str) -> None:
        """Enable a node"""
        if name in self.nodes:
            self.nodes[name].enabled = True
    
    def disable_node(self, name: str) -> None:
        """Disable a node"""
        if name in self.nodes:
            self.nodes[name].enabled = False
    
    def update_node_params(self, name: str, params: Dict[str, Any]) -> None:
        """Update node parameters"""
        if name in self.nodes:
            self.nodes[name].params.update(params)
    
    def get_execution_order(self) -> List[str]:
        """Get the execution order for nodes based on dependencies"""
        # Topological sort
        visited = set()
        temp_visited = set()
        result = []
        
        def visit(node_name: str):
            if node_name in temp_visited:
                raise ValueError(f"Circular dependency detected involving {node_name}")
            if node_name in visited:
                return
            
            temp_visited.add(node_name)
            
            if node_name in self.nodes:
                node = self.nodes[node_name]
                for dep in node.dependencies:
                    if dep in self.nodes:
                        visit(dep)
            
            temp_visited.remove(node_name)
            visited.add(node_name)
            result.append(node_name)
        
        for node_name in self.nodes:
            if node_name not in visited:
                visit(node_name)
        
        return result
    
    def _generate_cache_key(self, node_name: str, input_hash: str, params: Dict[str, Any]) -> str:
        """Generate cache key for a node"""
        key_data = {
            'node': node_name,
            'input_hash': input_hash,
            'params': params
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def _get_input_hash(self, img: np.ndarray) -> str:
        """Generate hash for input image"""
        # Use a subset of the image for hashing to improve performance
        sample = img[::max(1, img.shape[0]//100), ::max(1, img.shape[1]//100)]
        return hashlib.md5(sample.tobytes()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[CacheEntry]:
        """Get result from cache"""
        if cache_key in self.cache:
            self.stats['cache_hits'] += 1
            return self.cache[cache_key]
        else:
            self.stats['cache_misses'] += 1
            return None
    
    def _add_to_cache(self, cache_key: str, image: np.ndarray, metadata: Dict[str, Any]) -> None:
        """Add result to cache"""
        if len(self.cache) >= self.cache_size:
            # Remove oldest entry
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k].timestamp)
            del self.cache[oldest_key]
        
        self.cache[cache_key] = CacheEntry(
            hash=cache_key,
            image=image.copy(),
            metadata=metadata,
            timestamp=time.time()
        )
    
    def process(self, img: np.ndarray, params: ProcessingParams) -> GraphResult:
        """Process image through the graph"""
        start_time = time.time()
        
        # Generate input hash
        input_hash = self._get_input_hash(img)
        
        # Get execution order
        execution_order = self.get_execution_order()
        
        # Process each node
        current_img = img.copy()
        node_results = {}
        processing_metadata = {}
        
        for node_name in execution_order:
            if node_name not in self.nodes or not self.nodes[node_name].enabled:
                continue
            
            node = self.nodes[node_name]
            node_start_time = time.time()
            
            # Generate cache key
            cache_key = self._generate_cache_key(node_name, input_hash, node.params)
            
            # Check cache
            cached_result = self._get_from_cache(cache_key)
            if cached_result is not None:
                current_img = cached_result.image
                node_result = NodeResult(
                    image=current_img,
                    metadata=cached_result.metadata,
                    processing_time=0.0
                )
            else:
                # Process node
                try:
                    current_img = node.function(current_img, node.params)
                    # Ensure float32 output
                    if current_img.dtype != np.float32:
                        current_img = current_img.astype(np.float32)
                    node_time = time.time() - node_start_time
                    
                    # Create node result
                    node_result = NodeResult(
                        image=current_img,
                        metadata={'node': node_name, 'params': node.params},
                        processing_time=node_time
                    )
                    
                    # Add to cache
                    self._add_to_cache(cache_key, current_img, node_result.metadata)
                    
                except Exception as e:
                    raise RuntimeError(f"Error processing node {node_name}: {str(e)}")
            
            node_results[node_name] = node_result
            self.stats['node_times'][node_name] = node_result.processing_time
        
        # Calculate total time
        total_time = time.time() - start_time
        self.stats['total_time'] = total_time
        
        # Create result
        result = GraphResult(
            image=current_img,
            metadata=processing_metadata,
            node_results=node_results,
            total_time=total_time
        )
        
        return result
    
    def clear_cache(self) -> None:
        """Clear the processing cache"""
        self.cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get processing statistics"""
        return self.stats.copy()
    
    def reset_stats(self) -> None:
        """Reset processing statistics"""
        self.stats = {
            'total_time': 0.0,
            'node_times': {},
            'cache_hits': 0,
            'cache_misses': 0,
            'memory_usage': 0.0
        }


def create_default_pipeline() -> ProcessingGraph:
    """Create the default processing pipeline"""
    from ..core import (
        white_balance, exposure, levels, contrast, gamma, tone_curve,
        hsl_mixer, three_way_grading, dehaze, vibrance_saturation
    )
    
    graph = ProcessingGraph()
    
    # Add nodes in processing order
    graph.add_node('white_balance', white_balance, {}, [])
    graph.add_node('exposure', exposure, {}, ['white_balance'])
    graph.add_node('levels', levels, {}, ['exposure'])
    graph.add_node('contrast', contrast, {}, ['levels'])
    graph.add_node('gamma', gamma, {}, ['contrast'])
    graph.add_node('tone_curve', tone_curve, {}, ['gamma'])
    graph.add_node('hsl_mixer', hsl_mixer, {}, ['tone_curve'])
    graph.add_node('grading', three_way_grading, {}, ['hsl_mixer'])
    graph.add_node('dehaze', dehaze, {}, ['grading'])
    graph.add_node('vibrance', vibrance_saturation, {}, ['dehaze'])
    
    return graph


def create_custom_pipeline(node_configs: List[Dict[str, Any]]) -> ProcessingGraph:
    """Create a custom processing pipeline from configuration"""
    graph = ProcessingGraph()
    
    for config in node_configs:
        name = config['name']
        function = config['function']
        params = config.get('params', {})
        dependencies = config.get('dependencies', [])
        enabled = config.get('enabled', True)
        
        graph.add_node(name, function, params, dependencies, enabled)
    
    return graph
