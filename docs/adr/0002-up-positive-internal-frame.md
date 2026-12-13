---
status: accepted
---

# Up-positive internal local frame, NED only at adapters

The domain core uses a North/East/**Up** local frame for all vectors (position deltas, velocities, wind): climb is positive and matches how the domain reasons about the mission. NED is confined to the infrastructure boundary — the YAML config (`wind_vector_ned`) at ingest and MAVLink telemetry at emission — and sign/frame conversions happen exclusively in loader and output adapters (config keys will be renamed with a versioned schema change so no naked NED data enters the domain). Frame identity is part of a vector's *type name*, never an untagged `Vector3D` carrying whichever frame the caller assumes.

## Considered options

- NED-canonical internal frame (single flip-free mapping to MAVLink and PX4/ArduPilot conventions) — rejected: it makes climb rate (a first-class mission concept for waypoints and power budgets) a sign-flipped value everywhere in the core.

## Consequences

- Two conversion sites (ingest, emit) instead of one; adapters own the flips and the domain never sees NED primitives.
- Comparing outputs against real flight logs or SITL requires remembering the domain is Up-positive — recorded here so nobody "fixes" the sign.
