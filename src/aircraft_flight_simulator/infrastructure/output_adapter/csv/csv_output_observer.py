import csv
import os
import threading
from datetime import UTC, datetime
from pathlib import Path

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
from aircraft_flight_simulator.infrastructure.output_adapter.csv.csv_config import (
    CsvConfig,
)


class CsvOutputObserver(OutputObserver):
    """Observer that records each Telemetry Sample as one CSV row."""

    FIELDNAMES = [
        "timestamp",
        "sim_time_s",
        "system_id",
        "component_id",
        "navigation_mode",
        "run_lifecycle",
        "run_lifecycle_reason",
        "latitude",
        "longitude",
        "altitude_amsl",
        "altitude_relative",
        "position_x_north_m",
        "position_y_east_m",
        "position_z_up_m",
        "velocity_x_north_mps",
        "velocity_y_east_mps",
        "velocity_z_up_mps",
        "roll",
        "pitch",
        "yaw",
        "rollspeed",
        "pitchspeed",
        "yawspeed",
        "battery_voltage",
        "battery_remaining",
    ]

    def __init__(self, output_file: str | Path, config: CsvConfig):
        self.output_file = Path(output_file)
        self.config = config

        self._origin = None

        self.output_file.parent.mkdir(parents=True, exist_ok=True)

        self._lock = threading.Lock()
        self._closed = False

        self.file = self.output_file.open(
            mode="w",
            newline="",
            encoding=self.config.encoding,
        )

        self.writer = csv.DictWriter(
            self.file,
            fieldnames=self.FIELDNAMES,
            delimiter=self.config.delimiter,
            quoting=self.config.quoting,
            quotechar=self.config.quotechar,
            escapechar=self.config.escapechar,
            doublequote=self.config.doublequote,
            lineterminator=self.config.lineterminator,
            extrasaction="ignore",
        )

        if self.config.header:
            self.writer.writeheader()

        self._flush()

    def on_run_start(
        self, scenario: SimulationScenario, flight_plan: FlightPlan
    ) -> None:
        """Anchor the Origin used to project positions back to geodetic."""
        self._origin = flight_plan.origin

    def on_telemetry_sample(self, sample: TelemetrySample) -> None:
        position = sample.rigid_body_state.position
        velocity = sample.rigid_body_state.velocity
        latitude, longitude, altitude_amsl = FrameConversion.local_to_geodetic(
            self._origin.latitude_deg,
            self._origin.longitude_deg,
            self._origin.altitude_amsl_m,
            position,
        )
        row = {
            "timestamp": datetime.now(UTC).isoformat(),
            "sim_time_s": sample.sim_time_s,
            "system_id": sample.vehicle_identity.system_id,
            "component_id": sample.vehicle_identity.component_id,
            "navigation_mode": sample.navigation_mode.name,
            "run_lifecycle": sample.run_lifecycle.state.name,
            "run_lifecycle_reason": sample.run_lifecycle.reason,
            "latitude": latitude,
            "longitude": longitude,
            "altitude_amsl": altitude_amsl,
            "altitude_relative": position.z_up_m,
            "position_x_north_m": position.x_north_m,
            "position_y_east_m": position.y_east_m,
            "position_z_up_m": position.z_up_m,
            "velocity_x_north_mps": velocity.x_north_mps,
            "velocity_y_east_mps": velocity.y_east_mps,
            "velocity_z_up_mps": velocity.z_up_mps,
            "roll": sample.rigid_body_state.orientation_rad[0],
            "pitch": sample.rigid_body_state.orientation_rad[1],
            "yaw": sample.rigid_body_state.orientation_rad[2],
            "rollspeed": sample.rigid_body_state.angular_velocity_radps[0],
            "pitchspeed": sample.rigid_body_state.angular_velocity_radps[1],
            "yawspeed": sample.rigid_body_state.angular_velocity_radps[2],
            "battery_voltage": sample.battery_state.voltage_v,
            "battery_remaining": sample.battery_state.soc_ratio,
        }
        self._write_row(row)

    def on_run_end(self, run_lifecycle: RunLifecycle) -> None:
        self._flush_and_close()

    def _flush(self) -> None:
        self.file.flush()
        os.fsync(self.file.fileno())

    def _write_row(self, row: dict) -> None:
        with self._lock:
            if self._closed:
                return
            self.writer.writerow(row)
            self._flush()

    def _flush_and_close(self) -> None:
        with self._lock:
            if self._closed:
                return
            try:
                self._flush()
            finally:
                self.file.close()
                self._closed = True

    def close(self) -> None:
        self._flush_and_close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
