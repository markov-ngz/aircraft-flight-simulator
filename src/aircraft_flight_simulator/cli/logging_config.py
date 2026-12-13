import logging
import sys


def configure_logging(
    log_level: int,
    log_format: str,
    log_file: str = None,
) -> None:
    """Configure global logging."""

    handlers = [logging.StreamHandler(sys.stdout)]

    if log_file is not None:
        handlers.append(logging.FileHandler(log_file, mode="w"))

    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=handlers,
        force=True,
    )
