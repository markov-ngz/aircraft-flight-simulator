from dataclasses import dataclass

from aircraft_flight_simulator.domain.navigation.flight_plan import Waypoint
from aircraft_flight_simulator.domain.navigation.navigation_mode import NavigationMode
from aircraft_flight_simulator.domain.powertrain.battery_endgame import (
    BatteryEndgameStage,
)
from aircraft_flight_simulator.domain.shared.frames import LocalPosition


@dataclass(frozen=True, slots=True)
class GuidanceTarget:
    """A motion target for the flight controller.

    Attributes:
        position: The target Local Position [m].
        commanded_speed_mps: The Commanded Speed toward it [m/s].
        tolerance_radius_m: The tolerance radius around the position
            [m]; with the hover threshold it defines Arrival (> 0).
    """

    position: LocalPosition
    commanded_speed_mps: float
    tolerance_radius_m: float

    def __post_init__(self) -> None:
        if self.tolerance_radius_m <= 0.0:
            raise ValueError(
                f"Guidance target tolerance must be > 0, got {self.tolerance_radius_m}"
            )


class Guidance:
    """Per-run navigation state machine over the flight plan.

    Stateful, owned by the simulation run.
    Pure navigation:
    it never reads the aircraft, battery, run lifecycle or wind.

    Two distinct facts are exposed:
        arrival: inside the current waypoint's tolerance sphere (or the
            mission is over). Completion is ``mode is IDLE``.
    """

    def __init__(
        self,
        waypoints: tuple[Waypoint, ...],
        arrival_hover_threshold_mps: float,
        rtl_speed_mps: float,
        emergency_descent_speed_mps: float,
        fallback_target_tolerance_m: float,
    ) -> None:
        if arrival_hover_threshold_mps < 0.0:
            raise ValueError(
                f"Hover threshold must be >= 0, got {arrival_hover_threshold_mps}"
            )

        self.arrival_hover_threshold_mps = arrival_hover_threshold_mps
        self._rtl_speed_mps = rtl_speed_mps
        self._emergency_descent_speed_mps = emergency_descent_speed_mps
        self._fallback_target_tolerance_m = fallback_target_tolerance_m
        self._waypoints = waypoints

        # init base values
        self._index = 0
        self._in_planned_hold = False
        self._hold_remaining_s = 0.0
        self.arrival = False

        # abandoned mode is still not set
        self._abandoned_target: GuidanceTarget | None = None
        self._abandoned_mode: NavigationMode | None = None

    @property
    def waypoint_index(self) -> int:
        return self._index

    @property
    def mode(self) -> NavigationMode:
        """What the autopilot is currently doing, from the plan's viewpoint."""
        if self._abandoned_mode is not None:
            return self._abandoned_mode
        if self._in_planned_hold:
            return NavigationMode.PLANNED_HOLD
        if self._index >= len(self._waypoints):
            return NavigationMode.IDLE
        return NavigationMode.WAYPOINT_NAVIGATION

    @property
    def current_target(self) -> GuidanceTarget | None:
        """The current motion target, or None when there is nothing to pursue."""
        if self._abandoned_mode is not None:
            return self._abandoned_target
        waypoint = self.current_waypoint()
        if waypoint is None:
            return None
        return GuidanceTarget(
            position=waypoint.position,
            commanded_speed_mps=waypoint.commanded_speed_mps,
            tolerance_radius_m=waypoint.tolerance_radius_m,
        )

    def current_waypoint(self) -> Waypoint | None:
        """The waypoint currently being pursued, or None past the last."""
        if self._abandoned_mode is not None or self._index >= len(self._waypoints):
            return None
        return self._waypoints[self._index]

    @property
    def hold_remaining_s(self) -> float:
        """Remaining Planned Hold countdown [s] (0.0 outside a hold)."""
        return max(0.0, self._hold_remaining_s)

    def resolve_arrival(
        self, current_position: LocalPosition, speed_mps: float
    ) -> None:
        """Declare arrival on position-entry, then hold or advance.

        A hold waypoint starts its Planned Hold immediately. A no-hold
        waypoint advances only at or below the hover threshold.
        Fallback targets (RTL, emergency landing) never count as arrival.
        """
        if self.mode is NavigationMode.IDLE:
            return

        waypoint = self.current_waypoint()
        if waypoint is None:  # mission abandoned
            self.arrival = False
            return

        self.arrival = (
            current_position.distance_to(waypoint.position)
            <= waypoint.tolerance_radius_m
        )

        # the countdown is already running: never re-arm it
        if self._in_planned_hold or not self.arrival:
            return

        if waypoint.hold_time_s > 0.0:
            self._in_planned_hold = True
            self._hold_remaining_s = waypoint.hold_time_s
        elif speed_mps <= self.arrival_hover_threshold_mps:
            self._advance()

    def tick(self, dt: float) -> None:
        """Advance the per-tick state machine by ``dt`` [s].

        Decrements the Planned Hold countdown; when it elapses, the plan
        advances to the next waypoint.
        """
        if not self._in_planned_hold:
            return
        self._hold_remaining_s -= dt
        if self._hold_remaining_s <= 1e-9:
            self._hold_remaining_s = 0.0
            self._in_planned_hold = False
            self._advance()

    def _advance(self) -> None:
        self._index += 1

        # set to True only once the last waypoint has been served
        self.arrival = self._index >= len(self._waypoints)

    def enter_attitude_hold(self) -> None:
        """Suspend navigation with no target: Attitude Hold.

        The controller issues this imperative when position becomes
        unobservable (Capability Degradation): it holds the current
        attitude instead of pursuing a target. Guidance reports
        Attitude Hold and emits no target until the run ends.
        """
        self._abandoned_target = None
        self._abandoned_mode = NavigationMode.ATTITUDE_HOLD
        self._in_planned_hold = False
        self._hold_remaining_s = 0.0
        self.arrival = False

    def retarget_based_on_battery_endgame_stage(
        self,
        battery_endgame_stage: BatteryEndgameStage,
        current_position: LocalPosition,
    ) -> None:
        """Retarget after discharge, according to the Battery Endgame stage."""
        # without position there is nothing to retarget to
        if self.mode is NavigationMode.ATTITUDE_HOLD:
            return

        if battery_endgame_stage is BatteryEndgameStage.WARNING and self.mode not in (
            NavigationMode.RETURN_TO_ORIGIN,
            NavigationMode.EMERGENCY_LANDING,
        ):
            self._abandon_for(
                GuidanceTarget(
                    position=LocalPosition(0.0, 0.0, 0.0),
                    commanded_speed_mps=self._rtl_speed_mps,
                    tolerance_radius_m=self._fallback_target_tolerance_m,
                ),
                NavigationMode.RETURN_TO_ORIGIN,
            )
        elif (
            battery_endgame_stage is BatteryEndgameStage.CRITICAL
            and self.mode is not NavigationMode.EMERGENCY_LANDING
        ):
            self._abandon_for(
                GuidanceTarget(
                    position=LocalPosition(
                        current_position.x_north_m,
                        current_position.y_east_m,
                        0.0,
                    ),
                    commanded_speed_mps=self._emergency_descent_speed_mps,
                    tolerance_radius_m=self._fallback_target_tolerance_m,
                ),
                NavigationMode.EMERGENCY_LANDING,
            )

    def _abandon_for(self, target: GuidanceTarget, mode: NavigationMode) -> None:
        """Abandon the mission waypoints for a controller-requested target.

        The controller issues this imperative (from the Navigation Mode
        machine: Return-to-Origin, Emergency Landing). Guidance stops
        tracking the plan and emits the given target until the run ends.
        """
        self._abandoned_target = target
        self._abandoned_mode = mode
        self._in_planned_hold = False
        self._hold_remaining_s = 0.0
        self.arrival = False

    def __str__(self) -> str:
        if self._abandoned_mode is not None:
            tgt = self._abandoned_target
            if tgt is None:
                return f"Guidance(mode={self._abandoned_mode.name})"
            return (
                f"Guidance(mode={self._abandoned_mode.name}, "
                f"abandoned_target=({tgt.position.x_north_m:.1f}, "
                f"{tgt.position.y_east_m:.1f}, {tgt.position.z_up_m:.1f}), "
                f"speed={tgt.commanded_speed_mps:.1f} m/s)"
            )
        if self._in_planned_hold:
            return (
                f"Guidance(mode=PLANNED_HOLD, "
                f"waypoint={self._index + 1}/{len(self._waypoints)}, "
                f"hold_remaining={self._hold_remaining_s:.2f}s)"
            )
        if self._index >= len(self._waypoints):
            return "Guidance(mode=IDLE, complete=True)"
        wp = self._waypoints[self._index]
        return (
            f"Guidance(mode=WAYPOINT_NAVIGATION, "
            f"waypoint={self._index + 1}/{len(self._waypoints)}, "
            f"target=({wp.position.x_north_m:.1f}, "
            f"{wp.position.y_east_m:.1f}, {wp.position.z_up_m:.1f}), "
            f"speed={wp.commanded_speed_mps:.1f} m/s)"
        )
