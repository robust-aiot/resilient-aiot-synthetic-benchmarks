# Accountability hash-chain log (T6)

Stands in for the dissertation's Article 5 evaluation of **T6: Agent
accountability** ("actions of autonomous or AI agents are attributed to
identifiable responsible parties with a tamper-evident record"): an
append-only, hash-chained event log with an independent verifier and a
controlled tamper-injection test — matching the SHA-256-chained,
independently-verified record the article describes.

This benchmark is fully generic and hardware-free — no vision model, no
real agent framework, no real log contents. It illustrates the mechanism
and the shape of the result, not any real system's measured values. See
also `../commit-log-audit/` (R5), which reuses the same underlying
tamper-evidence primitive for a different question — auditability of
*infrastructure* state changes rather than *agent action* attribution
(a distinction the dissertation itself draws explicitly).

## What it does

1. Builds a seeded synthetic event log of 200 generic events (event
   types like `request.received`, `policy.decision`; synthetic
   `actor_id`/`target_id`/`outcome` fields) using the shared
   `../../scripts/hash_chain.py` append-only chain, where each entry's
   hash covers its own fields plus the previous entry's hash.
2. Verifies the clean chain (expect zero problems).
3. Runs two tamper scenarios against a copy of the chain, both editing
   the same entry (`seq=137`):
   - **naive**: edit a field, leave the entry's stored hash stale — the
     verifier catches it immediately, at that entry's own hash check.
   - **sophisticated**: edit a field *and* recompute that entry's own
     hash so it looks locally consistent — the verifier still catches
     it, one entry later, because the next entry's `prev_hash` was
     already committed to the old value. This is the specific property a
     hash *chain* adds over a flat "hash each record" scheme: hiding one
     edit requires re-hashing every entry from that point to the end of
     the chain, not just the one you touched.
4. Writes/diffs results against `expected_outputs/metrics_reference.json`
   (see `../../scripts/metrics_diff.py`) and prints PASS/FAIL.

## Run it

```
python benchmarks/accountability-log/run.py
```

## Files

- `run.py` — builds the synthetic log (using `../../scripts/hash_chain.py`
  for the chain/verify logic), runs both tamper scenarios, checks results
  against the reference.
- `expected_outputs/metrics_reference.json` — reference metrics for the
  fixed seed (`SEED = 7` in `run.py`).
