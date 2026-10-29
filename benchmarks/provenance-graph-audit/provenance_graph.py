"""Synthetic provenance-graph completeness audit.

Stands in for the data & model genealogy audit in the dissertation's
evaluation (Article 4, criteria T1/T3): for each inference event, whether
it carries a verifiable hash link back to the model checkpoint it claims
to have used. Builds a synthetic provenance graph (devices, a checkpoint
lineage, inference events) with configurable completeness/corruption
rates, then audits it the way the real audit does -- walk every event,
check whether its claimed checkpoint hash matches an actual checkpoint's
content hash.

None of the graph's scale, structure, or completeness numbers reproduce
any real system's provenance data.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

_NAMESPACE = uuid.UUID("f1e2d3c4-b5a6-4978-8081-828384858687")


def load_config(path: str | Path) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


def _content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


@dataclass
class Checkpoint:
    checkpoint_id: str
    content_hash: str
    derived_from: str | None


@dataclass
class InferenceEvent:
    event_id: str
    device_id: str
    checkpoint_id_claimed: str | None
    checkpoint_hash_claimed: str | None


def build_checkpoints(rng: np.random.Generator, n_checkpoints: int) -> list[Checkpoint]:
    """A simple linear lineage: each checkpoint is derived_from the previous one."""
    checkpoints = []
    prev_id: str | None = None
    for i in range(n_checkpoints):
        checkpoint_id = f"ckpt-{uuid.uuid5(_NAMESPACE, f'checkpoint/{i}').hex[:10]}"
        content = f"synthetic-weights-summary-{i}-{int(rng.integers(0, 1_000_000))}"
        checkpoints.append(Checkpoint(checkpoint_id, _content_hash(content), prev_id))
        prev_id = checkpoint_id
    return checkpoints


def build_events(
    rng: np.random.Generator,
    n_events: int,
    n_devices: int,
    checkpoints: list[Checkpoint],
    link_completeness_rate: float,
    corruption_rate: float,
) -> list[InferenceEvent]:
    device_ids = [f"dev-{uuid.uuid5(_NAMESPACE, f'device/{i}').hex[:12]}" for i in range(n_devices)]
    events = []
    for i in range(n_events):
        device_id = device_ids[int(rng.integers(0, n_devices))]
        checkpoint = checkpoints[int(rng.integers(0, len(checkpoints)))]

        if rng.random() < link_completeness_rate:
            claimed_id: str | None = checkpoint.checkpoint_id
            claimed_hash: str | None = checkpoint.content_hash
            if rng.random() < corruption_rate:
                claimed_hash = _content_hash(claimed_hash + "-corrupted")
        else:
            claimed_id = None
            claimed_hash = None

        events.append(InferenceEvent(f"evt-{i:06d}", device_id, claimed_id, claimed_hash))
    return events


def audit(events: list[InferenceEvent], checkpoints: list[Checkpoint]) -> dict:
    checkpoint_by_id = {c.checkpoint_id: c for c in checkpoints}
    linked = unlinked = mismatched = 0

    for event in events:
        if event.checkpoint_id_claimed is None or event.checkpoint_hash_claimed is None:
            unlinked += 1
            continue
        target = checkpoint_by_id.get(event.checkpoint_id_claimed)
        if target is not None and target.content_hash == event.checkpoint_hash_claimed:
            linked += 1
        else:
            mismatched += 1

    total = len(events)
    return {
        "total_events": total,
        "linked": linked,
        "unlinked": unlinked,
        "mismatched": mismatched,
        "linked_rate": round(linked / total, 4) if total else 0.0,
        "unlinked_rate": round(unlinked / total, 4) if total else 0.0,
        "mismatched_rate": round(mismatched / total, 4) if total else 0.0,
    }
