# Google Earth Engine Guide for Bangalore Satellite Data

This guide walks you through using Google Earth Engine to obtain satellite imagery of Bangalore for the road planning system.

## Step 1: Sign Up for Google Earth Engine

1. **Go to**: https://earthengine.google.com/
2. **Click "Sign Up"** (top right)
3. **Sign in with your Google account**
4. **Fill out the registration form**:
   - Purpose: Research/Education
   - Institution: Your organization
   - Accept terms and conditions
5. **Wait for approval** (usually 1-2 business days, sometimes instant)

## Step 2: Access the Code Editor

1. **Go to**: https://code.earthengine.google.com/
2. You'll see the Earth Engine Code Editor interface:
   - Left panel: Scripts and assets
   - Center: Code editor
   - Right panel: Map viewer
   - Bottom: Console for output

## Step 3: Export Bangalore Satellite Data

### Option A: Sentinel-2 (Recommended - 10m resolution)

Copy and paste this code into the Code Editor:

```javascript
// Define Bangalore region
// Coordinates: [longitude_min, latitude_min, longitude_max, latitude_max]
var bangalore = ee.Geometry.Rectangle([77.3, 12.7, 77.9, 13.2]);

// Load Sentinel-2 satellite imagery
// IMPORTANT: Select RGB bands FIRST to avoid band incompatibility errors
var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-01-01', '2023-12-31')  // Adjust date range as needed
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))  // Less than 20% clouds
  .select(['B4', 'B3', 'B2'])  // Select RGB bands BEFORE median to avoid band mismatch
  .median()  // Take median to reduce clouds
  .clip(bangalore);

// RGB bands are already selected (B4=Red, B3=Green, B2=Blue)
var rgb = sentinel2;

// Visualize on map
Map.addLayer(rgb, {min: 0, max: 3000, gamma: 1.2}, 'Bangalore RGB');
Map.centerObject(bangalore, 11);  // Zoom level

// Export to Google Drive
Export.image.toDrive({
  image: rgb.uint16(),  // Keep as 16-bit for better quality
  description: 'bangalore_sentinel2_rgb',
  folder: 'EarthEngine_Exports',
  region: bangalore,
  scale: 10,  // 10 meters per pixel
  maxPixels: 1e9,
  crs: 'EPSG:4326'  // WGS84 coordinate system
});

print('Export task created! Check Tasks tab to run it.');
```

### Option B: Landsat 8/9 (30m resolution, but more historical data)

```javascript
// Define Bangalore region
var bangalore = ee.Geometry.Rectangle([77.3, 12.7, 77.9, 13.2]);

// Load Landsat 8/9 imagery
var landsat = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2'))
  .filterBounds(bangalore)
  .filterDate('2023-01-01', '2023-12-31')
  .filter(ee.Filter.lt('CLOUD_COVER', 20))
  .median()
  .clip(bangalore);

// Select RGB bands and apply scaling
var rgb = landsat.select(['SR_B4', 'SR_B3', 'SR_B2'])
  .multiply(0.0000275).add(-0.2);  // Scale to reflectance

// Visualize
Map.addLayer(rgb, {min: 0, max: 0.3, gamma: 1.2}, 'Bangalore Landsat RGB');
Map.centerObject(bangalore, 11);

// Export
Export.image.toDrive({
  image: rgb.multiply(10000).uint16(),  // Scale to 16-bit
  description: 'bangalore_landsat_rgb',
  folder: 'EarthEngine_Exports',
  region: bangalore,
  scale: 30,  // 30 meters per pixel
  maxPixels: 1e9,
  crs: 'EPSG:4326'
});

print('Export task created! Check Tasks tab to run it.');
```

### Option C: High-Resolution (if you have access)

```javascript
// For higher resolution, use Sentinel-2 at native 10m or resample
var bangalore = ee.Geometry.Rectangle([77.3, 12.7, 77.9, 13.2]);

var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-06-01', '2023-09-30')  // Summer months (less clouds)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10))
  .select(['B4', 'B3', 'B2'])  // Select RGB bands FIRST
  .median()
  .clip(bangalore);

var rgb = sentinel2;

// Resample to 5m if needed (optional)
var rgb_5m = rgb.resample('bilinear').reproject({
  crs: 'EPSG:4326',
  scale: 5
});

Map.addLayer(rgb_5m, {min: 0, max: 3000, gamma: 1.2}, 'Bangalore 5m RGB');
Map.centerObject(bangalore, 12);

Export.image.toDrive({
  image: rgb_5m.uint16(),
  description: 'bangalore_5m_rgb',
  folder: 'EarthEngine_Exports',
  region: bangalore,
  scale: 5,
  maxPixels: 1e9,
  crs: 'EPSG:4326'
});
```

## Step 4: Run the Export

1. **Click "Run"** button (top of code editor) or press `Ctrl+Enter`
2. **Check the Console** for any errors
3. **Go to "Tasks" tab** (top right, next to "Scripts")
4. **Click "Run"** next to your export task
5. **Wait for processing** (can take 5-30 minutes depending on area size)

## Step 5: Download from Google Drive

1. **Go to Google Drive**: https://drive.google.com/
2. **Open the folder**: `EarthEngine_Exports` (or folder you specified)
3. **Find your exported file**: `bangalore_sentinel2_rgb.tif` (or similar)
4. **Download the file** to your computer

## Step 6: Convert GeoTIFF to Usable Format

The exported file will be a GeoTIFF. You need to convert it to a format the road planning system can use.

### Option A: Using Python (Recommended)

Create a script `convert_geotiff.py`:

```python
"""
Convert Google Earth Engine GeoTIFF to PNG/NumPy for road planning.
"""
import numpy as np
from PIL import Image
import rasterio  # pip install rasterio

def convert_geotiff_to_png(geotiff_path, output_path=None):
    """
    Convert GeoTIFF from Earth Engine to PNG format.
    
    Parameters:
    -----------
    geotiff_path : str
        Path to GeoTIFF file
    output_path : str, optional
        Output PNG path (default: same name with .png extension)
    """
    # Open GeoTIFF
    with rasterio.open(geotiff_path) as src:
        # Read RGB bands
        if src.count >= 3:
            # Read as RGB
            red = src.read(1)
            green = src.read(2)
            blue = src.read(3)
            
            # Stack into RGB image
            rgb = np.stack([red, green, blue], axis=2)
        else:
            # Single band, convert to grayscale RGB
            data = src.read(1)
            rgb = np.stack([data, data, data], axis=2)
        
        # Normalize to 0-255 (16-bit to 8-bit)
        if rgb.max() > 255:
            rgb = (rgb / rgb.max() * 255).astype(np.uint8)
        else:
            rgb = rgb.astype(np.uint8)
        
        # Save as PNG
        if output_path is None:
            output_path = geotiff_path.replace('.tif', '.png').replace('.tiff', '.png')
        
        img = Image.fromarray(rgb)
        img.save(output_path)
        print(f"Converted to PNG: {output_path}")
        
        return rgb

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print("Usage: python convert_geotiff.py <geotiff_file> [output.png]")
        sys.exit(1)
    
    convert_geotiff_to_png(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
```

**Usage:**
```bash
# Install rasterio if needed
pip install rasterio

# Convert
python convert_geotiff.py bangalore_sentinel2_rgb.tif bangalore_satellite.png
```

### Option B: Using QGIS (GUI Tool)

1. **Download QGIS**: https://qgis.org/
2. **Open QGIS**
3. **Layer → Add Raster Layer**
4. **Select your GeoTIFF file**
5. **Right-click layer → Export → Save As**
6. **Choose format**: PNG
7. **Click "Save"**

### Option C: Using Online Tools

- **CloudConvert**: https://cloudconvert.com/tif-to-png
- Upload your GeoTIFF and convert to PNG

## Step 7: Use with Road Planning System

Once you have a PNG file:

```bash
# 1. Prepare the data
python prepare_bangalore_data.py bangalore_satellite.png bangalore_formatted.npy

# 2. Run road planning
python bangalore_example.py bangalore_formatted.npy
```

## Customizing the Region

To change the Bangalore region, modify the coordinates:

```javascript
// Current: [longitude_min, latitude_min, longitude_max, latitude_max]
var bangalore = ee.Geometry.Rectangle([77.3, 12.7, 77.9, 13.2]);

// Example: Smaller region (specific area)
var specific_area = ee.Geometry.Rectangle([77.5, 12.9, 77.7, 13.1]);

// Example: Draw polygon on map, then use:
// var bangalore = Map.draw();  // Draw on map, then use the drawn geometry
```

## Tips for Better Results

### 1. Cloud-Free Imagery
- Use summer months (June-September) for less clouds
- Filter by `CLOUDY_PIXEL_PERCENTAGE < 10` for best results
- Use `.median()` or `.mosaic()` to combine multiple images

### 2. Resolution
- **Sentinel-2**: 10m resolution (recommended)
- **Landsat**: 30m resolution (good for large areas)
- **Higher resolution**: Resample Sentinel-2 to 5m if needed

### 3. Date Selection
- Use recent data (last 1-2 years) for current road networks
- Avoid monsoon season (July-September) if possible
- Use multiple dates and take median for cloud removal

### 4. Area Size
- **Small area** (< 5 km²): Use 5-10m resolution
- **Medium area** (5-20 km²): Use 10m resolution
- **Large area** (> 20 km²): Use 30m resolution or split into tiles

## Example: Complete Workflow

```javascript
// Complete example with all optimizations
var bangalore = ee.Geometry.Rectangle([77.3, 12.7, 77.9, 13.2]);

// Get best cloud-free image
// Select RGB bands FIRST to avoid band incompatibility
var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-06-01', '2023-09-30')  // Summer months
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10))
  .select(['B4', 'B3', 'B2'])  // Select RGB bands FIRST
  .sort('CLOUDY_PIXEL_PERCENTAGE')  // Sort by cloud cover
  .first()  // Take best (least clouds)
  .clip(bangalore);

// RGB bands are already selected
var rgb = sentinel2;

// Apply histogram equalization for better contrast
var rgb_enhanced = rgb.unitScale(0, 3000).multiply(255).byte();

// Visualize
Map.addLayer(rgb_enhanced, {gamma: 1.2}, 'Bangalore Enhanced');
Map.centerObject(bangalore, 11);

// Export
Export.image.toDrive({
  image: rgb_enhanced,
  description: 'bangalore_enhanced_rgb',
  folder: 'EarthEngine_Exports',
  region: bangalore,
  scale: 10,
  maxPixels: 1e9,
  crs: 'EPSG:4326',
  formatOptions: {
    cloudOptimized: true
  }
});

print('Export ready! Check Tasks tab.');
```

## Troubleshooting

### Problem: "Expected a homogeneous image collection, but an image with incompatible bands was encountered"

**This is the most common error!** It happens because different Sentinel-2 images have different QA/classification bands.

**Solution**: Select RGB bands **BEFORE** applying `.median()` or `.first()`:

```javascript
// ❌ WRONG - selecting bands after median
var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-01-01', '2023-12-31')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
  .median()  // This causes the error!
  .select(['B4', 'B3', 'B2']);

// ✅ CORRECT - select bands before median
var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-01-01', '2023-12-31')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
  .select(['B4', 'B3', 'B2'])  // Select FIRST!
  .median();
```

**Quick Fix**: Replace your current code with this corrected version:

```javascript
var bangalore = ee.Geometry.Rectangle([77.3, 12.7, 77.9, 13.2]);

var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-01-01', '2023-12-31')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
  .select(['B4', 'B3', 'B2'])  // ← Add this line BEFORE median()
  .median()
  .clip(bangalore);

var rgb = sentinel2;

Map.addLayer(rgb, {min: 0, max: 3000, gamma: 1.2}, 'Bangalore RGB');
Map.centerObject(bangalore, 11);

Export.image.toDrive({
  image: rgb.uint16(),
  description: 'bangalore_sentinel2_rgb',
  folder: 'EarthEngine_Exports',
  region: bangalore,
  scale: 10,
  maxPixels: 1e9,
  crs: 'EPSG:4326'
});
```

### Problem: Export fails with "Too many pixels"
**Solution**: 
- Reduce the area size
- Increase the scale (lower resolution): `scale: 20` instead of `scale: 10`
- Split into smaller tiles

### Problem: Image is too dark/bright
**Solution**:
- Adjust visualization parameters: `{min: 500, max: 2500}`
- Use histogram equalization in the code
- Try different date ranges

### Problem: Too many clouds
**Solution**:
- Use stricter cloud filter: `CLOUDY_PIXEL_PERCENTAGE < 5`
- Use summer months
- Use `.median()` to combine multiple images
- Try different years

### Problem: Can't see the image on map
**Solution**:
- Adjust visualization parameters
- Check if the region is correct
- Use `Map.centerObject(bangalore, 11)` to center the map

## Next Steps

1. **Export your data** using one of the code examples above
2. **Convert GeoTIFF to PNG** using the conversion script
3. **Prepare the data** using `prepare_bangalore_data.py`
4. **Run road planning** using `bangalore_example.py`

For more details on using the prepared data, see:
- [`BANGALORE_REAL_DATA_GUIDE.md`](BANGALORE_REAL_DATA_GUIDE.md)
- [`QUICK_START_REAL_DATA.md`](QUICK_START_REAL_DATA.md)

