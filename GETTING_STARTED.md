# Getting Started with Real Bangalore Satellite Data

This guide provides a quick overview of the complete workflow from obtaining satellite data to running road planning.

## Complete Workflow

### Step 1: Get Satellite Data from Google Earth Engine

1. **Sign up**: https://earthengine.google.com/
2. **Open Code Editor**: https://code.earthengine.google.com/
3. **Copy code from**: [`GOOGLE_EARTH_ENGINE_GUIDE.md`](GOOGLE_EARTH_ENGINE_GUIDE.md)
4. **Run export** and download from Google Drive

**See**: [`GOOGLE_EARTH_ENGINE_GUIDE.md`](GOOGLE_EARTH_ENGINE_GUIDE.md) for detailed instructions

### Step 2: Convert GeoTIFF to PNG (if needed)

If you exported from Earth Engine, you'll have a GeoTIFF file:

```bash
# Install rasterio (optional but recommended)
pip install rasterio

# Convert GeoTIFF to PNG
python convert_geotiff.py bangalore_sentinel2_rgb.tif bangalore_satellite.png
```

**Note**: If you already have a PNG/JPG image, skip this step.

### Step 3: Prepare Data for Road Planning

The preparation script segments roads, unused land, and green cover:

```bash
python prepare_bangalore_data.py bangalore_satellite.png bangalore_formatted.npy
```

This creates a formatted file with:
- **Grey pixels** = Existing roads
- **Yellow pixels** = Unused/empty land
- **Green pixels** = Green cover/vegetation

### Step 4: Run Road Planning

```bash
python bangalore_example.py bangalore_formatted.npy
```

Results will be saved in `bangalore_results/`:
- `bangalore_road_skeleton.png` - Road skeleton with orientations
- `bangalore_road_planning.png` - Comprehensive visualization
- `bangalore_result.png` - Final road network

## Quick Reference

| Step | Script/Guide | Purpose |
|------|-------------|---------|
| Get data | [`GOOGLE_EARTH_ENGINE_GUIDE.md`](GOOGLE_EARTH_ENGINE_GUIDE.md) | Export Bangalore satellite imagery |
| Convert | `convert_geotiff.py` | Convert GeoTIFF to PNG |
| Prepare | `prepare_bangalore_data.py` | Segment and format data |
| Plan | `bangalore_example.py` | Generate road plans |

## Alternative Data Sources

If you don't want to use Google Earth Engine:

1. **OpenStreetMap + Satellite**: Download OSM roads + satellite imagery
2. **Mapbox**: Get satellite imagery via API
3. **USGS EarthExplorer**: Download free Landsat data
4. **Pre-processed datasets**: Use existing land cover/road data

**See**: [`BANGALORE_REAL_DATA_GUIDE.md`](BANGALORE_REAL_DATA_GUIDE.md) for details

## Troubleshooting

### Can't access Google Earth Engine?
- Wait for approval (usually 1-2 days)
- Try alternative data sources (see above)

### GeoTIFF conversion fails?
- Install rasterio: `pip install rasterio`
- Try using QGIS or online converters

### Roads not detected correctly?
- Use higher resolution imagery (5-10m)
- Manually create road mask from OSM data
- Adjust segmentation parameters

### No roads generated?
- Check if unused land regions are large enough
- Increase `max_road_length` parameter
- Verify unused land is not too far from main roads

## Documentation

- **Quick Start**: [`QUICK_START_REAL_DATA.md`](QUICK_START_REAL_DATA.md)
- **Google Earth Engine**: [`GOOGLE_EARTH_ENGINE_GUIDE.md`](GOOGLE_EARTH_ENGINE_GUIDE.md)
- **Complete Guide**: [`BANGALORE_REAL_DATA_GUIDE.md`](BANGALORE_REAL_DATA_GUIDE.md)
- **Usage Guide**: [`BANGALORE_USAGE.md`](BANGALORE_USAGE.md)

## Example Commands

```bash
# Complete workflow (assuming you have satellite.png)
python prepare_bangalore_data.py satellite.png bangalore_formatted.npy
python bangalore_example.py bangalore_formatted.npy

# Or if you have GeoTIFF from Earth Engine
python convert_geotiff.py bangalore_sentinel2_rgb.tif satellite.png
python prepare_bangalore_data.py satellite.png bangalore_formatted.npy
python bangalore_example.py bangalore_formatted.npy
```

## Next Steps

1. ✅ Get satellite data (Google Earth Engine or alternative)
2. ✅ Convert to PNG if needed
3. ✅ Prepare data with segmentation
4. ✅ Run road planning
5. ✅ Review and adjust parameters as needed

For detailed instructions on any step, see the corresponding guide files listed above.

