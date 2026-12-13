from aircraft_flight_simulator.domain.dynamics.rigid_body_state import RigidBodyState
from aircraft_flight_simulator.domain.shared.frames import LocalPosition, LocalVelocity

ForceNewton = tuple[float, float, float]


SEA_LEVEL_GRAVITY_MPS2 = 9.80665


class Integrator:
    @staticmethod
    def _gravity_force(mass_kg: float) -> ForceNewton:
        """Gravity force [N] in the Local Frame (down is negative z)."""
        return (0.0, 0.0, -mass_kg * SEA_LEVEL_GRAVITY_MPS2)

    @classmethod
    def integrate(
        cls,
        rigid_body_state: RigidBodyState,
        mass_kg: float,
        thrust_force_n: ForceNewton,
        drag_force_n: ForceNewton,
        dt: float,
        controlled_descent_threshold_mps: float,
    ) -> RigidBodyState:
        """Integrate forces (thrust + drag + gravity) over ``dt`` [s].

        Semi-implicit Euler: velocity first, then position with the updated
        velocity. Attitude is carried unchanged — the ideal autopilot
        tracks the attitude setpoint near-instantaneously, so
        orientation comes from the controller's command, not from torque
        integration.

        On contact with the Ground plane (local z = 0) the descent rate at
        contact classifies Touchdown vs Impact; the velocity is zeroed and
        altitude clamped to >= 0. An aircraft already resting on the Ground
        stays resting without a new contact event.
        """
        if mass_kg <= 0.0:
            raise ValueError(f"Mass must be > 0, got {mass_kg}")
        if dt <= 0.0:
            raise ValueError(f"dt must be > 0, got {dt}")
        if controlled_descent_threshold_mps < 0.0:
            raise ValueError(
                f"Controlled-descent threshold must be >= 0, got {controlled_descent_threshold_mps}"
            )

        gravity_n = cls._gravity_force(mass_kg)
        net_force_n = tuple(
            a + b + c
            for a, b, c in zip(thrust_force_n, drag_force_n, gravity_n, strict=True)
        )

        acceleration_mps2 = tuple(component / mass_kg for component in net_force_n)

        new_velocity = LocalVelocity(
            rigid_body_state.velocity.x_north_mps + acceleration_mps2[0] * dt,
            rigid_body_state.velocity.y_east_mps + acceleration_mps2[1] * dt,
            rigid_body_state.velocity.z_up_mps + acceleration_mps2[2] * dt,
        )
        new_position = LocalPosition(
            rigid_body_state.position.x_north_m + new_velocity.x_north_mps * dt,
            rigid_body_state.position.y_east_m + new_velocity.y_east_mps * dt,
            rigid_body_state.position.z_up_m + new_velocity.z_up_mps * dt,
        )

        return rigid_body_state.with_position(new_position).with_velocity(new_velocity)
