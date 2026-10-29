"""DP noise-multiplier sweep benchmark (T5).

Runs the toy DP-FedAvg simulation in dp_fl_sim.py across a grid of
noise_multiplier (sigma) values, plots held-out AUC vs. sigma, and checks
the resulting metrics against expected_outputs/metrics_reference.json.

This is a fully synthetic, small-scale stand-in for the dissertation's
federated-learning DP noise sweep (Article 3, criterion T5) -- it
reproduces the *shape* of the utility-vs-privacy-noise trade-off, not any
real dataset, model, or measured AUC values.

Run from the repository root:
    python benchmarks/dp-noise-sweep/run.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from dp_fl_sim import load_config, sweep  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from metrics_diff import check_and_report  # noqa: E402

CONFIG_PATH = Path(__file__).parent / "config.yaml"
OUT_DIR = Path(__file__).parent / "expected_outputs"
REFERENCE_PATH = OUT_DIR / "metrics_reference.json"


def make_figure(results: dict, out_dir: Path) -> None:
    sigmas = sorted(results.keys(), key=float)
    means = [results[s]["auc_mean"] for s in sigmas]
    stds = [results[s]["auc_std"] for s in sigmas]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.errorbar([float(s) for s in sigmas], means, yerr=stds, marker="o", capsize=3)
    ax.set_xlabel("noise_multiplier (sigma)")
    ax.set_ylabel("held-out AUC (mean +/- std)")
    ax.set_title("Synthetic DP-FedAvg: utility vs. noise multiplier")
    ax.set_ylim(0.4, 1.0)
    fig.tight_layout()
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / "figure_utility_vs_sigma.png", dpi=100)
    plt.close(fig)


def main() -> int:
    config = load_config(CONFIG_PATH)
    results = sweep(config)

    print("noise_multiplier -> held-out AUC (mean +/- std, over {} repetitions)".format(config["n_repetitions"]))
    for sigma in sorted(results.keys(), key=float):
        r = results[sigma]
        print(f"  sigma={sigma}: {r['auc_mean']:.4f} +/- {r['auc_std']:.4f}")

    make_figure(results, OUT_DIR)

    metrics = {"sweep": results}
    return check_and_report(metrics, REFERENCE_PATH)


if __name__ == "__main__":
    raise SystemExit(main())
