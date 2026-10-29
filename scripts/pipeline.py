"""Illustrative sensor-ingest-pipeline pattern: load -> transform -> enrich -> aggregate -> summarize.

This is a minimal, readable stand-in for the ingest-pipeline pattern
described in the reference architecture's `sensor-ingest-pipeline-workflow.md`
-- enough to demonstrate the shape of the stages (not a production
implementation: no batching, backpressure handling, or persistence layer).
Shared by notebooks/run_pipeline_demo.ipynb and scripts/reproduce_figures.py
so both exercise the same logic.

Readings (device_id, observed_at, metric, value, unit, quality_flag) and
the device registry (device_id -> site_id, friendly_name) are kept as
separate inputs and only joined at the enrich stage -- following that
doc's device/sensor identity guidance to keep human-facing metadata out
of the event data itself.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_sample(path: str | Path) -> pd.DataFrame:
    """Load stage: read the schema-matched synthetic readings CSV as-is."""
    return pd.read_csv(path)


def load_device_registry(path: str | Path) -> pd.DataFrame:
    """Load stage: read the device registry (id -> site/friendly-name lookup)."""
    return pd.read_csv(path)


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """Transform stage: normalize dtypes and ordering.

    Anomaly-flagged samples are kept (not dropped) -- a resilient
    ingest pipeline needs to see them to decide how to handle them,
    not silently discard them upstream.
    """
    df = df.copy()
    df["observed_at"] = pd.to_datetime(df["observed_at"], utc=True)
    return df.sort_values(["metric", "device_id", "observed_at"]).reset_index(drop=True)


def enrich(df: pd.DataFrame, registry: pd.DataFrame) -> pd.DataFrame:
    """Enrich stage: join human-facing device metadata onto readings by device_id.

    This is the one place site/friendly-name metadata meets the event
    stream -- it is never carried in the readings file itself.
    """
    return df.merge(registry[["device_id", "site_id", "friendly_name"]], on="device_id", how="left")


def aggregate(df: pd.DataFrame, freq: str = "1h") -> pd.DataFrame:
    """Aggregate stage: hourly mean per metric, over quality_flag == 'ok' readings only."""
    ok = df[df["quality_flag"] == "ok"]
    agg = (
        ok.set_index("observed_at")
        .groupby("metric")["value"]
        .resample(freq)
        .mean()
        .rename("mean_value")
        .reset_index()
    )
    return agg


def compute_summary_metrics(df: pd.DataFrame, agg: pd.DataFrame) -> dict:
    """Summarize stage: per-metric and overall reference metrics."""
    total_rows = int(len(df))
    total_anomalies = int((df["quality_flag"] == "anomaly").sum())

    per_metric = {}
    for metric, g in df.groupby("metric"):
        per_metric[metric] = {
            "count": int(len(g)),
            "mean": round(float(g["value"].mean()), 4),
            "std": round(float(g["value"].std()), 4),
            "min": round(float(g["value"].min()), 4),
            "max": round(float(g["value"].max()), 4),
            "anomaly_count": int((g["quality_flag"] == "anomaly").sum()),
        }

    return {
        "total_rows": total_rows,
        "total_anomalies": total_anomalies,
        "anomaly_rate_observed": round(total_anomalies / total_rows, 6) if total_rows else 0.0,
        "per_metric": per_metric,
    }
