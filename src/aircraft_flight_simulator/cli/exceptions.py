class CLIError(Exception):
    """Base class for command-line interface errors."""


class InvalidArgumentError(CLIError):
    """Raised when a CLI argument fails validation.

    Replaces the ``ValueError`` documented (but not raised) in
    ``CLIParser.validate_args``.

    Example::

        raise InvalidArgumentError("--flight", "value cannot be empty")
    """

    def __init__(self, argument: str, reason: str = "") -> None:
        message = f"Invalid argument '{argument}'"
        if reason:
            message += f": {reason}"
        super().__init__(message)
        self.argument = argument
        self.reason = reason
