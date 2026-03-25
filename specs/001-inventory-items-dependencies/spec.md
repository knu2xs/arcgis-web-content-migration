# Feature Specification: GIS Item Inventory With Dependencies

**Feature Branch**: `001-inventory-items-dependencies`  
**Created**: 2026-03-24  
**Status**: Draft  
**Input**: User description: "create the functionality to read the source web gis and create a full list of items with dependencies as a yaml file. Each item shall include the name, type, item id and url. Additionally, each item should be evaluated (applies to Feature Services and Table Services) to determine if a referenced service resource."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Generate Full Item Inventory YAML (Priority: P1)

A migration planner connects to the source ArcGIS Web GIS using the configured
credentials and runs the inventory tool. The tool enumerates every item
accessible to that account, captures each item's name, type, item ID, and URL,
and writes a single YAML file to the configured output path. The planner can
open the YAML to review the complete list of content before beginning migration
planning.

**Why this priority**: This is the foundational deliverable. Without a complete item list, no migration planning or dependency analysis can occur. All other user stories depend on this inventory being available.

**Independent Test**: Can be fully tested against a live or stubbed ArcGIS Web GIS by running the inventory function and confirming that the output YAML exists, is parseable, and contains at least the fields `name`, `type`, `item_id`, `url`, `owner`, `tags`, `categories`, and `sharing` for every returned item.

**Acceptance Scenarios**:

1. **Given** a valid source GIS connection and at least one item exists in the org, **When** the inventory function is called, **Then** a YAML file is written to the configured output path containing one entry per accessible item.
2. **Given** an item with no public-facing URL (e.g., a non-service item), **When** the inventory runs, **Then** the item is still included in the YAML with a `null` or empty `url` value rather than being omitted.
3. **Given** the configured account has access to items owned by other users, **When** the inventory runs, **Then** those items are included in the output.

---

### User Story 2 - Capture Item Dependency Relationships (Priority: P2)

A migration planner reviews the inventory YAML and needs to understand which items
depend on which other items (e.g., a web map that references several feature layers).
The tool augments each item entry in the YAML with a `dependencies` list that names the
items it relies on, identified by item ID.

**Why this priority**: Dependency information is critical for sequencing a migration correctly — dependent items must be migrated after the items they reference. This story adds significant planning value on top of the basic inventory.

**Independent Test**: Can be tested by running the inventory against an org containing at least one web map that references known feature layers, and confirming that the web map's `dependencies` list in the YAML includes the correct item IDs.

**Acceptance Scenarios**:

1. **Given** a web map that references two feature layers, **When** the inventory runs, **Then** the web map entry in the YAML has a `dependencies` list containing both feature layer item IDs.
2. **Given** a hosted feature layer with no outbound dependencies, **When** the inventory runs, **Then** the feature layer entry has an empty `dependencies` list (not absent).
3. **Given** items that reference content outside the org (external URLs with no matching item ID), **When** the inventory runs, **Then** the external reference is recorded in the `dependencies` list with a null `item_id` and the external URL preserved.

---

### User Story 3 - Classify Feature/Table Services as Hosted or Referenced (Priority: P3)

A migration planner needs to know, for every Feature Service and Table Service in the
inventory, whether it is a *hosted* service (data owned and stored within the org) or a
*referenced* service (an item that points to a service hosted externally). This
classification determines the migration approach: hosted services can be cloned; referenced
services may require manual re-linking. The classification is added as a field on each
qualifying item in the YAML.

**Why this priority**: Correct classification of service type prevents migration failures. Applying the wrong migration strategy to a referenced service wastes time and produces broken items in the target org.

**Independent Test**: Can be tested by running the inventory against an org that contains at least one hosted feature layer and one item referencing an external service URL, and confirming that `is_hosted_service` is `true` for the former and `false` for the latter.

**Acceptance Scenarios**:

1. **Given** a Feature Service item whose data is owned and hosted within the org, **When** the inventory runs, **Then** the item's `is_hosted_service` field is `true`.
2. **Given** a Feature Service item whose URL points to a service on a different domain or org, **When** the inventory runs, **Then** the item's `is_hosted_service` field is `false`.
3. **Given** an item of any type other than Feature Service or Table Service, **When** the inventory runs, **Then** the `is_hosted_service` field is absent from that item's YAML entry.
4. **Given** a Feature Service item whose ownership status cannot be determined (e.g., the service URL is inaccessible), **When** the inventory runs, **Then** `is_hosted_service` is `null` and a warning is logged.

---

### User Story 4 - Application Dependency Extraction (Priority: P2)

A migration planner needs to understand the dependencies of application items (e.g., Web AppBuilder, Experience Builder, Dashboards, StoryMaps) that may not be fully captured by the standard `related_items()` API. The tool parses the JSON properties of each application item to extract additional dependencies (such as embedded web maps, feature layers, or service URLs) and includes these in the `dependencies` list for the item in the YAML output.

**Why this priority**: Many ArcGIS applications store references to dependent items only in their JSON configuration, not as formal related items. Without parsing these properties, critical dependencies may be missed, leading to broken apps after migration.

**Independent Test**: Can be tested by running the inventory against an org containing at least one application item with embedded web maps or layers, and confirming that the application's `dependencies` list in the YAML includes the correct item IDs and/or URLs extracted from the JSON.

**Acceptance Scenarios**:

1. **Given** an Experience Builder app that embeds a web map, **When** the inventory runs, **Then** the app's `dependencies` list includes the web map's item ID, even if not present in `related_items()`.
2. **Given** a Dashboard that references a feature layer only in its JSON, **When** the inventory runs, **Then** the feature layer's item ID or URL is included in the app's `dependencies` list.
3. **Given** an application with no embedded dependencies, **When** the inventory runs, **Then** the `dependencies` list is empty (not absent).
4. **Given** an application with a malformed or unreadable JSON configuration, **When** the inventory runs, **Then** a warning is logged and the item is still included in the YAML with `dependencies: null`.

---

### Edge Cases

- What happens when the source GIS contains thousands of items? The inventory must complete without running out of memory or timing out; pagination must be handled transparently.
- What happens when an item's service URL returns an error or is unreachable during classification? The item is still included with `is_hosted_service: null` and the error is logged rather than halting the full inventory.
- What happens when two items share the same title? Each item is recorded separately, distinguished by `item_id`.
- What happens when the configured account has no items? The tool writes an empty YAML inventory (empty list) and logs an informational message; it does not raise an error.
- What happens when the output directory does not exist? The tool creates it before writing.
- What happens when an item has no tags or no categories assigned? The corresponding field is recorded as an empty list, not `null` or absent.
- What happens when dependency resolution encounters a circular reference (item A depends on B which depends on A)? The tool records the dependency as-is without infinite looping; cycles are allowed in the output graph.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST connect to the source ArcGIS Web GIS using credentials and connection settings from the active environment configuration.
- **FR-002**: The system MUST enumerate all items accessible to the configured account, including items owned by other users when admin-level access is available.
- **FR-003**: For each item, the system MUST capture and record: item name (`name`), item type (`type`), item ID (`item_id`), item URL (`url`), item owner (`owner`), tags (`tags`), categories (`categories`), and sharing properties (`sharing`).
- **FR-004**: For each item, the system MUST populate a `dependencies` list identifying other items that the item references, each dependency including at minimum the referenced `item_id` and `rel_type`.
- **FR-005**: For items of type Feature Service or Table Service, the system MUST evaluate whether the service is hosted within the org or references an external service, and record the result as `is_hosted_service` (boolean or null).
- **FR-006**: The system MUST write the complete inventory to a YAML file at the output path derived from project configuration.
- **FR-007**: The system MUST handle pagination transparently so that orgs with more than the default API page size of items are fully enumerated.
- **FR-008**: The system MUST log progress at INFO level (items processed, dependencies found, classifications made) and errors at WARNING or ERROR level without halting the full inventory run for a single item failure.
- **FR-009**: The system MUST create the output directory if it does not already exist.
- **FR-010**: For each application item (e.g., Web AppBuilder, Experience Builder, Dashboard, StoryMap), the system MUST parse the item's JSON properties to extract additional dependencies (such as embedded web maps, feature layers, or service URLs) and include these in the `dependencies` list for the item in the YAML output.

### Key Entities

- **GIS Item**: Represents a single ArcGIS item in the source org. Attributes: `item_id` (unique identifier), `name` (display title), `type` (ArcGIS item type string), `url` (service or resource URL, nullable), `owner` (username of the item owner), `tags` (list of tag strings applied to the item), `categories` (list of category path strings assigned to the item), `sharing` (access level and group sharing details — see Sharing record below), `dependencies` (list of dependency records), `is_hosted_service` (nullable boolean, present only for Feature Service / Table Service types).
- **Sharing**: Describes how an item is shared within the org. Attributes: `access` (one of: `private`, `org`, `public`), `groups` (list of group IDs the item is shared with).
- **Dependency**: Represents a directional reference from one item to another. Attributes: `item_id` (ID of the referenced item, nullable for external references), `title` (display name of the referenced item, if resolvable), `rel_type` (relationship category, e.g., Map2Service), `url` (URL of the dependency, for external references).
- **Item Inventory**: The complete collection of GIS Items for a source org, serialized as a YAML document. Top-level key is the item ID; value is the item's full record.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every item accessible to the configured account appears in the output YAML — zero items are silently omitted.
- **SC-002**: Each item record in the YAML contains all eight required fields (`name`, `type`, `item_id`, `url`, `owner`, `tags`, `categories`, `sharing`); no required field is absent.
- **SC-003**: Every Feature Service and Table Service item in the YAML has an `is_hosted_service` field present (value may be `null` if classification failed, but the field must exist).
- **SC-004**: The output YAML is valid and can be loaded by a standard YAML parser without errors.
- **SC-005**: The inventory completes successfully for an org of at least 500 items without memory errors or process crashes.
- **SC-006**: A run against an org with known web maps produces dependency lists that correctly identify the feature layer items referenced by those web maps.

## Assumptions

- The configured account credentials provide at least read access to the items that should appear in the inventory. Items outside the account's visibility will not appear; this is expected behaviour, not a defect.
- Admin-level access is the recommended configuration for a complete org inventory; standard user access will produce a partial inventory limited to items visible to that user.
- "Referenced service resource" means a Feature Service or Table Service item whose backing data is hosted outside the org (i.e., the item URL points to a domain or org that is not the source org). Hosted items are those where the org URL matches the item's service URL domain.
- Dependency detection uses `Item.related_items()` for all item types. For application-type items (Web AppBuilder, Experience Builder, Dashboard, StoryMap), the item's JSON properties are additionally parsed to surface embedded references. Parsing of service URLs inside non-application item payloads (e.g., raw layer URLs within a Feature Layer or Web Scene item JSON) is out of scope.
- Output is written to a path derived from `config.output.item_inventory_path` (default: `data/processed/item_inventory.yml`); the filename is configurable via `config.yml`.
- The feature targets ArcGIS Online and ArcGIS Enterprise environments reachable via the ArcGIS API for Python.
