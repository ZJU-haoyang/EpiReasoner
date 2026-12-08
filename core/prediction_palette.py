"""Color semantics for prediction previews, separate from reference evidence plots."""
import colorsys

CATEGORY_RGB = {'stoma': (23, 157, 122), 'area': (249, 115, 22)}
CATEGORY_ALPHA = {'pavement-cell': 0.4, 'stoma': 0.65, 'area': 0.85}


def prediction_rgb(category, instance_id):
    if category in CATEGORY_RGB:
        return CATEGORY_RGB[category]
    # Preserve instance color variation for touching pavement cells.
    hue = (instance_id * 0.61803398875 + 0.23) % 1
    return tuple(round(channel*255) for channel in colorsys.hsv_to_rgb(hue, 0.65, 0.95))
