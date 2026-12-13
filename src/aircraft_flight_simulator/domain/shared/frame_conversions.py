import math

from aircraft_flight_simulator.domain.shared.frames import LocalPosition, WindVector

_MEAN_EARTH_RADIUS_M = 6371008.8


class FrameConversion:
    @staticmethod
    def ned_wind_to_up_positive(
        north_mps: float, east_mps: float, down_mps: float
    ) -> WindVector:
        """Flip an authored NED wind vector to the Up-positive Local Frame.

        NED down-positive → Local up-positive: the vertical component
        changes sign; the horizontal components are untouched.
        """
        return WindVector(
            x_north_mps=north_mps,
            y_east_mps=east_mps,
            z_up_mps=-down_mps,
        )

    @staticmethod
    def geodetic_to_local(
        origin_latitude_deg: float,
        origin_longitude_deg: float,
        origin_altitude_amsl_m: float,
        latitude_deg: float,
        longitude_deg: float,
        altitude_amsl_m: float,
    ) -> LocalPosition:
        """Project a geodetic position into the Local Frame at the Origin.

        Performed once, in the loader. Relative Altitude is
        the height above the Origin.
        """
        origin_latitude_rad = math.radians(origin_latitude_deg)
        delta_latitude_rad = math.radians(latitude_deg - origin_latitude_deg)
        delta_longitude_rad = math.radians(longitude_deg - origin_longitude_deg)
        return LocalPosition(
            x_north_m=_MEAN_EARTH_RADIUS_M * delta_latitude_rad,
            y_east_m=_MEAN_EARTH_RADIUS_M
            * math.cos(origin_latitude_rad)
            * delta_longitude_rad,
            z_up_m=altitude_amsl_m - origin_altitude_amsl_m,
        )

    @staticmethod
    def local_to_geodetic(
        origin_latitude_deg: float,
        origin_longitude_deg: float,
        origin_altitude_amsl_m: float,
        position: LocalPosition,
    ) -> tuple[float, float, float]:
        """Project a Local Position back to geodetic (latitude/longitude
        degrees and altitude above mean sea level [m]) — the telemetry
        boundary projection.

        The exact inverse of :func:`geodetic_to_local`.
        """
        latitude_deg = origin_latitude_deg + math.degrees(
            position.x_north_m / _MEAN_EARTH_RADIUS_M
        )
        longitude_deg = origin_longitude_deg + math.degrees(
            position.y_east_m
            / (_MEAN_EARTH_RADIUS_M * math.cos(math.radians(origin_latitude_deg)))
        )
        altitude_amsl_m = origin_altitude_amsl_m + position.z_up_m
        return latitude_deg, longitude_deg, altitude_amsl_m
