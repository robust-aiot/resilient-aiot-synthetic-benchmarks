# Data Statement

## Why no real sensor data is included

This repository does not include, and will never include, real
household sensor data. Indoor-climate and occupancy-adjacent sensor
streams (temperature, humidity, presence/motion proxies, CO2-proxy
readings, and similar) are **re-identifiable even after nominal
anonymization**: routine timing, occupancy rhythm, and the
combination of sensor-class mix over time can single out a specific
household or individual, independent of whether names, addresses, or
device identifiers are attached. Stripping direct identifiers is not
sufficient to make this class of data safe to publish.

For that reason, every dataset, sample, and derived artifact
(figures, reference metrics, model checkpoints) in this repository is
generated **synthetically** — no real deployment ever contributed a
single value to any file here.

## What the synthetic generator reproduces — and what it does not

`generator/` reproduces the **statistical shape** of the kind of
sensor streams a resilient AIoT deployment would ingest:

- plausible **value ranges** per sensor class (e.g. an indoor
  temperature range, a relative-humidity range),
- **diurnal / weekly seasonality** shaped as a sinusoid plus noise,
  standing in for real daily and weekly routine effects,
- a configurable **sensor-class mix** (how many streams of each type
  a site reports),
- a configurable **event/anomaly rate** (occasional injected
  synthetic anomalies), standing in for the kind of transient faults
  or edge events a resilience-focused pipeline needs to handle.

It does **not** reproduce, resample, bootstrap, or otherwise derive
from any real trace. There is no real household, building, or
individual behind any value in `data/sample/` or produced by
`generator/`. Seeds are fixed for reproducibility of the *demo*, not
because they encode anything real.

## Benchmarks

Everything under `benchmarks/` is generated the same way: each benchmark
builds its own small synthetic dataset (a synthetic event log, synthetic
federated-learning clients, a simulated fault/latency distribution, or a
synthetic provenance graph) from a fixed seed at run time. None of it is
derived from, or reproduces the values of, any real measurement in the
dissertation this artifact accompanies — see each benchmark's own README
for what real experiment it stands in for and what it deliberately
leaves out.

## Model checkpoints

If this repository includes any files under `models/`, they were
**trained exclusively on synthetic data produced by `generator/`**
(or a larger generated set using the same generator and schema).
Any such checkpoint:

- is provided only to validate that the demo pipeline's mechanics
  (load → transform → aggregate → infer) run end-to-end,
- is **not representative of real deployment data** and should not be
  used to draw conclusions about real-world model performance,
  accuracy, or generalization,
- is licensed under `LICENSE-DATA` (CC BY 4.0), not the code license.

## Schema note

The generator's output schema is documented in `generator/README.md`
and in the header of `generator/generate_sensor_data.py`. Where a
schema document exists in the companion reference-architecture
repository (e.g. a sensor-ingest-pipeline workflow doc), the
generator's schema is intended to match it; otherwise a reasonable
generic timeseries schema is used, as noted in the generator's
docstring.
