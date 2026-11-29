# Adopt Evoloop in an Existing Agent (Brownfield)

Use this guide to add **`evoloop`** to an **existing** Python or Java agent repository without changes to runtime code:

```text
Existing repository -> evoloop-constitution -> evoloop-init (detect and create evals only) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)
```

- If you start from an empty directory, read [Create a New Agent from Scratch (Greenfield)](./new-agent-howto.md) instead.
- To learn how the constitution governs the engineering process, read [The Evoloop Constitution: Engineering Process Governance Guide](./constitution.md).

---

## Prerequisites

Verify that you have these tools before you start:

- An existing agent repository:
  - **Python:** `pyproject.toml` and [uv](https://docs.astral.sh/uv/) with Python 3.11 or newer.
  - **Java:** `pom.xml` (Maven) or `build.gradle*` (Gradle), Java Development Kit (JDK) 17 or newer, and [uv](https://docs.astral.sh/uv/) for `evoloop` helper scripts.
- **Git** (`git --version`).
- **`evoloop-cli`** (`evoloop version`). Install it once with `uv tool install evoloop-cli`. Read the [Command-Line Interface (CLI) installation guide](../../cli/README.md) for all options.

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
uvx --from evoloop-cli evoloop init
```

`evoloop init` leaves your existing non-Evoloop skills in `.agents/skills/` unchanged.

---

## Step 2: Create Engineering Governance (`evoloop-constitution`)

In a brownfield repository, **always run `evoloop-constitution` before `evoloop-init`**.
Existing codebases already have engineering standards, build commands, and file layouts.
Document your process rules first so every downstream skill respects your repository structure and approval gates.

Ask your coding agent to run **`evoloop-constitution`**:

> *"Use `evoloop-constitution` to inspect this repository and create `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`."*

`evoloop-constitution` reads your `README.md`, build manifest, agent source paths, and test configuration.
It asks only for missing engineering governance decisions and creates two files:
- **`.evoloop/memory/constitution.md`:** Records your unbreakable **Core Engineering Principles**, **Operational Guardrails**, **Decision-Ready Diff Audit Gate**, and **Governance** rules. Keep it 100% about the engineering process, never about product-agent domain behavior.
- **`.evoloop/config.yaml`:** Stores paths, test commands, `budgets.max_system_prompt_words`, path lists (`mutable_paths`, `protected_paths`, `evaluator_paths`), and thresholds for `evolve` circuit breakers and approvals.

### Effect on Later Steps

- **Accurate initialization (`evoloop-init`):** Preserves your custom path boundaries, budgets, and approval settings.
- **Clean scenarios (`evoloop-scenarios`):** Enforces the split between objective deterministic checks (`grounded_any_of`, `forbidden_substrings`) and Large Language Model (LLM) judge rubrics while you define agent behavior in Yet Another Markup Language (YAML) datasets.
- **Focused triage and clean fixes (`evoloop-evaluate` and `evoloop-implement`):** Grounds every task in `tasks.md` in failing scenarios and constitutional process principles. Enforces minimum viable diffs, prompt budgets, `check_scope.py`, and `Eval:` Git trailers.
- **Safe automation (`evoloop-evolve`):** Blocks automated loops from edits to governance files, scenarios, or evaluators until you review raw `report` evidence and grant approval.

Read [The Evoloop Constitution: Engineering Process Governance Guide](./constitution.md) for the nine core principles and maintenance checklist.

---

## Step 3: Inspect the Repository and Create the Evaluation Harness (`evoloop-init`)

`evoloop-init` is strictly **non-destructive**.
It never creates or overwrites existing runtime source files (`src/**`, `AGENTS.md`, or `skills/**`).

### 3.1 Run Read-Only Project Detection

Run `scaffold_evals.py` with `--detect`:

```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --detect
```

This command prints a JavaScript Object Notation (JSON) summary of your repository (`stack`, `build_tool`, `framework`, `project_name`, `java_package`, and `system_prompt_file`).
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

## Step 5: Define Scenarios and Run the Evaluation Loop

After all offline tests pass, run the evaluation-driven optimization loop:

1. **Define agent behavior in scenarios (`evoloop-scenarios`):** Capture expected agent behavior from `AGENTS.md`, `skills/**/SKILL.md`, and production edge cases in `evals/datasets/<domain>_flows.yaml`. Validate the dataset with `validate_scenarios.py`.
2. **Run evaluations (`evoloop-evaluate`):** Run live evaluations (`--run-live-agent` for Python or `-DrunLiveAgent=true` for Java). Generate schema-validated `parsed.json` with `parse_report.py`. Triage failures into `analysis.md`, `progress.md`, and `tasks.md`, and update `evaluations/README.md`.
3. **Implement fixes (`evoloop-implement`):** Apply tasks section by section with `commit_section.py`. The script enforces scope discipline, prompt budgets, path guards, the offline test gate, and `Eval:` Git trailers.
4. **Automate iterations (`evoloop-evolve`, optional):** Run bounded loops with fresh subagents and circuit breakers. Require human approval for governance, scenario, or evaluator changes.
5. **Maintain governance (`evoloop-constitution`):** Amend `.evoloop/memory/constitution.md` only when engineering process standards, prompt budgets, or approval gates change. For new tools or agent policies, update `skills/**/SKILL.md`, `AGENTS.md`, and `evals/datasets/` instead.
