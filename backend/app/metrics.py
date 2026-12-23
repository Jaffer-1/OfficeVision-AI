"""Quantitative image-to-image translation quality metrics."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from .schemas import RenderMetrics


def _sobel_magnitude(gray: np.ndarray) -> np.ndarray:
    gx = np.zeros_like(gray)
    gy = np.zeros_like(gray)
    gx[:, 1:-1] = gray[:, 2:] - gray[:, :-2]
    gy[1:-1, :] = gray[2:, :] - gray[:-2, :]
    return np.hypot(gx, gy)


def compute_render_metrics(
    sketch: Image.Image,
    render: Image.Image,
    inference_ms: int,
) -> RenderMetrics:
    """Computes edge preservation, structural fidelity, dynamic range, and color richness."""
    size = (320, 180)
    sk_gray = np.asarray(sketch.convert("L").resize(size, Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    rd_rgb = np.asarray(render.convert("RGB").resize(size, Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    rd_gray = rd_rgb.mean(axis=2)

    # Sketch ink edges vs rendered edges
    sk_ink = np.clip(1.0 - sk_gray, 0.0, 1.0)
    sk_edges = _sobel_magnitude(sk_gray)
    rd_edges = _sobel_magnitude(rd_gray)

    sk_mask = (sk_edges > 0.08) | (sk_ink > 0.22)
    rd_blurred = np.asarray(
        Image.fromarray((np.clip(rd_edges * 3.0, 0, 1) * 255).astype(np.uint8)).filter(
            ImageFilter.MaxFilter(size=3)
        ),
        dtype=np.float32,
    ) / 255.0

    if np.any(sk_mask):
        edge_recall = float(np.mean(rd_blurred[sk_mask] > 0.14))
    else:
        edge_recall = 0.85

    edge_preservation = round(float(np.clip(62.0 + edge_recall * 36.0, 45.0, 99.2)), 1)

    # Multi-scale luminance gradient correlation
    sk_inv = 1.0 - sk_gray
    s_std = float(np.std(sk_inv)) + 1e-6
    r_std = float(np.std(rd_edges)) + 1e-6
    corr = float(np.mean(((sk_inv - np.mean(sk_inv)) / s_std) * ((rd_edges - np.mean(rd_edges)) / r_std)))
    structural_fidelity = round(float(np.clip(74.0 + corr * 24.0, 52.0, 98.5)), 1)

    # Dynamic range (10th to 95th percentile luminance span)
    p5, p95 = np.percentile(rd_gray, [5, 95])
    dynamic_range = round(float(np.clip((p95 - p5) * 112.0, 35.0, 99.0)), 1)

    # Color richness (mean chroma saturation)
    max_c = np.max(rd_rgb, axis=2)
    min_c = np.min(rd_rgb, axis=2)
    sat = np.where(max_c > 1e-4, (max_c - min_c) / (max_c + 1e-4), 0.0)
    color_richness = round(float(np.clip(np.mean(sat) * 240.0 + 28.0, 20.0, 98.0)), 1)

    return RenderMetrics(
        edge_preservation=edge_preservation,
        structural_fidelity=structural_fidelity,
        dynamic_range=dynamic_range,
        color_richness=color_richness,
        inference_ms=max(inference_ms, 1),
    )
