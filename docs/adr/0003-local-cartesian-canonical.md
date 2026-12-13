---
status: accepted
---

# Local Cartesian coordinates around the Origin as the canonical domain position

The single canonical domain position type is a coordinate in the scenario's local Cartesian frame (x=North, y=East, z=Up), anchored at the shared Origin. Geodetic position (WGS-84 lat/lon, altitude AMSL) is a boundary projection only — authored in YAML, emitted in telemetry, converted once at the Origin. Haversine and ECEF disappear from domain vocabulary; ECEF may survive as an internal helper inside the geodetic↔local projection (implementation detail, not domain language). All distances, bearings, tolerance checks, dynamics, and multi-aircraft relative math use the same linear geometry.

## Considered options

- ECEF-everywhere — rejected: aerodynamic force computation is frame-agnostic, but every mission-facing concept (climb, level flight, horizontal wind, waypoint tolerance) becomes a projection; config values are authored in local terms, so ECEF canonical adds transforms without adding correctness at mission scale (<10 km).
- Haversine steering + flat-earth integration (status quo) — rejected: two geometries disagree at the scale of waypoint tolerances.

## Consequences

- Multi-aircraft scenarios share the Origin's frame; inter-aircraft distances are plain subtraction. Scenarios with origins hundreds of km apart would need ECEF bridging — out of scope, revisit if ever required.
