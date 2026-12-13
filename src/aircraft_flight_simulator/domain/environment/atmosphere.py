import math
from dataclasses import dataclass

ISA_LAPSE_RATE_K_PER_M = 0.0065
ISA_GRAVITY_MPS2 = 9.80665
ISA_GAS_CONSTANT_J_KG_K = 287.05
ISA_SEA_LEVEL_PRESSURE_HPA = 1013.25


_KELVIN_OFFSET = 273.15
_BAROMETRIC_EXPONENT = (
    ISA_GRAVITY_MPS2 / (ISA_GAS_CONSTANT_J_KG_K * ISA_LAPSE_RATE_K_PER_M) - 1.0
)


@dataclass(frozen=True, slots=True)
class Atmosphere:
    """The Atmosphere at the Origin: altitude-conditioned air properties.

    Constructed from the authored Environment Initial Conditions (ground
    temperature; ground pressure defaults to the ISA sea-level value).
    Pure and stateless: the Atmosphere evolves during flight only through
    new observations of Actual Wind — never through this value object.

    Attributes:
        ground_temperature_c: Temperature at the Origin [°C].
        ground_pressure_hpa: Pressure at the Origin [hPa].
    """

    ground_temperature_c: float
    ground_pressure_hpa: float = ISA_SEA_LEVEL_PRESSURE_HPA

    def temperature_at(self, relative_altitude_m: float) -> float:
        """Air temperature [°C] at a Relative Altitude above the Origin [m]."""
        return self.ground_temperature_c - ISA_LAPSE_RATE_K_PER_M * relative_altitude_m

    def air_density_at(self, relative_altitude_m: float) -> float:
        """Air density [kg/m³] at a Relative Altitude above the Origin [m].

        ISA barometric profile anchored at the Origin's ground conditions:

        ``rho(z) = rho0 * (T(z) / T0) ** (g/(R*L) - 1)``
        """
        t0_k = self.ground_temperature_c + _KELVIN_OFFSET
        tz_k = self.temperature_at(relative_altitude_m) + _KELVIN_OFFSET
        tz_k = max(tz_k, 1.0)
        t0_k = max(t0_k, 1.0)
        rho0 = (100.0 * self.ground_pressure_hpa) / (ISA_GAS_CONSTANT_J_KG_K * t0_k)
        return rho0 * math.pow(tz_k / t0_k, _BAROMETRIC_EXPONENT)
