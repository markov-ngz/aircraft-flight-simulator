import pytest

from aircraft_flight_simulator.domain.control.flight_controller import (
    ControllerTuning,
    FlightController,
)
from aircraft_flight_simulator.domain.control.observabilities import Observability
from aircraft_flight_simulator.domain.dynamics.rigid_body_state import RigidBodyState
from aircraft_flight_simulator.domain.navigation.guidance import GuidanceTarget
from aircraft_flight_simulator.domain.powertrain.flight_envelope import FlightEnvelope
from aircraft_flight_simulator.domain.shared.frames import (
    LocalPosition,
    WindVector,
)

MASS_KG = 2.0
DT_S = 0.05
MAX_LOOP_TICKS = 20_000


@pytest.fixture
def tuning() -> ControllerTuning:
    return ControllerTuning(speed_gain=1.5, vertical_gain=2.0)


@pytest.fixture
def hover_threshold_mps() -> float:
    return 0.3


@pytest.fixture
def controller(tuning: ControllerTuning) -> FlightController:
    return FlightController(tuning=tuning)


@pytest.fixture
def envelope() -> FlightEnvelope:
    return FlightEnvelope(
        mass_kg=MASS_KG,
        max_thrust_n=80.0,
        max_climb_rate_mps=5.0,
        max_descent_rate_mps=3.0,
        max_horizontal_speed_mps=15.0,
        hoverable=True,
    )


@pytest.fixture
def rigid_body_state_at_rest() -> RigidBodyState:
    return RigidBodyState.at_rest(LocalPosition(0.0, 0.0, 0.0))


@pytest.fixture
def target() -> GuidanceTarget:
    return GuidanceTarget(
        position=LocalPosition(40.0, 0.0, 10.0),
        commanded_speed_mps=8.0,
        tolerance_radius_m=1.0,
    )


@pytest.fixture
def wind() -> WindVector:
    return WindVector(0.0, 0.0, 0.0)


@pytest.fixture
def intact_observability() -> Observability:
    return Observability.intact()
