from dataclasses import dataclass
from enum import Enum, auto


class Observable(Enum):
    """An observable controller input that Capability Degradation can remove."""

    POSITION = auto()


class ObservabilityError(ValueError):
    """Raised on an invalid observability operation."""


@dataclass(frozen=True, slots=True)
class _Degradation:
    """An active Capability Degradation of one observable input."""

    observable: Observable
    degraded_at_s: float
    recovery_at_s: float | None


@dataclass(frozen=True, slots=True)
class Observability:
    """The discrete observability of the controller's inputs.

    An observable is unknown while a degradation of it is active and its
    recovery instant (if any) has not been reached.
    """

    _degradations: tuple[_Degradation, ...] = ()

    @classmethod
    def intact(cls) -> "Observability":
        """Every observable input known."""
        return cls()

    def degraded(
        self,
        observable: Observable,
        sim_time_s: float,
        recovery_at_s: float | None = None,
    ) -> "Observability":
        """Record a new Capability Degradation at ``sim_time_s``.

        ``recovery_at_s`` is the optional instant the input becomes
        known again. Degradations accumulate: competing degradations are
        recorded side by side, without invented composition rules.
        """
        if recovery_at_s is not None and recovery_at_s < sim_time_s:
            raise ObservabilityError(
                f"Recovery instant {recovery_at_s} precedes the degradation at {sim_time_s}"
            )
        record = _Degradation(observable, sim_time_s, recovery_at_s)
        return Observability(_degradations=self._degradations + (record,))

    def recovered(self, observable: Observable, sim_time_s: float) -> "Observability":
        """Remove every degradation of ``observable`` at ``sim_time_s``.

        Recovery is a fact recorded by the run (the controller resumes
        its normal behavior); this never touches other observables.
        """
        remaining = tuple(
            d for d in self._degradations if d.observable is not observable
        )
        return Observability(_degradations=remaining)

    def input_known(self, observable: Observable, sim_time_s: float) -> bool:
        """True while ``observable`` is observable (its degradation active?)."""
        return not self.is_degraded(observable, sim_time_s)

    def is_degraded(self, observable: Observable, sim_time_s: float) -> bool:
        """True while a non-expired degradation of ``observable`` is active."""
        return observable in self.degraded_observables(sim_time_s)

    def degraded_observables(self, sim_time_s: float) -> frozenset[Observable]:
        """The observables currently unknown at ``sim_time_s``.

        Degradations whose recovery instant has been reached have
        expired: the input is known again from that instant.
        """
        active = frozenset(
            d.observable
            for d in self._degradations
            if d.degraded_at_s <= sim_time_s
            and (d.recovery_at_s is None or sim_time_s < d.recovery_at_s)
        )
        return active
