from enum import Enum, auto


class NavigationMode(Enum):
    """What the autopilot is currently doing.

    Planned navigation: idle, waypoint navigation, planned hold, landing.
    Controller fallbacks (from Capability Degradation or the Battery
    Endgame): Attitude Hold, Return-to-Origin, Emergency Landing.

    The legacy conflations ``HOLDING`` and ``EMERGENCY`` are gone by
    design: planned vs emergency holds are distinct members, and the
    landing endgame is distinct from degraded fallbacks.
    """

    IDLE = auto()
    WAYPOINT_NAVIGATION = auto()
    PLANNED_HOLD = auto()
    LANDING = auto()

    ATTITUDE_HOLD = auto()
    RETURN_TO_ORIGIN = auto()
    EMERGENCY_LANDING = auto()
