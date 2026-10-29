# Commit-log audit (R5)

Stands in for the dissertation's Article 2 evaluation of **R5:
Auditability** ("complete, attributable, tamper-evident logs of system
state changes and operations are available"): replaying the commit log
over an audit window and computing the fraction of observed
cluster-state transitions attributable to a specific commit.

This benchmark is fully synthetic — a generated state-transition stream,
not a copy of any real commit log. It reproduces the *shape* of the
audit's result (an attributed/unattributed breakdown, plus a
tamper-evidence check), not any real deployment's 30-day window, cluster
topology, or measured attribution rate.

It reuses `../../scripts/hash_chain.py`, the same tamper-evidence
primitive `../accountability-log/` uses for T6 — deliberately: the
dissertation notes R5 and T6 are both satisfied by tamper-evident,
content-hashed logs, but ask different questions (R5: did a declared
*infrastructure* change reach the live system, attributably? T6: is an
*agent's action* attributed to a responsible party?).

## What it does

1. `commit_log_audit.py` generates a synthetic stream of `n_transitions`
   state-transition events across a few generic clusters
   (`cluster-A/B/C`) over a simulated 30-day window. Each transition is
   either:
   - applied through the declared GitOps path with a resolvable commit
     reference (**attributed**), or
   - applied out-of-band, bypassing the declared path (**unattributed**:
     manual), or
   - applied through the GitOps path but with an unresolvable commit
     reference, e.g. lost to a squashed/rebased history
     (**unattributed**: missing ref).
2. `audit_attribution()` classifies every transition and reports the
   attributed/unattributed counts and rates — the same metric shape
   Article 2 reports for its 30-day commit-log replay.
3. The transitions are then stored in the shared hash chain, and one
   "sophisticated" tamper scenario (edit a transition's cluster field,
   recompute that entry's own hash) is injected and re-verified, to
   confirm the log is tamper-evident, not just attribution-complete.
4. Checks results against `expected_outputs/metrics_reference.json`.

## Run it

```
python benchmarks/commit-log-audit/run.py
```

## Files

- `config.yaml` — transition volume, GitOps-path/missing-ref rates,
  tamper-test index. All illustrative defaults; cluster labels are
  generic.
- `commit_log_audit.py` — synthetic transition-log generation and the
  attribution audit.
- `run.py` — runs the audit, chains and tamper-tests the log, checks
  against reference.
- `expected_outputs/metrics_reference.json` — reference metrics for the
  fixed seed in `config.yaml`.
