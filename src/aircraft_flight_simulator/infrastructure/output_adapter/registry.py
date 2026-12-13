from collections.abc import Callable

from aircraft_flight_simulator.application.ports.output_port import OutputObserver
from aircraft_flight_simulator.domain.exceptions import UnknownAdapterError


class OutputObserverRegistry:
    """Registry to map output mode strings to their observer factories."""

    _registry: dict[str, Callable[..., OutputObserver]] = {}

    @classmethod
    def register(cls, name: str) -> Callable:
        """Decorator to register an observer class or factory."""

        def decorator(subclass: Callable[..., OutputObserver]):
            cls._registry[name] = subclass
            return subclass

        return decorator

    @classmethod
    def create(cls, name: str, args: dict | None) -> OutputObserver:
        """Instantiates an observer based on the registered name and adapter args."""

        if name not in cls._registry:
            raise UnknownAdapterError(name)

        factory_or_class = cls._registry[name]
        return factory_or_class(args or {})
