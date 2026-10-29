"""Append-only, hash-chained event log and an independent verifier.

A single generic tamper-evidence primitive, shared by two benchmarks that
ask different questions of the same mechanism (this mirrors a point the
dissertation itself makes: R5-auditability and T6-agent-accountability
are both satisfied by tamper-evident, content-hashed logs, but R5 asks
whether a declared *infrastructure* state change reached the live system,
while T6 asks whether an *agent's action* is attributable):

  - benchmarks/accountability-log/ (T6): agent/tool-call action log.
  - benchmarks/commit-log-audit/ (R5): infrastructure state-transition
    (commit) log, plus completeness/attribution accounting.

Neither benchmark reproduces any real log's contents.

Chain construction: entry i's `hash` is SHA-256 over a canonical
serialization of (seq, timestamp, event_type, payload, prev_hash), where
prev_hash is entry i-1's stored hash (or a fixed genesis value for entry
0). Verification walks the chain, and for each entry checks two things
independently:

  1. Self-consistency: does the entry's own (seq, timestamp, event_type,
     payload, prev_hash) still hash to its stored `hash`? Catches a naive
     edit -- a field changed after the fact, without recomputing anything.
  2. Chain linkage: does the entry's `prev_hash` match the *actual*
     previous entry's stored hash? Catches a more sophisticated edit,
     where an attacker also recomputes the tampered entry's own hash to
     look locally consistent -- doing so still changes that hash, which
     the *next* entry's prev_hash was already committed to, so the break
     surfaces one entry later. Hiding a single edit fully would require
     re-hashing every entry from the edit point to the end of the chain.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

GENESIS_HASH = "0" * 64


@dataclass
class LogEntry:
    seq: int
    timestamp: str
    event_type: str
    payload: dict[str, Any]
    prev_hash: str
    hash: str = field(default="")

    def _canonical(self) -> str:
        body = {
            "seq": self.seq,
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "payload": self.payload,
            "prev_hash": self.prev_hash,
        }
        return json.dumps(body, sort_keys=True, separators=(",", ":"))

    def compute_hash(self) -> str:
        return hashlib.sha256(self._canonical().encode("utf-8")).hexdigest()


def append_entry(
    chain: list[LogEntry], timestamp: str, event_type: str, payload: dict[str, Any]
) -> LogEntry:
    prev_hash = chain[-1].hash if chain else GENESIS_HASH
    entry = LogEntry(
        seq=len(chain), timestamp=timestamp, event_type=event_type, payload=payload, prev_hash=prev_hash
    )
    entry.hash = entry.compute_hash()
    chain.append(entry)
    return entry


def verify_chain(chain: list[LogEntry]) -> list[dict[str, Any]]:
    """Return problems found; an empty list means the chain verifies clean.

    Each problem is {"seq": i, "reason": "..."}. A single tampered entry
    can produce a problem at its own seq (self-hash mismatch), at the next
    seq (broken chain linkage), or both -- see module docstring.
    """
    problems: list[dict[str, Any]] = []
    expected_prev = GENESIS_HASH
    for entry in chain:
        if entry.prev_hash != expected_prev:
            problems.append(
                {"seq": entry.seq, "reason": "prev_hash does not match the previous entry's stored hash"}
            )
        recomputed = entry.compute_hash()
        if recomputed != entry.hash:
            problems.append(
                {"seq": entry.seq, "reason": "stored hash does not match recomputed hash (entry edited after hashing)"}
            )
        expected_prev = entry.hash
    return problems
