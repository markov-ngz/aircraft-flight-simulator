import math
from dataclasses import dataclass
from enum import Enum, auto

from aircraft_flight_simulator.domain.control.observabilities import (
    Observability,
    Observable,
)
from aircraft_flight_simulator.domain.dynamics.rigid_body_state import RigidBodyState
from aircraft_flight_simulator.domain.navigation.guidance import GuidanceTarget
from aircraft_flight_simulator.domain.powertrain.battery_endgame import (
    BatteryEndgameStage,
)
from aircraft_flight_simulator.domain.powertrain.flight_envelope import (
    EnvelopeViolation,
    FlightEnvelope,
)
from aircraft_flight_simulator.domain.shared.frames import LocalVelocity, WindVector

Vector3 = tuple[float, float, float]


@dataclass(frozen=True, slots=True)
class ControllerTuning:
    """The feedback gains of the modeled controller — scenario-owned numbers.

    Attributes:
        speed_gain: Horizontal velocity error gain [1/s].
        vertical_gain: Vertical position error gain [1/s].
    """

    speed_gain: float
    vertical_gain: float

    def __post_init__(self) -> None:
        if self.speed_gain <= 0.0 or self.vertical_gain <= 0.0:
            raise ValueError("Controller gains must be > 0")


class FallbackAction(Enum):
    """A fallback the controller requests from the navigation side.

    Emitted when the position becomes unobservable: the orchestrator
    keeps the guidance state consistent while the controller holds.
    """

    NONE = auto()
    ATTITUDE_HOLD = auto()


@dataclass(frozen=True, slots=True)
class ControllerOutput:
    """One tick of the ideal controller.

    Attributes:
        thrust_demand_n: The demanded thrust magnitude [N].
        attitude_rad: The demanded attitude (roll, pitch, yaw) [rad].
        arrival: True when the controller declares Arrival at the
            current target: the position is inside the target's
            tolerance sphere. The speed gate is not the controller's
            concern; Guidance decides what an Arrival means: a hold
            waypoint starts its Planned Hold immediately, a no-hold
            waypoint advances only once the speed is at or below the
            hover threshold.
        violations: The Envelope Violations of this tick's demand.
        fallback: The fallback requested, if any.
    """

    thrust_demand_n: float
    attitude_rad: tuple[float, float, float]
    arrival: bool = False
    violations: tuple[EnvelopeViolation, ...] = ()
    fallback: FallbackAction = FallbackAction.NONE


class FlightController:
    """Feedback + Known Wind feedforward controller."""

    SEA_LEVEL_GRAVITY_MPS2 = 9.80665
    EPSILON = 1e-9

    def __init__(self, tuning: ControllerTuning) -> None:
        self._tuning = tuning

    def decide(
        self,
        rigid_body_state: RigidBodyState,
        guidance_target: GuidanceTarget | None,
        known_wind: WindVector,
        observability: Observability,
        envelope: FlightEnvelope,
        battery_endgame_stage: BatteryEndgameStage,
        sim_time_s: float,
    ) -> ControllerOutput:
        """One control decision, with fallbacks overriding navigation."""
        if battery_endgame_stage is BatteryEndgameStage.DEPLETED:
            return ControllerOutput(
                thrust_demand_n=0.0,
                attitude_rad=rigid_body_state.orientation_rad,
            )

        if observability.is_degraded(Observable.POSITION, sim_time_s):
            return ControllerOutput(
                thrust_demand_n=self._weight_n(envelope),
                attitude_rad=rigid_body_state.orientation_rad,
                fallback=FallbackAction.ATTITUDE_HOLD,
            )

        return self._pursue(rigid_body_state, guidance_target, known_wind, envelope)

    def _pursue(
        self,
        rigid_body_state: RigidBodyState,
        guidance_target: GuidanceTarget | None,
        known_wind: WindVector,
        envelope: FlightEnvelope,
    ) -> ControllerOutput:
        """Compute thrust and attitude toward the target."""

        weight_n = self._weight_n(envelope)

        if guidance_target is None:
            # if not target , the thrust is drone's weight
            return ControllerOutput(
                thrust_demand_n=weight_n,
                attitude_rad=(0.0, 0.0, rigid_body_state.orientation_rad[2]),
            )

        displacement = rigid_body_state.position.displacement_to(
            guidance_target.position
        )

        desired_velocity = self._desired_velocity(
            displacement, guidance_target.commanded_speed_mps
        )

        acceleration = self._feedback_acceleration(desired_velocity, rigid_body_state)

        feedforward = self._wind_feedforward_force(
            desired_velocity, known_wind, envelope.drag_coefficient
        )

        force = self._required_force(acceleration, feedforward, envelope, weight_n)

        thrust_demand = math.sqrt(sum(component * component for component in force))

        yaw_rad = self._yaw_toward(displacement, rigid_body_state.orientation_rad[2])

        attitude = self._attitude_for((force[0], force[1], thrust_demand), yaw_rad)

        violations = envelope.check(
            demanded_thrust_n=thrust_demand,
            demanded_climb_rate_mps=desired_velocity[2],
            demanded_horizontal_speed_mps=math.hypot(
                desired_velocity[0], desired_velocity[1]
            ),
        )
        return ControllerOutput(
            thrust_demand_n=thrust_demand,
            attitude_rad=attitude,
            violations=violations,
        )

    def _weight_n(self, envelope: FlightEnvelope) -> float:
        """Aircraft weight [N]."""
        return envelope.mass_kg * self.SEA_LEVEL_GRAVITY_MPS2

    def _approach_speed(self, distance_m: float, commanded_speed_mps: float) -> float:
        """Commanded speed, reduced near the target by the speed gain."""
        return min(commanded_speed_mps, distance_m * self._tuning.speed_gain)

    def _desired_velocity(
        self, displacement: LocalVelocity, commanded_speed_mps: float
    ) -> Vector3:
        """Velocity (north, east, up) pointing at the target."""
        distance_m = math.sqrt(
            displacement.x_north_mps**2
            + displacement.y_east_mps**2
            + displacement.z_up_mps**2
        )
        if distance_m < self.EPSILON:
            return (0.0, 0.0, 0.0)
        speed = self._approach_speed(distance_m, commanded_speed_mps)
        scale = speed / distance_m
        return (
            scale * displacement.x_north_mps,
            scale * displacement.y_east_mps,
            scale * displacement.z_up_mps,
        )

    def _feedback_acceleration(
        self, desired_velocity: Vector3, state: RigidBodyState
    ) -> Vector3:
        """Acceleration (north, east, up) proportional to the velocity error."""
        speed_gain = self._tuning.speed_gain
        vertical_gain = self._tuning.vertical_gain
        return (
            speed_gain * (desired_velocity[0] - state.velocity.x_north_mps),
            speed_gain * (desired_velocity[1] - state.velocity.y_east_mps),
            vertical_gain * (desired_velocity[2] - state.velocity.z_up_mps),
        )

    def _wind_feedforward_force(
        self,
        desired_velocity: Vector3,
        known_wind: WindVector,
        drag_coefficient: float,
    ) -> Vector3:
        """Force (north, east, up) cancelling the expected drag."""
        air_relative = (
            desired_velocity[0] - known_wind.x_north_mps,
            desired_velocity[1] - known_wind.y_east_mps,
            desired_velocity[2] - known_wind.z_up_mps,
        )
        return (
            drag_coefficient * abs(air_relative[0]) * air_relative[0],
            drag_coefficient * abs(air_relative[1]) * air_relative[1],
            drag_coefficient * abs(air_relative[2]) * air_relative[2],
        )

    def _required_force(
        self,
        acceleration: Vector3,
        feedforward: Vector3,
        envelope: FlightEnvelope,
        weight_n: float,
    ) -> Vector3:
        """Force (north, east, up) from mass times acceleration, feedforward and weight."""
        mass_kg = envelope.mass_kg
        return (
            mass_kg * acceleration[0] + feedforward[0],
            mass_kg * acceleration[1] + feedforward[1],
            weight_n + mass_kg * acceleration[2] + feedforward[2],
        )

    def _yaw_toward(self, displacement, current_yaw_rad: float) -> float:
        """Yaw facing the target, or the current yaw when directly above or below."""
        if math.hypot(displacement.x_north_mps, displacement.y_east_mps) > self.EPSILON:
            return math.atan2(displacement.y_east_mps, displacement.x_north_mps)
        return current_yaw_rad

    def _attitude_for(self, thrust_vector_n: Vector3, yaw_rad: float) -> Vector3:
        """Small-angle (roll, pitch, yaw) aligning thrust with the vector."""
        f_north, f_east, f_total = thrust_vector_n
        thrust = max(f_total, self.EPSILON)
        cos_yaw, sin_yaw = math.cos(yaw_rad), math.sin(yaw_rad)
        hx = (f_north * cos_yaw + f_east * sin_yaw) / thrust
        hy = (-f_north * sin_yaw + f_east * cos_yaw) / thrust
        pitch_rad = math.asin(min(1.0, max(-1.0, hx)))
        roll_rad = math.asin(min(1.0, max(-1.0, -hy)))
        return (roll_rad, pitch_rad, yaw_rad)
