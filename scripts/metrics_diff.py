"""Shared reference-metrics diff/report helper.

Used by scripts/reproduce_figures.py and each benchmarks/*/run.py so every
demo in this repo checks reproducibility the same way: compute metrics from
a seeded run, compare against a checked-in reference JSON file (tolerance
for floats), and print PASS/FAIL. If no reference file exists yet, the
current run is written as the reference and treated as a pass -- this is
how expected_outputs/*.json files in this repo were first generated.
"""

from __future__ import annotations

import json
from pathlib import Path

DEFAULT_TOLERANCE = 1e-3


def diff_metrics(actual: dict, expected: dict, tolerance: float = DEFAULT_TOLERANCE, path: str = "") -> list[str]:
    mismatches = []
    for key, exp_val in expected.items():
        cur_path = f"{path}.{key}" if path else key
        if key not in actual:
            mismatches.append(f"missing key: {cur_path}")
            continue
        act_val = actual[key]
        if isinstance(exp_val, dict):
            mismatches.extend(diff_metrics(act_val, exp_val, tolerance, cur_path))
        elif isinstance(exp_val, (int, float)):
            if abs(act_val - exp_val) > tolerance:
                mismatches.append(f"{cur_path}: expected {exp_val}, got {act_val}")
        else:
            if act_val != exp_val:
                mismatches.append(f"{cur_path}: expected {exp_val!r}, got {act_val!r}")
    return mismatches


def check_and_report(actual: dict, reference_path: Path, tolerance: float = DEFAULT_TOLERANCE) -> int:
    """Write `actual` as the reference if none exists yet; otherwise diff and print PASS/FAIL.

    Returns a process exit code (0 = pass, 1 = fail).
    """
    if not reference_path.exists():
        reference_path.parent.mkdir(parents=True, exist_ok=True)
        print(f"No reference metrics found at {reference_path}; writing current run as the reference.")
        reference_path.write_text(json.dumps(actual, indent=2, sort_keys=True) + "\n")
        print("PASS (reference metrics initialized)")
        return 0

    expected = json.loads(reference_path.read_text())
    mismatches = diff_metrics(actual, expected, tolerance)

    if mismatches:
        print(f"FAIL: computed metrics differ from {reference_path}")
        for m in mismatches:
            print(f"  - {m}")
        return 1

    print(f"PASS: computed metrics match {reference_path}")
    return 0
