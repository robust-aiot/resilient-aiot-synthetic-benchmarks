"""Operational-continuity FL benchmark (R4).

Runs the toy FL simulation in fl_continuity_sim.py over several seeded
repetitions, both with and without fault injection (client dropout, with
periodic severe fault events), plots the AUC-over-rounds trajectory for
both, and checks results against expected_outputs/metrics_reference.json.

This is a fully synthetic, small-scale stand-in for the dissertation's
FL operational-continuity evaluation (Article 3, criterion R4) -- it
reproduces the *shape* of the comparison (round completion rate and
final accuracy, faulty vs. fault-free), not any real dataset, model, or
measured value.

Run from the repository root:
    python benchmarks/operational-continuity-fl/run.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from fl_continuity_sim import (  # noqa: E402
    load_config,
    make_client_datasets,
    make_held_out_dataset,
    run_fl_training,
)

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from metrics_diff import check_and_report  # noqa: E402

CONFIG_PATH = Path(__file__).parent / "config.yaml"
OUT_DIR = Path(__file__).parent / "expected_outputs"
REFERENCE_PATH = OUT_DIR / "metrics_reference.json"


def make_figure(baseline_trajectories: list[list[float]], faulty_trajectories: list[list[float]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rounds = np.arange(1, len(baseline_trajectories[0]) + 1)
    baseline_mean = np.mean(baseline_trajectories, axis=0)
    faulty_mean = np.mean(faulty_trajectories, axis=0)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(rounds, baseline_mean, marker="o", label="fault-free baseline")
    ax.plot(rounds, faulty_mean, marker="o", label="with client dropout + severe faults")
    ax.set_xlabel("round")
    ax.set_ylabel("held-out AUC (mean over repetitions)")
    ax.set_title("Synthetic FL operational continuity: AUC trajectory")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "figure_auc_trajectory.png", dpi=100)
    plt.close(fig)


def main() -> int:
    config = load_config(CONFIG_PATH)

    baseline_finals, faulty_finals = [], []
    faulty_completion_rates, faulty_rounds_skipped = [], []
    baseline_trajectories, faulty_trajectories = [], []

    for rep in range(config["n_repetitions"]):
        rng = np.random.default_rng(config["seed_base"] + rep)
        client_datasets = make_client_datasets(rng, config)
        held_out = make_held_out_dataset(rng, config)

        baseline = run_fl_training(rng, client_datasets, held_out, config, faults_enabled=False)
        faulty = run_fl_training(rng, client_datasets, held_out, config, faults_enabled=True)

        baseline_finals.append(baseline["final_auc"])
        baseline_trajectories.append(baseline["auc_trajectory"])
        faulty_finals.append(faulty["final_auc"])
        faulty_completion_rates.append(faulty["round_completion_rate"])
        faulty_rounds_skipped.append(faulty["rounds_skipped"])
        faulty_trajectories.append(faulty["auc_trajectory"])

    metrics = {
        "n_rounds": config["training"]["n_rounds"],
        "n_repetitions": config["n_repetitions"],
        "baseline": {
            "final_auc_mean": round(float(np.mean(baseline_finals)), 4),
            "final_auc_std": round(float(np.std(baseline_finals)), 4),
            "round_completion_rate": 1.0,
        },
        "faulty": {
            "final_auc_mean": round(float(np.mean(faulty_finals)), 4),
            "final_auc_std": round(float(np.std(faulty_finals)), 4),
            "round_completion_rate_mean": round(float(np.mean(faulty_completion_rates)), 4),
            "round_completion_rate_std": round(float(np.std(faulty_completion_rates)), 4),
            "rounds_skipped_mean": round(float(np.mean(faulty_rounds_skipped)), 4),
        },
        "auc_gap_baseline_minus_faulty": round(
            float(np.mean(baseline_finals)) - float(np.mean(faulty_finals)), 4
        ),
    }

    print(f"Baseline (fault-free): final AUC = {metrics['baseline']['final_auc_mean']:.4f} +/- {metrics['baseline']['final_auc_std']:.4f}, round completion = 100%")
    print(
        f"Faulty (dropout + severe faults): final AUC = {metrics['faulty']['final_auc_mean']:.4f} +/- "
        f"{metrics['faulty']['final_auc_std']:.4f}, round completion = "
        f"{metrics['faulty']['round_completion_rate_mean']:.2%} "
        f"({metrics['faulty']['rounds_skipped_mean']:.1f} rounds skipped on average)"
    )
    print(f"AUC gap (baseline - faulty): {metrics['auc_gap_baseline_minus_faulty']:.4f}")

    make_figure(baseline_trajectories, faulty_trajectories, OUT_DIR)

    return check_and_report(metrics, REFERENCE_PATH)


if __name__ == "__main__":
    raise SystemExit(main())
