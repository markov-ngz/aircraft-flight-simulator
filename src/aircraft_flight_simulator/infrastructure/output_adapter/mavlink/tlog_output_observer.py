import math
import os
import struct
import threading
import time

from pymavlink import mavutil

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
    LocalPosition,
)
from aircraft_flight_simulator.domain.simulation.run_lifecycle import RunLifecycle

_UNKNOWN = -1


class TLogOutputObserver(OutputObserver):
    """Observer that records each sample to a MAVLink .tlog file.

    Messages per tick: SYS_STATUS, GLOBAL_POSITION_INT, ATTITUDE,
    VFR_HUD — plus a HEARTBEAT every ``heartbeat_interval_s`` of
    simulation time (deterministic, driven by the Simulation Clock).
    """

    def __init__(self, output_file: str, heartbeat_interval_s: float = 1.0):
        self.output_file = output_file
        self.heartbeat_interval_s = heartbeat_interval_s
        self.mav = mavutil.mavlink.MAVLink(None)
        self.file = open(output_file, "wb")
        self._origin = None
        self._identity = None
        self._next_heartbeat_s = 0.0
        self._lock = threading.Lock()

    def on_run_start(
        self, scenario: SimulationScenario, flight_plan: FlightPlan
    ) -> None:
        self._origin = flight_plan.origin
        self._identity = scenario.vehicle_identity
        self._next_heartbeat_s = 0.0

    def on_telemetry_sample(self, sample: TelemetrySample) -> None:
        if self._heartbeat_due(sample.sim_time_s):
            self._send_heartbeat()
        self._send_state_messages(sample)

    def on_run_end(self, run_lifecycle: RunLifecycle) -> None:
        """Flush and close the log at the end of the run."""
        if self.file and not self.file.closed:
            self.file.flush()
            os.fsync(self.file.fileno())
            self.file.close()

    def _heartbeat_due(self, sim_time_s: float) -> bool:
        if sim_time_s >= self._next_heartbeat_s:
            self._next_heartbeat_s += self.heartbeat_interval_s
            return True
        return False

    def _send_state_messages(self, sample: TelemetrySample) -> None:
        identity = sample.vehicle_identity
        boot_ms = int(sample.sim_time_s * 1000)

        sys_status = self.mav.sys_status_encode(
            onboard_control_sensors_present=0,
            onboard_control_sensors_enabled=0,
            onboard_control_sensors_health=0,
            load=0,
            voltage_battery=int(sample.battery_state.voltage_v * 1000),
            current_battery=_UNKNOWN,
            battery_remaining=int(sample.battery_state.soc_ratio * 100),
            drop_rate_comm=0,
            errors_comm=0,
            errors_count1=0,
            errors_count2=0,
            errors_count3=0,
            errors_count4=0,
        )
        self._write_packet(sys_status, identity.system_id, identity.component_id)

        position = sample.rigid_body_state.position
        velocity = sample.rigid_body_state.velocity
        latitude, longitude, altitude_amsl = self._project(position)
        global_position = self.mav.global_position_int_encode(
            time_boot_ms=boot_ms,
            lat=int(latitude * 1e7),
            lon=int(longitude * 1e7),
            alt=int(altitude_amsl * 1000),
            relative_alt=int(position.z_up_m * 1000),
            vx=int(velocity.x_north_mps * 100),
            vy=int(velocity.y_east_mps * 100),
            vz=int(-velocity.z_up_mps * 100),
            hdg=int(
                math.degrees(sample.rigid_body_state.orientation_rad[2]) % 360 * 100
            ),
        )
        self._write_packet(global_position, identity.system_id, identity.component_id)

        roll, pitch, yaw = sample.rigid_body_state.orientation_rad
        roll_rate, pitch_rate, yaw_rate = sample.rigid_body_state.angular_velocity_radps
        attitude = self.mav.attitude_encode(
            time_boot_ms=boot_ms,
            roll=roll,
            pitch=pitch,
            yaw=yaw,
            rollspeed=roll_rate,
            pitchspeed=pitch_rate,
            yawspeed=yaw_rate,
        )
        self._write_packet(attitude, identity.system_id, identity.component_id)

        vfr_hud = self.mav.vfr_hud_encode(
            airspeed=0.0,
            groundspeed=velocity.horizontal_speed_mps,
            heading=int(math.degrees(yaw)) % 360,
            throttle=0,
            alt=position.z_up_m,
            climb=velocity.z_up_mps,
        )
        self._write_packet(vfr_hud, identity.system_id, identity.component_id)

    def _send_heartbeat(self) -> None:
        heartbeat = self.mav.heartbeat_encode(
            type=mavutil.mavlink.MAV_TYPE_QUADROTOR,
            autopilot=mavutil.mavlink.MAV_AUTOPILOT_GENERIC,
            base_mode=0,
            custom_mode=0,
            system_status=mavutil.mavlink.MAV_STATE_ACTIVE,
        )
        system_id = self._identity.system_id if self._identity else 1
        component_id = self._identity.component_id if self._identity else 1
        self._write_packet(heartbeat, system_id, component_id)

    def _project(self, position: LocalPosition) -> tuple[float, float, float]:
        if self._origin is None:
            return FrameConversion.geodetic_to_local(0.0, 0.0, 0.0, position)
        return FrameConversion.geodetic_to_local(
            self._origin.latitude_deg,
            self._origin.longitude_deg,
            self._origin.altitude_amsl_m,
            position,
        )

    def _write_packet(self, msg, system_id: int, component_id: int) -> None:
        """Encode a MAVLink message, prefix the .tlog wall-clock timestamp, flush."""
        with self._lock:
            if self.file.closed:
                return
            self.mav.srcSystem = system_id
            self.mav.srcComponent = component_id
            timestamp_us = int(time.time() * 1e6)
            header = struct.pack(">Q", timestamp_us)
            self.file.write(header + msg.pack(self.mav))
            self.file.flush()

    def close(self) -> None:
        if self.file and not self.file.closed:
            self.file.flush()
            os.fsync(self.file.fileno())
            self.file.close()
