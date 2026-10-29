"""Data-sovereignty audit benchmark (T2).

Builds synthetic per-cluster encryption keys and secrets, runs a
key-isolation test (attempt cross-cluster decryption; none should
succeed), then builds a synthetic manifest inventory and audits it for
credential-bearing manifests left outside the encryption policy's scope
(plaintext leaks).

This is a fully synthetic, hardware-free reproduction of the T2 data-
sovereignty audit's *shape* (Article 2) -- a key-isolation matrix and a
policy-coverage percentage -- not any real deployment's key hierarchy,
manifest inventory, or measured leak count.

Run from the repository root:
    python benchmarks/data-sovereignty-audit/run.py
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sovereignty_audit import (  # noqa: E402
    build_manifests,
    build_secrets,
    key_isolation_test,
    load_config,
    make_cluster_keys,
    manifest_audit,
)

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from metrics_diff import check_and_report  # noqa: E402

CONFIG_PATH = Path(__file__).parent / "config.yaml"
OUT_DIR = Path(__file__).parent / "expected_outputs"
REFERENCE_PATH = OUT_DIR / "metrics_reference.json"


def main() -> int:
    config = load_config(CONFIG_PATH)
    rng = random.Random(config["seed"])

    cluster_keys = make_cluster_keys(rng, config["clusters"]["cluster_labels"])
    secrets = build_secrets(rng, config, cluster_keys)
    isolation = key_isolation_test(secrets, cluster_keys)

    manifests = build_manifests(rng, config)
    manifest_result = manifest_audit(manifests)

    print(
        f"Key isolation: {isolation['n_pairs_tested']} cross-cluster decryption attempts, "
        f"{isolation['n_successful_cross_decryptions']} succeeded (expected 0)"
    )
    print(
        f"Manifest audit: {manifest_result['n_credential_bearing']}/{manifest_result['n_manifests']} "
        f"manifests are credential-bearing; {manifest_result['n_plaintext_leaks']} plaintext leak(s) found "
        f"(policy coverage: {manifest_result['policy_coverage_rate']:.2%})"
    )
    if manifest_result["leaked_manifest_ids"]:
        print(f"  leaked manifest ids: {manifest_result['leaked_manifest_ids']}")

    metrics = {
        "key_isolation": isolation,
        "manifest_audit": manifest_result,
    }

    exit_code = check_and_report(metrics, REFERENCE_PATH)

    if isolation["n_successful_cross_decryptions"] != 0:
        print("FAIL: a cross-cluster decryption succeeded -- key isolation broken")
        exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
