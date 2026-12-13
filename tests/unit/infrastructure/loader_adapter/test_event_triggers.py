import pytest
from pydantic import ValidationError

from aircraft_flight_simulator.domain.simulation.events import (
    CapabilityDegradation,
    CapabilityDegradationKind,
    ProgressionPercentage,
    RandomTrigger,
    TimeTrigger,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.scenario_loader import (
    YamlSimulationScenarioLoader,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.schemas import (
    CapabilityDegradationEventSchema,
    EventTriggerSchema,
)


def test_event_trigger_schema_accepts_sim_time_ms():
    schema = CapabilityDegradationEventSchema(
        event="capability_degradation",
        kind="gps_loss",
        trigger=EventTriggerSchema(sim_time_ms=70.0),
    )
    loader = YamlSimulationScenarioLoader(catalog_path="unused.yaml")
    event = loader._map_event(schema)
    assert isinstance(event, CapabilityDegradation)
    assert event.kind is CapabilityDegradationKind.GPS_LOSS
    assert event.trigger == TimeTrigger(sim_time_s=0.07)


def test_event_trigger_schema_accepts_progression_percentage():
    schema = CapabilityDegradationEventSchema(
        event="capability_degradation",
        kind="gps_loss",
        trigger=EventTriggerSchema(progression_percentage=50),
    )
    loader = YamlSimulationScenarioLoader(catalog_path="unused.yaml")
    event = loader._map_event(schema)
    assert event.trigger == ProgressionPercentage(percentage=50.0)


def test_event_trigger_schema_accepts_random():
    schema = CapabilityDegradationEventSchema(
        event="capability_degradation",
        kind="gps_loss",
        trigger=EventTriggerSchema(random=None),
    )
    loader = YamlSimulationScenarioLoader(catalog_path="unused.yaml")
    event = loader._map_event(schema)
    assert event.trigger == RandomTrigger()


def test_event_trigger_schema_rejects_multiple_modes():
    with pytest.raises(ValidationError):
        EventTriggerSchema(sim_time_ms=70.0, progression_percentage=50)
