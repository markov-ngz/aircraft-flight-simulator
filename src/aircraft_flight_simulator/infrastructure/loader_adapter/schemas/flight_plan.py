from pydantic import BaseModel, Field, field_validator


class GeodeticPositionSchema(BaseModel):
    """A Geodetic Position: WGS-84 latitude/longitude + altitude AMSL [m]."""

    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)
    altitude_amsl: float


class WaypointSchema(GeodeticPositionSchema):
    """An authored Waypoint: geodetic position + navigation constraints."""

    commanded_speed_mps: float = Field(gt=0.0)
    tolerance_radius_m: float = Field(gt=0.0)
    hold_time_s: float = Field(default=0.0, ge=0.0)


class OriginSchema(GeodeticPositionSchema):
    """The Origin of the scenario's Local Frame."""


class FlightPlanSchema(BaseModel):
    """A Flight Plan: the Origin and the ordered waypoints.

    No environment, no aircraft, no events — pure navigation data.
    """

    name: str
    origin: OriginSchema
    waypoints: list[WaypointSchema] = Field(min_length=1)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("flight plan name must not be blank")
        return value
