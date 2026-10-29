"""Discrete-event Monte Carlo simulation of GitOps reconciliation latency,
fault-recovery time (RTO), and cross-cluster blast radius.

Stands in for the GitOps-infrastructure experiments in the dissertation's
evaluation (Article 2, criteria R1/R2/R3): reconciliation commit->apply
latency, recovery time objective (RTO) across fault scenarios, and
whether a fault on one cluster leaks into others. This module simulates
plausible latency/recovery-time *distributions* and a configurable
cross-cluster leak probability -- it does not run a real GitOps
controller (e.g. Flux/ArgoCD) or real clusters, and none of the numbers
here reproduce any real measurement.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml


def load_config(path: str | Path) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


def simulate_reconciliation_latency(rng: np.random.Generator, config: dict) -> list[float]:
    """One sample per simulated config change: poll-wait + network + apply time, in seconds."""
    r = config["reconciliation"]
    n_clusters = config["clusters"]["n_clusters"]
    latencies = []
    for _ in range(n_clusters):
        poll_wait = rng.uniform(0, r["poll_interval_seconds"], size=r["n_changes_per_cluster"])
        network = rng.lognormal(r["network_latency_lognormal_mu"], r["network_latency_lognormal_sigma"], size=r["n_changes_per_cluster"])
        apply_time = rng.uniform(r["apply_time_uniform_low_seconds"], r["apply_time_uniform_high_seconds"], size=r["n_changes_per_cluster"])
        latencies.extend((poll_wait + network + apply_time).tolist())
    return latencies


def simulate_rto(rng: np.random.Generator, config: dict) -> dict[str, list[float]]:
    """Per fault type, one recovery-time sample per simulated fault event per cluster, in seconds."""
    n_clusters = config["clusters"]["n_clusters"]
    rto_by_type: dict[str, list[float]] = {}
    for fault_type, params in config["faults"]["fault_types"].items():
        n_samples = params["count_per_cluster"] * n_clusters
        rto_by_type[fault_type] = rng.lognormal(
            params["recovery_time_lognormal_mu"], params["recovery_time_lognormal_sigma"], size=n_samples
        ).tolist()
    return rto_by_type


def simulate_blast_radius(rng: np.random.Generator, config: dict) -> dict[str, float]:
    """Per design, mean number of OTHER clusters also affected by a single-cluster fault."""
    n_clusters = config["clusters"]["n_clusters"]
    total_faults = sum(p["count_per_cluster"] for p in config["faults"]["fault_types"].values()) * n_clusters

    results = {}
    for design, leak_prob in config["blast_radius"]["designs"].items():
        affected = rng.binomial(n_clusters - 1, leak_prob, size=total_faults)
        results[design] = float(np.mean(affected))
    return results


def summarize(
    reconciliation_latencies: list[float],
    rto_by_type: dict[str, list[float]],
    blast_radius: dict[str, float],
) -> dict:
    lat = np.array(reconciliation_latencies)
    metrics = {
        "reconciliation_latency_seconds": {
            "n_samples": int(len(lat)),
            "p50": round(float(np.percentile(lat, 50)), 3),
            "p95": round(float(np.percentile(lat, 95)), 3),
            "mean": round(float(np.mean(lat)), 3),
        },
        "rto_seconds_by_fault_type": {},
        "blast_radius_other_clusters_affected": {k: round(v, 4) for k, v in blast_radius.items()},
    }
    for fault_type, samples in rto_by_type.items():
        arr = np.array(samples)
        metrics["rto_seconds_by_fault_type"][fault_type] = {
            "n_samples": int(len(arr)),
            "p50": round(float(np.percentile(arr, 50)), 3),
            "p95": round(float(np.percentile(arr, 95)), 3),
            "mean": round(float(np.mean(arr)), 3),
        }
    return metrics
