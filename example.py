"""
Example script demonstrating orientation-aware road planning.

This script generates sample data and demonstrates the road planning system.
"""

import numpy as np
import matplotlib.pyplot as plt
from road_planner import RoadPlanner
from visualize import create_comparison_plot, plot_road_skeleton


def generate_sample_data(shape=(400, 400), num_roads=5, road_width=8):
    """
    Generate sample satellite-derived map data.
    
    Parameters:
    -----------
    shape : tuple
        Grid shape (height, width)
    num_roads : int
        Number of existing roads to generate
    road_width : int
        Width of roads in pixels
    
    Returns:
    --------
    grid : np.ndarray, shape (H, W, 3)
        RGB grid with color-coded regions
    road_mask : np.ndarray
        Binary mask of existing roads
    unused_mask : np.ndarray
        Binary mask of unused land
    """
    H, W = shape
    grid = np.ones((H, W, 3))
    
    # Start with green cover (green pixels)
    grid[:, :] = [0.2, 0.6, 0.2]
    
    # Generate some existing roads with a dominant orientation
    # Create roads at an angle (not just horizontal/vertical)
    road_mask = np.zeros((H, W), dtype=bool)
    
    # Main diagonal road
    dominant_angle = np.radians(35)  # 35 degrees from horizontal
    center_y, center_x = H // 2, W // 2
    
    for i in range(num_roads):
        # Vary the starting point
        offset = (i - num_roads // 2) * 50
        start_y = center_y + offset * np.sin(dominant_angle + np.pi/2)
        start_x = center_x + offset * np.cos(dominant_angle + np.pi/2)
        
        # Draw road segment
        length = min(H, W) * 0.6
        for t in np.linspace(-length/2, length/2, int(length)):
            y = int(start_y + t * np.sin(dominant_angle))
            x = int(start_x + t * np.cos(dominant_angle))
            
            if 0 <= y < H and 0 <= x < W:
                # Draw road with width
                for dy in range(-road_width//2, road_width//2 + 1):
                    for dx in range(-road_width//2, road_width//2 + 1):
                        y_new = y + dy
                        x_new = x + dx
                        if 0 <= y_new < H and 0 <= x_new < W:
                            road_mask[y_new, x_new] = True
    
    # Add some perpendicular roads
    perp_angle = dominant_angle + np.pi / 2
    for i in range(2):
        offset = (i - 0.5) * 80
        start_y = center_y + offset * np.sin(dominant_angle)
        start_x = center_x + offset * np.cos(dominant_angle)
        
        length = min(H, W) * 0.4
        for t in np.linspace(-length/2, length/2, int(length)):
            y = int(start_y + t * np.sin(perp_angle))
            x = int(start_x + t * np.cos(perp_angle))
            
            if 0 <= y < H and 0 <= x < W:
                for dy in range(-road_width//2, road_width//2 + 1):
                    for dx in range(-road_width//2, road_width//2 + 1):
                        y_new = y + dy
                        x_new = x + dx
                        if 0 <= y_new < H and 0 <= x_new < W:
                            road_mask[y_new, x_new] = True
    
    # Set road pixels to grey
    grid[road_mask] = [0.5, 0.5, 0.5]
    
    # Create unused land regions (yellow)
    unused_mask = np.zeros((H, W), dtype=bool)
    
    # Create rectangular regions of unused land
    num_regions = 8
    for i in range(num_regions):
        # Random position
        y_center = np.random.randint(H // 4, 3 * H // 4)
        x_center = np.random.randint(W // 4, 3 * W // 4)
        
        # Random size
        h_size = np.random.randint(30, 80)
        w_size = np.random.randint(30, 80)
        
        y_min = max(0, y_center - h_size // 2)
        y_max = min(H, y_center + h_size // 2)
        x_min = max(0, x_center - w_size // 2)
        x_max = min(W, x_center + w_size // 2)
        
        # Only if not overlapping with roads
        region_mask = np.zeros((H, W), dtype=bool)
        region_mask[y_min:y_max, x_min:x_max] = True
        
        if not np.any(region_mask & road_mask):
            unused_mask[y_min:y_max, x_min:x_max] = True
    
    # Set unused land to yellow
    grid[unused_mask] = [1.0, 1.0, 0.0]
    
    return grid, road_mask, unused_mask


def generate_axis_aligned_roads(planner, unused_mask, road_mask, max_roads=10, road_length=50):
    """
    Generate roads using axis-aligned approach (baseline).
    
    Parameters:
    -----------
    planner : RoadPlanner
        Road planner instance
    unused_mask : np.ndarray
        Binary mask of unused land
    road_mask : np.ndarray
        Binary mask of existing roads
    max_roads : int
        Maximum number of roads
    road_length : float
        Length of roads
    
    Returns:
    --------
    new_roads : np.ndarray
        Binary mask of new roads
    """
    new_roads = np.zeros(planner.grid_shape, dtype=bool)
    
    # Find centroids
    from skimage.measure import label, regionprops
    labeled = label(unused_mask)
    regions = regionprops(labeled)
    
    centroids = []
    for region in regions:
        if region.area >= 100:
            centroids.append((int(region.centroid[0]), int(region.centroid[1])))
    
    centroids = centroids[:max_roads]
    
    # Generate horizontal and vertical roads
    for centroid in centroids:
        # Try horizontal first
        segment_h = planner.generate_road_segment(centroid, 0.0, road_length)
        if np.any(segment_h & unused_mask):
            new_roads |= segment_h
        else:
            # Try vertical
            segment_v = planner.generate_road_segment(centroid, np.pi / 2, road_length)
            if np.any(segment_v & unused_mask):
                new_roads |= segment_v
    
    return new_roads


def main():
    """Main example function."""
    print("Generating sample satellite-derived map data...")
    grid, road_mask, unused_mask = generate_sample_data(shape=(400, 400))
    
    print("Initializing road planner...")
    planner = RoadPlanner(grid.shape[:2])
    
    print("Extracting road pixels and computing dominant orientation...")
    extracted_roads = planner.extract_road_pixels(grid)
    extracted_unused = planner.extract_unused_land(grid, extracted_roads)
    
    # Compute dominant orientation
    dominant_angle, perp_angle = planner.compute_dominant_orientation(extracted_roads)
    print(f"Dominant orientation: {np.degrees(dominant_angle):.2f} degrees")
    print(f"Perpendicular orientation: {np.degrees(perp_angle):.2f} degrees")
    
    # Plot skeleton
    print("Plotting road skeleton...")
    plot_road_skeleton(planner.road_skeleton, dominant_angle, save_path='road_skeleton.png')
    
    # Generate axis-aligned roads (baseline)
    print("Generating axis-aligned roads (baseline)...")
    axis_aligned_roads = generate_axis_aligned_roads(
        planner, extracted_unused, extracted_roads, max_roads=10, road_length=60
    )
    
    # Generate orientation-aware roads
    print("Generating orientation-aware roads...")
    orientation_aligned_roads = planner.generate_orientation_aligned_roads(
        extracted_unused, extracted_roads, max_roads=10, road_length=60
    )
    
    # Check connectivity
    is_connected, connection_points = planner.check_connectivity(
        orientation_aligned_roads, extracted_roads
    )
    print(f"Orientation-aware roads connected: {is_connected}")
    print(f"Number of connection points: {len(connection_points)}")
    
    # Compute reward metrics
    metrics = planner.compute_reward_metrics(
        orientation_aligned_roads, extracted_roads, extracted_unused
    )
    print("\nReward Metrics:")
    for key, value in metrics.items():
        print(f"  {key}: {value:.4f}")
    
    # Create comparison plot
    print("\nCreating comparison plot...")
    create_comparison_plot(
        grid, extracted_roads, extracted_unused,
        axis_aligned_roads, orientation_aligned_roads,
        dominant_angle, save_path='road_planning_comparison.png'
    )
    
    print("\nDone! Check 'road_planning_comparison.png' and 'road_skeleton.png'")
    print("You can also call plt.show() to display the plots interactively.")


if __name__ == '__main__':
    main()

