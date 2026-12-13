from dataclasses import dataclass

from aircraft_flight_simulator.domain.control.flight_controller import ControllerTuning


@dataclass(frozen=True, slots=True)
class ScenarioConfig:
    """The configuration values a Simulation Scenario carries into a run.

    Attributes:
        hover_threshold_mps: Speed at or below which the controller
            declares Arrival inside the tolerance radius [m/s].
        rtl_speed_mps: Commanded groundspeed of the Return-to-Origin
            fallback target [m/s].
        emergency_descent_speed_mps: Commanded rate of the emergency
            landing descent [m/s].
        re_estimation_lag_s: Wind Re-estimation Lag — delay before the
            Known Wind estimate adopts a new steady wind [s].
        sustained_violation_duration_s: Duration of consecutive
            Envelope Violations after which the run aborts (the goal is
            unreachable) [s].
        controlled_descent_threshold_mps: Descent rate at or below which
            Ground contact is a Touchdown rather than an Impact [m/s].
        fallback_target_tolerance_m: Tolerance radius of the controller's
            fallback targets (Return-to-Origin, emergency landing) [m].
        controller_tuning: The feedback gains of the modeled controller
            (scenario-owned numbers).
    """

    hover_threshold_mps: float = 0.5
    rtl_speed_mps: float = 8.0
    emergency_descent_speed_mps: float = 2.0
    re_estimation_lag_s: float = 5.0
    sustained_violation_duration_s: float = 10.0
    controlled_descent_threshold_mps: float = 1.0
    fallback_target_tolerance_m: float = 2.0
    controller_tuning: ControllerTuning = ControllerTuning(
        speed_gain=1.5, vertical_gain=1.5
    )

    def __post_init__(self) -> None:
        if self.hover_threshold_mps < 0.0:
            raise ValueError(
                f"Hover threshold must be >= 0, got {self.hover_threshold_mps}"
            )
        if self.rtl_speed_mps <= 0.0 or self.emergency_descent_speed_mps <= 0.0:
            raise ValueError(
                "RTL speed and emergency descent speed must be > 0 "
                f"(got {self.rtl_speed_mps}, {self.emergency_descent_speed_mps})"
            )
        if self.re_estimation_lag_s < 0.0:
            raise ValueError(
                f"Re-estimation lag must be >= 0, got {self.re_estimation_lag_s}"
            )
        if self.sustained_violation_duration_s <= 0.0:
            raise ValueError(
                "Sustained-violation duration must be > 0, "
                f"got {self.sustained_violation_duration_s}"
            )
        if self.controlled_descent_threshold_mps < 0.0:
            raise ValueError(
                "Controlled descent threshold must be >= 0, "
                f"got {self.controlled_descent_threshold_mps}"
            )
        if self.fallback_target_tolerance_m <= 0.0:
            raise ValueError(
                f"Fallback target tolerance must be > 0, "
                f"got {self.fallback_target_tolerance_m}"
            )
