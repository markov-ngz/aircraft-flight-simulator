from typing import Protocol

from aircraft_flight_simulator.application.ports.aircraft_repository import (
    AircraftPowertrain,
)
from aircraft_flight_simulator.application.scenario.simulation_scenario import (
    SimulationScenario,
)
from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan


class AircraftLoader(Protocol):
    """Load the aircraft catalog: Aircraft + Powertrain composites."""

    def load(self) -> list[AircraftPowertrain]: ...


class FlightPlanLoader(Protocol):
    """Load the flight plan catalog (Local Frame, already projected).

    A catalog entry pairs the plan's name with the plan value: the
    Flight Plan itself is pure navigation data and carries no name, so
    the name travels alongside it.
    """

    def load(self) -> list[tuple[str, FlightPlan]]: ...


class SimulationScenarioLoader(Protocol):
    """Load the named Simulation Scenarios of the catalog."""

    def load(self) -> list[SimulationScenario]: ...
