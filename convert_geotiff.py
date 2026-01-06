"""
Convert Google Earth Engine GeoTIFF to PNG/NumPy for road planning.

This script converts GeoTIFF files exported from Google Earth Engine
into PNG images or NumPy arrays that can be used with the road planning system.
"""

import numpy as np
from PIL import Image
import sys
import os

try:
    import rasterio
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False
    print("Warning: rasterio not available. Install with: pip install rasterio")
    print("Falling back to PIL-only method (may not work for all GeoTIFF files)")


def convert_geotiff_to_png(geotiff_path, output_path=None, normalize=True):
    """
    Convert GeoTIFF from Earth Engine to PNG format.
    
    Parameters:
    -----------
    geotiff_path : str
        Path to GeoTIFF file
    output_path : str, optional
        Output PNG path (default: same name with .png extension)
    normalize : bool
        Whether to normalize pixel values to 0-255
    
    Returns:
    --------
    rgb : np.ndarray
        RGB image array (H, W, 3) with values 0-255
    """
    if not os.path.exists(geotiff_path):
        raise FileNotFoundError(f"GeoTIFF file not found: {geotiff_path}")
    
    if RASTERIO_AVAILABLE:
        # Use rasterio for proper GeoTIFF reading
        with rasterio.open(geotiff_path) as src:
            print(f"Reading GeoTIFF: {src.width}x{src.height}, {src.count} bands")
            
            # Read RGB bands
            if src.count >= 3:
                # Read as RGB (bands 1, 2, 3)
                red = src.read(1)
                green = src.read(2)
                blue = src.read(3)
                
                # Stack into RGB image
                rgb = np.stack([red, green, blue], axis=2)
            elif src.count == 1:
                # Single band, convert to grayscale RGB
                data = src.read(1)
                rgb = np.stack([data, data, data], axis=2)
            else:
                raise ValueError(f"Unexpected number of bands: {src.count}")
            
            # Handle nodata values
            if src.nodata is not None:
                rgb[rgb == src.nodata] = 0
            
    else:
        # Fallback: try PIL (may not work for all GeoTIFF files)
        print("Using PIL fallback method...")
        try:
            img = Image.open(geotiff_path)
            rgb = np.array(img)
            
            # If grayscale, convert to RGB
            if len(rgb.shape) == 2:
                rgb = np.stack([rgb, rgb, rgb], axis=2)
            elif rgb.shape[2] == 1:
                rgb = np.repeat(rgb, 3, axis=2)
            elif rgb.shape[2] > 3:
                # Take first 3 channels
                rgb = rgb[:, :, :3]
        except Exception as e:
            raise ValueError(
                f"Could not read GeoTIFF with PIL. Install rasterio for better support: {e}\n"
                "Install with: pip install rasterio"
            )
    
    # Normalize to 0-255 (16-bit to 8-bit)
    if normalize:
        if rgb.max() > 255:
            # 16-bit data, normalize to 8-bit
            print(f"Normalizing from {rgb.min()}-{rgb.max()} to 0-255")
            rgb = ((rgb - rgb.min()) / (rgb.max() - rgb.min() + 1e-10) * 255).astype(np.uint8)
        else:
            rgb = rgb.astype(np.uint8)
    else:
        # Keep original values but ensure uint8
        rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    
    # Save as PNG
    if output_path is None:
        output_path = geotiff_path.replace('.tif', '.png').replace('.tiff', '.png')
        if output_path == geotiff_path:
            output_path = geotiff_path + '.png'
    
    img = Image.fromarray(rgb)
    img.save(output_path)
    print(f"Converted to PNG: {output_path}")
    print(f"  Image size: {rgb.shape[1]}x{rgb.shape[0]} pixels")
    print(f"  Value range: {rgb.min()}-{rgb.max()}")
    
    return rgb


def convert_geotiff_to_numpy(geotiff_path, output_path=None):
    """
    Convert GeoTIFF to NumPy array format.
    
    Parameters:
    -----------
    geotiff_path : str
        Path to GeoTIFF file
    output_path : str, optional
        Output .npy path (default: same name with .npy extension)
    
    Returns:
    --------
    rgb : np.ndarray
        RGB image array (H, W, 3) normalized to 0-1
    """
    rgb = convert_geotiff_to_png(geotiff_path, normalize=True)
    
    # Normalize to 0-1 for NumPy format
    rgb_float = rgb.astype(np.float32) / 255.0
    
    # Save as NumPy array
    if output_path is None:
        output_path = geotiff_path.replace('.tif', '.npy').replace('.tiff', '.npy')
        if output_path == geotiff_path:
            output_path = geotiff_path + '.npy'
    
    np.save(output_path, rgb_float)
    print(f"Saved as NumPy array: {output_path}")
    
    return rgb_float


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("=" * 60)
        print("GeoTIFF to PNG/NumPy Converter")
        print("=" * 60)
        print("\nUsage:")
        print("  python convert_geotiff.py <geotiff_file> [output_file]")
        print("\nExamples:")
        print("  python convert_geotiff.py bangalore_sentinel2_rgb.tif")
        print("  python convert_geotiff.py bangalore_sentinel2_rgb.tif bangalore.png")
        print("  python convert_geotiff.py bangalore_sentinel2_rgb.tif bangalore.npy")
        print("\nOptions:")
        print("  - Output .png: Creates PNG image (default)")
        print("  - Output .npy: Creates NumPy array (0-1 normalized)")
        print("\nNote: For best results, install rasterio:")
        print("  pip install rasterio")
        sys.exit(1)
    
    geotiff_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    print("=" * 60)
    print("Converting GeoTIFF to usable format")
    print("=" * 60)
    print()
    
    try:
        if output_path and output_path.endswith('.npy'):
            # Convert to NumPy
            convert_geotiff_to_numpy(geotiff_path, output_path)
        else:
            # Convert to PNG
            convert_geotiff_to_png(geotiff_path, output_path)
        
        print("\n" + "=" * 60)
        print("Conversion complete!")
        print("=" * 60)
        print("\nNext steps:")
        if output_path and output_path.endswith('.npy'):
            print(f"  1. Use directly: python bangalore_example.py {output_path}")
        else:
            png_path = output_path or geotiff_path.replace('.tif', '.png').replace('.tiff', '.png')
            print(f"  1. Prepare data: python prepare_bangalore_data.py {png_path}")
            print(f"  2. Run planning: python bangalore_example.py bangalore_formatted.npy")
        
    except Exception as e:
        print(f"\nError: {e}")
        print("\nTroubleshooting:")
        print("  - Make sure the GeoTIFF file exists and is readable")
        print("  - Install rasterio for better GeoTIFF support: pip install rasterio")
        print("  - Check that the file is a valid GeoTIFF from Earth Engine")
        sys.exit(1)

