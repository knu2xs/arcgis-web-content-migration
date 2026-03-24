"""Useful utility functions for arcgis_web_content_migration."""

from ._logging import get_logger

# set up module-level logger
logger = get_logger("arcgis_web_content_migration.utils", level="DEBUG", add_stream_handler=False)
