# Evoloop Command-Line Interface (`evoloop-cli`)

`evoloop-cli` is a minimalistic Python Command-Line Interface (CLI) that bootstraps Evoloop in any project.
It has zero third-party runtime dependencies and runs on Python 3.11 or newer.

When you run `evoloop init`, the tool does two things:

1. Creates `.agents/skills` if the directory does not exist.
2. Copies or updates every Evoloop skill in `.agents/skills`.

The tool leaves non-Evoloop skills in `.agents/skills` intact.

---

## Prerequisites

Verify that you have these tools before you install `evoloop-cli`:

- **Python 3.11 or newer** (`python3 --version`).
- **[uv](https://docs.astral.sh/uv/)** (`uv --version`) for global tool installation or one-off execution. You can also use `pipx` or `pip`.

---

## Install `evoloop-cli`

### Option 1: Install from GitHub with `uv` (Recommended)

Install the `evoloop` command globally from a GitHub release tag.
Replace `<owner>` with the repository owner and `v0.1.0` with the target release tag:

```bash
uv tool install evoloop-cli --from "git+https://github.com/<owner>/evoloop.git@v0.1.0#subdirectory=cli"
```

To track the `main` branch instead of a release tag, omit `@v0.1.0`:

```bash
uv tool install evoloop-cli --from "git+https://github.com/<owner>/evoloop.git#subdirectory=cli"
```

Upgrade an installed tool to the latest version:

```bash
uv tool upgrade evoloop-cli
```

### Option 2: Run Without Installation (`uvx`)

Run `evoloop` one time without a global install:

```bash
uvx --from "git+https://github.com/<owner>/evoloop.git#subdirectory=cli" evoloop init
```

### Option 3: Install from PyPI (After Publishing)

After you publish `evoloop-cli` to the Python Package Index (PyPI), users install it with one command:

```bash
uv tool install evoloop-cli
```

Users can also install it with `pipx` or `pip`:

```bash
pipx install evoloop-cli
# Or inside a virtual environment:
pip install evoloop-cli
```

### Option 4: Install from a Local Clone

Install the CLI globally from a local clone of the `evoloop` repository:

```bash
uv tool install ./cli
```

For local development with live edits to `cli/` and `.agents/skills/`, use an editable install:

```bash
uv tool install --editable ./cli
```

Or run the script directly without installation:

```bash
python3 cli/evoloop_cli/cli.py init /path/to/your-project
```

---

## Verify Installation

Run `evoloop version` to confirm that the CLI is on your `PATH`:

```bash
evoloop version
```

List the bundled Evoloop skills:

```bash
evoloop list
```

---

## Usage

### Bootstrap a Project

Install or update every Evoloop skill in the current directory:

```bash
evoloop init
```

You can also pass `--here` or a target directory path.
If the target directory does not exist, the tool creates it:

```bash
evoloop init --here
evoloop init my-new-agent
```

### Update Skills

Update an existing repository after you upgrade `evoloop-cli`:

```bash
evoloop update
```

`evoloop update` is an alias of `evoloop init`.
The tool installs missing skills, updates changed skills, and skips up-to-date skills.

### Preview Changes

Use `--dry-run` to inspect planned changes without file modifications:

```bash
evoloop init --dry-run
```

### Install to a Custom Skills Directory

Use `--skills-dir` to install into a custom or global skills directory:

```bash
evoloop init --skills-dir ~/.agents/skills
```

### Command Reference

| Command | Purpose |
| :--- | :--- |
| `evoloop init [target]` | Creates `.agents/skills` if needed and installs or updates every Evoloop skill. |
| `evoloop update [target]` | Updates every Evoloop skill in `.agents/skills`. |
| `evoloop list` | Lists every bundled Evoloop skill. |
| `evoloop version` | Prints the installed `evoloop-cli` version. |

| Option (`init` and `update`) | Purpose |
| :--- | :--- |
| `--here` | Targets the current working directory. |
| `--skills-dir PATH` | Overrides the destination directory (default: `.agents/skills`). |
| `--source PATH` | Reads skills from a custom local directory instead of the bundled skills. |
| `--dry-run` | Prints planned actions without writing files. |

---

## Build Distributions Locally

Build source distribution (`.tar.gz`) and wheel (`.whl`) archives inside `cli/dist/`:

```bash
uv build cli/
```

The custom Hatchling build hook in [`hatch_build.py`](./hatch_build.py) packages `../.agents/skills/` into both archives.
This approach keeps `.agents/skills/` as the single source of truth with zero duplicated skill files in Git.

---

## Run CLI Tests

Run the unit tests for `evoloop-cli`:

```bash
uv run --with pytest --with hatchling pytest cli/tests/test_cli.py
```
