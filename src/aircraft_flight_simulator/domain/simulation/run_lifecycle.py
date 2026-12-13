from dataclasses import dataclass
from enum import Enum, auto


class LifecycleState(Enum):
    """The states of the Run Lifecycle."""

    PENDING = auto()
    RUNNING = auto()
    PAUSED = auto()
    COMPLETED = auto()
    ABORTED = auto()
    FAILED = auto()


_TERMINAL = frozenset(
    {LifecycleState.COMPLETED, LifecycleState.ABORTED, LifecycleState.FAILED}
)
_ALLOWED = {
    LifecycleState.PENDING: frozenset({LifecycleState.RUNNING}),
    LifecycleState.RUNNING: frozenset({LifecycleState.PAUSED, *_TERMINAL}),
    LifecycleState.PAUSED: frozenset({LifecycleState.RUNNING, *_TERMINAL}),
}


@dataclass(frozen=True, slots=True)
class RunLifecycle:
    """The execution state of one run, with a reason on non-nominal ends.

    Attributes:
        state: The current LifecycleState.
        reason: Human-readable reason recorded when the run ends
            ABORTED or FAILED; empty on nominal paths.
    """

    state: LifecycleState = LifecycleState.PENDING
    reason: str = ""

    @property
    def is_terminal(self) -> bool:
        return self.state in _TERMINAL

    def transition_to(self, state: LifecycleState, reason: str = "") -> "RunLifecycle":
        """Return the lifecycle after a transition to ``state``.

        Raises:
            ValueError: If the transition is illegal (including any
                transition out of a terminal state, which is final).
        """
        if self.is_terminal:
            raise ValueError(
                f"Run is terminal ({self.state.value}); only a reset (new run) reopens a run"
            )
        if state not in _ALLOWED[self.state]:
            raise ValueError(
                f"Illegal run lifecycle transition: {self.state.value} -> {state.value}"
            )
        if state in _TERMINAL and state != LifecycleState.COMPLETED and not reason:
            raise ValueError(f"A reason is required to end a run {state.value}")
        return RunLifecycle(state=state, reason=reason)

    def start(self) -> "RunLifecycle":
        return self.transition_to(LifecycleState.RUNNING)

    def pause(self) -> "RunLifecycle":
        return self.transition_to(LifecycleState.PAUSED)

    def resume(self) -> "RunLifecycle":
        return self.transition_to(LifecycleState.RUNNING)

    def complete(self) -> "RunLifecycle":
        return self.transition_to(LifecycleState.COMPLETED)

    def abort(self, reason: str) -> "RunLifecycle":
        return self.transition_to(LifecycleState.ABORTED, reason)

    def fail(self, reason: str) -> "RunLifecycle":
        return self.transition_to(LifecycleState.FAILED, reason)

    def reset(self) -> "RunLifecycle":
        """Reopen a run: a fresh PENDING lifecycle (a new run)."""
        return RunLifecycle(state=LifecycleState.PENDING)
