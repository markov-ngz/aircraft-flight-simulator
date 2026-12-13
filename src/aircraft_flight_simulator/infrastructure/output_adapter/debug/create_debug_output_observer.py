from aircraft_flight_simulator.infrastructure.output_adapter.debug.debug_output_observer import (
    DebugOutputObserver,
)
from aircraft_flight_simulator.infrastructure.output_adapter.registry import (
    OutputObserverRegistry,
)


@OutputObserverRegistry.register("debug")
def create_debug_output_observer(args: dict) -> DebugOutputObserver:
    return DebugOutputObserver()
