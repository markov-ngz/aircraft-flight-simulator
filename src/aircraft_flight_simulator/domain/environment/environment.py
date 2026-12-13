from dataclasses import dataclass

from aircraft_flight_simulator.domain.shared.frames import WindVector
from aircraft_flight_simulator.domain.simulation.events import WindGust


@dataclass(slots=True)
class Environment:
    """The atmosphere flown through: steady wind + active gust.

    The Environment is constructed by the simulation per run from the
    Environment Initial Conditions (the authored steady wind). It is a
    first-class stateful runtime concept: applying gusts mutates it; the
    FlightPlan never owns it.
    """

    steady_wind: WindVector
    _active_gust_wind: WindVector | None = None
    _active_gust_start_s: float = 0.0
    _active_gust_expiry_s: float | None = None
    _pending_known_wind: WindVector | None = None
    _known_wind_adopt_s: float | None = None
    _known_wind: WindVector | None = None

    def apply_gust(
        self, gust: WindGust, sim_time_s: float, re_estimation_lag_s: float
    ) -> None:
        """Apply a scheduled Wind Gust at ``sim_time_s``.

        A gust **replaces** the wind in Actual Wind for its duration —
        a new gust replaces the currently active one. A bounded gust
        expires (Actual Wind returns to the steady wind at the right sim
        time); a permanent gust becomes the new steady wind, and the
        controller's Known Wind adopts it only after the Wind
        Re-estimation Lag. Bounded gusts never enter Known Wind.
        """
        if gust.is_permanent:
            if self._known_wind is None:
                self._known_wind = self.steady_wind
            self.steady_wind = gust.wind
            self._active_gust_wind = None
            self._active_gust_expiry_s = None
            self._pending_known_wind = gust.wind
            self._known_wind_adopt_s = sim_time_s + max(0.0, re_estimation_lag_s)
        else:
            self._active_gust_wind = gust.wind
            self._active_gust_start_s = sim_time_s
            self._active_gust_expiry_s = sim_time_s + max(0.0, gust.duration_s)

    def _expire_gust_if_due(self, sim_time_s: float) -> None:
        """End an expired bounded gust: the steady wind is restored."""
        if (
            self._active_gust_wind is not None
            and self._active_gust_expiry_s is not None
            and sim_time_s >= self._active_gust_expiry_s
        ):
            self._active_gust_wind = None
            self._active_gust_expiry_s = None

    def _adopt_known_wind_if_due(self, sim_time_s: float) -> None:
        """After the Wind Re-estimation Lag, Known Wind adopts a permanent gust."""
        if (
            self._pending_known_wind is not None
            and self._known_wind_adopt_s is not None
            and sim_time_s >= self._known_wind_adopt_s
        ):
            self._known_wind = self._pending_known_wind
            self._pending_known_wind = None
            self._known_wind_adopt_s = None

    def actual_wind(self, sim_time_s: float) -> WindVector:
        """The actual wind exerted on the airframe at ``sim_time_s``.

        An active (unexpired) gust replaces the steady wind; on expiry
        the steady wind is restored at exactly the gust's end time.
        Consumed by Dynamics (drag) — never handed to the controller.
        """
        self._expire_gust_if_due(sim_time_s)
        if self._active_gust_wind is not None:
            return self._active_gust_wind
        return self.steady_wind

    def known_wind(self, sim_time_s: float) -> WindVector:
        """The steady-wind estimate available to the flight controller.

        The authored steady wind initially; replaced by a permanent gust
        only once the Wind Re-estimation Lag has elapsed. Bounded gusts
        never appear here.
        """
        self._adopt_known_wind_if_due(sim_time_s)
        if self._known_wind is not None:
            return self._known_wind
        return self.steady_wind
