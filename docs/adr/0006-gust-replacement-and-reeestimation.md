---
status: accepted
---

# Gust semantics: replacement winds and delayed re-estimation (revises ADR 0004)

An active wind gust **replaces** the steady wind in Actual Wind for its duration (not added to
it); on expiry the steady wind is restored. A **permanent** gust (no duration) becomes the new
steady wind — but the controller's Known Wind does not follow immediately: it updates only
after a configurable **Wind Re-estimation Lag**, so the transition period is fought like any
other unknown disturbance. Bounded gusts never enter Known Wind.

## Considered options

- Additive gusts (gust + steady vector sum) — rejected: matches the physical picture better,
  but the replacement rule keeps Actual Wind single-source simple, and the deliberate
  consequence — a permanent gust *is* a regime change, not an excursion — was judged the more
  useful data-generating behavior.

## Consequences

- ADR 0004's "gusts are unknown to the controller" now applies to bounded gusts and to the
  re-estimation lag window only.
- Known Wind is a runtime-updatable estimate; the Environment owns its update timing.
