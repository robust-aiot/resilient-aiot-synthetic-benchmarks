"""Occlusion-sensitivity saliency benchmark (T4).

Generates seeded synthetic 2D samples (background noise plus one
Gaussian "object" bump at a known location), computes an occlusion-
sensitivity saliency map for each, and checks whether the saliency
map's peak correctly localizes the true object location. Plots one
example sample side-by-side with its saliency map, and checks aggregate
results against expected_outputs/metrics_reference.json.

This is a fully synthetic, hardware-free reproduction of the T4
decision-explainability mechanism's *validity check* (Article 5) --
whether occlusion sensitivity correctly attributes importance to the
actual causal region -- not any real vision model, image, or detection.

Run from the repository root:
    python benchmarks/occlusion-saliency/run.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from occlusion_saliency import (  # noqa: E402
    evaluate_localization,
    load_config,
    make_synthetic_sample,
    occlusion_sensitivity_map,
)

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from metrics_diff import check_and_report  # noqa: E402

CONFIG_PATH = Path(__file__).parent / "config.yaml"
OUT_DIR = Path(__file__).parent / "expected_outputs"
REFERENCE_PATH = OUT_DIR / "metrics_reference.json"


def make_figure(grid: np.ndarray, saliency: np.ndarray, result: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))

    axes[0].imshow(grid, cmap="viridis")
    axes[0].scatter([result["true_center"][1]], [result["true_center"][0]], marker="x", color="red", s=80, label="true center")
    axes[0].set_title("Synthetic grid sample")
    axes[0].legend(loc="upper right")

    axes[1].imshow(saliency, cmap="magma")
    axes[1].set_title("Occlusion-sensitivity saliency map")

    fig.tight_layout()
    fig.savefig(out_dir / "figure_example_saliency.png", dpi=100)
    plt.close(fig)


def main() -> int:
    config = load_config(CONFIG_PATH)
    rng = np.random.default_rng(config["seed"])
    tolerance = config["evaluation"]["hit_tolerance_cells"]

    results = []
    example_grid = example_saliency = None
    for i in range(config["grid"]["n_samples"]):
        grid, true_center = make_synthetic_sample(rng, config)
        saliency, centers = occlusion_sensitivity_map(grid, config)
        result = evaluate_localization(saliency, centers, true_center, tolerance)
        results.append(result)
        if i == 0:
            example_grid, example_saliency = grid, saliency
            example_result = result

    n = len(results)
    hits = sum(1 for r in results if r["hit"])
    errors = [r["localization_error"] for r in results]

    metrics = {
        "n_samples": n,
        "hit_rate": round(hits / n, 4) if n else 0.0,
        "localization_error_mean": round(float(np.mean(errors)), 4),
        "localization_error_max": round(float(np.max(errors)), 4),
        "hit_tolerance_cells": tolerance,
    }

    print(f"Occlusion-sensitivity localization over {n} synthetic samples:")
    print(f"  hit rate: {metrics['hit_rate']:.2%} (within {tolerance} grid cells of the true object center)")
    print(f"  mean localization error: {metrics['localization_error_mean']} cells")
    print(f"  max localization error:  {metrics['localization_error_max']} cells")

    make_figure(example_grid, example_saliency, example_result, OUT_DIR)

    return check_and_report(metrics, REFERENCE_PATH)


if __name__ == "__main__":
    raise SystemExit(main())
