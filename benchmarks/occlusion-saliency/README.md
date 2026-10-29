# Occlusion-sensitivity saliency (T4)

Stands in for the dissertation's Article 5 evaluation of **T4: Decision
explainability** ("individual decisions made by AI/ML components can be
justified in human-interpretable terms"). The article confirms a
designed gradient-based method (EigenCAM) is impossible to build against
the deployed inference accelerators' compiled artefacts (they expose no
intermediate activation tensor), and instead builds and verifies a
different, undesigned mechanism: grid occlusion-sensitivity saliency,
against real vision-detection events.

This benchmark reproduces the occlusion-sensitivity *mechanism* on a
synthetic 2D grid with a known, seeded object location — no real vision
model, real image, or real detection event, and no vendor-specific
compiler toolchain. It exists to validate the technique's core property
(does it correctly attribute importance to the actual causal region?)
generically, which is the same question the real evaluation answers for
its own detector on real data.

## What it does

1. `occlusion_saliency.py` generates a synthetic grid: background
   Gaussian noise plus one Gaussian "object" bump at a random (but
   seeded, known) location.
2. Defines an illustrative scoring function — total grid mass — so that
   the synthetic "object" contributes extra score on top of zero-mean
   background noise, standing in for a detector's confidence score.
3. **Occlusion sensitivity**: slides a patch across the grid, masking it
   to a baseline value and recording how much the score drops at each
   position — the same sliding-occlusion mechanism the real evaluation
   uses, applied here to a synthetic signal instead of a real image.
4. Evaluates whether the saliency map's peak (highest score drop) falls
   within `hit_tolerance_cells` of the true object center, over
   `n_samples` seeded samples — reporting a hit rate and mean/max
   localization error.
5. Plots one example sample next to its saliency map, and checks results
   against `expected_outputs/metrics_reference.json`.

## Run it

```
python benchmarks/occlusion-saliency/run.py
```

## Files

- `config.yaml` — grid size, object/noise parameters, occlusion patch
  size/stride, hit tolerance. All illustrative defaults.
- `occlusion_saliency.py` — synthetic sample generation, the scoring
  function, the occlusion-sensitivity sweep, and localization
  evaluation.
- `run.py` — runs the benchmark over all samples, makes the example
  figure, checks against reference.
- `expected_outputs/metrics_reference.json` — reference metrics for the
  fixed seed in `config.yaml`.
