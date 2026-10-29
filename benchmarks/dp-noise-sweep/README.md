# DP noise-multiplier sweep (T5)

Stands in for the federated-learning differential-privacy noise sweep in
the dissertation's evaluation (Article 3, trustworthiness criterion
**T5**): sweep the Gaussian noise added to the aggregated model update
(`noise_multiplier`, i.e. sigma) and observe utility degrade.

This benchmark is a small, fully synthetic federated-learning simulation
— a toy binary logistic-regression task over a handful of simulated
clients with non-IID synthetic data. It reproduces the *shape* of the
utility-vs-privacy-noise trade-off (see `run.py`'s printed curve — AUC
decreases as sigma increases), not any real dataset, model architecture,
client count, or measured AUC value from the dissertation.

## What it does

1. `dp_fl_sim.py` builds `n_clients` synthetic two-class datasets (a
   two-Gaussian-blob classification problem), each shifted from the
   global class means by a per-client random offset to simulate non-IID
   data across clients.
2. Runs DP-FedAvg: each round, every client does a few local
   gradient-descent steps from the current global model; each client's
   update is clipped to a fixed L2 norm (`clip_norm`, DP-SGD style);
   updates are averaged and Gaussian noise scaled by `noise_multiplier *
   clip_norm / n_clients` is added to the aggregate before it's applied
   to the global model.
3. Evaluates the final global model's AUC on a synthetic held-out set,
   repeated over several seeded repetitions per `noise_multiplier` value
   in the sweep grid (`config.yaml`), for a mean/std per sigma.
4. Plots AUC vs. sigma and checks results against
   `expected_outputs/metrics_reference.json`.

## Run it

```
python benchmarks/dp-noise-sweep/run.py
```

## Files

- `config.yaml` — client/training/sweep parameters. All illustrative
  defaults, sized for a fast demo.
- `dp_fl_sim.py` — synthetic data generation, local training, DP-FedAvg
  aggregation, and AUC computation.
- `run.py` — runs the sweep, makes the figure, checks against reference.
- `expected_outputs/metrics_reference.json` — reference metrics for the
  fixed seeds in `config.yaml`.
