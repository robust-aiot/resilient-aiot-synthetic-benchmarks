"""Synthetic commit-log completeness/attribution audit.

Stands in for the R5 (auditability) commit-log audit in the
dissertation's evaluation (Article 2): replay the commit log over an
audit window and compute the fraction of observed cluster-state
transitions attributable to a specific commit.

Generates a synthetic stream of state-transition events, each either
(a) applied through the declared GitOps path with a resolvable commit
reference -- "attributed" -- or (b) applied out-of-band (bypassing the
declared path) or missing a resolvable commit reference -- both
"unattributed". The audit function classifies each transition and
reports the attribution rate, matching the real audit's metric shape.

None of the counts, rates, or cluster labels here reproduce any real
deployment's audit result.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

_NAMESPACE = uuid.UUID("2b3c4d5e-6f70-4819-9a0b-1c2d3e4f5061")


def load_config(path: str | Path) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


@dataclass
class Transition:
    transition_id: str
    cluster_id: str
    timestamp: str
    source: str  # "gitops-reconciler" or "manual-out-of-band"
    commit_ref: str | None


def build_transition_log(rng: random.Random, config: dict) -> list[Transition]:
    clusters = config["clusters"]["cluster_labels"]
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    window = timedelta(days=30)
    n = config["n_transitions"]

    transitions = []
    for i in range(n):
        cluster_id = rng.choice(clusters)
        timestamp = t0 + timedelta(seconds=rng.uniform(0, window.total_seconds()))

        if rng.random() < config["gitops_path_rate"]:
            source = "gitops-reconciler"
            if rng.random() < config["missing_commit_ref_rate"]:
                commit_ref = None
            else:
                commit_ref = f"commit-{uuid.uuid5(_NAMESPACE, f'transition/{i}').hex[:10]}"
        else:
            source = "manual-out-of-band"
            commit_ref = None

        transitions.append(Transition(f"txn-{i:06d}", cluster_id, timestamp.isoformat(), source, commit_ref))

    return sorted(transitions, key=lambda t: t.timestamp)


def audit_attribution(transitions: list[Transition]) -> dict:
    total = len(transitions)
    attributed = sum(1 for t in transitions if t.source == "gitops-reconciler" and t.commit_ref is not None)
    unattributed_manual = sum(1 for t in transitions if t.source == "manual-out-of-band")
    unattributed_missing_ref = sum(
        1 for t in transitions if t.source == "gitops-reconciler" and t.commit_ref is None
    )
    unattributed = unattributed_manual + unattributed_missing_ref

    return {
        "total_transitions": total,
        "attributed": attributed,
        "attributed_rate": round(attributed / total, 4) if total else 0.0,
        "unattributed": unattributed,
        "unattributed_rate": round(unattributed / total, 4) if total else 0.0,
        "unattributed_breakdown": {
            "manual_out_of_band": unattributed_manual,
            "missing_commit_ref": unattributed_missing_ref,
        },
    }
