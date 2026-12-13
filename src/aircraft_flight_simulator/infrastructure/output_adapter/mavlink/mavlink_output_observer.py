import math
import socket
import threading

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
)
from aircraft_flight_simulator.domain.simulation.run_lifecycle import RunLifecycle

_UNKNOWN = -1


class MavlinkOutputObserver(OutputObserver):
    """Observer that streams each sample to a MAVLink UDP listener."""

    def __init__(
        self, target_host: str, target_port: int, heartbeat_interval_s: float = 1.0
    ):
        self.target_host = target_host
        self.target_port = int(target_port)
        self.heartbeat_interval_s = heartbeat_interval_s
        self.mav = mavutil.mavlink.MAVLink(None)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._origin = None
        self._next_heartbeat_s = 0.0
        self._lock = threading.Lock()

    def on_run_start(
        self, scenario: SimulationScenario, flight_plan: FlightPlan
    ) -> None:
        self._origin = flight_plan.origin
        self._next_heartbeat_s = 0.0

    def on_telemetry_sample(self, sample: TelemetrySample) -> None:
        if self._heartbeat_due(sample.sim_time_s):
            self._send(
                self.mav.heartbeat_encode(
                    type=mavutil.mavlink.MAV_TYPE_QUADROTOR,
                    autopilot=mavutil.mavlink.MAV_AUTOPILOT_GENERIC,
                    base_mode=0,
                    custom_mode=0,
                    system_status=mavutil.mavlink.MAV_STATE_ACTIVE,
                ),
                sample.vehicle_identity,
            )
        self._send_state_messages(sample)

    def on_run_end(self, run_lifecycle: RunLifecycle) -> None:
        self._sock.close()

    def _heartbeat_due(self, sim_time_s: float) -> bool:
        if sim_time_s >= self._next_heartbeat_s:
            self._next_heartbeat_s += self.heartbeat_interval_s
            return True
        return False

    def _send_state_messages(self, sample: TelemetrySample) -> None:
        identity = sample.vehicle_identity
        boot_ms = int(sample.sim_time_s * 1000)
        position = sample.rigid_body_state.position
        velocity = sample.rigid_body_state.velocity
        roll, pitch, yaw = sample.rigid_body_state.orientation_rad
        latitude, longitude, altitude_amsl = self._project(position)

        self._send(
            self.mav.sys_status_encode(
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
            ),
            identity,
        )
        self._send(
            self.mav.global_position_int_encode(
                time_boot_ms=boot_ms,
                lat=int(latitude * 1e7),
                lon=int(longitude * 1e7),
                alt=int(altitude_amsl * 1000),
                relative_alt=int(position.z_up_m * 1000),
                vx=int(velocity.x_north_mps * 100),
                vy=int(velocity.y_east_mps * 100),
                vz=int(-velocity.z_up_mps * 100),
                hdg=int(math.degrees(yaw) % 360 * 100),
            ),
            identity,
        )
        roll_rate, pitch_rate, yaw_rate = sample.rigid_body_state.angular_velocity_radps
        self._send(
            self.mav.attitude_encode(
                time_boot_ms=boot_ms,
                roll=roll,
                pitch=pitch,
                yaw=yaw,
                rollspeed=roll_rate,
                pitchspeed=pitch_rate,
                yawspeed=yaw_rate,
            ),
            identity,
        )
        self._send(
            self.mav.vfr_hud_encode(
                airspeed=0.0,
                groundspeed=velocity.horizontal_speed_mps,
                heading=int(math.degrees(yaw)) % 360,
                throttle=0,
                alt=position.z_up_m,
                climb=velocity.z_up_mps,
            ),
            identity,
        )

    def _project(self, position) -> tuple[float, float, float]:
        if self._origin is None:
            return FrameConversion.local_to_geodetic(0.0, 0.0, 0.0, position)
        return FrameConversion.local_to_geodetic(
            self._origin.latitude_deg,
            self._origin.longitude_deg,
            self._origin.altitude_amsl_m,
            position,
        )

    def _send(self, msg, identity) -> None:
        with self._lock:
            self.mav.srcSystem = identity.system_id
            self.mav.srcComponent = identity.component_id
            packet = msg.pack(self.mav)
        self._sock.sendto(packet, (self.target_host, self.target_port))

    def close(self) -> None:
        self._sock.close()
