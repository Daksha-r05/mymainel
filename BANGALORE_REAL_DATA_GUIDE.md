# Guide: Using Real Bangalore Satellite Data

This guide explains how to obtain, preprocess, and use real Bangalore satellite data with the road planning system.

## Overview

The system requires data in a specific format:
- **Grey pixels (RGB: 0.5, 0.5, 0.5)** = Existing roads
- **Yellow pixels (RGB: 1.0, 1.0, 0.0)** = Unused/empty land
- **Green pixels (RGB: 0.2, 0.6, 0.2)** = Green cover/vegetation

## Step 1: Obtaining Bangalore Satellite Data

### Option A: Google Earth Engine (Recommended)

1. **Sign up for Google Earth Engine**: https://earthengine.google.com/
2. **Export Bangalore region**:
   - Use the Earth Engine Code Editor
   - Export a region around Bangalore (e.g., 12.9716°N, 77.5946°E)
   - Export as RGB image (PNG or GeoTIFF)

**Example Google Earth Engine Code:**
```javascript
// Define Bangalore region
var bangalore = ee.Geometry.Rectangle([77.3, 12.7, 77.9, 13.2]);

// Load satellite imagery (Sentinel-2 or Landsat)
var image = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-01-01', '2023-12-31')
  .median()
  .clip(bangalore);

// Visualize RGB
var rgb = image.select(['B4', 'B3', 'B2']); // Red, Green, Blue bands

// Export
Export.image.toDrive({
  image: rgb,
  description: 'bangalore_satellite',
  scale: 10, // 10 meters per pixel
  region: bangalore,
  maxPixels: 1e9
});
```

### Option B: OpenStreetMap + Satellite Imagery

1. **Download OSM road data**:
   - Use Overpass API: https://overpass-turbo.eu/
   - Query: `[out:json][timeout:25]; (way["highway"](12.7,77.3,13.2,77.9);); out geom;`
   - Export as GeoJSON

2. **Get satellite imagery**:
   - Use Mapbox, Google Maps Static API, or other providers
   - Or download from USGS EarthExplorer (free Landsat data)

### Option C: Pre-processed Datasets

- **Urban Atlas**: European Space Agency dataset (if available for India)
- **Open Cities AI Challenge**: May have Bangalore data
- **Local GIS departments**: Bangalore Development Authority may have data

## Step 2: Preprocessing Your Data

You need to convert your satellite data into the required format. Here's a Python script to help:

### Script: `prepare_bangalore_data.py`

```python
"""
Script to prepare real Bangalore satellite data for road planning.
"""
import numpy as np
from PIL import Image
import cv2  # You may need: pip install opencv-python
from skimage import segmentation, filters, morphology
import os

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
    
    # Method 1: Intensity-based thresholding
    # Roads are usually lighter than vegetation but darker than buildings
    road_mask_intensity = (gray > 0.4) & (gray < 0.7)
    
    # Method 2: Edge detection for linear features
    edges = filters.sobel(gray)
    linear_features = edges > filters.threshold_otsu(edges) * 0.5
    
    # Method 3: Color-based (roads are greyish)
    color_variance = np.var(satellite_image, axis=2)
    grey_mask = color_variance < 0.02  # Low color variance = grey
    
    # Combine methods
    road_mask = (road_mask_intensity | linear_features) & grey_mask
    
    # Clean up: remove small regions, fill holes
    road_mask = morphology.remove_small_objects(road_mask, min_size=50)
    road_mask = morphology.binary_closing(road_mask, morphology.disk(3))
    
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
    
    # Compute NDVI (Normalized Difference Vegetation Index)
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


def convert_to_standard_format(satellite_path, output_path=None):
    """
    Convert satellite image to standard format for road planning.
    
    Parameters:
    -----------
    satellite_path : str
        Path to satellite image (PNG, JPG, etc.)
    output_path : str, optional
        Path to save formatted data (.npy or .png)
    
    Returns:
    --------
    grid : np.ndarray, shape (H, W, 3)
        Formatted grid with color-coded regions
    """
    # Load satellite image
    img = Image.open(satellite_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    satellite_image = np.array(img).astype(np.float32) / 255.0
    
    print(f"Loaded satellite image: {satellite_image.shape}")
    
    # Segment roads
    print("Segmenting roads...")
    road_mask = segment_roads_from_satellite(satellite_image)
    print(f"  Found {np.sum(road_mask)} road pixels")
    
    # Segment land cover
    print("Segmenting land cover...")
    unused_mask, green_mask = segment_land_cover(satellite_image)
    print(f"  Found {np.sum(unused_mask)} unused land pixels")
    print(f"  Found {np.sum(green_mask)} green cover pixels")
    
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
        if output_path.endswith('.npy'):
            np.save(output_path, grid)
            print(f"Saved formatted data to {output_path}")
        else:
            # Save as image
            img_out = (grid * 255).astype(np.uint8)
            Image.fromarray(img_out).save(output_path)
            print(f"Saved formatted image to {output_path}")
    
    return grid


def prepare_from_osm_roads(satellite_path, osm_roads_path, output_path=None):
    """
    Prepare data using OSM road data (more accurate).
    
    Parameters:
    -----------
    satellite_path : str
        Path to satellite image
    osm_roads_path : str
        Path to OSM road GeoJSON or shapefile
    output_path : str
        Path to save formatted data
    """
    # This would require geopandas/shapely - simplified version here
    # For full implementation, you'd rasterize OSM roads onto the satellite grid
    
    print("Note: Full OSM integration requires geopandas/shapely.")
    print("For now, use the satellite-based segmentation method.")
    
    # Fall back to satellite-based method
    return convert_to_standard_format(satellite_path, output_path)


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python prepare_bangalore_data.py <satellite_image_path> [output_path]")
        print("\nExample:")
        print("  python prepare_bangalore_data.py bangalore_satellite.png bangalore_formatted.npy")
        sys.exit(1)
    
    satellite_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else 'bangalore_formatted.npy'
    
    print("=" * 60)
    print("Preparing Bangalore Satellite Data")
    print("=" * 60)
    
    grid = convert_to_standard_format(satellite_path, output_path)
    
    print("\n" + "=" * 60)
    print("Data preparation complete!")
    print(f"Output saved to: {output_path}")
    print("=" * 60)
    print("\nNext steps:")
    print(f"  1. Review the formatted data: {output_path}")
    print("  2. Run road planning:")
    print(f"     python bangalore_example.py {output_path}")
```

## Step 3: Using the Prepared Data

Once you have your data in the correct format:

### Method 1: Using the Bangalore Example Script

```bash
# Activate virtual environment
source venv/bin/activate

# Run with your prepared data
python bangalore_example.py bangalore_formatted.npy
```

### Method 2: Using Python Directly

```python
from bangalore_example import plan_roads_for_bangalore

# Load and plan
planner, new_roads, metrics = plan_roads_for_bangalore(
    numpy_path='bangalore_formatted.npy',
    output_dir='bangalore_results'
)

# Or with image file
planner, new_roads, metrics = plan_roads_for_bangalore(
    grid_path='bangalore_formatted.png',
    output_dir='bangalore_results'
)
```

## Step 4: Manual Data Preparation (Alternative)

If you have separate masks or classifications:

```python
import numpy as np
from data_loader import convert_to_standard_format

# Load your data
satellite_image = np.load('bangalore_satellite.npy')  # RGB image
road_mask = np.load('bangalore_roads.npy')  # Binary mask (True = road)
land_cover = np.load('bangalore_land_cover.npy')  # Classification: 0=unused, 1=green, 2=built

# Convert to standard format
grid = convert_to_standard_format(
    satellite_image,
    road_mask=road_mask,
    land_cover=land_cover
)

# Save
np.save('bangalore_formatted.npy', grid)
```

## Tips for Better Results

### 1. Image Resolution
- **Recommended**: 5-10 meters per pixel
- Too fine (< 1m): May capture too much detail, slower processing
- Too coarse (> 20m): May miss smaller roads

### 2. Region Size
- **Recommended**: 2-5 km² area
- Larger areas: May take longer, but better for city-scale planning
- Smaller areas: Faster, good for neighborhood-scale planning

### 3. Data Quality
- **Clear imagery**: Use cloud-free satellite images
- **Recent data**: Use data from last 2-3 years for current road networks
- **Multiple sources**: Combine OSM roads with satellite imagery for accuracy

### 4. Parameter Tuning

After running with your data, you may need to adjust parameters:

```python
# In bangalore_example.py, adjust these:
main_roads = planner.identify_main_roads(
    road_mask,
    min_width=12,  # Increase for wider main roads
    connectivity_threshold=200  # Increase for longer main roads
)

new_roads, road_info = planner.generate_roads_to_main_roads(
    unused_mask=unused_mask,
    road_mask=road_mask,
    main_road_mask=main_roads,
    max_roads=30,           # Adjust based on area size
    min_road_length=50,     # Adjust based on resolution
    max_road_length=400,    # Adjust based on empty land size
    road_width=8,           # Adjust based on image resolution
    grid_spacing=80         # Adjust for denser/sparser grids
)
```

## Troubleshooting

### Problem: Roads not detected correctly
**Solution**: 
- Manually create road mask from OSM data
- Adjust segmentation thresholds in `prepare_bangalore_data.py`
- Use higher resolution imagery

### Problem: Too much/little unused land detected
**Solution**:
- Adjust NDVI thresholds in `segment_land_cover()`
- Manually label land cover classes
- Use pre-classified land cover data

### Problem: Generated roads don't align with existing roads
**Solution**:
- Check if dominant orientation is computed correctly
- Verify road skeleton looks reasonable
- Adjust orientation extraction parameters

### Problem: No roads generated
**Solution**:
- Check if unused land regions are large enough
- Increase `max_road_length` parameter
- Verify unused land is not too far from main roads

## Example Workflow

```bash
# 1. Download satellite image of Bangalore region
#    (from Google Earth Engine, Mapbox, etc.)
#    Save as: bangalore_satellite.png

# 2. Prepare the data
python prepare_bangalore_data.py bangalore_satellite.png bangalore_formatted.npy

# 3. Review the formatted data (optional)
python -c "import numpy as np; import matplotlib.pyplot as plt; grid = np.load('bangalore_formatted.npy'); plt.imshow(grid); plt.show()"

# 4. Run road planning
python bangalore_example.py bangalore_formatted.npy

# 5. Check results in bangalore_results/ directory
```

## Additional Resources

- **Google Earth Engine**: https://earthengine.google.com/
- **OpenStreetMap**: https://www.openstreetmap.org/
- **Overpass API**: https://overpass-turbo.eu/
- **USGS EarthExplorer**: https://earthexplorer.usgs.gov/
- **Sentinel Hub**: https://www.sentinel-hub.com/

## Next Steps

1. **Obtain satellite data** for your Bangalore region of interest
2. **Run the preparation script** to convert to required format
3. **Run the road planning** with your data
4. **Adjust parameters** based on results
5. **Iterate** to improve road planning quality

