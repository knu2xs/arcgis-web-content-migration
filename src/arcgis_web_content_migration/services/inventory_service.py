"""GIS item inventory service.

Enumerates all items accessible in the source ArcGIS Web GIS, extracts standard
metadata fields, resolves dependency relationships (via ``related_items()`` and
application JSON parsing), classifies Feature/Table Services as hosted or
referenced, and writes the complete inventory to a YAML file.

The top-level entry point is :func:`run_inventory`.

!!! note
    Admin-level access is recommended for a complete org inventory. With standard
    user access the inventory will be limited to items visible to that account.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional
from urllib.parse import urlparse

# TYPE_CHECKING guard avoids importing arcgis at module load time, which crashes
# outside an ArcGIS Pro environment due to geometry-engine initialisation.
if TYPE_CHECKING:
    from arcgis.gis import GIS  # pragma: no cover

from arcgis_web_content_migration.models.item_inventory import Dependency, GISItem, Sharing
from arcgis_web_content_migration.utils import get_logger

logger = get_logger(__name__, level="DEBUG", add_stream_handler=False)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

#: ArcGIS item types considered "applications" whose JSON payload may embed
#: references to other items not captured by ``related_items()``.
_APP_TYPES: frozenset[str] = frozenset(
    {
        "Web Mapping Application",
        "Dashboard",
        "StoryMap",
        "Web AppBuilder",
        "Experience Builder",
        "Instant App",
        "Hub Site Application",
        "Hub Page",
        "Web Experience",
        "Insights Workbook",
        "Operations Dashboard",
        "Form",
    }
)

#: Relationship types queried via ``Item.related_items()`` to resolve forward
#: dependencies. Direction is always ``"forward"`` (items *this* item depends on).
_DEPENDENCY_REL_TYPES: list[str] = [
    "Map2Service",
    "Map2FeatureCollection",
    "Map2AppConfig",
    "WMA2Code",
    "MobileApp2Code",
    "Service2Data",
    "Service2Service",
    "WebTool2Model",
    "Survey2Service",
    "Survey2Data",
    "Dashboard2Tool",
    "Style2Style",
    "Service2Style",
    "Form2Data",
    "Survey2Form",
]

# Matches ArcGIS item IDs: exactly 32 lowercase hexadecimal characters.
_ITEM_ID_PATTERN: re.Pattern[str] = re.compile(
    r'"(?:itemId?|map[Ii]d)"\s*:\s*"([0-9a-f]{32})"',
    re.IGNORECASE,
)

# Matches ArcGIS service endpoint URLs embedded in JSON strings.
_SERVICE_URL_PATTERN: re.Pattern[str] = re.compile(
    r'"(https?://[^"]+/(?:FeatureServer|MapServer|ImageServer|VectorTileServer|FeatureService)[^"]*)"',
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _enumerate_items(gis: "GIS") -> list:
    """Enumerate all items accessible to the connected account.

    Iterates every non-system user's root folder and sub-folders to collect
    all accessible items. Deduplicates by item ID so items shared across
    users are counted once. Pagination is handled transparently via
    ``max_items=9999`` per folder, which covers all practical folder sizes.

    Args:
        gis: An authenticated GIS connection.

    Returns:
        list: Unique ArcGIS ``Item`` objects accessible to the account.
    """
    items: dict[str, object] = {}

    try:
        users = gis.users.search("!esri_ & !esri_livingatlas", max_users=99999)
    except Exception as e:
        logger.warning(
            f"Could not retrieve user list — falling back to content search: {e}"
        )
        users = []

    if users:
        logger.info(f"Enumerating items across {len(users)} users")
        for user in users:
            try:
                # Root folder
                for item in user.items(max_items=9999):
                    items[item.itemid] = item

                # Sub-folders
                for folder in user.folders:
                    folder_title = folder.get("title", "")
                    try:
                        for item in user.items(folder=folder_title, max_items=9999):
                            items[item.itemid] = item
                    except Exception as e:
                        logger.warning(
                            f"Could not enumerate folder '{folder_title}' "
                            f"for '{user.username}': {e}"
                        )
            except Exception as e:
                logger.warning(
                    f"Could not enumerate items for user '{user.username}': {e}"
                )
    else:
        # Fallback: content search with explicit pagination
        logger.info("Falling back to paginated content search")
        num = 100
        start = 1
        while True:
            try:
                result = gis.content.advanced_search(
                    query="", num=num, start=start
                )
                batch = result.get("results", [])
                for item in batch:
                    items[item.itemid] = item
                total = result.get("total", 0)
                if not batch or start + len(batch) >= total:
                    break
                start += len(batch)
            except Exception as e:
                logger.error(f"Content search failed at start={start}: {e}")
                break

    logger.info(f"Enumerated {len(items)} unique items")
    return list(items.values())


def _extract_sharing(item: object) -> Sharing:
    """Extract sharing properties from an ArcGIS item.

    Args:
        item: An ArcGIS ``Item`` object.

    Returns:
        Sharing: The item's sharing record.
    """
    access = getattr(item, "access", "private") or "private"

    group_ids: list[str] = []
    try:
        shared_with = item.shared_with  # type: ignore[attr-defined]
        groups = shared_with.get("groups", []) if shared_with else []
        group_ids = [g.id if hasattr(g, "id") else str(g) for g in groups]
    except Exception as e:
        logger.debug(f"Could not read shared_with for '{getattr(item, 'title', '?')}': {e}")

    return Sharing(access=access, groups=group_ids)


def _extract_dependencies(item: object) -> list[Dependency]:
    """Extract dependencies via ``related_items()`` for all major relationship types.

    Iterates over :data:`_DEPENDENCY_REL_TYPES` and collects forward dependencies.
    Results are deduplicated by item ID so the same dependency appearing under
    multiple relationship types is recorded once (first relationship type wins).

    Args:
        item: An ArcGIS ``Item`` object.

    Returns:
        list[Dependency]: Dependency records derived from ``related_items()``.
    """
    deps: dict[str, Dependency] = {}

    for rel_type in _DEPENDENCY_REL_TYPES:
        try:
            related = item.related_items(  # type: ignore[attr-defined]
                rel_type=rel_type, direction="forward"
            )
            for rel_item in related:
                dep_id = rel_item.itemid
                if dep_id not in deps:
                    deps[dep_id] = Dependency(
                        rel_type=rel_type,
                        item_id=dep_id,
                        title=getattr(rel_item, "title", None),
                        url=getattr(rel_item, "url", None),
                    )
        except Exception as e:
            logger.debug(
                f"rel_type '{rel_type}' unavailable for "
                f"'{getattr(item, 'title', '?')}': {e}"
            )

    return list(deps.values())


def _extract_app_json_dependencies(item: object) -> list[Dependency]:
    """Parse an application item's JSON payload to discover embedded dependencies.

    Searches for 32-character hex item IDs labelled ``itemId``, ``id``, or
    ``mapId``, and for ArcGIS service endpoint URLs, all of which may only be
    present in the JSON and not as formal ``related_items()`` relationships.

    Empty list is returned when the item has no data, or when the JSON payload
    cannot be parsed. In the latter case a warning is logged.

    Args:
        item: An ArcGIS ``Item`` object of an application type.

    Returns:
        list[Dependency]: Dependencies extracted from the JSON payload.
            May be empty.
    """
    deps: dict[str, Dependency] = {}
    own_id = getattr(item, "itemid", "")

    try:
        data = item.get_data()  # type: ignore[attr-defined]
        if not data:
            return []

        content_str = json.dumps(data) if not isinstance(data, str) else data

        # --- Pattern 1: explicit item ID references ---
        for match in _ITEM_ID_PATTERN.finditer(content_str):
            found_id = match.group(1).lower()
            if found_id and found_id != own_id and found_id not in deps:
                deps[found_id] = Dependency(rel_type="AppEmbed", item_id=found_id)

        # --- Pattern 2: service URL references ---
        for match in _SERVICE_URL_PATTERN.finditer(content_str):
            url = match.group(1).rstrip("/")
            # Only add if we haven't already resolved this via an item ID
            if url not in deps:
                deps[url] = Dependency(rel_type="AppEmbedURL", item_id=None, url=url)

    except Exception as e:
        logger.warning(
            f"Could not parse JSON dependencies for "
            f"'{getattr(item, 'title', '?')}' "
            f"({getattr(item, 'itemid', '?')}): {e}"
        )
        return []

    return list(deps.values())


def _classify_hosted_service(item: object, gis_url: str) -> Optional[bool]:
    """Determine whether a Feature/Table Service is hosted within the org.

    Compares the item's service URL hostname against the GIS org URL hostname.
    A matching hostname indicates the service data resides within the org
    (hosted). A different hostname indicates an externally referenced service.

    Args:
        item: An ArcGIS ``Item`` of type ``Feature Service`` or ``Table Service``.
        gis_url: Base URL of the connected GIS org (e.g. ``https://org.arcgis.com``).

    Returns:
        Optional[bool]: ``True`` if hosted, ``False`` if external, ``None`` if
        the classification could not be determined (e.g. no URL, parse error).
    """
    try:
        item_url: str | None = getattr(item, "url", None)
        if not item_url:
            logger.debug(
                f"No URL for service item "
                f"'{getattr(item, 'title', '?')}' — is_hosted_service set to None"
            )
            return None

        gis_host = urlparse(gis_url).netloc.lower()
        item_host = urlparse(item_url).netloc.lower()

        return item_host == gis_host

    except Exception as e:
        logger.warning(
            f"Could not classify hosted status for "
            f"'{getattr(item, 'title', '?')}' "
            f"({getattr(item, 'itemid', '?')}): {e}"
        )
        return None


def _extract_gis_item(item: object, gis_url: str) -> GISItem:
    """Build a :class:`GISItem` record from a raw ArcGIS ``Item`` object.

    Extracts all mandatory metadata fields, resolves forward dependencies
    (``related_items()`` + application JSON parsing), and classifies the
    hosted/referenced status for Feature/Table Services.

    Args:
        item: An ArcGIS ``Item`` object.
        gis_url: Base URL of the connected GIS org.

    Returns:
        GISItem: Fully populated item record.
    """
    item_type: str = getattr(item, "type", "") or ""

    # --- Core fields ---
    gis_item = GISItem(
        item_id=item.itemid,  # type: ignore[attr-defined]
        name=getattr(item, "title", "") or "",
        type=item_type,
        url=getattr(item, "url", None) or None,
        owner=getattr(item, "owner", "") or "",
        tags=list(getattr(item, "tags", None) or []),
        categories=list(getattr(item, "categories", None) or []),
        sharing=_extract_sharing(item),
        dependencies=[],
    )

    # --- Dependencies ---
    deps = _extract_dependencies(item)

    if item_type in _APP_TYPES:
        app_deps = _extract_app_json_dependencies(item)
        existing_ids = {d.item_id for d in deps if d.item_id}
        for dep in app_deps:
            # Skip if we already have this item ID from related_items()
            if dep.item_id and dep.item_id in existing_ids:
                continue
            deps.append(dep)

    gis_item.dependencies = deps

    # --- Service classification ---
    if item_type in ("Feature Service", "Table Service"):
        gis_item.is_hosted_service = _classify_hosted_service(item, gis_url)

    return gis_item


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def build_inventory(gis: "GIS") -> List[GISItem]:
    """Build the full item inventory for a source GIS.

    Enumerates all accessible items, extracts metadata, resolves dependency
    relationships, and classifies service items. Failures for individual
    items are logged at ERROR level and do not halt the full run.

    Args:
        gis: An authenticated GIS connection created by
            :func:`~arcgis_web_content_migration.services.gis_connection.create_gis`.

    Returns:
        List[GISItem]: Complete item inventory. Empty list when the org has no
        accessible items.
    """
    gis_url = gis.url
    raw_items = _enumerate_items(gis)

    if not raw_items:
        logger.info("No items found — org inventory is empty.")
        return []

    logger.info(f"Building inventory for {len(raw_items)} items")
    inventory: List[GISItem] = []

    for idx, raw_item in enumerate(raw_items, start=1):
        try:
            gis_item = _extract_gis_item(raw_item, gis_url)
            inventory.append(gis_item)
            if idx % 50 == 0 or idx == len(raw_items):
                logger.info(f"Processed {idx}/{len(raw_items)} items")
        except Exception as e:
            logger.error(
                f"Failed to process item "
                f"'{getattr(raw_item, 'title', '?')}' "
                f"({getattr(raw_item, 'itemid', '?')}): {e}"
            )

    return inventory


def run_inventory(
    environment: Optional[str] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """Run the complete item inventory pipeline and write results to YAML.

    This is the top-level entry point.  It connects to the source GIS, builds
    the inventory, and writes the YAML file.  The output path is derived from
    ``config.output.item_inventory_path`` unless overridden by the caller.

    ```python
    from arcgis_web_content_migration.services.inventory_service import run_inventory

    path = run_inventory(environment="source")
    print(f"Inventory written to {path}")
    ```

    Args:
        environment: Environment key (``"source"`` or ``"target"``). ``None``
            uses the active environment from ``PROJECT_ENV``.
        output_path: Explicit output path. When ``None`` the path is read from
            ``config.output.item_inventory_path`` and resolved relative to the
            project root.

    Returns:
        Path: Absolute path to the written YAML file.

    Raises:
        RuntimeError: If the GIS connection fails.
        OSError: If the YAML file cannot be written.
    """
    from arcgis_web_content_migration.config import PROJECT_ROOT, config, load_config
    from arcgis_web_content_migration.services.gis_connection import create_gis
    from arcgis_web_content_migration.utils.yaml_utils import write_inventory_yaml

    cfg = load_config(environment=environment) if environment else config

    if output_path is None:
        try:
            raw_path: str = cfg.output.item_inventory_path  # type: ignore[attr-defined]
        except (AttributeError, KeyError):
            raw_path = "data/processed/item_inventory.yml"
            logger.warning(
                "config.output.item_inventory_path not set — "
                f"defaulting to '{raw_path}'"
            )
        resolved = Path(raw_path)
        if not resolved.is_absolute():
            resolved = PROJECT_ROOT / resolved
        output_path = resolved

    output_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info(
        f"Starting inventory run "
        f"(environment={environment or 'default'}, output={output_path})"
    )

    gis = create_gis(environment=environment)
    inventory = build_inventory(gis)

    write_inventory_yaml(inventory, output_path)
    logger.info(f"Inventory complete — {len(inventory)} items written to {output_path}")

    return output_path
