import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from aircraft_flight_simulator.application.ports import (
    AircraftPowertrain,
    AircraftRepository,
    FlightPlanRepository,
    OutputObserver,
    SimulationScenarioLoader,
)
from aircraft_flight_simulator.application.scenario.simulation_scenario import (
    SimulationScenario,
    VehicleIdentity,
)
from aircraft_flight_simulator.application.telemetry.telemetry_sample import (
    TelemetrySample,
    compose_telemetry_sample,
)
from aircraft_flight_simulator.domain.control.flight_controller import FlightController
from aircraft_flight_simulator.domain.environment.atmosphere import Atmosphere
from aircraft_flight_simulator.domain.environment.environment import Environment
from aircraft_flight_simulator.domain.exceptions import EntityNotFoundError
from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan
from aircraft_flight_simulator.domain.simulation.clock import SimulationClock
from aircraft_flight_simulator.domain.simulation.flight_simulation import (
    FlightSimulation,
    SimulationTick,
)
from aircraft_flight_simulator.domain.simulation.run_lifecycle import RunLifecycle

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SimulationRunResult:
    """The terminal outcome of one executed Simulation Scenario."""

    scenario_name: str
    run_lifecycle: RunLifecycle
    tick_count: int


@dataclass(frozen=True, slots=True)
class RunSettings:
    """Execution settings shared by every scenario run of a use-case call.

    Attributes:
        step_dt: The fixed simulation time step [s] — the tick of the
            Simulation Clock.
        realtime: Pace the run to wall-clock time (telemetry streaming)
            instead of executing as fast as possible.
        realtime_speed_ratio: Wall-clock speed multiplier when pacing
            (1.0 = real time).
        watchdog_duration_s: Max duration of a run [s]; expiry aborts
            the run with a reason — a run never ends in a silent loop
            end.
    """

    step_dt: float = 0.1
    realtime: bool = False
    realtime_speed_ratio: float = 1.0
    watchdog_duration_s: float = 600.0

    def __post_init__(self) -> None:
        if self.step_dt <= 0.0:
            raise ValueError(f"Step dt must be > 0, got {self.step_dt}")
        if self.watchdog_duration_s <= 0.0:
            raise ValueError(
                f"Watchdog duration must be > 0, got {self.watchdog_duration_s}"
            )
        if self.realtime and self.realtime_speed_ratio <= 0.0:
            raise ValueError(
                f"Realtime speed ratio must be > 0, got {self.realtime_speed_ratio}"
            )


class RunSimulationUsecase:
    """Load → compose the scenario → run to a terminal outcome."""

    def __init__(
        self,
        *,
        simulation_scenario_loader: SimulationScenarioLoader,
        flight_plan_repository: FlightPlanRepository,
        aircraft_repository: AircraftRepository,
        run_settings: RunSettings,
        observers: Iterable[OutputObserver] = (),
        pacing_sleep: Callable[[float], None] | None = None,
    ) -> None:
        """Initialize the simulation runner.

        Args:
            simulation_scenario_loader: Loads the available simulation scenarios.
            flight_plan_repository: Resolves flight plans referenced by scenarios.
            aircraft_repository: Resolves aircraft and powertrain definitions.
            run_settings: Execution settings shared by all runs.
            observers: Receivers of run lifecycle and telemetry notifications.
            pacing_sleep: Blocking wait function used to pace execution against
                wall-clock time. Receives the duration to wait in seconds.
                Defaults to no pacing when not provided.
        """

        self._simulation_scenario_loader = simulation_scenario_loader
        self._flight_plan_repository = flight_plan_repository
        self._aircraft_repository = aircraft_repository
        self._run_settings = run_settings
        self._observers = tuple(observers)
        self._pacing_sleep = pacing_sleep

    def execute(
        self, specific_simulation_scenario: str | None = None
    ) -> list[SimulationRunResult]:
        """Run the named scenario (or every scenario) to its terminal outcome."""
        scenarios = self._simulation_scenario_loader.load()
        if not scenarios:
            raise ValueError("No simulation scenario could be found; check the catalog")

        if specific_simulation_scenario is not None:
            self._check_scenario_exists(specific_simulation_scenario, scenarios)

        results: list[SimulationRunResult] = []
        for scenario in scenarios:
            if (
                specific_simulation_scenario is not None
                and scenario.name != specific_simulation_scenario
            ):
                continue
            results.append(self._run_scenario(scenario))
        return results

    def _check_scenario_exists(
        self, scenario_name: str, scenarios: list[SimulationScenario]
    ) -> None:
        if scenario_name not in [scenario.name for scenario in scenarios]:
            raise EntityNotFoundError(
                f"Simulation scenario '{scenario_name}' was not found in the catalog"
            )

    def _run_scenario(self, scenario: SimulationScenario) -> SimulationRunResult:
        flight_plan = self._flight_plan_repository.find_by_name(
            scenario.flight_plan_name
        )
        catalog_aircraft = self._aircraft_repository.find_by_name(
            scenario.aircraft_name
        )
        scenario = replace(scenario, vehicle_identity=catalog_aircraft.vehicle_identity)
        aircraft_powertrain = AircraftPowertrain(
            name=catalog_aircraft.name,
            aircraft=catalog_aircraft.aircraft,
            powertrain=catalog_aircraft.powertrain.as_new_run(),
            vehicle_identity=catalog_aircraft.vehicle_identity,
        )

        simulation = self._build_simulation(scenario, flight_plan, aircraft_powertrain)
        for observer in self._observers:
            observer.on_run_start(scenario, flight_plan)
        result = self._drive_until_terminal(
            scenario, catalog_aircraft.vehicle_identity, simulation
        )
        logger.info(
            "Scenario '%s' ended %s after %d ticks (%s)",
            scenario.name,
            result.run_lifecycle.state.value,
            result.tick_count,
            result.run_lifecycle.reason or "nominal",
        )
        return result

    def _build_simulation(
        self,
        scenario: SimulationScenario,
        flight_plan: FlightPlan,
        aircraft_powertrain: AircraftPowertrain,
    ) -> FlightSimulation:
        """Assemble the collaborators of one deterministic run.

        All scenario numbers come from the scenario's configuration
        (application-owned defaults, per-scenario overrides); the
        watchdog comes from the run settings.
        """
        config = scenario.config
        environment_ic = scenario.environment_initial_conditions
        sustained_violation_ticks = max(
            1, round(config.sustained_violation_duration_s / self._run_settings.step_dt)
        )

        return FlightSimulation(
            flight_plan=flight_plan,
            aircraft=aircraft_powertrain.aircraft,
            powertrain=aircraft_powertrain.powertrain,
            environment=Environment(
                steady_wind=environment_ic.steady_wind,
            ),
            atmosphere=Atmosphere(
                ground_temperature_c=environment_ic.ground_temperature_c,
                ground_pressure_hpa=environment_ic.ground_pressure_hpa,
            ),
            clock=SimulationClock(dt=self._run_settings.step_dt),
            controller=FlightController(
                tuning=config.controller_tuning,
            ),
            scheduled_events=tuple(scenario.scheduled_events),
            controlled_descent_threshold_mps=config.controlled_descent_threshold_mps,
            arrival_hover_threshold_mps=config.hover_threshold_mps,
            re_estimation_lag_s=config.re_estimation_lag_s,
            fallback_target_tolerance_m=config.fallback_target_tolerance_m,
            rtl_speed_mps=config.rtl_speed_mps,
            emergency_descent_speed_mps=config.emergency_descent_speed_mps,
            watchdog_duration_s=self._run_settings.watchdog_duration_s,
            sustained_violation_ticks=sustained_violation_ticks,
            seed=scenario.seed,
        )

    def _drive_until_terminal(
        self,
        scenario: SimulationScenario,
        vehicle_identity: VehicleIdentity,
        simulation: FlightSimulation,
    ) -> SimulationRunResult:
        """Tick until a terminal Run Lifecycle, notifying the observers.

        The loop's only exit condition is ``is_terminal``: sustained
        violations and the watchdog both abort *inside* the domain with
        a reason, so a run never ends in a silent loop end.
        """
        tick_count = 0
        while not simulation.lifecycle.is_terminal:
            tick = simulation.tick()
            tick_count += 1
            self._notify_observers(scenario, vehicle_identity, tick)
            self._pace_against_wall_clock()
        for observer in self._observers:
            observer.on_run_end(simulation.lifecycle)
        return SimulationRunResult(
            scenario_name=scenario.name,
            run_lifecycle=simulation.lifecycle,
            tick_count=tick_count,
        )

    def _notify_observers(
        self,
        scenario: SimulationScenario,
        vehicle_identity: VehicleIdentity,
        tick: SimulationTick,
    ) -> None:
        sample: TelemetrySample = compose_telemetry_sample(
            tick=tick,
            vehicle_identity=vehicle_identity,
        )
        for observer in self._observers:
            observer.on_telemetry_sample(sample)

    def _pace_against_wall_clock(self) -> None:
        """Wall-clock pacing — an application concern, outside the domain."""
        if self._run_settings.realtime and self._pacing_sleep is not None:
            self._pacing_sleep(
                self._run_settings.step_dt / self._run_settings.realtime_speed_ratio
            )
