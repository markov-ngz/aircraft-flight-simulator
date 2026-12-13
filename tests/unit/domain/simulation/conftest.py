import pytest

from aircraft_flight_simulator.domain.control.flight_controller import (
    ControllerTuning,
    FlightController,
)
from aircraft_flight_simulator.domain.dynamics.aircraft import Aircraft
from aircraft_flight_simulator.domain.dynamics.drag import CubeDrag
from aircraft_flight_simulator.domain.dynamics.propulsor import Propulsor
from aircraft_flight_simulator.domain.environment.atmosphere import Atmosphere
from aircraft_flight_simulator.domain.environment.environment import Environment
from aircraft_flight_simulator.domain.navigation.flight_plan import (
    FlightPlan,
    Origin,
    Waypoint,
)
from aircraft_flight_simulator.domain.powertrain.battery import BatteryModel
from aircraft_flight_simulator.domain.powertrain.powertrain import Powertrain
from aircraft_flight_simulator.domain.shared.frames import (
    LocalPosition,
    WindVector,
)
from aircraft_flight_simulator.domain.simulation.clock import SimulationClock
from aircraft_flight_simulator.domain.simulation.flight_simulation import (
    FlightSimulation,
)

STEP_DT_S = 0.1
MAX_TICKS = 20_000


@pytest.fixture
def battery_model() -> BatteryModel:
    return BatteryModel(
        capacity_mah=5000.0,
        nominal_voltage=11.1,
        full_charge_voltage=12.6,
        discharge_cutoff_voltage=9.0,
        internal_resistance_ohm=0.05,
    )


@pytest.fixture
def propulsor() -> Propulsor:
    return Propulsor(base_max_thrust_n=60.0, reference_voltage_v=11.1)


@pytest.fixture
def powertrain(battery_model, propulsor) -> Powertrain:
    return Powertrain(
        battery_model=battery_model,
        propulsor=propulsor,
        base_power_watts=5.0,
        propulsive_efficiency=0.7,
        actuator_disk_area_m2=0.05,
        battery_state=battery_model.initial_state,
    )


@pytest.fixture
def aircraft() -> Aircraft:
    return Aircraft(mass_kg=2.0, drag=CubeDrag(drag_area_m2=0.3))


@pytest.fixture
def controller() -> FlightController:
    return FlightController(
        tuning=ControllerTuning(speed_gain=1.5, vertical_gain=2.0),
    )


@pytest.fixture
def origin() -> Origin:
    return Origin(latitude_deg=45.0, longitude_deg=3.0, altitude_amsl_m=100.0)


@pytest.fixture
def single_waypoint_plan(origin) -> FlightPlan:
    return FlightPlan(
        origin=origin,
        waypoints=(
            Waypoint(
                position=LocalPosition(20.0, 0.0, 10.0),
                commanded_speed_mps=5.0,
                tolerance_radius_m=1.0,
            ),
        ),
    )


@pytest.fixture
def make_simulation(powertrain, aircraft, controller) -> FlightSimulation:
    """Factory for a FlightSimulation with overridable collaborators."""

    def _make(
        *,
        flight_plan: FlightPlan,
        powertrain_instance: Powertrain | None = None,
        scheduled_events: tuple = (),
        watchdog_duration_s: float | None = None,
        sustained_violation_ticks: int | None = None,
        controlled_descent_threshold_mps: float = 3.0,
        arrival_hover_threshold_mps: float = 0.5,
        seed: int = 0,
    ) -> FlightSimulation:
        return FlightSimulation(
            flight_plan=flight_plan,
            aircraft=aircraft,
            powertrain=(powertrain_instance or powertrain).as_new_run(),
            environment=Environment(steady_wind=WindVector(0.0, 0.0, 0.0)),
            atmosphere=Atmosphere(
                ground_temperature_c=15.0, ground_pressure_hpa=1013.25
            ),
            clock=SimulationClock(dt=STEP_DT_S),
            controller=controller,
            scheduled_events=scheduled_events,
            controlled_descent_threshold_mps=controlled_descent_threshold_mps,
            arrival_hover_threshold_mps=arrival_hover_threshold_mps,
            re_estimation_lag_s=1.0,
            fallback_target_tolerance_m=1.0,
            rtl_speed_mps=5.0,
            emergency_descent_speed_mps=2.0,
            watchdog_duration_s=watchdog_duration_s,
            sustained_violation_ticks=sustained_violation_ticks,
            seed=seed,
        )

    return _make


def run_to_terminal(simulation: FlightSimulation, max_ticks: int = MAX_TICKS):
    ticks = simulation.run(max_ticks)
    assert simulation.lifecycle.is_terminal, (
        f"Run did not reach a terminal lifecycle within {max_ticks} ticks "
        f"(possible infinite-loop regression); state="
        f"{simulation.lifecycle.state.value}"
    )
    return ticks
