---
description: "Task list for GIS Item Inventory With Dependencies feature"
---

# Tasks: GIS Item Inventory With Dependencies

**Input**: Design documents from `/specs/001-inventory-items-dependencies/`
**Prerequisites**: plan.md (required), spec.md (required for user stories)

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Create project structure for inventory feature in src/arcgis_web_content_migration/
- [X] T002 [P] Ensure arcgis, pyyaml, pandas, numpy, pyarrow are listed in pyproject.toml and environment.yml
- [X] T003 [P] Create data/processed/ directory if missing
- [X] T004 [P] Add inventory output path key to config/config.yml under environments.default (e.g., output.item_inventory_path: "data/processed/item_inventory.yml")

---

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T005 Implement base GISItem, Dependency, and Sharing models in src/arcgis_web_content_migration/models/item_inventory.py
- [X] T005b [P] Implement config-driven GIS connection factory in src/arcgis_web_content_migration/services/gis_connection.py (uses load_config to create GIS instance from active env; no hardcoded URLs or credentials)
- [X] T005c Implement transparent pagination for item enumeration in src/arcgis_web_content_migration/services/inventory_service.py (handles orgs larger than the API default page size without caller changes)
- [X] T006 [P] Implement YAML serialization utility in src/arcgis_web_content_migration/utils/yaml_utils.py
- [X] T007 [P] Configure module-level logger in every new module using get_logger(__name__, level="DEBUG", add_stream_handler=False)
- [X] T008 [P] Add inventory CLI entrypoint stub in src/arcgis_web_content_migration/cli/inventory.py
- [X] T009 [P] Add test stubs in testing/test_item_inventory.py, testing/test_gis_connection.py, and testing/test_inventory_service.py

---

## Phase 3: User Story 1 - Generate Full Item Inventory YAML (Priority: P1) 🎯 MVP

**Goal**: Enumerate all items in the source GIS and output a YAML file with name, type, item_id, url, owner, tags, categories, sharing for each item.

**Independent Test**: Run inventory against a test org, verify YAML exists, is parseable, and contains all required fields for every item.

> **⚠️ Test-First**: Write and verify T016 FAILS before implementing T010–T015.

- [X] T016 [US1] Write test: inventory outputs valid YAML with all required fields in testing/test_inventory_service.py (must FAIL initially)
- [X] T010 [P] [US1] Implement item enumeration logic in src/arcgis_web_content_migration/services/inventory_service.py (uses T005b connection factory and T005c pagination)
- [X] T011 [P] [US1] Implement item field extraction (name, type, item_id, url, owner, tags, categories, sharing) in inventory_service.py
- [X] T012 [US1] Integrate YAML serialization and write output to the config-derived path (config.output.item_inventory_path)
- [X] T013 [US1] Implement CLI command to run inventory and write YAML
- [X] T014 [US1] Add logging for item enumeration and YAML output
- [X] T015 [US1] Add error handling for missing fields, empty org, and output directory creation

---

## Phase 4: User Story 2 - Capture Item Dependency Relationships (Priority: P2)

**Goal**: Augment each item with a dependencies list (item_id, rel_type, url/title for external refs).

**Independent Test**: Run inventory on org with web maps referencing feature layers; verify dependencies are correct in YAML.

> **⚠️ Test-First**: Write and verify T020 FAILS before implementing T017–T019.

- [X] T020 [US2] Write test: dependencies are correct for web maps and external refs in testing/test_inventory_service.py (must FAIL initially)
- [X] T017 [P] [US2] Implement dependency extraction using related_items() in inventory_service.py
- [X] T018 [US2] Add dependencies field to GISItem model and YAML output
- [X] T019 [US2] Handle external dependencies (null item_id, preserve URL)

---

## Phase 5: User Story 3 - Classify Feature/Table Services as Hosted or Referenced (Priority: P3)

**Goal**: For Feature/Table Services, add is_hosted_service field (true/false/null) to each item.

**Independent Test**: Run inventory on org with hosted and referenced services; verify is_hosted_service is correct in YAML.

> **⚠️ Test-First**: Write and verify T023 FAILS before implementing T021–T022.

- [X] T023 [US3] Write test: is_hosted_service is correct for hosted/referenced services in testing/test_inventory_service.py (must FAIL initially)
- [X] T021 [P] [US3] Implement service classification logic in inventory_service.py
- [X] T022 [US3] Add is_hosted_service field to GISItem model and YAML output

---

## Phase 6: User Story 4 - Application Dependency Extraction (Priority: P2)

**Goal**: Parse application item JSON to extract embedded dependencies and include in dependencies list.

**Independent Test**: Run inventory on org with apps embedding web maps/layers; verify dependencies are extracted from JSON.

> **⚠️ Test-First**: Write and verify T026 FAILS before implementing T024–T025.

- [X] T026 [US4] Write test: application dependencies are extracted from JSON in testing/test_inventory_service.py (must FAIL initially)
- [X] T024 [P] [US4] Implement application JSON parsing for dependencies in inventory_service.py
- [X] T025 [US4] Add extracted dependencies to dependencies field in YAML output

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T027 [P] Update documentation in docsrc/mkdocs/api.md and docsrc/mkdocs/index.md
- [X] T028 [P] Refactor and clean up inventory code for maintainability
- [X] T029 [P] Add performance logging and optimization for large orgs
- [X] T030 [P] Add additional unit tests for edge cases in testing/test_inventory_service.py and testing/test_item_inventory.py
- [X] T031 [P] Run make test and confirm all tests pass end-to-end

---

## Dependencies & Execution Order

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup
- **User Stories (Phases 3-6)**: Each depends on Foundational; US1 is MVP, US2/US4 can proceed in parallel after US1, US3 after US2
- **Polish (Phase 7)**: Depends on all user stories

### User Story Dependencies
- US1 (P1): After Foundational
- US2 (P2): After US1 (can parallel with US4)
- US3 (P3): After US2
- US4 (P2): After US1 (can parallel with US2)

### Parallel Execution Examples
- All [P] tasks in Setup/Foundational can run in parallel
- US2 and US4 can be implemented in parallel after US1
- Model, service, and test tasks within a story can run in parallel if in different files

## Implementation Strategy
- MVP: Complete Setup, Foundational, and US1 (Phases 1-3)
- Incremental: Add US2/US4, then US3, then Polish
- Each user story is independently testable and deliverable

---

# END
