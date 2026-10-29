Small pre-generated synthetic sample used by the demo notebook — regenerate via `generator/`. No real sensor data; see `../../DATA_STATEMENT.md`.

- `synthetic_sensor_sample.csv` — readings (`device_id`, `observed_at`, `metric`, `value`, `unit`, `quality_flag`).
- `device_registry.csv` — device metadata lookup (`device_id`, `site_id`, `friendly_name`, `metric`), kept separate from readings per the identity/metadata guidance in the reference architecture's `sensor-ingest-pipeline-workflow.md`.
