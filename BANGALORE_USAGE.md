# Bangalore Road Planning - Usage Guide

## Overview

This system is specifically designed for planning roads on empty lands in Bangalore, considering:
- **Proximity to main roads**: Connects empty land to nearest main arterial roads
- **Realistic road layouts**: Creates grid-like patterns aligned with existing road orientations
- **Multiple factors**: Considers distance, orientation alignment, and connectivity

## Key Features for Bangalore

### 1. Main Road Identification
The system automatically identifies main roads (arterials/highways) based on:
- **Width**: Wider roads are considered main roads
- **Length**: Long connected segments are identified as main roads
- These form the backbone of the road network

### 2. Smart Road Generation
Roads are generated using a two-strategy approach:

**Strategy 1: Direct Access Roads**
- Connects empty land centroids to nearest main roads
- Blends direction to main road (70%) with dominant orientation (30%)
- Ensures realistic alignment while prioritizing connectivity

**Strategy 2: Grid Patterns**
- For large empty land regions (>500 pixels)
- Creates grid-like road networks aligned with dominant orientation
- Provides secondary roads for better internal connectivity

### 3. Multi-Factor Planning
The system considers:
- ✅ Distance to nearest main road
- ✅ Dominant road orientation (from PCA analysis)
- ✅ Unused land coverage
- ✅ Connectivity to existing network
- ✅ Realistic road geometry

## Usage

### Quick Start

```bash
# Activate virtual environment
source venv/bin/activate

# Run with synthetic data (for testing)
python bangalore_example.py

# Run with your Bangalore data
python bangalore_example.py your_bangalore_data.npy
```

### Loading Your Bangalore Data

**Option 1: NumPy Array**
```python
import numpy as np
from bangalore_example import plan_roads_for_bangalore

# Your data should be shape (H, W, 3) RGB
# Grey = roads, Yellow = unused land, Green = green cover
grid = np.load('bangalore_data.npy')
plan_roads_for_bangalore(numpy_path='bangalore_data.npy')
```

**Option 2: RGB Image**
```python
from bangalore_example import plan_roads_for_bangalore

# PNG, JPG, etc. with color-coded pixels
plan_roads_for_bangalore(grid_path='bangalore_satellite.png')
```

**Option 3: Convert from Raw Data**
```python
from data_loader import convert_to_standard_format
import numpy as np

# If you have separate masks
satellite_image = np.load('satellite.npy')
road_mask = np.load('roads.npy')  # Binary mask
land_cover = np.load('land_cover.npy')  # Classification

grid = convert_to_standard_format(
    satellite_image, 
    road_mask=road_mask,
    land_cover=land_cover
)
np.save('bangalore_formatted.npy', grid)
```

## Customization

### Adjust Road Generation Parameters

```python
from road_planner import RoadPlanner
from bangalore_example import plan_roads_for_bangalore

# Modify in bangalore_example.py or create custom script:
new_roads, road_info = planner.generate_roads_to_main_roads(
    unused_mask=unused_mask,
    road_mask=road_mask,
    main_road_mask=main_roads,
    max_roads=30,           # Maximum roads to generate
    min_road_length=40,     # Minimum road length (pixels)
    max_road_length=300,    # Maximum road length (pixels)
    road_width=6,           # Road width (pixels)
    grid_spacing=60         # Spacing for grid patterns (pixels)
)
```

### Adjust Main Road Identification

```python
main_roads = planner.identify_main_roads(
    road_mask,
    min_width=10,              # Minimum width to be main road
    connectivity_threshold=150  # Minimum length for main road
)
```

## Output

The system generates:

1. **`bangalore_road_skeleton.png`**: Road skeleton with orientation vectors
2. **`bangalore_road_planning.png`**: Comprehensive 4-panel visualization:
   - Original roads with main roads highlighted
   - New roads overlay
   - Connectivity visualization
   - Final result
3. **`bangalore_result.png`**: Final road network result

## Metrics

The system provides:
- **Connectivity**: Whether roads connect to existing network
- **Coverage**: Percentage of unused land covered by roads
- **Distance to main roads**: Average distance from empty land to main roads
- **Road count**: Number of access roads generated

## Tips for Bangalore Data

1. **Data Preparation**:
   - Ensure roads are clearly identifiable (grey pixels)
   - Mark empty land clearly (yellow pixels)
   - Align all data to same grid resolution

2. **Parameter Tuning**:
   - For dense urban areas: reduce `grid_spacing` (40-50)
   - For sparse areas: increase `max_road_length` (400-500)
   - For narrow roads: reduce `road_width` (4-5)

3. **Main Road Identification**:
   - If main roads aren't identified correctly, adjust `min_width`
   - For Bangalore's wide roads, try `min_width=12-15`

4. **Orientation**:
   - The system automatically extracts dominant orientation
   - Works well with Bangalore's mixed grid/radial patterns

## Example Workflow

```python
from road_planner import RoadPlanner
from data_loader import load_bangalore_grid
import numpy as np

# 1. Load data
grid = load_bangalore_grid(numpy_path='bangalore.npy')

# 2. Initialize planner
planner = RoadPlanner(grid.shape[:2])

# 3. Extract features
road_mask = planner.extract_road_pixels(grid)
unused_mask = planner.extract_unused_land(grid, road_mask)

# 4. Identify main roads
main_roads = planner.identify_main_roads(road_mask)

# 5. Compute orientation
planner.compute_dominant_orientation(road_mask)

# 6. Generate roads
new_roads, road_info = planner.generate_roads_to_main_roads(
    unused_mask, road_mask, main_roads
)

# 7. Analyze results
metrics = planner.compute_reward_metrics(new_roads, road_mask, unused_mask)
print(f"Connectivity: {metrics['is_connected']}")
print(f"Coverage: {metrics['coverage']*100:.2f}%")
```

## Troubleshooting

**Problem**: No roads generated
- **Solution**: Check if unused land regions are large enough (min 100 pixels)
- Check if empty land is far from main roads (may exceed max_road_length)

**Problem**: Roads don't connect
- **Solution**: Increase `max_road_length` or reduce `min_road_length`
- Check connectivity threshold in `check_connectivity()`

**Problem**: Too many/few roads
- **Solution**: Adjust `max_roads` parameter
- Adjust `grid_spacing` for grid patterns

**Problem**: Main roads not identified
- **Solution**: Adjust `min_width` and `connectivity_threshold`
- Manually provide main_road_mask if needed

