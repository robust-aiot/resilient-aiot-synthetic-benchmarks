# Provenance-graph completeness audit (T1, T3)

Stands in for the data & model genealogy audit in the dissertation's
evaluation (Article 4, criteria **T1: Data provenance** — origin, custody
chain, and transformations traceable from collection to consumption —
and **T3: Model provenance** — a deployed model's origin, training data,
hyperparameters, and update history verifiably traceable). Article 4
finds a real inference-lineage graph with genuine large-scale queryable
lineage but no vertex/edge carrying a hash/checksum/signature (T1), and,
separately, a flat relational round log that achieves high
round-to-checkpoint correlation but with no lineage graph, content hash,
or signature backing it (T3) — i.e. linkage exists but isn't
independently verifiable. This benchmark's linked/unlinked/mismatched
completeness metric reproduces that same shape: for each synthetic
inference event, whether it carries a verifiable hash link back to the
model checkpoint it claims to have used.

This benchmark is fully synthetic — a small generated provenance graph
(devices, a linear checkpoint lineage, inference events), not a copy of
any real system's provenance data. It reproduces the *shape* of the
audit's result (a linked / unlinked / mismatched breakdown over events),
not any real graph's scale or completeness percentage.

## What it does

1. `provenance_graph.py` builds a synthetic checkpoint lineage
   (`n_checkpoints`, each `derived_from` the previous one, each with a
   SHA-256 content hash over synthetic placeholder content) and a set of
   synthetic devices.
2. Generates `n_events` synthetic inference events, each associated with
   a random device and checkpoint. Each event's *claim* about which
   checkpoint (and hash) it used is generated with two configurable
   failure modes:
   - a `1 - link_completeness_rate` fraction of events carry no claim at
     all ("unlinked" — e.g. a code path that doesn't log provenance),
   - of the events that do carry a claim, a `corruption_rate` fraction
     have a hash that's been altered relative to the checkpoint's real
     content hash ("mismatched" — a corrupted or tampered record).
3. `audit()` walks every event and classifies it as **linked** (claimed
   hash matches the real checkpoint content hash), **unlinked** (no
   claim), or **mismatched** (claim present but wrong) — the same
   three-way breakdown the real audit reports.
4. Plots the breakdown and checks results against
   `expected_outputs/metrics_reference.json`.

## Run it

```
python benchmarks/provenance-graph-audit/run.py
```

## Files

- `config.yaml` — graph size and completeness/corruption rates. All
  illustrative defaults.
- `provenance_graph.py` — synthetic graph construction and the audit
  function.
- `run.py` — runs the audit, makes the figure, checks against reference.
- `expected_outputs/metrics_reference.json` — reference metrics for the
  fixed seed in `config.yaml`.
