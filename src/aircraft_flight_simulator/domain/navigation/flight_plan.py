import math
from dataclasses import dataclass

from aircraft_flight_simulator.domain.shared.frames import LocalPosition


@dataclass(frozen=True, slots=True)
class Origin:
    """The Geodetic Position takeoff point: local-frame datum,
    Relative Altitude baseline, and Return-to-Origin target.

    A boundary bookkeeping value: authored in YAML and emitted in
    telemetry, converted once into local coordinates. Never used for
    distance computation in the domain.

    Attributes:
        latitude_deg: WGS-84 latitude [deg].
        longitude_deg: WGS-84 longitude [deg].
        altitude_amsl_m: Altitude above mean sea level [m]; local z = 0.
    """

    latitude_deg: float
    longitude_deg: float
    altitude_amsl_m: float

    def to_local_position(
        self,
        geodetic_latitude_deg: float,
        geodetic_longitude_deg: float,
        altitude_amsl_m: float,
    ) -> LocalPosition:
        """Project a Geodetic Position into the Local Frame around this Origin.

        Boundary projection: the single place a geodetic authored
        waypoint becomes a Local Position. Small-angle flat-earth around
        the datum — sufficient at mission scale (< 10 km).
        """
        meters_per_deg_lat = 111_320.0
        meters_per_deg_lon = 111_320.0 * math.cos(math.radians(self.latitude_deg))
        return LocalPosition(
            x_north_m=(geodetic_latitude_deg - self.latitude_deg) * meters_per_deg_lat,
            y_east_m=(geodetic_longitude_deg - self.longitude_deg) * meters_per_deg_lon,
            z_up_m=altitude_amsl_m - self.altitude_amsl_m,
        )


@dataclass(frozen=True, slots=True)
class Waypoint:
    """A navigation goal in the flight plan.

    Attributes:
        position: Local Position around the Origin [m] (authored
            geodetically, projected at the boundary).
        commanded_speed: Commanded Speed on approach [m/s].
        tolerance_radius_m: Tolerance radius [m]; a structural invariant
            of a Waypoint (> 0). Arrival is declared by the flight
            controller when within tolerance below the hover threshold —
            never by a distance comparison here.
        hold_time_s: Planned Hold duration after Arrival [s].
    """

    position: LocalPosition
    commanded_speed_mps: float
    tolerance_radius_m: float
    hold_time_s: float = 0.0

    def __post_init__(self) -> None:
        if self.tolerance_radius_m <= 0.0:
            raise ValueError(
                f"Waypoint tolerance radius must be > 0, got {self.tolerance_radius_m}"
            )


@dataclass(frozen=True, slots=True)
class FlightPlan:
    """Pure navigation data: the Origin and the ordered waypoints.

    No environment, no aircraft, no events.
    """

    origin: Origin
    waypoints: tuple[Waypoint, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "waypoints", tuple(self.waypoints))

    @property
    def is_empty(self) -> bool:
        """True if the plan has no waypoints (nothing to navigate)."""
        return len(self.waypoints) == 0

    def waypoint_after(self, waypoint: Waypoint) -> Waypoint | None:
        """The next waypoint in order after ``waypoint``, or None at the end.

        Raises:
            ValueError: If ``waypoint`` is not part of this plan.
        """
        for index, candidate in enumerate(self.waypoints):
            if candidate == waypoint:
                if index + 1 < len(self.waypoints):
                    return self.waypoints[index + 1]
                return None
        raise ValueError("Waypoint not in this flight plan")
