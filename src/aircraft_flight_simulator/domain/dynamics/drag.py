from dataclasses import dataclass

from aircraft_flight_simulator.domain.shared.frames import LocalVelocity

ForceNewton = tuple[float, float, float]


@dataclass(frozen=True, slots=True)
class CubeDrag:
    """The aircraft's drag model: cube drag with drag area ``Cd * A`` [m²].

    Part of the Aircraft value object (mass properties live with it;
    identity and powertrain do not).
    """

    drag_area_m2: float

    def __post_init__(self) -> None:
        if self.drag_area_m2 < 0.0:
            raise ValueError(f"Drag area must be >= 0, got {self.drag_area_m2}")

    def drag_force(
        self, air_relative_velocity: LocalVelocity, air_density_kg_m3: float
    ) -> ForceNewton:
        """Drag force [N] in the Local Frame from air-relative motion.

        ``air_relative_velocity`` is the velocity of the airframe
        relative to the moving air (ground velocity minus Actual Wind).
        Zero air-relative motion produces zero drag.
        """
        speed_mps = air_relative_velocity.speed_mps
        if speed_mps == 0.0 or air_density_kg_m3 <= 0.0 or self.drag_area_m2 == 0.0:
            return (0.0, 0.0, 0.0)
        k = 0.5 * air_density_kg_m3 * self.drag_area_m2
        factor = k * speed_mps
        return (
            -factor * air_relative_velocity.x_north_mps,
            -factor * air_relative_velocity.y_east_mps,
            -factor * air_relative_velocity.z_up_mps,
        )
