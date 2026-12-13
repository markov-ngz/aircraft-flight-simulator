import argparse

from aircraft_flight_simulator.cli.application_builder import (
    RunSimulationUseCaseBuilder,
)
from aircraft_flight_simulator.cli.exceptions import CLIError


class Command:
    """

    Copycat of : https://github.com/apache/polaris/blob/main/client/python/apache_polaris/cli/command/__init__.py
    """

    RUN_COMMAND = "run"

    @staticmethod
    def from_options(options: argparse.Namespace) -> "Command":

        command: Command | None = None

        if options.command == Command.RUN_COMMAND:
            from aircraft_flight_simulator.cli.command.run_command import RunCommand

            run_simulation_usecase = RunSimulationUseCaseBuilder.from_options(options)

            command = RunCommand(
                use_case=run_simulation_usecase, simulation_scenario=options.simulation
            )

        if command is not None:
            command.validate()
            return command
        else:
            raise CLIError(
                "Please specify a command or run 'drone-flight-simulator --help' to view the available commands"
            )

    def execute(self) -> None:
        """
        Execute a given command and, where applicable, print the response as JSON.
        """
        raise NotImplementedError("`execute` called on abstract `Command`")

    def validate(self) -> None:
        """
        Used to validate a command. Should always be called before `execute`. The arg parser will catch many issues
        with options, but this is used to apply additional constraints that the arg parser can't currently handle.
        """
        raise NotImplementedError("`validate` called on abstract `Command`")
