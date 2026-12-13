# Aircraft Flight Simulator

A flight-data simulator that simulates quadcopter missions using physics-based flight simulation and an idealized flight controller, producing telemetry streams for downstream consumers.

This file defines canonical terminology and its meaning. Rules, scenarios, open questions and future concepts are documented separately.

## Simulation & guidance

**Flight Simulation**:\
A physics simulation of an aircraft executing a flight plan. Aerodynamic forces, propulsion and gravity produce forces and moments that integrate the aircraft's rigid-body state. Waypoint geometry provides navigation targets but does not directly determine the trajectory.

_Avoid_: kinematic replay, trajectory generator

**Guidance**:\
The layer that translates the flight plan into motion targets, including the waypoint to pursue and the commanded groundspeed.

**Flight Controller** (Autopilot):\
The modeled control system that pursues guidance targets using feedback from the aircraft's true physical state and feedforward compensation based on known steady wind. It operates ideally, using true simulated state rather than sensor observations.

_Avoid_: controller state (ambiguous with aircraft state)

**Commanded Speed**:\
The groundspeed setpoint assigned by guidance to reach a waypoint. It represents a target, not a guarantee: actual groundspeed may fall short when physical or actuator limits are reached.

_Avoid_: actual speed, airspeed command

**Actual Velocity**:\
The aircraft's true velocity resulting from the integration of its dynamics. It may deviate from the commanded target under the influence of wind or thrust limitations.

## Position & frames

**Origin**:\
The geodetic takeoff point (latitude, longitude, altitude AMSL) serving simultaneously as the local-frame datum, relative-altitude baseline and return-to-launch target.

_Avoid_: home (unless distinguished later), launch point, reference point

**Local Frame**:\
The North/East/Up-positive Cartesian coordinate frame (x = North, y = East, z = Up, with climb positive) used to express positions, velocities, wind vectors and rigid-body state.

_Avoid_: NED coordinates when referring to this frame

**NED**:\
North-East-Down coordinate convention, where the vertical axis points downward and altitude decreases with increasing vertical coordinate.

_Avoid_: treating NED and North/East/Up coordinates as interchangeable

**Local Position**:\
Position expressed in the scenario's local Cartesian frame relative to the Origin (x = North, y = East, z = Up), measured in metres. The canonical position representation used for distances, bearings, tolerances, dynamics and relative positioning.

_Avoid_: raw latitude/longitude pairs in domain logic, ECEF coordinates as domain positions

**Geodetic Position**:\
A position expressed using the WGS-84 reference system (latitude, longitude and altitude AMSL). It is related to local position through geographic coordinate projection.

_Avoid_: treating geodetic coordinates as the canonical local position

**Relative Altitude**:\
Height above the Origin. In local coordinates, it corresponds directly to the z coordinate.

_Avoid_: keeping it as an independent derived AMSL field

## Aircraft & powertrain

**Aircraft**:\
The airframe being simulated, characterized by its mass properties and aerodynamic drag model. Aircraft identity and energy supply are separate concepts.

_Avoid_: mixing in performance numbers, identification attributes or powertrain properties

**Powertrain**:\
The system responsible for energy supply and thrust production, comprising the battery model, base power consumption and Propulsor. Its energy-to-thrust relationship is: Battery State → available power → maximum thrust.

**Propulsor**:\
The aircraft's aggregate virtual actuator. It converts commanded thrust and attitude into a force along the aircraft's body up-axis. Its maximum available thrust is limited by battery voltage and air density.

_Avoid_: assuming individual motor thrust, motor mixing or individual reaction moments

**Propulsor Derating**:\
A fractional reduction in the Propulsor's maximum available thrust or power, representing reduced efficiency or reliability. A derating of 0% means no reduction; a derating of 100% means complete thrust loss.

**Flight Envelope**:\
The performance limits of an aircraft under current atmospheric and powertrain conditions, including maximum speed and maximum climb and descent rates. These limits derive from aircraft mass, propulsor thrust capability, aerodynamic drag, air density and battery voltage.

_Avoid_: treating nominal maximum speed or climb rate as guaranteed physical capabilities

**Envelope Violation**:\
An observable per-tick condition in which the flight controller demands performance beyond the aircraft's current Flight Envelope.

_Avoid_: silently clamping demands without recording the violation

**Battery State**:\
The electrical condition of the battery at a given moment, comprising state of charge and pack voltage. State of charge (SoC) represents the remaining electrical capacity, expressed as a percentage or remaining mAh.


## Environment & events

**Environment**:\
The evolving atmospheric conditions through which the aircraft flies, including actual wind, temperature and air density as functions of altitude.

_Avoid_: treating atmospheric conditions as fixed flight-plan attributes

**Environment Initial Conditions**:\
The initial atmospheric state, including steady wind and ground temperature, from which the Environment evolves during flight.

**Actual Wind**:\
The wind physically exerted by the atmosphere on the aircraft. An active gust replaces the steady wind for its duration. When the gust expires, the steady wind is restored. A permanent gust establishes a new steady wind.

**Known Wind**:\
The steady-wind estimate available to the flight controller for feedforward compensation. Initially, it corresponds to the authored steady wind. Following a permanent gust, it adopts the new steady wind only after the Wind Re-estimation Lag has elapsed. Bounded gusts never enter Known Wind.

**Wind Gust**:\
A scheduled change in wind that replaces the steady wind in Actual Wind. A gust with a defined duration is temporary; a gust without a duration is permanent and establishes a new steady wind.

**Wind Re-estimation Lag**:\
The configurable delay between a permanent change in steady wind and the corresponding update of Known Wind. During this interval, the flight controller operates using the previous wind estimate and experiences the change as an unknown disturbance.

**Physical Fault**:\
An event that changes the aircraft's simulated physical behavior, such as battery resistance or capacity loss, or reduced propulsor capability. It represents a physical failure or degradation introduced during flight.

_Avoid_: calling telemetry defects physical faults

**Telemetry Defect**:\
An event that alters emitted telemetry while the aircraft's true physical state continues unaffected.

_Avoid_: conflating telemetry defects with Physical Faults

**Capability Degradation**:\
A discrete reduction in the information available to the flight controller, resulting in a loss of observability and activation of an explicitly defined fallback behavior. For example, GPS loss makes position unavailable and triggers degraded guidance behavior.

_Avoid_: representing capability loss through noisy sensor estimates

**Event Trigger**:\
The condition that determines when a scheduled Simulation Event occurs. It may be based on a fixed simulation time, a percentage of Path Progress Flown or a random percentage determined by the Simulation Scenario's Random Seed.

**Path Progress Flown**:\
The cumulative fraction, expressed as a percentage from 0% to 100%, of the Flight Plan's total planned path length covered by the aircraft. It is measured by accumulating forward progress along the planned path from the Origin through all Waypoints in order.

**Attitude Hold**:\
The fallback behavior activated when position becomes unobservable. The flight controller maintains attitude and thrust while the aircraft drifts under the influence of Actual Wind.

## Scenario & plan

**Simulation Scenario**:\
One executable simulation setup comprising a Flight Plan, Aircraft, Environment Initial Conditions, scheduled events and a Random Seed.

_Avoid_: using "simulation" interchangeably for a scenario and an individual run

**Flight Plan**:\
Navigation data comprising the Origin and an ordered sequence of Waypoints, including their commanded speeds and constraints. It contains no environmental, aircraft or event attributes.

_Avoid_: including environment or aircraft attributes in the plan

**Waypoint**:\
A navigation goal defined by a local position, authored in geodetic coordinates, a commanded speed on approach, a tolerance radius and a hold duration. It contains no environmental or aircraft attributes.

_Avoid_: treating it as a spherical-distance target

**Arrival** (Waypoint Reached):\
An event declared when the aircraft is within the waypoint's tolerance radius and its speed is below the hover threshold. Overshooting the waypoint during approach counts as arrival; no re-orbiting is performed. Arrival is declared by the flight controller, not by a raw distance comparison.

_Avoid_: distance == tolerance checks

**Planned Hold**:\
A scheduled HOLDING phase initiated after Arrival and lasting for the duration specified by the waypoint's hold time. It is a planned mission phase, distinct from emergency LOITER or RTL fallback behaviors.

_Avoid_: combining planned hold and emergency flight modes into one concept

## State & run

**Rigid-Body State**:\
The aircraft's true six-degree-of-freedom physical state, comprising position, linear velocity, orientation (Euler angles) and angular velocity, all expressed in the Local Frame.

**Navigation Mode**:\
The current operational behavior of the flight controller, including idle, waypoint navigation, planned hold, RTL, landing and fallback behaviors resulting from Capability Degradation.

_Avoid_: combining navigation mode and execution status into one status field

**Run Lifecycle** (Flight Status):\
The execution state of an individual simulation run: PENDING, RUNNING, PAUSED or one of the terminal outcomes COMPLETED, ABORTED and FAILED. It is independent of Navigation Mode.

_Avoid_: mixing execution state with Navigation Mode

**Run Outcome**:\
The terminal result of a simulation run:

- COMPLETED: the mission was achieved.
- ABORTED: the run ended before mission achievement.
- FAILED: the aircraft was lost.

A terminal run can only be reopened through a reset that starts a new run.

**Battery Endgame**:\
The staged low-battery behavior triggered by scenario-defined state-of-charge thresholds: warning initiates Return-to-Origin, critical initiates emergency landing descent, and zero results in loss of thrust.

**Ground**:\
The flat flight surface at the Origin's altitude, corresponding to local z = 0. Terrain variation is not represented.

**Touchdown**:\
Contact with the Ground plane at a descent rate at or below the controlled-descent threshold.

**Impact**:\
Contact with the Ground plane at a descent rate above the controlled-descent threshold.

## Application layer

**Telemetry Sample**:\
A timestamped collection of aircraft state, battery state, navigation mode, execution status and identity information, representing the data associated with a particular simulation instant.

**Vehicle Identity**:\
The identification of an aircraft instance within a simulation, comprising its name and communication system/component identifiers. It is separate from the aircraft's physical properties.

## Relationships

- Guidance issues the Commanded Speed and waypoint target → Flight Controller computes attitude and thrust targets → Aircraft Dynamics integrate forces and moments, including drag from Actual Wind and thrust from the Propulsor → Rigid-Body State.
- The Flight Controller uses guidance targets, Known Wind for feedforward compensation and true Rigid-Body State for ideal feedback.
- The Powertrain couples energy availability to propulsion capability: Battery State → available power → Propulsor maximum thrust → Flight Envelope.
- The aircraft's position is expressed canonically in local Cartesian coordinates relative to the Origin. Geodetic coordinates represent the corresponding geographic position.