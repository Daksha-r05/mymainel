# Quick Start: Real Bangalore Satellite Data

## Step-by-Step Guide

### 1. Get Satellite Data
- **Google Earth Engine** (recommended): Export Bangalore region as RGB image
- **OpenStreetMap + Satellite**: Download OSM roads + satellite imagery
- **Other sources**: Mapbox, USGS EarthExplorer, etc.

### 2. Prepare Your Data
```bash
# Activate virtual environment
source venv/bin/activate

# Run the preparation script
python prepare_bangalore_data.py your_satellite_image.png bangalore_formatted.npy
```

This will:
- Segment roads from your satellite image
- Identify unused land and green cover
- Convert to required format (grey=roads, yellow=unused, green=vegetation)

### 3. Run Road Planning
```bash
python bangalore_example.py bangalore_formatted.npy
```

### 4. Check Results
Results will be saved in `bangalore_results/`:
- `bangalore_road_skeleton.png` - Road skeleton with orientations
- `bangalore_road_planning.png` - Comprehensive visualization
- `bangalore_result.png` - Final road network

## Data Format Requirements

Your satellite data should be:
- **Format**: PNG, JPG, or NumPy array (.npy)
- **Type**: RGB image (3 channels)
- **Resolution**: 5-10 meters per pixel recommended
- **Area**: 2-5 km² recommended for good results

## If You Have Separate Masks

If you already have road masks or land cover classifications:

```python
import numpy as np
from data_loader import convert_to_standard_format

# Load your data
satellite_image = np.load('satellite.npy')
road_mask = np.load('roads.npy')  # Binary mask
land_cover = np.load('land_cover.npy')  # 0=unused, 1=green, 2=built

# Convert
grid = convert_to_standard_format(
    satellite_image,
    road_mask=road_mask,
    land_cover=land_cover
)

# Save
np.save('bangalore_formatted.npy', grid)
```

## Troubleshooting

**Roads not detected?**
- Use higher resolution imagery
- Manually create road mask from OSM data
- Adjust segmentation parameters in `prepare_bangalore_data.py`

**Too much/little unused land?**
- Adjust NDVI thresholds
- Use pre-classified land cover data

**No roads generated?**
- Check if unused land regions are large enough
- Increase `max_road_length` parameter
- Verify unused land is not too far from main roads

## Full Documentation

For detailed instructions, see: [`BANGALORE_REAL_DATA_GUIDE.md`](BANGALORE_REAL_DATA_GUIDE.md)

