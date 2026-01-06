"""
Visualization module for road planning results.

Creates comparison plots showing original roads, axis-aligned baseline,
and orientation-aware road generation.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Arrow


def create_comparison_plot(original_grid, existing_roads, unused_land,
                          axis_aligned_roads, orientation_aligned_roads,
                          dominant_angle, save_path=None):
    """
    Create a comparison plot showing different road generation approaches.
    
    Parameters:
    -----------
    original_grid : np.ndarray
        Original input grid
    existing_roads : np.ndarray
        Binary mask of existing roads
    unused_land : np.ndarray
        Binary mask of unused land
    axis_aligned_roads : np.ndarray
        Roads generated with axis-aligned approach (baseline)
    orientation_aligned_roads : np.ndarray
        Roads generated with orientation-aware approach
    dominant_angle : float
        Dominant orientation angle in radians
    save_path : str, optional
        Path to save the figure
    """
    fig, axes = plt.subplots(2, 2, figsize=(14, 14))
    
    # Original roads
    ax = axes[0, 0]
    display_original = np.zeros((*original_grid.shape[:2], 3))
    display_original[existing_roads] = [0.5, 0.5, 0.5]  # Grey for roads
    display_original[unused_land] = [1.0, 1.0, 0.0]  # Yellow for unused
    ax.imshow(display_original)
    ax.set_title('Original: Existing Roads and Unused Land', fontsize=12, fontweight='bold')
    ax.axis('off')
    
    # Add orientation arrow
    center_y, center_x = np.array(existing_roads.shape) // 2
    arrow_length = min(existing_roads.shape) * 0.2
    dx = arrow_length * np.cos(dominant_angle)
    dy = arrow_length * np.sin(dominant_angle)
    arrow = Arrow(center_x, center_y, dx, dy, width=5, color='red', alpha=0.7)
    ax.add_patch(arrow)
    ax.text(center_x + dx + 10, center_y + dy, 
            f'Dominant: {np.degrees(dominant_angle):.1f}°', 
            color='red', fontsize=10, fontweight='bold')
    
    # Axis-aligned baseline
    ax = axes[0, 1]
    display_baseline = display_original.copy()
    display_baseline[axis_aligned_roads] = [1.0, 0.0, 0.0]  # Red for new roads
    ax.imshow(display_baseline)
    ax.set_title('Baseline: Axis-Aligned Road Generation', fontsize=12, fontweight='bold')
    ax.axis('off')
    
    # Orientation-aware result
    ax = axes[1, 0]
    display_final = display_original.copy()
    display_final[orientation_aligned_roads] = [0.0, 1.0, 0.0]  # Green for new roads
    ax.imshow(display_final)
    ax.set_title('Final: Orientation-Aware Road Generation', fontsize=12, fontweight='bold')
    ax.axis('off')
    
    # Side-by-side comparison
    ax = axes[1, 1]
    comparison = np.hstack([
        display_baseline,
        display_final
    ])
    ax.imshow(comparison)
    ax.set_title('Comparison: Baseline (Left) vs Orientation-Aware (Right)', 
                 fontsize=12, fontweight='bold')
    ax.axis('off')
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Figure saved to {save_path}")
    
    return fig


def plot_road_skeleton(skeleton, dominant_angle, save_path=None):
    """
    Plot the skeletonized roads with dominant orientation.
    
    Parameters:
    -----------
    skeleton : np.ndarray
        Binary mask of skeletonized roads
    dominant_angle : float
        Dominant orientation angle in radians
    save_path : str, optional
        Path to save the figure
    """
    fig, ax = plt.subplots(1, 1, figsize=(10, 10))
    
    ax.imshow(skeleton, cmap='gray')
    ax.set_title('Skeletonized Roads with Dominant Orientation', fontsize=12, fontweight='bold')
    
    # Add orientation arrow
    center_y, center_x = np.array(skeleton.shape) // 2
    arrow_length = min(skeleton.shape) * 0.3
    dx = arrow_length * np.cos(dominant_angle)
    dy = arrow_length * np.sin(dominant_angle)
    arrow = Arrow(center_x, center_y, dx, dy, width=5, color='red', alpha=0.8)
    ax.add_patch(arrow)
    
    # Perpendicular orientation
    perp_angle = dominant_angle + np.pi / 2
    dx_perp = arrow_length * 0.5 * np.cos(perp_angle)
    dy_perp = arrow_length * 0.5 * np.sin(perp_angle)
    arrow_perp = Arrow(center_x, center_y, dx_perp, dy_perp, width=3, color='blue', alpha=0.6)
    ax.add_patch(arrow_perp)
    
    ax.text(center_x + dx + 10, center_y + dy, 
            f'Dominant: {np.degrees(dominant_angle):.1f}°', 
            color='red', fontsize=10, fontweight='bold')
    ax.text(center_x + dx_perp + 10, center_y + dy_perp, 
            f'Perpendicular: {np.degrees(perp_angle):.1f}°', 
            color='blue', fontsize=10)
    
    ax.axis('off')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig

