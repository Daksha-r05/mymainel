"""
Data loading utilities for Bangalore satellite-derived maps.

This module provides functions to load and preprocess satellite data
for the road planning system.
"""

import numpy as np
from PIL import Image
import os


def load_bangalore_grid(image_path=None, numpy_path=None):
    """
    Load Bangalore satellite-derived grid data.
    
    Supports multiple formats:
    - RGB image file (PNG, JPG, etc.) with color-coded pixels
    - NumPy array file (.npy)
    
    Parameters:
    -----------
    image_path : str, optional
        Path to RGB image file
    numpy_path : str, optional
        Path to NumPy array file
    
    Returns:
    --------
    grid : np.ndarray, shape (H, W, 3)
        RGB grid with color-coded regions:
        - Grey pixels = existing roads
        - Yellow pixels = unused/empty land
        - Green pixels = green cover
    """
    if numpy_path and os.path.exists(numpy_path):
        grid = np.load(numpy_path)
        # Ensure it's RGB format
        if len(grid.shape) == 2:
            # Grayscale, convert to RGB
            grid = np.stack([grid, grid, grid], axis=2)
        elif grid.shape[2] == 1:
            # Single channel, convert to RGB
            grid = np.repeat(grid, 3, axis=2)
        
        # Convert to float32
        grid = grid.astype(np.float32)
        
        # Only normalize if values are in 0-255 range (not already 0-1)
        if grid.max() > 1.0:
            grid = grid / 255.0
        
        return grid
    
    elif image_path and os.path.exists(image_path):
        img = Image.open(image_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        grid = np.array(img).astype(np.float32) / 255.0
        return grid
    
    else:
        raise ValueError("Either image_path or numpy_path must be provided and exist")


def convert_to_standard_format(satellite_image, road_mask=None, land_cover=None, 
                               temperature_map=None):
    """
    Convert satellite data to standard grid format.
    
    Parameters:
    -----------
    satellite_image : np.ndarray
        Raw satellite image (RGB or grayscale)
    road_mask : np.ndarray, optional
        Binary mask of roads (if pre-segmented)
    land_cover : np.ndarray, optional
        Land cover classification (if available)
    temperature_map : np.ndarray, optional
        Temperature data aligned to grid
    
    Returns:
    --------
    grid : np.ndarray, shape (H, W, 3)
        Standardized grid with color coding
    """
    H, W = satellite_image.shape[:2]
    grid = np.zeros((H, W, 3), dtype=np.float32)
    
    if road_mask is not None:
        # Roads are grey
        grid[road_mask] = [0.5, 0.5, 0.5]
    else:
        # Try to identify roads from image (simple heuristic)
        if len(satellite_image.shape) == 3:
            # RGB image: roads are typically grey/light colored
            grey_mask = np.all(np.abs(satellite_image[:, :, 0] - satellite_image[:, :, 1]) < 0.1, axis=2) & \
                       np.all(np.abs(satellite_image[:, :, 1] - satellite_image[:, :, 2]) < 0.1, axis=2) & \
                       (np.mean(satellite_image, axis=2) > 0.3) & (np.mean(satellite_image, axis=2) < 0.7)
            grid[grey_mask] = [0.5, 0.5, 0.5]
    
    if land_cover is not None:
        # Unused land (yellow)
        unused_mask = (land_cover == 1) | (land_cover == 'unused') | (land_cover == 'empty')
        grid[unused_mask & ~(grid[:, :, 0] == 0.5)] = [1.0, 1.0, 0.0]
        
        # Green cover (green)
        green_mask = (land_cover == 2) | (land_cover == 'green') | (land_cover == 'vegetation')
        grid[green_mask & ~(grid[:, :, 0] == 0.5)] = [0.2, 0.6, 0.2]
    else:
        # Default: assume everything not road is unused land
        non_road = ~(grid[:, :, 0] == 0.5)
        grid[non_road] = [1.0, 1.0, 0.0]  # Yellow for unused
    
    return grid


def save_planning_result(grid, new_roads, existing_roads, output_path):
    """
    Save road planning result as an image.
    
    Parameters:
    -----------
    grid : np.ndarray
        Original grid
    new_roads : np.ndarray
        Binary mask of newly generated roads
    existing_roads : np.ndarray
        Binary mask of existing roads
    output_path : str
        Path to save the result image
    """
    result = grid.copy()
    
    # Overlay new roads in green
    result[new_roads] = [0.0, 1.0, 0.0]  # Green for new roads
    
    # Ensure existing roads remain visible
    result[existing_roads] = [0.5, 0.5, 0.5]  # Grey for existing roads
    
    # Convert to uint8 and save
    result_img = (result * 255).astype(np.uint8)
    img = Image.fromarray(result_img)
    img.save(output_path)
    print(f"Result saved to {output_path}")


def load_from_geotiff(geotiff_path):
    """
    Load data from GeoTIFF file (if you have geospatial data).
    Note: This is a placeholder - actual implementation would require
    rasterio or similar library, but we're avoiding GIS frameworks.
    
    For now, this function expects pre-processed data.
    """
    raise NotImplementedError(
        "GeoTIFF loading requires GIS libraries. "
        "Please pre-process your data to NumPy arrays or RGB images."
    )

