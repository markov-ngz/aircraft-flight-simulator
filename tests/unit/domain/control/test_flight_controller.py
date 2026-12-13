import pytest

from aircraft_flight_simulator.domain.control.flight_controller import (
    FallbackAction,
    FlightController,
    GuidanceTarget,
)
from aircraft_flight_simulator.domain.control.observabilities import (
    Observability,
    Observable,
)
from aircraft_flight_simulator.domain.dynamics.rigid_body_state import RigidBodyState
from aircraft_flight_simulator.domain.powertrain.battery_endgame import (
    BatteryEndgameStage,
)
from aircraft_flight_simulator.domain.powertrain.flight_envelope import FlightEnvelope
from aircraft_flight_simulator.domain.shared.frames import LocalPosition
from tests.unit.domain.control.conftest import MASS_KG


def _decide(
    controller: FlightController,
    rigid_body_state: RigidBodyState,
    target,
    wind,
    observability: Observability,
    envelope,
    battery_endgame_stage: BatteryEndgameStage = BatteryEndgameStage.OK,
    sim_time_s: float = 0.0,
):
    return controller.decide(
        rigid_body_state=rigid_body_state,
        guidance_target=target,
        known_wind=wind,
        observability=observability,
        envelope=envelope,
        battery_endgame_stage=battery_endgame_stage,
        sim_time_s=sim_time_s,
    )


def test_pursues_target_in_waypoint_navigation(
    controller, wind, intact_observability, envelope
):
    en_route_target = GuidanceTarget(
        position=LocalPosition(2.0, 0.0, 0.0),
        commanded_speed_mps=8.0,
        tolerance_radius_m=1.0,
    )
    rigid_body_state = RigidBodyState.at_rest(LocalPosition(0.0, 0.0, 0.0))
    decision = _decide(
        controller,
        rigid_body_state,
        en_route_target,
        wind,
        intact_observability,
        envelope,
    )

    assert decision.fallback is FallbackAction.NONE
    assert not decision.violations
    assert decision.thrust_demand_n > MASS_KG * controller.SEA_LEVEL_GRAVITY_MPS2
    roll, pitch, yaw = decision.attitude_rad
    assert pitch > 0.0
    assert roll == pytest.approx(0.0, abs=1e-12)
    assert yaw == pytest.approx(0.0)


def test_far_target_demand_reports_envelope_violation(
    controller, rigid_body_state_at_rest, target, wind, intact_observability, envelope
):
    decision = _decide(
        controller,
        rigid_body_state_at_rest,
        target,
        wind,
        intact_observability,
        envelope,
    )

    thrust_violations = [
        v for v in decision.violations if v.demanded == decision.thrust_demand_n
    ]
    assert decision.thrust_demand_n > envelope.max_thrust_n
    assert thrust_violations


def test_depleted_battery_cuts_thrust(
    controller, rigid_body_state_at_rest, target, wind, intact_observability, envelope
):
    decision = _decide(
        controller,
        rigid_body_state_at_rest,
        target,
        wind,
        intact_observability,
        envelope,
        battery_endgame_stage=BatteryEndgameStage.DEPLETED,
    )

    assert decision.thrust_demand_n == 0.0
    assert decision.attitude_rad == rigid_body_state_at_rest.orientation_rad


def test_position_degradation_triggers_attitude_hold(
    controller, rigid_body_state_at_rest, target, wind, envelope
):
    observability = Observability.intact().degraded(
        Observable.POSITION, sim_time_s=10.0
    )
    decision = _decide(
        controller,
        rigid_body_state_at_rest,
        target,
        wind,
        observability,
        envelope,
        sim_time_s=11.0,
    )

    assert decision.fallback is FallbackAction.ATTITUDE_HOLD
    assert decision.thrust_demand_n == pytest.approx(
        MASS_KG * controller.SEA_LEVEL_GRAVITY_MPS2
    )
    assert decision.attitude_rad == rigid_body_state_at_rest.orientation_rad


def test_position_recovers_after_recovery_instant(
    controller, rigid_body_state_at_rest, target, wind, envelope
):
    observability = Observability.intact().degraded(
        Observable.POSITION, sim_time_s=10.0, recovery_at_s=20.0
    )
    degraded = _decide(
        controller,
        rigid_body_state_at_rest,
        target,
        wind,
        observability,
        envelope,
        sim_time_s=15.0,
    )
    recovered = _decide(
        controller,
        rigid_body_state_at_rest,
        target,
        wind,
        observability,
        envelope,
        sim_time_s=20.0,
    )

    assert degraded.fallback is FallbackAction.ATTITUDE_HOLD
    assert recovered.fallback is FallbackAction.NONE


def test_no_target_hovers_at_weight(
    controller, rigid_body_state_at_rest, wind, intact_observability, envelope
):
    decision = _decide(
        controller, rigid_body_state_at_rest, None, wind, intact_observability, envelope
    )

    assert decision.thrust_demand_n == pytest.approx(
        MASS_KG * controller.SEA_LEVEL_GRAVITY_MPS2
    )
    assert not decision.violations


def test_reports_thrust_violation_without_clamping(
    controller, rigid_body_state_at_rest, wind, intact_observability
):
    near_target = GuidanceTarget(
        position=LocalPosition(0.5, 0.0, 0.0),
        commanded_speed_mps=8.0,
        tolerance_radius_m=1.0,
    )
    tight_envelope = FlightEnvelope(
        mass_kg=MASS_KG,
        max_thrust_n=1.0,
        max_climb_rate_mps=5.0,
        max_descent_rate_mps=3.0,
        max_horizontal_speed_mps=15.0,
        hoverable=False,
    )
    decision = _decide(
        controller,
        rigid_body_state_at_rest,
        near_target,
        wind,
        intact_observability,
        tight_envelope,
    )

    assert decision.thrust_demand_n > tight_envelope.max_thrust_n
    assert any(v.demanded == decision.thrust_demand_n for v in decision.violations)
