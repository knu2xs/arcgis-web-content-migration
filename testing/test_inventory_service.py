"""Tests for arcgis_web_content_migration.services.inventory_service.

Covers all four user stories:
  - US1 (T016): Full inventory outputs valid YAML with all required fields.
  - US2 (T020): Dependencies extracted correctly; external deps handled.
  - US3 (T023): Feature/Table Services classified as hosted or referenced.
  - US4 (T026): Application JSON parsed for embedded dependencies.

All ArcGIS API calls are mocked — no live GIS connection required.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch, call
import sys

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from arcgis_web_content_migration.services.inventory_service import (
    _classify_hosted_service,
    _enumerate_items,
    _extract_app_json_dependencies,
    _extract_dependencies,
    _extract_gis_item,
    _extract_sharing,
    build_inventory,
)


# ---------------------------------------------------------------------------
# Test fixture builders
# ---------------------------------------------------------------------------


def _make_item(
    itemid: str = "a" * 32,
    title: str = "Test Item",
    item_type: str = "Web Map",
    url: str | None = None,
    owner: str = "user1",
    tags: list[str] | None = None,
    categories: list[str] | None = None,
    access: str = "public",
    shared_groups: list[str] | None = None,
    related: dict[str, list] | None = None,
    data: Any = None,
) -> MagicMock:
    """Build a mock ArcGIS Item with the given properties."""
    item = MagicMock()
    item.itemid = itemid
    item.title = title
    item.type = item_type
    item.url = url
    item.owner = owner
    item.tags = tags or []
    item.categories = categories or []
    item.access = access

    # shared_with returns a dict mimicking the ArcGIS SDK
    groups = [MagicMock(id=g) for g in (shared_groups or [])]
    item.shared_with = {"groups": groups}

    # related_items returns an empty list by default unless overridden
    rel_map: dict[str, list] = related or {}
    item.related_items = MagicMock(
        side_effect=lambda rel_type, direction: rel_map.get(rel_type, [])
    )

    # get_data returns data payload for application items
    item.get_data = MagicMock(return_value=data)

    return item


def _make_gis(url: str = "https://myorg.maps.arcgis.com") -> MagicMock:
    gis = MagicMock()
    gis.url = url
    return gis


# ===========================================================================
# US1 — T016: Full inventory outputs valid YAML with all required fields
# ===========================================================================


def test_extract_gis_item_returns_all_required_fields():
    """_extract_gis_item populates all eight mandatory GISItem fields."""
    item = _make_item(
        itemid="b" * 32,
        title="My Web Map",
        item_type="Web Map",
        owner="alice",
        tags=["migration", "test"],
        categories=["/categories/maps"],
        access="org",
        shared_groups=["grp1"],
    )
    gis_item = _extract_gis_item(item, "https://myorg.maps.arcgis.com")
    d = gis_item.to_dict()

    for key in ("item_id", "name", "type", "url", "owner", "tags", "categories", "sharing", "dependencies"):
        assert key in d, f"Required field '{key}' missing"

    assert d["item_id"] == "b" * 32
    assert d["name"] == "My Web Map"
    assert d["type"] == "Web Map"
    assert d["owner"] == "alice"
    assert d["tags"] == ["migration", "test"]
    assert d["categories"] == ["/categories/maps"]
    assert d["sharing"]["access"] == "org"
    assert isinstance(d["dependencies"], list)


def test_extract_sharing_populates_groups():
    item = _make_item(shared_groups=["group_a", "group_b"])
    sharing = _extract_sharing(item)
    assert sharing.access == "public"
    assert "group_a" in sharing.groups
    assert "group_b" in sharing.groups


def test_items_with_no_url_included_with_null_url():
    """Items with no URL are included in the inventory with url=None."""
    item = _make_item(url=None, item_type="CSV")
    gis_item = _extract_gis_item(item, "https://org.arcgis.com")
    assert gis_item.url is None
    assert gis_item.item_id == "a" * 32


def test_build_inventory_returns_empty_list_for_empty_org():
    """When no items are found, build_inventory returns [] without error."""
    gis = _make_gis()
    gis.users.search.return_value = []
    gis.content.advanced_search.return_value = {"results": [], "total": 0}

    result = build_inventory(gis)

    assert result == []


def test_build_inventory_includes_all_items():
    """build_inventory returns one GISItem per unique item enumerated."""
    item1 = _make_item(itemid="1" * 32, title="Item One")
    item2 = _make_item(itemid="2" * 32, title="Item Two", item_type="Feature Service",
                       url="https://myorg.maps.arcgis.com/arcgis/rest/services/Svc/FeatureServer")

    user = MagicMock()
    user.username = "alice"
    user.items.return_value = [item1, item2]
    user.folders = []

    gis = _make_gis()
    gis.users.search.return_value = [user]

    inventory = build_inventory(gis)

    item_ids = {i.item_id for i in inventory}
    assert "1" * 32 in item_ids
    assert "2" * 32 in item_ids


def test_inventory_written_to_valid_yaml(tmp_path):
    """run_inventory writes a parseable YAML file with the top-level 'items' key."""
    item = _make_item(itemid="c" * 32, title="YAML Test Item", item_type="Web Map")

    user = MagicMock()
    user.username = "bob"
    user.items.return_value = [item]
    user.folders = []

    mock_gis = _make_gis()
    mock_gis.users.search.return_value = [user]

    output_file = tmp_path / "test_inventory.yml"

    # Patch create_gis on its home module so the lazy import inside run_inventory picks it up.
    with patch(
        "arcgis_web_content_migration.services.gis_connection.create_gis",
        return_value=mock_gis,
    ):
        from arcgis_web_content_migration.services.inventory_service import run_inventory

        result = run_inventory(environment=None, output_path=output_file)

    assert result == output_file
    assert output_file.exists()

    with output_file.open() as fh:
        data = yaml.safe_load(fh)

    assert "items" in data
    assert "c" * 32 in data["items"]
    item_record = data["items"]["c" * 32]
    for key in ("item_id", "name", "type", "url", "owner", "tags", "categories", "sharing", "dependencies"):
        assert key in item_record, f"Required YAML key '{key}' missing"


def test_empty_tags_and_categories_serialized_as_empty_lists(tmp_path):
    """Items with no tags or categories produce empty lists in the YAML (not null)."""
    item = _make_item(itemid="d" * 32, tags=[], categories=[])

    user = MagicMock()
    user.username = "carol"
    user.items.return_value = [item]
    user.folders = []

    mock_gis = _make_gis()
    mock_gis.users.search.return_value = [user]
    output_file = tmp_path / "empty_fields.yml"

    with patch("arcgis_web_content_migration.services.gis_connection.create_gis", return_value=mock_gis):
        from arcgis_web_content_migration.services.inventory_service import run_inventory
        run_inventory(environment=None, output_path=output_file)

    data = yaml.safe_load(output_file.read_text())
    record = data["items"]["d" * 32]
    assert record["tags"] == []
    assert record["categories"] == []


# ===========================================================================
# US2 — T020: Dependencies extracted; external deps handled
# ===========================================================================


def test_extract_dependencies_returns_related_items():
    """_extract_dependencies returns Map2Service dependencies for web maps."""
    dep_item = _make_item(itemid="e" * 32, title="Feature Layer", url="https://svc/FeatureServer/0")
    item = _make_item(related={"Map2Service": [dep_item]})

    deps = _extract_dependencies(item)

    assert len(deps) == 1
    assert deps[0].item_id == "e" * 32
    assert deps[0].rel_type == "Map2Service"
    assert deps[0].title == "Feature Layer"


def test_extract_dependencies_empty_list_when_no_relations():
    """Items with no related items have an empty dependencies list."""
    item = _make_item()  # All rel_type calls return []
    deps = _extract_dependencies(item)
    assert deps == []


def test_dependencies_deduplication():
    """The same item ID appearing under two rel types is only recorded once."""
    dep_item = _make_item(itemid="f" * 32, title="Shared Layer")
    # Same item returned for two different relationship types
    item = _make_item(related={"Map2Service": [dep_item], "Service2Data": [dep_item]})

    deps = _extract_dependencies(item)

    dep_ids = [d.item_id for d in deps]
    assert dep_ids.count("f" * 32) == 1


def test_external_dependency_has_null_item_id_with_url():
    """External references from application JSON have item_id=None and a URL."""
    from arcgis_web_content_migration.models.item_inventory import Dependency

    dep = Dependency(rel_type="AppEmbedURL", item_id=None, url="https://external.example.com/FeatureServer/0")
    d = dep.to_dict()
    assert d["item_id"] is None
    assert "external.example.com" in d["url"]


def test_dependencies_list_present_even_when_empty():
    """The dependencies key is always present in the item dict, even if empty."""
    item = _make_item()
    gis_item = _extract_gis_item(item, "https://myorg.arcgis.com")
    d = gis_item.to_dict()
    assert "dependencies" in d
    assert isinstance(d["dependencies"], list)


# ===========================================================================
# US3 — T023: Feature/Table Services classified as hosted or referenced
# ===========================================================================


def test_hosted_service_classification_true_when_same_domain():
    """Service URL on the same domain as the org is classified as hosted."""
    item = _make_item(
        item_type="Feature Service",
        url="https://myorg.maps.arcgis.com/arcgis/rest/services/Svc/FeatureServer",
    )
    result = _classify_hosted_service(item, "https://myorg.maps.arcgis.com")
    assert result is True


def test_referenced_service_classification_false_when_different_domain():
    """Service URL on a different domain is classified as external (not hosted)."""
    item = _make_item(
        item_type="Feature Service",
        url="https://external.example.com/arcgis/rest/services/Svc/FeatureServer",
    )
    result = _classify_hosted_service(item, "https://myorg.maps.arcgis.com")
    assert result is False


def test_hosted_classification_none_when_no_url():
    """is_hosted_service is None when the item has no URL."""
    item = _make_item(item_type="Feature Service", url=None)
    result = _classify_hosted_service(item, "https://myorg.maps.arcgis.com")
    assert result is None


def test_is_hosted_service_key_present_for_feature_service():
    """is_hosted_service is present in the dict for Feature Service items."""
    item = _make_item(
        item_type="Feature Service",
        url="https://myorg.maps.arcgis.com/arcgis/rest/services/Svc/FeatureServer",
    )
    gis_item = _extract_gis_item(item, "https://myorg.maps.arcgis.com")
    d = gis_item.to_dict()
    assert "is_hosted_service" in d


def test_is_hosted_service_key_present_for_table_service():
    """is_hosted_service is present in the dict for Table Service items."""
    item = _make_item(
        item_type="Table Service",
        url="https://myorg.maps.arcgis.com/arcgis/rest/services/Tbl/FeatureServer",
    )
    gis_item = _extract_gis_item(item, "https://myorg.maps.arcgis.com")
    d = gis_item.to_dict()
    assert "is_hosted_service" in d


def test_is_hosted_service_absent_for_non_service_item():
    """is_hosted_service is absent from dict for items that are not services."""
    for item_type in ("Web Map", "Dashboard", "CSV", "Web Mapping Application"):
        item = _make_item(item_type=item_type)
        gis_item = _extract_gis_item(item, "https://myorg.maps.arcgis.com")
        d = gis_item.to_dict()
        assert "is_hosted_service" not in d, (
            f"is_hosted_service should not be present for '{item_type}'"
        )


def test_hosted_classification_null_on_exception(monkeypatch):
    """When URL parsing raises, is_hosted_service is set to None, not re-raised."""
    item = _make_item(item_type="Feature Service")
    # Force urlparse to raise by setting url to an object that breaks parsing
    item.url = object()  # not a string — will cause urlparse to fail
    result = _classify_hosted_service(item, "https://myorg.maps.arcgis.com")
    assert result is None


# ===========================================================================
# US4 — T026: Application JSON parsed for embedded dependencies
# ===========================================================================


def test_app_json_extracts_item_id_from_json():
    """_extract_app_json_dependencies finds itemId in application JSON."""
    target_id = "1234567890abcdef1234567890abcdef"
    data = {"widgets": [{"itemId": target_id, "type": "map"}]}
    item = _make_item(item_type="Dashboard", data=data)

    deps = _extract_app_json_dependencies(item)

    dep_ids = [d.item_id for d in deps]
    assert target_id in dep_ids


def test_app_json_extracts_map_id_from_json():
    """_extract_app_json_dependencies finds mapId in StoryMap JSON."""
    map_id = "abcdef1234567890abcdef1234567890"
    data = {"story": {"sections": [{"mapId": map_id}]}}
    item = _make_item(item_type="StoryMap", data=data)

    deps = _extract_app_json_dependencies(item)

    dep_ids = [d.item_id for d in deps]
    assert map_id in dep_ids


def test_app_json_extracts_service_url_from_json():
    """_extract_app_json_dependencies captures service URLs without item IDs."""
    svc_url = "https://svc.example.com/arcgis/rest/services/Data/FeatureServer/0"
    data = {"layers": [{"url": svc_url}]}
    item = _make_item(item_type="Dashboard", data=data)

    deps = _extract_app_json_dependencies(item)

    dep_urls = [d.url for d in deps if d.url]
    assert any("example.com" in url for url in dep_urls)


def test_app_json_no_dependencies_returns_empty_list():
    """Applications with no embedded references return an empty dependencies list."""
    item = _make_item(item_type="Dashboard", data={"version": "2.0", "widgets": []})
    deps = _extract_app_json_dependencies(item)
    assert deps == []


def test_app_json_malformed_data_returns_empty_and_logs_warning(caplog):
    """Malformed JSON returns empty list and logs a warning instead of crashing."""
    import logging

    item = MagicMock()
    item.itemid = "z" * 32
    item.title = "Bad App"
    item.get_data.side_effect = ValueError("corrupt data")

    with caplog.at_level(logging.WARNING, logger="arcgis_web_content_migration.services.inventory_service"):
        deps = _extract_app_json_dependencies(item)

    assert deps == []
    assert any("warning" in r.levelname.lower() or "could not" in r.message.lower()
               for r in caplog.records), "Expected a warning to be logged"


def test_app_json_does_not_include_own_item_id():
    """The item's own ID is never added as a self-dependency."""
    own_id = "aaaa0000bbbb1111cccc2222dddd3333"
    data = {"itemId": own_id}
    item = _make_item(itemid=own_id, item_type="Dashboard", data=data)

    deps = _extract_app_json_dependencies(item)

    assert not any(d.item_id == own_id for d in deps)


def test_app_json_deps_merged_without_duplicate_item_ids():
    """Item IDs already resolved via related_items() are not duplicated in app deps."""
    shared_id = "bbbb1234aaaa5678bbbb1234aaaa5678"
    dep_item = _make_item(itemid=shared_id, title="Existing Dep")

    # related_items returns the same item; app JSON also embeds the same id
    data = {"itemId": shared_id}
    item = _make_item(
        item_type="Dashboard",
        related={"Map2Service": [dep_item]},
        data=data,
    )

    gis_item = _extract_gis_item(item, "https://myorg.arcgis.com")

    dep_ids = [d.item_id for d in gis_item.dependencies]
    assert dep_ids.count(shared_id) == 1, "Duplicate dependency item IDs found"
