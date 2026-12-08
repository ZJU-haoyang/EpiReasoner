"""Transparent live-image overlays using the same geometry and strokes as the gallery."""
import cv2
import numpy as np
from core.evidence_explainer import VisualExplainer
from core.evidence_renderer import ComprehensiveRenderer
from core.phenotype_catalog import explain_geometry, geometry_metric


def metric_overlay_rgba(mask, selection, scale_factor=1.0):
    metric = geometry_metric(selection)
    if metric is None or metric[0] == '19_ECT_Fingerprint':
        return None
    mask = np.asarray(mask)
    cutoff = 127 if np.issubdtype(mask.dtype, np.integer) and mask.max(initial=0) > 1 else .5
    binary = (mask > cutoff).astype(np.uint8)
    if not binary.any():
        return None
    data = explain_geometry(VisualExplainer(scale_factor), metric[0], binary)
    if not data:
        return None
    x, y, w, h = cv2.boundingRect(binary)
    x0, y0 = max(0, x-40), max(0, y-40)
    x1, y1 = min(mask.shape[1], x+w-1+40), min(mask.shape[0], y+h-1+40)
    shape = (y1-y0, x1-x0, 3)
    # Recover alpha from black/white renders, retaining antialiasing and heatmap blending.
    white = ComprehensiveRenderer.render(np.full(shape, 255, np.uint8), data, (x0, y0))
    black = ComprehensiveRenderer.render(np.zeros(shape, np.uint8), data, (x0, y0))
    alpha = np.clip(1 - np.mean(white.astype(float)-black.astype(float), axis=2)/255, 0, 1)
    rgb = np.divide(black[:, :, ::-1]/255., alpha[:, :, None],
                    out=np.zeros(shape, float), where=alpha[:, :, None] > 0)
    rgba = np.dstack((np.clip(rgb, 0, 1), alpha))
    return rgba, (x0-.5, x1-.5, y1-.5, y0-.5)


def draw_metric_overlay(mask, ax, selection, scale_factor=1.0):
    rendered = metric_overlay_rgba(mask, selection, scale_factor)
    if rendered is not None:
        rgba, extent = rendered
        ax.imshow(rgba, extent=extent, zorder=15)
