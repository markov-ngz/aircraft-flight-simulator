from typing import Protocol

from aircraft_flight_simulator.application.scenario.simulation_scenario import (
    SimulationScenario,
)
from aircraft_flight_simulator.application.telemetry.telemetry_sample import (
    TelemetrySample,
)
from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan
from aircraft_flight_simulator.domain.simulation.run_lifecycle import RunLifecycle


class OutputObserver(Protocol):
    """TelemetrySample-driven observer: one notification per tick.

    ``on_run_start`` anchors the run for the adapter: it carries the
    scenario (Vehicle Identity) and the Flight Plan (the Origin) the
    adapter needs to project Local Positions back to geodetic at
    emission. Output adapters flatten each sample into their frames
    (CSV, debug, MAVLink/tlog), applying any NED and sign conversions
    at the boundary.
    """

    def on_run_start(
        self, scenario: SimulationScenario, flight_plan: FlightPlan
    ) -> None: ...

    def on_telemetry_sample(self, sample: TelemetrySample) -> None: ...

    def on_run_end(self, run_lifecycle: RunLifecycle) -> None: ...


__all__ = ["OutputObserver", "TelemetrySample"]
