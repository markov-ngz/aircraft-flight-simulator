import csv

from aircraft_flight_simulator.domain import AdapterConfigError
from aircraft_flight_simulator.infrastructure.output_adapter.csv.csv_config import (
    CsvConfig,
)
from aircraft_flight_simulator.infrastructure.output_adapter.csv.csv_output_observer import (
    CsvOutputObserver,
)
from aircraft_flight_simulator.infrastructure.output_adapter.registry import (
    OutputObserverRegistry,
)


@OutputObserverRegistry.register("csv")
def create_csv_observer(args: dict) -> CsvOutputObserver:
    """Standalone module-level factory function."""

    output_file = args.get("output_file")
    if output_file is None:
        raise AdapterConfigError(
            "--output-file config should be specified for csv output mode"
        )

    quoting = parse_quoting(args.get("quoting", "minimal"))

    csv_config = CsvConfig(
        delimiter=args.get("delimiter", ","),
        header=args.get("header", True),
        encoding=args.get("encoding", "utf-8"),
        quoting=quoting,
        quotechar=args.get("quotechar", '"'),
        escapechar=args.get("escapechar", None),
        doublequote=args.get("doublequote", True),
        lineterminator=args.get("lineterminator", "\n"),
    )
    return CsvOutputObserver(output_file=output_file, config=csv_config)


CSV_QUOTING_MODES = {
    "minimal": csv.QUOTE_MINIMAL,
    "all": csv.QUOTE_ALL,
    "nonnumeric": csv.QUOTE_NONNUMERIC,
    "none": csv.QUOTE_NONE,
}


def parse_quoting(value: str | int) -> int:
    """Convert a quoting string into a csv quoting constant."""

    choices = ", ".join(CSV_QUOTING_MODES)

    if isinstance(value, int):
        return value

    try:
        return CSV_QUOTING_MODES[value.lower()]
    except KeyError as e:
        raise AdapterConfigError(
            f"Invalid CSV quoting mode '{value}'. Expected one of: {choices}"
        ) from e
