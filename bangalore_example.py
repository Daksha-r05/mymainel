"""
Bangalore-specific road planning example.

This script demonstrates road planning for empty lands in Bangalore,
considering proximity to main roads and realistic road network patterns.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from scipy.ndimage import binary_dilation
from road_planner import RoadPlanner
from visualize import create_comparison_plot, plot_road_skeleton
from data_loader import load_bangalore_grid, convert_to_standard_format, save_planning_result


def plan_roads_for_bangalore(grid_path=None, numpy_path=None, 
                             output_dir='bangalore_results'):
    """
    Plan roads for Bangalore empty lands.
    
    Parameters:
    -----------
    grid_path : str, optional
        Path to RGB image file of Bangalore
    numpy_path : str, optional
        Path to NumPy array file of Bangalore data
    output_dir : str
        Directory to save results
    """
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    print("=" * 60)
    print("Bangalore Urban Road Planning System")
    print("=" * 60)
    
    # Load data
    if grid_path or numpy_path:
        print(f"\nLoading Bangalore data from {grid_path or numpy_path}...")
        try:
            grid = load_bangalore_grid(image_path=grid_path, numpy_path=numpy_path)
            print(f"Loaded grid with shape: {grid.shape}")
        except Exception as e:
            print(f"Error loading data: {e}")
            print("Using synthetic data for demonstration...")
            grid = generate_bangalore_like_data()
    else:
        print("No data path provided. Using synthetic Bangalore-like data...")
        grid = generate_bangalore_like_data()
    
    # Initialize planner
    print("\nInitializing road planner...")
    planner = RoadPlanner(grid.shape[:2])
    
    # Extract road pixels and unused land
    print("Extracting road pixels and unused land...")
    road_mask = planner.extract_road_pixels(grid)
    unused_mask = planner.extract_unused_land(grid, road_mask)
    
    print(f"  - Existing roads: {np.sum(road_mask)} pixels")
    print(f"  - Unused land: {np.sum(unused_mask)} pixels")
    
    # Identify main roads
    print("\nIdentifying main roads...")
    main_roads = planner.identify_main_roads(road_mask, min_width=10, connectivity_threshold=150)
    print(f"  - Main roads identified: {np.sum(main_roads)} pixels")
    
    # Compute dominant orientation
    print("\nComputing dominant road orientation...")
    dominant_angle, perp_angle = planner.compute_dominant_orientation(road_mask)
    print(f"  - Dominant orientation: {np.degrees(dominant_angle):.2f} degrees")
    print(f"  - Perpendicular orientation: {np.degrees(perp_angle):.2f} degrees")
    
    # Plot skeleton
    print("\nVisualizing road skeleton...")
    plot_road_skeleton(
        planner.road_skeleton, 
        dominant_angle, 
        save_path=f'{output_dir}/bangalore_road_skeleton.png'
    )
    
    # Generate roads connecting to main roads
    print("\nGenerating roads connecting empty land to main roads...")
    print("  (Considering: distance to main roads, orientation alignment, grid patterns)")
    
    new_roads, road_info = planner.generate_roads_to_main_roads(
        unused_mask=unused_mask,
        road_mask=road_mask,
        main_road_mask=main_roads,
        max_roads=100,  # Increased from 30
        min_road_length=100,  # Increased from 40
        max_road_length=800,  # Increased from 300 (better for large images)
        road_width=20,  # Increased from 6 (much more visible)
        grid_spacing=150  # Increased from 60 (better spacing for large areas)
    )
    
    print(f"  - Generated {len(road_info)} access roads")
    print(f"  - Total new road pixels: {np.sum(new_roads)}")
    
    # Check connectivity
    print("\nChecking connectivity...")
    is_connected, connection_points = planner.check_connectivity(new_roads, road_mask, threshold=15)
    print(f"  - Roads connected to existing network: {is_connected}")
    print(f"  - Connection points: {len(connection_points)}")
    
    # Compute metrics
    print("\nComputing planning metrics...")
    metrics = planner.compute_reward_metrics(new_roads, road_mask, unused_mask)
    print("\nPlanning Metrics:")
    for key, value in metrics.items():
        if isinstance(value, (int, float)):
            print(f"  - {key}: {value:.4f}")
        else:
            print(f"  - {key}: {value}")
    
    # Additional analysis
    print("\nRoad Network Analysis:")
    coverage = np.sum(new_roads & unused_mask) / (np.sum(unused_mask) + 1e-10)
    print(f"  - Coverage of unused land: {coverage * 100:.2f}%")
    
    # Distance to main roads analysis
    if len(road_info) > 0:
        avg_distance = np.mean([np.sqrt((r['start'][0] - r['end'][0])**2 + 
                                       (r['start'][1] - r['end'][1])**2) 
                               for r in road_info])
        print(f"  - Average distance to main roads: {avg_distance:.2f} pixels")
    
    # Create visualization
    print("\nCreating visualization...")
    
    # Create a comprehensive comparison plot - larger for better visibility
    fig, axes = plt.subplots(2, 2, figsize=(20, 20))
    
    # Original with main roads highlighted
    ax = axes[0, 0]
    display = np.zeros((*grid.shape[:2], 3))
    display[road_mask & ~main_roads] = [0.4, 0.4, 0.4]  # Regular roads - darker grey
    display[main_roads] = [0.8, 0.2, 0.2]  # Main roads - red
    display[unused_mask] = [1.0, 1.0, 0.0]  # Unused land - yellow
    ax.imshow(display)
    ax.set_title('Original: Roads (Grey), Main Roads (Red), Unused Land (Yellow)', 
                 fontsize=11, fontweight='bold')
    ax.axis('off')
    
    # New roads overlay - make them more prominent
    ax = axes[0, 1]
    display_new = display.copy()
    # Make new roads bright green and more visible
    display_new[new_roads] = [0.0, 1.0, 0.0]  # Bright green
    # Add a slight glow effect by dilating new roads slightly for visualization
    new_roads_dilated = binary_dilation(new_roads, structure=np.ones((3, 3)))
    display_new[new_roads_dilated & ~new_roads] = [0.2, 0.8, 0.2]  # Lighter green glow
    ax.imshow(display_new)
    ax.set_title(f'Road Planning Result: {len(road_info)} New Roads (Bright Green)', 
                 fontsize=11, fontweight='bold')
    ax.axis('off')
    
    # Connectivity visualization - make new roads more visible
    ax = axes[1, 0]
    display_conn = display.copy()
    display_conn[new_roads] = [0.0, 1.0, 0.0]  # Bright green for new roads
    if connection_points:
        # Show more connection points and make them more visible
        for y, x in connection_points[:200]:  # Show first 200 connection points
            # Draw larger, more visible circles at connections
            circle = Circle((x, y), 5, color='cyan', alpha=0.9, linewidth=2, fill=False)
            ax.add_patch(circle)
    ax.imshow(display_conn)
    ax.set_title(f'Connectivity: {len(connection_points)} Connection Points (Cyan Circles)', 
                 fontsize=11, fontweight='bold')
    ax.axis('off')
    
    # Final result
    ax = axes[1, 1]
    display_final = display_new.copy()
    ax.imshow(display_final)
    ax.set_title('Final Road Network', fontsize=11, fontweight='bold')
    ax.axis('off')
    
    plt.tight_layout()
    plt.savefig(f'{output_dir}/bangalore_road_planning.png', dpi=150, bbox_inches='tight')
    print(f"  - Visualization saved to {output_dir}/bangalore_road_planning.png")
    
    # Save result
    save_planning_result(
        grid, new_roads, road_mask, 
        f'{output_dir}/bangalore_result.png'
    )
    
    print("\n" + "=" * 60)
    print("Road planning completed successfully!")
    print("=" * 60)
    print(f"\nResults saved in: {output_dir}/")
    print("  - bangalore_road_skeleton.png")
    print("  - bangalore_road_planning.png")
    print("  - bangalore_result.png")
    
    return planner, new_roads, metrics


def generate_bangalore_like_data(shape=(600, 600)):
    """
    Generate synthetic data that mimics Bangalore's road structure.
    Bangalore typically has:
    - Radial and grid-like road patterns
    - Multiple main arterial roads
    - Irregular empty land patches
    """
    H, W = shape
    grid = np.ones((H, W, 3)) * 0.2  # Dark background
    
    # Start with green cover
    grid[:, :] = [0.2, 0.5, 0.2]
    
    road_mask = np.zeros((H, W), dtype=bool)
    
    # Create main arterial roads (wider, longer)
    # Main road 1: Horizontal
    main_road_y = H // 2
    road_width = 12
    for x in range(0, W, 2):
        for dy in range(-road_width//2, road_width//2 + 1):
            y = main_road_y + dy
            if 0 <= y < H:
                road_mask[y, x] = True
    
    # Main road 2: Diagonal (common in Bangalore)
    angle = np.radians(45)
    center_y, center_x = H // 2, W // 2
    length = min(H, W) * 0.8
    for t in np.linspace(-length/2, length/2, int(length)):
        x = int(center_x + t * np.cos(angle))
        y = int(center_y + t * np.sin(angle))
        if 0 <= y < H and 0 <= x < W:
            for dy in range(-road_width//2, road_width//2 + 1):
                for dx in range(-road_width//2, road_width//2 + 1):
                    y_new = y + dy
                    x_new = x + dx
                    if 0 <= y_new < H and 0 <= x_new < W:
                        road_mask[y_new, x_new] = True
    
    # Main road 3: Vertical
    main_road_x = W // 2
    for y in range(0, H, 2):
        for dx in range(-road_width//2, road_width//2 + 1):
            x = main_road_x + dx
            if 0 <= x < W:
                road_mask[y, x] = True
    
    # Add some secondary roads (narrower)
    secondary_width = 6
    for i in range(3):
        offset = (i - 1) * 100
        # Horizontal secondary roads
        for x in range(0, W, 1):
            y = main_road_y + offset
            if 0 <= y < H:
                for dy in range(-secondary_width//2, secondary_width//2 + 1):
                    y_new = y + dy
                    if 0 <= y_new < H and not road_mask[y_new, x]:
                        road_mask[y_new, x] = True
    
    # Set road pixels to grey
    grid[road_mask] = [0.5, 0.5, 0.5]
    
    # Create irregular empty land patches
    unused_mask = np.zeros((H, W), dtype=bool)
    np.random.seed(42)
    
    num_patches = 15
    attempts = 0
    max_attempts = 50
    
    while np.sum(unused_mask) < 5000 and attempts < max_attempts:
        attempts += 1
        # Random position
        y_center = np.random.randint(H // 4, 3 * H // 4)
        x_center = np.random.randint(W // 4, 3 * W // 4)
        
        # Irregular shape
        h_size = np.random.randint(50, 150)
        w_size = np.random.randint(50, 150)
        
        # Create rectangular patch (simpler and more reliable)
        y_min = max(0, y_center - h_size // 2)
        y_max = min(H, y_center + h_size // 2)
        x_min = max(0, x_center - w_size // 2)
        x_max = min(W, x_center + w_size // 2)
        
        # Create region mask
        region_mask = np.zeros((H, W), dtype=bool)
        region_mask[y_min:y_max, x_min:x_max] = True
        
        # Only add if not overlapping with roads (allow small overlap)
        overlap = np.sum(region_mask & road_mask)
        total_region = np.sum(region_mask)
        
        if overlap / (total_region + 1e-10) < 0.1:  # Less than 10% overlap
            unused_mask |= region_mask
    
    # Set unused land to yellow
    grid[unused_mask] = [1.0, 1.0, 0.0]
    
    return grid


if __name__ == '__main__':
    # Example usage
    import sys
    
    if len(sys.argv) > 1:
        # Load from file
        data_path = sys.argv[1]
        if data_path.endswith('.npy'):
            plan_roads_for_bangalore(numpy_path=data_path)
        else:
            plan_roads_for_bangalore(grid_path=data_path)
    else:
        # Use synthetic data
        print("No data file provided. Using synthetic Bangalore-like data.")
        print("Usage: python bangalore_example.py <path_to_data>")
        print()
        plan_roads_for_bangalore()

