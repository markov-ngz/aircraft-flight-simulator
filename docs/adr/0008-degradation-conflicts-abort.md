---
status: accepted
---

# Simultaneous degradation conflicts abort the run

When two distinct capability degradations (or a degradation whose fallback rule conflicts with an already-active one) are active simultaneously, the run switches to ABORTED with the conflict identified as the abort reason, rather than composing degraded behaviors. Composable physical faults are unaffected: propulsor deratings multiply (ADR 0005) and battery-fault resistance multipliers multiply, as today. Closes OQ-4.

## Considered options

- Composition rules per dimension (worst observability wins, derating × fault independence) — rejected: invents unvalidated controller physics; no feature exercises simultaneous degradations, so the rule would be unfalsifiable until scenarios exist.

## Consequences

- Scheduling a conflicting degradation aborts a healthy run — acceptable because such a scenario is author error, not a simulated mission.
- If a future feature requires composition, this ADR is superseded; the composition rule must then be validated like any other behavior.
