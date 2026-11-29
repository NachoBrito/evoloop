# The Evoloop Constitution: Engineering Process Governance Guide

The **constitution** consists of `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`.
It defines the unbreakable engineering process rules that govern every stage of an Evoloop project.

Without clear engineering governance, evaluation-driven development degrades into ad-hoc patches:
- Diffs mix unrelated refactors with evaluation fixes.
- `SYSTEM_PROMPT` grows with contradictory `NEVER` clauses.
- Scenarios rely on fragile phrasing checks.
- Automated loops risk reward hacking, where an agent weakens tests to raise pass rates.

A clear constitution prevents all four failures.
It turns engineering discipline into explicit, verifiable rules enforced across every Evoloop skill.

---

## 1. Strict Separation: Engineering Process Against Agent Behavior

Evoloop separates **how developers and coding agents build software** from **what the product agent does at runtime**:

| Concern | Files | Owner and Cadence |
| :--- | :--- | :--- |
| **Engineering Process Governance** | `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | Defines unbreakable engineering rules (scope discipline, testable boundaries, prompt hygiene, evaluation integrity, offline test gates, commit traceability, and writing style). Set once at project setup and amended rarely. |
| **Expected Agent Behavior** | `evals/datasets/<domain>_flows.yaml` | Defines concrete single-turn and multi-turn behavior for tools, input validation, error recovery, edge cases, and scope boundaries. Evolves whenever you add capabilities or change policies. |
| **Runtime Agent Implementation** | `src/**`, `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/<domain>/SKILL.md` | Implements the behavior defined by scenarios while obeying constitutional engineering rules. Edited during `evoloop-implement` and `evoloop-evolve`. |

Keep `.evoloop/memory/constitution.md` **100% about the engineering process**.
Never document product-agent domain rules (for example, tool pairings, supported units, or refusal policies) inside `.evoloop/memory/constitution.md`.
Place agent behavioral rules in `skills/<domain>/SKILL.md` and `AGENTS.md`, and define testable behavior in `evals/datasets/`.

---

## 2. Files in `.evoloop/`

`evoloop-constitution` and `evoloop-new` create and maintain two version-controlled files:

| File | Audience | Role |
| :--- | :--- | :--- |
| **`.evoloop/memory/constitution.md`** | Humans and coding agents | Defines the ten **Core Principles**, **Operational Guardrails**, **Decision-Ready Diff Audit Gate**, and **Governance** rules (precedence, amendments, semantic versioning, and compliance). |
| **`.evoloop/config.yaml`** | Humans and Evoloop skills | Enforces process governance automatically. Stores the stack, commands, `budgets.max_system_prompt_words`, path lists (`mutable_paths`, `protected_paths`, `evaluator_paths`), and thresholds for `evolve` circuit breakers and approvals. |

### The Ten Default Core Principles

`evoloop-new` scaffolds `.evoloop/memory/constitution.md` with a **default engineering process definition** containing ten agentic-flow principles:

1. **Evals Before Features and Anti-Reward-Hacking (Priority 1):** Ship every prompt, tool, or flow with a failing-then-passing scenario. Keep governance files and scenarios immutable during automated evolution, and require evidence, offline regression proof, and human approval for protected or evaluator edits.
2. **Strict Scope Discipline and Ambiguity Halts Execution (Priority 1):** Implement only what the active task or user request requires. Stop and ask up to three clarifying questions instead of guessing missing contracts or inventing silent fallbacks.
3. **Authority Proportional to Blast Radius and Eval Coverage (Priority 1):** Scale tool permissions with verified evaluation coverage. Require deterministic fakes for write tools, and gate destructive actions behind revertibility, human confirmation, or pre-approval tokens.
4. **Deterministic First, Probabilistic Where Necessary:** Keep parsing, validation, formatting, retrieval, and structured routing in deterministic code. Put only objective tokens in `grounded_any_of`, and grade tone and open-ended phrasing with an independent, stronger `EVAL_JUDGE_MODEL`.
5. **Context, Prompt, and Attention Budget:** Enforce `max_system_prompt_words` and justify every context token. Preserve cache-friendly prefix ordering, consolidate rules, delete ineffective instructions, check `skill_loaded`, and write one concrete action per edge case.
6. **Tools as Typed, Injectable Contracts:** Define every tool with a typed schema, side-effect profile, error taxonomy, and prompt-grade description. Inject external clients behind explicit interfaces and enable multi-turn conversation memory by default.
7. **Transparent, Deletable Agent Flows:** Keep prompts, tools, and orchestration small enough to delete and rewrite cleanly. Reject opaque framework wrappers that hide prompts or tool schemas.
8. **Per-Turn Observability and Replayable Traces:** Record structured per-turn telemetry (model ID, prompt version, tool calls, errors, tokens, latency, `skill_loaded`, and scenario ID) so any failing turn replays against local fixtures.
9. **Pinned Models, Fast Offline Gates, and Discoverable Commands:** Pin agent and judge model versions to prevent silent drift. Store uniform local and CI commands in `.evoloop/config.yaml`, pass the fast offline fixture suite (`<= 30` seconds target) before every commit, and add an offline regression test for every bug fix.
10. **Traceable Atomic Commits and Fast Rollback:** Commit each task section separately with an `Eval:` Git trailer so regressed prompts roll back in one commit.

Each principle includes a **Rationale**, explicit **Rule** items, and concise **How To Apply** examples (*Violation* and *Compliant*).
The constitution also defines **Operational Guardrails** (Anti-Gold-Plating Mandate, Escalation Protocol, and Technical Writing Standard referencing `.agents/skills/evoloop-constitution/references/writing-guide.md`), an 11-point **Decision-Ready Diff Audit Gate**, and **Governance** rules (Precedence Hierarchy, Amendment Procedure, and Semantic Versioning).

---

## 3. Review and Adapt the Default Constitution

`evoloop-new` creates `.evoloop/memory/constitution.md` automatically so greenfield projects have strong engineering guardrails on Day 1.
Treat this generated file as a starting point, not a rigid template.
Review `.evoloop/memory/constitution.md` with your team and run **`evoloop-constitution`** to adapt it to your engineering standards:

- Add stack or architecture rules (for example, static analysis checks, coverage minimums, or dependency policies).
- Adjust `budgets.max_system_prompt_words` or `budgets.default_max_tool_calls` in `.evoloop/config.yaml`.
- Confirm which paths belong in `mutable_paths`, `protected_paths`, and `evaluator_paths`.
- Keep `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` inside `governance.protected_paths` so automated loops cannot rewrite their own rules.

---

## 4. Role of the Constitution Across Journeys

```text
1. New Agent (Greenfield):
   evoloop-new (scaffolds default constitution) -> evoloop-constitution (review and adapt) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)

2. Existing Agent Repository (Brownfield):
   evoloop-constitution (establish process governance) -> evoloop-init (keep runtime code) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)

3. Ongoing Feature Work (Both):
   New capability or policy -> update skills/<domain>/SKILL.md and evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)
```

- **Greenfield (`evoloop-new` to `evoloop-constitution`):**
  - `evoloop-new` scaffolds `.evoloop/memory/constitution.md` with the default process definition and adds an offline test for `budgets.max_system_prompt_words`.
  - Review `.evoloop/memory/constitution.md` and run **`evoloop-constitution`** to tailor process rules, budgets, and approval gates to your team.
- **Brownfield (`evoloop-constitution` to `evoloop-init`):**
  - Run **`evoloop-constitution`** before you generate the evaluation harness. It inspects your repository layout and creates `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` with accurate paths and approval boundaries.
  - `evoloop-init` reads `.evoloop/config.yaml` and preserves your governance settings.
- **Ongoing Feature Work:**
  - Do **not** edit `.evoloop/memory/constitution.md` when you add agent tools, skills, or domain policies. Define new agent behavior in `evals/datasets/` with `evoloop-scenarios` and implement it in `src/`, `AGENTS.md`, and `skills/<domain>/SKILL.md`.
  - Amend `.evoloop/memory/constitution.md` only when your **engineering process** changes (for example, new test gates, stricter diff rules, or updated prompt budgets).

---

## 5. Effect on the Workflow and Generated Artifacts

Every downstream skill loads `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` first:

| Stage and Skill | Effect on Workflow | Effect on Generated Artifacts |
| :--- | :--- | :--- |
| **Bootstrap** (`evoloop-new` or `evoloop-init`) | Enforces testable boundaries and prompt budgets before code or evaluations grow. | Keeps **`SYSTEM_PROMPT`**, **`AGENTS.md`**, and **`skills/<domain>/SKILL.md`** concise and consistent. Generated offline tests enforce `budgets.max_system_prompt_words`. |
| **Scenario Design** (`evoloop-scenarios`) | Enforces the deterministic-against-semantic evaluation split and writing style. | Produces clean **`evals/datasets/<domain>_flows.yaml`** with objective `grounded_any_of` tokens, anti-hallucination `forbidden_substrings`, `turn_assertions`, and unambiguous `rubric_criteria`. |
| **Evaluation and Triage** (`evoloop-evaluate`) | Enforces four-bucket root-cause triage and audit discipline. | Produces **`evaluations/<ts>/analysis.md`** and **`tasks.md`**. Every task links to the failing scenario and cites the applicable constitutional principles by number and name. |
| **Implementation** (`evoloop-implement`) | Stops scope creep, prompt bloat, silent test edits, and untraceable commits. | Keeps diffs minimal and consolidates prompt rules. Enforces protected-path and evaluator-path guards, runs the offline test gate, and attaches `Eval:` Git trailers. |
| **Autonomous Evolution** (`evoloop-evolve`) | Makes unattended multi-iteration optimization safe and reliable. | Enforces `max_iterations`, regression and oscillation circuit breakers, `JUDGE_ONLY_AUDIT` advisories, and `.evolve-lock` approval pauses. A `100%` pass rate reflects real agent capability rather than weakened tests. |

---

## 6. Checklist to Maintain Your Constitution

1. **Keep it 100% about engineering process.** Move any product-agent behavioral rule out of `.evoloop/memory/constitution.md` into `skills/<domain>/SKILL.md` and `evals/datasets/`.
2. **Make every principle verifiable in diff review.** Give each principle a clear rationale, imperative rules, and violation against compliant examples.
3. **Protect governance files mechanically.** Keep `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` in `governance.protected_paths`.
4. **Keep both approval gates enabled.** Leave `evolve.require_approval_for_scenarios: true` and `evolve.require_approval_for_evaluators: true` in `.evoloop/config.yaml` unless you document a deliberate governance amendment.
5. **Version every amendment.** Bump `Version` (`MAJOR.MINOR.PATCH`) and update `Last Amended` whenever you amend `.evoloop/memory/constitution.md`.
