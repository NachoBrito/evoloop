---
name: evoloop-constitution
description: Establish project-wide agent invariants, prompt hygiene budgets, protected evaluation paths, and self-evolving approval boundaries in `.evoloop/constitution.md` and `.evoloop/config.yaml`. Use before initializing or running evaluation-driven agent optimization loops.
---

# Evoloop Constitution

Establish or refine the binding governance rules for an agentic project across its entire lifecycle. This skill creates and maintains two durable, versioned artifacts:

- `.evoloop/constitution.md` — human- and agent-readable **Domain Invariants**, **Prompt & Memory Hygiene Rules**, and **Evaluation Integrity Rules**.
- `.evoloop/config.yaml` — machine-readable paths, test commands, prompt budgets, protected/evaluator path classifications, and circuit-breaker / approval settings consumed by all `evoloop-*` scripts.

> **Role in Every Journey:**
> - **Brownfield (existing repo):** Run `evoloop-constitution` **first**, before `evoloop-init`, to capture existing production invariants and exact repository paths.
> - **Greenfield (new repo):** `evoloop-new` seeds `.evoloop/constitution.md` and `.evoloop/config.yaml` automatically; run `evoloop-constitution` right after scaffolding (before expanding scenarios) to replace generic defaults with domain-specific invariants.
> - **Ongoing evolution:** Re-run `evoloop-constitution` whenever tools, policies, or edge cases change so prompts, scenarios, and evaluators evolve from a single source of truth.

## Why Constitution Quality Matters Downstream

Every downstream skill reads `.evoloop/constitution.md` and `.evoloop/config.yaml` first. Concrete, falsifiable invariants directly elevate generated artifact quality:
- **`evoloop-scenarios`:** Translates each invariant into objective `grounded_any_of` tokens, anti-hallucination `forbidden_substrings`, `turn_assertions`, and deterministic `rubric_criteria` instead of brittle synonym lists.
- **`evoloop-evaluate`:** Grounds 4-bucket root-cause triage (`analysis.md`) in explicit invariants and requires every item in `tasks.md` to cite which invariant it upholds and confirm it violates none.
- **`evoloop-implement`:** Keeps `SYSTEM_PROMPT`, `AGENTS.md`, and `SKILL.md` concise via `budgets.max_system_prompt_words` and *refactor-over-append* discipline, while `check_scope.py` and `commit_section.py` enforce protected/evaluator path guards and `Eval:` git trailers.
- **`evoloop-evolve`:** Enforces `.evolve-lock` human-approval pauses and circuit breakers so unattended loops optimize genuine agent quality rather than weakening tests (*reward hacking*).

## Writing Style Requirement

Before writing or editing any human-targeted document or code comment, read [`references/writing-guide.md`](./references/writing-guide.md). Apply its Simplified Technical English rules (active voice, simple tenses, imperative instructions, ≤ 20-word procedural and ≤ 25-word descriptive sentences, ≤ 3-word noun clusters, no Latin abbreviations, no slashes for `and`/`or`, no semicolons joining clauses, no parenthetical side thoughts, and properly placed `CAUTION` notices) to:
- `.evoloop/constitution.md`
- Comments in `.evoloop/config.yaml`
- Any other generated or edited project documentation and code comments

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
- Write **falsifiable, deterministic invariants** — avoid vague platitudes (*"be helpful"*) or ambiguous *"either X or Y"* branches; specify exact tool, refusal, or clarification behaviors so downstream scenario generation and triage stay sharp.
- Ensure every path in `.evoloop/config.yaml` (`dataset`, `system_prompt_file`, `mutable_paths`, `protected_paths`, `evaluator_paths`) matches the repository layout.
- Preserve the **Non-Negotiable Evaluation Integrity Rules** (immutable scenarios during evolve mode, no reward hacking, mandatory offline unit-test gate, refactor-over-append prompt discipline).

### Step 4: Verify
- Confirm `.evoloop/constitution.md` has no unresolved placeholders, follows `references/writing-guide.md`, and every invariant is concrete and testable.
- Confirm `.evoloop/config.yaml` parses cleanly as valid YAML and its comments follow `references/writing-guide.md`.
- Summarize the key invariants, budgets, and protected paths for the user, and point to the appropriate next step (`evoloop-init` for brownfield repos without an eval harness, or `evoloop-scenarios` when the harness is already initialized).
