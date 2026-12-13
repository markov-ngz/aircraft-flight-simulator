import logging
from dataclasses import dataclass

from aircraft_flight_simulator.application.use_cases import RunSimulationUsecase
from aircraft_flight_simulator.cli.command import Command

logger = logging.getLogger(__name__)


@dataclass
class RunCommand(Command):
    """Execute the named Simulation Scenario (or all of them) end to end."""

    use_case: RunSimulationUsecase
    simulation_scenario: str | None = None

    def execute(self) -> None:
        results = self.use_case.execute(self.simulation_scenario)
        for result in results:
            logger.info(
                "Scenario '%s' -> %s (%s)",
                result.scenario_name,
                result.run_lifecycle.state.value,
                result.run_lifecycle.reason or "mission achieved",
            )

    def validate(self):
        pass
