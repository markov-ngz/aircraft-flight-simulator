from typing import Protocol

from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan


class FlightPlanRepository(Protocol):
    """Catalog lookup of flight plans by name."""

    def find_all(self) -> list[FlightPlan]: ...

    def find_by_name(self, flight_plan_name: str) -> FlightPlan: ...
