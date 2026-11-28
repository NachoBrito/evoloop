# The Evoloop Constitution: Governance and Artifact Quality Guide

The **constitution** consists of `.evoloop/constitution.md` and `.evoloop/config.yaml`.
It is the single source of truth that governs every stage of an Evoloop project.

Without a clear constitution, evaluation-driven development degrades into ad-hoc prompt patches:
- `SYSTEM_PROMPT` grows with contradictory `NEVER` clauses.
- Scenarios rely on fragile phrasing checks.
- Triage guesses at root causes.
- Automated loops risk reward hacking, where an agent weakens tests to raise pass rates.

A clear constitution prevents all four failures.
It turns informal behavioral expectations into explicit, enforceable engineering contracts.

---

## 1. Files in `.evoloop/`

`evoloop-constitution` (and `evoloop-new` in greenfield projects) creates and maintains two version-controlled files:

| File | Audience | Role |
| :--- | :--- | :--- |
| **`.evoloop/constitution.md`** | Humans and coding agents | Defines binding prose rules for **Domain Invariants**, **Prompt and Memory Hygiene**, and **Evaluation Integrity**. Every `evoloop-*` skill reads this file before it writes scenarios, triages failures, or proposes fixes. |
| **`.evoloop/config.yaml`** | Scripts and humans | Enforces those rules in code. Stores the stack, commands, `budgets.max_system_prompt_words`, path lists (`mutable_paths`, `protected_paths`, `evaluator_paths`), and thresholds for `evolve` circuit breakers and approvals. |

### The Three Pillars of `.evoloop/constitution.md`

1. **Domain Invariants:** Define concrete, testable rules for what the agent must always do and must never do. Cover tool-grounded facts, input validation, error recovery, strict scope limits, and one deterministic action per edge case.
2. **Prompt and Memory Hygiene Rules:** Set a numeric word limit for `SYSTEM_PROMPT` (default `<= 120` words). Consolidate rules instead of adding duplicate patches. Verify progressive disclosure with `skill_loaded`. Pair every *"always include X"* rule with *"never invent X without a tool call"*.
3. **Evaluation Integrity and Anti-Reward-Hacking Rules:** Keep scenarios immutable during automated evolution. Require proof and a regression test for any evaluator fix. Separate deterministic checks from semantic judge checks. Require an offline test gate, `Eval:` Git trailers, and an independent judge model (`EVAL_JUDGE_MODEL`) when available.

---

## 2. Role of the Constitution Across Journeys

The constitution governs both brownfield and greenfield journeys:

```text
1. New Agent (Greenfield):
   evoloop-new (create constitution) -> evoloop-constitution (refine) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)

2. Existing Agent Repository (Brownfield):
   evoloop-constitution (write first) -> evoloop-init (keep runtime code) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)

3. Ongoing Evolution (Both):
   New requirement or edge case -> evoloop-constitution (update invariants) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)
```

- **Greenfield (`evoloop-new` to `evoloop-constitution`):**
  - `evoloop-new` creates `.evoloop/constitution.md` and `.evoloop/config.yaml` with five default invariants (or your custom `--invariant` rules). It also adds an offline unit test that enforces `budgets.max_system_prompt_words`.
  - Before you expand your scenario dataset, run **`evoloop-constitution`**. Replace generic defaults with domain-specific invariants, such as tool pairs, allowed parameter values, refusal policies, and escalation rules. Confirm prompt budgets and approval boundaries.
- **Brownfield (`evoloop-constitution` to `evoloop-init`):**
  - Run **`evoloop-constitution`** before you generate the evaluation harness. It inspects your `AGENTS.md`, `README.md`, build manifest, and agent source files. It captures real production invariants and maps `mutable_paths`, `protected_paths`, and `evaluator_paths`.
  - `evoloop-init` reads `.evoloop/config.yaml` and preserves your governance settings. It also writes stack, build tool, and command defaults.
- **Ongoing Evolution:**
  - When product requirements change, add a tool, or clarify an ambiguous policy, run `evoloop-constitution` first. Update `.evoloop/constitution.md` before you change scenarios or prompts so all downstream artifacts stay aligned.

---

## 3. Effect on the Workflow and Generated Artifacts

Every downstream skill loads `.evoloop/constitution.md` and `.evoloop/config.yaml` first.
The specificity of your constitution directly determines the quality of every generated artifact:

| Stage and Skill | Effect on Workflow | Effect on Generated Artifacts |
| :--- | :--- | :--- |
| **Bootstrap** (`evoloop-new` or `evoloop-init`) | Sets architectural boundaries and testability rules before code or evaluations grow. | Keeps **`SYSTEM_PROMPT`**, **`AGENTS.md`**, and **`skills/<domain>/SKILL.md`** concise and consistent. Generated offline tests enforce `budgets.max_system_prompt_words`. |
| **Scenario Design** (`evoloop-scenarios`) | Maps each invariant to explicit test coverage instead of ad-hoc examples. | Produces **`evals/datasets/<domain>_flows.yaml`** across all categories (`happy_path`, `input_validation`, `multi_turn`, `error_recovery`, `edge_case`, `scope_adherence`). Uses objective `grounded_any_of` tokens, anti-hallucination `forbidden_substrings`, `turn_assertions`, and clear `rubric_criteria`. |
| **Evaluation and Triage** (`evoloop-evaluate`) | Gives triage an objective standard to separate agent bugs from evaluator or scenario defects. | Classifies failures cleanly across the four buckets in **`evaluations/<ts>/analysis.md`**. Every item in **`evaluations/<ts>/tasks.md`** cites the upheld invariant, confirms zero violations, checks the prompt budget, and tags evaluator edits with `[REQUIRES APPROVAL: EVALUATOR]`. |
| **Implementation** (`evoloop-implement`) | Stops blind prompt additions, silent test edits, and untraceable changes. | Refactors and consolidates code and prompts instead of adding duplicate `NEVER` clauses. **`check_scope.py`** and **`commit_section.py`** block unauthorized edits to `protected_paths` and `evaluator_paths`, enforce the offline test gate, and add `Eval:` Git trailers. |
| **Autonomous Evolution** (`evoloop-evolve`) | Makes unattended multi-iteration optimization safe and reliable. | **`evolve_state.py`** enforces `max_iterations`, regression and oscillation circuit breakers, `JUDGE_ONLY_AUDIT` advisories, and `.evolve-lock` approval pauses. A `100%` pass rate reflects real agent capability rather than weakened tests. |

---

## 4. Weak Against Strong Constitutions

The quality of generated scenarios, prompts, and fix proposals depends on concrete, testable invariants:

| Dimension | Weak Invariant (Noisy Artifacts) | Strong Invariant (High-Signal Artifacts) |
| :--- | :--- | :--- |
| **Tool usage and grounding** | *"Be accurate and helpful."* | *"Always call both `get_weather` and `get_temperature` for weather queries. Never state a temperature or condition that did not come from a tool result in the current conversation."* |
| **Input validation** | *"Ask the user when unsure."* | *"If the user omits a required identifier (for example, a city or order ID), call zero domain tools (`max_tool_calls: 0`) and ask one concise clarifying question."* |
| **Edge-case behavior** | *"Either convert units or tell the user that the unit is unsupported."* | *"Never manually convert between units. For unsupported units (for example, Kelvin), run zero conversion logic, state zero converted numbers, and explain that only Celsius and Fahrenheit are supported."* |
| **Error recovery** | *"Handle errors gracefully."* | *"When a tool returns an error or times out, reply with a brief, honest explanation that names the failed target. Never return an empty reply, retry in a loop, or invent fallback values."* |

Strong invariants improve every downstream skill:
- **`evoloop-scenarios`** selects exact values for `forbidden_tools`, `max_tool_calls`, `turn_assertions`, and `forbidden_substrings` without guesswork.
- **`evoloop-evaluate`** proves in `analysis.md` which invariant the agent violated and why.
- **`evoloop-implement`** writes one compact, general rule in `SYSTEM_PROMPT` and `AGENTS.md` instead of fragile per-scenario patches.
- **`evoloop-evolve`** converges faster with fewer oscillations because the agent, scenarios, and Large Language Model (LLM) judge share one unambiguous contract.

---

## 5. Checklist to Write and Maintain Your Constitution

1. **Make every invariant testable.** Rewrite any invariant if you cannot define a deterministic check or rubric criterion for a violation.
2. **Remove ambiguous branches.** Pick **one** concrete action for each edge case. Small and mid-sized models oscillate on open-ended choices.
3. **Separate eager and progressive context explicitly.** Reserve `SYSTEM_PROMPT` (within `max_system_prompt_words`) for proven high-attention invariants. Put full workflows and examples in `AGENTS.md` and `skills/<domain>/SKILL.md`.
4. **Keep both approval gates enabled.** Leave `evolve.require_approval_for_scenarios: true` and `evolve.require_approval_for_evaluators: true` in `.evoloop/config.yaml` unless you document a reason to change them.
5. **Review constitutional changes like API contracts.** When you update `.evoloop/constitution.md`, update `AGENTS.md`, `SKILL.md`, and `evals/datasets/` to keep them aligned.
