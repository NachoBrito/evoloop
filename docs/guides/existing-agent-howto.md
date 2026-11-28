# Adopt Evoloop in an Existing Agent (Brownfield)

Use this guide to add **`evoloop`** to an **existing** Python or Java agent repository without changes to runtime code:

```text
Existing repository -> evoloop-constitution -> evoloop-init (detect and create evals only) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)
```

- If you start from an empty directory, read [Create a New Agent from Scratch (Greenfield)](./new-agent-howto.md) instead.
- To learn how the constitution governs every artifact, read [The Evoloop Constitution: Governance and Artifact Quality Guide](./constitution.md).

---

## Prerequisites

Verify that you have these tools before you start:

- An existing agent repository:
  - **Python:** `pyproject.toml` and [uv](https://docs.astral.sh/uv/) with Python 3.11 or newer.
  - **Java:** `pom.xml` (Maven) or `build.gradle*` (Gradle), Java Development Kit (JDK) 17 or newer, and [uv](https://docs.astral.sh/uv/) for `evoloop` helper scripts.
- **Git** (`git --version`).
- **`evoloop-cli`** (`evoloop version`). Install it once with `uv tool install evoloop-cli --from "git+https://github.com/NachoBrito/evoloop.git#subdirectory=cli"`. Read the [Command-Line Interface (CLI) installation guide](../../cli/README.md) for all options.

---

## Step 1: Install the `evoloop` Skills

Run `evoloop init` inside your repository to create `.agents/skills/` and install every `evoloop` skill:

```bash
cd /path/to/your-existing-agent
evoloop init
```

To install skills without a global CLI install, run `uvx`:

```bash
cd /path/to/your-existing-agent
uvx --from "git+https://github.com/NachoBrito/evoloop.git#subdirectory=cli" evoloop init
```

`evoloop init` leaves your existing non-Evoloop skills in `.agents/skills/` unchanged.

---

## Step 2: Create Governance (`evoloop-constitution`)

In a brownfield repository, **always run `evoloop-constitution` before `evoloop-init`**.
Existing codebases already have production rules, prompt conventions, and file layouts.
Document these rules first so every downstream skill respects your architecture and generates accurate artifacts.

Ask your coding agent to run **`evoloop-constitution`**:

> *"Use `evoloop-constitution` to inspect this repository and create `.evoloop/constitution.md` and `.evoloop/config.yaml`."*

`evoloop-constitution` reads your `AGENTS.md`, `README.md`, build manifest, `skills/**/SKILL.md`, and agent source files.
It asks only for missing governance decisions and creates two files:
- **`.evoloop/constitution.md`:** Records your **Domain Invariants**, **Prompt and Memory Hygiene Rules**, and **Evaluation Integrity Rules**.
- **`.evoloop/config.yaml`:** Stores paths, test commands, `budgets.max_system_prompt_words`, path lists (`mutable_paths`, `protected_paths`, `evaluator_paths`), and thresholds for `evolve` circuit breakers and approvals.

### Effect on Later Steps

- **Accurate initialization (`evoloop-init`):** Preserves your custom path boundaries, budgets, and approval settings.
- **High-signal scenarios (`evoloop-scenarios`):** Maps production invariants to verifiable YAML (Yet Another Markup Language) scenarios with `grounded_any_of`, `forbidden_substrings`, `turn_assertions`, and `rubric_criteria`.
- **Focused triage and clean fixes (`evoloop-evaluate` and `evoloop-implement`):** Grounds every root-cause classification in `analysis.md` and every task in `tasks.md` against explicit invariants. Prevents prompt growth and enforces `check_scope.py` and `Eval:` Git trailers.
- **Safe automation (`evoloop-evolve`):** Blocks automated loops from edits to scenarios or evaluators until you review raw `report` evidence and grant approval.

Read [The Evoloop Constitution: Governance and Artifact Quality Guide](./constitution.md) for weak against strong invariant examples.

---

## Step 3: Inspect the Repository and Create the Evaluation Harness (`evoloop-init`)

`evoloop-init` is strictly **non-destructive**.
It never creates or overwrites existing runtime source files (`src/**`, `AGENTS.md`, or `skills/**`).

### 3.1 Run Read-Only Project Detection

Run `scaffold_evals.py` with `--detect`:

```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --detect
```

This command prints a JSON (JavaScript Object Notation) summary of your repository (`stack`, `build_tool`, `framework`, `project_name`, `java_package`, and `system_prompt_file`).
It does not modify any file.

### 3.2 Preview and Generate Evaluation Files

1. Preview the planned files with `--dry-run`:
   ```bash
   uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
     --target . \
     --domain <domain_name> \
     --dry-run
   ```
2. Generate the evaluation files. If an evaluation file already exists, the script skips it unless you pass `--force`:
   ```bash
   uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
     --target . \
     --domain <domain_name>
   ```

To override any detected value, pass explicit flags: `--stack python` or `--stack java`, `--build-tool uv`, `maven`, or `gradle`, `--framework deepagents`, `custom`, `spring-ai`, `langchain4j`, or `micronaut`, and `--java-package com.example.agent`.

### Files Created and Files Preserved

- **Preserved files:** All existing runtime code (`src/**`), existing `AGENTS.md`, existing `skills/**`, and existing `[project]` dependencies stay unchanged.
- **Saved configuration:** `.evoloop/config.yaml` stores `project.stack`, `project.build_tool`, `project.report_format`, `paths`, `commands`, and `governance`.
- **Python files created:** `evals/` (`adapter.py`, optional `deepagents_adapter.py`, `harness.py`, `fakes.py`, `evaluators/`), `evals/datasets/<domain>_flows.yaml`, `tests/conftest.py`, `tests/test_eval_framework.py`, `tests/test_agentic_flows.py`, and `evaluations/README.md`. If `[dependency-groups].eval` or `[tool.pytest.ini_options]` is missing from `pyproject.toml`, the script appends it.
- **Java files created:** `src/test/java/<pkg>/evals/` (`FlowRunResult.java`, `AgentAdapter.java`, `DeterministicEvaluators.java`, `EvalFrameworkTest.java`, `AgenticFlowEvalTest.java`), `evals/datasets/<domain>_flows.yaml`, and `evaluations/README.md`.

---

## Step 4: Connect Your Agent to the Adapter Layer

Complete only the `TODO(domain)` integration points.
You do not need to rewrite your agent.

### Python Integration Checklist

1. **In `evals/fakes.py`:** Implement a deterministic fake that matches your external client interface. Include `fail_mode="service_outage"` and invalid-input errors.
   - If your agent creates real HTTP or database clients inline, add an optional `Protocol` parameter to your agent factory. Keep the real client as the default and inject the fake during evaluations.
2. **In `evals/harness.py`:**
   - Set `DOMAIN_TOOLS = frozenset({...})` to your real tool names.
   - Connect `build_fake_client(case)` and `create_agent_for_eval(...)` to your existing agent constructor. Enable a checkpointer (for example, `MemorySaver()`) for multi-turn flows.
   - If you do not use `deepagents`, implement `AgentAdapter` for your runtime (LangGraph, PydanticAI, CrewAI, ADK, or a custom SDK).
3. **In `evals/evaluators/deterministic.py` and `evals/evaluators/llm_judge.py` (optional):** Register `TOOL_ARG_MATCHERS` and `TOOL_ARG_NORMALIZERS`, and adapt judge rubric templates.
4. **Run the offline test gate:**
   ```bash
   uv sync --group eval
   uv run pytest
   ```

### Java Integration Checklist

1. Add `org.junit.jupiter:junit-jupiter` and `org.yaml:snakeyaml` as test dependencies in `pom.xml` or `build.gradle`.
2. **In `src/test/java/<pkg>/evals/AgenticFlowEvalTest.java`:**
   - Set `DOMAIN_TOOLS` to the tool names that your agent exposes.
   - Implement `createAdapter()` to connect your Spring AI, LangChain4j, ADK-Java, or custom Java agent with an injected fake client and conversation memory.
3. **Run the offline test gate:**
   ```bash
   mvn test
   # Or for Gradle:
   ./gradlew test
   ```

Commit your `.evoloop/` configuration and your new evaluation harness.

---

## Step 5: Write Scenarios and Run the Evaluation Loop

After all offline tests pass, run the constitution-governed optimization loop:

1. **Write scenarios (`evoloop-scenarios`):** Map invariants from `.evoloop/constitution.md` to scenarios in `evals/datasets/<domain>_flows.yaml`. Validate the dataset with `validate_scenarios.py`.
2. **Run evaluations (`evoloop-evaluate`):** Run live evaluations (`--run-live-agent` for Python or `-DrunLiveAgent=true` for Java). Generate schema-validated `parsed.json` with `parse_report.py`. Triage failures into `analysis.md`, `progress.md`, and `tasks.md`, and update `evaluations/README.md`.
3. **Implement fixes (`evoloop-implement`):** Apply tasks section by section with `commit_section.py`. The script enforces prompt budgets, path guards, the offline test gate, and `Eval:` Git trailers.
4. **Automate iterations (`evoloop-evolve`, optional):** Run bounded loops with fresh subagents and circuit breakers. Require human approval for scenario or evaluator changes.
5. **Update governance (`evoloop-constitution`):** When you add tools, policies, or edge cases, update `.evoloop/constitution.md` first. Keep scenarios, prompts, and evaluators aligned.
