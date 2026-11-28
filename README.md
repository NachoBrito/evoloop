# Evoloop: Evaluation and Self-Evolution Skills for Agentic Flows

**Evoloop** is a cross-agent skill bundle in `.agents/skills/`.
It automates evaluation-driven development of agentic flows across **two user journeys**:

```text
1. New Agent (Greenfield):
   evoloop-new (create constitution) -> evoloop-constitution (refine) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)

2. Existing Agent Repository (Brownfield):
   evoloop-constitution (write first) -> evoloop-init (keep runtime code) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)
```

Evoloop implements a repeatable six-step workflow: evaluate, analyze, compare progress, propose tasks, implement traceable commits, and evaluate again.
The workflow comes from the methodology in [contrib/evaluations/HOWTO.md](./contrib/evaluations/HOWTO.md) and [contrib/project-analysis.md](./contrib/project-analysis.md).
Evoloop supports **Python** (`uv` with `pytest`) and **Java** (Maven or Gradle with JUnit 5).

---

## Included Skills (`.agents/skills/`)

| Skill | Journey | Purpose | Deterministic Scripts |
| :--- | :--- | :--- | :--- |
| **`evoloop-new`** | Greenfield | Creates a minimal runnable agent application in an empty directory. Supports Python (`deepagents` or `custom`) and Java (`custom`, `micronaut`, `spring-ai`, or `langchain4j`). Generates the client interface, default checkpointer, compact `SYSTEM_PROMPT`, `README.md`, `AGENTS.md`, `SKILL.md`, `.evoloop/` files, evaluation harness, starter scenarios, and offline tests. | `scaffold_agent.py` |
| **`evoloop-constitution`** | Both | Creates or refines `.evoloop/constitution.md` and `.evoloop/config.yaml`. Defines domain invariants, prompt budgets, protected paths, and approval gates. Run this skill first in a brownfield repository. Run it after `evoloop-new` in a greenfield repository. | None |
| **`evoloop-init`** | Brownfield | Inspects an existing repository and keeps all runtime code intact. Saves the detected or selected stack (`python` or `java`) in `.evoloop/config.yaml`. Generates only the evaluation harness, adapter stubs, starter dataset, and `evaluations/README.md`. | `scaffold_evals.py` |
| **`evoloop-scenarios`** | Both | Writes and validates YAML (Yet Another Markup Language) scenarios in `evals/datasets/`. Checks factual tokens, `turn_assertions`, and anti-hallucination rules. | `validate_scenarios.py` |
| **`evoloop-evaluate`** | Both | Runs live and judge evaluations with `pytest`, JUnit 5, or JSON (JavaScript Object Notation). Saves raw output to `evaluations/<ts>/report` and validates `parsed.json` (v1.0). Creates `analysis.md`, `progress.md`, and `tasks.md`, and updates `evaluations/README.md`. | `parse_report.py`, `parse_pytest_report.py`, `parse_junit_report.py`, `validate_parsed_report.py`, `update_eval_index.py` |
| **`evoloop-implement`** | Both | Executes `tasks.md` section by section. Enforces the offline test gate and the scope guard for protected paths. Creates atomic commits with `Eval: evaluations/<ts>/analysis.md` trailers. | `check_scope.py`, `commit_section.py` |
| **`evoloop-evolve`** | Both | Orchestrates a bounded optimization loop with a fresh subagent per phase. Enforces circuit breakers for maximum iterations, regressions, oscillations, and judge-only audits. Requires human approval before any change to scenarios or evaluators. | `evolve_state.py` |

---

## Why the Constitution Matters

Two files in `.evoloop/` govern every Evoloop journey:
- **`.evoloop/constitution.md`** defines rules for humans and coding agents.
- **`.evoloop/config.yaml`** enforces budgets, path guards, and circuit breakers in scripts.

Every downstream skill reads the constitution first.
A clear constitution improves both the developer workflow and the generated artifacts:

- **Clearer scenarios (`evoloop-scenarios`):** Concrete, testable domain invariants map directly to balanced YAML categories. They produce objective `grounded_any_of` tokens, anti-hallucination `forbidden_substrings`, `turn_assertions`, and clear `rubric_criteria`.
- **Compact prompts and agent memory (`evoloop-new` and `evoloop-implement`):** Enforces `budgets.max_system_prompt_words` and requires rule consolidation instead of rule additions. Keeps `SYSTEM_PROMPT`, `AGENTS.md`, and `SKILL.md` short and consistent.
- **Objective triage and traceable fixes (`evoloop-evaluate` and `evoloop-implement`):** Every task in `tasks.md` cites the invariant that it upholds and confirms zero violations. `check_scope.py` and `commit_section.py` enforce path guards, offline test gates, and `Eval:` Git trailers.
- **Safe autonomous loops (`evoloop-evolve`):** The `.evolve-lock` file and circuit breakers require human approval for test edits. These controls prevent reward hacking, where an agent weakens scenarios or evaluators to raise pass rates.

Read [The Evoloop Constitution: Governance and Artifact Quality Guide](./docs/guides/constitution.md) for the three pillars, invariant examples, and artifact impact.

---

## Start Guides

Choose the guide that matches your repository:

- [Install and Run the Evoloop CLI](./cli/README.md): Install `evoloop-cli` and run `evoloop init` to copy or update every Evoloop skill in `.agents/skills/`.
- [The Evoloop Constitution: Governance and Artifact Quality Guide](./docs/guides/constitution.md): Learn how `.evoloop/constitution.md` and `.evoloop/config.yaml` govern every journey and artifact.
- [Create a New Agent from Scratch (Greenfield)](./docs/guides/new-agent-howto.md): Start from an empty directory with `evoloop-new` for Python or Java. Refine your constitution and run the evaluation loop.
- [Adopt Evoloop in an Existing Agent (Brownfield)](./docs/guides/existing-agent-howto.md): Create governance with `evoloop-constitution`, then add the evaluation harness with `evoloop-init` without changes to runtime code.
- [Multi-Language Support and New Stacks](./docs/guides/adding-language-support.md): Learn about native Python and Java support, the `parsed.json` v1.0 schema, and templates for new languages.

---

## Quick Command-Line Interface (CLI) Usage

Evoloop is domain-agnostic and does not depend on any example agent.
Install or update `.agents/skills/evoloop-*` in your target repository with [`evoloop-cli`](./cli/README.md), or copy the skill folders manually.
Read [`cli/README.md`](./cli/README.md) for installation and usage instructions.
Every helper script uses PEP 723 inline metadata and runs directly with `uv run`.

### Greenfield (Empty Directory)

Run `scaffold_agent.py` to create a new Python or Java agent application:

```bash
# Python (deepagents or custom):
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . --project-name billing-assistant --domain billing \
  --stack python --framework deepagents --tools get_account,list_invoices --git-init

# Java (maven or gradle):
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . --project-name billing-assistant --domain billing \
  --stack java --build-tool maven --java-package com.example.billing \
  --tools get_account,list_invoices --git-init
```

### Brownfield (Existing Repository)

1. Inspect the existing repository in read-only mode:
   ```bash
   uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --detect
   ```
2. Generate only the evaluation harness. This command detects the stack and build tool. It does not change runtime code:
   ```bash
   uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --domain billing
   ```
3. Validate the scenario dataset:
   ```bash
   uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
     evals/datasets/billing_flows.yaml --config .evoloop/config.yaml --harness evals/harness.py
   ```

---

## Reference Example (`contrib/`)

The [`contrib/`](./contrib) directory contains historical reference material from the workflow that inspired Evoloop.
None of the skills or scripts depend on `contrib/`.

- [`contrib/project-analysis.md`](./contrib/project-analysis.md): Architectural design notes, safeguard rationale, and lessons from earlier runs.
- [`contrib/evaluations/`](./contrib/evaluations): A 10-run optimization campaign from a separate Weather Agent project (`5/10` to `10/10` scenarios, `49/60` to `60/60` checks). It shows the artifact layout (`report`, `analysis.md`, `progress.md`, `tasks.md`, and `evaluations/README.md`) and the playbook in [`HOWTO.md`](./contrib/evaluations/HOWTO.md).

---

## Run the Evoloop Test Suite

Run the unit tests for Evoloop helper scripts and templates:

```bash
uv run --with pytest --with pyyaml pytest tests/test_evoloop_scripts.py
```
