# Implementation Plan: GIS Item Inventory With Dependencies

**Branch**: `001-inventory-items-dependencies` | **Date**: 2026-03-24 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-inventory-items-dependencies/spec.md`

## Summary

Enumerate every accessible item from the source ArcGIS Web GIS, enrich each item record
with standard metadata (name, type, item ID, URL, owner, tags, categories, sharing),
dependency relationships (via `related_items()` and application JSON parsing), and
hosted/referenced classification for Feature/Table Services, then serialize the full
inventory to a YAML file at a config-derived output path. The primary deliverable is a
service module (`inventory_service.py`) consumed by the package CLI and ArcGIS Pro toolbox.

## Technical Context

**Language/Version**: Python 3.9+  
**Primary Dependencies**: arcgis (ArcGIS API for Python), pandas, numpy, pyarrow, pyyaml  
**Storage**: YAML files (output), in-memory data structures (dict/list), config via YAML  
**Testing**: pytest (unit, integration), conftest.py fixtures for temp_gdb, ArcGIS Online/Enterprise test orgs  
**Target Platform**: Windows (ArcGIS Pro), ArcGIS Online/Enterprise, CLI and Python API  
**Project Type**: Python library + CLI + ArcGIS Pro toolbox integration  
**Performance Goals**: Inventory 10,000+ items in <10 min; handle orgs with 100,000+ items with streaming/pagination  
**Constraints**: No hardcoded credentials/URLs; must not modify source data; must run with user-level or admin-level org access; must not require ArcPy except for toolbox integration  
**Scale/Scope**: Designed for orgs with 10–100,000 items; supports both ArcGIS Online and ArcGIS Enterprise; extensible to new item types and dependency patterns

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Status | Notes |
|-----------|-------|--------|-------|
| I. Package-Centric Architecture | All logic in `src/arcgis_web_content_migration/` | ✅ PASS | New modules: `services/inventory_service.py`, `services/gis_connection.py`, `models/item_inventory.py`, `cli/inventory.py` |
| II. Environment-Driven Configuration | No hardcoded URLs, paths, or credentials | ✅ PASS | GIS connection uses active env config; output path from `config.output.item_inventory_path` |
| III. Test-First Quality | Tests precede implementation; every new function has a test | ✅ PASS | Tests ordered first in each task phase; all new modules have corresponding test files |
| IV. Observability & Logging | Module-level `get_logger(__name__)` in every new module | ✅ PASS | Required in `inventory_service`, `gis_connection`, `models/item_inventory`, `cli/inventory` |
| V. Simplicity & Minimal Complexity | No unnecessary abstractions; YAGNI | ✅ PASS | No new external dependencies; `yaml_utils.py` added to existing `utils/` package |

## Project Structure

### Documentation (this feature)

```text
specs/001-inventory-items-dependencies/
├── plan.md           # This file
├── tasks.md          # Task list (complete)
├── checklists/
│   └── requirements.md
├── research.md       # Phase 0 output (generate if needed)
└── data-model.md     # Phase 1 output (generate if needed)
```

### Source Code (repository root)

```text
src/
└── arcgis_web_content_migration/
    ├── models/
    │   └── item_inventory.py       # GISItem, Dependency, Sharing dataclasses
    ├── services/
    │   ├── gis_connection.py       # Config-driven GIS connection factory
    │   └── inventory_service.py    # Core inventory logic, pagination, classification
    ├── cli/
    │   └── inventory.py            # CLI entrypoint (delegates to inventory_service)
    └── utils/
        └── yaml_utils.py           # YAML serialization helpers

testing/
├── test_item_inventory.py          # Tests for models/item_inventory.py
├── test_gis_connection.py          # Tests for services/gis_connection.py
├── test_inventory_service.py       # Tests for services/inventory_service.py
└── test_inventory_cli.py           # Tests for cli/inventory.py
```

**Structure Decision**: Single-project layout. All new modules live under
`src/arcgis_web_content_migration/` following existing package conventions.
Test files mirror module paths in `testing/` per the constitution (one test file per module).

## Complexity Tracking

No constitution violations identified. All planned abstractions serve a direct,
single-responsibility purpose and satisfy YAGNI principles.
