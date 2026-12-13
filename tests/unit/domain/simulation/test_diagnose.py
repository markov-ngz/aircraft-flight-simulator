"""Temporary. Put in tests/unit/domain/simulation/ and run: pytest -s <this file>"""

from aircraft_flight_simulator.domain.dynamics.propulsor import Propulsor
from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan, Waypoint
from aircraft_flight_simulator.domain.powertrain.battery import BatteryModel
from aircraft_flight_simulator.domain.powertrain.powertrain import Powertrain
from aircraft_flight_simulator.domain.shared.frames import LocalPosition
from aircraft_flight_simulator.domain.simulation.events import (
    PhysicalFault,
    PhysicalFaultKind,
)
from aircraft_flight_simulator.domain.simulation.flight_simulation import (
    FlightSimulation,
)


def _trace(simulation: FlightSimulation, n_ticks: int):
    for i in range(n_ticks):
        t = simulation.tick()
        if i % 10 == 0 or simulation.lifecycle.is_terminal:
            state = t.rigid_body_state
            print(
                f"t={t.sim_time_s:6.1f} z={state.position.z_up_m:9.3f} "
                f"vz={state.velocity.z_up_mps:8.3f} contact={t.ground_contact_kind} "
                f"soc={t.battery_soc_ratio:.3f} "
                f"stage={t.battery_endgame_stage} "
                f"mode={t.navigation_mode.name}"
            )
        if simulation.lifecycle.is_terminal:
            break


def test_diagnose_thrust_fault(make_simulation, single_waypoint_plan):
    print("\n--- thrust fault ---")
    fault = PhysicalFault(
        sim_time_s=2.0, kind=PhysicalFaultKind.PROPULSOR_DERATING, magnitude=1.0
    )
    _trace(
        make_simulation(flight_plan=single_waypoint_plan, scheduled_events=(fault,)),
        200,
    )


def test_diagnose_battery(make_simulation, origin):
    print("\n--- small battery ---")
    battery = BatteryModel(
        capacity_mah=150.0,
        nominal_voltage=11.1,
        full_charge_voltage=12.6,
        discharge_cutoff_voltage=9.0,
        internal_resistance_ohm=0.05,
    )
    powertrain = Powertrain(
        battery_model=battery,
        propulsor=Propulsor(base_max_thrust_n=60.0, reference_voltage_v=11.1),
        base_power_watts=5.0,
        propulsive_efficiency=0.7,
        actuator_disk_area_m2=0.05,
        battery_state=battery.initial_state,
    )
    plan = FlightPlan(
        origin=origin,
        waypoints=(
            Waypoint(
                position=LocalPosition(20.0, 0.0, 10.0),
                commanded_speed_mps=5.0,
                tolerance_radius_m=1.0,
                hold_time_s=30.0,
            ),
        ),
    )
    _trace(make_simulation(flight_plan=plan, powertrain_instance=powertrain), 500)
