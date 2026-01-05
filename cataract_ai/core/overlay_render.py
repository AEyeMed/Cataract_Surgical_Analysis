# core/overlay_renderer.py
import cv2
import numpy as np
from core.visualization import (
    find_circle_center_and_radius, draw_reference_grid,
    draw_measurements, draw_clock_circle
)
import random
from utils.palette import choose_color

class OverlayRenderer:
    def __init__(self):
        self.show_masks = True
        self.show_triangles = True
        self.show_clock = True
        self.show_grid = False
        self.show_measurements = True
        self.show_trajectory = True
        self.mask_opacity = 50
        self.history_results_len = 3
        self.triangle_history = {'main_incision': [], 'lateral_incision': []}
        self.tip_history_len = 10
        self.tip_history = {'tip': []}
        self.no_tip_count = 0  # Counter for consecutive missing tips
        self.max_no_tip_before_clear = 5
    # def results_to_masks(self, results):
    #     for key, value in results.items():
    #         if key.startswith('main_incision'):
    #             masks[key] = value
    #     return masks

    def draw_funky_phase_text(self, overlay, phase, phase_confidence=None):
        h, w = overlay.shape[:2]

        # Text content
        if phase_confidence is not None:
            text = f"{phase.upper()} ({phase_confidence:.2f})"
        else:
            text = phase.upper()

        # Font settings — geeky look: clean, not thick
        font = cv2.FONT_HERSHEY_SIMPLEX  # simpler, techy style
        font_scale = 0.6
        thickness = 1  # thinner stroke for geek/terminal feel

        # Text size
        (text_w, text_h), baseline = cv2.getTextSize(text, font, font_scale, thickness)

        # Position — top-right corner with margin
        margin = 20
        x = w - text_w - margin
        y = text_h + margin

        # Isolate only text area
        text_region = overlay[y - text_h - 20:y + 20, x - 20:w]
        if text_region.size == 0:
            return overlay

        region_copy = text_region.copy()

        # 1️⃣ Subtle dark semi-transparent background
        bg_color = (10, 10, 15)
        alpha_bg = 0.6
        cv2.rectangle(region_copy, (x - x + 5, 5),
                    (w - x + text_w + 10, text_h + 25), bg_color, -1)
        overlay[y - text_h - 20:y + 20, x - 20:w] = cv2.addWeighted(
            text_region, 1, region_copy, alpha_bg, 0
        )

        # 2️⃣ Geek-style colors: soft cyan + green matrix hue
        main_color = (0, 255, 180)  # neon cyan-green
        shadow_color = (0, 150, 100)

        # Slight soft shadow for depth
        cv2.putText(overlay, text, (x + 1, y + 1),
                    font, font_scale, shadow_color, thickness + 1, cv2.LINE_AA)

        # Main text
        cv2.putText(overlay, text, (x, y),
                    font, font_scale, main_color, thickness, cv2.LINE_AA)

        # 3️⃣ Subtle glow within area only
        glow = np.zeros_like(overlay)
        cv2.putText(glow, text, (x, y),
                    font, font_scale, main_color, thickness + 4, cv2.LINE_AA)
        overlay = cv2.addWeighted(overlay, 1, glow, 0.03, 0)

        return overlay


    
    def render(self, frame, masks):
        """Render all overlays on frame"""
        h, w = frame.shape[:2]
        overlay = frame.copy()
        
        if self.show_grid:
            draw_reference_grid(overlay, w, h)

        # Pupil overlay
        if 'pupil' in masks:
            mask = masks['pupil']
            cx, cy, radius = find_circle_center_and_radius(mask)

            if cx is not None and cy is not None and radius is not None:
                if self.show_clock:
                    overlay = draw_clock_circle(overlay, cx, cy, radius)

                if self.show_measurements:
                    draw_measurements(overlay, cx, cy, radius)

            if self.show_masks:
                non_zero_mask = mask != 0
                opacity = self.mask_opacity / 100.0
                overlay[non_zero_mask] = (
                    overlay[non_zero_mask] * (1 - opacity) + 
                    np.array([0, 255, 0]) * opacity
                ).astype(np.uint8)
                
        if 'phase' in masks:
            phase = masks['phase']
            phase_confidence = masks['phase_confidence']
            if phase:
                overlay = self.draw_funky_phase_text(overlay, phase, phase_confidence)
            
                
        if self.show_masks:
            class_dict = {0: 'Lens', 1: 'Phacoemulsification Tip', 
            2: 'Pupil', 3: 'Cornea', 
            4: 'Slit Knife', 5: 'Gauge', 
            6: 'Lens Injector', 7: 'Incision Knife', 
            8: 'Katena Forceps', 9: 'Capsulorhexis Forceps', 
            10: 'Capsulorhexis Cystotome', 11: 'Spatula', 
            12: 'Irrigation-Aspiration'}
            
            for cls_id, cls_name in class_dict.items():
                try:
                    mask = masks[cls_name]
                except:
                    
                    continue
                
                mask_color = np.array(choose_color(cls_id))
                non_zero_mask = mask != 0
                opacity = self.mask_opacity / 100.0
                overlay[non_zero_mask] = (
                    overlay[non_zero_mask] * (1 - opacity) + 
                    mask_color * opacity
                )

                    
        if self.show_triangles and ('main_incision' in masks or 'lateral_incision' in masks):
            colors = {'main_incision': (0, 0, 255), 'lateral_incision': (255, 0, 0)}
            for inc_id in ['main_incision', 'lateral_incision']:
                if inc_id in masks:
                    mask = masks[inc_id]
                    non_zero_mask = mask != 0

                    if np.any(non_zero_mask):
                        opacity = self.mask_opacity / 100.0
                        color = np.array(colors[inc_id])
                        if self.show_masks:
                            overlay[non_zero_mask] = (
                                overlay[non_zero_mask] * (1 - opacity) + color * opacity
                            ).astype(np.uint8)

                        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                        if not contours:
                            continue

                        cnt = max(contours, key=cv2.contourArea)
                        cnt_points = cnt.reshape(-1, 2).astype(np.float32)

                        center_point = np.array(masks['eye_center'], dtype=np.float32)

                        # === STEP 1: Find vertex (closest contour point to eye center) ===
                        dists_to_center = np.linalg.norm(cnt_points - center_point, axis=1)
                        vertex_idx = np.argmin(dists_to_center)
                        vertex = cnt_points[vertex_idx]

                        # === STEP 2: Calculate center of gravity of the mask ===
                        M = cv2.moments(mask)
                        if M['m00'] == 0:
                            continue
                        centroid_x = M['m10'] / M['m00']
                        centroid_y = M['m01'] / M['m00']
                        centroid = np.array([centroid_x, centroid_y], dtype=np.float32)

                        # === STEP 3: Define the direction from vertex to centroid ===
                        direction = centroid - vertex
                        direction_length = np.linalg.norm(direction)
                        if direction_length < 1e-6:
                            continue
                        direction /= direction_length  # normalize

                        # === STEP 4: Find base edge perpendicular to this direction ===
                        # Perpendicular vector to the direction
                        perpendicular = np.array([-direction[1], direction[0]], dtype=np.float32)

                        # Find the midpoint of the base on the line from vertex through centroid
                        # Project all contour points onto the axis direction
                        projections_on_axis = np.dot(cnt_points - vertex, direction)
                        
                        # Find the farthest point along the axis (this helps define base position)
                        max_projection = np.max(projections_on_axis)
                        
                        # Base midpoint is along the axis at the farthest projection
                        base_midpoint = vertex + direction * max_projection

                        # === STEP 5: Calculate base width ===
                        # Find points on the contour and project them onto the perpendicular
                        projections_perp = np.dot(cnt_points - base_midpoint, perpendicular)
                        
                        # Get the maximum extent on both sides
                        max_extent = max(abs(np.max(projections_perp)), abs(np.min(projections_perp)))
                        
                        # Create symmetric base points at equal distances from midpoint
                        base_p1 = base_midpoint + perpendicular * max_extent
                        base_p2 = base_midpoint - perpendicular * max_extent

                        # === STEP 6: Draw the isosceles triangle ===
                        pts = np.array([vertex, base_p1, base_p2], dtype=np.int32)
                        cv2.polylines(overlay, [pts], True, colors[inc_id], 2)

                        # # === Debug visualization ===
                        # cv2.circle(overlay, tuple(center_point.astype(int)), 5, (0, 255, 0), -1)  # center
                        # cv2.circle(overlay, tuple(vertex.astype(int)), 5, (0, 165, 255), -1)     # vertex
                        # cv2.circle(overlay, tuple(midpoint.astype(int)), 5, (255, 255, 0), -1)   # midpoint

                        # # Rays
                        # ray1_end = vertex + dir_to_center * 300
                        # ray2_end = center_point + dir_from_center * 300
                        # cv2.line(overlay, tuple(vertex.astype(int)), tuple(ray1_end.astype(int)), (255, 0, 255), 1)
                        # cv2.line(overlay, tuple(center_point.astype(int)), tuple(ray2_end.astype(int)), (0, 255, 255), 1)

                        # # Base line
                        # cv2.line(overlay, tuple(base_p1.astype(int)), tuple(base_p2.astype(int)), (0, 200, 255), 2)

                                        
                                        
                                # label_pos = smoothed_pts[0] + np.array([5, -5])
                                # label_text = f"Incision {inc_id}"
                                # cv2.putText(
                                #     overlay, label_text,
                                #     tuple(label_pos), cv2.FONT_HERSHEY_SIMPLEX,
                                #     0.5, colors[inc_id], 1, cv2.LINE_AA
                                # )
                            
                            # (tw, th), _ = cv2.getTextSize(
                            #     label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.3, 2
                            # )
                            # cv2.rectangle(
                            #     overlay,
                            #     tuple(label_pos.astype(int)),
                            #     tuple((label_pos + np.array([tw+10, -th-10])).astype(int)),
                            #     colors[inc_id], -1
                            # )
                            # cv2.putText(
                            #     overlay, label_text,
                            #     tuple((label_pos + np.array([5, -5])).astype(int)),
                            #     cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 2, cv2.LINE_AA
                            # )
            
        # Instrument tip
        # Inside your drawing/update method:
        if 'tip' in masks and self.show_trajectory:
            tip = masks['tip']
            if tip is not None:
                # Reset missing tip counter
                self.no_tip_count = 0
                # Add new tip to history (limit length)
                self.tip_history['tip'].append(tuple(tip))
                if len(self.tip_history['tip']) > self.tip_history_len:
                    self.tip_history['tip'].pop(0)
            else:
                # Tip is None → increment missing counter
                self.no_tip_count += 1
                if self.no_tip_count >= self.max_no_tip_before_clear:
                    self.tip_history['tip'].clear()
        else:
            # No 'tip' key → treat as missing
            self.no_tip_count += 1
            if self.no_tip_count >= self.max_no_tip_before_clear:
                self.tip_history['tip'].clear()

        # Draw current tip (if exists)
        if 'tip' in masks and self.show_trajectory:
            tip = masks['tip']
            if tip is not None:
                tip_radius = masks.get('tip_radius', 5)
                cv2.circle(overlay, tip, tip_radius, (0, 255, 255), -1)
                cv2.circle(overlay, tip, tip_radius, (255, 255, 255), 1)

        # Draw trajectory from history
        if self.show_trajectory and len(self.tip_history['tip']) > 1:
            for i in range(1, len(self.tip_history['tip'])):
                cv2.line(
                    overlay,
                    self.tip_history['tip'][i - 1],
                    self.tip_history['tip'][i],
                    (0, 255, 255),
                    2
                )

        return overlay