"""Command-line entry point for the GIS item inventory command.

Delegates all business logic to
:func:`~arcgis_web_content_migration.services.inventory_service.run_inventory`.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from arcgis_web_content_migration.utils import get_logger

logger = get_logger(__name__, level="DEBUG", add_stream_handler=False)


def main(argv: list[str] | None = None) -> int:
    """Run the GIS item inventory and write results to YAML.

    ```python
    # Run from the command line:
    # python -m arcgis_web_content_migration.cli.inventory --environment source
    ```

    Args:
        argv: Command-line arguments. Uses ``sys.argv`` when ``None``.

    Returns:
        int: Exit code — ``0`` for success, ``1`` for failure.
    """
    parser = argparse.ArgumentParser(
        prog="arcgis-inventory",
        description="Generate a YAML inventory of all GIS items and their dependencies.",
    )
    parser.add_argument(
        "--environment",
        "-e",
        default=None,
        help=(
            "Environment key ('source' or 'target'). "
            "Defaults to the value of PROJECT_ENV (source if unset)."
        ),
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Override the output path for the YAML file.",
    )
    args = parser.parse_args(argv)

    output_path = Path(args.output) if args.output else None

    try:
        from arcgis_web_content_migration.services.inventory_service import run_inventory

        result_path = run_inventory(
            environment=args.environment,
            output_path=output_path,
        )
        logger.info(f"Inventory complete: {result_path}")
        return 0

    except Exception as e:
        logger.error(f"Inventory run failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
