import aircraft_flight_simulator.infrastructure.output_adapter.csv
import aircraft_flight_simulator.infrastructure.output_adapter.debug
import aircraft_flight_simulator.infrastructure.output_adapter.mavlink  # noqa: F401
from aircraft_flight_simulator.infrastructure.output_adapter.registry import (
    OutputObserverRegistry,
)

__all__ = ["csv", "debug", "mavlink", "OutputObserverRegistry"]
