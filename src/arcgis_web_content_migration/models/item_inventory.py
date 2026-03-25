"""Data models for the GIS item inventory feature.

Defines the core entities: :class:`Sharing`, :class:`Dependency`, and :class:`GISItem`.
These are plain dataclasses used throughout the inventory pipeline and serialized to YAML.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from arcgis_web_content_migration.utils import get_logger

logger = get_logger(__name__, level="DEBUG", add_stream_handler=False)


@dataclass
class Sharing:
    """Sharing properties of a GIS item.

    Args:
        access: Access level — one of ``private``, ``org``, or ``public``.
        groups: List of group IDs the item is shared with.
    """

    access: str
    groups: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Serialize to a plain dict suitable for YAML output.

        Returns:
            dict: Keys ``access`` and ``groups``.
        """
        return {"access": self.access, "groups": self.groups}


@dataclass
class Dependency:
    """A directional reference from one GIS item to another.

    Args:
        rel_type: Relationship category (e.g. ``Map2Service``, ``AppEmbed``).
        item_id: Item ID of the referenced item. ``None`` for external references.
        title: Display name of the referenced item, if resolvable.
        url: URL of the referenced resource (populated for external references).
    """

    rel_type: str
    item_id: Optional[str] = None
    title: Optional[str] = None
    url: Optional[str] = None

    def to_dict(self) -> dict:
        """Serialize to a plain dict suitable for YAML output.

        Returns:
            dict: Keys ``item_id``, ``title``, ``rel_type``, and ``url``.
        """
        return {
            "item_id": self.item_id,
            "title": self.title,
            "rel_type": self.rel_type,
            "url": self.url,
        }


@dataclass
class GISItem:
    """Represents a single ArcGIS item in the source org.

    Args:
        item_id: Unique ArcGIS item identifier (32-character hex string).
        name: Display title of the item.
        type: ArcGIS item type string (e.g. ``Web Map``, ``Feature Service``).
        url: Service or resource URL. ``None`` for non-service items.
        owner: Username of the item owner.
        tags: List of tag strings applied to the item.
        categories: List of category path strings assigned to the item.
        sharing: Sharing access and group membership.
        dependencies: Items or resources this item references.
        is_hosted_service: ``True`` if the service is hosted within the org,
            ``False`` if it references an external service, ``None`` if
            undetermined. Present only for ``Feature Service`` and
            ``Table Service`` item types.
    """

    item_id: str
    name: str
    type: str
    url: Optional[str]
    owner: str
    tags: List[str] = field(default_factory=list)
    categories: List[str] = field(default_factory=list)
    sharing: Optional[Sharing] = None
    dependencies: List[Dependency] = field(default_factory=list)
    is_hosted_service: Optional[bool] = None

    def to_dict(self) -> dict:
        """Serialize to a plain dict suitable for YAML output.

        The ``is_hosted_service`` key is included only for ``Feature Service``
        and ``Table Service`` item types (value may be ``None`` if classification
        failed).

        Returns:
            dict: Full item record with all required and conditional fields.
        """
        result: dict = {
            "item_id": self.item_id,
            "name": self.name,
            "type": self.type,
            "url": self.url,
            "owner": self.owner,
            "tags": self.tags,
            "categories": self.categories,
            "sharing": self.sharing.to_dict() if self.sharing else None,
            "dependencies": [d.to_dict() for d in self.dependencies],
        }
        if self.type in ("Feature Service", "Table Service"):
            result["is_hosted_service"] = self.is_hosted_service
        return result
