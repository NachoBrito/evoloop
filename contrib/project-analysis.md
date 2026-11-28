# Agentic Flow Evaluation Kit — Design Plan & Analysis

This document captures the architectural plan, safeguard design, trade-offs, and implementation roadmap for a reusable **Spec Kit–inspired skill suite** (`evoloop-*`) to automate evaluation-driven agentic flow development. It is grounded in the codebase and the 10-run optimization campaign documented in [HOWTO.md](./HOWTO.md) and [README.md](./README.md) (which took the Weather Agent from **5/10 (50%) → 10/10 (100%)**).

---

## 1. Proposed Kit Architecture

Mirroring GitHub's Spec Kit, the kit is structured around **durable, versioned artifacts** on disk and **small, composable skills**, each with a single responsibility and clear inputs/outputs.

### Packaging

Package the kit as an **Antigravity Plugin** (or `.agents/skills/` bundle) containing:

- `skills/evoloop-*/SKILL.md` — the 6 workflow skills
- `skills/evoloop-*/templates/` — templates for harness code, YAML scenarios, and Markdown reports
- `skills/evoloop-*/scripts/` — deterministic Python helper scripts (schema validator, git-diff scope guard, pytest output parser, index updater) so the LLM does not rely on fragile text parsing or prompt-only self-policing

### Artifact Layout in Target Projects

```text
.evoloop/
  constitution.md              # Project-wide agent & evaluation governance rules
  config.yaml                  # Paths, test commands, prompt budgets, protected paths
evals/
  harness.py                   # Agent runner + middleware filtering + FlowRunResult
  fakes.py                     # Deterministic fake clients / fault injection
  datasets/
    <domain>_flows.yaml        # Standardized scenario definitions
  evaluators/
    deterministic.py           # trajectory_match, tool_policy, efficiency_budget, groundedness
    llm_judge.py               # trajectory_quality, response_quality
  run_phoenix_experiment.py    # Optional Arize Phoenix experiment runner
tests/
  conftest.py                  # --run-live-agent, --run-judge flags
  test_eval_framework.py       # Offline unit tests for harness & evaluators
  test_agentic_flows.py        # Parametrized live flow suite
evaluations/
  README.md                    # Chronological run index
  <YYYY-MM-DD_HH-MM-SS>/
    report                     # Unmodified raw pytest stdout
    analysis.md                # Metrics + 4-bucket root-cause triage
    progress.md                # Diff vs. previous run + per-commit impact
    tasks.md                   # Grouped checklist (Harness/Code | Skill | Scenario)
```

---

## 2. Skill-by-Skill Design

| Skill | Spec Kit Analog | Purpose & Key Mechanics |
| :--- | :--- | :--- |
| **`evoloop-constitution`** | `/speckit.constitution` | Interviews the user (or inspects `AGENTS.md` / `README.md`) to generate `.evoloop/constitution.md`. Encodes **domain invariants** (e.g., never hallucinate tool outputs, scope boundaries), **prompt hygiene rules** (compact system prompt budget, no ambiguous "either/or" rules), and **evaluation integrity rules** (scenarios are immutable during automated evolution; never weaken assertions to mask agent bugs). |
| **`evoloop-init`** | `/speckit.init` | Verifies `uv` and `pyproject.toml`, adds `[dependency-groups].eval` dependencies and `[tool.pytest.ini_options]`, and scaffolds `evals/`, `tests/`, and `evaluations/README.md` from templates. Separates **generic core** (trajectory slicing, deterministic evaluators, judge scaffolding, pytest flags) from **domain adapters** (agent factory hook, `DOMAIN_TOOLS`, fake client protocol, arg normalizers, judge persona). Runs `uv sync --group eval && uv run pytest` to verify offline tests pass immediately. |
| **`evoloop-scenarios`** | `/speckit.specify` | Translates user requirements, edge cases, and rules from `AGENTS.md` into standardized YAML scenarios under `evals/datasets/`. Enforces lessons from Runs 1–10 automatically: factual tokens only in `grounded_any_of` (no brittle synonym lists), `forbidden_substrings` for anti-hallucination, `turn_assertions` for multi-turn flows, and deterministic `rubric_criteria`. Runs a **schema validation script** and verifies referenced tools/fixtures exist in `fakes.py`. |
| **`evoloop-evaluate`** | *(new)* | Runs `uv run pytest tests/test_agentic_flows.py --run-live-agent [--run-judge]`, captures raw stdout to `evaluations/<ts>/report`, and produces: (1) `analysis.md` with structured metrics and **4-bucket triage** (Agent/Harness Code, Evaluator/Judge Bug, Skill/Memory Gap, Scenario Issue), (2) `progress.md` diffing against the prior run and grading each commit since the previous `HEAD`, (3) `tasks.md` strictly grouped into **Harness/Code Changes**, **Skill/Memory Changes**, and **Scenario Fixes**, and (4) an updated row in `evaluations/README.md`. |
| **`evoloop-implement`** | `/speckit.implement` | Reads the latest (or specified) `evaluations/<ts>/tasks.md`, applies changes group-by-group, adds/updates offline unit tests in `tests/test_eval_framework.py` for any harness/evaluator change, runs `uv run pytest` (offline gate), makes **one atomic commit per group** with trailer `Eval: evaluations/<ts>/analysis.md`, and checks off `[x]` items in `tasks.md`. |
| **`evoloop-evolve`** | *(new)* | Orchestrates the iterative loop: `evaluate` → check stop/approval gates → `implement` → re-`evaluate`, bounded by strict safeguards (detailed in Section 3). |

---

## 3. Safeguards for Self-Evolving Mode (`evoloop-evolve`)

Relying solely on prompt instructions ("do not edit scenarios") is insufficient—LLMs under optimization pressure can rationalize weakening tests (*reward hacking*). Effective governance requires **defense-in-depth**: constitutional rules, deterministic scripts/hooks, and state-machine circuit breakers.

### A. Preventing the Loop from Derailing

1. **Constitution as a Binding Pre-Flight & Review Gate**
   - Every proposed task in `tasks.md` must cite which constitutional invariant it upholds and confirm it violates none.
   - Encode quantitative budgets in `.evoloop/constitution.md`, directly informed by Runs 7–8:
     - **Prompt size budget:** e.g., `system_prompt` must stay under a target word/token ceiling (prevents Run 7's `NEVER`-clause bloat).
     - **Refactor-over-append rule:** require consolidating duplicate rules instead of appending patches.
     - **Mandatory offline test gate:** `uv run pytest` must pass before any commit or subsequent live evaluation.

2. **Hard Circuit Breakers (State Machine Controls)**
   - **Max iterations (`--max-iterations`, default 3–5):** Prevents runaway loops (each full live+judge run takes ~7–10 minutes on local LLMs).
   - **Regression / Non-Improvement Stop:** Track `(scenarios_passed, checks_passed)` across iterations. If a run regresses below the best-so-far *and* the next iteration fails to recover, **stop and report** (optionally offering `git revert` to the best commit).
   - **Oscillation / Thrash Detection:** If the same scenario flips `PASS → FAIL → PASS → FAIL` across consecutive runs, or the same file is edited 3 times for the same failing check, halt—this signals model flakiness or a prompt-vs-rule trade-off requiring human judgment.
   - **Judge-vs-Deterministic Disagreement Flag:** If deterministic checks are 100% green and only an LLM judge fails, prioritize auditing the judge input formatter (as in Run 9) rather than mutating the agent prompt blindly.

### B. Preventing Silent Scenario Tweaking (Anti–Reward Hacking)

Enforce scenario immutability mechanically rather than via instructions alone:

1. **Path Classification in `.evoloop/config.yaml` / `.evoloop/constitution.md`:**
   - `mutable_paths`: `src/**`, `skills/**`, `AGENTS.md`, `evals/evaluators/**`, `evals/harness.py`
   - `protected_paths`: `evals/datasets/**` (and optionally `tests/test_agentic_flows.py` assertion logic)
2. **Deterministic Guard Script / Git Hook:**
   - Before `evoloop-implement` commits in `evolve` mode, run a bundled script (e.g., `scripts/check_scope.py`) that inspects `git diff --cached --name-only` (and the working tree) against `protected_paths`.
   - If any protected path is modified without an explicit `--allow-scenario-edits` flag (only passed after explicit user approval), the script exits non-zero and blocks the commit.
   - *(Optional, in Antigravity)* A `PreToolUse` hook can block `edit_file` / `write_file` on `evals/datasets/**` whenever a `.evoloop/.evolve-lock` file is active.
3. **Evaluator Hardening Guard:**
   - An agent blocked from editing `evals/datasets/*.yaml` could instead weaken `evals/evaluators/deterministic.py` or `evals/evaluators/llm_judge.py`.
   - Mitigation: Require an offline unit test in `tests/test_eval_framework.py` proving a concrete evaluator bug (e.g., empty response handling, turn-boundary miscount), and optionally require human approval for evaluator edits in `evolve` mode as well.

### C. Stopping for Human Approval on Scenario Issues

When `evoloop-evaluate` produces `tasks.md`:

1. If **Section 3 (Scenario Fixes)** contains any active `- [ ]` task:
   - `evoloop-evolve` **halts immediately** before applying Section 3 (configurable: either halt before *all* tasks in that iteration, or execute safe Code/Skill tasks first and pause before Scenario Fixes).
   - It presents a structured approval request to the user:
     - Which scenario and evaluator failed
     - Evidence from `report` demonstrating why it is a scenario defect (e.g., brittle synonym list, contradiction with `AGENTS.md`) rather than an agent bug
     - The exact proposed YAML diff
   - Only after explicit user approval does it apply the scenario edit, commit it separately (`test(evals): ...` with `Eval:` trailer), and resume the loop.

---

## 4. Pros, Cons, and Key Challenges

### Pros

- **Turns tacit craft into a repeatable system:** Codifies the discipline that took this repository from 50% → 100% (4-bucket triage, per-section traceable commits, offline unit-test gates, progressive-disclosure verification).
- **Full auditability:** Every prompt, skill, or harness change traces back to a specific `evaluations/<ts>/analysis.md` and raw `report` via git trailers.
- **High leverage on new agent projects:** `evoloop-init` + `evoloop-scenarios` eliminates boilerplate when bootstrapping a new agentic flow.
- **Safe autonomy:** The constitution + protected-path guard allows hands-off execution during routine code/skill iterations without risking silently weakened assertions.

### Cons

- **Maintenance surface:** Keeping `init` templates compatible with evolving upstream APIs (`deepagents`, `langchain`, `agentevals`, `arize-phoenix-evals`, `pytest-asyncio`) requires ongoing care.
- **Process overhead for tiny prototypes:** Full analysis + progress + tasks + grouped commits per cycle can feel heavy during early exploratory prototyping before an agent's tool surface stabilizes.
- **Slow feedback loops with local LLMs:** Running 10 scenarios with `--run-judge` took ~7–10 minutes per run in this project; a 5-iteration `evolve` loop takes ~40–50 minutes. Supporting targeted inner-loop runs (`-k <case_id>`) before full-suite verification will be important.

### Key Engineering Challenges

1. **Generic vs. Framework-Specific `evoloop-init`:**
   - The current [evals/harness.py](../evals/harness.py) is tightly coupled to `deepagents` / LangChain messages (`AIMessage`, `HumanMessage`, `ToolMessage`, `agent.ainvoke(..., config={"configurable": {"thread_id": ...}})`).
   - *Decision needed:* Target LangChain/`deepagents` first with a clean adapter boundary, or build a framework-agnostic adapter interface from day one.
2. **LLM Non-Determinism & Flakiness:**
   - Local 4B–8B models can pass a scenario on Run N and fail on Run N+1 with zero code changes, causing `evoloop-evolve` to chase ghost failures and overfit prompts.
   - *Mitigation:* Support `pass@k` or a single targeted re-run of newly failing cases before diagnosing.
3. **LLM-as-a-Judge Self-Bias & Reliability:**
   - Using the same small local model as both agent and judge (the default fallback in [evals/evaluators/llm_judge.py](../evals/evaluators/llm_judge.py)) can yield noisy verdicts. `evoloop-constitution` and `evoloop-init` should recommend a separate, stronger `EVAL_JUDGE_MODEL` when available.
4. **Context Window Rot in Long `evolve` Loops:**
   - Running 4–5 full cycles in one conversation fills the context window with raw pytest logs.
   - *Mitigation:* Read structured summaries (`analysis.md`, `progress.md`, `tasks.md`) rather than keeping full `report` logs in memory, or dispatch each iteration to a fresh subagent.
5. **Distinguishing "Evaluator Bug" from "Reward Hacking":**
   - Fixing `_format_trajectory()` in Run 9 was a legitimate evaluator fix, whereas loosening a check to make a failing agent pass is reward hacking. Setting a clear approval boundary for `evals/evaluators/**` is critical.

---

## 5. Suggested Phased Implementation Plan

1. **Phase 1 — Kit Spec & Schemas**
   - Define `.evoloop/constitution.md` template, `.evoloop/config.yaml`, the formal scenario YAML schema, and Markdown templates for `analysis.md`, `progress.md`, and `tasks.md`.
2. **Phase 2 — Core Authoring Skills (`constitution`, `init`, `scenarios`)**
   - Extract the generic evaluation machinery from [evals/](../evals) and [tests/](../tests) into reusable templates + domain adapter stubs.
   - Build the scenario schema validation script.
3. **Phase 3 — Evaluation & Execution Skills (`evaluate`, `implement`)**
   - Build deterministic helper scripts (pytest report parser, `evaluations/README.md` updater, git-trailer commit helper, protected-path diff guard).
   - Author `evoloop-evaluate` and `evoloop-implement`.
4. **Phase 4 — Self-Evolving Mode (`evolve`)**
   - Implement the bounded loop with constitution checks, protected-path lock/guard, regression & oscillation circuit breakers, and mandatory human-approval pause for Scenario Fixes (and optionally Evaluator changes).
5. **Phase 5 — Package & Dogfood**
   - Package as a plugin (or standalone repo) and validate end-to-end by initializing a fresh minimal agent project from scratch and running the full loop.

---

## 6. Open Design Decisions

Before starting implementation, align on these four choices:

1. **Repository placement:** Inside this repo (e.g., `kit/` or `.agents/skills/`) vs. a standalone reusable Antigravity plugin repository?
2. **Target framework for `evoloop-init`:** Default to `deepagents`/LangGraph (matching this repo) with an adapter pattern for other frameworks later, or keep the harness framework-agnostic from day one?
3. **Approval boundary in `evoloop-evolve`:** Pause for human approval **only** on `Scenario Fixes`, or also on `Evaluator/Judge` changes?
4. **Execution model for `evoloop-evolve`:** Single conversation loop vs. dispatching each iteration (`evaluate` / `implement`) to a fresh subagent to avoid context-window bloat?
