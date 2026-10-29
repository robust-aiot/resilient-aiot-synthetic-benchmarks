"""Synthetic per-cluster encryption key isolation and manifest-leak audit.

Stands in for the T2 (data sovereignty) evaluation in the dissertation
(Article 2): verifying that per-cluster encryption key hierarchies
prevent any cluster from decrypting secrets encrypted for another
cluster, and auditing every credential-bearing manifest for plaintext
exposure outside the encryption policy's scope.

The encryption here is a minimal, illustrative SHA-256-keystream cipher
(stdlib hashlib only) -- NOT a vetted cryptographic scheme. It exists
only to demonstrate the isolation *property* (decrypting with the wrong
cluster's key fails) generically. A real deployment should use an
audited tool (e.g. age/SOPS, as referenced in the reference
architecture's gitops-and-secrets-workflow.md), not this toy cipher.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from pathlib import Path

import yaml


def load_config(path: str | Path) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


def _keystream(key: bytes, length: int) -> bytes:
    out = b""
    counter = 0
    while len(out) < length:
        out += hashlib.sha256(key + counter.to_bytes(4, "big")).digest()
        counter += 1
    return out[:length]


def encrypt(plaintext: bytes, key: bytes) -> bytes:
    ks = _keystream(key, len(plaintext))
    return bytes(p ^ k for p, k in zip(plaintext, ks))


decrypt = encrypt  # a byte-for-byte XOR-with-keystream cipher is its own inverse


def make_cluster_keys(rng: random.Random, cluster_labels: list[str]) -> dict[str, bytes]:
    return {c: bytes(rng.randrange(256) for _ in range(32)) for c in cluster_labels}


@dataclass
class Secret:
    secret_id: str
    owning_cluster: str
    ciphertext: bytes
    # Kept only so the audit itself can check whether a cross-cluster
    # decryption attempt "succeeded" -- this is the test oracle, not data
    # that flows anywhere in the simulated system.
    plaintext_reference: bytes


def build_secrets(rng: random.Random, config: dict, cluster_keys: dict[str, bytes]) -> list[Secret]:
    clusters = list(cluster_keys.keys())
    secrets = []
    for i in range(config["secrets"]["n_secrets"]):
        owner = rng.choice(clusters)
        plaintext = f"synthetic-secret-value-{i}".encode("utf-8")
        ciphertext = encrypt(plaintext, cluster_keys[owner])
        secrets.append(Secret(f"secret-{i:04d}", owner, ciphertext, plaintext))
    return secrets


def key_isolation_test(secrets: list[Secret], cluster_keys: dict[str, bytes]) -> dict:
    """For every secret, attempt decrypting with every OTHER cluster's key -- none should recover the real plaintext."""
    n_pairs_tested = 0
    n_successful_cross_decryptions = 0
    for secret in secrets:
        for cluster, key in cluster_keys.items():
            if cluster == secret.owning_cluster:
                continue
            n_pairs_tested += 1
            attempt = decrypt(secret.ciphertext, key)
            if attempt == secret.plaintext_reference:
                n_successful_cross_decryptions += 1
    return {
        "n_pairs_tested": n_pairs_tested,
        "n_successful_cross_decryptions": n_successful_cross_decryptions,
    }


@dataclass
class Manifest:
    manifest_id: str
    cluster_id: str
    credential_bearing: bool
    encrypted: bool


def build_manifests(rng: random.Random, config: dict) -> list[Manifest]:
    clusters = config["clusters"]["cluster_labels"]
    m = config["manifests"]
    manifests = []
    for i in range(m["n_manifests"]):
        cluster_id = rng.choice(clusters)
        credential_bearing = rng.random() < m["credential_bearing_rate"]
        encrypted = credential_bearing and rng.random() >= m["policy_scope_gap_rate"]
        manifests.append(Manifest(f"manifest-{i:04d}", cluster_id, credential_bearing, encrypted))
    return manifests


def manifest_audit(manifests: list[Manifest]) -> dict:
    credential_bearing = [m for m in manifests if m.credential_bearing]
    leaks = [m for m in credential_bearing if not m.encrypted]
    return {
        "n_manifests": len(manifests),
        "n_credential_bearing": len(credential_bearing),
        "n_plaintext_leaks": len(leaks),
        "policy_coverage_rate": round(1 - len(leaks) / len(credential_bearing), 4) if credential_bearing else 1.0,
        "leaked_manifest_ids": [m.manifest_id for m in leaks],
    }
