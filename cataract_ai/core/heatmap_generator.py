import numpy as np
import cv2

class HeatmapGenerator:
    """
    Generates a heatmap of instrument dwell time.
    """
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.dwell_map = np.zeros((height, width), dtype=np.float32)

    def update(self, instrument_positions):
        """
        Updates the dwell map with new instrument positions.
        """
        for pos in instrument_positions:
            x, y = pos
            if 0 <= x < self.width and 0 <= y < self.height:
                self.dwell_map[y, x] += 1

    def get_heatmap(self):
        """
        Returns the generated heatmap as a color image.
        """
        if np.max(self.dwell_map) == 0:
            return np.zeros((self.height, self.width, 3), dtype=np.uint8)
            
        norm_map = cv2.normalize(self.dwell_map, None, 0, 255, cv2.NORM_MINMAX)
        heatmap = cv2.applyColorMap(np.uint8(norm_map), cv2.COLORMAP_JET)
        return heatmap
