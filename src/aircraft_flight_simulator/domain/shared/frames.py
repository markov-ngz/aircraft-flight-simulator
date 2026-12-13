import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LocalPosition:
    """Position in the scenario's Local Frame around the Origin [m].

    The canonical domain position type: x=North, y=East, z=Up.
    Relative Altitude is simply the z coordinate.
    """

    x_north_m: float
    y_east_m: float
    z_up_m: float

    def displacement_to(self, other: "LocalPosition") -> "LocalVelocity":
        """Position offset from ``self`` to ``other``, expressed in the Local Frame [m]."""
        return LocalVelocity(
            other.x_north_m - self.x_north_m,
            other.y_east_m - self.y_east_m,
            other.z_up_m - self.z_up_m,
        )

    def distance_to(self, other: "LocalPosition") -> float:
        """Straight-line distance to ``other`` [m]."""
        return math.dist(
            (self.x_north_m, self.y_east_m, self.z_up_m),
            (other.x_north_m, other.y_east_m, other.z_up_m),
        )

    def horizontal_distance_to(self, other: "LocalPosition") -> float:
        """North/East ground distance to ``other`` [m]."""
        return math.hypot(
            other.x_north_m - self.x_north_m, other.y_east_m - self.y_east_m
        )

    def translated_by(self, offset: "LocalVelocity") -> "LocalPosition":
        """New position obtained by applying a Local Frame displacement [m]."""
        return LocalPosition(
            self.x_north_m + offset.x_north_mps,
            self.y_east_m + offset.y_east_mps,
            self.z_up_m + offset.z_up_mps,
        )

    @property
    def relative_altitude_m(self) -> float:
        """Height above the Origin [m] — the z coordinate."""
        return self.z_up_m


@dataclass(frozen=True, slots=True)
class LocalVelocity:
    """Linear velocity in the Local Frame [m/s]: climb rate is a positive z."""

    x_north_mps: float
    y_east_mps: float
    z_up_mps: float

    @property
    def speed_mps(self) -> float:
        """Speed magnitude [m/s]."""
        return math.sqrt(self.x_north_mps**2 + self.y_east_mps**2 + self.z_up_mps**2)

    @property
    def horizontal_speed_mps(self) -> float:
        """Ground speed (North/East magnitude) [m/s]."""
        return math.hypot(self.x_north_mps, self.y_east_mps)

    def scaled(self, factor: float) -> "LocalVelocity":
        """Velocity scaled by ``factor`` (e.g. a time step)."""
        return LocalVelocity(
            self.x_north_mps * factor,
            self.y_east_mps * factor,
            self.z_up_mps * factor,
        )

    def __add__(self, other: "LocalVelocity") -> "LocalVelocity":
        if not isinstance(other, LocalVelocity):
            return NotImplemented
        return LocalVelocity(
            self.x_north_mps + other.x_north_mps,
            self.y_east_mps + other.y_east_mps,
            self.z_up_mps + other.z_up_mps,
        )

    def __sub__(self, other: "LocalVelocity") -> "LocalVelocity":
        if not isinstance(other, LocalVelocity):
            return NotImplemented
        return LocalVelocity(
            self.x_north_mps - other.x_north_mps,
            self.y_east_mps - other.y_east_mps,
            self.z_up_mps - other.z_up_mps,
        )


@dataclass(frozen=True, slots=True)
class WindVector:
    """Actual Wind velocity in the Local Frame [m/s].

    The wind the atmosphere truly exerts on the airframe.
    Positive z means the air mass moves upward (Up-positive convention).
    """

    x_north_mps: float
    y_east_mps: float
    z_up_mps: float

    def __add__(self, other: "WindVector") -> "WindVector":
        if not isinstance(other, WindVector):
            return NotImplemented
        return WindVector(
            self.x_north_mps + other.x_north_mps,
            self.y_east_mps + other.y_east_mps,
            self.z_up_mps + other.z_up_mps,
        )

    def relative_velocity(self, ground_velocity: LocalVelocity) -> LocalVelocity:
        """Velocity of the airframe relative to the moving air.

        ``result = ground_velocity - wind`` in the Local Frame; this is the
        velocity drag acts against (drag from Actual Wind).
        """
        return LocalVelocity(
            ground_velocity.x_north_mps - self.x_north_mps,
            ground_velocity.y_east_mps - self.y_east_mps,
            ground_velocity.z_up_mps - self.z_up_mps,
        )
