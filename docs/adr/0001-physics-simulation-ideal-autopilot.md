---
status: accepted
---

# Physics simulation with ideal autopilot

The simulator is a **physics simulator**, not a kinematic trajectory generator: forces and moments (aerodynamic drag, propulsion, gravity) integrate the aircraft's rigid-body state, and waypoint geometry only feeds guidance. A **modeled flight controller** is a first-class domain concept: commanded speed is a groundspeed *setpoint*, pursued via feedback on the aircraft's true state plus feedforward of the known steady wind. Unmodeled gusts may transiently deflect the trajectory; the controller re-steers so the destination is still reached. The controller is **ideal**: it reads true simulated state, not sensor observations — sensor/estimation modeling is explicitly out of scope until a future increment.

> Note (post ADR 0006): "unmodeled gusts" here means gusts as seen by the *controller* —
> bounded gusts and the permanent-gust re-estimation window are unknown to it and deflect
> the trajectory transiently. The behavior is unchanged; ADR 0006 specifies the wind
> semantics.

## Considered options

- Pure trajectory generator (wind affects power only) — rejected: outputs would not reflect physically consistent motion.
- Modeled sensors / noisy observations — deferred: heavy sub-domain with no current requirement; the boundary between true state and controller inputs keeps it addable later.
