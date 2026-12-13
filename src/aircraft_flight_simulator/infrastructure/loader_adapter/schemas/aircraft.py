from pydantic import BaseModel, Field, model_validator


class BatterySchema(BaseModel):
    """The battery model parameters."""

    capacity_mah: float = Field(gt=0.0)
    nominal_voltage: float = Field(gt=0.0)
    full_charge_voltage: float = Field(gt=0.0)
    discharge_cutoff_voltage: float = Field(ge=0.0)
    internal_resistance_ohm: float = Field(ge=0.0)

    @model_validator(mode="after")
    def _cutoff_below_full(self) -> "BatterySchema":
        if self.discharge_cutoff_voltage >= self.full_charge_voltage:
            raise ValueError(
                "discharge cutoff voltage must be below the full charge voltage"
            )
        return self


class AirframeSchema(BaseModel):
    """The Aircraft airframe: mass properties and the drag model."""

    mass_kg: float = Field(gt=0.0)
    drag_area_m2: float = Field(ge=0.0)


class PropulsorSchema(BaseModel):
    """The Propulsor reference conditions."""

    base_max_thrust_n: float = Field(gt=0.0)
    reference_voltage_v: float = Field(gt=0.0)
    reference_air_density: float = Field(gt=0.0, default=1.225)


class PowertrainSchema(BaseModel):
    """The energy/actuation path: battery + propulsor + conversion."""

    battery: BatterySchema
    propulsor: PropulsorSchema
    base_power_watts: float = Field(ge=0.0)
    propulsive_efficiency: float = Field(gt=0.0, le=1.0)
    actuator_disk_area_m2: float = Field(gt=0.0)


class VehicleIdentitySchema(BaseModel):
    """The Vehicle Identity bookkeeping authored with the aircraft."""

    system_id: int = Field(ge=1, le=255)
    component_id: int = Field(ge=1, le=255)


class AircraftSchema(BaseModel):
    """One aircraft catalog entry: name + identity + airframe + powertrain.

    Performance numbers are not authored (the Flight Envelope is
    derived, never config); identity is bookkeeping, not
    physics.
    """

    name: str
    identity: VehicleIdentitySchema
    airframe: AirframeSchema
    powertrain: PowertrainSchema
