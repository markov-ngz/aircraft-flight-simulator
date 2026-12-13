import pytest

from aircraft_flight_simulator.domain.dynamics.propulsor import Propulsor
from aircraft_flight_simulator.domain.exceptions import (
    SimulationRuntimeError,
    SimulationSetupError,
)
from aircraft_flight_simulator.domain.navigation.flight_plan import Waypoint
from aircraft_flight_simulator.domain.navigation.navigation_mode import NavigationMode
from aircraft_flight_simulator.domain.powertrain.battery import BatteryModel
from aircraft_flight_simulator.domain.powertrain.powertrain import Powertrain
from aircraft_flight_simulator.domain.shared.frames import LocalPosition
from aircraft_flight_simulator.domain.simulation.events import (
    CapabilityDegradation,
    CapabilityDegradationKind,
    PhysicalFault,
    PhysicalFaultKind,
)
from aircraft_flight_simulator.domain.simulation.flight_simulation import (
    FlightSimulation,
)
from aircraft_flight_simulator.domain.simulation.run_lifecycle import LifecycleState
from tests.unit.domain.simulation.conftest import (
    MAX_TICKS,
    STEP_DT_S,
    run_to_terminal,
)


def test_empty_flight_plan_is_a_setup_error(make_simulation, origin):
    from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan

    empty_plan = FlightPlan(origin=origin, waypoints=())

    with pytest.raises(SimulationSetupError, match="no waypoints"):
        make_simulation(flight_plan=empty_plan)


def test_single_waypoint_run_completes(make_simulation, single_waypoint_plan):
    simulation = make_simulation(flight_plan=single_waypoint_plan)

    ticks = run_to_terminal(simulation)

    assert simulation.lifecycle.state is LifecycleState.COMPLETED
    assert simulation.lifecycle.reason == ""
    assert len(ticks) < MAX_TICKS
    assert ticks[0].lifecycle.state is LifecycleState.RUNNING
    assert ticks[-1].sim_time_s == pytest.approx(len(ticks) * STEP_DT_S)


def test_single_waypoint_never_enters_planned_hold(
    make_simulation, single_waypoint_plan
):
    """A no-hold waypoint must never produce a PLANNED_HOLD tick.

    This guards against guidance accidentally starting a hold when
    hold_time_s == 0.
    """
    simulation = make_simulation(flight_plan=single_waypoint_plan)
    ticks = run_to_terminal(simulation)

    assert simulation.lifecycle.state is LifecycleState.COMPLETED
    hold_ticks = [t for t in ticks if t.navigation_mode is NavigationMode.PLANNED_HOLD]
    assert not hold_ticks, (
        f"No-hold waypoint produced {len(hold_ticks)} PLANNED_HOLD tick(s)"
    )


def test_planned_hold_mode_is_observed(make_simulation, origin):
    """The simulation must actually enter PLANNED_HOLD for a hold waypoint.

    Responsibility split this test pins down:

    - The controller declares Arrival on position-entry into the
      tolerance sphere alone (no speed gate).
    - Guidance turns that declaration into a Planned Hold immediately
      for a hold waypoint; the speed gate exists only on the no-hold
      advance path.

    If the speed gate were applied to hold entry, the drone would
    overshoot the tolerance at approach speed and the hold would never
    be entered.
    """
    from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan

    hold_plan = FlightPlan(
        origin=origin,
        waypoints=(
            Waypoint(
                position=LocalPosition(20.0, 0.0, 10.0),
                commanded_speed_mps=5.0,
                tolerance_radius_m=1.0,
                hold_time_s=2.0,
            ),
        ),
    )
    simulation = make_simulation(flight_plan=hold_plan)
    ticks = run_to_terminal(simulation)

    modes = [t.navigation_mode for t in ticks]
    assert NavigationMode.PLANNED_HOLD in modes, (
        "PLANNED_HOLD was never observed — the hold was skipped entirely. "
        "Check that declare_arrival gates on position-entry only for hold waypoints."
    )


def test_final_planned_hold_completes_after_hold(
    make_simulation, origin, single_waypoint_plan
):
    """A final hold waypoint: hold on arrival, complete on hold elapse.

    Spec this test drives:

    - The controller declares Arrival on position-entry into the
      tolerance sphere alone; Guidance starts the Planned Hold on that
      first declaration, while the aircraft is still moving.
    - A no-hold run is therefore NOT a prefix of a hold run: after
      the same position-entry arrival, the no-hold run must still
      decelerate below the hover threshold before Guidance advances,
      which costs strictly more ticks than the hold run needs to
      terminate.
    - The hold run completes on the tick the countdown elapses: the
      last PLANNED_HOLD tick is followed by at most one terminal tick.
      There is no post-hold braking phase for the final waypoint.
    """
    from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan

    hold_time_s = 2.0
    hold_plan = FlightPlan(
        origin=origin,
        waypoints=(
            Waypoint(
                position=LocalPosition(20.0, 0.0, 10.0),
                commanded_speed_mps=5.0,
                tolerance_radius_m=1.0,
                hold_time_s=hold_time_s,
            ),
        ),
    )
    simulation = make_simulation(flight_plan=hold_plan)
    ticks = run_to_terminal(simulation)
    no_hold_ticks = run_to_terminal(make_simulation(flight_plan=single_waypoint_plan))

    modes = [t.navigation_mode for t in ticks]
    assert NavigationMode.PLANNED_HOLD in modes, (
        "PLANNED_HOLD was never observed — the run completed without entering the hold"
    )
    assert simulation.lifecycle.state is LifecycleState.COMPLETED

    first_arrival_idx = next(i for i, t in enumerate(ticks) if t.arrival)
    first_hold_idx = modes.index(NavigationMode.PLANNED_HOLD)
    assert first_hold_idx == first_arrival_idx, (
        "The hold must start on the first arrival declaration "
        f"(tick {first_arrival_idx}), not later (started at {first_hold_idx})"
    )

    assert first_hold_idx < len(no_hold_ticks) - 1, (
        "The hold started as late as, or later than, the no-hold run's "
        "terminal tick: the arrival gate waited for the hover-speed "
        "threshold instead of position-entry"
    )

    last_hold_idx = len(modes) - 1 - modes[::-1].index(NavigationMode.PLANNED_HOLD)
    assert len(ticks) - last_hold_idx <= 2, (
        "The run kept ticking after the hold elapsed: the final waypoint "
        "must complete on hold elapse, with no post-hold braking phase"
    )

    expected_hold_ticks = round(hold_time_s / STEP_DT_S)
    assert len(ticks) - first_hold_idx <= expected_hold_ticks + 2, (
        f"Hold spanned {len(ticks) - first_hold_idx} ticks from entry to "
        f"terminal, expected ~{expected_hold_ticks} hold ticks plus at "
        "most one terminal tick"
    )


def test_hold_tick_count_matches_hold_duration(make_simulation, origin):
    """The number of PLANNED_HOLD ticks must be close to hold_time_s / dt.

    This binds the hold timer to real simulated time and catches off-by-one
    errors in the countdown (e.g. double-decrement or skipped ticks).
    """
    from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan

    hold_time_s = 3.0
    hold_plan = FlightPlan(
        origin=origin,
        waypoints=(
            Waypoint(
                position=LocalPosition(20.0, 0.0, 10.0),
                commanded_speed_mps=5.0,
                tolerance_radius_m=1.0,
                hold_time_s=hold_time_s,
            ),
        ),
    )
    simulation = make_simulation(flight_plan=hold_plan)
    ticks = run_to_terminal(simulation)

    assert simulation.lifecycle.state is LifecycleState.COMPLETED
    hold_ticks = [t for t in ticks if t.navigation_mode is NavigationMode.PLANNED_HOLD]
    expected = round(hold_time_s / STEP_DT_S)

    assert abs(len(hold_ticks) - expected) <= 1, (
        f"Expected ~{expected} PLANNED_HOLD ticks for a {hold_time_s}s hold "
        f"at dt={STEP_DT_S}s, got {len(hold_ticks)}"
    )


def test_hold_idempotent_arrival_does_not_restart_countdown(make_simulation, origin):
    """Repeated arrival declarations during a hold must not re-arm the timer.

    While station-keeping inside the tolerance during a hold, every tick
    re-declares arrival (position and speed both satisfy the gate).
    notify_arrival must be idempotent: the hold countdown must not reset.
    """
    from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan

    hold_time_s = 2.0
    hold_plan = FlightPlan(
        origin=origin,
        waypoints=(
            Waypoint(
                position=LocalPosition(20.0, 0.0, 10.0),
                commanded_speed_mps=5.0,
                tolerance_radius_m=1.0,
                hold_time_s=hold_time_s,
            ),
        ),
    )
    simulation = make_simulation(flight_plan=hold_plan)
    run_to_terminal(simulation)

    assert simulation.lifecycle.state is LifecycleState.COMPLETED, (
        "Run did not complete — hold timer may be re-arming on repeated arrival declarations"
    )


def test_tick_after_terminal_raises(make_simulation, single_waypoint_plan):
    simulation = make_simulation(flight_plan=single_waypoint_plan)
    run_to_terminal(simulation)

    with pytest.raises(SimulationRuntimeError, match="terminal"):
        simulation.tick()


def test_watchdog_expires_and_aborts(make_simulation, origin):
    from aircraft_flight_simulator.domain.navigation.flight_plan import (
        FlightPlan,
        Waypoint,
    )
    from aircraft_flight_simulator.domain.shared.frames import LocalPosition

    distant_plan = FlightPlan(
        origin=origin,
        waypoints=(
            Waypoint(
                position=LocalPosition(2000.0, 0.0, 10.0),
                commanded_speed_mps=5.0,
                tolerance_radius_m=1.0,
            ),
        ),
    )
    simulation = make_simulation(flight_plan=distant_plan, watchdog_duration_s=10.0)

    ticks = run_to_terminal(simulation)

    assert simulation.lifecycle.state is LifecycleState.ABORTED
    assert "Watchdog" in simulation.lifecycle.reason
    assert ticks[-1].sim_time_s <= 10.0 + 2 * STEP_DT_S


def test_sustained_violations_abort_the_run(
    make_simulation, single_waypoint_plan, battery_model
):
    weak_powertrain = Powertrain(
        battery_model=battery_model,
        propulsor=Propulsor(base_max_thrust_n=10.0, reference_voltage_v=11.1),
        base_power_watts=5.0,
        propulsive_efficiency=0.7,
        actuator_disk_area_m2=0.05,
        battery_state=battery_model.initial_state,
    )
    simulation = make_simulation(
        flight_plan=single_waypoint_plan,
        powertrain_instance=weak_powertrain,
        sustained_violation_ticks=5,
    )

    ticks = run_to_terminal(simulation)

    assert simulation.lifecycle.state is LifecycleState.ABORTED
    assert "Sustained envelope violation" in simulation.lifecycle.reason
    assert len(ticks) < 100


# ---------------------------------------------------------------------------
# Physical faults
# ---------------------------------------------------------------------------


def test_total_thrust_fault_in_flight_ends_in_ground_contact(
    make_simulation, single_waypoint_plan
):
    simulation: FlightSimulation = make_simulation(
        flight_plan=single_waypoint_plan,
        scheduled_events=(
            PhysicalFault(
                sim_time_s=2.0,
                kind=PhysicalFaultKind.PROPULSOR_DERATING,
                magnitude=1.0,
            ),
        ),
    )

    ticks = run_to_terminal(simulation)

    assert simulation.lifecycle.state in (LifecycleState.ABORTED, LifecycleState.FAILED)
    assert "Ground" in simulation.lifecycle.reason
    assert ticks[-1].ground_contact_kind is not None
    assert (
        ticks[-1].rigid_body_state.position.z_up_m
        <= -simulation._flight_plan.origin.altitude_amsl_m
    )


def test_gps_loss_switches_to_attitude_hold_until_terminal(
    make_simulation, single_waypoint_plan
):
    degradation = CapabilityDegradation(
        sim_time_s=1.0, kind=CapabilityDegradationKind.GPS_LOSS
    )
    simulation = make_simulation(
        flight_plan=single_waypoint_plan,
        scheduled_events=(degradation,),
        watchdog_duration_s=20.0,
    )

    ticks = run_to_terminal(simulation)

    assert simulation.lifecycle.is_terminal
    modes = [tick.navigation_mode for tick in ticks]
    assert NavigationMode.ATTITUDE_HOLD in modes
    degraded = [
        tick
        for tick in ticks
        if tick.sim_time_s > degradation.sim_time_s
        and tick.navigation_mode is not NavigationMode.ATTITUDE_HOLD
    ]
    assert not degraded


def test_conflicting_capability_degradations_abort(
    make_simulation, single_waypoint_plan
):
    simulation = make_simulation(
        flight_plan=single_waypoint_plan,
        scheduled_events=(
            CapabilityDegradation(
                sim_time_s=1.0, kind=CapabilityDegradationKind.GPS_LOSS
            ),
            CapabilityDegradation(
                sim_time_s=1.5, kind=CapabilityDegradationKind.GPS_LOSS
            ),
        ),
    )

    run_to_terminal(simulation)

    assert simulation.lifecycle.state is LifecycleState.ABORTED
    assert "conflicts" in simulation.lifecycle.reason


def test_battery_endgame_runs_return_to_origin_then_emergency_landing(
    make_simulation, origin
):
    from aircraft_flight_simulator.domain.navigation.flight_plan import (
        FlightPlan,
        Waypoint,
    )
    from aircraft_flight_simulator.domain.shared.frames import LocalPosition

    small_battery = BatteryModel(
        capacity_mah=150.0,
        nominal_voltage=11.1,
        full_charge_voltage=12.6,
        discharge_cutoff_voltage=9.0,
        internal_resistance_ohm=0.05,
    )
    small_powertrain = Powertrain(
        battery_model=small_battery,
        propulsor=Propulsor(base_max_thrust_n=60.0, reference_voltage_v=11.1),
        base_power_watts=5.0,
        propulsive_efficiency=0.7,
        actuator_disk_area_m2=0.05,
        battery_state=small_battery.initial_state,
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
    simulation = make_simulation(
        flight_plan=plan,
        powertrain_instance=small_powertrain,
    )

    ticks = run_to_terminal(simulation)

    assert simulation.lifecycle.is_terminal
    modes = [tick.navigation_mode for tick in ticks]
    assert NavigationMode.RETURN_TO_ORIGIN in modes
    assert NavigationMode.EMERGENCY_LANDING in modes
    battery_endgame_stages = {tick.battery_endgame_stage for tick in ticks}
    assert battery_endgame_stages


def test_identical_runs_are_deterministic(make_simulation, single_waypoint_plan):
    first = run_to_terminal(make_simulation(flight_plan=single_waypoint_plan))
    second = run_to_terminal(make_simulation(flight_plan=single_waypoint_plan))

    assert len(first) == len(second)
    for a, b in zip(first, second, strict=True):
        assert a.sim_time_s == b.sim_time_s
        assert a.rigid_body_state == b.rigid_body_state
        assert a.battery_soc_ratio == b.battery_soc_ratio
        assert a.navigation_mode == b.navigation_mode


def test_percentage_trigger_fires_at_half_path_progress(
    make_simulation, single_waypoint_plan
):
    from aircraft_flight_simulator.domain.simulation.events import ProgressionPercentage

    degradation = CapabilityDegradation(
        kind=CapabilityDegradationKind.GPS_LOSS,
        trigger=ProgressionPercentage(50.0),
    )
    simulation = make_simulation(
        flight_plan=single_waypoint_plan,
        scheduled_events=(degradation,),
    )

    ticks = run_to_terminal(simulation)

    attitude_hold_ticks = [
        t for t in ticks if t.navigation_mode is NavigationMode.ATTITUDE_HOLD
    ]
    assert attitude_hold_ticks
    first_hold = attitude_hold_ticks[0]
    wp = single_waypoint_plan.waypoints[0].position
    total_dist = (wp.x_north_m**2 + wp.y_east_m**2 + wp.z_up_m**2) ** 0.5
    pos = first_hold.rigid_body_state.position
    dist_from_origin = (pos.x_north_m**2 + pos.y_east_m**2 + pos.z_up_m**2) ** 0.5
    assert dist_from_origin >= 0.5 * total_dist * 0.9


def test_random_trigger_is_deterministic_per_seed(
    make_simulation, single_waypoint_plan
):
    from aircraft_flight_simulator.domain.simulation.events import RandomTrigger

    degradation = CapabilityDegradation(
        kind=CapabilityDegradationKind.GPS_LOSS,
        trigger=RandomTrigger(),
    )
    sim_a = make_simulation(
        flight_plan=single_waypoint_plan,
        scheduled_events=(degradation,),
        seed=42,
    )
    sim_b = make_simulation(
        flight_plan=single_waypoint_plan,
        scheduled_events=(degradation,),
        seed=42,
    )
    sim_c = make_simulation(
        flight_plan=single_waypoint_plan,
        scheduled_events=(degradation,),
        seed=99,
    )

    ticks_a = run_to_terminal(sim_a)
    ticks_b = run_to_terminal(sim_b)
    ticks_c = run_to_terminal(sim_c)

    hold_a = next(
        t.sim_time_s
        for t in ticks_a
        if t.navigation_mode is NavigationMode.ATTITUDE_HOLD
    )
    hold_b = next(
        t.sim_time_s
        for t in ticks_b
        if t.navigation_mode is NavigationMode.ATTITUDE_HOLD
    )
    hold_c = next(
        t.sim_time_s
        for t in ticks_c
        if t.navigation_mode is NavigationMode.ATTITUDE_HOLD
    )

    assert hold_a == hold_b
    assert hold_a != hold_c
