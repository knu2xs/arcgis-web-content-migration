"""Service modules for the arcgis_web_content_migration package."""
# Lazy-import pattern: do not import at package level to avoid triggering the
# arcgis geometry-engine initialisation outside an ArcGIS Pro environment.
# Import directly from the sub-modules instead:
#   from arcgis_web_content_migration.services.gis_connection import create_gis
#   from arcgis_web_content_migration.services.inventory_service import run_inventory

__all__ = ["create_gis", "build_inventory", "run_inventory"]
