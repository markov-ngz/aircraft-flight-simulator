from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator


class WindVectorNedSchema(BaseModel):
    """The authored steady wind, in NED components [m/s].

    NED lives in the authored schema and nowhere else; the
    loader flips it to the Up-positive Local Frame exactly once.
    """

    n: float
    e: float
    d: float


class EnvironmentInitialConditionsSchema(BaseModel):
    """The authored Environment Initial Conditions of a scenario.

    The steady wind key is renamed from the legacy ``wind_vector_ned``;
    it is authored in NED and flipped once in the loader.
    """

    steady_wind_ned: WindVectorNedSchema
    ground_temperature_c: float
    ground_pressure_hpa: float = Field(gt=0.0, default=1013.25)


class ScenarioConfigSchema(BaseModel):
    """The scenario configuration overrides the catalog may author.

    The battery thresholds (SoC warning/critical) are required; every
    other value falls back to the application-owned defaults.
    """

    hover_threshold_mps: float | None = Field(default=None, ge=0.0)
    rtl_speed_mps: float | None = Field(default=None, gt=0.0)
    emergency_descent_speed_mps: float | None = Field(default=None, gt=0.0)
    re_estimation_lag_s: float | None = Field(default=None, ge=0.0)
    sustained_violation_duration_s: float | None = Field(default=None, gt=0.0)
    controlled_descent_threshold_mps: float | None = Field(default=None, ge=0.0)
    fallback_target_tolerance_m: float | None = Field(default=None, gt=0.0)
    controller_speed_gain: float | None = Field(default=None, gt=0.0)
    controller_vertical_gain: float | None = Field(default=None, gt=0.0)


class EventTriggerSchema(BaseModel):
    """Trigger specification for a scheduled event."""

    sim_time_s: float | None = Field(default=None, ge=0.0)
    sim_time_ms: float | None = Field(default=None, ge=0.0)
    progression_percentage: float | None = Field(default=None, ge=0.0, le=100.0)
    random: None = None

    @model_validator(mode="after")
    def _exactly_one_trigger_mode(self) -> "EventTriggerSchema":
        fields_set = self.model_fields_set
        modes = [
            key
            for key in ("sim_time_s", "sim_time_ms", "progression_percentage", "random")
            if key in fields_set
        ]
        if len(modes) != 1:
            raise ValueError(
                "trigger must specify exactly one of: sim_time_s, sim_time_ms, progression_percentage, random"
            )
        return self


class _TriggeredEventMixin(BaseModel):
    sim_time_s: float | None = Field(default=None, ge=0.0)
    trigger: EventTriggerSchema | None = None

    @model_validator(mode="after")
    def _require_time_or_trigger(self) -> "_TriggeredEventMixin":
        if (self.sim_time_s is None) == (self.trigger is None):
            raise ValueError(
                "event must specify either sim_time_s or trigger, not both"
            )
        return self


class WindGustEventSchema(_TriggeredEventMixin):
    """A scheduled Wind Gust."""

    event: Literal["wind_gust"]
    wind_ned: WindVectorNedSchema
    duration_s: float | None = Field(default=None, gt=0.0)


class PhysicalFaultEventSchema(_TriggeredEventMixin):
    """A scheduled Physical Fault: kind + fractional magnitude.

    Magnitude is the fractional change of its kind: derating fraction
    [0, 1] of maximum thrust, fractional resistance increase [0, +)
    or fractional capacity loss [0, 1].
    """

    event: Literal["physical_fault"]
    kind: str
    magnitude: float = Field(ge=0.0)


class CapabilityDegradationEventSchema(_TriggeredEventMixin):
    """A scheduled Capability Degradation: discrete observability loss."""

    event: Literal["capability_degradation"]
    kind: str


ScheduledEventSchema = Annotated[
    WindGustEventSchema | PhysicalFaultEventSchema | CapabilityDegradationEventSchema,
    Field(discriminator="event"),
]


class SimulationScenarioSchema(BaseModel):
    """One Simulation Scenario: references + ICs + events + random_seed + config.

    The executable setup named in the catalog.
    """

    name: str
    flight_plan: str
    aircraft: str
    random_seed: int
    environment: EnvironmentInitialConditionsSchema
    config: ScenarioConfigSchema
    events: list[ScheduledEventSchema] = Field(default_factory=list)
