from dataclasses import dataclass
from enum import Enum, auto

from aircraft_flight_simulator.domain.shared.frames import WindVector


@dataclass(frozen=True, slots=True)
class TimeTrigger:
    """Trigger an event at a fixed simulation time [s]."""

    sim_time_s: float

    def __post_init__(self) -> None:
        if self.sim_time_s < 0.0:
            raise ValueError(f"sim_time_s must be >= 0, got {self.sim_time_s}")


@dataclass(frozen=True, slots=True)
class ProgressionPercentage:
    """Trigger an event when Path Progress Flown reaches ``percentage`` [0, 100]."""

    percentage: float

    def __post_init__(self) -> None:
        if not (0.0 <= self.percentage <= 100.0):
            raise ValueError(f"percentage must be in [0, 100], got {self.percentage}")


@dataclass(frozen=True, slots=True)
class RandomTrigger:
    """Trigger an event at a random Path Progress Flown percentage."""


EventTrigger = TimeTrigger | ProgressionPercentage | RandomTrigger


def _resolve_trigger(
    sim_time_s: float | None, trigger: EventTrigger | None
) -> tuple[float | None, EventTrigger]:
    if trigger is None:
        if sim_time_s is None:
            raise ValueError("Either sim_time_s or trigger must be provided")
        return sim_time_s, TimeTrigger(sim_time_s)
    if isinstance(trigger, TimeTrigger) and sim_time_s is None:
        return trigger.sim_time_s, trigger
    return sim_time_s, trigger


@dataclass(frozen=True, slots=True)
class WindGust:
    """A scheduled Wind Gust: replaces the steady wind in Actual Wind.

    Attributes:
        sim_time_s: Simulation instant the gust starts [s], if time-triggered.
        wind: The wind vector that becomes Actual Wind for the duration.
        duration_s: Gust duration [s]; ``None`` means a permanent gust —
            it becomes the new steady wind.
        trigger: The Event Trigger governing when the gust starts.
    """

    sim_time_s: float | None = None
    wind: WindVector = WindVector(0.0, 0.0, 0.0)
    duration_s: float | None = None
    trigger: EventTrigger | None = None

    def __post_init__(self) -> None:
        resolved_time, resolved_trigger = _resolve_trigger(
            self.sim_time_s, self.trigger
        )
        object.__setattr__(self, "sim_time_s", resolved_time)
        object.__setattr__(self, "trigger", resolved_trigger)

    @property
    def is_permanent(self) -> bool:
        """True for a gust with no duration: the new steady wind."""
        return self.duration_s is None


class PhysicalFaultKind(Enum):
    """The kinds of Physical Fault: retrofits a real failure mid-run."""

    BATTERY_RESISTANCE_LOSS = auto()
    BATTERY_CAPACITY_LOSS = auto()
    PROPULSOR_DERATING = auto()


@dataclass(frozen=True, slots=True)
class PhysicalFault:
    """A Physical Fault: an event that alters the simulated physics.

    Attributes:
        sim_time_s: Simulation instant the fault occurs [s].
        kind: Which physics-altering failure is retrofitted.
        magnitude: The fault's magnitude as the fractional change of
            its kind: derating fraction [0, 1] of maximum thrust
            (Derating = 100% is total thrust loss), fractional
            resistance increase [0, +) or fractional capacity loss
            [0, 1] of the healthy value — so multiple faults compose
            multiplicatively.
    """

    sim_time_s: float | None = None
    kind: PhysicalFaultKind = PhysicalFaultKind.PROPULSOR_DERATING
    magnitude: float = 0.0
    trigger: EventTrigger | None = None

    def __post_init__(self) -> None:
        resolved_time, resolved_trigger = _resolve_trigger(
            self.sim_time_s, self.trigger
        )
        object.__setattr__(self, "sim_time_s", resolved_time)
        object.__setattr__(self, "trigger", resolved_trigger)


class CapabilityDegradationKind(Enum):
    """The kinds of Capability Degradation: discrete loss of observability."""

    GPS_LOSS = auto()


@dataclass(frozen=True, slots=True)
class CapabilityDegradation:
    """A Capability Degradation: discrete loss of observability.

    The ideal controller stops observing the degraded quantity and
    applies its explicit fallback rule (e.g. GPS loss -> Attitude Hold);
    no sensor noise is modeled.

    Attributes:
        sim_time_s: Simulation instant the degradation occurs [s].
        kind: Which observability is lost.
    """

    sim_time_s: float | None = None
    kind: CapabilityDegradationKind = CapabilityDegradationKind.GPS_LOSS
    trigger: EventTrigger | None = None

    def __post_init__(self) -> None:
        resolved_time, resolved_trigger = _resolve_trigger(
            self.sim_time_s, self.trigger
        )
        object.__setattr__(self, "sim_time_s", resolved_time)
        object.__setattr__(self, "trigger", resolved_trigger)


@dataclass(frozen=True, slots=True)
class TelemetryDefect:
    """A Telemetry Defect — reserved kind, none modeled yet.

    Declared for completeness: an event that would alter
    emitted telemetry while true state continues unaffected. Carries no
    behavior and no payload beyond what future work will define.

    Attributes:
        sim_time_s: Simulation instant the defect occurs [s].
    """

    sim_time_s: float | None = None
    trigger: EventTrigger | None = None

    def __post_init__(self) -> None:
        resolved_time, resolved_trigger = _resolve_trigger(
            self.sim_time_s, self.trigger
        )
        object.__setattr__(self, "sim_time_s", resolved_time)
        object.__setattr__(self, "trigger", resolved_trigger)


SimulationEvent = WindGust | PhysicalFault | CapabilityDegradation | TelemetryDefect
