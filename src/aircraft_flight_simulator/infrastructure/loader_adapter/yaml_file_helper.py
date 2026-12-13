from pathlib import Path

import yaml

_YAML_EXTENSIONS = (".yaml", ".yml")


class YamlFileHelper:
    """Resolve a path to YAML files and parse them into plain dicts."""

    @staticmethod
    def resolve_files(path: Path) -> list[Path]:
        """Return all YAML files for the configured path, sorted."""
        if not path.exists():
            raise FileNotFoundError(f"No such file or directory: '{path}'")

        if path.is_file():
            return [path]

        files: list[Path] = []

        for ext in _YAML_EXTENSIONS:
            files.extend(path.glob(f"*{ext}"))

        return sorted(f for f in files if f.is_file())

    @staticmethod
    def read(file: Path) -> dict:
        """Parse *file* into a dict.

        Empty files return an empty dict.

        Raises:
            OSError: If the file cannot be opened.
            yaml.YAMLError: If the file contains invalid YAML.
        """
        with open(file, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)

        return data if isinstance(data, dict) else {}
