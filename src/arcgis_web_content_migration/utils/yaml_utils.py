"""YAML serialization utilities for the item inventory output.

Provides helpers for converting :class:`~arcgis_web_content_migration.models.item_inventory.GISItem`
records to a structured dict and writing the result to a YAML file.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Union

import yaml

from arcgis_web_content_migration.models.item_inventory import GISItem
from arcgis_web_content_migration.utils import get_logger

logger = get_logger(__name__, level="DEBUG", add_stream_handler=False)


def inventory_to_dict(inventory: List[GISItem]) -> dict:
    """Convert a list of :class:`GISItem` records to a dict keyed by item ID.

    Args:
        inventory: List of GISItem records.

    Returns:
        dict: Mapping of ``item_id`` → full item record dict.
    """
    return {item.item_id: item.to_dict() for item in inventory}


def write_inventory_yaml(
    inventory: List[GISItem],
    output_path: Union[str, Path],
) -> None:
    """Serialize the inventory to a YAML file.

    Creates the output directory if it does not already exist.

    Args:
        inventory: List of GISItem records to serialize.
        output_path: Destination path for the YAML file (absolute or
            project-relative).

    Raises:
        OSError: If the file cannot be written.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    data = {"items": inventory_to_dict(inventory)}

    try:
        with output_path.open("w", encoding="utf-8") as fh:
            yaml.dump(
                data,
                fh,
                default_flow_style=False,
                allow_unicode=True,
                sort_keys=False,
            )
        logger.debug(f"YAML written to {output_path}")
    except OSError as e:
        msg = f"Failed to write inventory YAML to '{output_path}': {e}"
        logger.error(msg)
        raise OSError(msg) from e
