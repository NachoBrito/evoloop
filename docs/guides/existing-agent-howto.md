# Adopting Evoloop in an Existing Agent (Brownfield)

This guide walks you through adding **`evoloop`** to an **existing** Python or Java agent repository **without rewriting or overwriting your runtime code**:

```text
Existing repo → evoloop-constitution → evoloop-init (detect & scaffold evals only) → evoloop-scenarios → evoloop-evaluate ⇄ evoloop-implement / evolve
```

> **Starting from an empty folder?** Use [**How to Build a New Agent from Scratch (Greenfield)**](./new-agent-howto.md) (`evoloop-new`) instead.

---

## Prerequisites

- An existing agent repository:
  - **Python:** `pyproject.toml` + [uv](https://docs.astral.sh/uv/) (Python 3.11+)
  - **Java:** `pom.xml` (Maven) or `build.gradle*` (Gradle) + JDK 17+, plus [uv](https://docs.astral.sh/uv/) to run the `evoloop` helper scripts
- **Git** (`git --version`)
- A local clone of `evoloop` (`$EVOLOOP_DIR`)

---

## Step 1: Install the `evoloop` Skills into Your Repository

Copy the portable `.agents/skills/evoloop-*` bundle into your repository:

```bash
cd /path/to/your-existing-agent
mkdir -p .agents/skills
cp -r "$EVOLOOP_DIR/.agents/skills"/evoloop-* .agents/skills/
```

---

## Step 2: Establish Governance (`evoloop-constitution`)

Ask your coding agent to run **`evoloop-constitution`**:

> *"Use `evoloop-constitution` to inspect this repository and create `.evoloop/constitution.md` and `.evoloop/config.yaml`."*

`evoloop-constitution` reads your existing `AGENTS.md`, `README.md`, build manifest, and agent entry point(s), then creates:
- **`.evoloop/constitution.md`** — Your domain invariants, `system_prompt` word budget (`<= 120` words), and anti-reward-hacking rules.
- **`.evoloop/config.yaml`** — Paths, commands, mutable vs. protected paths, and self-evolving approval boundaries.

---

## Step 3: Inspect Your Repo & Initialize the Evaluation Harness (`evoloop-init`)

`evoloop-init` is strictly **non-destructive**: it never creates or overwrites existing runtime source files (`src/**`, `AGENTS.md`, `skills/**`).

### 3.1 Run Read-Only Project Detection

```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --detect
```

This prints a JSON summary of your existing repo (`stack`, `build_tool`, `framework`, `project_name`, `java_package`, `system_prompt_file`) without modifying any file.

### 3.2 Preview & Scaffold Evaluation Files Only

Preview first with `--dry-run`, then run `scaffold_evals.py`:

```bash
# Auto-detect stack, build tool, framework, and Java package from your existing manifest:
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
  --target . \
  --domain <domain_name> \
  --dry-run

# Apply scaffolding (skips any pre-existing eval files unless --force is passed):
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
  --target . \
  --domain <domain_name>
```

You can also override any auto-detected value explicitly (`--stack python|java`, `--build-tool uv|maven|gradle`, `--framework deepagents|custom|spring-ai|langchain4j|micronaut`, `--java-package com.example.agent`).

### What `evoloop-init` Adds (and What It Leaves Untouched)

- **Leaves untouched:** All existing runtime code (`src/**`), existing `AGENTS.md`, existing `skills/**`, and existing `[project]` dependencies.
- **Persists:** `.evoloop/config.yaml` with `project.stack`, `project.build_tool`, `project.report_format`, `paths`, `commands`, and `governance`.
- **Scaffolds (Python):** `evals/` (`adapter.py`, optional `deepagents_adapter.py`, `harness.py`, `fakes.py`, `evaluators/`), `evals/datasets/<domain>_flows.yaml`, `tests/conftest.py`, `tests/test_eval_framework.py`, `tests/test_agentic_flows.py`, `evaluations/README.md`, and appends `[dependency-groups].eval` + `[tool.pytest.ini_options]` to `pyproject.toml` if missing.
- **Scaffolds (Java):** `src/test/java/<pkg>/evals/` (`FlowRunResult.java`, `AgentAdapter.java`, `DeterministicEvaluators.java`, `EvalFrameworkTest.java`, `AgenticFlowEvalTest.java`), `evals/datasets/<domain>_flows.yaml`, and `evaluations/README.md`.

---

## Step 4: Wire Your Existing Agent Into the Adapter Layer

Fill in only the `TODO(domain)` integration points — no rewrite of your agent required:

### Python Integration Checklist
1. **`evals/fakes.py`**: Implement a deterministic fake matching your agent's external dependency interface/protocol (include `fail_mode="service_outage"` and invalid-input errors).
   - *Tip:* If your existing agent currently constructs real HTTP/DB clients inline, extract a thin `Protocol` parameter on your agent factory so production keeps its default real client while evaluations inject the fake.
2. **`evals/harness.py`**:
   - Set `DOMAIN_TOOLS = frozenset({...})` to your real tool names.
   - Wire `build_fake_client(case)` and `create_agent_for_eval(...)` to your existing agent constructor (ensuring a checkpointer/state store such as `MemorySaver()` is enabled for multi-turn flows).
   - If you do not use `deepagents`, implement `AgentAdapter` for your runtime (LangGraph, PydanticAI, CrewAI, ADK, or custom SDK).
3. **`evals/evaluators/deterministic.py` & `llm_judge.py`** *(optional)*: Register `TOOL_ARG_MATCHERS` / `TOOL_ARG_NORMALIZERS` and tailor judge rubric templates.
4. **Verify offline gate:**
   ```bash
   uv sync --group eval
   uv run pytest
   ```

### Java Integration Checklist
1. Ensure test dependencies `org.junit.jupiter:junit-jupiter` and `org.yaml:snakeyaml` are declared in `pom.xml` or `build.gradle`.
2. In `src/test/java/<pkg>/evals/AgenticFlowEvalTest.java`:
   - Set `DOMAIN_TOOLS` to your agent's exposed tool names.
   - Implement `createAdapter()` wrapping your existing Spring AI, LangChain4j, ADK-Java, or custom Java agent with an injected fake client and conversation memory.
3. **Verify offline gate:**
   ```bash
   mvn test
   # or: ./gradlew test
   ```

Commit your `.evoloop/` configuration and initialized evaluation harness.

---

## Step 5: Author Scenarios & Enter the Evaluation Loop

Once your offline tests pass 100%, follow the exact same optimization loop as greenfield projects:

1. **`evoloop-scenarios`** — Author domain scenarios in `evals/datasets/<domain>_flows.yaml` and validate with `validate_scenarios.py`.
2. **`evoloop-evaluate`** — Run live evaluations (`--run-live-agent` / `-DrunLiveAgent=true`), produce schema-validated `parsed.json` via `parse_report.py`, triage failures into `analysis.md`, `progress.md`, and `tasks.md`, and update `evaluations/README.md`.
3. **`evoloop-implement`** — Apply tasks section-by-section with `commit_section.py` (enforcing protected-path scope guards, offline test gate, and `Eval:` git trailers).
4. **`evoloop-evolve`** — Optionally automate bounded iterations with fresh subagent dispatch, circuit breakers, and mandatory human approval before changing scenarios or evaluators.
