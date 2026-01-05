import cv2
import numpy as np

def draw_fancy_clock_circle(img, cx, cy, radius):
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

        label_radius = radius - 36
        x_label = int(cx + label_radius * np.cos(angle_rad))
        y_label = int(cy + label_radius * np.sin(angle_rad))
        hour_label = str(12 if i == 0 else i)

        # Use a slightly larger, bold font for elegance
        font = cv2.FONT_HERSHEY_TRIPLEX  # More elegant than SIMPLEX
        (w, h), baseline = cv2.getTextSize(hour_label, font, 0.85, 2)

        # Subtle dark backing for readability
        cv2.rectangle(
            img,
            (x_label - w//2 - 4, y_label - h//2 - 2),
            (x_label + w//2 + 4, y_label + h//2 + baseline + 2),
            dark_bg, -1
        )

        # Gold text with soft white outline for luxury look
        cv2.putText(img, hour_label, (x_label - w//2, y_label + h//2),
                    font, 0.85, (240, 240, 255), 2, cv2.LINE_AA)
        cv2.putText(img, hour_label, (x_label - w//2, y_label + h//2),
                    font, 0.85, accent_gold, 1, cv2.LINE_AA)

    # === 5. Central Hub (luxury metal effect) ===
    # Base
    cv2.circle(img, center, 12, (40, 40, 60), -1)
    # Shine highlight
    cv2.circle(img, (cx - 3, cy - 3), 5, (220, 220, 240), -1)
    # Outer ring
    cv2.circle(img, center, 12, (180, 180, 200), 1)
    cv2.circle(img, center, 13, highlight, 1)

    return img

# Example usage
height, width = 600, 600
img = np.full((height, width, 3), (10, 10, 20), dtype=np.uint8)
draw_fancy_clock_circle(img, width//2, height//2, 200)
cv2.imshow("Fancy Clock", img)
cv2.waitKey(0)