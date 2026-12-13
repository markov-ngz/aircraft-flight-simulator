from dataclasses import dataclass, field

from aircraft_flight_simulator.application.scenario.scenario_config import (
    ScenarioConfig,
)
from aircraft_flight_simulator.domain.shared.frames import WindVector
from aircraft_flight_simulator.domain.simulation.events import SimulationEvent


@dataclass(frozen=True, slots=True)
class EnvironmentInitialConditions:
    """The authored Environment at the start of the run.

    The Environment the run flies through is constructed from these
    values: the steady wind (the Local Frame is Up-positive, so a
    positive z is an upward-moving air mass) and the ground conditions
    of the Atmosphere at the Origin.
    """

    steady_wind: WindVector
    ground_temperature_c: float = 20.0
    ground_pressure_hpa: float = 1013.25


@dataclass(frozen=True, slots=True)
class VehicleIdentity:
    """The simulation-level identification of a drone instance.

    Bookkeeping shared across layers (name, MAVLink
    system/component identifiers) — not part of the physics.
    """

    name: str
    system_id: int = 1
    component_id: int = 1


@dataclass(frozen=True, slots=True)
class SimulationScenario:
    """One executable setup: references, initial conditions, seed, config.

    Attributes:
        name: The scenario's name in the catalog.
        flight_plan_name: The Flight Plan reference, resolved by name.
        aircraft_name: The Aircraft + Powertrain reference, resolved by
            name.
        vehicle_identity: The Vehicle Identity of the drone instance.
        environment_initial_conditions: The authored Environment at the
            start of the run.
        scheduled_events: The scheduled Simulation Events (Wind Gusts,
            Physical Faults, Capability Degradations) applied at their
            simulation instants.
        seed: The Random Seed of the scenario — identical seeds and
            identical inputs must produce identical runs.
        config: The Scenario Config values for this run; falls back to
            the application-owned defaults.
    """

    name: str
    flight_plan_name: str
    aircraft_name: str
    vehicle_identity: VehicleIdentity
    environment_initial_conditions: EnvironmentInitialConditions
    scheduled_events: tuple[SimulationEvent, ...] = ()
    seed: int = 0
    config: ScenarioConfig = field(default_factory=ScenarioConfig)
