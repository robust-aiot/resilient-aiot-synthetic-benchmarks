"""Commit-log audit benchmark (R5).

Builds a synthetic 30-day commit-log / state-transition stream, audits
it for completeness/attribution (matching the dissertation's Article 2
methodology: fraction of transitions attributable to a specific commit),
then stores the log in the shared hash-chain (../../scripts/hash_chain.py)
and runs one tamper-injection scenario to confirm the log's third
property -- tamper-evidence.

This is a fully synthetic, hardware-free reproduction of the R5
auditability audit's *shape* -- attribution counts/rates and tamper-
detection behavior -- not any real deployment's commit-log contents or
measured attribution rate.

Run from the repository root:
    python benchmarks/commit-log-audit/run.py
"""

from __future__ import annotations

import copy
import dataclasses
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from commit_log_audit import audit_attribution, build_transition_log, load_config  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from hash_chain import append_entry, verify_chain  # noqa: E402
from metrics_diff import check_and_report  # noqa: E402

CONFIG_PATH = Path(__file__).parent / "config.yaml"
OUT_DIR = Path(__file__).parent / "expected_outputs"
REFERENCE_PATH = OUT_DIR / "metrics_reference.json"


def chain_the_log(transitions) -> list:
    chain = []
    for t in transitions:
        payload = dataclasses.asdict(t)
        append_entry(chain, t.timestamp, "state.transition", payload)
    return chain


def sophisticated_tamper(chain, index):
    tampered = copy.deepcopy(chain)
    entry = tampered[index]
    entry.payload["cluster_id"] = entry.payload["cluster_id"] + "-tampered"
    entry.hash = entry.compute_hash()
    return tampered


def main() -> int:
    config = load_config(CONFIG_PATH)
    rng = random.Random(config["seed"])

    transitions = build_transition_log(rng, config)
    attribution = audit_attribution(transitions)

    chain = chain_the_log(transitions)
    clean_problems = verify_chain(chain)

    tamper_index = config["tamper_test"]["tamper_at_index"]
    tampered_chain = sophisticated_tamper(chain, tamper_index)
    tampered_problems = verify_chain(tampered_chain)
    flagged_seqs = sorted({p["seq"] for p in tampered_problems})

    print(
        f"Audited {attribution['total_transitions']} synthetic transitions over a simulated 30-day window:"
    )
    print(f"  attributed:   {attribution['attributed']} ({attribution['attributed_rate']:.2%})")
    print(f"  unattributed: {attribution['unattributed']} ({attribution['unattributed_rate']:.2%})")
    print(f"    - manual out-of-band: {attribution['unattributed_breakdown']['manual_out_of_band']}")
    print(f"    - missing commit ref: {attribution['unattributed_breakdown']['missing_commit_ref']}")
    print(f"Tamper-evidence: clean chain has {len(clean_problems)} problems (expected 0)")
    print(
        f"  sophisticated tamper at index {tamper_index}: first flagged at seq "
        f"{flagged_seqs[0] if flagged_seqs else None} (expected {tamper_index + 1})"
    )

    metrics = {
        "attribution": attribution,
        "tamper_evidence": {
            "clean_chain_problem_count": len(clean_problems),
            "tamper_injected_at_index": tamper_index,
            "first_flagged_seq": flagged_seqs[0] if flagged_seqs else None,
        },
    }

    exit_code = check_and_report(metrics, REFERENCE_PATH)

    if not flagged_seqs or flagged_seqs[0] != tamper_index + 1:
        print("FAIL: sophisticated tamper not detected at the expected chain-linkage boundary")
        exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
