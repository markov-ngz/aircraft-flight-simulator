from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SimulationClock:
    """Deterministic simulation time advancing by fixed ticks of ``dt``.

    Attributes:
        dt: The fixed tick duration [s]; simulation time advances by
            exactly ``dt`` per tick.
        now: The current simulation time [s].
    """

    dt: float
    now: float = 0.0

    def tick(self) -> "SimulationClock":
        """Advance simulation time by exactly one ``dt``."""
        return SimulationClock(dt=self.dt, now=self.now + self.dt)
