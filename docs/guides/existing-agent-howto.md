# Adopt Evoloop in an Existing Agent (Brownfield)

Use this guide to add **`evoloop`** to an **existing** Python or Java agent repository without changes to runtime code:

```text
Existing repository -> evoloop-constitution -> evoloop-init (detect and create evals only) -> Connect adapter -> Run the Self-Healing Loop
```

- If you start from an empty directory, read [Create a New Agent from Scratch (Greenfield)](./new-agent-howto.md) instead.
- To learn how the constitution governs the engineering process, read [The Evoloop Constitution: Engineering Process Governance Guide](./constitution.md).

---

## Prerequisites

Verify that you have these tools before you start:

- An existing agent repository:
  - **Python:** `pyproject.toml` and [uv](https://docs.astral.sh/uv/) with Python 3.11 or newer.
  - **Java:** `pom.xml` (Maven) or `build.gradle*` (Gradle), Java Development Kit (JDK) 17 or newer, and [uv](https://docs.astral.sh/uv/) to run Evoloop skills.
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

When you create these files first, `evoloop-init` preserves your custom path boundaries, budgets, and approval settings automatically.
Read [The Evoloop Constitution: Engineering Process Governance Guide](./constitution.md) for the ten core principles and maintenance checklist.

---

## Step 3: Inspect the Repository and Create the Evaluation Harness (`evoloop-init`)

`evoloop-init` is strictly **non-destructive**.
It never creates or overwrites existing runtime source files (`src/**`, `AGENTS.md`, or `skills/**`).

Ask your coding agent to run **`evoloop-init`**:

> *"Use `evoloop-init` to inspect this repository, confirm our stack and domain, and scaffold only the evaluation harness without modifying runtime code."*

`evoloop-init` performs these steps interactively:
1. Inspects your repository in read-only mode to detect `stack` (`python` or `java`), `build_tool` (`uv`, `maven`, or `gradle`), `framework`, `project_name`, `java_package`, and `system_prompt_file`.
2. Confirms the detected settings and your short `snake_case` domain name (for example, `billing` or `support`). You can override any detected value (such as `deepagents`, `custom`, `spring-ai`, `langchain4j`, or `micronaut`).
3. Previews or generates only the evaluation harness files, skipping any file that already exists unless you explicitly request an overwrite.

### Files Created and Files Preserved

- **Preserved files:** All existing runtime code (`src/**`), existing `AGENTS.md`, existing `skills/**`, and existing `[project]` dependencies stay unchanged.
- **Saved configuration:** `.evoloop/config.yaml` stores `project.stack`, `project.build_tool`, `project.report_format`, `paths`, `commands`, and `governance`.
- **Python files created:** `evals/` (`adapter.py`, optional `deepagents_adapter.py`, `harness.py`, `fakes.py`, `evaluators/`), `evals/datasets/<domain>_flows.yaml`, `tests/conftest.py`, `tests/test_eval_framework.py`, `tests/test_agentic_flows.py`, and `evaluations/README.md`. If `[dependency-groups].eval` or `[tool.pytest.ini_options]` is missing from `pyproject.toml`, `evoloop-init` appends it.
- **Java files created:** `src/test/java/<pkg>/evals/` (`FlowRunResult.java`, `AgentAdapter.java`, `DeterministicEvaluators.java`, `LlmJudgeEvaluators.java`, `EvalFrameworkTest.java`, `AgenticFlowEvalTest.java`), `evals/datasets/<domain>_flows.yaml`, and `evaluations/README.md`.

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
2. **In `src/test/java/<pkg>/evals/AgenticFlowEvalTest.java` and `LlmJudgeEvaluators.java`:**
   - Set `DOMAIN_TOOLS` to the tool names that your agent exposes.
   - Implement `createAdapter()` to connect your Spring AI, LangChain4j, Micronaut, ADK-Java, or custom Java agent with an injected fake client and conversation memory.
   - Customize judge prompts in `LlmJudgeEvaluators.java` if needed. Run live judge evaluations with `-DrunLiveAgent=true -DrunJudge=true`.
3. **Run the offline test gate:**
   ```bash
   mvn test
   # Or for Gradle:
   ./gradlew test
   ```

Commit your `.evoloop/` configuration and your new evaluation harness.

---

## Next Step: Run the Self-Healing Loop

Your repository now has engineering governance files, a connected evaluation harness, passing offline tests, and a clean Git history.

Continue with [Run the Self-Healing Loop (`evoloop-evolve`)](./evolve-howto.md).
That guide covers scenario definitions (`evoloop-scenarios`), live evaluations (`evoloop-evaluate`), traceable fixes (`evoloop-implement`), and automated loops (`evoloop-evolve`).
