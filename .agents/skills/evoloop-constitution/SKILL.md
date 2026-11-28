---
name: evoloop-constitution
description: Establish project-wide agent invariants, prompt hygiene budgets, protected evaluation paths, and self-evolving approval boundaries in `.evoloop/constitution.md` and `.evoloop/config.yaml`. Use before initializing or running evaluation-driven agent optimization loops.
---

# Evoloop Constitution

Establish the binding governance rules for an agentic project before running evaluation or self-evolving loops. This skill creates two durable, versioned artifacts:

- `.evoloop/constitution.md` — human- and agent-readable domain invariants, prompt hygiene rules, and evaluation integrity guarantees.
- `.evoloop/config.yaml` — machine-readable paths, test commands, prompt budgets, protected paths, and circuit-breaker / approval settings consumed by all `evoloop-*` scripts.

> **Journey note:** For **existing agents (brownfield)**, run `evoloop-constitution` first, followed by `evoloop-init`. For **brand-new agents from an empty folder (greenfield)**, `evoloop-new` generates `.evoloop/constitution.md` and `.evoloop/config.yaml` automatically as part of project creation — you can still re-run `evoloop-constitution` later to refine invariants or budgets.

## Workflow

### Step 1: Inspect the Target Project
Read existing project documentation and code to avoid asking redundant questions:
- `AGENTS.md`, `README.md`, `pyproject.toml`, `skills/**/SKILL.md`
- Existing agent entry point(s) (e.g., `src/**/agent*.py`) and tool definitions
- Existing `evals/`, `tests/`, or `evaluations/` directories (if any)

### Step 2: Gather Missing Governance Decisions
If any of the following cannot be inferred from the repo, ask the user concisely:
1. **Domain Invariants:** What must the agent *always* or *never* do? (e.g., never hallucinate tool outputs, never manually convert units, always ask for clarification on vague inputs, strict scope boundaries).
2. **Eager vs. Progressive Context:** Which invariants must stay in `system_prompt` (high-attention eager context) vs. `AGENTS.md` / `SKILL.md`?
3. **Prompt Budget:** Target word ceiling for `system_prompt` (default: `120` words) to prevent `NEVER`-clause bloat.
4. **Approval Boundary in Evolve Mode:** Default is pausing for human approval on **both** `Scenario Fixes` (`evals/datasets/**`) and `Evaluator/Judge` changes (`evals/evaluators/**`). Confirm whether to keep this default.
5. **Judge Model:** Recommend configuring a separate, stronger `EVAL_JUDGE_MODEL` (via env var) when using a small local model for the agent under test.

### Step 3: Write `.evoloop/constitution.md` and `.evoloop/config.yaml`
Use the templates in `templates/constitution.md` and `templates/config.yaml` as the structural baseline:
- Replace all `<placeholder>` tokens with concrete project values.
- Ensure every path in `.evoloop/config.yaml` (`dataset_path`, `agent_module`, `mutable_paths`, `protected_paths`, `evaluator_paths`) matches the repository layout.
- Preserve the **Non-Negotiable Evaluation Integrity Rules** (immutable scenarios during evolve mode, no reward hacking, mandatory offline unit-test gate, refactor-over-append prompt discipline).

### Step 4: Verify
- Confirm `.evoloop/constitution.md` has no unresolved placeholders.
- Confirm `.evoloop/config.yaml` parses cleanly as valid YAML.
- Summarize the key invariants, budgets, and protected paths for the user, and point to `evoloop-init` as the next step.
