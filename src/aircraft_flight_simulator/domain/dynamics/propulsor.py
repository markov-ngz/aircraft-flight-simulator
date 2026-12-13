import math
from dataclasses import dataclass

from aircraft_flight_simulator.domain.powertrain.battery import BatteryState

SEA_LEVEL_AIR_DENSITY_KG_M3 = 1.225


@dataclass(frozen=True, slots=True)
class Propulsion:
    """The result of one Propulsor actuation.

    Attributes:
        force_n: Thrust force along the body up-axis, expressed in the
            Local Frame [N] (x=North, y=East, z=Up).
        delivered_thrust_n: Thrust magnitude actually delivered [N].
        max_thrust_n: The derated maximum thrust [N] this tick.
        is_saturated: True when the demand exceeded the derated maximum
            and was clamped — the Flight Envelope records the
            Envelope Violation from this fact.
    """

    force_n: tuple[float, float, float]
    delivered_thrust_n: float
    max_thrust_n: float
    is_saturated: bool


@dataclass(frozen=True, slots=True)
class Propulsor:
    """The aggregate virtual propulsor of the aircraft.

    Attributes:
        base_max_thrust_n: Maximum thrust at reference conditions [N].
        reference_voltage_v: Battery voltage the base maximum assumes [V].
        reference_air_density: Air density the base maximum assumes [kg/m^3].
    """

    base_max_thrust_n: float
    reference_voltage_v: float
    reference_air_density: float = SEA_LEVEL_AIR_DENSITY_KG_M3

    def __post_init__(self) -> None:
        if self.base_max_thrust_n <= 0.0:
            raise ValueError(
                f"Base max thrust must be > 0, got {self.base_max_thrust_n}"
            )
        if self.reference_voltage_v <= 0.0:
            raise ValueError(
                f"Reference voltage must be > 0, got {self.reference_voltage_v}"
            )
        if self.reference_air_density <= 0.0:
            raise ValueError(
                f"Reference air density must be > 0, got {self.reference_air_density}"
            )

    def max_thrust(
        self,
        battery_state: BatteryState,
        air_density: float,
        derating: float = 1.0,
    ) -> float:
        """Derated maximum thrust [N]: voltage x density x fault derating.

        The three factors compose multiplicatively:
        ``base_max_thrust * voltage_factor * density_factor * derating``.
        ``derating`` is the composed Propulsor Derating from Physical
        Faults (1.0 = healthy; 0.0 = total thrust loss).
        """
        voltage_factor = min(
            1.0, max(0.0, battery_state.voltage_v) / self.reference_voltage_v
        )
        density_factor = min(1.0, max(0.0, air_density) / self.reference_air_density)
        return (
            self.base_max_thrust_n
            * voltage_factor
            * density_factor
            * max(0.0, derating)
        )

    def actuate(
        self,
        commanded_thrust_n: float,
        attitude_rad: tuple[float, float, float],
        battery_state: BatteryState,
        air_density: float,
        derating: float = 1.0,
    ) -> Propulsion:
        """Commanded thrust + attitude -> force along the body up-axis.

        The commanded thrust is clamped to the derated maximum; the
        clamp is reported via ``is_saturated`` so the Flight Envelope
        can record the Envelope Violation.
        """
        max_thrust_n = self.max_thrust(battery_state, air_density, derating)
        demanded = max(0.0, commanded_thrust_n)
        delivered = min(demanded, max_thrust_n)
        is_saturated = demanded > max_thrust_n

        roll_rad, pitch_rad, yaw_rad = attitude_rad
        cos_roll, sin_roll = math.cos(roll_rad), math.sin(roll_rad)
        cos_pitch, sin_pitch = math.cos(pitch_rad), math.sin(pitch_rad)
        cos_yaw, sin_yaw = math.cos(yaw_rad), math.sin(yaw_rad)
        body_up_north = cos_yaw * sin_pitch * cos_roll + sin_yaw * sin_roll
        body_up_east = sin_yaw * sin_pitch * cos_roll - cos_yaw * sin_roll
        body_up_up = cos_pitch * cos_roll

        return Propulsion(
            force_n=(
                delivered * body_up_north,
                delivered * body_up_east,
                delivered * body_up_up,
            ),
            delivered_thrust_n=delivered,
            max_thrust_n=max_thrust_n,
            is_saturated=is_saturated,
        )
