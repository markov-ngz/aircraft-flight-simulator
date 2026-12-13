from dataclasses import dataclass, replace

from aircraft_flight_simulator.domain.shared.frames import LocalPosition, LocalVelocity


@dataclass(frozen=True, slots=True)
class RigidBodyState:
    """The true rigid-body state in the Local Frame.

    Attributes:
        position: Local Position around the Origin [m] (x=North, y=East, z=Up).
        velocity: Actual Velocity in the Local Frame [m/s] (climb = positive z).
        orientation_rad: Orientation as Euler angles [rad] (roll, pitch, yaw),
            the attitude commanded against and integrated by dynamics.
        angular_velocity_radps: Angular velocity [rad/s] about the same
            three axes (roll rate, pitch rate, yaw rate).
    """

    position: LocalPosition
    velocity: LocalVelocity
    orientation_rad: tuple[float, float, float] = (0.0, 0.0, 0.0)
    angular_velocity_radps: tuple[float, float, float] = (0.0, 0.0, 0.0)

    @classmethod
    def at_rest(cls, position: LocalPosition) -> "RigidBodyState":
        """Rigid-body state of an aircraft parked at ``position``"""
        return cls(position=position, velocity=LocalVelocity(0.0, 0.0, 0.0))

    def with_position(self, position: LocalPosition) -> "RigidBodyState":
        """Copy with a new Local Position (e.g. after integrating velocity)."""
        return replace(self, position=position)

    def with_velocity(self, velocity: LocalVelocity) -> "RigidBodyState":
        """Copy with a new Actual Velocity (e.g. after integrating forces)."""
        return replace(self, velocity=velocity)

    def with_attitude(
        self,
        orientation_rad: tuple[float, float, float],
        angular_velocity_radps: tuple[float, float, float],
    ) -> "RigidBodyState":
        """Copy with a new orientation and angular velocity."""
        return replace(
            self,
            orientation_rad=orientation_rad,
            angular_velocity_radps=angular_velocity_radps,
        )
