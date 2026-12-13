from aircraft_flight_simulator.domain.exceptions import AdapterConfigError
from aircraft_flight_simulator.infrastructure.output_adapter.mavlink.create_tlog_observer import (
    _heartbeat_interval,
)
from aircraft_flight_simulator.infrastructure.output_adapter.mavlink.mavlink_output_observer import (
    MavlinkOutputObserver,
)
from aircraft_flight_simulator.infrastructure.output_adapter.registry import (
    OutputObserverRegistry,
)


@OutputObserverRegistry.register("mavlink")
def create_mavlink_observer(args: dict) -> MavlinkOutputObserver:
    """Standalone module-level factory function."""
    target_host = args.get("target_host")
    if target_host is None:
        raise AdapterConfigError("target_host argument must be specified")

    raw_port = args.get("target_port")
    if raw_port is None:
        raise AdapterConfigError("target_port argument must be specified")
    try:
        target_port = int(raw_port)
    except ValueError:
        raise AdapterConfigError(
            f"Invalid target port '{raw_port}': expected an integer"
        ) from None

    return MavlinkOutputObserver(
        target_host=target_host,
        target_port=target_port,
        heartbeat_interval_s=_heartbeat_interval(args),
    )
