import math
from dataclasses import dataclass

from aircraft_flight_simulator.domain.dynamics.drag import CubeDrag
from aircraft_flight_simulator.domain.dynamics.propulsor import Propulsor
from aircraft_flight_simulator.domain.powertrain.battery import (
    BatteryModel,
    BatteryState,
)
from aircraft_flight_simulator.domain.powertrain.battery_endgame import (
    BatteryEndgameStage,
)
from aircraft_flight_simulator.domain.powertrain.flight_envelope import FlightEnvelope
from aircraft_flight_simulator.domain.simulation.events import (
    PhysicalFault,
    PhysicalFaultKind,
)


@dataclass(slots=True)
class Powertrain:
    """Battery model + Propulsor + base power draw: the energy/actuation path.

    The aggregate is runtime state owned by the run: the Battery State
    evolves tick by tick from the demand history, and Physical Fault
    multipliers compose multiplicatively.

    Attributes:
        battery_model: The OCV discharge model.
        propulsor: The aggregate virtual actuator.
        base_power_watts: Avionics/base electrical draw [W] (always on).
        propulsive_efficiency: Electrical-to-mechanical conversion [0, 1].
        actuator_disk_area_m2: Total rotor disk area [m²] — sets the
            induced power of a given thrust (momentum theory).
    """

    battery_model: BatteryModel
    propulsor: Propulsor
    base_power_watts: float
    propulsive_efficiency: float
    actuator_disk_area_m2: float
    battery_state: BatteryState
    previous_delivered_thrust_n: float = 0.0
    _resistance_multiplier: float = 1.0
    _capacity_multiplier: float = 1.0
    _derating: float = 1.0
    _warning_soc_ratio: float = 0.30
    _critical_soc_ratio: float = 0.20

    def as_new_run(self) -> "Powertrain":
        """A fresh copy for a new run: full battery, no demand, no faults.

        The Powertrain is runtime state; a run drains it and composes
        Physical Fault multipliers into it. A scenario that reuses an
        aircraft catalog entry for another run must start from this
        reset copy so identical inputs produce identical runs
        (Random Seed determinism).
        """
        return Powertrain(
            battery_model=self.battery_model,
            propulsor=self.propulsor,
            base_power_watts=self.base_power_watts,
            propulsive_efficiency=self.propulsive_efficiency,
            actuator_disk_area_m2=self.actuator_disk_area_m2,
            battery_state=self.battery_model.initial_state,
        )

    def record_delivered_thrust(self, thrust_n: float) -> None:
        """Record the delivered thrust of this tick.

        Discharge happens next tick from this delivered thrust — it is
        an input to the battery's future, never a function of assumed
        kinematics.
        """
        self.previous_delivered_thrust_n = max(0.0, thrust_n)

    def discharge(self, dt: float, air_density_kg_m3: float) -> None:
        """Discharge the battery over one tick [s] from the previous demand.

        Power draw = base power + induced power of the demanded thrust
        (actuator disk: P_i = T * sqrt(T / (2 * rho * A))) over the
        propulsive efficiency. Battery-fault resistance/capacity
        multipliers compose multiplicatively into the discharge.
        """
        power_watts = self.base_power_watts + self._induced_power_watts(
            self.previous_delivered_thrust_n, air_density_kg_m3
        )
        self.battery_state = self.battery_model.discharge(
            self.battery_state,
            power_draw_watts=power_watts,
            dt=dt,
            resistance_multiplier=self._resistance_multiplier,
            capacity_multiplier=self._capacity_multiplier,
        )

    def _induced_power_watts(self, thrust_n: float, air_density_kg_m3: float) -> float:
        if thrust_n <= 0.0 or air_density_kg_m3 <= 0.0:
            return 0.0
        disk_area = max(self.actuator_disk_area_m2, 1e-6)
        efficiency = min(max(self.propulsive_efficiency, 1e-6), 1.0)
        induced_velocity = math.sqrt(thrust_n / (2.0 * air_density_kg_m3 * disk_area))
        return (thrust_n * induced_velocity) / efficiency

    def apply_physical_fault(self, fault: PhysicalFault) -> None:
        """Retrofit a mid-run failure onto the model.

        Battery fault multipliers and Propulsor Derating compose
        multiplicatively; magnitudes are the fractional change of their
        kind (derating fraction in [0, 1], resistance/capacity losses in
        [0, 1] of the healthy value, gains in resistance in [0, +)).
        """
        if fault.kind is PhysicalFaultKind.PROPULSOR_DERATING:
            derating = min(max(fault.magnitude, 0.0), 1.0)
            self._derating *= 1.0 - derating
        elif fault.kind is PhysicalFaultKind.BATTERY_RESISTANCE_LOSS:
            if fault.magnitude < 0.0:
                raise ValueError(
                    f"Battery resistance loss must be >= 0, got {fault.magnitude}"
                )
            self._resistance_multiplier *= 1.0 + fault.magnitude
        elif fault.kind is PhysicalFaultKind.BATTERY_CAPACITY_LOSS:
            if not (0.0 <= fault.magnitude <= 1.0):
                raise ValueError(
                    f"Battery capacity loss must be in [0, 1], got {fault.magnitude}"
                )
            self._capacity_multiplier *= 1.0 - fault.magnitude
        else:
            raise ValueError(f"Unknown physical fault kind: {fault.kind}")

    @property
    def derating(self) -> float:
        """The composed Propulsor Derating (1.0 = healthy)."""
        return self._derating

    def max_thrust(self, air_density_kg_m3: float) -> float:
        """Derated maximum thrust [N]: Battery State -> max thrust."""
        return self.propulsor.max_thrust(
            self.battery_state, air_density_kg_m3, self._derating
        )

    def actuate(
        self,
        commanded_thrust_n: float,
        attitude_rad: tuple[float, float, float],
        air_density_kg_m3: float,
    ):
        """The Propulsor actuation of a controller demand this tick."""
        return self.propulsor.actuate(
            commanded_thrust_n=commanded_thrust_n,
            attitude_rad=attitude_rad,
            battery_state=self.battery_state,
            air_density=air_density_kg_m3,
            derating=self._derating,
        )

    def flight_envelope(
        self, mass_kg: float, air_density_kg_m3: float, drag: CubeDrag
    ) -> FlightEnvelope:
        """Derive the Flight Envelope for the current tick.

        Battery State -> available power -> max thrust -> Flight
        Envelope: the powertrain rule.
        """
        return FlightEnvelope.derive(
            mass_kg=mass_kg,
            propulsor=self.propulsor,
            battery_state=self.battery_state,
            air_density_kg_m3=air_density_kg_m3,
            drag=drag,
            derating=self._derating,
        )

    @property
    def battery_endgame_stage(self) -> BatteryEndgameStage:
        """Map a state of charge to its Battery Endgame stage.

        Zero SoC is definitive depletion: no capacity remains to convert
        into thrust, whatever the thresholds.
        """
        if self.battery_state.soc_ratio <= 0.0:
            return BatteryEndgameStage.DEPLETED
        if self.battery_state.soc_ratio <= self._critical_soc_ratio:
            return BatteryEndgameStage.CRITICAL
        if self.battery_state.soc_ratio <= self._warning_soc_ratio:
            return BatteryEndgameStage.WARNING
        return BatteryEndgameStage.OK
