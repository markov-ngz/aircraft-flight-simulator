from aircraft_flight_simulator.application.ports.output_port import OutputObserver
from aircraft_flight_simulator.application.scenario.simulation_scenario import (
    SimulationScenario,
)
from aircraft_flight_simulator.application.telemetry.telemetry_sample import (
    TelemetrySample,
)
from aircraft_flight_simulator.domain.navigation.flight_plan import FlightPlan
from aircraft_flight_simulator.domain.shared.frame_conversions import (
    FrameConversion,
)
from aircraft_flight_simulator.domain.simulation.run_lifecycle import RunLifecycle


class DebugOutputObserver(OutputObserver):
    """Observer that logs every notification without side effects."""

    def __init__(self):
        self._origin = None

    def on_run_start(
        self, scenario: SimulationScenario, flight_plan: FlightPlan
    ) -> None:

        self._origin = flight_plan.origin

        print(
            f"[DEBUG] on_run_start: scenario='{scenario.name}', "
            f"aircraft='{scenario.aircraft_name}', plan='{scenario.flight_plan_name}', "
            f"seed={scenario.seed}, "
            f"origin=({flight_plan.origin.latitude_deg:.6f}, "
            f"{flight_plan.origin.longitude_deg:.6f}, "
            f"{flight_plan.origin.altitude_amsl_m:.1f} m)"
        )

    def on_telemetry_sample(self, sample: TelemetrySample) -> None:
        position = sample.rigid_body_state.position
        velocity = sample.rigid_body_state.velocity

        latitude, longitude, altitude_amsl = self._project(position)

        print(
            f"[DEBUG] t={sample.sim_time_s:8.4f}s "
            f"pos=(lat={latitude:8.4f}, lon={longitude:8.4f}, amsl={altitude_amsl:8.4f}) m "
            f"vel=({velocity.x_north_mps:6.4f}, {velocity.y_east_mps:6.4f}, {velocity.z_up_mps:6.4f}) m/s "
            f"soc={sample.battery_state.soc_ratio * 100:5.1f}% "
            f"v={sample.battery_state.voltage_v:5.4f}V "
            f"mode={sample.navigation_mode.name} "
            f"lifecycle={sample.run_lifecycle.state.name}"
        )

    def on_run_end(self, run_lifecycle: RunLifecycle) -> None:
        print(
            f"[DEBUG] on_run_end: {run_lifecycle.state.name}"
            + (f" ({run_lifecycle.reason})" if run_lifecycle.reason else "")
        )

    def _project(self, position) -> tuple[float, float, float]:
        return FrameConversion.local_to_geodetic(
            self._origin.latitude_deg,
            self._origin.longitude_deg,
            self._origin.altitude_amsl_m,
            position,
        )
