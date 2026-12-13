---
status: accepted
---

# Aggregate propulsor; motor degradation redefined as power derating

The rotor/actuator model is an **aggregate virtual propulsor** per aircraft: the flight controller commands total thrust and attitude; the propulsor produces a force along the body up-axis with voltage- and density-derated limits; moment balance is implicit in the attitude command. Consequently `MotorDegradationEvent` is redefined as an **available power/thrust derating** (an efficiency/reliability factor on the propulsor): no yaw or drift signature can be produced. Per-motor fidelity (individual thrusts, reaction moments, visible yaw signature) is explicitly out of scope until a future increment revisits this ADR.

## Considered options

- Per-motor rotors — rejected for now: requires motor mixing and allocation machinery whose only current beneficiary is the motor fault event; the aggregate model reaches the Tier-1 goal (powertrain causality: battery → available power → max thrust → Flight Envelope → Envelope Violation) with far less surface.
