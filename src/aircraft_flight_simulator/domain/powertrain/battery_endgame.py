from enum import Enum, auto


class BatteryEndgameStage(Enum):
    """The staged low-battery behavior stage."""

    OK = auto()
    WARNING = auto()
    CRITICAL = auto()
    DEPLETED = auto()
