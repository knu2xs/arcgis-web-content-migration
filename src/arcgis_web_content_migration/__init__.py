__title__ = "arcgis-web-content-migration"
__version__ = "0.0.0"
__author__ = "Joel McCune (https://github.com/knu2xs)"

__copyright__ = "Copyright 2026 by Joel McCune (https://github.com/knu2xs)"

# add specific imports below if you want to organize your code into modules, which is mostly what I do
from . import config as config
from . import utils
from ._main import example_function, ExampleObject

__all__ = ["config", "example_function", "ExampleObject", "utils"]

# configure package-level logging
logger = utils.get_logger("arcgis_web_content_migration", level="DEBUG", add_stream_handler=False)
