# Evoloop: Evaluation and Self-Evolution Skills for Agentic Flows

**Evoloop** is a cross-agent skill bundle in `.agents/skills/`.
It automates evaluation-driven development of agentic flows across **two user journeys**:

```text
1. New Agent (Greenfield):
   evoloop-new (scaffolds default constitution) -> evoloop-constitution (review and adapt) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)

2. Existing Agent Repository (Brownfield):
   evoloop-constitution (set process governance) -> evoloop-init (keep runtime code) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)
```

Evoloop implements a repeatable six-step workflow: evaluate, analyze, compare progress, propose tasks, implement traceable commits, and evaluate again.
The workflow comes from the methodology in [contrib/evaluations/HOWTO.md](./contrib/evaluations/HOWTO.md) and [contrib/project-analysis.md](./contrib/project-analysis.md).
Evoloop supports **Python** (`uv` with `pytest`) and **Java** (Maven or Gradle with JUnit 5).

---

## Included Skills (`.agents/skills/`)

Always interact with Evoloop through its skills in your coding agent:

| Skill | Journey | Purpose |
| :--- | :--- | :--- |
| **`evoloop-new`** | Greenfield | Creates a minimal runnable agent application in an empty directory. Supports Python (`deepagents` or `custom`) and Java (`custom`, `micronaut`, `spring-ai`, or `langchain4j`). Generates the client interface, default checkpointer, compact `SYSTEM_PROMPT`, `README.md`, `AGENTS.md`, `skills/<domain>/SKILL.md` with starter behavioral rules, a default `.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, a wired evaluation harness, starter scenarios, and offline tests. |
| **`evoloop-constitution`** | Both | Creates or adapts `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`. Defines engineering process governance, testable boundaries, prompt budgets, protected paths, and approval gates. Run this skill first in a brownfield repository. Run it after `evoloop-new` to review and adapt the default process constitution. |
| **`evoloop-init`** | Brownfield | Inspects an existing repository and keeps all runtime code intact. Saves the detected or selected stack (`python` or `java`) in `.evoloop/config.yaml`. Generates only the evaluation harness, adapter stubs, starter dataset, and `evaluations/README.md`. |
| **`evoloop-scenarios`** | Both | Defines expected agent behavior in Yet Another Markup Language (YAML) scenarios under `evals/datasets/`. Validates factual tokens, `turn_assertions`, and anti-hallucination rules. |
| **`evoloop-evaluate`** | Both | Runs live and judge evaluations with `pytest`, JUnit 5, or JavaScript Object Notation (JSON). Saves raw output to `evaluations/<ts>/report` and validates `parsed.json` (v1.0). Creates `analysis.md`, `progress.md`, and `tasks.md`, and updates `evaluations/README.md`. |
| **`evoloop-implement`** | Both | Executes `tasks.md` section by section. Enforces the offline test gate and protected-path scope guards. Creates atomic commits with `Eval: evaluations/<ts>/analysis.md` trailers. |
| **`evoloop-evolve`** | Both | Orchestrates a bounded optimization loop with a fresh subagent per phase. Enforces circuit breakers for maximum iterations, regressions, oscillations, and judge-only audits. Requires human approval before any change to scenarios, evaluators, or governance files. |

---

## Why the Constitution Matters

Two files in `.evoloop/` govern the engineering process in every Evoloop project:
- **`.evoloop/memory/constitution.md`** defines unbreakable engineering process rules for humans and coding agents.
- **`.evoloop/config.yaml`** enforces budgets, path guards, commands, and circuit breakers across Evoloop skills.

`.evoloop/memory/constitution.md` is strictly about the **engineering process** (scope discipline, testable boundaries, prompt hygiene, evaluation integrity, offline gates, commit traceability, and writing style).
It never stores product-agent domain behavior.
Scenario definitions (`evals/datasets/`) define expected agent behavior, while `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/<domain>/SKILL.md` implement it.
`evoloop-new` scaffolds a default constitution in `.evoloop/memory/constitution.md`, and developers should review and adapt it to their team needs.

Every downstream skill loads the constitution first:

- **Sharp scenarios (`evoloop-scenarios`):** Enforces the split between deterministic factual checks (`grounded_any_of`, `forbidden_substrings`) and semantic Large Language Model (LLM) judge rubrics.
- **Compact prompts and agent memory (`evoloop-new` and `evoloop-implement`):** Enforces `budgets.max_system_prompt_words` and requires rule consolidation instead of duplicate patches. Keeps `SYSTEM_PROMPT`, `AGENTS.md`, and `SKILL.md` concise and consistent.
- **Disciplined triage and traceable fixes (`evoloop-evaluate` and `evoloop-implement`):** Every task in `tasks.md` cites applicable constitutional principles and confirms zero violations. `evoloop-implement` enforces protected paths, offline test gates, and `Eval:` Git trailers.
- **Safe autonomous loops (`evoloop-evolve`):** The `.evolve-lock` file and circuit breakers require human approval for edits to governance files, scenarios, or evaluators. These controls prevent reward hacking, where an agent weakens tests to raise pass rates.

Read [The Evoloop Constitution: Engineering Process Governance Guide](./docs/guides/constitution.md) for the core principles, quality gates, and adaptation workflow.

---

## Start Guides

Choose the guide that matches your repository:

- [Install and Run the Evoloop CLI](./cli/README.md): Install `evoloop-cli` and run `evoloop init` to copy or update every Evoloop skill in `.agents/skills/`.
- [The Evoloop Constitution: Engineering Process Governance Guide](./docs/guides/constitution.md): Learn how `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` govern the development process.
- [Create a New Agent from Scratch (Greenfield)](./docs/guides/new-agent-howto.md): Start from an empty directory with `evoloop-new` for Python or Java. Review the default constitution, define scenarios, and run the evaluation loop.
- [Adopt Evoloop in an Existing Agent (Brownfield)](./docs/guides/existing-agent-howto.md): Create engineering governance with `evoloop-constitution`, then add the evaluation harness with `evoloop-init` without changes to runtime code.
- [Run the Self-Healing Loop (`evoloop-evolve`)](./docs/guides/evolve-howto.md): Define agent behavior in scenarios and evolve your agent to a 100% pass rate safely.
- [Multi-Language Support and New Stacks](./docs/guides/adding-language-support.md): Learn about native Python and Java support, the `parsed.json` v1.0 schema, and how contributors add new stacks.

---

## Quick Start

Evoloop is domain-agnostic and does not depend on any example agent.
Install or update `.agents/skills/evoloop-*` in your target repository with [`evoloop-cli`](./cli/README.md):

```bash
uv tool install evoloop-cli
evoloop init my-billing-agent
```

Then ask your coding agent to run the skills for your journey:

- **Greenfield (empty directory):**
  > *"Use `evoloop-new` to create a Python (`deepagents`) or Java (`micronaut`) billing agent with tools `get_account` and `list_invoices`."*
  > *"Use `evoloop-constitution` to review and adapt `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`."*
- **Brownfield (existing repository):**
  > *"Use `evoloop-constitution` to establish `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` for this repository."*
  > *"Use `evoloop-init` to detect our stack and scaffold the evaluation harness without modifying runtime code."*
- **Ongoing evaluation loop (both):**
  > *"Use `evoloop-scenarios` to define and validate billing scenarios in `evals/datasets/billing_flows.yaml`."*
  > *"Run `evoloop-evolve` for up to 4 iterations to reach a 100% pass rate."*

---

## Reference Example (`contrib/`)

The [`contrib/`](./contrib) directory contains historical reference material from the workflow that inspired Evoloop.
None of the skills depend on `contrib/`.

- [`contrib/project-analysis.md`](./contrib/project-analysis.md): Historical design notes, safeguard rationale, and lessons from earlier runs.
- [`contrib/evaluations/`](./contrib/evaluations): A 10-run optimization campaign from a separate Weather Agent project (`5/10` to `10/10` scenarios, `49/60` to `60/60` checks). It shows the artifact layout (`report`, `analysis.md`, `progress.md`, `tasks.md`, and `evaluations/README.md`) and the playbook in [`HOWTO.md`](./contrib/evaluations/HOWTO.md).

---

## Run the Evoloop Repository Test Suite

Contributors developing Evoloop itself can run the repository unit tests with `pytest`:

```bash
uv run --with pytest --with pyyaml pytest tests/test_evoloop_scripts.py
```
