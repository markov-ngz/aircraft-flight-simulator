# Aircraft Flight Simulator

A CLI-based aircraft flight simulator producing telemetry streams (CSV, MAVLink and TLog).

The purpose of this project is to generate synthetic data for machine learning applications, particularly anomaly detection in industrial drone production lines.

<br>

<p align="center">
<img src="docs/assets/drone_field_2.png" width="45%" style="border-radius: 15px" alt="Drone in a field">
</p>

<br>

The simulator integrates multicopter rigid-body dynamics, aerodynamic drag, wind, battery discharge and propulsor limitations. A modeled flight controller follows waypoint targets using feedback from the simulated state and feedforward information about the known wind.

Scenarios are authored in YAML and describe:
- Aircrafts and their physical characteristics.
- Flight plans and waypoint navigation constraints.
- Environmental initial conditions, including steady wind.
- Scheduled events, including physical faults, capability degradations and wind gusts.
- Simulation configuration and random seed.



## Table of Contents

- [Installation](#installation)
- [Defining Simulations](#defining-simulations)
  - [Catalog Structure](#catalog-structure)
  - [Aircrafts](#aircrafts)
  - [Flight Plans](#flight-plans)
  - [Simulation Scenarios](#simulation-scenarios)
  - [Scheduled Events](#scheduled-events)
- [Running the Application](#running-the-application)
  - [Command-Line Options](#command-line-options)
- [Technical Overview](#technical-overview)
  - [Project Layout](#project-layout)
  - [Architecture](#architecture)
  - [Simulation Execution Flow](#simulation-execution-flow)
- [Current Limitations and Issues](#current-limitations-and-issues)
- [Review and Takeaways](#review-and-takeaways)
- [Additional Documentation](#additional-documentation)

---

## Installation

### Requirements

- Python >= 3.13
- [uv](https://docs.astral.sh/uv/)

Install the dependencies:

```bash
uv sync
```

This creates the virtual environment and installs the project dependencies and development tools.

Activate the virtual environment:

```bash
source .venv/bin/activate
```

---

## Defining Simulations

Simulations are defined through YAML catalogs.

A catalog groups three types of objects:

1. **Aircrafts:** Physical characteristics and powertrain parameters.
2. **Flight plans:** Origins and ordered waypoint definitions.
3. **Simulation scenarios:** References to an aircraft and a flight plan, together with environmental conditions, configuration and scheduled events.

An aircraft can be reused across multiple scenarios, as can a flight plan.

Each scenario represents one executable simulation. Multiple scenarios can be defined in the same catalog and are executed sequentially.

### Catalog Structure

The current catalog format uses schema version 2.

A complete example:

```yaml
schema_version: 2

simulation_scenarios:
  - name: basic_sim
    flight_plan: basic_flight # refer the plan by name
    aircraft: quadcopter_1 # refer the aircraft by name
    random_seed: 42

    environment:
      steady_wind_ned:
        n: 3.0
        e: 0.0
        d: 0.0
      ground_temperature_c: 20.0
      ground_pressure_hpa: 1013.25

    config: {}

    events:
      - event: wind_gust
        trigger:
          progression_percentage: 80.0
        wind_ned:
          n: 8.0
          e: 2.0
          d: 0.0
        duration_s: 10.0

      - event: physical_fault
        trigger:
          random: null
        kind: battery_resistance_loss
        magnitude: 2.0

      - event: capability_degradation
        trigger:
          sim_time_s: 70.0
        kind: gps_loss

aircrafts:
  - name: quadcopter_1

    identity:
      system_id: 1
      component_id: 1

    airframe:
      mass_kg: 1.5
      drag_area_m2: 0.03

    powertrain:
      battery:
        capacity_mah: 5200.0
        nominal_voltage: 14.8
        full_charge_voltage: 16.8
        discharge_cutoff_voltage: 13.2
        internal_resistance_ohm: 0.005

      propulsor:
        base_max_thrust_n: 30.0
        reference_voltage_v: 15.0

      base_power_watts: 10.0
      propulsive_efficiency: 0.65
      actuator_disk_area_m2: 0.25

flight_plans:
  - name: basic_flight

    origin:
      lat: 48.8566
      lon: 2.3522
      altitude_amsl: 100.0

    waypoints:
      - lat: 48.8567
        lon: 2.3522
        altitude_amsl: 120.0
        commanded_speed_mps: 5.0
        tolerance_radius_m: 2.0
        hold_time_s: 2.0

      - lat: 48.8568
        lon: 2.3523
        altitude_amsl: 110.0
        commanded_speed_mps: 5.0
        tolerance_radius_m: 2.0
        hold_time_s: 5.0
```

The catalog is validated against the Pydantic schemas before being loaded into the simulation.

### Aircrafts


Each aircraft contains four main elements:

| Element | Description |
|---|---|
| `name` | Unique identifier used by simulation scenarios |
| `identity` | MAVLink system and component identifiers |
| `airframe` | Physical properties, including mass and aerodynamic drag |
| `powertrain` | Battery, propulsor and power conversion parameters |

The powertrain combines:
- Battery capacity, voltage characteristics and internal resistance.
- Propulsor maximum thrust and reference operating conditions.
- Base power consumption.
- Propulsive efficiency.
- Actuator disk area.

Performance values such as the flight envelope are derived by the simulation rather than authored directly in the catalog.

### Flight Plans

The `flight_plans` section describes the navigation objectives.

A flight plan consists of:

- An origin expressed in WGS-84 latitude and longitude, with altitude above mean sea level (AMSL).
- An ordered list of waypoints.

Each waypoint defines:

| Field | Description |
|---|---|
| `lat` | WGS-84 latitude |
| `lon` | WGS-84 longitude |
| `altitude_amsl` | Target altitude above mean sea level, in metres |
| `commanded_speed_mps` | Commanded flight speed, in metres per second |
| `tolerance_radius_m` | Radius within which the waypoint is considered reached |
| `hold_time_s` | Time to remain at the waypoint before proceeding |

At least one waypoint is required.

### Simulation Scenarios

The `simulation_scenarios` section defines the actual simulations to execute.

Each scenario references an existing aircraft and flight plan.

| Field | Description |
|---|---|
| `name` | Unique scenario identifier |
| `flight_plan` | Reference to a flight plan |
| `aircraft` | Reference to a aircraft |
| `random_seed` | Seed used for stochastic behaviour |
| `environment` | Initial environmental conditions |
| `config` | Optional simulation configuration overrides |
| `events` | Scheduled events during the simulation |

Environmental initial conditions currently include:

- `steady_wind_ned`: Initial steady wind expressed in North-East-Down components, in m/s.
- `ground_temperature_c`: Ground-level temperature in degrees Celsius.
- `ground_pressure_hpa`: Ground-level atmospheric pressure in hPa.

The `config` section allows selected simulation parameters to override application defaults.

Available overrides include:

- `hover_threshold_mps`
- `rtl_speed_mps`
- `emergency_descent_speed_mps`
- `re_estimation_lag_s`
- `sustained_violation_duration_s`
- `controlled_descent_threshold_mps`
- `fallback_target_tolerance_m`
- `controller_speed_gain`
- `controller_vertical_gain`

These parameters are optional and fall back to application-owned defaults when omitted.

### Scheduled Events

Events introduce disturbances or failures during a simulation.

Three event categories are currently supported.

**1. Wind gust**

Introduces a temporary change in wind conditions.

```yaml
- event: wind_gust
  trigger:
    progression_percentage: 80.0
  wind_ned:
    n: 8.0
    e: 2.0
    d: 0.0
  duration_s: 10.0
```

**2. Physical fault**

Introduces a physical degradation affecting the aircraft.

```yaml
- event: physical_fault
  trigger:
    sim_time_s: 50.0
  kind: battery_resistance_loss
  magnitude: 2.0
```

The magnitude represents a fractional change whose interpretation depends on the fault type. For example, a resistance increase is expressed as a fractional increase, whereas thrust derating and battery capacity loss use fractions between 0 and 1.

**3. Capability degradation**

Introduces a loss of an aircraft capability or an observable system.

```yaml
- event: capability_degradation
  trigger:
    sim_time_s: 70.0
  kind: gps_loss
```

Events support four trigger modes:

| Trigger | Description |
|---|---|
| `sim_time_s` | Trigger at a specified simulation time, in seconds |
| `sim_time_ms` | Trigger at a specified simulation time, in milliseconds |
| `progression_percentage` | Trigger at a percentage of flight progression |
| `random` | Trigger using a random trigger mode |

Exactly one trigger mode must be specified per event.

For the random trigger, use:

```yaml
trigger:
  random: null
```

Events can also be defined directly using `sim_time_s` instead of a nested `trigger` section, but not both.

---

## Running the Application

Run a simulation scenario (equivalent to `run_command.sh`):

```bash
uv run aircraft-flight-simulator run \
    --catalog simulations.yaml \
    --simulation basic_sim \
    --output-adapter csv \
    --output-args output_file=output/basic_flight.csv \
    --verbose
```

Omit `--simulation` to execute all scenarios defined in the catalog.

Available output adapters:

- `csv`
- `debug`
- `mavlink`
- `tlog`

### Command-Line Options

| Option | Description |
|---|---|
| `--catalog PATH` | YAML catalog file or directory (default location if omitted) |
| `--simulation NAME` | Scenario to execute; all scenarios if omitted |
| `--output-adapter ADAPTER` | Overrides the scenario's configured output adapter |
| `--output-args KEY=VAL,...` | Adapter-specific options, e.g. `output_file=output/x.csv` |
| `--step-dt SECONDS` | Fixed simulation time step (default: 0.1) |
| `--realtime / --no-realtime` | Pace execution to wall-clock time (default: disabled) |
| `--realtime-speed-ratio RATIO` | Wall-clock speed multiplier when real-time execution is enabled (default: 1.0) |
| `--max-steps STEPS` | Maximum simulation steps per run (default: 10000) |
| `--verbose` | Enable verbose console output |

Global logging options:

- `--log-level {DEBUG,INFO,WARN,ERROR}`
- `--log-format`
- `--log-file`

For the complete list of available options:

```bash
uv run aircraft-flight-simulator run --help
```

---

## Technical Overview

### Project Layout

The project follows a Domain-Driven Design (DDD) inspired architecture, with a separation between domain logic, application orchestration, user interaction and infrastructure.

```text
src/aircraft_flight_simulator
│
├── domain/
│   ├── simulation/       # Simulation coordination, clock and event triggering
│   ├── control/          # Flight controller and control decisions
│   ├── navigation/       # Guidance and flight plan progression
│   ├── environment/      # Atmospheric conditions and wind
│   ├── powertrain/       # Propulsion and battery models
│   ├── dynamics/         # Force interactions and aircraft motion
│   └── shared/           # Shared concepts (local position, NED conversion, etc.)
│
├── application/
│   ├── use_cases/        # Simulation execution
│   ├── scenario/         # User-defined simulation scenarios
│   ├── telemetry/        # Telemetry information exposed to output adapters
│   └── ports/            # Interfaces between application and infrastructure
│
├── cli/                  # Command-line interface and argument parsing
│
└── infrastructure/
    ├── loader_adapter/   # Loading and initialization of simulation inputs
    ├── repository/       # In-memory repositories holding simulation objects
    └── output_adapter/   # CSV, debug, MAVLink and TLog exporters

tests/
├── unit/                 # Unit tests mirroring the source structure
├── integration/          # Integration tests
└── e2e/                  # End-to-end tests
```

### Architecture

The architecture separates the simulation logic from the application responsible for executing simulations and exporting telemetry.

The main responsibilities are:

**Domain**

Contains the simulation models and rules. It is intended to remain independent of I/O, MAVLink, external frameworks and wall-clock time.

**Application**

Coordinates simulation execution through use cases. It loads scenarios, initializes the simulation, advances execution and exposes telemetry through application ports.

**CLI**

Provides the user interface for selecting scenarios, configuring execution and specifying output options.

**Infrastructure**

Implements the adapters responsible for loading simulation inputs, storing objects and exporting telemetry.

The intention is to keep the CLI and infrastructure independent of the underlying physics and simulation rules.

This separation also makes it possible to execute the same simulation through different output adapters without introducing output-specific logic into the domain.

### Simulation Execution Flow

When a user launches a simulation, execution follows this general sequence:

1. The CLI parses the command-line arguments.
2. The corresponding application use case is invoked.
3. The scenario catalog is loaded and validated.
4. The selected scenario is resolved against its aircraft and flight plan definitions.
5. The simulation is initialized.
6. The use case advances the simulation clock until completion, while notifying telemetry observers.
7. The output adapter receives and exports the telemetry.

Inside the simulation, each time step follows this sequence:

1. Advance the simulation clock.
2. Apply scheduled events.
3. Calculate atmospheric conditions.
4. Discharge the battery using the previous thrust demand.
5. Calculate the Battery Endgame stage.
6. Calculate the Flight Envelope.
7. Compute the flight controller decision.
8. Calculate the delivered thrust.
9. Integrate aircraft dynamics.
10. Record the current thrust demand for the next time step.

The simulation continues through the defined waypoints until the last waypoint is reached or a terminal condition occurs, such as a crash or emergency landing.

---

## Current Limitations and Issues

The simulator is still an evolving project. Its current implementation has several limitations, particularly around the depth and consistency of the physical and guidance models.

Some of the main areas of concern are:

- **Physical model:** The rigid-body dynamics, propulsion and aerodynamic models are not yet sufficiently comprehensive to represent all relevant multicopter behaviours.
- **Guidance and control separation:** Flight progression and target management are distributed across navigation, simulation and flight control.
- **Model complexity:** Increasing physical model complexity may become difficult without revisiting some of the existing abstractions.
- **Model validation:** The simulator needs further validation against reference models or real-world flight data.
- **Fault modelling:** The available physical faults and capability degradations represent only a subset of possible aircraft failures.

These limitations should be considered when using the generated telemetry for machine learning or anomaly detection. Synthetic data does not automatically reproduce the statistical and physical characteristics of real flight data.

---

## Review and Takeaways

Would I approach this project the same way if I were starting again? Definitely not.

The initial objective was to generate synthetic data for machine learning applications. Consequently, the output port and telemetry generation were among the first architectural concerns, rather than the development of a physically consistent flight simulator.

The initial implementation used a two-dimensional approach, with altitude as an additional parameter and straight-line navigation between points.However, it quickly became apparent that wind and aircraft orientation (yaw, pitch and roll) could not be adequately represented with this approach.

A complete refactoring followed, but without enough prior consideration of propulsion, guidance and aircraft dynamics.

The result is an incomplete model in which increasing physical complexity would be difficult. The responsibilities of guidance and flight progression are also split across simulation, navigation and flight control. As an example, tt is not always clear where guidance should provide information, where the simulation should make progression decisions, and where the controller should take responsibility for handling those decisions.

Looking back, the architecture sometimes feels like spaghetti code hidden behind concepts that do not yet have enough depth or clearly defined responsibilities. The DDD-inspired separation provides a clean structural presentation, but it does not necessarily mean that the underlying domain model is well designed.

Still,  there is value in documenting architectural and technical failures. Ignoring them or concealing them behind abstractions would make it easier to reproduce the same mistakes in future projects. The main takeaway is that a clean architecture cannot compensate for an insufficient understanding of the domain being modelled.


---

## Additional Documentation

Further technical decisions and domain concepts are documented separately:

| Document | Description |
|---|---|
| [`docs/adr/`](docs/adr/) | Architecture Decision Records documenting architectural choices and their rationale |
| [`docs/glossary.md`](docs/glossary.md) | Domain terminology and definitions |
| [`docs/scientific_and_mathematics_formulas_usage.md`](docs/scientific_and_mathematics_formulas_usage.md) | Scientific concepts, mathematical formulas and their implementation in the simulator |