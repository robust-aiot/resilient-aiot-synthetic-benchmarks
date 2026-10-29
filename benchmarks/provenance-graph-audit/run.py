"""Provenance-graph completeness audit benchmark (T1, T3).

Builds the synthetic provenance graph in provenance_graph.py, audits it
(linked / unlinked / mismatched inference events), plots the breakdown,
and checks results against expected_outputs/metrics_reference.json.

This is a fully synthetic stand-in for the dissertation's provenance-
graph completeness audit (Article 4) -- it reproduces the *shape* of the
metric (a linked/unlinked/mismatched breakdown over events), not any
real system's graph scale or completeness numbers.

Run from the repository root:
    python benchmarks/provenance-graph-audit/run.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from provenance_graph import audit, build_checkpoints, build_events, load_config  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from metrics_diff import check_and_report  # noqa: E402

CONFIG_PATH = Path(__file__).parent / "config.yaml"
OUT_DIR = Path(__file__).parent / "expected_outputs"
REFERENCE_PATH = OUT_DIR / "metrics_reference.json"


def make_figure(metrics: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    labels = ["linked", "unlinked", "mismatched"]
    values = [metrics[label] for label in labels]

    fig, ax = plt.subplots(figsize=(5, 4))
    ax.bar(labels, values)
    ax.set_ylabel("event count")
    ax.set_title("Synthetic provenance-graph audit: event linkage breakdown")
    fig.tight_layout()
    fig.savefig(out_dir / "figure_linkage_breakdown.png", dpi=100)
    plt.close(fig)


def main() -> int:
    config = load_config(CONFIG_PATH)
    rng = np.random.default_rng(config["seed"])

    checkpoints = build_checkpoints(rng, config["graph"]["n_checkpoints"])
    events = build_events(
        rng,
        config["graph"]["n_events"],
        config["graph"]["n_devices"],
        checkpoints,
        config["link_completeness_rate"],
        config["corruption_rate"],
    )

    metrics = audit(events, checkpoints)

    print(
        f"Audited {metrics['total_events']} synthetic inference events against "
        f"{len(checkpoints)} synthetic checkpoints:"
    )
    print(f"  linked:     {metrics['linked']} ({metrics['linked_rate']:.2%})")
    print(f"  unlinked:   {metrics['unlinked']} ({metrics['unlinked_rate']:.2%})")
    print(f"  mismatched: {metrics['mismatched']} ({metrics['mismatched_rate']:.2%})")

    make_figure(metrics, OUT_DIR)

    return check_and_report(metrics, REFERENCE_PATH)


if __name__ == "__main__":
    raise SystemExit(main())
