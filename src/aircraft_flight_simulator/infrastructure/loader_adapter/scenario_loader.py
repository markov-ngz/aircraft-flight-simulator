from dataclasses import replace
from pathlib import Path

from aircraft_flight_simulator.application.ports.loader_port import (
    SimulationScenarioLoader,
)
from aircraft_flight_simulator.application.scenario.scenario_config import (
    ScenarioConfig,
)
from aircraft_flight_simulator.application.scenario.simulation_scenario import (
    EnvironmentInitialConditions,
    SimulationScenario,
    VehicleIdentity,
)
from aircraft_flight_simulator.domain.control.flight_controller import ControllerTuning
from aircraft_flight_simulator.domain.shared.frame_conversions import (
    FrameConversion,
)
from aircraft_flight_simulator.domain.simulation.events import (
    CapabilityDegradation,
    CapabilityDegradationKind,
    EventTrigger,
    PhysicalFault,
    PhysicalFaultKind,
    ProgressionPercentage,
    RandomTrigger,
    TimeTrigger,
    WindGust,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.catalog_loader import (
    CatalogLoader,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.exceptions import (
    SchemaValidationError,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.schemas.simulation_scenario import (
    EventTriggerSchema,
    ScenarioConfigSchema,
    ScheduledEventSchema,
    SimulationScenarioSchema,
)

_PHYSICAL_FAULT_KINDS = {
    "battery_resistance_loss": PhysicalFaultKind.BATTERY_RESISTANCE_LOSS,
    "battery_capacity_loss": PhysicalFaultKind.BATTERY_CAPACITY_LOSS,
    "propulsor_derating": PhysicalFaultKind.PROPULSOR_DERATING,
}


_CAPABILITY_DEGRADATION_KINDS = {
    "gps_loss": CapabilityDegradationKind.GPS_LOSS,
}


class YamlSimulationScenarioLoader(SimulationScenarioLoader):
    """Load the simulation scenarios of the catalog."""

    def __init__(self, catalog_path: Path):
        self.catalog_path = Path(catalog_path)

    def load(self) -> list[SimulationScenario]:
        catalog_schemas = CatalogLoader.load(self.catalog_path)
        return [
            self._map_to_domain(schema)
            for schema in catalog_schemas.simulation_scenarios
        ]

    def _map_to_domain(self, schema: SimulationScenarioSchema) -> SimulationScenario:

        scheduled_events = tuple(self._map_event(event) for event in schema.events)

        return SimulationScenario(
            name=schema.name,
            flight_plan_name=schema.flight_plan,
            aircraft_name=schema.aircraft,
            vehicle_identity=VehicleIdentity(name=schema.aircraft),
            environment_initial_conditions=EnvironmentInitialConditions(
                steady_wind=FrameConversion.ned_wind_to_up_positive(
                    schema.environment.steady_wind_ned.n,
                    schema.environment.steady_wind_ned.e,
                    schema.environment.steady_wind_ned.d,
                ),
                ground_temperature_c=schema.environment.ground_temperature_c,
                ground_pressure_hpa=schema.environment.ground_pressure_hpa,
            ),
            scheduled_events=scheduled_events,
            seed=schema.random_seed,
            config=self._map_config(schema.config),
        )

    def _map_event(self, event: ScheduledEventSchema):
        trigger = self._map_trigger(event.trigger)
        kind = event.__class__
        if kind.__name__ == "WindGustEventSchema":
            return WindGust(
                wind=FrameConversion.ned_wind_to_up_positive(
                    event.wind_ned.n, event.wind_ned.e, event.wind_ned.d
                ),
                duration_s=event.duration_s,
                trigger=trigger,
            )
        if kind.__name__ == "PhysicalFaultEventSchema":
            try:
                fault_kind = _PHYSICAL_FAULT_KINDS[event.kind]
            except KeyError:
                raise SchemaValidationError(
                    "simulation_scenarios[].events[].kind",
                    f"unknown Physical Fault kind '{event.kind}' "
                    f"(expected one of: {', '.join(sorted(_PHYSICAL_FAULT_KINDS))})",
                ) from None
            return PhysicalFault(
                kind=fault_kind, magnitude=event.magnitude, trigger=trigger
            )
        try:
            degradation_kind = _CAPABILITY_DEGRADATION_KINDS[event.kind]
        except KeyError:
            raise SchemaValidationError(
                "simulation_scenarios[].events[].kind",
                f"unknown Capability Degradation kind '{event.kind}' "
                f"(expected one of: {', '.join(sorted(_CAPABILITY_DEGRADATION_KINDS))})",
            ) from None
        return CapabilityDegradation(kind=degradation_kind, trigger=trigger)

    def _map_trigger(self, trigger: EventTriggerSchema) -> EventTrigger:

        if trigger is None:
            raise SchemaValidationError("A trigger should be defined for a given event")

        if trigger.sim_time_s is not None:
            return TimeTrigger(sim_time_s=trigger.sim_time_s)

        if trigger.sim_time_ms is not None:
            return TimeTrigger(sim_time_s=trigger.sim_time_ms / 1000.0)

        if trigger.progression_percentage is not None:
            return ProgressionPercentage(percentage=trigger.progression_percentage)

        return RandomTrigger()

    def _map_config(self, config: ScenarioConfigSchema) -> ScenarioConfig:
        overrides: dict[str, float] = {}

        def take(yaml_name: str, config_name: str) -> None:
            value = getattr(config, yaml_name)
            if value is not None:
                overrides[config_name] = value

        take("hover_threshold_mps", "hover_threshold_mps")
        take("rtl_speed_mps", "rtl_speed_mps")
        take("emergency_descent_speed_mps", "emergency_descent_speed_mps")
        take("re_estimation_lag_s", "re_estimation_lag_s")
        take("sustained_violation_duration_s", "sustained_violation_duration_s")
        take("controlled_descent_threshold_mps", "controlled_descent_threshold_mps")
        take("fallback_target_tolerance_m", "fallback_target_tolerance_m")

        gains = {}
        if config.controller_speed_gain is not None:
            gains["speed_gain"] = config.controller_speed_gain
        if config.controller_vertical_gain is not None:
            gains["vertical_gain"] = config.controller_vertical_gain
        if gains:
            overrides["controller_tuning"] = ControllerTuning(**gains)

        return replace(ScenarioConfig(), **overrides)
