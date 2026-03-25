"""Tests for arcgis_web_content_migration.services.gis_connection.

All external ArcGIS API calls are mocked so no live GIS connection is required.
The arcgis.gis module itself is mocked via sys.modules to prevent the
geometry-engine initialisation crash that occurs outside ArcGIS Pro.
"""
from pathlib import Path
from unittest.mock import MagicMock, patch
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from arcgis_web_content_migration.services.gis_connection import create_gis


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_config(
    profile: str | None = "test_profile",
    url: str = "https://www.arcgis.com",
    username: str | None = None,
    password: str | None = None,
) -> MagicMock:
    cfg = MagicMock()
    cfg.web_gis.profile = profile
    cfg.web_gis.url = url
    cfg.web_gis.username = username
    cfg.web_gis.password = password
    return cfg


def _make_arcgis_gis_mock(return_url: str = "https://www.arcgis.com") -> tuple[MagicMock, MagicMock]:
    """Return (mock_module, mock_GIS_class) for patching sys.modules['arcgis.gis']."""
    mock_gis_instance = MagicMock()
    mock_gis_instance.url = return_url
    mock_gis_cls = MagicMock(return_value=mock_gis_instance)
    mock_module = MagicMock()
    mock_module.GIS = mock_gis_cls
    return mock_module, mock_gis_cls


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_create_gis_uses_profile_when_configured():
    """When a profile is set, GIS() is called with profile= only."""
    mock_module, mock_gis_cls = _make_arcgis_gis_mock()

    with patch.dict("sys.modules", {"arcgis": MagicMock(), "arcgis.gis": mock_module}), \
         patch("arcgis_web_content_migration.services.gis_connection.load_config",
               return_value=_make_config(profile="my_profile")):
        result = create_gis(environment="source")

    mock_gis_cls.assert_called_once_with(profile="my_profile")
    assert result.url == "https://www.arcgis.com"


def test_create_gis_uses_url_and_credentials_when_no_profile():
    """When no profile is set, GIS() is called with url/username/password."""
    mock_module, mock_gis_cls = _make_arcgis_gis_mock(return_url="https://org.maps.arcgis.com")

    with patch.dict("sys.modules", {"arcgis": MagicMock(), "arcgis.gis": mock_module}), \
         patch("arcgis_web_content_migration.services.gis_connection.load_config",
               return_value=_make_config(
                   profile=None,
                   url="https://org.maps.arcgis.com",
                   username="admin",
                   password="secret",
               )):
        result = create_gis(environment="source")

    mock_gis_cls.assert_called_once_with(
        url="https://org.maps.arcgis.com",
        username="admin",
        password="secret",
    )
    assert result.url == "https://org.maps.arcgis.com"


def test_create_gis_raises_runtime_error_on_failure():
    """When the GIS constructor raises, create_gis raises RuntimeError."""
    mock_module = MagicMock()
    mock_module.GIS = MagicMock(side_effect=Exception("auth failed"))

    with patch.dict("sys.modules", {"arcgis": MagicMock(), "arcgis.gis": mock_module}), \
         patch("arcgis_web_content_migration.services.gis_connection.load_config",
               return_value=_make_config(profile="bad_profile")):
        with pytest.raises(RuntimeError, match="Failed to connect"):
            create_gis(environment="source")


def test_create_gis_no_environment_uses_default_config():
    """When environment=None, create_gis uses the config without raising."""
    mock_module, mock_gis_cls = _make_arcgis_gis_mock()

    with patch.dict("sys.modules", {"arcgis": MagicMock(), "arcgis.gis": mock_module}), \
         patch("arcgis_web_content_migration.services.gis_connection.load_config",
               return_value=_make_config(profile="default_profile")):
        result = create_gis(environment=None)

    assert result is not None

