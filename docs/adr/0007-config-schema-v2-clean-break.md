---
status: accepted
---

# Versioned config schema v2, clean break

The YAML configuration gets a single breaking schema version: `wind_vector_ned` is renamed so no naked NED value is authored, waypoints with `tolerance ≤ 0` are rejected at load, battery thresholds and random seed become required, and Geodetic→local projection happens once at the Origin in the loader. No legacy keys are supported — loader and all authored files change atomically in one release; a partially-loaded or legacy-loaded run is never started.

## Considered options

- Compatible renaming (old keys still load, marked deprecated) — rejected: doubles the loader's validation surface for a config set too small to justify it.
- Absorb NED in adapters first, rename later — rejected: leaves ambiguous authored frames (NED) in the schema of record for an entire release cycle.

## Consequences

- Every authored YAML file and `simulations.yaml` must be updated in the same change; validation errors are load-time, hard failures (no run).
- `simulations.yaml` git history readability breaks once; recorded here so nobody reintroduces a `*_ned` key later.
