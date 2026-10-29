"""Accountability hash-chain benchmark (T6).

Builds a seeded synthetic event log, verifies it clean, then runs two
controlled tamper-injection scenarios against a copy of the chain:

  - "naive" tamper: edit one entry's payload, leave its stored hash
    stale -> detected immediately at that entry (self-hash mismatch).
  - "sophisticated" tamper: edit one entry's payload AND recompute that
    entry's own hash so it looks locally consistent -> the entry itself
    verifies clean, but the *next* entry's prev_hash reference (committed
    before the edit) no longer matches -> detected one entry later.

This is a fully generic, hardware-free reproduction of the T6
accountability-log pattern described in the dissertation (Article 5).
Event types, actor/resource ids, and counts here are synthetic
placeholders -- not a copy of any real log's contents or scale.

Run from the repository root:
    python benchmarks/accountability-log/run.py
"""

from __future__ import annotations

import copy
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from hash_chain import LogEntry, append_entry, verify_chain  # noqa: E402
from metrics_diff import check_and_report  # noqa: E402

SEED = 7
N_EVENTS = 200
TAMPER_AT_SEQ = 137  # arbitrary fixed index, well inside the chain, for a reproducible test

EVENT_TYPES = ["request.received", "policy.decision", "action.taken", "result.returned"]

OUT_DIR = Path(__file__).parent / "expected_outputs"
REFERENCE_PATH = OUT_DIR / "metrics_reference.json"


def build_synthetic_log(n_events: int, seed: int) -> list[LogEntry]:
    rng = random.Random(seed)
    chain: list[LogEntry] = []
    t0 = datetime(2026, 1, 5, tzinfo=timezone.utc)
    cursor = t0
    for _ in range(n_events):
        event_type = rng.choice(EVENT_TYPES)
        payload = {
            "actor_id": f"agent-{rng.randint(1, 5):02d}",
            "target_id": f"resource-{rng.randint(1, 20):03d}",
            "outcome": rng.choice(["allow", "deny", "ok", "error"]),
        }
        cursor = cursor + timedelta(seconds=rng.randint(1, 30))
        append_entry(chain, cursor.isoformat(), event_type, payload)
    return chain


def _flipped_outcome(current: str) -> str:
    """A value guaranteed to differ from `current` -- the tamper must actually change something."""
    return "allow" if current != "allow" else "deny"


def naive_tamper(chain: list[LogEntry], seq: int) -> list[LogEntry]:
    tampered = copy.deepcopy(chain)
    entry = tampered[seq]
    entry.payload["outcome"] = _flipped_outcome(entry.payload["outcome"])
    return tampered


def sophisticated_tamper(chain: list[LogEntry], seq: int) -> list[LogEntry]:
    tampered = copy.deepcopy(chain)
    entry = tampered[seq]
    entry.payload["outcome"] = _flipped_outcome(entry.payload["outcome"])
    entry.hash = entry.compute_hash()  # attacker "fixes" the local hash to hide the edit
    return tampered


def _summarize(problems: list[dict]) -> dict:
    seqs = sorted({p["seq"] for p in problems})
    return {
        "problem_count": len(problems),
        "flagged_seq_count": len(seqs),
        "first_flagged_seq": seqs[0] if seqs else None,
    }


def main() -> int:
    chain = build_synthetic_log(N_EVENTS, SEED)

    clean = _summarize(verify_chain(chain))
    naive = _summarize(verify_chain(naive_tamper(chain, TAMPER_AT_SEQ)))
    sophisticated = _summarize(verify_chain(sophisticated_tamper(chain, TAMPER_AT_SEQ)))

    metrics = {
        "n_events": N_EVENTS,
        "tamper_injected_at_seq": TAMPER_AT_SEQ,
        "clean_chain": clean,
        "naive_tamper": naive,
        "sophisticated_tamper": sophisticated,
    }

    print(f"Clean chain ({N_EVENTS} events): {clean['problem_count']} problems found (expected 0)")
    print(
        f"Naive tamper at seq {TAMPER_AT_SEQ} (payload edited, hash left stale): "
        f"first flagged at seq {naive['first_flagged_seq']}"
    )
    print(
        f"Sophisticated tamper at seq {TAMPER_AT_SEQ} (payload edited, local hash recomputed): "
        f"first flagged at seq {sophisticated['first_flagged_seq']}"
    )

    exit_code = check_and_report(metrics, REFERENCE_PATH)

    checks = [
        ("clean chain verifies with zero problems", clean["problem_count"] == 0),
        ("naive tamper detected exactly at the edited entry", naive["first_flagged_seq"] == TAMPER_AT_SEQ),
        (
            "sophisticated tamper detected exactly one entry later (chain-linkage break)",
            sophisticated["first_flagged_seq"] == TAMPER_AT_SEQ + 1,
        ),
    ]
    for label, ok in checks:
        if not ok:
            print(f"FAIL: {label}")
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
