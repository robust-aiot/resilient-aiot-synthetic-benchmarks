# Operational continuity under FL client dropout (R4)

Stands in for the dissertation's Article 3 evaluation of **R4:
Operational continuity** ("the system maintains its primary function
despite partial failures or degraded connectivity"), operationalized
there as federated-learning round completion rate and post-fault model
accuracy meeting defined thresholds.

This benchmark is a small, fully synthetic federated-learning simulation
— the same toy logistic-regression-over-non-IID-clients task as
`../dp-noise-sweep/` (built independently here, without the DP
mechanism), extended with client dropout and periodic severe fault
events. It reproduces the *shape* of the comparison (round completion
rate and final accuracy, faulty vs. fault-free), not any real dataset,
model, client count, or measured accuracy value.

## What it does

1. `fl_continuity_sim.py` builds the same kind of synthetic non-IID
   client datasets as the DP-sweep benchmark, and runs FedAvg over
   `n_rounds` rounds.
2. Each round, in the **faulty** run, every client is independently
   unavailable with probability `base_dropout_rate` — except on rounds
   that are multiples of `severe_fault_every_n_rounds`, where the dropout
   probability spikes to `severe_fault_dropout_rate` (a simulated more
   severe fault event). If fewer than `min_quorum` clients respond, the
   round is **skipped** — the global model is left unchanged, but
   training resumes automatically the next round.
3. A **baseline** run on the same client data/seed, with no dropout at
   all, is used for comparison.
4. Both runs are repeated over several seeds; the benchmark reports
   round completion rate and final held-out AUC (mean ± std) for each,
   and the AUC gap between them — a small gap despite a meaningfully
   reduced completion rate is the operational-continuity result this
   benchmark is designed to produce.
5. Plots the AUC-over-rounds trajectory for both runs and checks results
   against `expected_outputs/metrics_reference.json`.

## Run it

```
python benchmarks/operational-continuity-fl/run.py
```

## Files

- `config.yaml` — client/training parameters and dropout rates. All
  illustrative defaults, sized for a fast demo.
- `fl_continuity_sim.py` — synthetic data generation, local training,
  fault-injected FedAvg, and AUC computation.
- `run.py` — runs both the baseline and faulty simulations, makes the
  figure, checks against reference.
- `expected_outputs/metrics_reference.json` — reference metrics for the
  fixed seeds in `config.yaml`.
