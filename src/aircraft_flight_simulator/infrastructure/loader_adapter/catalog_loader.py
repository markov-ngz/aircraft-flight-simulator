from pathlib import Path

from pydantic import ValidationError

from aircraft_flight_simulator.infrastructure.loader_adapter.exceptions import (
    CatalogError,
    DuplicateReferenceError,
    SchemaValidationError,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.schemas.catalog import (
    CatalogSchema,
)
from aircraft_flight_simulator.infrastructure.loader_adapter.yaml_file_helper import (
    YamlFileHelper,
)


class CatalogLoader:
    @classmethod
    def load(cls, catalog_path: Path) -> CatalogSchema:
        """Parse and merge every catalog file of the path into one catalog.

        Raises:
            CatalogError: If the path does not exist or no YAML file is found.
            SchemaValidationError: If any file fails schema v2 validation.
            DuplicateReferenceError: If two files define the same name.
        """
        if not catalog_path.exists():
            raise CatalogError(f"catalog path does not exist: '{catalog_path}'")

        yaml_paths = YamlFileHelper.resolve_files(path=catalog_path)
        if not yaml_paths:
            raise CatalogError(f"no YAML catalog file found under '{catalog_path}'")

        merged = CatalogSchema()
        for yaml_path in yaml_paths:
            merged = cls._merge(merged, cls._read_file(yaml_path), source=yaml_path)
        return merged

    @staticmethod
    def _read_file(yaml_path: Path) -> CatalogSchema:
        try:
            return CatalogSchema(**YamlFileHelper.read(yaml_path))
        except ValidationError as exc:
            errors = "; ".join(
                f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}"
                for e in exc.errors()
            )
            raise SchemaValidationError(
                str(yaml_path), f"schema v2 validation failed — {errors}"
            ) from None

    @classmethod
    def _merge(
        cls, base: CatalogSchema, extra: CatalogSchema, source: Path
    ) -> CatalogSchema:
        cls._reject_duplicates(
            "flight plan",
            [p.name for p in extra.flight_plans],
            existing=[p.name for p in base.flight_plans],
            source=source,
        )
        cls._reject_duplicates(
            "aircraft",
            [a.name for a in extra.aircrafts],
            existing=[a.name for a in base.aircrafts],
            source=source,
        )
        cls._reject_duplicates(
            "simulation scenario",
            [s.name for s in extra.simulation_scenarios],
            existing=[s.name for s in base.simulation_scenarios],
            source=source,
        )

        return CatalogSchema(
            flight_plans=[*base.flight_plans, *extra.flight_plans],
            aircrafts=[*base.aircrafts, *extra.aircrafts],
            simulation_scenarios=[
                *base.simulation_scenarios,
                *extra.simulation_scenarios,
            ],
        )

    @staticmethod
    def _reject_duplicates(
        kind: str, names: list[str], existing: list[str], source: Path
    ) -> None:
        for name in names:
            if name in existing:
                raise DuplicateReferenceError(
                    f"Duplicated {kind} name '{name}' in '{source}' "
                    "— catalog names must be unique"
                )
