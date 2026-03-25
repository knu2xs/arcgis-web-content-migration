"""Tests for arcgis_web_content_migration.models.item_inventory.

Covers the Sharing, Dependency, and GISItem dataclasses and their
``to_dict()`` serialization, including conditional ``is_hosted_service``
field presence rules.
"""
from pathlib import Path
import sys

# Ensure the src tree is importable when running directly
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from arcgis_web_content_migration.models.item_inventory import Dependency, GISItem, Sharing


# ---------------------------------------------------------------------------
# Sharing
# ---------------------------------------------------------------------------


def test_sharing_to_dict_public_with_groups():
    sharing = Sharing(access="public", groups=["g1", "g2"])
    d = sharing.to_dict()
    assert d["access"] == "public"
    assert d["groups"] == ["g1", "g2"]


def test_sharing_to_dict_private_empty_groups():
    sharing = Sharing(access="private")
    d = sharing.to_dict()
    assert d["access"] == "private"
    assert d["groups"] == []


def test_sharing_to_dict_org_level():
    sharing = Sharing(access="org", groups=["g3"])
    d = sharing.to_dict()
    assert d["access"] == "org"
    assert "groups" in d


# ---------------------------------------------------------------------------
# Dependency
# ---------------------------------------------------------------------------


def test_dependency_to_dict_with_item_id():
    dep = Dependency(rel_type="Map2Service", item_id="abc123def456abc123def456abc12345", title="My Layer")
    d = dep.to_dict()
    assert d["rel_type"] == "Map2Service"
    assert d["item_id"] == "abc123def456abc123def456abc12345"
    assert d["title"] == "My Layer"
    assert d["url"] is None


def test_dependency_to_dict_external_has_null_item_id_and_url():
    dep = Dependency(rel_type="AppEmbedURL", item_id=None, url="https://external.example.com/FeatureServer/0")
    d = dep.to_dict()
    assert d["item_id"] is None
    assert d["url"] == "https://external.example.com/FeatureServer/0"
    assert d["rel_type"] == "AppEmbedURL"


def test_dependency_defaults_to_none():
    dep = Dependency(rel_type="Map2Service")
    d = dep.to_dict()
    assert d["item_id"] is None
    assert d["title"] is None
    assert d["url"] is None


# ---------------------------------------------------------------------------
# GISItem
# ---------------------------------------------------------------------------


def test_gis_item_to_dict_required_fields_present():
    item = GISItem(
        item_id="abc" * 10 + "ab",
        name="Test Map",
        type="Web Map",
        url=None,
        owner="jsmith",
        tags=["tag1", "tag2"],
        categories=["/categories/maps"],
        sharing=Sharing(access="public"),
        dependencies=[],
    )
    d = item.to_dict()
    for key in ("item_id", "name", "type", "url", "owner", "tags", "categories", "sharing", "dependencies"):
        assert key in d, f"Required key '{key}' missing from item dict"


def test_gis_item_non_service_does_not_include_is_hosted():
    item = GISItem(
        item_id="a" * 32,
        name="My Dashboard",
        type="Dashboard",
        url=None,
        owner="admin",
    )
    d = item.to_dict()
    assert "is_hosted_service" not in d


def test_gis_item_feature_service_includes_is_hosted_true():
    item = GISItem(
        item_id="a" * 32,
        name="Hosted Layer",
        type="Feature Service",
        url="https://services.arcgis.com/abc/arcgis/rest/services/Layer/FeatureServer",
        owner="admin",
        is_hosted_service=True,
    )
    d = item.to_dict()
    assert "is_hosted_service" in d
    assert d["is_hosted_service"] is True


def test_gis_item_table_service_includes_is_hosted_false():
    item = GISItem(
        item_id="b" * 32,
        name="External Table",
        type="Table Service",
        url="https://external.server.com/arcgis/rest/services/Tables/FeatureServer",
        owner="user1",
        is_hosted_service=False,
    )
    d = item.to_dict()
    assert d["is_hosted_service"] is False


def test_gis_item_hosted_null_when_undetermined():
    item = GISItem(
        item_id="c" * 32,
        name="Unknown Service",
        type="Feature Service",
        url=None,
        owner="user2",
        is_hosted_service=None,
    )
    d = item.to_dict()
    assert "is_hosted_service" in d
    assert d["is_hosted_service"] is None


def test_gis_item_empty_tags_and_categories_are_lists_not_null():
    item = GISItem(
        item_id="d" * 32,
        name="Bare Item",
        type="CSV",
        url=None,
        owner="user3",
    )
    d = item.to_dict()
    assert isinstance(d["tags"], list) and len(d["tags"]) == 0
    assert isinstance(d["categories"], list) and len(d["categories"]) == 0


def test_gis_item_dependencies_serialized_correctly():
    dep = Dependency(rel_type="Map2Service", item_id="e" * 32, title="Layer")
    item = GISItem(
        item_id="f" * 32,
        name="Web Map",
        type="Web Map",
        url=None,
        owner="user4",
        dependencies=[dep],
    )
    d = item.to_dict()
    assert len(d["dependencies"]) == 1
    assert d["dependencies"][0]["rel_type"] == "Map2Service"
