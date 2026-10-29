"""GitOps fault/latency simulation benchmark (R1, R2, R3).

Runs the Monte Carlo simulation in gitops_fault_sim.py, prints a summary,
plots RTO distributions by fault type and the blast-radius comparison,
and checks results against expected_outputs/metrics_reference.json.

This is a discrete-event simulation standing in for the dissertation's
real GitOps-infrastructure measurements (Article 2) -- it reproduces the
*shape* of reconciliation-latency, recovery-time, and blast-radius
results, not any real cluster's measured numbers.

Run from the repository root:
    python benchmarks/gitops-fault-sim/run.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from gitops_fault_sim import (  # noqa: E402
    load_config,
    simulate_blast_radius,
    simulate_reconciliation_latency,
    simulate_rto,
    summarize,
)

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from metrics_diff import check_and_report  # noqa: E402

CONFIG_PATH = Path(__file__).parent / "config.yaml"
OUT_DIR = Path(__file__).parent / "expected_outputs"
REFERENCE_PATH = OUT_DIR / "metrics_reference.json"


def make_figures(rto_by_type: dict, blast_radius: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(7, 4))
    fault_types = list(rto_by_type.keys())
    p95s = [np.percentile(rto_by_type[ft], 95) for ft in fault_types]
    means = [np.mean(rto_by_type[ft]) for ft in fault_types]
    x = np.arange(len(fault_types))
    width = 0.35
    ax.bar(x - width / 2, means, width, label="mean")
    ax.bar(x + width / 2, p95s, width, label="p95")
    ax.set_xticks(x)
    ax.set_xticklabels(fault_types, rotation=15)
    ax.set_ylabel("recovery time (s)")
    ax.set_title("Simulated RTO by fault type (synthetic)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "figure_rto_by_fault_type.png", dpi=100)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 4))
    designs = list(blast_radius.keys())
    values = [blast_radius[d] for d in designs]
    ax.bar(designs, values)
    ax.set_ylabel("mean other clusters affected per fault")
    ax.set_title("Simulated blast radius by isolation design (synthetic)")
    fig.tight_layout()
    fig.savefig(out_dir / "figure_blast_radius.png", dpi=100)
    plt.close(fig)


def main() -> int:
    config = load_config(CONFIG_PATH)
    rng = np.random.default_rng(config["seed"])

    reconciliation_latencies = simulate_reconciliation_latency(rng, config)
    rto_by_type = simulate_rto(rng, config)
    blast_radius = simulate_blast_radius(rng, config)

    metrics = summarize(reconciliation_latencies, rto_by_type, blast_radius)

    lat = metrics["reconciliation_latency_seconds"]
    print(f"Reconciliation latency: p50={lat['p50']}s, p95={lat['p95']}s, mean={lat['mean']}s ({lat['n_samples']} samples)")
    for fault_type, r in metrics["rto_seconds_by_fault_type"].items():
        print(f"RTO [{fault_type}]: p50={r['p50']}s, p95={r['p95']}s, mean={r['mean']}s ({r['n_samples']} samples)")
    for design, value in metrics["blast_radius_other_clusters_affected"].items():
        print(f"Blast radius [{design}]: {value} other clusters affected on average per fault")

    make_figures(rto_by_type, blast_radius, OUT_DIR)

    return check_and_report(metrics, REFERENCE_PATH)


if __name__ == "__main__":
    raise SystemExit(main())
