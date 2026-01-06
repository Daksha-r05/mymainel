# Quick Fix: Band Incompatibility Error

## The Problem

You're getting this error:
```
Expected a homogeneous image collection, but an image with incompatible bands was encountered
```

This happens because different Sentinel-2 images have different QA/classification bands (some have QA10/QA20/QA60, others have MSK_CLASSI_* bands).

## The Solution

**Select RGB bands BEFORE applying `.median()` or `.first()`**

## Fixed Code (Copy and Paste This)

Replace your current code with this corrected version:

```javascript
// Define Bangalore region
var bangalore = ee.Geometry.Rectangle([77.3, 12.7, 77.9, 13.2]);

// Load Sentinel-2 - SELECT BANDS FIRST!
var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-01-01', '2023-12-31')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
  .select(['B4', 'B3', 'B2'])  // ← THIS LINE MUST BE BEFORE .median()
  .median()
  .clip(bangalore);

// RGB is already selected
var rgb = sentinel2;

// Visualize
Map.addLayer(rgb, {min: 0, max: 3000, gamma: 1.2}, 'Bangalore RGB');
Map.centerObject(bangalore, 11);

// Export
Export.image.toDrive({
  image: rgb.uint16(),
  description: 'bangalore_sentinel2_rgb',
  folder: 'EarthEngine_Exports',
  region: bangalore,
  scale: 10,
  maxPixels: 1e9,
  crs: 'EPSG:4326'
});

print('Export task created! Check Tasks tab to run it.');
```

## What Changed?

**Before (WRONG):**
```javascript
.median()  // ← median() first
.select(['B4', 'B3', 'B2'])  // ← select() after
```

**After (CORRECT):**
```javascript
.select(['B4', 'B3', 'B2'])  // ← select() first
.median()  // ← median() after
```

## Why This Works

By selecting only the RGB bands (B4, B3, B2) **before** computing the median, all images in the collection have the same 3 bands, eliminating the incompatibility error.

## Alternative: Use Single Best Image

If you prefer to use a single cloud-free image instead of median:

```javascript
var sentinel2 = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(bangalore)
  .filterDate('2023-06-01', '2023-09-30')  // Summer months
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10))
  .select(['B4', 'B3', 'B2'])  // ← Still select FIRST
  .sort('CLOUDY_PIXEL_PERCENTAGE')
  .first()  // Take best (least clouds)
  .clip(bangalore);
```

## Next Steps

1. Copy the fixed code above
2. Paste into Earth Engine Code Editor
3. Click "Run"
4. Go to "Tasks" tab and run the export
5. Download from Google Drive when complete
6. Convert GeoTIFF to PNG: `python convert_geotiff.py bangalore_sentinel2_rgb.tif`
7. Prepare data: `python prepare_bangalore_data.py bangalore_satellite.png bangalore_formatted.npy`
8. Run planning: `python bangalore_example.py bangalore_formatted.npy`

For more details, see: [`GOOGLE_EARTH_ENGINE_GUIDE.md`](GOOGLE_EARTH_ENGINE_GUIDE.md)

