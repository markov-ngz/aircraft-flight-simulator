from dataclasses import dataclass

from aircraft_flight_simulator.application.scenario.simulation_scenario import (
    VehicleIdentity,
)
from aircraft_flight_simulator.domain.dynamics.rigid_body_state import RigidBodyState
from aircraft_flight_simulator.domain.navigation.navigation_mode import NavigationMode
from aircraft_flight_simulator.domain.powertrain.battery import BatteryState
from aircraft_flight_simulator.domain.simulation.flight_simulation import SimulationTick
from aircraft_flight_simulator.domain.simulation.run_lifecycle import RunLifecycle


@dataclass(frozen=True, slots=True)
class TelemetrySample:
    """One tick's telemetry: domain states + identity + simulation time.

    The domain composite output adapters flatten; nothing MAVLink-only:

    Attributes:
        sim_time_s: Simulation Clock instant of the tick [s].
        rigid_body_state: The Rigid-Body State (true 6-DoF, Local Frame).
        battery_state: The Battery State (SoC ratio + loaded pack
            voltage) owned by the Powertrain.
        navigation_mode: The Navigation Mode of the tick.
        run_lifecycle: The Run Lifecycle of the tick (terminal samples
            carry the terminal outcome and its reason).
        vehicle_identity: The Vehicle Identity of the drone instance.
    """

    sim_time_s: float
    rigid_body_state: RigidBodyState
    battery_state: BatteryState
    navigation_mode: NavigationMode
    run_lifecycle: RunLifecycle
    vehicle_identity: VehicleIdentity


def compose_telemetry_sample(
    *,
    tick: SimulationTick,
    vehicle_identity: VehicleIdentity,
) -> TelemetrySample:
    """Compose the Telemetry Sample of one domain tick."""
    return TelemetrySample(
        sim_time_s=tick.sim_time_s,
        rigid_body_state=tick.rigid_body_state,
        battery_state=BatteryState(
            soc_ratio=tick.battery_soc_ratio,
            voltage_v=tick.battery_voltage_v,
        ),
        navigation_mode=tick.navigation_mode,
        run_lifecycle=tick.lifecycle,
        vehicle_identity=vehicle_identity,
    )
