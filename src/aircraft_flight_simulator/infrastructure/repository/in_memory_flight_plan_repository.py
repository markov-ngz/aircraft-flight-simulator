from aircraft_flight_simulator.application.ports import FlightPlanRepository
from aircraft_flight_simulator.domain.exceptions import EntityNotFoundError
from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan


class InMemoryFlightPlanRepository(FlightPlanRepository):
    def __init__(self, flight_plans: dict[str, FlightPlan] | None = None) -> None:
        self._flight_plans: dict[str, FlightPlan] = (
            dict(flight_plans) if flight_plans else {}
        )

    @classmethod
    def from_list(
        cls, flight_plans: list[tuple[str, FlightPlan]]
    ) -> "InMemoryFlightPlanRepository":
        return cls(dict(flight_plans))

    def find_all(self) -> list[FlightPlan]:
        return list(self._flight_plans.values())

    def find_by_name(self, flight_plan_name: str) -> FlightPlan:
        try:
            return self._flight_plans[flight_plan_name]
        except KeyError:
            raise EntityNotFoundError(
                f"Flight plan '{flight_plan_name}' was not found in the catalog"
            ) from None
