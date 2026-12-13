import logging
import sys

from aircraft_flight_simulator.cli.command import Command
from aircraft_flight_simulator.cli.exceptions import CLIError
from aircraft_flight_simulator.cli.logging_config import configure_logging
from aircraft_flight_simulator.cli.parser import CLIParser
from aircraft_flight_simulator.domain.exceptions import DroneDataGeneratorError

logger = logging.getLogger(__name__)


class DroneDataGeneratorCli:
    @staticmethod
    def execute(args: list[str] | None = None) -> None:
        """
        Copycat of : https://github.com/apache/polaris/blob/main/client/python/apache_polaris/cli/polaris_cli.py

        """
        if args is None:
            args = sys.argv[1:]

        if not args:
            CLIParser.build_parser().print_help()
            return

        try:
            params = CLIParser.parse(args)

            configure_logging(
                log_level=params.log_level,
                log_format=params.log_format,
                log_file=params.log_file,
            )

            command = Command.from_options(params)

            command.execute()

        except (DroneDataGeneratorError, CLIError) as exc:
            logger.error("%s", exc, exc_info=True)
            sys.exit(1)

        except Exception as exc:
            logger.error("Unexpected error: %s", exc, exc_info=True)
            sys.exit(2)


def main() -> None:
    DroneDataGeneratorCli.execute()


if __name__ == "__main__":
    main()
