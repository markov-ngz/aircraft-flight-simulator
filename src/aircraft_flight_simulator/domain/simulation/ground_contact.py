from dataclasses import dataclass
from enum import Enum, auto

from aircraft_flight_simulator.domain.dynamics.rigid_body_state import RigidBodyState
from aircraft_flight_simulator.domain.navigation.flight_plan import Origin


class GroundContactKind(Enum):
    """What happened at the Ground plane."""

    TOUCHDOWN = auto()
    IMPACT = auto()


@dataclass(frozen=True, slots=True)
class GroundContact:
    """A distinct ground-contact sim event, for the run lifecycle to consume.

    Attributes:
        kind: Touchdown (ABORTED context) or Impact (FAILED context),
            classified by the controlled-descent threshold.
        descent_rate_mps: Rate of descent at contact [m/s] (positive
            magnitude; the Local Frame velocity component was negative).
    """

    kind: GroundContactKind
    descent_rate_mps: float


class GroundContactResolver:
    @classmethod
    def resolve(
        cls,
        origin: Origin,
        rigid_body_state: RigidBodyState,
        controlled_descent_threshold_mps: float,
    ) -> GroundContact | None:
        """
        Resolve if there was a ground contact.

        No ground contact returns None
        """

        altitude_amsl_m = origin.altitude_amsl_m + rigid_body_state.position.z_up_m
        if altitude_amsl_m >= 0.0:
            return None

        # negative z is positive descent when falling
        descent_rate_mps = -rigid_body_state.velocity.z_up_mps

        if descent_rate_mps <= controlled_descent_threshold_mps:
            kind = GroundContactKind.TOUCHDOWN
        else:
            kind = GroundContactKind.IMPACT

        ground_contact = GroundContact(kind=kind, descent_rate_mps=descent_rate_mps)

        return ground_contact
