"""Synthetic occlusion-sensitivity saliency benchmark.

Stands in for the T4 (decision explainability) evaluation in the
dissertation (Article 5): grid occlusion-sensitivity saliency -- the
mechanism the article built and verified against real vision-detection
events, after a designed gradient-based method (EigenCAM) was confirmed
impossible to build on the deployed inference accelerators' compiled
artefacts.

This module reproduces the occlusion-sensitivity *mechanism* generically
on a synthetic 2D grid with a known, seeded "object" location -- not a
real vision model, real image, or real detection event. It exists to
validate that the explainability technique itself correctly localizes
the region an illustrative scoring function actually responds to, which
is the property the real evaluation checks for its own detector.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml


def load_config(path: str | Path) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


def make_synthetic_sample(rng: np.random.Generator, config: dict) -> tuple[np.ndarray, tuple[float, float]]:
    """A grid of background noise plus one Gaussian "object" bump at a random location."""
    g = config["grid"]
    size = g["size"]
    sigma = g["object_sigma"]

    grid = rng.normal(0.0, g["background_noise_std"], size=(size, size))

    cy = rng.uniform(sigma, size - sigma)
    cx = rng.uniform(sigma, size - sigma)
    yy, xx = np.mgrid[0:size, 0:size]
    bump = g["object_amplitude"] * np.exp(-(((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * sigma**2)))
    grid = grid + bump

    return grid, (cy, cx)


def score(grid: np.ndarray) -> float:
    """The illustrative 'model' score: total grid mass. The object bump adds mass on
    top of zero-mean background noise, so occluding it removes more score than
    occluding an equally-sized patch of background."""
    return float(grid.sum())


def occlusion_sensitivity_map(grid: np.ndarray, config: dict) -> tuple[np.ndarray, np.ndarray]:
    o = config["occlusion"]
    size = grid.shape[0]
    patch = o["patch_size"]
    stride = o["stride"]
    baseline_score = score(grid)

    positions = list(range(0, size - patch + 1, stride))
    saliency = np.zeros((len(positions), len(positions)))
    centers = np.zeros((len(positions), len(positions), 2))

    for i, y0 in enumerate(positions):
        for j, x0 in enumerate(positions):
            occluded = grid.copy()
            occluded[y0 : y0 + patch, x0 : x0 + patch] = o["baseline_value"]
            saliency[i, j] = baseline_score - score(occluded)
            centers[i, j] = (y0 + patch / 2, x0 + patch / 2)

    return saliency, centers


def evaluate_localization(
    saliency: np.ndarray, centers: np.ndarray, true_center: tuple[float, float], tolerance: float
) -> dict:
    idx = np.unravel_index(np.argmax(saliency), saliency.shape)
    predicted_center = centers[idx]
    error = float(np.hypot(predicted_center[0] - true_center[0], predicted_center[1] - true_center[1]))
    return {
        "predicted_center": [round(float(predicted_center[0]), 3), round(float(predicted_center[1]), 3)],
        "true_center": [round(float(true_center[0]), 3), round(float(true_center[1]), 3)],
        "localization_error": round(error, 3),
        "hit": bool(error <= tolerance),
    }
