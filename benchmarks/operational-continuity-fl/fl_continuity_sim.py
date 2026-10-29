"""Toy federated-learning operational-continuity simulation.

Stands in for the R4 (operational continuity) evaluation in the
dissertation (Article 3): "the system maintains its primary function
despite partial failures or degraded connectivity," operationalized
there as FL round completion rate and post-fault model accuracy.

Simulates a small set of synthetic clients training a shared logistic
regression model via FedAvg. Each round, clients are independently
unavailable with a configurable dropout probability, with periodic more
severe fault events (a spike in dropout rate). A round only proceeds if
at least `min_quorum` clients respond; otherwise it is skipped and the
global model is left unchanged for that round. A fault-free baseline run
on the same synthetic data/seed is used for comparison.

None of the client count, dropout rates, round counts, or measured
accuracy values here reproduce any real federated-learning deployment.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml


def load_config(path: str | Path) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


def _make_blob_dataset(rng: np.random.Generator, n_samples: int, n_features: int, mean_shift: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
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
    global_mean_shift = np.ones(n_features)
    datasets = []
    for _ in range(config["clients"]["n_clients"]):
        perturbation = rng.normal(0.0, config["clients"]["non_iid_shift_scale"], size=n_features)
        X, y = _make_blob_dataset(rng, config["clients"]["samples_per_client"], n_features, global_mean_shift + perturbation)
        datasets.append((X, y))
    return datasets


def make_held_out_dataset(rng: np.random.Generator, config: dict) -> tuple[np.ndarray, np.ndarray]:
    n_features = config["clients"]["n_features"]
    return _make_blob_dataset(rng, config["held_out"]["n_samples"], n_features, np.ones(n_features))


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


def auc_score(y_true: np.ndarray, y_score: np.ndarray) -> float:
    n_pos = int(np.sum(y_true == 1))
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    order = np.argsort(y_score)
    ranks = np.empty(len(y_score), dtype=float)
    ranks[order] = np.arange(1, len(y_score) + 1)
    sum_ranks_pos = ranks[y_true == 1].sum()
    return float((sum_ranks_pos - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def run_fl_training(
    rng: np.random.Generator,
    client_datasets: list[tuple[np.ndarray, np.ndarray]],
    held_out: tuple[np.ndarray, np.ndarray],
    config: dict,
    faults_enabled: bool,
) -> dict:
    n_features = client_datasets[0][0].shape[1]
    global_weights = np.zeros(n_features)
    t = config["training"]

    rounds_completed = 0
    rounds_skipped = 0
    auc_trajectory = []

    for round_idx in range(t["n_rounds"]):
        if faults_enabled:
            f = config["fault"]
            is_severe = (round_idx + 1) % f["severe_fault_every_n_rounds"] == 0
            dropout_rate = f["severe_fault_dropout_rate"] if is_severe else f["base_dropout_rate"]
            available = [i for i in range(len(client_datasets)) if rng.random() > dropout_rate]
        else:
            available = list(range(len(client_datasets)))

        if len(available) < t["min_quorum"]:
            rounds_skipped += 1
        else:
            deltas = []
            for i in available:
                X, y = client_datasets[i]
                local_weights = _local_train(global_weights, X, y, t["local_steps"], t["local_learning_rate"])
                deltas.append(local_weights - global_weights)
            global_weights = global_weights + np.mean(deltas, axis=0)
            rounds_completed += 1

        X_test, y_test = held_out
        scores = _sigmoid(X_test @ global_weights)
        auc_trajectory.append(auc_score(y_test, scores))

    return {
        "rounds_completed": rounds_completed,
        "rounds_skipped": rounds_skipped,
        "round_completion_rate": round(rounds_completed / t["n_rounds"], 4),
        "final_auc": round(auc_trajectory[-1], 4),
        "auc_trajectory": [round(a, 4) for a in auc_trajectory],
    }
