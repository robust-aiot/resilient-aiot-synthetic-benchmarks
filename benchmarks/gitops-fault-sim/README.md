# GitOps fault / reconciliation-latency simulation (R1, R2, R3)

Stands in for the GitOps-infrastructure experiments in the dissertation's
evaluation (Article 2, resilience criteria **R1: Fault containment**
— faults don't propagate across cluster boundaries, evaluated here via
blast radius; **R2: Recoverability** — bounded recovery time objective
(RTO); **R3: State consistency** — declared vs. live state agreement,
evaluated here via reconciliation latency, the same operationalization
Article 2 uses). Article 2's other two criteria, **R5** (auditability)
and **T2** (data sovereignty), are covered by separate benchmarks —
see `../commit-log-audit/` and `../data-sovereignty-audit/`.

This is a **discrete-event Monte Carlo simulation**, not a real GitOps
controller or real clusters: no Flux/ArgoCD, no k3s, no real network. It
reproduces the *shape* of three kinds of result the real experiments
measured — reconciliation commit→apply latency, recovery time by fault
type, and blast radius under two isolation designs — using illustrative
distribution parameters, not any real deployment's measured numbers.

## What it does

1. **Reconciliation latency (R3)**: for each of `n_clusters` simulated
   clusters, simulates `n_changes_per_cluster` config changes. Each
   change's latency = wait-for-next-poll (uniform over the poll
   interval) + simulated network latency (lognormal) + simulated apply
   time (uniform). Reports p50/p95/mean — a proxy for how far declared
   and live state can drift before reconciliation catches up.
2. **Recovery time objective, RTO (R2)**: for three generic fault types
   (`node-restart`, `state-corruption`, `network-partition`), samples a
   recovery-time distribution (lognormal, different shape per type) per
   simulated fault event. Reports p50/p95/mean per fault type.
3. **Blast radius (R1)**: compares two illustrative isolation designs —
   `isolated_per_cluster_scoping` (e.g. per-cluster keys/prefixes/
   credentials) vs. `shared_scoping` (one shared credential/bucket across
   clusters) — via the probability a fault on one cluster also affects
   each other cluster. Reports the mean number of other clusters affected
   per fault under each design.

## Run it

```
python benchmarks/gitops-fault-sim/run.py
```

## Files

- `config.yaml` — cluster count/labels, latency and recovery-time
  distribution parameters, blast-radius leak probabilities per design.
  All illustrative defaults; cluster labels are generic (`cluster-A/B/C`).
- `gitops_fault_sim.py` — the simulation functions.
- `run.py` — runs the simulation, makes figures, checks against
  reference.
- `expected_outputs/metrics_reference.json` — reference metrics for the
  fixed seed in `config.yaml`.
