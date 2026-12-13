from aircraft_flight_simulator.domain.exceptions import AdapterConfigError
from aircraft_flight_simulator.infrastructure.output_adapter.mavlink.tlog_output_observer import (
    TLogOutputObserver,
)
from aircraft_flight_simulator.infrastructure.output_adapter.registry import (
    OutputObserverRegistry,
)


@OutputObserverRegistry.register("tlog")
def create_tlog_observer(args: dict) -> TLogOutputObserver:
    """Standalone module-level factory function."""
    output_file = args.get("output_file")
    if output_file is None:
        raise AdapterConfigError(
            "output_file config should be specified for tlog output mode"
        )
    heartbeat_interval_s = _heartbeat_interval(args)
    return TLogOutputObserver(
        output_file=output_file, heartbeat_interval_s=heartbeat_interval_s
    )


def _heartbeat_interval(args: dict) -> float:
    value = args.get("heartbeat_interval")
    if value is None:
        return 1.0
    try:
        interval = float(value)
    except ValueError:
        raise AdapterConfigError(
            f"Invalid heartbeat interval '{value}': expected a number of seconds"
        ) from None
    if interval <= 0.0:
        raise AdapterConfigError(f"Heartbeat interval must be > 0, got {interval}")
    return interval
