"""Headless reproduction check for the pipeline demo.

Regenerates the demo notebook's plots from data/sample/ and diffs the
resulting summary metrics against expected_outputs/metrics_reference.json.
Prints PASS and exits 0 if all metrics match within tolerance,
otherwise prints FAIL (with the mismatching keys) and exits 1.

Run from the repository root:
    python scripts/reproduce_figures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from metrics_diff import check_and_report  # noqa: E402
from pipeline import (  # noqa: E402
    aggregate,
    compute_summary_metrics,
    enrich,
    load_device_registry,
    load_sample,
    transform,
)

REPO_ROOT = Path(__file__).parent.parent
SAMPLE_PATH = REPO_ROOT / "data" / "sample" / "synthetic_sensor_sample.csv"
REGISTRY_PATH = REPO_ROOT / "data" / "sample" / "device_registry.csv"
REFERENCE_PATH = REPO_ROOT / "expected_outputs" / "metrics_reference.json"
OUT_DIR = REPO_ROOT / "expected_outputs"


def make_figures(df: pd.DataFrame, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(8, 3))
    one_stream = df[df["metric"] == "temperature"]
    one_device = one_stream[one_stream["device_id"] == one_stream["device_id"].iloc[0]]
    ok = one_device[one_device["quality_flag"] == "ok"]
    anomalies = one_device[one_device["quality_flag"] == "anomaly"]
    ax.plot(ok["observed_at"], ok["value"], linewidth=1, label="ok")
    ax.scatter(anomalies["observed_at"], anomalies["value"], color="red", s=15, label="anomaly")
    friendly_name = one_device["friendly_name"].iloc[0] if len(one_device) else "temperature"
    ax.set_title(f"{friendly_name} (synthetic)")
    ax.set_xlabel("observed_at (UTC)")
    ax.set_ylabel("degC")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_dir / "figure_temperature_timeseries.png", dpi=100)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3))
    counts = df[df["quality_flag"] == "anomaly"].groupby("metric").size()
    counts = counts.reindex(sorted(df["metric"].unique()), fill_value=0)
    ax.bar(counts.index, counts.values)
    ax.set_title("Synthetic anomaly count by metric")
    ax.set_ylabel("count")
    fig.tight_layout()
    fig.savefig(out_dir / "figure_anomaly_counts.png", dpi=100)
    plt.close(fig)


def main() -> int:
    df = load_sample(SAMPLE_PATH)
    registry = load_device_registry(REGISTRY_PATH)
    df = transform(df)
    df = enrich(df, registry)
    agg = aggregate(df)
    metrics = compute_summary_metrics(df, agg)

    make_figures(df, OUT_DIR)

    return check_and_report(metrics, REFERENCE_PATH)


if __name__ == "__main__":
    raise SystemExit(main())
