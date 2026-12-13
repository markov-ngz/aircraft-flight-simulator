import time
from argparse import Namespace
from collections.abc import Callable, Iterable
from pathlib import Path

from aircraft_flight_simulator.application.ports import (
    AircraftLoader,
    AircraftRepository,
    FlightPlanLoader,
    FlightPlanRepository,
    OutputObserver,
    SimulationScenarioLoader,
)
from aircraft_flight_simulator.application.use_cases import RunSimulationUsecase
from aircraft_flight_simulator.application.use_cases.run_simulation import RunSettings
from aircraft_flight_simulator.cli.exceptions import CLIError
from aircraft_flight_simulator.infrastructure.loader_adapter import (
    YamlAircraftLoader,
    YamlFlightPlanLoader,
    YamlSimulationScenarioLoader,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.exceptions import (
    CatalogError,
)
from aircraft_flight_simulator.infrastructure.output_adapter.registry import (
    OutputObserverRegistry,
)
from aircraft_flight_simulator.infrastructure.repository import (
    InMemoryAircraftRepository,
    InMemoryFlightPlanRepository,
)


class RunSimulationUseCaseBuilder:
    """Wires the composition of one CLI `run` invocation."""

    @classmethod
    def from_options(cls, options: Namespace) -> RunSimulationUsecase:
        """Compose the run from CLI options: catalog adapters + observers."""
        if options.catalog is None:
            raise CLIError(
                "A catalog is required: pass --catalog PATH (the YAML catalog "
                "of aircrafts, flight plans and simulation scenarios)"
            )
        catalog_path = Path(options.catalog)
        if not catalog_path.exists():
            raise CLIError(f"Catalog '{catalog_path}' does not exist")

        observers: list[OutputObserver] = []
        if options.output_adapter is not None:
            observers.append(
                OutputObserverRegistry.create(
                    options.output_adapter, options.output_args
                )
            )
        if options.verbose and "debug" != options.output_adapter:
            observers.append(OutputObserverRegistry.create("debug", None))

        try:
            return cls._build(
                simulation_scenario_loader=YamlSimulationScenarioLoader(catalog_path),
                flight_plan_loader=YamlFlightPlanLoader(catalog_path),
                aircraft_loader=YamlAircraftLoader(catalog_path),
                run_settings=cls._build_run_settings(options),
                observers=observers,
                pacing_sleep=time.sleep if options.realtime else None,
            )
        except CatalogError as exc:
            raise CLIError(str(exc)) from None

    @staticmethod
    def _build_run_settings(options: Namespace) -> RunSettings:
        """Run settings from the CLI options (pacing + watchdog)."""
        return RunSettings(
            step_dt=options.step_dt,
            realtime=options.realtime,
            realtime_speed_ratio=options.realtime_speed_ratio,
            watchdog_duration_s=options.max_steps * options.step_dt,
        )

    @staticmethod
    def _build(
        *,
        simulation_scenario_loader: SimulationScenarioLoader,
        flight_plan_loader: FlightPlanLoader,
        aircraft_loader: AircraftLoader,
        run_settings: RunSettings,
        observers: Iterable[OutputObserver] = (),
        pacing_sleep: Callable[[float], None] | None = None,
    ) -> RunSimulationUsecase:
        """Wire the use case from implementations of the application ports."""
        flight_plan_repository: FlightPlanRepository = (
            InMemoryFlightPlanRepository.from_list(flight_plan_loader.load())
        )
        aircraft_repository: AircraftRepository = InMemoryAircraftRepository.from_list(
            aircraft_loader.load()
        )
        return RunSimulationUsecase(
            simulation_scenario_loader=simulation_scenario_loader,
            flight_plan_repository=flight_plan_repository,
            aircraft_repository=aircraft_repository,
            run_settings=run_settings,
            observers=observers,
            pacing_sleep=pacing_sleep,
        )
