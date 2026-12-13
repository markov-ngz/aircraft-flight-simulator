from dataclasses import dataclass

_WATT_HOURS_PER_MILLIAMPERE_HOUR = 1.0 / 1000.0 / 3600.0
_WATTS_HOUR_FACTOR = 1.0 / 3.6


@dataclass(frozen=True, slots=True)
class BatteryState:
    """The battery's electrical condition at a moment in time.

    State of charge (one concept, here the SoC ratio in
    [0.0, 1.0]) and pack voltage (the loaded terminal voltage [V]).

    Owned by the Powertrain; derived from the battery model and the
    power draw — never authored directly beyond the initial charge.
    """

    soc_ratio: float
    voltage_v: float

    @property
    def is_depleted(self) -> bool:
        """True when no capacity remains (zero SoC: loss of thrust)."""
        return self.soc_ratio <= 0.0


@dataclass(frozen=True, slots=True)
class BatteryModel:
    """The battery half of the Powertrain aggregate.

    All parameters are explicit inputs so that PhysicalFault multipliers
    (battery resistance/capacity loss) compose multiplicatively.

    Attributes:
        capacity_mah: Total pack capacity [mAh].
        nominal_voltage: Nominal pack voltage [V] — the conversion
            between demanded energy and charge drain.
        full_charge_voltage: Open-circuit voltage at SoC = 1 [V].
        discharge_cutoff_voltage: Open-circuit voltage at SoC = 0 [V].
        internal_resistance_ohm: Internal resistance [Ω] — causes the
            O(I) voltage sag under load.
    """

    capacity_mah: float
    nominal_voltage: float
    full_charge_voltage: float
    discharge_cutoff_voltage: float
    internal_resistance_ohm: float

    def __post_init__(self) -> None:
        if self.capacity_mah <= 0.0:
            raise ValueError(f"Battery capacity must be > 0, got {self.capacity_mah}")
        if self.nominal_voltage <= 0.0:
            raise ValueError(
                f"Battery nominal voltage must be > 0, got {self.nominal_voltage}"
            )

    @property
    def initial_state(self) -> BatteryState:
        """Fully charged BatteryState (SoC = 1, open-circuit voltage)."""
        return BatteryState(soc_ratio=1.0, voltage_v=self.full_charge_voltage)

    def open_circuit_voltage(self, soc_ratio: float) -> float:
        """Open-circuit pack voltage [V] from the SoC ratio [0, 1] (linear model)."""
        soc = min(1.0, max(0.0, soc_ratio))
        return self.discharge_cutoff_voltage + soc * (
            self.full_charge_voltage - self.discharge_cutoff_voltage
        )

    def discharge(
        self,
        state: BatteryState,
        power_draw_watts: float,
        dt: float,
        resistance_multiplier: float = 1.0,
        capacity_multiplier: float = 1.0,
    ) -> BatteryState:
        """Discharge the battery for one tick [s] and return the new BatteryState.

        The effective resistance/capacity (their product with the
        multipliers) mutate faulted packs multiplicatively; SoC is
        measured against the *effective* capacity so a capacity-loss
        fault retrofits a real failure mid-run.

        Depleted batteries stay depleted: SoC is floored at 0 and the
        terminal voltage collapses to the cutoff.
        """
        if dt < 0.0:
            raise ValueError(f"dt must be >= 0, got {dt}")
        effective_capacity_mah = max(
            self.capacity_mah * max(0.0, capacity_multiplier), 1e-9
        )
        effective_resistance_ohm = max(
            self.internal_resistance_ohm * max(0.0, resistance_multiplier), 0.0
        )

        soc = min(1.0, max(0.0, state.soc_ratio))
        remaining_mah = soc * effective_capacity_mah

        power_w = max(0.0, power_draw_watts)
        if power_w == 0.0 or remaining_mah <= 0.0 or dt == 0.0:
            return BatteryState(
                soc_ratio=remaining_mah / effective_capacity_mah,
                voltage_v=self._terminal_voltage(
                    remaining_mah,
                    power_w,
                    effective_capacity_mah,
                    effective_resistance_ohm,
                ),
            )

        drain_mah = power_w * dt * _WATTS_HOUR_FACTOR / self.nominal_voltage
        next_remaining_mah = max(0.0, remaining_mah - drain_mah)

        return BatteryState(
            soc_ratio=next_remaining_mah / effective_capacity_mah,
            voltage_v=self._terminal_voltage(
                next_remaining_mah,
                power_w,
                effective_capacity_mah,
                effective_resistance_ohm,
            ),
        )

    def _terminal_voltage(
        self,
        remaining_mah: float,
        power_draw_watts: float,
        capacity_mah: float,
        resistance_ohm: float,
    ) -> float:
        """Loaded terminal voltage [V]: OCV(SoC) minus the O(I) sag."""
        ocv = self.open_circuit_voltage(remaining_mah / capacity_mah)
        current_amps = power_draw_watts / self.nominal_voltage
        return max(0.0, ocv - current_amps * resistance_ohm)
