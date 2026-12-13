class DroneDataGeneratorError(Exception):
    """Base class for all drone-flight-simulator exceptions.

    Catching this class catches every project-specific error.
    """


class EntityNotFoundError(DroneDataGeneratorError):
    """A catalog reference did not resolve to a known entry.

    Example:
        raise EntityNotFoundError("Aircraft 'quadcopter_1' was not found in the catalog")
    """


class SimulationError(DroneDataGeneratorError):
    """Base class for errors that occur during simulation."""


class SimulationSetupError(SimulationError):
    """Raised when the simulator or controller cannot be initialised."""


class SimulationRuntimeError(SimulationError):
    """Raised when an unrecoverable error occurs during simulation execution.

    Example::

        raise SimulationRuntimeError("controller.run() failed: division by zero")
    """


class OutputError(DroneDataGeneratorError):
    """Base class for output adapter / observer errors."""


class UnknownAdapterError(DroneDataGeneratorError):
    """Raised when ``OutputObserverRegistry.create`` receives an unregistered adapter name.

    Replaces the warning log in ``RunCommand.execute`` when the observer
    is ``None``.

    Example::

        raise UnknownAdapterError("mqtt")
    """

    def __init__(self, adapter: str) -> None:
        super().__init__(
            f"Output adapter '{adapter}' is not registered. "
            "Check OutputObserverRegistry for available adapters."
        )
        self.adapter = adapter


class AdapterConfigError(OutputError):
    """Raised when a known adapter receives invalid configuration arguments.

    Example::

        raise AdapterConfigError("mavlink", "port must be an integer, got 'abc'")
    """

    def __init__(self, adapter: str, reason: str = "") -> None:
        message = f"Invalid configuration for adapter '{adapter}'"
        if reason:
            message += f": {reason}"
        super().__init__(message)
        self.adapter = adapter
        self.reason = reason
