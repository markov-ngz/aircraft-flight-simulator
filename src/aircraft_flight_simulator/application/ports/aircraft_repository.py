from dataclasses import dataclass
from typing import Protocol

from aircraft_flight_simulator.application.scenario.simulation_scenario import (
    VehicleIdentity,
)
from aircraft_flight_simulator.domain.dynamics.aircraft import Aircraft
from aircraft_flight_simulator.domain.powertrain.powertrain import Powertrain


@dataclass(frozen=True, slots=True)
class AircraftPowertrain:
    """One catalog aircraft: the airframe, its powertrain, its identity."""

    name: str
    aircraft: Aircraft
    powertrain: Powertrain
    vehicle_identity: VehicleIdentity


class AircraftRepository(Protocol):
    """Catalog lookup of aircraft by name."""

    def find_all(self) -> list[AircraftPowertrain]: ...

    def find_by_name(self, aircraft_name: str) -> AircraftPowertrain: ...
