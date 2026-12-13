import math
from dataclasses import dataclass
from enum import Enum, auto

from aircraft_flight_simulator.domain.dynamics.drag import CubeDrag
from aircraft_flight_simulator.domain.dynamics.propulsor import Propulsor
from aircraft_flight_simulator.domain.powertrain.battery import BatteryState


class EnvelopeDimension(Enum):
    """What was demanded beyond the envelope."""

    THRUST = auto()
    CLIMB_RATE = auto()
    DESCENT_RATE = auto()
    HORIZONTAL_SPEED = auto()


@dataclass(frozen=True, slots=True)
class EnvelopeViolation:
    """An observable per-tick fact: a demand exceeded the envelope.

    Attributes:
        dimension: Which limit was exceeded.
        demanded: The demanded value, in the dimension's unit.
            Negative for descent rates (the magnitude is compared).
        limit: The envelope limit the demand exceeded.
        excess: How far the demand exceeded the limit (same unit,
            oriented the same way as the demand).
    """

    dimension: EnvelopeDimension
    demanded: float
    limit: float
    excess: float


@dataclass(frozen=True, slots=True)
class FlightEnvelope:
    """The performance limits of the aircraft in current conditions.

    Derived per tick from mass, the derated max thrust, the drag model
    and air density (battery voltage enters through the thrust
    derating). ``hoverable`` is False when the derated max thrust cannot
    sustain weight — hovering itself is outside the envelope.
    """

    SEA_LEVEL_GRAVITY_MPS2 = 9.80665

    mass_kg: float
    max_thrust_n: float
    max_climb_rate_mps: float
    max_descent_rate_mps: float
    max_horizontal_speed_mps: float
    hoverable: bool

    @property
    def drag_coefficient(self) -> float:
        """The cube-drag force coefficient the envelope was derived with.

        Reconstructs ``0.5 * CdA * rho`` from the derived limits: the max
        descent rate is the drag-limited freefall, ``v = sqrt(mg / factor)``,
        so ``factor = m * g / v_max_descent``''. Degenerate (dragless)
        envelopes yield zero feedforward drag.
        """
        if self.max_descent_rate_mps == math.inf:
            return 0.0
        return (
            self.mass_kg * self.SEA_LEVEL_GRAVITY_MPS2 / (self.max_descent_rate_mps**2)
        )

    @classmethod
    def derive(
        cls,
        mass_kg: float,
        propulsor: Propulsor,
        battery_state: BatteryState,
        air_density_kg_m3: float,
        drag: CubeDrag,
        derating: float = 1.0,
    ) -> "FlightEnvelope":
        """Derive the envelope for the current tick.

        Thrust beyond weight is available for climb or speed; drag
        (cube model) opposes it. The propulsion rule:
        Battery State -> derated max thrust -> Flight Envelope.
        """
        if mass_kg <= 0.0:
            raise ValueError(f"Mass must be > 0, got {mass_kg}")
        weight_n = mass_kg * cls.SEA_LEVEL_GRAVITY_MPS2
        max_thrust_n = propulsor.max_thrust(battery_state, air_density_kg_m3, derating)
        drag_factor = 0.5 * drag.drag_area_m2 * air_density_kg_m3
        hoverable = max_thrust_n >= weight_n

        if drag_factor <= 0.0:
            climb = math.inf if max_thrust_n > weight_n else (0.0 if hoverable else 0.0)
            return cls(
                mass_kg=mass_kg,
                max_thrust_n=max_thrust_n,
                max_climb_rate_mps=climb,
                max_descent_rate_mps=math.inf,
                max_horizontal_speed_mps=math.inf,
                hoverable=hoverable,
            )

        if max_thrust_n > weight_n:
            max_climb_rate_mps = math.sqrt((max_thrust_n - weight_n) / drag_factor)
        else:
            max_climb_rate_mps = 0.0

        max_descent_rate_mps = math.sqrt(weight_n / drag_factor)

        horizontal_thrust_n = math.sqrt(max(0.0, max_thrust_n**2 - weight_n**2))
        max_horizontal_speed_mps = math.sqrt(horizontal_thrust_n / drag_factor)

        return cls(
            mass_kg=mass_kg,
            max_thrust_n=max_thrust_n,
            max_climb_rate_mps=max_climb_rate_mps,
            max_descent_rate_mps=max_descent_rate_mps,
            max_horizontal_speed_mps=max_horizontal_speed_mps,
            hoverable=hoverable,
        )

    def check(
        self,
        demanded_thrust_n: float | None = None,
        demanded_climb_rate_mps: float | None = None,
        demanded_horizontal_speed_mps: float | None = None,
    ) -> tuple[EnvelopeViolation, ...]:
        """Record the Envelope Violations in a controller demand.

        Every exceeding demand is reported with its excess — never
        silently clamped, and with no deferred consequences attached.
        Descent rates are negative rates; the magnitude is compared
        against the max descent rate (a state of free-fall past the
        terminal rate is a violation).
        """
        violations: list[EnvelopeViolation] = []
        if demanded_thrust_n is not None and demanded_thrust_n > self.max_thrust_n:
            violations.append(
                EnvelopeViolation(
                    dimension=EnvelopeDimension.THRUST,
                    demanded=demanded_thrust_n,
                    limit=self.max_thrust_n,
                    excess=demanded_thrust_n - self.max_thrust_n,
                )
            )
        if (
            demanded_climb_rate_mps is not None
            and demanded_climb_rate_mps > self.max_climb_rate_mps
        ):
            violations.append(
                EnvelopeViolation(
                    dimension=EnvelopeDimension.CLIMB_RATE,
                    demanded=demanded_climb_rate_mps,
                    limit=self.max_climb_rate_mps,
                    excess=demanded_climb_rate_mps - self.max_climb_rate_mps,
                )
            )
        if demanded_climb_rate_mps is not None:
            descent_rate_mps = -demanded_climb_rate_mps
            if descent_rate_mps > self.max_descent_rate_mps:
                violations.append(
                    EnvelopeViolation(
                        dimension=EnvelopeDimension.DESCENT_RATE,
                        demanded=demanded_climb_rate_mps,
                        limit=-self.max_descent_rate_mps,
                        excess=descent_rate_mps - self.max_descent_rate_mps,
                    )
                )
        if (
            demanded_horizontal_speed_mps is not None
            and demanded_horizontal_speed_mps > self.max_horizontal_speed_mps
        ):
            violations.append(
                EnvelopeViolation(
                    dimension=EnvelopeDimension.HORIZONTAL_SPEED,
                    demanded=demanded_horizontal_speed_mps,
                    limit=self.max_horizontal_speed_mps,
                    excess=demanded_horizontal_speed_mps
                    - self.max_horizontal_speed_mps,
                )
            )
        return tuple(violations)
