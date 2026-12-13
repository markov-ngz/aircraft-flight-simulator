# Scientific and Mathematical Formulas Used

## Table of Contents

## Table of Contents

[**Mathematics**](#mathematics)

[Algebra](#algebra)
- [Linear Feedback Control (Proportional Control)](#1-linear-feedback-control-proportional-control)
- [Linear Interpolation](#2-linear-interpolation)
- [Multiplicative Derating](#3-multiplicative-derating)
- [Battery Capacity and State of Charge](#4-battery-capacity-and-state-of-charge)
- [Physical Fault Multipliers](#5-physical-fault-multipliers)
- [Time and Event Calculations](#6-time-and-event-calculations)

[Geometry](#geometry)
- [Three-Dimensional Euclidean Distance](#1-three-dimensional-euclidean-distance)
- [Horizontal Euclidean Distance](#2-horizontal-euclidean-distance)
- [Three-Dimensional Vector Magnitude](#3-three-dimensional-vector-magnitude)
- [Horizontal Vector Magnitude](#4-horizontal-vector-magnitude)
- [Vector Normalization](#5-vector-normalization)
- [Vector Projection and Dot Product](#6-vector-projection-and-dot-product)
- [Projection Clamping](#7-projection-clamping)
- [Flight Path Progress Percentage](#8-flight-path-progress-percentage)
- [Geodetic to Local Cartesian Coordinate Conversion](#9-geodetic-to-local-cartesian-coordinate-conversion)
- [Local Cartesian to Geodetic Coordinate Conversion](#10-local-cartesian-to-geodetic-coordinate-conversion)
- [Trigonometric Direction Calculation](#11-trigonometric-direction-calculation)
- [ZYX Euler Rotation Matrix — Body Up-Axis Projection](#12-zyx-euler-rotation-matrix--body-up-axis-projection)
- [Inverse Attitude Calculation](#13-inverse-attitude-calculation)

[**Physics**](#physics)

[Classical Mechanics](#classical-mechanics)
- [Newton's Second Law of Motion](#1-newtons-second-law-of-motion)
- [Weight and Gravitational Force](#2-weight-and-gravitational-force)
- [Semi-Implicit Euler Integration](#3-semi-implicit-euler-integration)
- [Ground Contact and Descent Rate](#4-ground-contact-and-descent-rate)

[Fluid Mechanics and Aerodynamics](#fluid-mechanics-and-aerodynamics)
- [Quadratic Aerodynamic Drag](#1-quadratic-aerodynamic-drag)
- [Air-Relative Velocity](#2-air-relative-velocity)
- [Drag Feedforward Compensation](#3-drag-feedforward-compensation)
- [Actuator Disk Theory — Induced Velocity](#4-actuator-disk-theory--induced-velocity)
- [Actuator Disk Theory — Induced Power](#5-actuator-disk-theory--induced-power)
- [Flight Envelope — Maximum Climb Rate](#6-flight-envelope--maximum-climb-rate)
- [Flight Envelope — Maximum Descent Rate](#7-flight-envelope--maximum-descent-rate)
- [Flight Envelope — Maximum Horizontal Speed](#8-flight-envelope--maximum-horizontal-speed)

[Thermodynamics and Atmospheric Physics](#thermodynamics-and-atmospheric-physics)
- [International Standard Atmosphere — Temperature Lapse Rate](#1-international-standard-atmosphere--temperature-lapse-rate)
- [Ideal Gas Law](#2-ideal-gas-law)
- [Barometric Formula — ISA Density Profile](#3-barometric-formula--isa-density-profile)

[Electrical Physics](#electrical-physics)
- [Electrical Power](#1-electrical-power)
- [Electrical Energy and Battery Discharge](#2-electrical-energy-and-battery-discharge)
- [Ohm's Law](#3-ohms-law)

[**Chemistry**](#chemistry)

[**Duplicated Formulas**](#duplicated-formulas)



---

## Mathematics

### Algebra

#### 1\. Linear Feedback Control (Proportional Control)

**Description**

The controller calculates acceleration commands proportionally to the difference between desired velocity and actual velocity.

This is a proportional feedback control law.

**Formulas**

Horizontal acceleration:

$$
a_N=K_s(v_{N,d}-v_N)
$$

$$
a_E=K_s(v_{E,d}-v_E)
$$

Vertical acceleration:

$$
a_U=K_v(v_{U,d}-v_U)
$$

Variables:

- $a_N,a_E,a_U$: commanded accelerations along North, East and Up (m/s²).
- $K_s$: horizontal speed gain (s⁻¹).
- $K_v$: vertical speed gain (s⁻¹).
- $v_{N,d},v_{E,d},v_{U,d}$: desired velocity components (m/s).
- $v_N,v_E,v_U$: actual velocity components (m/s).

**Usage**

Calculates the acceleration required to correct the difference between the aircraft's current velocity and its desired velocity.

**Methods**

- `FlightController._pursue()` — `control/flight_controller.py`

---

#### 2\. Linear Interpolation

**Description**

The battery model uses a linear relationship between State of Charge (SoC) and open-circuit voltage.

**Formula**

$$
V_{OCV}=V_{cutoff}+SoC(V_{full}-V_{cutoff})
$$

Variables:

- $V_{OCV}$: open-circuit voltage (V).
- $V_{cutoff}$: discharge cutoff voltage (V).
- $V_{full}$: full-charge voltage (V).
- $SoC$: state-of-charge ratio, between 0 and 1.

**Usage**

Estimates the battery's open-circuit voltage from its remaining charge.

**Methods**

- `BatteryModel.open_circuit_voltage()` — `powertrain/battery.py`

---

#### 3\. Multiplicative Derating

**Description**

The propulsor maximum thrust is reduced by several independent multiplicative factors.

**Formula**

$$
T_{max}=T_{base}\cdot f_V\cdot f_\rho\cdot f_d
$$

Where:

$$
f_V=\min\left(1,\max\left(0,\frac{V}{V_{ref}}\right)\right)
$$

$$
f_\rho=\min\left(1,\max\left(0,\frac{\rho}{\rho_{ref}}\right)\right)
$$

Variables:

- $T_{max}$: available maximum thrust (N).
- $T_{base}$: reference maximum thrust (N).
- $f_V$: voltage factor.
- $f_\rho$: air-density factor.
- $f_d$: physical fault derating factor.
- $V$: current battery voltage (V).
- $V_{ref}$: reference voltage (V).
- $\rho$: current air density (kg/m³).
- $\rho_{ref}$: reference air density (kg/m³).

**Usage**

Models the reduction in available thrust caused by battery voltage, atmospheric density and physical faults.

**Methods**

- `Propulsor.max_thrust()` — `dynamics/propulsor.py`
- `Powertrain.max_thrust()` — `powertrain/powertrain.py`

---

#### 4\. Battery Capacity and State of Charge

**Description**

The battery model calculates the remaining capacity and its ratio relative to effective capacity.

**Formulas**

Effective capacity:

$$
C_{eff}=C_{nom}\cdot f_C
$$

Remaining charge:

$$
Q_{remaining}=SoC\cdot C_{eff}
$$

New state of charge:

$$
SoC_{new}=\frac{Q_{new}}{C_{eff}}
$$

Variables:

- $C_{eff}$: effective battery capacity (mAh).
- $C_{nom}$: nominal battery capacity (mAh).
- $f_C$: capacity multiplier.
- $Q_{remaining}$: remaining charge (mAh).
- $Q_{new}$: remaining charge after discharge (mAh).
- $SoC$: current state-of-charge ratio.

**Usage**

Models the remaining battery capacity, including capacity degradation caused by physical faults.

**Methods**

- `BatteryModel.discharge()` — `powertrain/battery.py`

---

#### 5\. Physical Fault Multipliers

**Description**

Physical faults modify the effective characteristics of the battery and propulsion system.

**Formulas**

Propulsor derating:

$$
f_{d,new}=f_{d,old}(1-d)
$$

Resistance multiplier:

$$
f_{R,new}=f_{R,old}(1+d)
$$

Capacity multiplier:

$$
f_{C,new}=f_{C,old}(1-d)
$$

Variables:

- $d$: fault magnitude.
- $f_d$: thrust derating factor.
- $f_R$: battery resistance multiplier.
- $f_C$: battery capacity multiplier.

**Usage**

Represents physical degradation introduced during a simulation run.

**Methods**

- `Powertrain.apply_physical_fault()` — `powertrain/powertrain.py`

---

#### 6\. Time and Event Calculations

**Description**

The simulation uses arithmetic operations to calculate event expiration, adoption times and simulation progression.

**Formulas**

Simulation clock:

$$
t_{n+1}=t_n+\Delta t
$$

Wind gust expiration:

$$
t_{expiry}=t_{start}+T_{gust}
$$

Known wind adoption:

$$
t_{adopt}=t_{event}+\max(0,T_{lag})
$$

Variables:

- $t_n$: current simulation time (s).
- $\Delta t$: simulation time step (s).
- $T_{gust}$: gust duration (s).
- $T_{lag}$: wind re-estimation lag (s).

**Usage**

Controls simulation time progression, wind gust duration and delayed adoption of updated wind estimates.

**Methods**

- `SimulationClock.tick()` — `simulation/clock.py`
- `Environment.apply_gust()` — `environment/environment.py`

---

### Geometry

#### 1\. Three-Dimensional Euclidean Distance

**Description**

The Euclidean distance calculates the straight-line distance between two positions in three-dimensional Cartesian coordinates.

**Formula**

$$
d=\sqrt{(x_2-x_1)^2+(y_2-y_1)^2+(z_2-z_1)^2}
$$

Variables:

- $d$: three-dimensional distance (m).
- $x_1,x_2$: North coordinates (m).
- $y_1,y_2$: East coordinates (m).
- $z_1,z_2$: Up coordinates (m).

**Usage**

Calculates the distance between the aircraft and its navigation target.

It is also used to calculate waypoint segment lengths and the total flight-plan distance.

**Methods**

- `LocalPosition.distance_to()` — `shared/frames.py`
- `FlightController._pursue()` — `control/flight_controller.py`
- `FlightSimulation._compute_path_geometry()` — `simulation/flight_simulation.py`

---

#### 2\. Horizontal Euclidean Distance

**Description**

A two-dimensional Euclidean distance calculation restricted to the horizontal North-East plane.

**Formula**

$$
d_h=\sqrt{(x_2-x_1)^2+(y_2-y_1)^2}
$$

Variables:

- $d_h$: horizontal distance (m).
- $x_1,x_2$: North coordinates (m).
- $y_1,y_2$: East coordinates (m).

**Usage**

Calculates horizontal distance independently of altitude.

**Methods**

- `LocalPosition.horizontal_distance_to()` — `shared/frames.py`

---

#### 3\. Three-Dimensional Vector Magnitude

**Description**

The magnitude of a three-dimensional vector is calculated using the Euclidean norm.

**Formula**

$$
|\vec v|=\sqrt{v_x^2+v_y^2+v_z^2}
$$

Variables:

- $|\vec v|$: vector magnitude.
- $v_x$: North component.
- $v_y$: East component.
- $v_z$: Up component.

**Usage**

Calculates the magnitude of the aircraft's velocity and the magnitude of its demanded thrust.

**Methods**

- `LocalVelocity.speed_mps()` — `shared/frames.py`
- `FlightController._pursue()` — `control/flight_controller.py`

---

#### 4\. Horizontal Vector Magnitude

**Description**

Calculates the magnitude of a vector projected onto the horizontal plane.

**Formula**

$$
|\vec v_h|=\sqrt{v_x^2+v_y^2}
$$

Variables:

- $|\vec v_h|$: horizontal vector magnitude.
- $v_x$: North component.
- $v_y$: East component.

**Usage**

Calculates horizontal velocity and horizontal commanded speed.

**Methods**

- `LocalVelocity.horizontal_speed_mps()` — `shared/frames.py`
- `FlightController._pursue()` — `control/flight_controller.py`

---

#### 5\. Vector Normalization

**Description**

Vector normalization produces a unit vector by dividing each component by the vector's magnitude.

**Formulas**

$$
u_x=\frac{x}{d}
$$

$$
u_y=\frac{y}{d}
$$

$$
u_z=\frac{z}{d}
$$

Variables:

- $u_x,u_y,u_z$: normalized vector components.
- $x,y,z$: original vector components.
- $d$: vector magnitude.

**Usage**

Normalizes the displacement vector between two waypoints to determine the direction of a flight-plan segment.

The controller also uses displacement divided by distance to obtain the direction toward its target.

**Methods**

- `FlightSimulation._update_path_progress()` — `simulation/flight_simulation.py`
- `FlightController._pursue()` — `control/flight_controller.py`

---

#### 6\. Vector Projection and Dot Product

**Description**

The dot product projects the aircraft's displacement onto the direction of a waypoint segment.

**Formula**

$$
p=(\vec r-\vec r_0)\cdot\hat u
$$

Expanded:

$$
p=(x-x_0)u_x+(y-y_0)u_y+(z-z_0)u_z
$$

Variables:

- $p$: projected distance along the segment (m).
- $\vec r$: current aircraft position.
- $\vec r_0$: segment starting position.
- $\hat u$: normalized segment direction.
- $u_x,u_y,u_z$: normalized direction components.

**Usage**

Determines how far the aircraft has progressed along the current waypoint segment.

**Methods**

- `FlightSimulation._update_path_progress()` — `simulation/flight_simulation.py`

---

#### 7\. Projection Clamping

**Description**

The projected position is constrained to the segment boundaries.

**Formula**

$$
p_{clamped}=\min(L,\max(0,p))
$$

Variables:

- $p$: projected distance.
- $L$: segment length.
- $p_{clamped}$: projection restricted to the segment.

**Usage**

Prevents the aircraft's projected position from exceeding the beginning or end of the current waypoint segment.

**Methods**

- `FlightSimulation._update_path_progress()` — `simulation/flight_simulation.py`

---

#### 8\. Flight Path Progress Percentage

**Description**

Calculates the percentage of the total flight-plan distance completed.

**Formula**

$$
Progress(\%)=
\min\left(100,\frac{100L_{progress}}{L_{total}}\right)
$$

Variables:

- $L_{progress}$: maximum recorded path progress (m).
- $L_{total}$: total flight-plan distance (m).
- $Progress$: percentage of path completion.

**Usage**

Calculates mission progress and allows events triggered by flight-plan progress to be evaluated.

**Methods**

- `FlightSimulation._path_progress_pct()` — `simulation/flight_simulation.py`

---

#### 9\. Geodetic to Local Cartesian Coordinate Conversion

**Description**

The application converts geodetic coordinates (latitude, longitude and altitude) into a local North-East-Up Cartesian coordinate system.

Two implementations are present in the supplied documents.

**Formula A — Small-angle flat-earth approximation**

$$
x_N=(\phi-\phi_0)\cdot111320
$$

$$
y_E=(\lambda-\lambda_0)\cdot111320\cos(\phi_0)
$$

$$
z_U=h-h_0
$$

Variables:

- $\phi$: target latitude (degrees).
- $\phi_0$: origin latitude (degrees).
- $\lambda$: target longitude (degrees).
- $\lambda_0$: origin longitude (degrees).
- $h$: target altitude AMSL (m).
- $h_0$: origin altitude AMSL (m).
- $x_N,y_E,z_U$: local coordinates (m).

**Usage**

Converts authored flight-plan waypoints into local coordinates around the takeoff origin.

**Methods**

- `Origin.to_local_position()` — `navigation/flight_plan.py`

**Formula B — Spherical Earth approximation**

$$
x_N=R_E\Delta\phi
$$

$$
y_E=R_E\cos(\phi_0)\Delta\lambda
$$

$$
z_U=h-h_0
$$

Where:

$$
\Delta\phi=(\phi-\phi_0)\frac{\pi}{180}
$$

$$
\Delta\lambda=(\lambda-\lambda_0)\frac{\pi}{180}
$$

Variables:

- $R_E$: mean Earth radius (m).
- $\Delta\phi$: latitude difference (rad).
- $\Delta\lambda$: longitude difference (rad).
- $\phi_0$: origin latitude (rad).

**Usage**

Performs geodetic-to-local conversion using the mean Earth radius.

**Methods**

- `geodetic_to_local()` — `shared/frame_conversions.py`

---

#### 10\. Local Cartesian to Geodetic Coordinate Conversion

**Description**

The inverse of the spherical Earth approximation used in the coordinate conversion module.

**Formulas**

$$
\phi=\phi_0+\frac{x_N}{R_E}\frac{180}{\pi}
$$

$$
\lambda=\lambda_0+
\frac{y_E}{R_E\cos(\phi_0)}
\frac{180}{\pi}
$$

$$
h=h_0+z_U
$$

Variables:

- $\phi$: resulting latitude (degrees).
- $\lambda$: resulting longitude (degrees).
- $h$: resulting altitude AMSL (m).
- $x_N,y_E,z_U$: local coordinates.
- $R_E$: mean Earth radius (m).

**Usage**

Converts local simulation coordinates back into geodetic coordinates for external representation.

**Methods**

- `local_to_geodetic()` — `shared/frame_conversions.py`

---

#### 11\. Trigonometric Direction Calculation

**Description**

The application uses trigonometric functions to determine the direction of the aircraft's thrust and its required orientation.

**Formulas**

Heading angle:

$$
\psi=\operatorname{atan2}(\Delta y,\Delta x)
$$

Horizontal distance:

$$
d_h=\sqrt{\Delta x^2+\Delta y^2}
$$

Variables:

- $\psi$: yaw angle (rad).
- $\Delta x$: North displacement.
- $\Delta y$: East displacement.
- $d_h$: horizontal displacement magnitude.

**Usage**

Determines the yaw direction toward a navigation target.

**Methods**

- `FlightController._pursue()` — `control/flight_controller.py`

---

#### 12\. ZYX Euler Rotation Matrix — Body Up-Axis Projection

**Description**

The propulsor uses trigonometric relationships corresponding to a ZYX Euler rotation to determine the direction of the body up-axis in the local North-East-Up frame.

**Formulas**

$$
b_N=\cos(\psi)\sin(\theta)\cos(\phi)
+\sin(\psi)\sin(\phi)
$$

$$
b_E=\sin(\psi)\sin(\theta)\cos(\phi)
-\cos(\psi)\sin(\phi)
$$

$$
b_U=\cos(\theta)\cos(\phi)
$$

Variables:

- $b_N$: North component of the body up-axis.
- $b_E$: East component of the body up-axis.
- $b_U$: Up component of the body up-axis.
- $\phi$: roll angle (rad).
- $\theta$: pitch angle (rad).
- $\psi$: yaw angle (rad).

**Usage**

Transforms the thrust magnitude and commanded attitude into a three-dimensional thrust force vector.

**Methods**

- `Propulsor.actuate()` — `dynamics/propulsor.py`

---

#### 13\. Inverse Attitude Calculation

**Description**

The controller calculates roll and pitch angles from the desired thrust vector in the yaw-aligned frame.

The implementation uses inverse trigonometric functions.

**Formulas**

$$
h_x=\frac{F_N\cos(\psi)+F_E\sin(\psi)}{T}
$$

$$
h_y=\frac{-F_N\sin(\psi)+F_E\cos(\psi)}{T}
$$

$$
\theta=\arcsin(h_x)
$$

$$
\phi=\arcsin(-h_y)
$$

Variables:

- $F_N$: North thrust component (N).
- $F_E$: East thrust component (N).
- $T$: total thrust magnitude (N).
- $h_x,h_y$: normalized horizontal components in the yaw-aligned frame.
- $\phi$: roll angle (rad).
- $\theta$: pitch angle (rad).
- $\psi$: yaw angle (rad).

**Usage**

Determines the roll and pitch attitude needed to orient the propulsor's body up-axis toward the requested thrust vector.

The implementation clamps the inverse-trigonometric inputs to the interval $[-1,1]$.

**Methods**

- `_attitude_for()` — `control/flight_controller.py`

---

## Physics

### Classical Mechanics

#### 1\. Newton's Second Law of Motion

**Description**

Newton's second law relates the net force applied to an object to its mass and acceleration.

**Formula**

$$
\vec F_{net}=m\vec a
$$

Rearranged:

$$
\vec a=\frac{\vec F_{net}}{m}
$$

Variables:

- $\vec F_{net}$: resultant force (N).
- $m$: aircraft mass (kg).
- $\vec a$: acceleration (m/s²).

**Usage**

Calculates the acceleration resulting from thrust, aerodynamic drag and gravity.

**Methods**

- `gravity_force()` — `dynamics/integrator.py`
- `integrate()` — `dynamics/integrator.py`

---

#### 2\. Weight and Gravitational Force

**Description**

The weight of the aircraft is calculated using its mass and gravitational acceleration.

**Formulas**

Weight magnitude:

$$
W=mg
$$

Gravitational force vector:

$$
\vec F_g=(0,0,-mg)
$$

Variables:

- $W$: aircraft weight (N).
- $m$: aircraft mass (kg).
- $g$: gravitational acceleration (m/s²).
- $\vec F_g$: gravitational force vector.

The application uses:

$$
g=9.80665\;m/s^2
$$

**Usage**

Calculates the force exerted by gravity on the aircraft and the thrust needed to sustain its weight.

**Methods**

- `FlightController.decide()` — `control/flight_controller.py`
- `FlightController._pursue()` — `control/flight_controller.py`
- `gravity_force()` — `dynamics/integrator.py`
- `FlightEnvelope.derive()` — `powertrain/flight_envelope.py`

---

#### 3\. Semi-Implicit Euler Integration

**Description**

The simulation integrates aircraft motion using the semi-implicit Euler numerical integration method.

Velocity is updated first, then position is updated using the new velocity.

**Formulas**

Net force:

$$
\vec F_{net}=\vec F_T+\vec F_D+\vec F_g
$$

Acceleration:

$$
\vec a_n=\frac{\vec F_{net}}{m}
$$

Updated velocity:

$$
\vec v_{n+1}=\vec v_n+\vec a_n\Delta t
$$

Updated position:

$$
\vec r_{n+1}=\vec r_n+\vec v_{n+1}\Delta t
$$

Variables:

- $\vec F_T$: thrust force (N).
- $\vec F_D$: aerodynamic drag force (N).
- $\vec F_g$: gravitational force (N).
- $m$: aircraft mass (kg).
- $\vec a_n$: acceleration (m/s²).
- $\vec v_n$: current velocity (m/s).
- $\vec v_{n+1}$: updated velocity (m/s).
- $\vec r_n$: current position (m).
- $\vec r_{n+1}$: updated position (m).
- $\Delta t$: simulation time step (s).

**Usage**

Updates the aircraft's velocity and position at each simulation tick.

The aircraft's attitude is carried unchanged by this integration method.

**Methods**

- `integrate()` — `dynamics/integrator.py`

---

#### 4\. Ground Contact and Descent Rate

**Description**

The simulation determines whether ground contact is a controlled touchdown or an impact by comparing descent rate with a configured threshold.

**Formulas**

Descent rate:

$$
v_d=-v_U
$$

Controlled touchdown condition:

$$
v_d\leq v_{threshold}
$$

Impact condition:

$$
v_d>v_{threshold}
$$

Variables:

- $v_d$: positive descent rate (m/s).
- $v_U$: vertical velocity, positive upward (m/s).
- $v_{threshold}$: controlled-descent threshold (m/s).

**Usage**

Classifies ground contact as either `TOUCHDOWN` or `IMPACT`.

**Methods**

- `integrate()` — `dynamics/integrator.py`

---

### Fluid Mechanics and Aerodynamics

#### 1\. Quadratic Aerodynamic Drag

**Description**

The application implements a quadratic aerodynamic drag model, referred to in the source code as cube drag.

The drag force is proportional to air density, drag area and the square of air-relative speed.

**Formulas**

Drag magnitude:

$$
F_D=\frac{1}{2}\rho C_dA v^2
$$

Drag coefficient factor:

$$
k=\frac{1}{2}\rho C_dA
$$

Vector form:

$$
\vec F_D=-\frac{1}{2}\rho C_dA|\vec v_{rel}|\vec v_{rel}
$$

Variables:

- $F_D$: drag force magnitude (N).
- $\rho$: air density (kg/m³).
- $C_dA$: drag area (m²).
- $C_d$: dimensionless drag coefficient.
- $A$: reference area (m²).
- $v$: air-relative speed (m/s).
- $\vec v_{rel}$: air-relative velocity vector (m/s).

**Usage**

Calculates the aerodynamic force opposing the aircraft's movement relative to the surrounding air.

**Methods**

- `CubeDrag.drag_force()` — `dynamics/drag.py`

---

#### 2\. Air-Relative Velocity

**Description**

The application calculates air-relative velocity by subtracting the wind velocity from the aircraft's ground velocity.

**Formula**

$$
\vec v_{rel}=\vec v_{ground}-\vec v_{wind}
$$

Expanded:

$$
v_{rel,N}=v_N-w_N
$$

$$
v_{rel,E}=v_E-w_E
$$

$$
v_{rel,U}=v_U-w_U
$$

Variables:

- $\vec v_{rel}$: air-relative velocity (m/s).
- $\vec v_{ground}$: ground velocity (m/s).
- $\vec v_{wind}$: wind velocity (m/s).

**Usage**

Determines the velocity experienced by the aircraft relative to the moving air mass.

This velocity is used by the aerodynamic drag calculation.

**Methods**

- `WindVector.relative_velocity()` — `shared/frames.py`

---

#### 3\. Drag Feedforward Compensation

**Description**

The flight controller estimates aerodynamic drag and adds a compensating force to the commanded thrust.

The implementation uses the same quadratic drag relationship as the aerodynamic drag model.

**Formulas**

Drag coefficient factor:

$$
k=\frac{1}{2}\rho C_dA
$$

Feedforward force:

$$
F_{ff}=k|v_{rel}|v_{rel}
$$

Component-wise:

$$
F_{ff,N}=k|v_{rel,N}|v_{rel,N}
$$

$$
F_{ff,E}=k|v_{rel,E}|v_{rel,E}
$$

$$
F_{ff,U}=k|v_{rel,U}|v_{rel,U}
$$

Variables:

- $F_{ff}$: feedforward force (N).
- $k$: drag factor.
- $v_{rel}$: air-relative velocity component (m/s).
- $\rho$: air density (kg/m³).
- $C_dA$: drag area (m²).

**Usage**

Compensates for estimated aerodynamic drag when calculating demanded thrust.

The controller uses known wind rather than actual wind for this calculation.

**Methods**

- `FlightController._pursue()` — `control/flight_controller.py`
- `envelope_drag_factor()` — `control/flight_controller.py`

---

#### 4\. Actuator Disk Theory — Induced Velocity

**Description**

The powertrain uses actuator disk theory to estimate the induced airflow velocity generated by the propulsor.

**Formula**

$$
v_i=\sqrt{\frac{T}{2\rho A}}
$$

Variables:

- $v_i$: induced velocity (m/s).
- $T$: thrust (N).
- $\rho$: air density (kg/m³).
- $A$: actuator disk area (m²).

**Usage**

Calculates the induced airflow velocity required for the induced power estimation.

**Methods**

- `Powertrain._induced_power_watts()` — `powertrain/powertrain.py`

---

#### 5\. Actuator Disk Theory — Induced Power

**Description**

The powertrain estimates the mechanical induced power required to generate thrust using actuator disk theory.

**Formulas**

$$
P_i=T\sqrt{\frac{T}{2\rho A}}
$$

Including propulsive efficiency:

$$
P_{electrical}=\frac{T v_i}{\eta}
$$

Combined:

$$
P_{electrical}=
\frac{T}{\eta}
\sqrt{\frac{T}{2\rho A}}
$$

Variables:

- $P_i$: induced mechanical power (W).
- $P_{electrical}$: electrical power demand (W).
- $T$: demanded thrust (N).
- $\rho$: air density (kg/m³).
- $A$: actuator disk area (m²).
- $v_i$: induced velocity (m/s).
- $\eta$: propulsive efficiency.

**Usage**

Estimates the power required by the propulsion system and supplies this value to the battery discharge model.

**Methods**

- `Powertrain.discharge()` — `powertrain/powertrain.py`
- `Powertrain._induced_power_watts()` — `powertrain/powertrain.py`

---

#### 6\. Flight Envelope — Maximum Climb Rate

**Description**

The flight envelope calculates the maximum climb rate from the thrust available beyond aircraft weight and the aerodynamic drag factor.

**Formula**

$$
v_{climb,max}=
\sqrt{\frac{T_{max}-W}{k}}
$$

Where:

$$
k=\frac{1}{2}\rho C_dA
$$

Variables:

- $v_{climb,max}$: maximum climb rate (m/s).
- $T_{max}$: maximum available thrust (N).
- $W$: aircraft weight (N).
- $k$: aerodynamic drag factor.
- $\rho$: air density (kg/m³).
- $C_dA$: drag area (m²).

**Usage**

Determines the maximum vertical climb rate supported by the available thrust.

**Methods**

- `FlightEnvelope.derive()` — `powertrain/flight_envelope.py`

---

#### 7\. Flight Envelope — Maximum Descent Rate

**Description**

The maximum descent rate is derived from the equilibrium between aircraft weight and aerodynamic drag during freefall.

**Formula**

$$
v_{descent,max}=\sqrt{\frac{W}{k}}
$$

Where:

$$
k=\frac{1}{2}\rho C_dA
$$

Variables:

- $v_{descent,max}$: maximum descent rate (m/s).
- $W$: aircraft weight (N).
- $k$: aerodynamic drag factor.

**Usage**

Calculates the drag-limited maximum descent rate.

This value is also used by the controller to reconstruct the drag coefficient factor.

**Methods**

- `FlightEnvelope.derive()` — `powertrain/flight_envelope.py`
- `envelope_drag_factor()` — `control/flight_controller.py`

---

#### 8\. Flight Envelope — Maximum Horizontal Speed

**Description**

The application calculates the horizontal thrust available after accounting for the thrust required to counteract aircraft weight.

It then uses the drag model to derive maximum horizontal speed.

**Formulas**

Horizontal thrust:

$$
T_h=\sqrt{T_{max}^2-W^2}
$$

Maximum horizontal speed:

$$
v_{h,max}=\sqrt{\frac{T_h}{k}}
$$

Variables:

- $T_h$: available horizontal thrust (N).
- $T_{max}$: maximum available thrust (N).
- $W$: aircraft weight (N).
- $v_{h,max}$: maximum horizontal speed (m/s).
- $k$: aerodynamic drag factor.

**Usage**

Determines the maximum horizontal speed allowed by the current flight envelope.

**Methods**

- `FlightEnvelope.derive()` — `powertrain/flight_envelope.py`

---

### Thermodynamics and Atmospheric Physics

#### 1\. International Standard Atmosphere — Temperature Lapse Rate

**Description**

The atmosphere model uses a constant temperature lapse rate to calculate air temperature as a function of altitude.

**Formula**

$$
T(z)=T_0-Lz
$$

Variables:

- $T(z)$: temperature at altitude $z$ (°C).
- $T_0$: ground temperature (°C).
- $L$: ISA temperature lapse rate (K/m).
- $z$: relative altitude above the origin (m).

The application defines:

$$
L=0.0065\;K/m
$$

**Usage**

Calculates atmospheric temperature at the aircraft's current relative altitude.

**Methods**

- `Atmosphere.temperature_at()` — `environment/atmosphere.py`

---

#### 2\. Ideal Gas Law

**Description**

The atmosphere model uses the ideal gas law to calculate air density from pressure and absolute temperature.

**Formula**

$$
PV=mRT
$$

Rearranged into density:

$$
\rho=\frac{P}{RT}
$$

Variables:

- $P$: atmospheric pressure (Pa).
- $V$: gas volume (m³).
- $m$: gas mass (kg).
- $R$: specific gas constant for air (J/kg/K).
- $T$: absolute temperature (K).
- $\rho$: air density (kg/m³).

The application uses:

$$
R=287.05\;J/(kg\cdot K)
$$

**Usage**

Calculates reference air density at ground level using ground pressure and temperature.

**Methods**

- `Atmosphere.air_density_at()` — `environment/atmosphere.py`

---

#### 3\. Barometric Formula — ISA Density Profile

**Description**

The atmosphere model calculates air density at altitude using the International Standard Atmosphere barometric profile for a constant temperature lapse rate.

**Formulas**

Temperature ratio:

$$
\frac{T(z)}{T_0}
$$

Barometric exponent:

$$
n=\frac{g}{RL}-1
$$

Air density:

$$
\rho(z)=\rho_0
\left(\frac{T(z)}{T_0}\right)^n
$$

Ground-level density:

$$
\rho_0=\frac{P_0}{RT_0}
$$

Variables:

- $\rho(z)$: air density at altitude (kg/m³).
- $\rho_0$: reference air density at the origin (kg/m³).
- $T(z)$: absolute temperature at altitude (K).
- $T_0$: absolute ground temperature (K).
- $g$: gravitational acceleration (m/s²).
- $R$: specific gas constant for air.
- $L$: temperature lapse rate (K/m).
- $P_0$: ground pressure (Pa).
- $n$: barometric exponent.

**Usage**

Calculates altitude-dependent air density, which influences aerodynamic drag and maximum propulsor thrust.

**Methods**

- `Atmosphere.air_density_at()` — `environment/atmosphere.py`

---

### Electrical Physics

#### 1\. Electrical Power

**Description**

The powertrain calculates total electrical power consumption as the sum of base electrical consumption and propulsion-related consumption.

**Formula**

$$
P_{total}=P_{base}+P_{propulsion}
$$

Variables:

- $P_{total}$: total electrical power demand (W).
- $P_{base}$: constant avionics and base power demand (W).
- $P_{propulsion}$: propulsion electrical power demand (W).

**Usage**

Calculates the total electrical power drawn from the battery.

**Methods**

- `Powertrain.discharge()` — `powertrain/powertrain.py`

---

#### 2\. Electrical Energy and Battery Discharge

**Description**

The battery model converts electrical power consumption over a time interval into a reduction in remaining battery capacity.

**Formulas**

Energy:

$$
E=P\Delta t
$$

Energy conversion:

$$
1Wh=3600J
$$

Charge consumption:

$$
\Delta Q=
\frac{P\Delta t}{3600V_{nom}}
$$

In the implementation's units:

$$
\Delta Q_{mAh}=
\frac{P\Delta t}{3.6V_{nom}}
$$

Variables:

- $E$: consumed electrical energy (J).
- $P$: electrical power (W).
- $\Delta t$: elapsed time (s).
- $\Delta Q_{mAh}$: charge consumed (mAh).
- $V_{nom}$: nominal battery voltage (V).

**Usage**

Calculates battery capacity consumption during each simulation tick.

**Methods**

- `BatteryModel.discharge()` — `powertrain/battery.py`

---

#### 3\. Ohm's Law

**Description**

The battery model uses the relationship between electrical current, voltage and resistance to calculate voltage sag under load.

**Formula**

$$
V=IR
$$

Rearranged:

$$
I=\frac{P}{V_{nom}}
$$

Voltage drop:

$$
\Delta V=IR
$$

Terminal voltage:

$$
V_{terminal}=V_{OCV}-IR
$$

Variables:

- $V$: electrical voltage (V).
- $I$: electrical current (A).
- $R$: internal resistance (Ω).
- $P$: electrical power demand (W).
- $V_{nom}$: nominal voltage (V).
- $V_{OCV}$: open-circuit voltage (V).
- $V_{terminal}$: loaded terminal voltage (V).

**Usage**

Models the battery voltage reduction under electrical load.

**Methods**

- `BatteryModel._terminal_voltage()` — `powertrain/battery.py`

---

## Chemistry

No chemical equations or chemical reaction models are explicitly implemented in the supplied Python documents.

The battery model represents electrical characteristics, including charge, voltage, internal resistance and capacity. It does not model electrochemical reactions, electrode chemistry or chemical species.

---

## Duplicated Formulas

The following formulas or mathematical relationships appear more than once in the application.

| Formula | Scientific name | Implementations |
| --- | --- | --- |
| $W=mg$ | Weight / gravitational force | `FlightController.decide()` — `control/flight_controller.py`, `FlightController._pursue()` — `control/flight_controller.py`, `gravity_force()` — `dynamics/integrator.py`, `FlightEnvelope.derive()` — `powertrain/flight_envelope.py` |
| $d=\sqrt{x^2+y^2+z^2}$ | Three-dimensional Euclidean distance | `LocalPosition.distance_to()` — `shared/frames.py`, `FlightController._pursue()` — `control/flight_controller.py`, `FlightSimulation._compute_path_geometry()` — `simulation/flight_simulation.py` |
| $v=\sqrt{x^2+y^2+z^2}$ | Three-dimensional vector magnitude | `LocalVelocity.speed_mps()` — `shared/frames.py`, `FlightController._pursue()` — `control/flight_controller.py` |
| $d_h=\sqrt{x^2+y^2}$ | Horizontal Euclidean distance | `LocalPosition.horizontal_distance_to()` — `shared/frames.py`, `FlightController._pursue()` — `control/flight_controller.py` |
| $k=\frac12\rho C_dA$ | Quadratic aerodynamic drag factor | `CubeDrag.drag_force()` — `dynamics/drag.py`, `FlightEnvelope.derive()` — `powertrain/flight_envelope.py`, `FlightController._pursue()` — `control/flight_controller.py` |
| $\vec v_{rel}=\vec v_{ground}-\vec v_{wind}$ | Relative velocity | `WindVector.relative_velocity()` — `shared/frames.py`, `FlightController._pursue()` — `control/flight_controller.py` (known-wind component calculations) |
| $T_{max}=T_{base}f_Vf_\rho f_d$ | Multiplicative thrust derating | `Propulsor.max_thrust()` — `dynamics/propulsor.py`, `Powertrain.max_thrust()` — `powertrain/powertrain.py` |
| $\vec F_{net}=m\vec a$ | Newton's second law | `gravity_force()` — `dynamics/integrator.py`, `integrate()` — `dynamics/integrator.py`, `FlightController._pursue()` — `control/flight_controller.py` |
| Trigonometric Euler rotation | ZYX rotation transformation | `Propulsor.actuate()` — `dynamics/propulsor.py`, `_attitude_for()` — `control/flight_controller.py` (forward and inverse calculations) |
| $P=T\sqrt{\frac{T}{2\rho A}}$ | Actuator disk induced power | `Powertrain._induced_power_watts()` — `powertrain/powertrain.py` |
| $\rho=P/(RT)$ | Ideal gas law, density form | `Atmosphere.air_density_at()` — `environment/atmosphere.py` |

**Important distinction:** Some formulas are repeated because the same physical relationship is independently implemented in different parts of the application. Others are mathematically related but serve different purposes. For example, the forward ZYX rotation in `Propulsor.actuate()` converts attitude into thrust direction, whereas `_attitude_for()` calculates attitude from a desired thrust direction.