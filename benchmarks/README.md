# Benchmarks

Eight self-contained, seeded, headless benchmarks — one per resilience
criterion (R1–R5) and trustworthiness criterion (T1–T6) in the
dissertation's evaluation framework, except T3 which is combined with T1
(both evaluated together in Article 4, see `provenance-graph-audit/`).
Each benchmark is a synthetic stand-in for one group of experiments —
illustrating the *shape* of a real measurement (a utility-vs-noise curve,
an RTO distribution, a tamper-detection result, a completeness
breakdown), not reproducing any real system's measured values, scale,
hardware, or topology. See each benchmark's own README for exactly what
it stands in for and what it deliberately leaves out.

| Benchmark | Criteria | Stands in for |
|---|---|---|
| [`gitops-fault-sim/`](gitops-fault-sim/) | R1, R2, R3 | Fault containment, recoverability (RTO), state-consistency (reconciliation latency) (Article 2) |
| [`operational-continuity-fl/`](operational-continuity-fl/) | R4 | FL round-completion rate and accuracy under client dropout (Article 3) |
| [`commit-log-audit/`](commit-log-audit/) | R5 | Commit-log completeness/attribution audit + tamper-evidence (Article 2) |
| [`provenance-graph-audit/`](provenance-graph-audit/) | T1, T3 | Data/model provenance-graph linkage completeness audit (Article 4) |
| [`data-sovereignty-audit/`](data-sovereignty-audit/) | T2 | Per-cluster encryption key isolation + manifest plaintext-leak audit (Article 2) |
| [`occlusion-saliency/`](occlusion-saliency/) | T4 | Occlusion-sensitivity saliency, validated against a known ground-truth location (Article 5) |
| [`dp-noise-sweep/`](dp-noise-sweep/) | T5 | Federated-learning DP noise-multiplier sweep (Article 3) |
| [`accountability-log/`](accountability-log/) | T6 | Hash-chained accountability log + tamper-injection test (Article 5) |

## Run all of them

```
for d in benchmarks/*/; do python "${d}run.py"; done
```

Each `run.py` is independent: it prints its metrics, writes/updates its
own figures under `<benchmark>/expected_outputs/`, and diffs against its
own `expected_outputs/metrics_reference.json` (see
`../scripts/metrics_diff.py`), printing PASS/FAIL.

## What's not covered here

Coverage is **shape-level, not scale-level**: every benchmark uses small,
fast, illustrative parameters (a handful of synthetic clients, a few
hundred synthetic events) rather than the dissertation's actual
measurement scale, and several real findings don't reduce to a clean
controlled benchmark at all — e.g. Article 3's own R4 evidence is a
production incident log (7 real incidents), not a parametric sweep, and
Article 5's TensorRT intermediate-tensor-exposure finding is a
toolchain-specific compiler behavior with no generic, hardware-free
analog. See each benchmark's own README for what it specifically leaves
out. See the top-level `../README.md` for the full picture, including the
original single-demo pipeline in `../generator/` and `../notebooks/`.
