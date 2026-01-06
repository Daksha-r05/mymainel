"""
Script to prepare real Bangalore satellite data for road planning.

This script segments roads, unused land, and green cover from satellite imagery
and converts it to the format required by the road planning system.
"""

import numpy as np
from PIL import Image
import os
import sys

# Try to import optional dependencies
try:
    from skimage import filters, morphology, segmentation
    SKIMAGE_AVAILABLE = True
except ImportError:
    SKIMAGE_AVAILABLE = False
    print("Warning: scikit-image not available. Using basic segmentation methods.")


def segment_roads_from_satellite(satellite_image):
    """
    Segment roads from satellite imagery using image processing.
    
    Parameters:
    -----------
    satellite_image : np.ndarray, shape (H, W, 3)
        RGB satellite image (0-255 or 0-1)
    
    Returns:
    --------
    road_mask : np.ndarray, shape (H, W), dtype=bool
        Binary mask of roads
    """
    # Normalize to 0-1 if needed
    if satellite_image.max() > 1.0:
        satellite_image = satellite_image.astype(np.float32) / 255.0
    
    # Convert to grayscale
    gray = np.mean(satellite_image, axis=2)
    
    # Roads are typically:
    # - Light colored (high intensity)
    # - Linear features
    # - Low vegetation index
    
    # Method 1: Intensity-based thresholding (balanced)
    # Roads are usually lighter than vegetation but darker than buildings
    road_mask_intensity = (gray > 0.4) & (gray < 0.7)
    
    if SKIMAGE_AVAILABLE:
        # Method 2: Edge detection for linear features (roads are linear)
        edges = filters.sobel(gray)
        edge_threshold = filters.threshold_otsu(edges) if edges.max() > 0 else 0.1
        linear_features = edges > edge_threshold * 0.4  # Balanced threshold
        
        # Method 3: Color-based (roads are greyish)
        color_variance = np.var(satellite_image, axis=2)
        grey_mask = color_variance < 0.02  # Balanced (not too strict)
        
        # Method 4: Combine methods - roads should be grey with medium intensity
        # Use OR for linear features (roads are often linear) but AND for color/intensity
        road_mask = (road_mask_intensity & grey_mask) | (linear_features & grey_mask)
        
        # Clean up: remove small regions, fill holes
        try:
            # Try new API first (scikit-image >= 0.26)
            road_mask = morphology.remove_small_objects(road_mask, max_size=50)  # Remove small noise
        except TypeError:
            # Fall back to old API
            road_mask = morphology.remove_small_objects(road_mask, min_size=50)  # Old API
        try:
            # Try new API first
            road_mask = morphology.closing(road_mask, morphology.disk(3))  # Fill small gaps
        except AttributeError:
            # Fall back to old API
            road_mask = morphology.binary_closing(road_mask, morphology.disk(3))  # Old API
    else:
        # Basic method without scikit-image
        color_variance = np.var(satellite_image, axis=2)
        grey_mask = color_variance < 0.02
        road_mask = road_mask_intensity & grey_mask
    
    return road_mask


def segment_land_cover(satellite_image):
    """
    Segment land cover into: unused land, green cover, built-up.
    
    Parameters:
    -----------
    satellite_image : np.ndarray, shape (H, W, 3)
        RGB satellite image
    
    Returns:
    --------
    unused_mask : np.ndarray
        Binary mask of unused/empty land
    green_mask : np.ndarray
        Binary mask of green cover/vegetation
    """
    # Normalize if needed
    if satellite_image.max() > 1.0:
        satellite_image = satellite_image.astype(np.float32) / 255.0
    
    # Compute NDVI approximation (Normalized Difference Vegetation Index)
    # For RGB images, approximate using green and red
    R = satellite_image[:, :, 0]
    G = satellite_image[:, :, 1]
    B = satellite_image[:, :, 2]
    
    # Approximate NDVI: (G - R) / (G + R + eps)
    ndvi_approx = (G - R) / (G + R + 1e-10)
    
    # Green cover: high vegetation index
    green_mask = ndvi_approx > 0.2
    
    # Unused land: low vegetation, not built-up
    # Built-up areas are typically bright and have high intensity
    intensity = np.mean(satellite_image, axis=2)
    built_up = intensity > 0.6
    
    # Unused land: not green, not built-up, not too dark
    unused_mask = (~green_mask) & (~built_up) & (intensity > 0.2) & (intensity < 0.6)
    
    return unused_mask, green_mask


def convert_to_standard_format(satellite_path, output_path=None, 
                               road_mask=None, land_cover=None):
    """
    Convert satellite image to standard format for road planning.
    
    Parameters:
    -----------
    satellite_path : str
        Path to satellite image (PNG, JPG, etc.)
    output_path : str, optional
        Path to save formatted data (.npy or .png)
    road_mask : np.ndarray, optional
        Pre-computed road mask (binary, shape (H, W))
    land_cover : np.ndarray, optional
        Pre-computed land cover classification
        (0=unused, 1=green, 2=built-up, or string labels)
    
    Returns:
    --------
    grid : np.ndarray, shape (H, W, 3)
        Formatted grid with color-coded regions
    """
    # Load satellite image
    if not os.path.exists(satellite_path):
        raise FileNotFoundError(f"Satellite image not found: {satellite_path}")
    
    img = Image.open(satellite_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    satellite_image = np.array(img).astype(np.float32) / 255.0
    
    print(f"Loaded satellite image: {satellite_image.shape}")
    
    # Use provided masks or segment from image
    if road_mask is not None:
        print("Using provided road mask...")
        if road_mask.shape != satellite_image.shape[:2]:
            raise ValueError(f"Road mask shape {road_mask.shape} doesn't match image shape {satellite_image.shape[:2]}")
    else:
        # Segment roads
        print("Segmenting roads from satellite image...")
        road_mask = segment_roads_from_satellite(satellite_image)
        print(f"  Found {np.sum(road_mask)} road pixels ({100*np.sum(road_mask)/road_mask.size:.2f}%)")
    
    if land_cover is not None:
        print("Using provided land cover classification...")
        unused_mask = (land_cover == 0) | (land_cover == 'unused') | (land_cover == 'empty')
        green_mask = (land_cover == 1) | (land_cover == 'green') | (land_cover == 'vegetation')
    else:
        # Segment land cover
        print("Segmenting land cover...")
        unused_mask, green_mask = segment_land_cover(satellite_image)
        print(f"  Found {np.sum(unused_mask)} unused land pixels ({100*np.sum(unused_mask)/unused_mask.size:.2f}%)")
        print(f"  Found {np.sum(green_mask)} green cover pixels ({100*np.sum(green_mask)/green_mask.size:.2f}%)")
    
    # Create formatted grid
    H, W = satellite_image.shape[:2]
    grid = np.zeros((H, W, 3), dtype=np.float32)
    
    # Set colors according to format
    grid[road_mask] = [0.5, 0.5, 0.5]  # Grey = roads
    grid[unused_mask & ~road_mask] = [1.0, 1.0, 0.0]  # Yellow = unused land
    grid[green_mask & ~road_mask & ~unused_mask] = [0.2, 0.6, 0.2]  # Green = vegetation
    
    # Fill remaining pixels (default to unused land)
    remaining = ~(road_mask | unused_mask | green_mask)
    grid[remaining] = [1.0, 1.0, 0.0]  # Yellow for remaining
    
    # Save if output path provided
    if output_path:
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        
        if output_path.endswith('.npy'):
            np.save(output_path, grid)
            print(f"\nSaved formatted data to {output_path}")
        else:
            # Save as image
            img_out = (grid * 255).astype(np.uint8)
            Image.fromarray(img_out).save(output_path)
            print(f"\nSaved formatted image to {output_path}")
    
    return grid


def prepare_from_osm_roads(satellite_path, osm_roads_path, output_path=None):
    """
    Prepare data using OSM road data (more accurate).
    
    Note: Full OSM integration requires geopandas/shapely.
    This is a placeholder - for now, use satellite-based segmentation.
    
    Parameters:
    -----------
    satellite_path : str
        Path to satellite image
    osm_roads_path : str
        Path to OSM road GeoJSON or shapefile (not yet implemented)
    output_path : str
        Path to save formatted data
    """
    print("Note: Full OSM integration requires geopandas/shapely.")
    print("For now, using satellite-based segmentation method.")
    print("To use OSM data, manually rasterize roads onto the satellite grid.")
    
    # Fall back to satellite-based method
    return convert_to_standard_format(satellite_path, output_path)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("=" * 60)
        print("Bangalore Satellite Data Preparation")
        print("=" * 60)
        print("\nUsage: python prepare_bangalore_data.py <satellite_image_path> [output_path]")
        print("\nExample:")
        print("  python prepare_bangalore_data.py bangalore_satellite.png bangalore_formatted.npy")
        print("\nThis script will:")
        print("  1. Load your satellite image")
        print("  2. Segment roads, unused land, and green cover")
        print("  3. Convert to the format required by the road planning system")
        print("  4. Save the formatted data")
        print("\nOutput format:")
        print("  - Grey pixels = existing roads")
        print("  - Yellow pixels = unused/empty land")
        print("  - Green pixels = green cover/vegetation")
        sys.exit(1)
    
    satellite_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else 'bangalore_formatted.npy'
    
    print("=" * 60)
    print("Preparing Bangalore Satellite Data")
    print("=" * 60)
    print()
    
    try:
        grid = convert_to_standard_format(satellite_path, output_path)
        
        print("\n" + "=" * 60)
        print("Data preparation complete!")
        print("=" * 60)
        print(f"\nOutput saved to: {output_path}")
        print("\nNext steps:")
        print(f"  1. Review the formatted data:")
        print(f"     python -c \"import numpy as np; import matplotlib.pyplot as plt; ")
        print(f"              grid = np.load('{output_path}'); plt.imshow(grid); plt.show()\"")
        print("  2. Run road planning:")
        print(f"     python bangalore_example.py {output_path}")
        print("=" * 60)
        
    except Exception as e:
        print(f"\nError: {e}")
        print("\nTroubleshooting:")
        print("  - Make sure the image file exists and is readable")
        print("  - Check that the image is in RGB format")
        print("  - Try a different image or adjust segmentation parameters")
        sys.exit(1)

