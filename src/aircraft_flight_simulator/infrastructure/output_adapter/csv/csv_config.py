from dataclasses import dataclass


@dataclass(frozen=True)
class CsvConfig:
    """Configuration for CSV output."""

    delimiter: str
    header: bool
    encoding: str
    quoting: int
    quotechar: str
    escapechar: str
    doublequote: bool
    lineterminator: str
