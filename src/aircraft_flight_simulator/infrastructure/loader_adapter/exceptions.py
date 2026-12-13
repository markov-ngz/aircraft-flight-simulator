from aircraft_flight_simulator.domain.exceptions import DroneDataGeneratorError


class CatalogError(DroneDataGeneratorError):
    """Base class for errors related to the flight catalog."""


class DuplicateReferenceError(CatalogError):
    """Raised when a definition with the same key is declared multiple times."""


class CatalogPathError(CatalogError):
    """Raised when the catalog path does not exist or cannot be accessed.

    Replaces the bare ``ValueError`` raised in
    ``FlightCatalogLoader._validate_catalog_path``.

    Example::

        raise CatalogPathError("/nonexistent/path")
    """

    def __init__(self, path: str | object) -> None:
        super().__init__(f"Catalog path does not exist or is not accessible: {path}")
        self.path = path


class CatalogFileError(CatalogError):
    """Raised when a catalog YAML file cannot be read or parsed.

    Example::

        raise CatalogFileError("/flights/basic.yaml", "unexpected YAML structure")
    """

    def __init__(self, file_path: str | object, reason: str = "") -> None:
        message = f"Failed to read catalog file: {file_path}"
        if reason:
            message += f" — {reason}"
        super().__init__(message)
        self.file_path = file_path
        self.reason = reason


class FlightNotFoundError(DroneDataGeneratorError):
    """Raised when a requested flight name is not found in the catalog.

    Replaces the bare ``FileNotFoundError`` raised in
    ``FlightCatalogLoader.load_flight``.

    Example::

        raise FlightNotFoundError("unknown_flight", available=["basic_flight"])
    """

    def __init__(
        self,
        flight_name: str,
        available: list[str] | None = None,
    ) -> None:
        available = available or []
        message = f"Flight '{flight_name}' not found in catalog."
        if available:
            message += f" Available flights: {', '.join(sorted(available))}"
        super().__init__(message)
        self.flight_name = flight_name
        self.available = available


class SchemaError(DroneDataGeneratorError):
    """Base class for errors related to flight-definition schemas."""


class SchemaValidationError(SchemaError):
    """Raised when a required field is missing or a value is out of range.

    Example::

        raise SchemaValidationError("lat", "value must be in [-90, 90]")
    """

    def __init__(self, field: str, reason: str = "") -> None:
        message = f"Schema validation failed for field '{field}'"
        if reason:
            message += f": {reason}"
        super().__init__(message)
        self.field = field
        self.reason = reason


class SchemaParseError(SchemaError):
    """Raised when a field value cannot be parsed into the expected type.

    Replaces the silent ``pass`` blocks in
    ``FlightDefinitionSchema.from_dict`` (bad ISO date, wrong type for
    ``start_time``, etc.).

    Example::

        raise SchemaParseError("start_time", "not-a-date", expected="ISO 8601 string")
    """

    def __init__(
        self,
        field: str,
        value: object,
        expected: str = "",
    ) -> None:
        message = f"Cannot parse value {value!r} for field '{field}'"
        if expected:
            message += f"; expected {expected}"
        super().__init__(message)
        self.field = field
        self.value = value
        self.expected = expected
