<!--
SYNC IMPACT REPORT
==================
Version change: (none) → 1.0.0 (initial ratification — all placeholder tokens replaced)

Modified principles: N/A (first version; no prior concrete principles existed)

Added sections:
  - Core Principles (5 principles: I–V)
  - Spatial Data & ArcGIS Conventions
  - Development Workflow
  - Governance

Removed sections: N/A

Templates reviewed:
  - .specify/templates/plan-template.md  ✅ No changes required; "Constitution Check"
      gates are populated dynamically by speckit.plan at runtime; principle names align.
  - .specify/templates/spec-template.md  ✅ No changes required; requirements and testing
      sections align with Principles III and II.
  - .specify/templates/tasks-template.md ✅ No changes required; task phases align with
      Principles I, III, and IV logging task patterns.
  - .specify/templates/commands/         ✅ No command files present; N/A.

Follow-up TODOs:
  - RATIFICATION_DATE set to 2026-03-24 (first fill date).
    Update if a different project inception date should be recorded.
-->

# ArcGIS Web Content Migration Constitution

## Core Principles

### I. Package-Centric Architecture

All business logic MUST reside in the `arcgis_web_content_migration` Python package
(`src/arcgis_web_content_migration/`). ArcGIS Pro toolboxes (`arcgis/*.pyt`) and
automation scripts (`scripts/`) MUST delegate to the package rather than duplicating
logic. Each module MUST have a single, clearly-stated responsibility. Code that cannot
be placed in the package without introducing circular dependencies signals a design
problem that MUST be resolved through refactoring, not workaround imports.

### II. Environment-Driven Configuration

Code MUST NOT hardcode environment-specific values (URLs, usernames, paths, log levels).
All settings MUST be read from `config/config.yml` (non-sensitive) or
`config/secrets.yml` (credentials). Credentials MUST NOT be committed to version
control under any circumstances. The `PROJECT_ENV` environment variable (or the
`ENVIRONMENT` constant in `config.py`) controls the active environment
(`source` / `target`). When both environments are needed simultaneously,
`load_config(environment=...)` MUST be called explicitly rather than relying on the
module-level singleton.

### III. Test-First Quality

Every new function or class added to `src/arcgis_web_content_migration/` MUST be
accompanied by at least one PyTest test in `testing/test_<module_name>.py`. Tests MUST
be independent, isolated, and MUST NOT depend on execution order. ArcPy-dependent tests
MUST use the `temp_gdb` fixture. Mocking MUST be used for external API calls and
expensive operations. `print()` MUST NOT appear in test files. The full suite MUST pass
(`make test`) before any task is marked complete.

### IV. Observability & Logging

Every module MUST configure a module-level logger using
`get_logger(__name__, level="DEBUG", add_stream_handler=False)`. Scripts MUST configure
a root logger at their entry point with a timestamped log file under `reports/logs/`.
`print()` is FORBIDDEN in production and script code; logging at the appropriate level
(DEBUG / INFO / WARNING / ERROR / CRITICAL) MUST be used instead. All `try`/`except`
blocks MUST follow the build-message → log → raise pattern defined in the project
guidelines. ArcGIS Pro toolbox tools MUST pass `add_arcpy_handler=True` to surface
messages in the geoprocessing pane.

### V. Simplicity & Minimal Complexity

YAGNI ("You Aren't Gonna Need It") applies at all times. Abstractions, helpers, and
utilities MUST NOT be created for hypothetical future requirements. Functions MUST be
small and single-purpose. Complexity violations — adding a dependency, introducing an
abstraction, or changing a public API signature — MUST be flagged and justified before
implementation. New packages added to `pyproject.toml` or `environment.yml` MUST be
explicitly reviewed before merging.

## Spatial Data & ArcGIS Conventions

- Use `arcpy.da` cursors with `with` statements; NEVER use legacy cursor methods.
- Use `arcpy.toolbox.Toolname(named_params=...)` calling convention.
- Use the `memory/` workspace for small intermediate datasets
  (fewer than tens of thousands of features).
- Use the `@with_temp_fgdb` decorator for large intermediate datasets.
- Spatial reference WKIDs MUST NOT be hardcoded; read from config or accept as
  parameters.
- Use the ArcGIS API for Python (`arcgis` package) for web GIS operations; fall back
  to GeoPandas only when the ArcGIS API is unavailable in the current environment.
- Source geodatabases MUST NOT be modified by any script without explicit confirmation
  that the target is a copy or a test fixture.
- Use `pathlib.Path` for all file path manipulation; NEVER use `os.path` string joins.

## Development Workflow

- Mirror `src/arcgis_web_content_migration/` structure in `testing/`: one test file
  per module (`test_<module>.py`).
- Derive all output paths from `config` values; NEVER hardcode output locations.
- Processed results go to `data/interim/` or `data/processed/`; NEVER to `data/raw/`.
- PEP 8 compliance is MANDATORY for all Python files.
- All functions and class methods MUST include type hints and Google-style docstrings
  with `Args:`, `Returns:`, and `Raises:` sections where applicable.
- Documentation lives in `docsrc/mkdocs/`; update `docsrc/mkdocs.yml` when adding
  pages.
- Credentials, API keys, and secrets MUST NEVER be committed to version control.

## Governance

This constitution supersedes all other coding practices for the
`arcgis-web-content-migration` project. All feature plans, specifications, and task
lists MUST be validated against these principles before implementation begins.

**Amendment procedure**:

1. Propose the amendment with a rationale describing what principle is changing and why.
2. Identify all templates and dependent artifacts that require updates.
3. Update `.specify/memory/constitution.md` and increment the version per semantic
   versioning rules (MAJOR: principle removal/redefinition; MINOR: new principle or
   section added; PATCH: clarification or wording refinement).
4. Update all affected templates and runtime guidance files to reflect the change.
5. Record the amendment date in the `Last Amended` field.

**Versioning policy**: MAJOR.MINOR.PATCH per the semantic rules described above.

**Compliance review**: Constitution gates MUST be checked at the start of every feature
plan (`/speckit.plan`) and re-checked after Phase 1 design.

**Runtime development guidance**: `.github/copilot-instructions.md` (AGENTS.md)
provides extended implementation detail for all principles above. In case of conflict,
this constitution takes precedence.

**Version**: 1.0.0 | **Ratified**: 2026-03-24 | **Last Amended**: 2026-03-24
