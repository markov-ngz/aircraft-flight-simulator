---
status: accepted
---

# Event taxonomy: physical faults, capability degradations, telemetry defects

Injected events fall into three distinct kinds, and conflating them would corrupt the model: **Physical Faults** alter simulated physics (battery fault, motor degradation); **Capability Degradations** discretely reduce what the ideal controller can observe and trigger explicit controller fallback rules (GPS loss → degraded guidance mode, not noisy estimates); **Telemetry Defects** alter emitted telemetry while true state continues (reserved kind). Capability degradation was chosen over modeled sensor noise to keep ADR 0001's ideal-autopilot boundary intact — the controller stays ideal over whatever it *can* observe.
