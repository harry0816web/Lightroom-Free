"""
Command-line interface for LR-Free
"""

import click
import json
import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any

from lrfree.engine.graph import create_default_pipeline
from lrfree.engine.params import SidecarV1, ProcessingParams
from lrfree.core.io_raw import read_raw_to_acescg_with_metadata
from lrfree.core.io_ldr import read_image_to_acescg, save_image_from_acescg
from lrfree.core.colour import acescg_to_display


@click.group()
@click.version_option(version="0.2.0")
def main():
    """LR-Free: A Python-first, non-destructive photo processing engine"""
    pass


@main.command()
@click.argument('input_path', type=click.Path(exists=True))
@click.option('--sidecar', '-s', type=click.Path(), help='Sidecar JSON file')
@click.option('--out', '-o', type=click.Path(), help='Output file path')
@click.option('--format', '-f', default='jpeg', type=click.Choice(['jpeg', 'png', 'tiff']), help='Output format')
@click.option('--quality', '-q', default=95, type=click.IntRange(1, 100), help='Output quality (1-100)')
@click.option('--preview-size', type=(int, int), help='Preview size (width height)')
def preview(input_path: str, sidecar: Optional[str], out: Optional[str], 
           format: str, quality: int, preview_size: Optional[tuple]):
    """Create a preview of processed image"""
    try:
        # Load sidecar if provided
        if sidecar and os.path.exists(sidecar):
            with open(sidecar, 'r') as f:
                sidecar_data = json.load(f)
            params = SidecarV1(**sidecar_data).to_processing_params()
        else:
            # Create default parameters
            params = SidecarV1.create_template(input_path).to_processing_params()
        
        # Read image
        click.echo(f"Reading image: {input_path}")
        img, metadata = read_image_to_acescg(input_path)
        
        # Resize if preview size specified
        if preview_size:
            from PIL import Image
            pil_img = Image.fromarray((img * 255).astype('uint8'))
            pil_img = pil_img.resize(preview_size, Image.Resampling.LANCZOS)
            img = np.array(pil_img).astype('float32') / 255.0
        
        # Create processing graph
        graph = create_default_pipeline()
        
        # Process image
        click.echo("Processing image...")
        result = graph.process(img, params)
        
        # Convert to display format
        display_img = acescg_to_display(result.image)
        
        # Save or display
        if out:
            save_image_from_acescg(result.image, out, quality)
            click.echo(f"Preview saved to: {out}")
        else:
            # Display using system default image viewer
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=f'.{format}', delete=False) as tmp:
                save_image_from_acescg(result.image, tmp.name, quality)
                click.echo(f"Opening preview: {tmp.name}")
                os.system(f"open {tmp.name}" if sys.platform == "darwin" else f"xdg-open {tmp.name}")
        
        click.echo(f"Processing completed in {result.total_time:.2f} seconds")
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


@main.command()
@click.argument('input_path', type=click.Path(exists=True))
@click.option('--sidecar', '-s', type=click.Path(), help='Sidecar JSON file')
@click.option('--out', '-o', required=True, type=click.Path(), help='Output file path')
@click.option('--format', '-f', default='jpeg', type=click.Choice(['jpeg', 'png', 'tiff']), help='Output format')
@click.option('--quality', '-q', default=95, type=click.IntRange(1, 100), help='Output quality (1-100)')
def export(input_path: str, sidecar: Optional[str], out: str, format: str, quality: int):
    """Export processed image to file"""
    try:
        # Load sidecar if provided
        if sidecar and os.path.exists(sidecar):
            with open(sidecar, 'r') as f:
                sidecar_data = json.load(f)
            params = SidecarV1(**sidecar_data).to_processing_params()
        else:
            # Create default parameters
            params = SidecarV1.create_template(input_path).to_processing_params()
        
        # Read image
        click.echo(f"Reading image: {input_path}")
        img, metadata = read_image_to_acescg(input_path)
        
        # Create processing graph
        graph = create_default_pipeline()
        
        # Process image
        click.echo("Processing image...")
        result = graph.process(img, params)
        
        # Save image
        save_image_from_acescg(result.image, out, quality)
        
        click.echo(f"Image exported to: {out}")
        click.echo(f"Processing completed in {result.total_time:.2f} seconds")
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


@main.command()
@click.argument('input_path', type=click.Path(exists=True))
@click.option('--out', '-o', type=click.Path(), help='Output sidecar file path')
def make_sidecar(input_path: str, out: Optional[str]):
    """Create a template sidecar JSON file"""
    try:
        # Create template sidecar
        sidecar = SidecarV1.create_template(input_path)
        
        # Output to file or stdout
        if out:
            sidecar.to_file(out)
            click.echo(f"Sidecar template created: {out}")
        else:
            click.echo(json.dumps(sidecar.dict(), indent=2))
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


@main.command()
@click.argument('input_path', type=click.Path(exists=True))
def analyze(input_path: str):
    """Analyze image and show metadata"""
    try:
        # Read image metadata
        img, metadata = read_image_to_acescg(input_path)
        
        click.echo(f"Image: {input_path}")
        click.echo(f"Size: {img.shape[1]}x{img.shape[0]}")
        click.echo(f"Channels: {img.shape[2]}")
        click.echo(f"Data type: {img.dtype}")
        
        # Show metadata
        if metadata:
            click.echo("\nMetadata:")
            for key, value in metadata.items():
                click.echo(f"  {key}: {value}")
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


@main.command()
@click.option('--host', default='0.0.0.0', help='Host to bind to')
@click.option('--port', default=8000, type=int, help='Port to bind to')
@click.option('--reload', is_flag=True, help='Enable auto-reload')
def serve(host: str, port: int, reload: bool):
    """Start the FastAPI server"""
    try:
        import uvicorn
        click.echo(f"Starting LR-Free server on {host}:{port}")
        uvicorn.run("lrfree.api.server:app", host=host, port=port, reload=reload)
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


@main.command()
@click.argument('preset_name')
@click.option('--out', '-o', type=click.Path(), help='Output preset file path')
def create_preset(preset_name: str, out: Optional[str]):
    """Create a preset from current settings"""
    try:
        # This would be implemented to create presets
        # For now, just create a basic preset
        preset = {
            "name": preset_name,
            "description": f"Custom preset: {preset_name}",
            "params": {
                "basic": {"contrast": 0, "gamma": 1.0},
                "grading": {"shadows": {"hue": 0, "sat": 0}}
            }
        }
        
        if out:
            with open(out, 'w') as f:
                json.dump(preset, f, indent=2)
            click.echo(f"Preset created: {out}")
        else:
            click.echo(json.dumps(preset, indent=2))
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


@main.command()
@click.argument('sidecar_path', type=click.Path(exists=True))
@click.option('--param', '-p', multiple=True, help='Parameter to update (key=value)')
def update_sidecar(sidecar_path: str, param: tuple):
    """Update sidecar parameters"""
    try:
        # Load existing sidecar
        with open(sidecar_path, 'r') as f:
            sidecar_data = json.load(f)
        
        sidecar = SidecarV1(**sidecar_data)
        
        # Update parameters
        for p in param:
            if '=' not in p:
                click.echo(f"Invalid parameter format: {p}. Use key=value", err=True)
                continue
            
            key, value = p.split('=', 1)
            
            # Parse value
            try:
                if value.lower() in ('true', 'false'):
                    value = value.lower() == 'true'
                elif value.isdigit():
                    value = int(value)
                elif '.' in value and value.replace('.', '').isdigit():
                    value = float(value)
            except ValueError:
                pass  # Keep as string
            
            # Update sidecar (simplified - would need proper nested update)
            if hasattr(sidecar, key):
                setattr(sidecar, key, value)
        
        # Save updated sidecar
        sidecar.to_file(sidecar_path)
        click.echo(f"Sidecar updated: {sidecar_path}")
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
