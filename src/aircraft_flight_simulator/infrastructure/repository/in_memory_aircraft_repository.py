from aircraft_flight_simulator.application.ports import (
    AircraftPowertrain,
    AircraftRepository,
)
from aircraft_flight_simulator.domain.exceptions import EntityNotFoundError


class InMemoryAircraftRepository(AircraftRepository):
    def __init__(self, aircraft: dict[str, AircraftPowertrain] | None = None) -> None:
        self._aircraft: dict[str, AircraftPowertrain] = (
            dict(aircraft) if aircraft else {}
        )

    @classmethod
    def from_list(
        cls, aircraft: list[AircraftPowertrain]
    ) -> "InMemoryAircraftRepository":
        return cls({entry.name: entry for entry in aircraft})

    def find_all(self) -> list[AircraftPowertrain]:
        return list(self._aircraft.values())

    def find_by_name(self, aircraft_name: str) -> AircraftPowertrain:
        try:
            return self._aircraft[aircraft_name]
        except KeyError:
            raise EntityNotFoundError(
                f"Aircraft '{aircraft_name}' was not found in the catalog"
            ) from None
