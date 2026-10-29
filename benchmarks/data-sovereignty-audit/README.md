# Data-sovereignty audit (T2)

Stands in for the dissertation's Article 2 evaluation of **T2: Data
sovereignty** ("data is processed and stored only within authorised
administrative or jurisdictional boundaries"): verifying that per-cluster
encryption key hierarchies prevent any cluster from decrypting secrets
encrypted for another cluster, plus a manifest audit for credential-
bearing files left outside the encryption policy's scope.

This benchmark is fully synthetic and self-contained — no real key
material, no real manifests, no real deployment topology.

**Important:** the "encryption" here (`sovereignty_audit.py`) is a
minimal SHA-256-keystream XOR cipher, built only from the Python standard
library, so this benchmark has no dependency beyond what's already in
`requirements.txt`. It demonstrates the key-isolation *property*
generically — it is **not** a vetted cryptographic scheme and must not be
used for anything beyond this illustration. A real deployment should use
an audited tool (e.g. age/SOPS).

## What it does

1. Generates one random key per generic cluster (`cluster-A/B/C`) and a
   set of synthetic secrets, each "encrypted" for one owning cluster.
2. **Key isolation test**: for every secret, attempts decryption with
   every *other* cluster's key and checks whether it recovers the real
   plaintext. Reports how many of these cross-cluster attempts
   succeeded — it should always be zero, since each cluster's key is
   independent.
3. Generates a synthetic manifest inventory, where a configurable
   fraction of manifests are credential-bearing, and of those, a small
   configurable fraction fall outside the (simulated) encryption
   policy's scope and are left in plaintext — this failure mode mirrors
   the dissertation's finding that key isolation was sound but policy
   *coverage* had a gap.
4. **Manifest audit**: scans every manifest and reports how many
   credential-bearing manifests are plaintext leaks, and the resulting
   policy-coverage rate.
5. Checks results against `expected_outputs/metrics_reference.json`.

## Run it

```
python benchmarks/data-sovereignty-audit/run.py
```

## Files

- `config.yaml` — cluster labels, secret/manifest counts, credential-
  bearing and policy-scope-gap rates. All illustrative defaults.
- `sovereignty_audit.py` — the toy cipher, key-isolation test, and
  manifest audit.
- `run.py` — runs both checks, checks against reference.
- `expected_outputs/metrics_reference.json` — reference metrics for the
  fixed seed in `config.yaml`.
