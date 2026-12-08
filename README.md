# resilient-aiot-synthetic-benchmarks

Synthetic data generator and benchmark suite for evaluating resilient and trustworthy AIoT systems. Contains synthetic data only; no real sensor data.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23776815.svg)](https://doi.org/10.5281/zenodo.23776815)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

> **Licensing note:** This repository mixes two license domains. All
> **code** (generator, pipeline demo, scripts) is licensed under the
> **Apache License 2.0** (see `LICENSE`). All **generated data,
> documentation and any included model checkpoints** are licensed under
> **CC BY 4.0** (see `LICENSE-DATA`). Read `DATA_STATEMENT.md` before
> reusing anything in `data/` or `models/`.

## Cite this

Please cite the archived release, not the repository URL:

> A. Klemetti, "resilient-aiot-synthetic-benchmarks," v1.0.0, Zenodo, 2026.
> doi:10.5281/zenodo.23776815

GitHub's "Cite this repository" button reads `CITATION.cff`.

## Relation to the articles

This repository supports the following article(s):

- The four articles of the dissertation "Resilient and Trustworthy AIoT Systems" (arXiv preprints; identifiers will be added here once posted).

Release `v1.0.0` accompanies these articles. It is a generalised companion
and was not used to produce their reported measurements.

## What this is

This repository is the synthetic-data and runnable-benchmark companion
to the `resilient-aiot-reference-architecture` artifact.
Archived release: [doi:10.5281/zenodo.23774812](https://doi.org/10.5281/zenodo.23774812).
It ships no real sensor data and no private infrastructure details.
Instead it provides:

- a seeded, config-driven **synthetic sensor data generator**
  (`generator/`) that reproduces the *statistical shape* of
  household indoor-climate / occupancy-adjacent sensor streams
  (value ranges, diurnal seasonality, sensor-class mix, event rates)
  without containing or resembling any real readings;
- a small **pre-generated sample** (`data/sample/`) — readings plus a
  separate device registry — so the demo below runs without
  regenerating anything;
- a **runnable pipeline demo** (`notebooks/run_pipeline_demo.ipynb`)
  that illustrates one instance of the load → transform → enrich →
  aggregate → summarize pattern from the reference architecture's
  `sensor-ingest-pipeline-workflow.md`, including its device/metadata
  identity guidance;
- **expected outputs** (`expected_outputs/`) and a headless
  reproduction script (`scripts/reproduce_figures.py`) so a reader can
  verify their environment reproduces the same reference metrics from
  the same seed;
- eight **standalone benchmarks** (`benchmarks/`), one per resilience
  criterion (R1–R5) and trustworthiness criterion (T1–T6) in the
  dissertation's evaluation framework (T1/T3 combined into one
  benchmark), each synthetically reproducing the *shape* of that
  criterion's evaluation result — see [Criteria coverage](#criteria-coverage)
  below and `benchmarks/README.md`.

## Why synthetic data

Household indoor-climate and occupancy-adjacent sensor data is
re-identifiable even after nominal anonymization (occupancy rhythm,
routine timing, and household composition can be inferred from raw
traces). See `DATA_STATEMENT.md` for the full rationale and for what
the generator does and does not reproduce.

## Repository layout

| Path | Contents |
|---|---|
| `generator/` | Seeded synthetic sensor-data generator and its config |
| `data/sample/` | Small pre-generated synthetic sample: readings + device registry (seeded, reproducible) |
| `notebooks/` | Runnable demo notebook(s) |
| `expected_outputs/` | Reference metrics/figures for the demo's fixed seed |
| `benchmarks/` | Eight standalone synthetic benchmarks, one per dissertation evaluation criterion (R1–R5, T1–T6) — see `benchmarks/README.md` |
| `scripts/` | Shared verification helper (`metrics_diff.py`) and the pipeline-demo scripts |
| `models/` *(optional, only if present)* | Checkpoints trained exclusively on synthetic data — see that directory's README before assuming otherwise |

## Criteria coverage

This artifact's companion dissertation evaluates deployments against an
eleven-criterion framework: five resilience criteria (R1–R5) and six
trustworthiness criteria (T1–T6). Every criterion has at least one
benchmark here, but coverage is **shape-level, not scale-level** — each
benchmark reproduces the shape of that criterion's real evaluation
result at small, fast, illustrative scale, not the dissertation's actual
measurement scale or values:

| Criterion | Definition (dissertation framework) | Covered by |
|---|---|---|
| R1 | Fault containment | `benchmarks/gitops-fault-sim/` (blast radius) |
| R2 | Recoverability (bounded RTO) | `benchmarks/gitops-fault-sim/` (RTO by fault type) |
| R3 | State consistency | `benchmarks/gitops-fault-sim/` (reconciliation latency) |
| R4 | Operational continuity | `benchmarks/operational-continuity-fl/` (FL round completion under dropout) |
| R5 | Auditability | `benchmarks/commit-log-audit/` (attribution + tamper-evidence) |
| T1 | Data provenance | `benchmarks/provenance-graph-audit/` |
| T2 | Data sovereignty | `benchmarks/data-sovereignty-audit/` (key isolation + manifest audit) |
| T3 | Model provenance | `benchmarks/provenance-graph-audit/` (same benchmark as T1) |
| T4 | Decision explainability | `benchmarks/occlusion-saliency/` |
| T5 | Privacy preservation | `benchmarks/dp-noise-sweep/` |
| T6 | Agent accountability | `benchmarks/accountability-log/` |

Some real findings don't reduce to a clean controlled benchmark at all —
e.g. Article 3's own R4 evidence is a production incident log (7 real
incidents), not a parametric sweep, and Article 5's confirmation that
ahead-of-time compilers for fixed-function inference accelerators
discard undeclared intermediate tensors is a toolchain-specific compiler
behavior with no generic, hardware-free analog. See `benchmarks/README.md`
and each benchmark's own README for exactly what it stands in for and
what it leaves out.

## Relationship to the reference architecture

This repository intentionally contains **no** deployable manifests,
real IPs/hostnames, vendor names, or personal/institutional
attribution beyond the author metadata in `CITATION.cff`. Architectural
decisions and trade-offs (why a given pipeline stage exists, what
alternatives were considered) are documented in the companion
reference-architecture artifact, not duplicated here.

## Reproducing the results

1. Requirements: a recent Python 3 (the code uses `X | Y` type
   annotations); no special hardware. All benchmarks run on a laptop CPU in
   seconds.
2. Install: `pip install -r requirements.txt` (`jupyter` is only needed
   for the notebook).
3. Run:

   ```
   python scripts/reproduce_figures.py

   # and/or run any/all of the standalone benchmarks:
   for d in benchmarks/*/; do python "${d}run.py"; done
   ```

   Or interactively: `jupyter notebook notebooks/run_pipeline_demo.ipynb`.
4. Expected output: each script prints `PASS` when its computed metrics
   match the checked-in `metrics_reference.json` within tolerance. The
   reference metrics and figures are in `expected_outputs/` (pipeline
   demo) and `benchmarks/*/expected_outputs/` (benchmarks). Running the
   scripts regenerates the figure PNGs in place; the metrics are what is
   compared, and the PNG bytes can differ between matplotlib versions.

Tested with: Python 3.15.1, numpy 2.5.4, pandas 3.1.0, PyYAML 6.0.3,
matplotlib 3.11.2 (macOS, arm64), where `scripts/reproduce_figures.py`
and all eight benchmarks report `PASS`.

## Data

All data is synthetic and produced by the generator in this repository. No
real sensor data is included. The generator seed is `42`
(`generator/config/sensor_profiles.yaml`); each benchmark's seed is in its
`config.yaml` (`seed`, or `seed_base` for the repeated-run benchmarks).
See `DATA_STATEMENT.md`.

## License

Copyright 2026 Aarne Klemetti (see [`NOTICE`](NOTICE)).

- Code: Apache-2.0 (see `LICENSE`)
- Data and documentation: CC BY 4.0 (see `LICENSE-DATA`)

## Author and contact

- Aarne Klemetti, ORCID [0000-0001-7806-6585](https://orcid.org/0000-0001-7806-6585)
- Contact: aarne.klemetti@icloud.com

## Acknowledgements and AI assistance

Parts of this repository (code, tests and documentation) were developed with
the assistance of Claude (Anthropic), including Claude Code, used as a coding
and writing assistant (model versions: TODO). The author reviewed, tested and
edited all AI-assisted output and is solely responsible for the content,
correctness and licensing of this repository. Claude is not an author.

Thanks to TODO for review feedback.

## Changelog

See `CHANGELOG.md`.

## Status

Early-stage public research artifact. Interfaces (schema, config
format, notebook structure) may change without notice between tagged
releases.
