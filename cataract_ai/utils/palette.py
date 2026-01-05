import random
import colorsys

def hsv_to_rgb(h, s=0.8, v=0.95):
    """Convert HSV (0–1 range) to RGB (0–255 range)."""
    rgb_normalized = colorsys.hsv_to_rgb(h, s, v)
    return tuple(int(c * 255) for c in rgb_normalized)

def rgb_to_hex(rgb):
    """Convert RGB tuple to hex string."""
    return '#{:02x}{:02x}{:02x}'.format(*rgb)

def generate_palette(num_colors=10):
    """Generate a palette of colors as (hex, rgb) pairs."""
    palette = []
    for i in range(num_colors):
        hue = i / num_colors
        rgb = hsv_to_rgb(hue)
        hex_color = rgb_to_hex(rgb)
        palette.append((hex_color, rgb))
    return palette



def choose_color(idx=0):
    # Generate the palette
    palette = generate_palette(200)
    palette = [p for (i, p) in enumerate(palette) if i%5 == 0]

    # Randomly select a color
    # selected_color = random.choice(palette)
    selected_color = palette[idx]
    
    return selected_color[1]