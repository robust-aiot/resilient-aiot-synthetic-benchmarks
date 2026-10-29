"""Synthetic sensor data generator.

Statistical model (per generated stream, per timestamp t):

    normal(t) = clip(
        base_value
        + diurnal_amplitude * sin(2*pi*t_hours / diurnal_period_hours)
        + Gaussian(0, noise_std),
        value_min, value_max
    )

    value(t) = clip(
        normal(t) + (anomaly_magnitude * random_sign, only if this
                     sample is drawn as a synthetic anomaly),
        value_min - anomaly_magnitude, value_max + anomaly_magnitude
    )

Each sample is independently flagged as a synthetic anomaly with
probability `anomaly_rate` (a Bernoulli draw). This stands in for the
kind of transient sensor fault or short-lived real event that a
resilience-focused ingest pipeline needs to detect and handle -- it is
not modeling any specific real fault mode.

No value produced by this script is derived from, resampled from, or
resembles a real sensor reading. See ../DATA_STATEMENT.md for the
rationale and scope.

This is a config-driven, illustrative generator (see
config/sensor_profiles.yaml): edit the config to add/remove sensor
classes, change ranges, or change the sampling window. It is reference
code to adapt, not a production data pipeline.

Schema and identity choices follow the decisions documented in the
companion reference-architecture's `sensor-ingest-pipeline-workflow.md`
(decision: device/sensor identity; illustrative snippet):

  - Readings use `device_id` / `observed_at` / `metric` / `value`,
    matching that doc's illustrative structured-event payload (plus
    `unit` and `quality_flag`, additive fields for this benchmark's
    aggregation/resilience story -- the doc does not preclude extra
    fields).
  - `device_id` here is a "provisioned identifier" (one of three
    identity options the doc discusses) -- a stable id assigned per
    generated stream, independent of any physical interface. Swap the
    id-construction logic below for a MAC-derived or vendor-cloud-id
    scheme if that better matches your own setup.
  - Human-facing metadata (site, friendly name) is kept in a separate
    device registry (see `generate_device_registry`), not denormalized
    into every reading row, per that doc's explicit guidance.

Readings schema (one row per sample):
    device_id     generic provisioned device identifier (see above)
    observed_at   ISO 8601 UTC timestamp
    metric        generic sensor class/metric name, e.g. "temperature"
    value         generated reading
    unit          unit label for `value` (from config)
    quality_flag  "ok" or "anomaly"

Device registry schema (one row per device, looked up by `device_id`):
    device_id      matches the readings schema
    site_id        generic site identifier (from config)
    friendly_name  human-facing label, e.g. "temperature sensor #1"
    metric         sensor class/metric this device reports
"""

from __future__ import annotations

import argparse
import copy
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

# Arbitrary illustrative reference start date (a Monday). Not tied to
# any real deployment or event.
DEFAULT_START = datetime(2026, 1, 5, tzinfo=timezone.utc)

# Fixed namespace for deterministic, provisioning-style device ids.
# Any fixed UUID works here -- it only needs to be stable across runs.
_DEVICE_ID_NAMESPACE = uuid.UUID("a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d")


def load_config(path: str | Path) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)


def _make_device_id(site_id: str, metric: str, index: int) -> str:
    """A stable, provisioning-style identifier (see module docstring)."""
    name = f"{site_id}/{metric}/{index}"
    return f"dev-{uuid.uuid5(_DEVICE_ID_NAMESPACE, name).hex[:12]}"


def _generate_stream(
    rng: np.random.Generator,
    device_id: str,
    metric: str,
    profile: dict,
    timestamps: list[datetime],
) -> pd.DataFrame:
    n = len(timestamps)
    t_hours = np.array([(ts - timestamps[0]).total_seconds() / 3600.0 for ts in timestamps])

    period = profile["diurnal_period_hours"]
    seasonal = profile["diurnal_amplitude"] * np.sin(2 * np.pi * t_hours / period)
    noise = rng.normal(0.0, profile["noise_std"], size=n)
    value = profile["base_value"] + seasonal + noise
    # Normal (non-anomalous) readings stay within the configured operating
    # range; only a synthetic anomaly is allowed to exceed it below.
    value = np.clip(value, profile["value_min"], profile["value_max"])

    anomaly_mask = rng.random(n) < profile["anomaly_rate"]
    anomaly_sign = rng.choice([-1.0, 1.0], size=n)
    value = value + anomaly_mask * anomaly_sign * profile["anomaly_magnitude"]

    lo = profile["value_min"] - profile["anomaly_magnitude"]
    hi = profile["value_max"] + profile["anomaly_magnitude"]
    value = np.clip(value, lo, hi)

    return pd.DataFrame(
        {
            "device_id": device_id,
            "observed_at": [ts.isoformat() for ts in timestamps],
            "metric": metric,
            "value": np.round(value, 3),
            "unit": profile["unit"],
            "quality_flag": np.where(anomaly_mask, "anomaly", "ok"),
        }
    )


def generate_dataset(config: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate (readings, device_registry) from a loaded config dict.

    Readings and the device registry are returned separately -- see the
    module docstring's note on keeping device metadata out of the event
    stream itself.
    """
    seed = config.get("seed", 0)
    rng = np.random.default_rng(seed)

    site_id = config["site"]["site_id"]
    interval = timedelta(minutes=config["sampling"]["interval_minutes"])
    duration = timedelta(days=config["sampling"]["duration_days"])
    n_steps = int(duration / interval)
    timestamps = [DEFAULT_START + i * interval for i in range(n_steps)]

    reading_frames = []
    registry_rows = []
    for metric, profile in config["sensor_classes"].items():
        for i in range(profile["count"]):
            device_id = _make_device_id(site_id, metric, i + 1)
            reading_frames.append(_generate_stream(rng, device_id, metric, profile, timestamps))
            registry_rows.append(
                {
                    "device_id": device_id,
                    "site_id": site_id,
                    "friendly_name": f"{metric} sensor #{i + 1}",
                    "metric": metric,
                }
            )

    readings = pd.concat(reading_frames, ignore_index=True)
    readings = readings.sort_values(["observed_at", "device_id"]).reset_index(drop=True)
    registry = pd.DataFrame(registry_rows).sort_values("device_id").reset_index(drop=True)
    return readings, registry


def _make_sample_config(config: dict) -> dict:
    """Shrink a full config down to a small (few-hundred-row) demo sample."""
    sample = copy.deepcopy(config)
    sample["sampling"]["duration_days"] = 1
    for profile in sample["sensor_classes"].values():
        profile["count"] = 1
    return sample


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default=str(Path(__file__).parent / "config" / "sensor_profiles.yaml"))
    parser.add_argument(
        "--out",
        default=str(Path(__file__).parent.parent / "data" / "sample" / "synthetic_sensor_sample.csv"),
        help="Output path for the readings (event) CSV.",
    )
    parser.add_argument(
        "--registry-out",
        default=None,
        help="Output path for the device registry CSV. Defaults to device_registry.csv next to --out.",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Shrink the configured window/streams to a small (few-hundred-row) demo sample.",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    if args.sample:
        config = _make_sample_config(config)

    readings, registry = generate_dataset(config)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    readings.to_csv(out_path, index=False)
    print(f"Wrote {len(readings)} reading rows to {out_path}")

    registry_out_path = Path(args.registry_out) if args.registry_out else out_path.parent / "device_registry.csv"
    registry_out_path.parent.mkdir(parents=True, exist_ok=True)
    registry.to_csv(registry_out_path, index=False)
    print(f"Wrote {len(registry)} device registry rows to {registry_out_path}")


if __name__ == "__main__":
    main()
