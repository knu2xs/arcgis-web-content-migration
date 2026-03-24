---
title: Configuration
---
# Configuration

This project uses **YAML configuration files** in the `config/` directory to manage
settings across different environments. This approach keeps configuration separate
from code, making it easy to adjust behavior without modifying Python source files.

## File Layout

```text
config/
├── config.yml              # Main project settings (committed to version control)
├── secrets_template.yml    # Template for credentials (committed)
└── secrets.yml             # Your actual credentials (git-ignored, create from template)
```

## Main Configuration — `config.yml`

The configuration file has two parts:

1. **Shared settings** — always loaded regardless of environment (e.g. `project`).
2. **Environment-specific sections** — under the `environments` key. This project
   uses two fixed environments: `source` (the GIS being migrated *from*) and
   `target` (the GIS being migrated *to*). A special `default` subsection
   provides fallback values inherited by both.

```yaml
project:
  name: "arcgis-web-content-migration"
  title: "ArcGIS Web Content Migration"

environments:

  default:
    logging:
      level: DEBUG

  source:
    # inherits all defaults; override only what differs
    web_gis:
      url: "https://your-source-org.arcgis.com"
      profile: "source_profile"

  target:
    web_gis:
      url: "https://your-target-org.arcgis.com"
      profile: "target_profile"
```

When the configuration is loaded, the active environment's section is **deep-merged**
onto the shared settings, so you only need to specify what differs per environment.

!!! tip "Adding shared settings"
    Place settings that should apply to **both** `source` and `target` under
    `environments.default` in `config.yml`. Only add a key directly under
    `source` or `target` when it must differ between the two.

## Secrets — `secrets.yml`

Sensitive credentials (username and password) live in a separate file that is
**never committed** to version control. Non-sensitive settings such as `url`
and `profile` belong in `config.yml`, not here.

1. Copy `secrets_template.yml` to `secrets.yml`.
2. Fill in your actual values.

```yaml
environments:
  source:
    web_gis:
      username: "your_source_username"
      password: "your_source_password"
  target:
    web_gis:
      username: "your_target_username"
      password: "your_target_password"
```

When `load_config()` runs it automatically deep-merges the matching
`environments.<env>` block from `secrets.yml` on top of the config, so
credentials are accessible alongside all other settings:

```python
config.web_gis.url       # from config.yml
config.web_gis.username  # from secrets.yml — merged in automatically
```

!!! warning
    `secrets.yml` is listed in `.gitignore`. **Never commit real credentials.**

## Switching Environments

The active environment defaults to **`source`**. There are two ways to switch:

### Option 1 — Environment Variable

Set the `PROJECT_ENV` variable before running any script or notebook:

=== "PowerShell"

    ```powershell
    $env:PROJECT_ENV = "target"
    python -m scripts.make_data
    ```

=== "Bash / macOS"

    ```bash
    export PROJECT_ENV=target
    python -m scripts.make_data
    ```

### Option 2 — Edit the Constant

Open `src/arcgis_web_content_migration/config.py` and change the default value:

```python
ENVIRONMENT: str = os.environ.get("PROJECT_ENV", "source")  # change "source" → "target"
```

## Using Configuration in Python

### In Scripts

```python
from arcgis_web_content_migration.config import config, secrets, load_config

# dot-notation access — secrets are merged in automatically
log_level = config.logging.level
gis_url = config.web_gis.url
username = config.web_gis.username  # from secrets.yml

# dict-style access
output_path = config["data"]["output"]

# load both environments simultaneously when needed
source_cfg = load_config(environment="source")
target_cfg = load_config(environment="target")

# raw secrets access — all environments available at once
source_pass = secrets.environments.source.web_gis.password
target_pass = secrets.environments.target.web_gis.password
```

### In Notebooks

```python
import yaml
from pathlib import Path

config_path = Path.cwd().parent / "config" / "config.yml"
with open(config_path, encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

# access the source environment settings
env = cfg["environments"]["source"]
print(env["web_gis"]["url"])
```

Or import the config module directly:

```python
import sys, pathlib
sys.path.insert(0, str(pathlib.Path.cwd().parent / "src"))

from arcgis_web_content_migration.config import config
print(config.logging.level)
```

## API Reference

::: arcgis_web_content_migration.config
    options:
      show_root_heading: true
      members:
        - ENVIRONMENT
        - ConfigNode
        - get_available_environments
        - load_config
        - load_secrets
