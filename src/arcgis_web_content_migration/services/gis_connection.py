"""Config-driven GIS connection factory.

Creates an authenticated :class:`~arcgis.gis.GIS` instance using the active
environment's connection settings read from ``config.yml`` and ``secrets.yml``.
No URLs, usernames, or passwords are hardcoded.
"""
from __future__ import annotations

from arcgis_web_content_migration.config import load_config
from arcgis_web_content_migration.utils import get_logger

logger = get_logger(__name__, level="DEBUG", add_stream_handler=False)


def create_gis(environment: str | None = None) -> object:
    """Create an authenticated GIS instance from the active environment config.

    Prefers profile-based authentication when a ``web_gis.profile`` value is
    present in the config.  Falls back to URL + username + password when no
    profile is configured.

    Args:
        environment: Environment key (``"source"`` or ``"target"``).
            ``None`` uses the active environment determined by the
            ``PROJECT_ENV`` environment variable (defaulting to ``"source"``).

    Returns:
        GIS: An authenticated GIS connection.

    Raises:
        RuntimeError: If the connection cannot be established.
    """
    # Lazy import prevents the arcgis geometry-engine initialisation crash
    # when the module is loaded outside an ArcGIS Pro environment.
    from arcgis.gis import GIS  # noqa: PLC0415

    cfg = load_config(environment=environment)

    try:
        profile = getattr(cfg.web_gis, "profile", None)
        url = getattr(cfg.web_gis, "url", None)

        if profile:
            logger.info(f"Connecting to GIS using profile '{profile}'")
            gis = GIS(profile=profile)
        else:
            username = getattr(cfg.web_gis, "username", None)
            password = getattr(cfg.web_gis, "password", None)
            logger.info(f"Connecting to GIS at '{url}' as '{username}'")
            gis = GIS(url=url, username=username, password=password)

        logger.info(f"Connected to GIS: {gis.url}")
        return gis

    except Exception as e:
        msg = (
            f"Failed to connect to GIS for environment "
            f"'{environment or 'default'}': {e}"
        )
        logger.error(msg)
        raise RuntimeError(msg) from e
