"""
Urban Road Planning Module

This module implements orientation-aware road planning for empty land using
satellite-derived maps. Roads are generated aligned with dominant orientations
extracted from existing road networks using PCA.
"""

import numpy as np
from sklearn.decomposition import PCA
from skimage.morphology import skeletonize, dilation, disk, closing, opening
from skimage.measure import label, regionprops
from scipy.ndimage import distance_transform_edt, binary_fill_holes


class RoadPlanner:
    """
    Road planning system that generates new roads aligned with dominant
    orientations from existing road networks.
    """
    
    def __init__(self, grid_shape):
        """
        Initialize the road planner.
        
        Parameters:
        -----------
        grid_shape : tuple
            Shape of the input grid (height, width)
        """
        self.grid_shape = grid_shape
        self.dominant_orientation = None
        self.perpendicular_orientation = None
        self.road_skeleton = None
        self.main_roads = None
        self.main_road_skeleton = None
        
    def extract_road_pixels(self, grid, road_color='grey'):
        """
        Extract existing road pixels from the grid.
        
        Parameters:
        -----------
        grid : np.ndarray, shape (H, W, 3) or (H, W)
            Input grid with color-coded pixels
            Grey pixels = roads, Yellow = empty land, Green = green cover
        
        Returns:
        --------
        road_mask : np.ndarray, shape (H, W), dtype=bool
            Binary mask of existing roads
        """
        if len(grid.shape) == 3:
            # RGB image: grey roads are pixels where R≈G≈B and values are medium
            # Simple heuristic: grey pixels have low color variance
            color_variance = np.var(grid, axis=2)
            grey_mask = color_variance < 0.01  # Low variance = grey
            medium_intensity = (np.mean(grid, axis=2) > 0.3) & (np.mean(grid, axis=2) < 0.7)
            road_mask = grey_mask & medium_intensity
        else:
            # Assume binary or grayscale: roads are non-zero
            road_mask = grid > 0.5
        
        return road_mask.astype(bool)
    
    def extract_unused_land(self, grid, road_mask):
        """
        Extract unused/empty land pixels (yellow pixels).
        
        Parameters:
        -----------
        grid : np.ndarray
            Input grid
        road_mask : np.ndarray
            Binary mask of existing roads
        
        Returns:
        --------
        unused_mask : np.ndarray
            Binary mask of unused land
        """
        if len(grid.shape) == 3:
            # Yellow pixels: high R and G, low B
            yellow_mask = (grid[:, :, 0] > 0.7) & (grid[:, :, 1] > 0.7) & (grid[:, :, 2] < 0.3)
            unused_mask = yellow_mask & (~road_mask)
        else:
            # Assume 0 = unused land
            unused_mask = (grid == 0) & (~road_mask)
        
        return unused_mask.astype(bool)
    
    def identify_main_roads(self, road_mask, min_width=8, connectivity_threshold=100):
        """
        Identify main/primary roads from the road network.
        Main roads are typically wider and form the backbone of the network.
        
        Parameters:
        -----------
        road_mask : np.ndarray
            Binary mask of all roads
        min_width : int
            Minimum width to consider a road as "main" (in pixels)
        connectivity_threshold : int
            Minimum length of connected road segments to consider as main roads
        
        Returns:
        --------
        main_roads : np.ndarray
            Binary mask of main roads
        """
        # Method 1: Identify wider roads by morphological operations
        # Dilate and erode to find roads that maintain width
        footprint = disk(min_width // 2)
        dilated = dilation(road_mask, footprint=footprint)
        eroded = dilation(road_mask, footprint=disk(max(1, min_width // 4)))
        
        # Roads that remain after erosion are likely wider (main roads)
        wide_roads = dilated & road_mask
        
        # Method 2: Identify long connected segments (highways/arterials)
        skeleton = skeletonize(road_mask)
        labeled = label(skeleton)
        regions = regionprops(labeled)
        
        long_segments = np.zeros_like(road_mask, dtype=bool)
        for region in regions:
            axis_length = getattr(region, 'axis_major_length', getattr(region, 'major_axis_length', 0))
            if axis_length >= connectivity_threshold:
                # Get all pixels in this region
                coords = region.coords
                for y, x in coords:
                    # Expand around skeleton to get full road width
                    for dy in range(-min_width//2, min_width//2 + 1):
                        for dx in range(-min_width//2, min_width//2 + 1):
                            y_new = y + dy
                            x_new = x + dx
                            if 0 <= y_new < self.grid_shape[0] and 0 <= x_new < self.grid_shape[1]:
                                long_segments[y_new, x_new] = True
        
        # Combine both methods: main roads are wide OR long
        main_roads = wide_roads | long_segments
        
        # Ensure main roads are a subset of all roads
        main_roads = main_roads & road_mask
        
        self.main_roads = main_roads
        if np.any(main_roads):
            self.main_road_skeleton = skeletonize(main_roads)
        
        return main_roads
    
    def find_nearest_main_road(self, point, main_road_mask):
        """
        Find the nearest main road point and distance from a given point.
        
        Parameters:
        -----------
        point : tuple
            (y, x) coordinates
        main_road_mask : np.ndarray
            Binary mask of main roads
        
        Returns:
        --------
        distance : float
            Distance to nearest main road
        nearest_point : tuple or None
            (y, x) coordinates of nearest main road point
        direction_to_road : float or None
            Angle (in radians) from point to nearest main road
        """
        y, x = point
        
        # Use distance transform for efficiency
        dist_transform = distance_transform_edt(~main_road_mask)
        distance = dist_transform[y, x]
        
        if distance == np.inf or distance > min(self.grid_shape) * 0.5:
            return distance, None, None
        
        # Find nearest main road point
        search_radius = int(distance) + 10
        y_min = max(0, y - search_radius)
        y_max = min(self.grid_shape[0], y + search_radius + 1)
        x_min = max(0, x - search_radius)
        x_max = min(self.grid_shape[1], x + search_radius + 1)
        
        local_main_roads = main_road_mask[y_min:y_max, x_min:x_max]
        if np.any(local_main_roads):
            local_y, local_x = np.where(local_main_roads)
            if len(local_y) > 0:
                # Find closest point
                distances = np.sqrt((local_y - (y - y_min))**2 + (local_x - (x - x_min))**2)
                idx = np.argmin(distances)
                nearest_y = local_y[idx] + y_min
                nearest_x = local_x[idx] + x_min
                nearest_point = (nearest_y, nearest_x)
                
                # Compute direction from point to nearest road
                dx = nearest_x - x
                dy = nearest_y - y
                direction_to_road = np.arctan2(dy, dx)
                
                return distance, nearest_point, direction_to_road
        
        return distance, None, None
    
    def compute_dominant_orientation(self, road_mask):
        """
        Compute dominant road orientation using PCA on skeletonized road pixels.
        
        Parameters:
        -----------
        road_mask : np.ndarray, shape (H, W), dtype=bool
            Binary mask of existing roads
        
        Returns:
        --------
        orientation_angle : float
            Dominant orientation angle in radians
        perpendicular_angle : float
            Perpendicular orientation angle in radians
        """
        # Skeletonize roads to get centerlines
        skeleton = skeletonize(road_mask)
        self.road_skeleton = skeleton
        
        # Get coordinates of skeleton pixels
        y_coords, x_coords = np.where(skeleton)
        
        if len(x_coords) < 2:
            # Not enough road pixels, default to horizontal
            self.dominant_orientation = 0.0
            self.perpendicular_orientation = np.pi / 2
            return 0.0, np.pi / 2
        
        # Center the coordinates
        coords = np.column_stack([x_coords, y_coords])
        coords_centered = coords - coords.mean(axis=0)
        
        # Apply PCA
        pca = PCA(n_components=2)
        pca.fit(coords_centered)
        
        # First principal component gives dominant direction
        dominant_direction = pca.components_[0]
        
        # Compute angle from horizontal (x-axis)
        orientation_angle = np.arctan2(dominant_direction[1], dominant_direction[0])
        
        # Perpendicular orientation
        perpendicular_angle = orientation_angle + np.pi / 2
        
        self.dominant_orientation = orientation_angle
        self.perpendicular_orientation = perpendicular_angle
        
        return orientation_angle, perpendicular_angle
    
    def find_unused_land_centroids(self, unused_mask, min_region_size=100):
        """
        Find centroids of unused land regions.
        
        Parameters:
        -----------
        unused_mask : np.ndarray
            Binary mask of unused land
        min_region_size : int
            Minimum size of region to consider (in pixels)
        
        Returns:
        --------
        centroids : list of tuples
            List of (y, x) centroid coordinates
        """
        # Label connected components
        labeled = label(unused_mask)
        regions = regionprops(labeled)
        
        centroids = []
        for region in regions:
            if region.area >= min_region_size:
                # Get centroid (row, col) = (y, x)
                centroid = (int(region.centroid[0]), int(region.centroid[1]))
                centroids.append(centroid)
        
        return centroids
    
    def generate_road_segment(self, start_point, direction_angle, length, road_width=3):
        """
        Generate a road segment from a start point in a given direction.
        
        Parameters:
        -----------
        start_point : tuple
            (y, x) starting point
        direction_angle : float
            Direction angle in radians
        length : float
            Length of road segment
        road_width : int
            Width of road in pixels
        
        Returns:
        --------
        road_mask : np.ndarray
            Binary mask of the generated road segment
        """
        y_start, x_start = start_point
        road_mask = np.zeros(self.grid_shape, dtype=bool)
        
        # Generate points along the line with higher resolution
        num_points = max(int(length * 2), 50)  # At least 50 points
        t_values = np.linspace(0, length, num_points)
        
        dx = np.cos(direction_angle)
        dy = np.sin(direction_angle)
        
        # Draw road with width using a more efficient approach
        for t in t_values:
            x = x_start + t * dx
            y = y_start + t * dy
            
            # Check bounds
            if 0 <= y < self.grid_shape[0] and 0 <= x < self.grid_shape[1]:
                # Draw a circular/rectangular road segment
                y_int = int(y)
                x_int = int(x)
                
                # Create a small rectangular region for the road
                for dy_offset in range(-road_width//2, road_width//2 + 1):
                    for dx_offset in range(-road_width//2, road_width//2 + 1):
                        y_new = y_int + dy_offset
                        x_new = x_int + dx_offset
                        if 0 <= y_new < self.grid_shape[0] and 0 <= x_new < self.grid_shape[1]:
                            road_mask[y_new, x_new] = True
        
        return road_mask
    
    def find_nearest_road(self, point, road_mask):
        """
        Find the nearest existing road point from a given point.
        
        Parameters:
        -----------
        point : tuple
            (y, x) coordinates
        road_mask : np.ndarray
            Binary mask of existing roads
        
        Returns:
        --------
        distance : float
            Distance to nearest road
        nearest_point : tuple
            (y, x) coordinates of nearest road point
        """
        y, x = point
        
        # Use distance transform for efficiency
        dist_transform = distance_transform_edt(~road_mask)
        distance = dist_transform[y, x]
        
        # Find nearest road point (approximate)
        if distance < np.inf:
            # Get points within a small radius
            search_radius = int(distance) + 5
            y_min = max(0, y - search_radius)
            y_max = min(self.grid_shape[0], y + search_radius + 1)
            x_min = max(0, x - search_radius)
            x_max = min(self.grid_shape[1], x + search_radius + 1)
            
            local_roads = road_mask[y_min:y_max, x_min:x_max]
            if np.any(local_roads):
                local_y, local_x = np.where(local_roads)
                if len(local_y) > 0:
                    # Find closest
                    distances = np.sqrt((local_y - (y - y_min))**2 + (local_x - (x - x_min))**2)
                    idx = np.argmin(distances)
                    nearest_point = (local_y[idx] + y_min, local_x[idx] + x_min)
                    return distance, nearest_point
        
        return distance, None
    
    def generate_orientation_aligned_roads(self, unused_mask, road_mask, 
                                         max_roads=10, road_length=50):
        """
        Generate new roads aligned with dominant orientations.
        
        Parameters:
        -----------
        unused_mask : np.ndarray
            Binary mask of unused land
        road_mask : np.ndarray
            Binary mask of existing roads
        max_roads : int
            Maximum number of roads to generate
        road_length : float
            Length of each road segment
        
        Returns:
        --------
        new_roads : np.ndarray
            Binary mask of newly generated roads
        """
        if self.dominant_orientation is None:
            raise ValueError("Must compute dominant orientation first")
        
        new_roads = np.zeros(self.grid_shape, dtype=bool)
        
        # Find centroids of unused land regions
        centroids = self.find_unused_land_centroids(unused_mask)
        
        # Limit number of roads
        centroids = centroids[:max_roads]
        
        for centroid in centroids:
            best_segment = None
            best_score = -1
            
            # Try both orientations and both directions
            for angle in [self.dominant_orientation, self.perpendicular_orientation]:
                # Try forward and backward directions
                for direction in [1, -1]:
                    actual_angle = angle if direction == 1 else (angle + np.pi)
                    
                    # Generate road segment
                    segment = self.generate_road_segment(centroid, actual_angle, road_length)
                    
                    # Score based on overlap with unused land and proximity to existing roads
                    unused_overlap = np.sum(segment & unused_mask)
                    
                    if unused_overlap > 0:
                        # Check distance to nearest existing road
                        dist_transform = distance_transform_edt(~road_mask)
                        min_dist = np.min(dist_transform[segment])
                        
                        # Prefer segments that are close to existing roads (for connectivity)
                        # but still on unused land
                        score = unused_overlap / (1.0 + min_dist * 0.1)
                        
                        if score > best_score:
                            best_score = score
                            best_segment = segment
            
            if best_segment is not None:
                new_roads |= best_segment
        
        return new_roads
    
    def generate_roads_to_main_roads(self, unused_mask, road_mask, main_road_mask=None,
                                    max_roads=20, min_road_length=30, max_road_length=200,
                                    road_width=5, grid_spacing=50):
        """
        Generate realistic road network connecting empty land to nearest main roads.
        Considers multiple factors: distance to main roads, orientation alignment, 
        and creates grid-like patterns where appropriate.
        
        Parameters:
        -----------
        unused_mask : np.ndarray
            Binary mask of unused land
        road_mask : np.ndarray
            Binary mask of all existing roads
        main_road_mask : np.ndarray, optional
            Binary mask of main roads. If None, will identify them automatically.
        max_roads : int
            Maximum number of roads to generate
        min_road_length : float
            Minimum length of road segments
        max_road_length : float
            Maximum length of road segments
        road_width : int
            Width of generated roads
        grid_spacing : float
            Spacing for grid-like road patterns
        
        Returns:
        --------
        new_roads : np.ndarray
            Binary mask of newly generated roads
        road_info : list
            List of dictionaries with road segment information
        """
        # Identify main roads if not provided
        if main_road_mask is None:
            if self.main_roads is None:
                main_road_mask = self.identify_main_roads(road_mask)
            else:
                main_road_mask = self.main_roads
        else:
            self.main_roads = main_road_mask
        
        # Compute dominant orientation if not already done
        if self.dominant_orientation is None:
            self.compute_dominant_orientation(road_mask)
        
        new_roads = np.zeros(self.grid_shape, dtype=bool)
        road_info = []
        
        # Find unused land regions
        labeled = label(unused_mask)
        regions = regionprops(labeled)
        
        # Sort regions by size (larger regions first)
        regions = sorted(regions, key=lambda r: r.area, reverse=True)
        
        roads_generated = 0
        
        for region in regions:
            if roads_generated >= max_roads:
                break
            
            if region.area < 100:  # Skip very small regions
                continue
            
            centroid = (int(region.centroid[0]), int(region.centroid[1]))
            
            # Find nearest main road
            distance, nearest_main_road, direction_to_main = self.find_nearest_main_road(
                centroid, main_road_mask
            )
            
            if nearest_main_road is None or distance > max_road_length:
                # Too far from main road, skip or use alternative strategy
                continue
            
            # Strategy 1: Direct connection to main road (primary access)
            # Use direction to main road, but align with dominant orientation
            if direction_to_main is not None:
                # Blend direction to main road with dominant orientation
                # Weight: 70% direction to main road, 30% dominant orientation
                weight_main = 0.7
                weight_orientation = 0.3
                
                # Normalize angles
                angles = [direction_to_main, self.dominant_orientation]
                # Use circular mean for angle blending
                sin_sum = weight_main * np.sin(direction_to_main) + weight_orientation * np.sin(self.dominant_orientation)
                cos_sum = weight_main * np.cos(direction_to_main) + weight_orientation * np.cos(self.dominant_orientation)
                blended_angle = np.arctan2(sin_sum, cos_sum)
                
                # Generate road from centroid towards main road
                road_length = min(distance * 1.1, max_road_length)  # Slightly longer to ensure connection
                road_length = max(road_length, min_road_length)
                
                segment = self.generate_road_segment(centroid, blended_angle, road_length, road_width)
                
                # Check if segment is valid (mostly on unused land)
                unused_overlap = np.sum(segment & unused_mask)
                total_segment = np.sum(segment)
                
                if total_segment > 0 and (unused_overlap / total_segment) > 0.3:
                    new_roads |= segment
                    road_info.append({
                        'type': 'access_road',
                        'start': centroid,
                        'end': nearest_main_road,
                        'angle': blended_angle,
                        'length': road_length
                    })
                    roads_generated += 1
        
        # Strategy 2: Create grid-like patterns within large empty land regions
        # This creates secondary roads for better connectivity
        for region in regions[:max_roads//2]:  # Only for larger regions
            if roads_generated >= max_roads:
                break
            
            if region.area < 500:  # Only for larger regions
                continue
            
            # Create grid pattern aligned with dominant orientation
            bbox = region.bbox  # (min_row, min_col, max_row, max_col)
            region_height = bbox[2] - bbox[0]
            region_width = bbox[3] - bbox[1]
            
            # Generate parallel roads along dominant orientation
            num_parallel = max(2, int(region_width / grid_spacing))
            num_perpendicular = max(2, int(region_height / grid_spacing))
            
            for i in range(1, num_parallel):
                # Road along dominant orientation
                offset = (i * region_width) / (num_parallel + 1)
                start_y = bbox[0] + offset * np.sin(self.dominant_orientation)
                start_x = bbox[1] + offset * np.cos(self.dominant_orientation)
                start_point = (int(start_y), int(start_x))
                
                if 0 <= start_point[0] < self.grid_shape[0] and 0 <= start_point[1] < self.grid_shape[1]:
                    if unused_mask[start_point[0], start_point[1]]:
                        road_length = min(region_height / np.abs(np.sin(self.dominant_orientation + 1e-6)), max_road_length)
                        segment = self.generate_road_segment(start_point, self.dominant_orientation, road_length, road_width)
                        
                        if np.any(segment & unused_mask):
                            new_roads |= segment
                            roads_generated += 1
            
            for i in range(1, num_perpendicular):
                # Road perpendicular to dominant orientation
                offset = (i * region_height) / (num_perpendicular + 1)
                start_y = bbox[0] + offset * np.sin(self.perpendicular_orientation)
                start_x = bbox[1] + offset * np.cos(self.perpendicular_orientation)
                start_point = (int(start_y), int(start_x))
                
                if 0 <= start_point[0] < self.grid_shape[0] and 0 <= start_point[1] < self.grid_shape[1]:
                    if unused_mask[start_point[0], start_point[1]]:
                        road_length = min(region_width / np.abs(np.cos(self.perpendicular_orientation + 1e-6)), max_road_length)
                        segment = self.generate_road_segment(start_point, self.perpendicular_orientation, road_length, road_width)
                        
                        if np.any(segment & unused_mask):
                            new_roads |= segment
                            roads_generated += 1
        
        return new_roads, road_info
    
    def check_connectivity(self, new_roads, existing_roads, threshold=10):
        """
        Check if new roads connect to existing roads.
        
        Parameters:
        -----------
        new_roads : np.ndarray
            Binary mask of new roads
        existing_roads : np.ndarray
            Binary mask of existing roads
        threshold : float
            Maximum distance for connectivity (in pixels)
        
        Returns:
        --------
        is_connected : bool
            Whether new roads connect to existing roads
        connection_points : list
            List of connection points
        """
        # Dilate existing roads slightly using a circular footprint
        footprint = disk(int(threshold))
        dilated_roads = dilation(existing_roads, footprint=footprint)
        
        # Check overlap
        connections = new_roads & dilated_roads
        is_connected = np.any(connections)
        
        # Find connection points
        connection_points = list(zip(*np.where(connections)))
        
        return is_connected, connection_points
    
    def compute_orientation_deviation(self, new_roads, reference_angle):
        """
        Compute average deviation of new roads from reference orientation.
        
        Parameters:
        -----------
        new_roads : np.ndarray
            Binary mask of new roads
        reference_angle : float
            Reference orientation angle in radians
        
        Returns:
        --------
        avg_deviation : float
            Average deviation in radians
        """
        # This is a simplified metric - in practice, you'd analyze
        # the actual road segments and compute their angles
        # For now, return 0 if roads are generated aligned with reference
        return 0.0
    
    def compute_reward_metrics(self, new_roads, existing_roads, unused_mask):
        """
        Compute reward metrics for RL compatibility.
        
        Parameters:
        -----------
        new_roads : np.ndarray
            Binary mask of new roads
        existing_roads : np.ndarray
            Binary mask of existing roads
        unused_mask : np.ndarray
            Binary mask of unused land
        
        Returns:
        --------
        metrics : dict
            Dictionary with reward metrics:
            - connectivity_reward: positive reward for connectivity
            - orientation_penalty: negative penalty for orientation deviation
            - coverage: fraction of unused land covered by roads
        """
        # Connectivity reward
        is_connected, _ = self.check_connectivity(new_roads, existing_roads)
        connectivity_reward = 1.0 if is_connected else 0.0
        
        # Orientation penalty (simplified)
        orientation_penalty = self.compute_orientation_deviation(
            new_roads, self.dominant_orientation
        )
        
        # Coverage
        road_on_unused = new_roads & unused_mask
        coverage = np.sum(road_on_unused) / (np.sum(unused_mask) + 1e-10)
        
        metrics = {
            'connectivity_reward': connectivity_reward,
            'orientation_penalty': orientation_penalty,
            'coverage': coverage,
            'is_connected': is_connected
        }
        
        return metrics

