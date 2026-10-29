"""Toy federated learning + DP-SGD (clip-and-noise) simulation.

Stands in for the T5 (federated-learning trustworthiness) DP
noise-multiplier sweep in the dissertation's evaluation: as the Gaussian
noise added to the aggregated model update grows (governed by
`noise_multiplier`), model utility should degrade -- this module produces
that utility-vs-privacy-noise shape on a fully synthetic task, not a
reproduction of any real dataset, model, or measured accuracy curve.

Task: binary logistic regression over a small synthetic feature space.
Each simulated client holds a locally-shifted (non-IID) slice of a
two-Gaussian-blob classification problem. Training is FedAvg with a
DP-SGD-style per-client update clip, then Gaussian noise added to the
aggregated update before it is applied to the global model -- the same
clip-then-noise mechanism shape used in DP-FedAvg, at illustrative scale.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml


def load_config(path: str | Path) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


def _make_blob_dataset(rng: np.random.Generator, n_samples: int, n_features: int, mean_shift: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """n_samples split evenly between two classes, class means at +/- mean_shift/2."""
    n_pos = n_samples // 2
    n_neg = n_samples - n_pos
    pos = rng.normal(loc=mean_shift / 2, scale=1.0, size=(n_pos, n_features))
    neg = rng.normal(loc=-mean_shift / 2, scale=1.0, size=(n_neg, n_features))
    X = np.vstack([pos, neg])
    y = np.concatenate([np.ones(n_pos), np.zeros(n_neg)])
    order = rng.permutation(n_samples)
    return X[order], y[order]


def make_client_datasets(rng: np.random.Generator, config: dict) -> list[tuple[np.ndarray, np.ndarray]]:
    n_features = config["clients"]["n_features"]
    global_mean_shift = np.ones(n_features)  # fixed, arbitrary separation direction
    datasets = []
    for _ in range(config["clients"]["n_clients"]):
        client_perturbation = rng.normal(0.0, config["clients"]["non_iid_shift_scale"], size=n_features)
        client_mean_shift = global_mean_shift + client_perturbation
        X, y = _make_blob_dataset(rng, config["clients"]["samples_per_client"], n_features, client_mean_shift)
        datasets.append((X, y))
    return datasets


def make_held_out_dataset(rng: np.random.Generator, config: dict) -> tuple[np.ndarray, np.ndarray]:
    n_features = config["clients"]["n_features"]
    global_mean_shift = np.ones(n_features)
    return _make_blob_dataset(rng, config["held_out"]["n_samples"], n_features, global_mean_shift)


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def _local_train(weights: np.ndarray, X: np.ndarray, y: np.ndarray, steps: int, lr: float) -> np.ndarray:
    w = weights.copy()
    n = len(y)
    for _ in range(steps):
        preds = _sigmoid(X @ w)
        grad = X.T @ (preds - y) / n
        w = w - lr * grad
    return w


def _clip(vector: np.ndarray, clip_norm: float) -> np.ndarray:
    norm = np.linalg.norm(vector)
    if norm <= clip_norm or norm == 0:
        return vector
    return vector * (clip_norm / norm)


def auc_score(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Rank-based (Mann-Whitney U) AUC. No tie-correction -- scores are continuous."""
    n_pos = int(np.sum(y_true == 1))
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    order = np.argsort(y_score)
    ranks = np.empty(len(y_score), dtype=float)
    ranks[order] = np.arange(1, len(y_score) + 1)
    sum_ranks_pos = ranks[y_true == 1].sum()
    return float((sum_ranks_pos - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def run_dp_fedavg(
    rng: np.random.Generator,
    client_datasets: list[tuple[np.ndarray, np.ndarray]],
    held_out: tuple[np.ndarray, np.ndarray],
    n_rounds: int,
    local_steps: int,
    local_lr: float,
    clip_norm: float,
    noise_multiplier: float,
) -> float:
    """Run DP-FedAvg for n_rounds; return held-out AUC of the final global model."""
    n_features = client_datasets[0][0].shape[1]
    n_clients = len(client_datasets)
    global_weights = np.zeros(n_features)

    for _ in range(n_rounds):
        clipped_deltas = []
        for X, y in client_datasets:
            local_weights = _local_train(global_weights, X, y, local_steps, local_lr)
            delta = local_weights - global_weights
            clipped_deltas.append(_clip(delta, clip_norm))

        aggregate = np.mean(clipped_deltas, axis=0)
        noise_std = noise_multiplier * clip_norm / n_clients
        noise = rng.normal(0.0, noise_std, size=n_features) if noise_std > 0 else 0.0
        global_weights = global_weights + aggregate + noise

    X_test, y_test = held_out
    scores = _sigmoid(X_test @ global_weights)
    return auc_score(y_test, scores)


def sweep(config: dict) -> dict:
    """Run the full noise_multiplier sweep. Returns {sigma_str: {"auc_mean", "auc_std", "n_repetitions"}}."""
    results = {}
    for sigma in config["sweep"]["noise_multiplier_grid"]:
        aucs = []
        for rep in range(config["n_repetitions"]):
            rng = np.random.default_rng(config["seed_base"] + rep)
            client_datasets = make_client_datasets(rng, config)
            held_out = make_held_out_dataset(rng, config)
            auc = run_dp_fedavg(
                rng,
                client_datasets,
                held_out,
                n_rounds=config["training"]["n_rounds"],
                local_steps=config["training"]["local_steps"],
                local_lr=config["training"]["local_learning_rate"],
                clip_norm=config["training"]["clip_norm"],
                noise_multiplier=sigma,
            )
            aucs.append(auc)
        results[f"{sigma:.1f}"] = {
            "auc_mean": round(float(np.mean(aucs)), 4),
            "auc_std": round(float(np.std(aucs)), 4),
            "n_repetitions": len(aucs),
        }
    return results
