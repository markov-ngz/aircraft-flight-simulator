from pathlib import Path

from aircraft_flight_simulator.application.ports.aircraft_repository import (
    AircraftPowertrain,
)
from aircraft_flight_simulator.application.ports.loader_port import AircraftLoader
from aircraft_flight_simulator.application.scenario.simulation_scenario import (
    VehicleIdentity,
)
from aircraft_flight_simulator.domain.dynamics.aircraft import Aircraft
from aircraft_flight_simulator.domain.dynamics.drag import CubeDrag
from aircraft_flight_simulator.domain.dynamics.propulsor import Propulsor
from aircraft_flight_simulator.domain.powertrain.battery import BatteryModel
from aircraft_flight_simulator.domain.powertrain.powertrain import Powertrain
from aircraft_flight_simulator.infrastructure.loader_adapter.catalog_loader import (
    CatalogLoader,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.schemas.aircraft import (
    AircraftSchema,
)


class YamlAircraftLoader(AircraftLoader):
    """Load the aircraft catalog from one file or a directory of files."""

    def __init__(self, catalog_path: Path):
        self.catalog_path = Path(catalog_path)

    def load(self) -> list[AircraftPowertrain]:
        catalog_schema = CatalogLoader.load(self.catalog_path)
        return [
            self._map_to_composite(aircraft) for aircraft in catalog_schema.aircrafts
        ]

    def _map_to_composite(self, aircraft_schema: AircraftSchema) -> AircraftPowertrain:
        aircraft = Aircraft(
            mass_kg=aircraft_schema.airframe.mass_kg,
            drag=CubeDrag(drag_area_m2=aircraft_schema.airframe.drag_area_m2),
        )
        battery_model = BatteryModel(
            capacity_mah=aircraft_schema.powertrain.battery.capacity_mah,
            nominal_voltage=aircraft_schema.powertrain.battery.nominal_voltage,
            full_charge_voltage=aircraft_schema.powertrain.battery.full_charge_voltage,
            discharge_cutoff_voltage=aircraft_schema.powertrain.battery.discharge_cutoff_voltage,
            internal_resistance_ohm=aircraft_schema.powertrain.battery.internal_resistance_ohm,
        )
        propulsor = Propulsor(
            base_max_thrust_n=aircraft_schema.powertrain.propulsor.base_max_thrust_n,
            reference_voltage_v=aircraft_schema.powertrain.propulsor.reference_voltage_v,
            reference_air_density=aircraft_schema.powertrain.propulsor.reference_air_density,
        )
        powertrain = Powertrain(
            battery_model=battery_model,
            propulsor=propulsor,
            base_power_watts=aircraft_schema.powertrain.base_power_watts,
            propulsive_efficiency=aircraft_schema.powertrain.propulsive_efficiency,
            actuator_disk_area_m2=aircraft_schema.powertrain.actuator_disk_area_m2,
            battery_state=battery_model.initial_state,
        )
        return AircraftPowertrain(
            name=aircraft_schema.name,
            aircraft=aircraft,
            powertrain=powertrain,
            vehicle_identity=VehicleIdentity(
                name=aircraft_schema.name,
                system_id=aircraft_schema.identity.system_id,
                component_id=aircraft_schema.identity.component_id,
            ),
        )
