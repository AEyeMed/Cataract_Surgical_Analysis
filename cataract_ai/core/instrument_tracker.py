import cv2
import numpy as np
from collections import deque
import supervision as sv
from ultralytics import YOLO
from sklearn.decomposition import PCA




class InstrumentTracker:
    """Tracks the position, velocity, and jerk of a surgical instrument."""
    def __init__(self, max_history=100):
        self.positions = deque(maxlen=max_history)
        self.speeds = deque(maxlen=max_history)
        self.jerks = deque(maxlen=max_history)
        self.trajectory = deque(maxlen=max_history)
        self.path_length = 0

    def update(self, new_position, timestamp):
        """Updates the tracker with a new position and timestamp."""
        if new_position is None:
            return

        self.positions.append((new_position, timestamp))
        self.trajectory.append(new_position)

        if len(self.positions) > 1:
            # Calculate speed
            prev_pos, prev_time = self.positions[-2]
            curr_pos, curr_time = self.positions[-1]
            
            delta_time = curr_time - prev_time
            if delta_time > 0:
                delta_pos = np.linalg.norm(np.array(curr_pos) - np.array(prev_pos))
                speed = delta_pos / delta_time
                self.speeds.append(speed)
                self.path_length += delta_pos

        if len(self.speeds) > 1:
            # Calculate jerk
            prev_speed = self.speeds[-2]
            curr_speed = self.speeds[-1]
            
            _, prev_time = self.positions[-2]
            _, curr_time = self.positions[-1]
            
            delta_time = curr_time - prev_time
            if delta_time > 0:
                jerk = (curr_speed - prev_speed) / delta_time
                self.jerks.append(jerk)

def find_main_axis_pca(mask, offset=(0, 0)):
    """
    Find main axis using PCA on mask pixels
    Returns: center, direction, tip_point, base_point (all as numpy arrays or None)
    """
    coords = np.column_stack(np.where(mask > 0))
    if len(coords) < 2:
        return None, None, None, None
    
    # Convert to (x, y) format and add offset
    points = np.array([[c[1] + offset[0], c[0] + offset[1]] for c in coords])
    
    # Apply PCA
    pca = PCA(n_components=2)
    pca.fit(points)
    
    center = pca.mean_
    main_axis = pca.components_[0]
    
    # Project points onto main axis
    projections = points @ main_axis
    min_proj_idx = np.argmin(projections)
    max_proj_idx = np.argmax(projections)
    
    tip_point = points[max_proj_idx].astype(int)
    base_point = points[min_proj_idx].astype(int)
    
    return center, main_axis, tip_point, base_point


def nearest_point_to_ref(ref_point, point1, point2):
    """
    Given a reference point and two candidate points,
    return the candidate closer to the reference.
    """
    ref = np.array(ref_point)
    p1 = np.array(point1)
    p2 = np.array(point2)
    dist1 = np.linalg.norm(ref - p1)
    dist2 = np.linalg.norm(ref - p2)
    return p1 if dist1 < dist2 else p2


def create_circular_roi(original_mask, tip_point, radius_factor=0.2):
    """
    Create circular ROI around tip point and intersect with original mask
    """
    h, w = original_mask.shape[:2]
    mask_area = np.sum(original_mask > 0)
    if mask_area == 0:
        return original_mask.copy(), 0

    mask_coords = np.column_stack(np.where(original_mask > 0))
    if len(mask_coords) == 0:
        return original_mask.copy(), 0

    y_min, x_min = mask_coords.min(axis=0)
    y_max, x_max = mask_coords.max(axis=0)
    mask_width = x_max - x_min
    mask_height = y_max - y_min
    radius = int(radius_factor * max(mask_width, mask_height))
    radius = max(radius, 5)

    circle_mask = np.zeros_like(original_mask)
    # Ensure tip_point is integer and within bounds
    tip_x, tip_y = int(tip_point[0]), int(tip_point[1])
    tip_x = np.clip(tip_x, 0, w - 1)
    tip_y = np.clip(tip_y, 0, h - 1)
    cv2.circle(circle_mask, (tip_x, tip_y), radius, 255, -1)

    refined_mask = cv2.bitwise_and(original_mask, circle_mask)
    return refined_mask, radius


def find_instrument_tip(mask, center_point):
    """
    Find surgical instrument tip using two-stage PCA.
    """
    result = find_main_axis_pca(mask)
    if any(x is None for x in result):
        return None
    _, _, tip_V0, base_V0 = result

    # Choose tip as the endpoint farther from center_point
    tip_V0 = nearest_point_to_ref(center_point, tip_V0, base_V0)

    refined_mask, refined_radius = create_circular_roi(mask, tip_V0, radius_factor=0.2)
    result2 = find_main_axis_pca(refined_mask)
    if any(x is None for x in result2):
        return tuple(tip_V0)  # fallback

    _, _, tip_V1, base_V1 = result2
    final_tip = nearest_point_to_ref(tip_V0, tip_V1, base_V1)
    return tuple(final_tip),refined_radius