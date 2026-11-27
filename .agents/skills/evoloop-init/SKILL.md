---
name: evoloop-init
description: Initialize a native evaluation harness, adapter layer, deterministic (and optional LLM-judge) evaluators, offline/live test suites, and `evaluations/README.md` for a selected language stack (`python` or `java`), persisting the stack choice in `.evoloop/config.yaml`.
---

# Evoloop Init

Scaffold a native evaluation framework for the target project's language stack while persisting `project.stack`, `project.build_tool`, `project.report_format`, `paths`, `commands`, and `governance` in `.evoloop/config.yaml`.

Supported built-in stacks:
- **`python`** (`uv` + `pytest`, `AgentAdapter` with built-in `DeepAgentsAdapter`, `agentevals` + `arize-phoenix-evals`, `report_format: pytest`)
- **`java`** (`maven` or `gradle` + JUnit 5, `AgentAdapter`, native `DeterministicEvaluators`, `AgenticFlowEvalTest`, `report_format: junit-xml`)

## Workflow

### Step 1: Select & Confirm Stack
1. Read `.evoloop/config.yaml` (if present).
2. If `project.stack` is not yet chosen, **ask the user** to select:
   - **Stack:** `python` or `java`
   - **Build tool:** `uv` (Python) or `maven` / `gradle` (Java)
   - **Java base package** (if `java`, e.g., `com.example.agent`)
   - **Domain name** (short `snake_case`, e.g., `billing`, `support`)
3. Verify the project's build manifest exists (`pyproject.toml` for Python; `pom.xml` or `build.gradle*` for Java).

### Step 2: Run the Scaffolder Script
Run `scaffold_evals.py` to generate stack-specific assets and persist the stack selection to `.evoloop/config.yaml`:

**Python (`uv` + `pytest`):**
```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
  --target . \
  --stack python \
  --domain <domain_name> \
  --framework deepagents
```

**Java (`maven` or `gradle` + JUnit 5):**
```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
  --target . \
  --stack java \
  --build-tool maven \
  --java-package com.example.agent \
  --domain <domain_name>
```

Use `--dry-run` first if you want to preview created files and config updates.

### Step 3: Wire Domain Adapters
Customize only the clearly marked `TODO(domain)` sections:
- **Python:** `evals/fakes.py`, `evals/harness.py` (`DOMAIN_TOOLS`, `create_agent_for_eval`), `evals/evaluators/deterministic.py` (`TOOL_ARG_MATCHERS` / `TOOL_ARG_NORMALIZERS`), `evals/evaluators/llm_judge.py`.
- **Java:** Ensure `org.junit.jupiter:junit-jupiter` and `org.yaml:snakeyaml` are in test dependencies, then wire `DOMAIN_TOOLS` and `createAdapter()` in `AgenticFlowEvalTest.java`.

### Step 4: Verify Offline Gate
Run the configured offline test command from `.evoloop/config.yaml`:
- **Python:** `uv sync --group eval && uv run pytest`
- **Java (Maven):** `mvn test`
- **Java (Gradle):** `./gradlew test`

All offline unit tests MUST pass before proceeding to `evoloop-scenarios` or `evoloop-evaluate`.
