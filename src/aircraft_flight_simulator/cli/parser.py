import argparse
from argparse import Namespace
from pathlib import Path


class KeyValueDictAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if not values:
            setattr(namespace, self.dest, {})
            return

        result: dict[str, str] = {}
        for item in values.split(","):
            item = item.strip()
            if not item:
                continue
            if "=" not in item:
                parser.error(
                    f"Invalid {option_string} entry {item!r}: expected format key=value"
                )
            key, val = item.split("=", 1)
            key = key.strip()
            if not key:
                parser.error(
                    f"Invalid {option_string} entry {item!r}: key cannot be empty"
                )
            result[key] = val.strip()

        setattr(namespace, self.dest, result)


class CLIParser:
    """Parses and validates command-line arguments."""

    @staticmethod
    def build_parser() -> argparse.ArgumentParser:
        """Build the top-level CLI parser and subcommands."""
        logging_parent = argparse.ArgumentParser(add_help=False)
        logging_parent.add_argument(
            "--verbose",
            action="store_true",
            help="Enable verbose console output.",
        )
        logging_parent.add_argument(
            "--log-level",
            type=str,
            default="INFO",
            choices=["DEBUG", "INFO", "WARN", "ERROR"],
            help="Minimum severity level for log records (default: INFO).",
        )
        logging_parent.add_argument(
            "--log-format",
            type=str,
            default="%(asctime)s %(name)s %(levelname)s %(message)s",
            help="Python logging format string (default: '%%(asctime)s %%(name)s %%(levelname)s %%(message)s').",
        )
        logging_parent.add_argument(
            "--log-file",
            type=Path,
            default=None,
            help="Optional path to write log output to a file in addition to stderr.",
        )

        parser = argparse.ArgumentParser(
            prog="drone-flight-simulator",
            description="Generate simulated drone telemetry and stream or export it via output adapters.",
            epilog=(
                "Examples:\n"
                "  drone-flight-simulator --verbose run --catalog simulations.yaml --simulation basic_flight\n"
                "  drone-flight-simulator run --catalog simulations.yaml --output-adapter csv "
                "--output-args output_file=output/basic_flight.csv --verbose"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
            parents=[logging_parent],
        )

        subparsers = parser.add_subparsers(
            dest="command",
            required=True,
            title="commands",
            description="Available subcommands.",
            metavar="{run}",
        )

        run_parser = subparsers.add_parser(
            "run",
            help="Execute one or more flight simulation scenarios.",
            description="Load aircrafts, flight plans, and scenarios from a catalog and run the simulation loop.",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            parents=[logging_parent],
        )

        run_parser.add_argument(
            "--catalog",
            type=Path,
            default=None,
            metavar="PATH",
            help=(
                "Path to a YAML catalog file or directory containing aircrafts, flight plans, and scenarios. "
                "Uses the default catalog location if omitted."
            ),
        )
        run_parser.add_argument(
            "--simulation",
            type=str,
            default=None,
            metavar="NAME",
            help="Name of a specific simulation scenario to run. Runs all configured scenarios if omitted.",
        )
        run_parser.add_argument(
            "--output-adapter",
            type=str,
            default=None,
            metavar="ADAPTER",
            help=(
                "Output adapter to use for telemetry (e.g., csv, tlog, mavlink, debug). "
                "Overrides the scenario's configured output adapter when set."
            ),
        )
        run_parser.add_argument(
            "--output-args",
            action=KeyValueDictAction,
            default=None,
            metavar="KEY=VAL[,...]",
            help=(
                "Comma-separated key=value options passed to the output adapter "
                "(e.g., output_file=output/basic_flight.csv)."
            ),
        )
        run_parser.add_argument(
            "--heartbeat-interval",
            type=float,
            default=1.0,
            metavar="SECONDS",
            help="Interval in seconds between heartbeat messages (default: 1.0).",
        )
        run_parser.add_argument(
            "--step-dt",
            type=float,
            default=0.1,
            metavar="SECONDS",
            help="Fixed simulation time step in seconds (default: 0.1).",
        )
        run_parser.add_argument(
            "--realtime",
            action=argparse.BooleanOptionalAction,
            default=False,
            help="Pace simulation execution to wall-clock time (--realtime / --no-realtime; default: disabled).",
        )
        run_parser.add_argument(
            "--realtime-speed-ratio",
            type=float,
            default=1.0,
            metavar="RATIO",
            help="Wall-clock speed multiplier when --realtime is enabled (default: 1.0).",
        )
        run_parser.add_argument(
            "--max-steps",
            type=int,
            default=10000,
            metavar="STEPS",
            help="Maximum number of simulation steps before stopping a flight (default: 10000).",
        )

        return parser

    @staticmethod
    def parse(args: list[str] | None = None) -> argparse.Namespace:
        parser = CLIParser.build_parser()
        return parser.parse_args(args)

    @staticmethod
    def validate_args(args: Namespace) -> None:
        """Validate parsed arguments.

        Args:
            args: Parsed arguments namespace.

        Raises:
            ValueError: If arguments are invalid.
        """

        pass
