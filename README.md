# Real-World Urban Road Planning for Empty Land

An AI-based urban planning system that generates road networks on empty land using satellite-derived maps. The system extracts dominant road orientations from existing road networks using Principal Component Analysis (PCA) and generates new roads aligned with these orientations.

## Key Features

- **Orientation-Aware Planning**: Extracts dominant road orientations from existing networks using PCA on skeletonized road pixels
- **Realistic Geometry**: Generates roads parallel or perpendicular to dominant orientations (not restricted to vertical/horizontal)
- **Connectivity**: Ensures new roads connect to existing road networks
- **RL-Compatible**: Provides reward hooks for reinforcement learning integration
- **Fully Offline**: Works with pre-processed NumPy arrays/images, no external APIs

## Architecture

The system operates on a 2D grid representation where:
- **Grey pixels** → existing roads
- **Yellow pixels** → unused/empty land
- **Green pixels** → green cover

All inputs are assumed to be pre-processed and available as NumPy arrays (e.g., from Google Earth Engine or OpenStreetMap).

## Installation

### Requirements

- Python 3.7+
- NumPy
- scikit-image
- scikit-learn
- matplotlib

### Setup

**Recommended: Use a virtual environment**

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt
```

**Alternative: Install directly (may require --user flag on some systems)**

```bash
pip install -r requirements.txt
```

## Usage

### Basic Example

```python
import numpy as np
from road_planner import RoadPlanner

# Load your pre-processed grid (H, W, 3) RGB image
# or (H, W) grayscale/binary array
grid = np.load('your_satellite_data.npy')

# Initialize planner
planner = RoadPlanner(grid.shape[:2])

# Extract road pixels and unused land
road_mask = planner.extract_road_pixels(grid)
unused_mask = planner.extract_unused_land(grid, road_mask)

# Compute dominant orientation
dominant_angle, perp_angle = planner.compute_dominant_orientation(road_mask)
print(f"Dominant orientation: {np.degrees(dominant_angle):.2f} degrees")

# Generate new roads aligned with dominant orientation
new_roads = planner.generate_orientation_aligned_roads(
    unused_mask, road_mask, max_roads=10, road_length=60
)

# Check connectivity
is_connected, connection_points = planner.check_connectivity(new_roads, road_mask)

# Compute reward metrics (for RL)
metrics = planner.compute_reward_metrics(new_roads, road_mask, unused_mask)
```

### Running the Example Scripts

**Basic Example:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate  # On macOS/Linux

# Run the basic example
python example.py
```

**Bangalore-Specific Example:**
```bash
# Run with synthetic Bangalore-like data
python bangalore_example.py

# Or with your own Bangalore data
python bangalore_example.py path/to/bangalore_data.npy
# or
python bangalore_example.py path/to/bangalore_image.png
```

The Bangalore example will:
1. Load Bangalore satellite data (or generate synthetic data)
2. Identify main roads (arterials/highways)
3. Extract dominant road orientations using PCA
4. Generate roads connecting empty land to nearest main roads
5. Create grid-like patterns for large empty land regions
6. Create comprehensive visualizations with connectivity analysis

### Using Real Bangalore Satellite Data

**For detailed instructions on using real Bangalore satellite data, see: [`BANGALORE_REAL_DATA_GUIDE.md`](BANGALORE_REAL_DATA_GUIDE.md)**

**For Google Earth Engine setup and usage, see: [`GOOGLE_EARTH_ENGINE_GUIDE.md`](GOOGLE_EARTH_ENGINE_GUIDE.md)**

Quick start:
```bash
# 1. Get satellite data from Google Earth Engine (see GOOGLE_EARTH_ENGINE_GUIDE.md)
# 2. Convert GeoTIFF to PNG (if needed)
python convert_geotiff.py bangalore_sentinel2_rgb.tif bangalore_satellite.png

# 3. Prepare your satellite data
python prepare_bangalore_data.py bangalore_satellite.png bangalore_formatted.npy

# 4. Run road planning
python bangalore_example.py bangalore_formatted.npy
```

The preparation script will:
- Segment roads from satellite imagery
- Identify unused land and green cover
- Convert to the required format (grey=roads, yellow=unused, green=vegetation)

## Module Structure

### `road_planner.py`

Core road planning module with the `RoadPlanner` class:

- **`extract_road_pixels()`**: Extracts existing road pixels from grid
- **`extract_unused_land()`**: Identifies unused/empty land regions
- **`compute_dominant_orientation()`**: Uses PCA on skeletonized roads to find dominant orientation
- **`identify_main_roads()`**: Identifies main/primary roads (wider, longer segments)
- **`find_nearest_main_road()`**: Finds nearest main road from a point with direction
- **`generate_orientation_aligned_roads()`**: Generates new roads aligned with dominant orientations
- **`generate_roads_to_main_roads()`**: **NEW** - Generates roads connecting empty land to main roads with realistic patterns
- **`check_connectivity()`**: Verifies new roads connect to existing network
- **`compute_reward_metrics()`**: Computes RL-compatible reward metrics

### `visualize.py`

Visualization utilities:

- **`create_comparison_plot()`**: Creates side-by-side comparison of baseline vs orientation-aware results
- **`plot_road_skeleton()`**: Visualizes skeletonized roads with orientation vectors

### `example.py`

Complete example demonstrating the system with synthetic data.

### `bangalore_example.py`

Bangalore-specific road planning example that:
- Identifies main roads (arterials/highways)
- Connects empty land to nearest main roads
- Creates realistic grid-like road patterns
- Considers multiple factors: distance, orientation, connectivity

### `data_loader.py`

Utilities for loading Bangalore satellite data from various formats.

## Technical Details

### Orientation Extraction

1. **Skeletonization**: Existing roads are skeletonized to extract centerlines
2. **PCA Analysis**: Principal Component Analysis is applied to skeleton pixel coordinates
3. **Orientation**: The first principal component gives the dominant road direction
4. **Perpendicular**: The perpendicular direction is computed for grid-like road networks

### Road Generation

- Roads are generated from centroids of unused land regions
- Each road tries both dominant and perpendicular orientations
- Roads are drawn with configurable width and length
- Only roads overlapping unused land are kept

### Connectivity

- Uses distance transform to find nearest existing roads
- Checks if new roads are within threshold distance of existing roads
- Provides connection points for analysis

### RL Compatibility

The system provides reward hooks:

- **`connectivity_reward`**: Positive reward when new roads connect to existing network
- **`orientation_penalty`**: Penalty for deviation from dominant orientation
- **`coverage`**: Fraction of unused land covered by new roads

## Output

The system generates:

1. **Road skeleton visualization** (`road_skeleton.png`): Shows skeletonized roads with orientation vectors
2. **Comparison plot** (`road_planning_comparison.png`): Side-by-side comparison of:
   - Original roads and unused land
   - Axis-aligned baseline approach
   - Orientation-aware final approach

## Constraints

- **No GIS frameworks**: Uses only NumPy, scikit-image, scikit-learn, matplotlib
- **No external APIs**: Fully offline operation
- **Pre-processed inputs**: Assumes data is already loaded as NumPy arrays
- **Research prototype**: Designed for academic/research use, not production

## Future RL Integration

This module is designed to work with reinforcement learning agents. The RL agent will:

1. Decide where to place roads (action space)
2. Use `compute_reward_metrics()` to get rewards
3. Learn optimal road placement policies

The current implementation provides a deterministic road generation function that can be called by the RL agent.

## License

This is a research prototype for academic use.

## Citation

If you use this code in your research, please cite:

```
Real-World Urban Road Planning for Empty Land using Satellite-Derived Maps and Reinforcement Learning
```

