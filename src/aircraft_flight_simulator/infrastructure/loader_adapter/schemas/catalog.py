from pydantic import BaseModel, Field, field_validator

from aircraft_flight_simulator.infrastructure.loader_adapter.schemas.aircraft import (
    AircraftSchema,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.schemas.flight_plan import (
    FlightPlanSchema,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.schemas.simulation_scenario import (
    SimulationScenarioSchema,
)


class CatalogSchema(BaseModel):
    """The whole catalog file — schema v2 of record."""

    schema_version: int = Field(frozen=True, default=2)

    @field_validator("schema_version")
    @classmethod
    def _version_must_be_2(cls, value: int) -> int:
        if value != 2:
            raise ValueError(f"unsupported catalog schema version {value}; expected 2")
        return value

    flight_plans: list[FlightPlanSchema] = Field(default_factory=list)
    aircrafts: list[AircraftSchema] = Field(default_factory=list)
    simulation_scenarios: list[SimulationScenarioSchema] = Field(default_factory=list)
