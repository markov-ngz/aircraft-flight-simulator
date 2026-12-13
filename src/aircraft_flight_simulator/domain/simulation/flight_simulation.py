import math
import random
from dataclasses import dataclass

from aircraft_flight_simulator.domain.control.flight_controller import (
    FallbackAction,
    FlightController,
)
from aircraft_flight_simulator.domain.control.observabilities import (
    Observability,
    Observable,
)
from aircraft_flight_simulator.domain.dynamics.aircraft import Aircraft
from aircraft_flight_simulator.domain.dynamics.integrator import (
    Integrator,
)
from aircraft_flight_simulator.domain.dynamics.rigid_body_state import RigidBodyState
from aircraft_flight_simulator.domain.environment.atmosphere import Atmosphere
from aircraft_flight_simulator.domain.environment.environment import Environment
from aircraft_flight_simulator.domain.exceptions import (
    SimulationRuntimeError,
    SimulationSetupError,
)
from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan
from aircraft_flight_simulator.domain.navigation.guidance import Guidance
from aircraft_flight_simulator.domain.navigation.navigation_mode import NavigationMode
from aircraft_flight_simulator.domain.powertrain.battery_endgame import (
    BatteryEndgameStage,
)
from aircraft_flight_simulator.domain.powertrain.flight_envelope import (
    EnvelopeViolation,
)
from aircraft_flight_simulator.domain.powertrain.powertrain import Powertrain
from aircraft_flight_simulator.domain.shared.frames import LocalPosition, LocalVelocity
from aircraft_flight_simulator.domain.simulation.clock import SimulationClock
from aircraft_flight_simulator.domain.simulation.events import (
    CapabilityDegradation,
    CapabilityDegradationKind,
    EventTrigger,
    PhysicalFault,
    ProgressionPercentage,
    RandomTrigger,
    SimulationEvent,
    TimeTrigger,
    WindGust,
)
from aircraft_flight_simulator.domain.simulation.ground_contact import (
    GroundContact,
    GroundContactKind,
    GroundContactResolver,
)
from aircraft_flight_simulator.domain.simulation.run_lifecycle import (
    LifecycleState,
    RunLifecycle,
)

_OBSERVABLE_OF_KIND: dict[CapabilityDegradationKind, Observable] = {
    CapabilityDegradationKind.GPS_LOSS: Observable.POSITION,
}


@dataclass(frozen=True, slots=True)
class SimulationTick:
    """The per-tick domain state emitted to the application layer.

    The application composes a Telemetry Sample from it; adapters then
    flatten it into CSV / debug / MAVLink frames.
    """

    sim_time_s: float
    rigid_body_state: RigidBodyState
    battery_soc_ratio: float
    battery_voltage_v: float
    navigation_mode: NavigationMode
    lifecycle: RunLifecycle
    violations: tuple[EnvelopeViolation, ...]
    ground_contact_kind: GroundContactKind | None
    arrival: bool
    battery_endgame_stage: BatteryEndgameStage


class FlightSimulation:
    """One simulation run: owns the clock, collaborators and lifecycle.

    All scenario numbers arrive as explicit inputs; no defaults live in
    the domain.
    """

    def __init__(
        self,
        *,
        flight_plan: FlightPlan,
        aircraft: Aircraft,
        powertrain: Powertrain,
        environment: Environment,
        atmosphere: Atmosphere,
        clock: SimulationClock,
        controller: FlightController,
        scheduled_events: tuple[SimulationEvent, ...] = (),
        controlled_descent_threshold_mps: float,
        arrival_hover_threshold_mps: float,
        re_estimation_lag_s: float,
        fallback_target_tolerance_m: float,
        rtl_speed_mps: float,
        emergency_descent_speed_mps: float,
        watchdog_duration_s: float | None = None,
        sustained_violation_ticks: int | None = None,
        seed: int = 0,
    ) -> None:
        # Value Checks
        if flight_plan.is_empty:
            raise SimulationSetupError(
                "Flight plan has no waypoints: a run without a mission "
                "has no terminal outcome"
            )

        if controlled_descent_threshold_mps < 0.0:
            raise SimulationSetupError(
                f"Controlled descent threshold must be >= 0, got {controlled_descent_threshold_mps}"
            )
        if fallback_target_tolerance_m <= 0.0:
            raise SimulationSetupError(
                f"Fallback target tolerance must be > 0, got {fallback_target_tolerance_m}"
            )
        if rtl_speed_mps <= 0.0 or emergency_descent_speed_mps <= 0.0:
            raise SimulationSetupError(
                "RTL speed and emergency descent speed must be > 0 "
                f"(got {rtl_speed_mps}, {emergency_descent_speed_mps})"
            )

        # compose simulation
        self._flight_plan = flight_plan
        self._aircraft = aircraft
        self._powertrain = powertrain
        self._environment = environment
        self._atmosphere = atmosphere
        self._clock = clock
        self._controller = controller
        rng = random.Random(seed)

        # add event to trigger during simulation
        self._pending_events: list[tuple[SimulationEvent, EventTrigger]] = [
            (
                event,
                ProgressionPercentage(rng.uniform(0.0, 100.0))
                if isinstance(event.trigger, RandomTrigger)
                else event.trigger,
            )
            for event in scheduled_events
            if event.trigger is not None
        ]

        self._controlled_descent_threshold_mps = controlled_descent_threshold_mps

        self._re_estimation_lag_s = re_estimation_lag_s
        self._fallback_target_tolerance_m = fallback_target_tolerance_m
        self._rtl_speed_mps = rtl_speed_mps

        self._emergency_descent_speed_mps = emergency_descent_speed_mps
        self._watchdog_duration_s = watchdog_duration_s

        self._sustained_violation_ticks = sustained_violation_ticks

        # init guidance simulation
        self._guidance = Guidance(
            flight_plan.waypoints,
            arrival_hover_threshold_mps,
            rtl_speed_mps=rtl_speed_mps,
            emergency_descent_speed_mps=emergency_descent_speed_mps,
            fallback_target_tolerance_m=fallback_target_tolerance_m,
        )
        # origin is the local position
        self._rigid_body_state = RigidBodyState.at_rest(LocalPosition(0.0, 0.0, 0.0))

        # at start obs is intact
        self._observability = Observability.intact()
        self._lifecycle = RunLifecycle()
        self._violation_streak = 0
        self._aborted = False
        self._segment_starts, self._segment_lengths, self._total_path_length_m = (
            self._compute_path_segments(flight_plan)
        )
        self._max_path_progress_m = 0.0

    @property
    def lifecycle(self) -> RunLifecycle:
        return self._lifecycle

    @property
    def rigid_body_state(self) -> RigidBodyState:
        return self._rigid_body_state

    def tick(self) -> SimulationTick:
        """Advance one tick through the full flow, deterministically :
        1. Advance simulation clock.
        2. Apply scheduled events.
        3. Calculate atmospheric conditions.
        4. Discharge battery using the previous thrust demand.
        5. Calculate Battery Endgame stage.
        6. Calculate Flight Envelope.
        7. Compute controller decision.
        8. Calculate delivered thrust.
        9. Integrate aircraft dynamics.
        10. Record current thrust demand for the next tick.
        """

        # handle starting and ending lifecycle
        if self._lifecycle.is_terminal:
            raise SimulationRuntimeError(
                f"Run is terminal ({self._lifecycle.state.value}); start a new run"
            )
        if self._lifecycle.state is LifecycleState.PENDING:
            self._lifecycle = self._lifecycle.start()

        # advance clock and guidance system
        self._clock = self._clock.tick()
        sim_time = self._clock.now
        dt = self._clock.dt
        self._guidance.tick(dt)

        self._apply_due_events(sim_time)

        # compute air density from starting step position
        air_density = self._atmosphere.air_density_at(
            self._rigid_body_state.position.z_up_m
        )

        # discharge the battery from previous step powertrain and reached air density
        self._powertrain.discharge(dt, air_density)

        # before propulsion, if there is no more battery, emergency land
        self._guidance.retarget_based_on_battery_endgame_stage(
            self._powertrain.battery_endgame_stage,
            self._rigid_body_state.position,
        )

        # aircraft's performance limits given the current conditions ( currently does not depend on wind )
        envelope = self._powertrain.flight_envelope(
            self._aircraft.mass_kg, air_density, self._aircraft.drag
        )

        # controller output is based on known wind as it cannot know what will happen next
        known_wind = self._environment.known_wind(sim_time)

        controller_output = self._controller.decide(
            rigid_body_state=self._rigid_body_state,
            guidance_target=self._guidance.current_target,
            known_wind=known_wind,
            observability=self._observability,
            envelope=envelope,
            battery_endgame_stage=self._powertrain.battery_endgame_stage,
            sim_time_s=sim_time,
        )

        # suspend flight
        if controller_output.fallback is FallbackAction.ATTITUDE_HOLD:
            self._guidance.enter_attitude_hold()

        # aircraft propulsion in newton's strengghtin local frame
        propulsion = self._powertrain.actuate(
            commanded_thrust_n=controller_output.thrust_demand_n,
            attitude_rad=controller_output.attitude_rad,
            air_density_kg_m3=air_density,
        )

        # record thrust demand for this tick to use at next tick's battery discharge ( see above )
        self._powertrain.record_delivered_thrust(propulsion.delivered_thrust_n)

        # compute integration for the current tick
        actual_wind = self._environment.actual_wind(sim_time)
        air_relative = actual_wind.relative_velocity(self._rigid_body_state.velocity)
        drag_force = self._aircraft.drag.drag_force(air_relative, air_density)
        rigid_body_state = Integrator.integrate(
            rigid_body_state=self._rigid_body_state,
            mass_kg=self._aircraft.mass_kg,
            thrust_force_n=propulsion.force_n,
            drag_force_n=drag_force,
            dt=dt,
            controlled_descent_threshold_mps=self._controlled_descent_threshold_mps,
        )

        ground_contact = GroundContactResolver.resolve(
            origin=self._flight_plan.origin,
            rigid_body_state=rigid_body_state,
            controlled_descent_threshold_mps=self._controlled_descent_threshold_mps,
        )

        # If ground contact update body state speed
        if ground_contact:
            rigid_body_state = rigid_body_state.with_velocity(LocalVelocity(0, 0, 0))

        self._guidance.resolve_arrival(
            current_position=rigid_body_state.position,
            speed_mps=rigid_body_state.velocity.speed_mps,
        )

        # update lifecycle : if the drone reached ground or crashed it should terminate
        self._apply_lifecycle_rules(sim_time, controller_output, ground_contact)

        # update the current state to be the integration state's result
        self._rigid_body_state = rigid_body_state

        return SimulationTick(
            sim_time_s=sim_time,
            rigid_body_state=self._rigid_body_state,
            battery_soc_ratio=self._powertrain.battery_state.soc_ratio,
            battery_voltage_v=self._powertrain.battery_state.voltage_v,
            navigation_mode=self._guidance.mode,
            lifecycle=self._lifecycle,
            violations=controller_output.violations,
            ground_contact_kind=ground_contact.kind if ground_contact else None,
            arrival=self._guidance.arrival,
            battery_endgame_stage=self._powertrain.battery_endgame_stage,
        )

    def _apply_due_events(self, sim_time: float) -> None:
        """Apply scheduled events whose trigger condition is met, in order.

        Physical faults compose multiplicatively; wind gusts apply
        replacement; a Capability Degradation simultaneous with another
        active degradation aborts the run.
        """

        self._update_path_progress()
        progress_pct = self._path_progress_pct()

        remaining: list[tuple[SimulationEvent, EventTrigger]] = []

        for event, trigger in self._pending_events:
            if self._lifecycle.is_terminal:
                remaining.append((event, trigger))
                continue
            if not self._is_trigger_due(trigger, sim_time, progress_pct):
                remaining.append((event, trigger))
                continue

            event_time = (
                trigger.sim_time_s if isinstance(trigger, TimeTrigger) else sim_time
            )

            if isinstance(event, WindGust):
                self._environment.apply_gust(
                    event, event_time, self._re_estimation_lag_s
                )

            elif isinstance(event, PhysicalFault):
                self._powertrain.apply_physical_fault(event)

            elif isinstance(event, CapabilityDegradation):
                already_degraded = self._observability.degraded_observables(event_time)

                observable = _OBSERVABLE_OF_KIND[event.kind]

                if already_degraded:
                    self._lifecycle = self._lifecycle.abort(
                        "CapabilityDegradation at "
                        f"t={event_time}s conflicts with already-active "
                        "degradations "
                        f"({', '.join(o.name for o in sorted(already_degraded, key=lambda x: x.name))})"
                    )
                    continue

                self._observability = self._observability.degraded(
                    observable, event_time
                )

        self._pending_events = remaining

    @staticmethod
    def _is_trigger_due(
        trigger: EventTrigger, sim_time: float, progress_pct: float
    ) -> bool:
        if isinstance(trigger, TimeTrigger):
            return sim_time >= trigger.sim_time_s
        if isinstance(trigger, ProgressionPercentage):
            return progress_pct >= trigger.percentage
        return False

    @staticmethod
    def _compute_path_segments(
        flight_plan: FlightPlan,
    ) -> tuple[tuple[LocalPosition, ...], tuple[float, ...], float]:
        starts: list[LocalPosition] = []
        lengths: list[float] = []
        prev = LocalPosition(0.0, 0.0, 0.0)
        total = 0.0
        for wp in flight_plan.waypoints:
            starts.append(prev)
            dx = wp.position.x_north_m - prev.x_north_m
            dy = wp.position.y_east_m - prev.y_east_m
            dz = wp.position.z_up_m - prev.z_up_m
            seg_len = math.sqrt(dx * dx + dy * dy + dz * dz)
            lengths.append(seg_len)
            total += seg_len
            prev = wp.position
        return tuple(starts), tuple(lengths), total

    def _update_path_progress(self) -> None:
        if self._guidance.mode is NavigationMode.IDLE:
            self._max_path_progress_m = self._total_path_length_m
            return
        if self._guidance.mode not in (
            NavigationMode.WAYPOINT_NAVIGATION,
            NavigationMode.PLANNED_HOLD,
        ):
            return
        current_wp = self._guidance.current_waypoint()
        if current_wp is None:
            return
        idx = self._guidance.waypoint_index
        completed_m = sum(self._segment_lengths[:idx])
        seg_len = self._segment_lengths[idx]
        if seg_len <= 0.0:
            progress_m = completed_m
        else:
            start = self._segment_starts[idx]
            end = current_wp.position
            pos = self._rigid_body_state.position
            ux = (end.x_north_m - start.x_north_m) / seg_len
            uy = (end.y_east_m - start.y_east_m) / seg_len
            uz = (end.z_up_m - start.z_up_m) / seg_len
            proj = (
                (pos.x_north_m - start.x_north_m) * ux
                + (pos.y_east_m - start.y_east_m) * uy
                + (pos.z_up_m - start.z_up_m) * uz
            )
            clamped = max(0.0, min(seg_len, proj))
            progress_m = completed_m + clamped
        if progress_m > self._max_path_progress_m:
            self._max_path_progress_m = progress_m

    def _path_progress_pct(self) -> float:
        if self._total_path_length_m <= 0.0:
            return 100.0
        return min(100.0, 100.0 * self._max_path_progress_m / self._total_path_length_m)

    def _apply_lifecycle_rules(
        self, sim_time, controller_output, ground_contact: GroundContact | None = None
    ) -> None:

        if self._lifecycle.is_terminal:
            return

        # has it reached the ground
        if ground_contact is not None:
            # safely touchdown the ground without reaching destination
            if ground_contact.kind is GroundContactKind.TOUCHDOWN:
                self._lifecycle = self._lifecycle.abort(
                    "Touchdown at the Ground "
                    f"(descent {ground_contact.descent_rate_mps:.3f} m/s)"
                )
            elif ground_contact.kind is GroundContactKind.IMPACT:
                # crash on the ground
                self._lifecycle = self._lifecycle.fail(
                    "Impact at the Ground "
                    f"(descent {ground_contact.descent_rate_mps:.3f} m/s)"
                )
            else:
                raise ValueError(
                    f"Unsupported ground contact kind, expected IMPACT or TOUCHDOWN , got {ground_contact.kind}"
                )

            return

        # violations
        if controller_output.violations:
            self._violation_streak += 1
            if (
                self._sustained_violation_ticks is not None
                and self._violation_streak >= self._sustained_violation_ticks
            ):
                self._lifecycle = self._lifecycle.abort(
                    "Sustained envelope violation "
                    f"({self._violation_streak} consecutive ticks)"
                )
        else:
            self._violation_streak = 0

        # complete lifecycle if destination has been reached
        if (
            self._guidance.mode is NavigationMode.IDLE
            and not self._lifecycle.is_terminal
        ):
            self._lifecycle = self._lifecycle.complete()
            return

        # flight expiration ( helps prevent infinite loop )
        if (
            self._watchdog_duration_s is not None
            and sim_time >= self._watchdog_duration_s
            and not self._lifecycle.is_terminal
        ):
            self._lifecycle = self._lifecycle.abort(
                f"Watchdog expired at t={sim_time}s"
            )

    def run(self, max_ticks: int) -> list[SimulationTick]:
        """Run to a terminal outcome or the tick limit, deterministically."""
        ticks: list[SimulationTick] = []
        for _ in range(max_ticks):
            ticks.append(self.tick())
            if self._lifecycle.is_terminal:
                break
        return ticks
