from pathlib import Path

from aircraft_flight_simulator.application.ports.loader_port import FlightPlanLoader
from aircraft_flight_simulator.domain.navigation.flight_plan import (
    FlightPlan,
    Origin,
    Waypoint,
)
from aircraft_flight_simulator.domain.shared.frame_conversions import (
    FrameConversion,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.catalog_loader import (
    CatalogLoader,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.schemas.flight_plan import (
    FlightPlanSchema,
)


class YamlFlightPlanLoader(FlightPlanLoader):
    """Load the flight plan catalog as (name, FlightPlan) pairs.

    A Flight Plan carries no name (pure navigation data), so the
    catalog name travels alongside it for the repository lookup.
    """

    def __init__(self, catalog_path: Path):
        self.catalog_path = Path(catalog_path)

    def load(self) -> list[tuple[str, FlightPlan]]:
        catalog_schema = CatalogLoader.load(self.catalog_path)
        return [
            (plan_schema.name, self._map_to_domain(plan_schema))
            for plan_schema in catalog_schema.flight_plans
        ]

    def _map_to_domain(self, plan_schema: FlightPlanSchema) -> FlightPlan:
        origin = Origin(
            latitude_deg=plan_schema.origin.lat,
            longitude_deg=plan_schema.origin.lon,
            altitude_amsl_m=plan_schema.origin.altitude_amsl,
        )
        waypoints = tuple(
            Waypoint(
                position=FrameConversion.geodetic_to_local(
                    origin.latitude_deg,
                    origin.longitude_deg,
                    origin.altitude_amsl_m,
                    waypoint.lat,
                    waypoint.lon,
                    waypoint.altitude_amsl,
                ),
                commanded_speed_mps=waypoint.commanded_speed_mps,
                tolerance_radius_m=waypoint.tolerance_radius_m,
                hold_time_s=waypoint.hold_time_s,
            )
            for waypoint in plan_schema.waypoints
        )
        return FlightPlan(origin=origin, waypoints=waypoints)
