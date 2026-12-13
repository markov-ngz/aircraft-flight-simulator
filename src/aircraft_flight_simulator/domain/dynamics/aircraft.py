from dataclasses import dataclass

from aircraft_flight_simulator.domain.dynamics.drag import CubeDrag


@dataclass(frozen=True, slots=True)
class Aircraft:
    """The airframe: mass properties and the drag model (cube approximation).

    Attributes:
        mass_kg: Total mass [kg].
        drag: The aerodynamic drag model.
    """

    mass_kg: float
    drag: CubeDrag

    def __post_init__(self) -> None:
        if self.mass_kg <= 0.0:
            raise ValueError(f"Aircraft mass must be > 0, got {self.mass_kg}")
