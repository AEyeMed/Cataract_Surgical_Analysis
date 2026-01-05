# core/visualization.py
import cv2
import numpy as np

def find_circle_center_and_radius(mask):
    """Find the center and radius of a circular object in a binary mask"""
    mask = (mask > 0).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None, None, None

    c = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(c)
    if area < 10:
        return None, None, None

    (cx, cy), radius = cv2.minEnclosingCircle(c)
    return int(round(cx)), int(round(cy)), int(radius)

def draw_reference_grid(img, w, h):
    """Draw a reference grid for spatial analysis"""
    grid_color = (80, 80, 80)
    line_thickness = 1
    
    for i in range(1, 4):
        x = int(w * i / 4)
        cv2.line(img, (x, 0), (x, h), grid_color, line_thickness)
    
    for i in range(1, 4):
        y = int(h * i / 4)
        cv2.line(img, (0, y), (w, y), grid_color, line_thickness)
    
    cv2.line(img, (w//2 - 20, h//2), (w//2 + 20, h//2), (120, 120, 120), 2)
    cv2.line(img, (w//2, h//2 - 20), (w//2, h//2 + 20), (120, 120, 120), 2)

def draw_measurements(img, cx, cy, radius):
    """Draw measurement annotations"""
    cv2.line(img, (cx - radius, cy), (cx + radius, cy), (255, 200, 0), 2)
    
    diameter_text = f"{radius * 2}px"
    (tw, th), _ = cv2.getTextSize(diameter_text, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 2)
    
    text_pos = (cx - tw//2, cy - radius - 15)
    cv2.rectangle(
        img,
        (text_pos[0] - 5, text_pos[1] - th - 5),
        (text_pos[0] + tw + 5, text_pos[1] + 5),
        (0, 0, 0),
        -1
    )
    cv2.putText(
        img, diameter_text, text_pos,
        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 200, 0), 1, cv2.LINE_AA
    )
    
    cv2.arrowedLine(img, (cx, cy), (cx + radius, cy), (255, 200, 0), 2, tipLength=0.1)
    cv2.arrowedLine(img, (cx, cy), (cx - radius, cy), (255, 200, 0), 2, tipLength=0.1)

def draw_clock_circle(img, cx, cy, radius):
    """Draw a luxurious, elegant analog clock face with glowing details."""
    center = (cx, cy)
    base_color = (245, 245, 255)  # Soft white
    accent_gold = (60, 180, 255)  # Warm gold (BGR)
    dark_bg = (20, 20, 35)        # Deep navy
    highlight = (255, 255, 255)

    # === 1. Outer Glow (simulated via blurred ring) ===
    glow_layer = np.zeros_like(img)
    for r in range(1, 6):
        alpha = int(60 - r * 10)
        cv2.circle(glow_layer, center, radius + r * 2, (alpha, alpha, alpha), -1)
    img = cv2.addWeighted(img, 1.0, glow_layer, 0.6, 0)

    # === 2. Main Clock Rim (multi-layered for depth) ===
    cv2.circle(img, center, radius, (80, 80, 100), 2)        # Dark inner rim
    cv2.circle(img, center, radius + 1, (180, 180, 200), 1)  # Mid-tone
    cv2.circle(img, center, radius + 2, base_color, 1)       # Outer highlight

    # === 3. Hour & Minute Ticks ===
    for i in range(60):
        angle_deg = i * 6
        angle_rad = np.deg2rad(angle_deg - 90)

        is_hour = (i % 5 == 0)
        tick_length = 22 if is_hour else 10
        thickness = 3 if is_hour else 1
        color = accent_gold if is_hour else (180, 180, 200)

        x_outer = int(cx + radius * np.cos(angle_rad))
        y_outer = int(cy + radius * np.sin(angle_rad))
        x_inner = int(cx + (radius - tick_length) * np.cos(angle_rad))
        y_inner = int(cy + (radius - tick_length) * np.sin(angle_rad))

        # Draw glowing tick (simulate glow with faint outer line)
        if is_hour:
            cv2.line(img, (x_inner, y_inner), (x_outer, y_outer), (30, 100, 180), thickness + 2, cv2.LINE_AA)
        cv2.line(img, (x_inner, y_inner), (x_outer, y_outer), color, thickness, cv2.LINE_AA)

    # === 4. Elegant Hour Numerals (1–12) ===
    for i in range(12):
        angle_deg = i * 30
        angle_rad = np.deg2rad(angle_deg - 90)

        # Place labels *outside* the main circle
        label_radius = radius + 28  # Adjust this value to control distance
        x_label = int(cx + label_radius * np.cos(angle_rad))
        y_label = int(cy + label_radius * np.sin(angle_rad))
        hour_label = str(12 if i == 0 else i)

        font = cv2.FONT_HERSHEY_TRIPLEX
        font_size_scale = 0.55
        (w, h), baseline = cv2.getTextSize(hour_label, font, font_size_scale, 2)

        # Optional: subtle background for readability (you can remove if not needed)
        # cv2.rectangle(
        #     img,
        #     (x_label - w//2 - 4, y_label - h//2 - 2),
        #     (x_label + w//2 + 4, y_label + h//2 + baseline + 2),
        #     (20, 20, 35), -1
        # )

        # Draw text with white base + gold overlay for luxury look
        if i in [3, 6, 9, 12]:
            cv2.putText(img, hour_label, (x_label - w//2, y_label + h//2),
                        font, font_size_scale, (240, 240, 255), 2, cv2.LINE_AA)
            cv2.putText(img, hour_label, (x_label - w//2, y_label + h//2),
                        font, font_size_scale, accent_gold, 1, cv2.LINE_AA)

    # === 5. Central Hub (luxury metal effect) ===
    # Base
    # cv2.circle(img, center, 12, (40, 40, 60), -1)
    # Shine highlight
    cv2.circle(img, (cx - 3, cy - 3), 5, (220, 220, 240), -1)
    # Outer ring
    cv2.circle(img, center, 12, (180, 180, 200), 1)
    cv2.circle(img, center, 13, highlight, 1)

    return img


def apply_visualization_mode(frame, mode):
    """Apply different visualization modes to frame"""
    if mode == "High Contrast":
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
        l = clahe.apply(l)
        frame = cv2.cvtColor(cv2.merge([l,a,b]), cv2.COLOR_LAB2BGR)
    elif mode == "Heatmap":
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frame = cv2.applyColorMap(gray, cv2.COLORMAP_JET)
    elif mode == "Edge Detection":
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        frame = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    
    return frame