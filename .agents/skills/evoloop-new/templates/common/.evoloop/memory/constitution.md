# __PROJECT_NAME__ Constitution

> Unbreakable engineering process rules for evaluation-driven development and automated evolution.
> Agent runtime behavior is defined in scenario definitions (`evals/datasets/`) and implemented in `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/`.
> This constitution governs only how developers and coding agents build, evaluate, modify, and commit this codebase.
> `evoloop-new` generated this default engineering process definition. Review and adapt it to your team needs with `evoloop-constitution`.

---

## Core Principles

### 1. Minimum Viable Diff (Strict Scope Discipline)
- **Rationale**: Unrequested code creates bugs, adds review load, and breaks passing evaluations. Strict scope discipline keeps every change intentional and traceable to a verified task.
- **Rule**:
  - Implement only what the user request or active task in `evaluations/<timestamp>/tasks.md` requires.
  - Never add unrequested features, speculative configuration, extra Command-Line Interface (CLI) flags, or unrelated refactors.
  - Trace every changed line in a diff to an explicit task or failing evaluation check.
  - If a cleaner fix requires edits in unrelated files, describe the change in one sentence and wait for explicit user approval.
- **How To Apply**:
  - *Diff Review*: Inspect each modified line and verify which active task required it. Reject any diff that includes unrelated edits.
  - *Violation*: Refactoring helper utilities or adding new CLI options while fixing a failing prompt budget check.
  - *Compliant*: Editing only the target prompt and its offline test to fix the reported evaluation failure.

### 2. Ambiguity Halts Execution (Ask, Never Assume)
- **Rationale**: Guessing missing requirements, tool contracts, or evaluation rules produces code that solves the wrong problem. Clarifying upfront avoids rework and keeps scenario definitions accurate.
- **Rule**:
  - Never guess missing scenario expectations, tool parameter contracts, error-handling policies, or approval boundaries.
  - If a requirement or failing evaluation has multiple valid interpretations, stop before you edit code or scenarios.
  - Ask at most three concise clarifying questions focused on the decision fork.
  - Wait for explicit user confirmation before you continue implementation.
- **How To Apply**:
  - *Diff Review*: Reject any diff that invents an unconfirmed policy or silent fallback behavior.
  - *Violation*: Guessing whether an unsupported input must return an error or trigger a default value without user confirmation.
  - *Compliant*: Stopping and asking the user to confirm the exact expected behavior before authoring the scenario or fix.

### 3. Explicit Dependencies and Testable Boundaries
- **Rationale**: Hidden global state, ambient singletons, and live network calls inside runtime logic break deterministic evaluations. Explicit dependency injection lets offline tests and live evaluations run against deterministic fakes.
- **Rule**:
  - Place every external backend behind an explicit interface (`Protocol` in Python or interface in Java).
  - Pass external clients and state stores explicitly to the agent factory or constructor.
  - Never hide mutable global state, ambient singletons, or import-time network side effects inside runtime modules.
  - Enable multi-turn conversation state (checkpointer or conversation memory) by default so multi-turn evaluations work reliably.
- **How To Apply**:
  - *Diff Review*: Reject runtime code that creates live HTTP or database clients inline with no injection hook.
  - *Violation*: Calling a live external API directly inside a tool function without a client interface.
  - *Compliant*: Passing a client interface to the agent factory so production uses the real client and evaluations inject a deterministic fake.

### 4. Prompt and Memory Hygiene
- **Rationale**: Unbounded prompt patches cause instruction drift, rule conflicts, and regression loops. Concise, consolidated instructions keep agent behavior predictable across models.
- **Rule**:
  - Keep `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` (`<= __MAX_SYSTEM_PROMPT_WORDS__` words, target 60 to 100 words).
  - Reserve `SYSTEM_PROMPT` for high-attention rules. Place detailed workflows and examples in `AGENTS.md` and `skills/__DOMAIN__/SKILL.md`.
  - Consolidate existing rules when you fix a failure. Never append duplicate `NEVER` or `DO NOT` patches.
  - Check the `skill_loaded` diagnostic before you rely on `SKILL.md`-only edits.
  - Pair every inclusion rule with an anti-hallucination guardrail.
  - Write one concrete action for every edge case. Never write open-ended instructions that ask the model to choose between two actions.
- **How To Apply**:
  - *Diff Review*: Check `SYSTEM_PROMPT` word count and reject appended duplicate prohibitions or ambiguous choice rules.
  - *Violation*: Appending a third `NEVER` sentence to `SYSTEM_PROMPT` without consolidating the existing rule.
  - *Compliant*: Merging the new constraint into the existing concise rule while keeping `SYSTEM_PROMPT` within budget.

### 5. Evaluation Integrity and Anti-Reward-Hacking
- **Rationale**: Weakening tests or scenarios to raise pass rates hides real agent defects. Mechanical path guards and human approval gates preserve trustworthy metrics.
- **Rule**:
  - Keep files in `governance.protected_paths` (including `.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, `evals/datasets/**`, and live flow test runners) immutable during automated evolution.
  - Never edit `protected_paths` without explicit human approval. Present raw `report` evidence and the exact proposed diff first.
  - Modify `governance.evaluator_paths` (for example, `evals/evaluators/**`) only to fix a proven evaluator defect. Never weaken assertions.
  - Add an offline regression unit test before any evaluator change, and obtain human approval when `require_approval_for_evaluators: true`.
- **How To Apply**:
  - *Diff Review*: Verify that protected-path scope checks pass and that any protected or evaluator edit carries explicit user approval.
  - *Violation*: Removing a failing `forbidden_substrings` check or loosening a deterministic evaluator to make a failing scenario pass.
  - *Compliant*: Halting automated evolution, presenting raw `report` evidence to the user, and waiting for approval before any scenario or evaluator change.

### 6. Deterministic and Semantic Evaluation Split
- **Rationale**: Fragile string-matching lists break on valid phrasing changes, while ungrounded judge checks miss objective failures. Separating deterministic checks from semantic grading keeps evaluation signals sharp.
- **Rule**:
  - Use deterministic evaluators to verify objective facts, tool policy, efficiency budgets, and forbidden tokens (`grounded_any_of` and `forbidden_substrings`).
  - Never place open-ended conversational synonym lists in `grounded_any_of`.
  - Use Large Language Model (LLM) judges to grade tone, clarity, and open-ended phrasing with full multi-turn context.
  - Configure an independent, stronger `EVAL_JUDGE_MODEL` when you evaluate a small or local model.
- **How To Apply**:
  - *Diff Review*: Inspect new or updated scenarios for conversational synonym lists in `grounded_any_of`.
  - *Violation*: Setting `grounded_any_of: [["sorry", "unable", "cannot", "apologize", "couldn't"]]` to test an error reply.
  - *Compliant*: Using `forbidden_substrings` to block fabricated values and `rubric_criteria` to grade the apology quality.

### 7. Mandatory Offline Test Gate and Regression Proof
- **Rationale**: Live LLM evaluations are slow and non-deterministic. Fast offline unit tests catch wiring, harness, prompt-budget, and evaluator regressions immediately.
- **Rule**:
  - Run `__OFFLINE_TEST_CMD__` and confirm 100% pass before every commit and every live evaluation run.
  - Add an offline unit test that reproduces the defect and fails without the fix whenever you fix a bug in runtime, harness, adapter, or evaluator code.
  - Keep an automated offline test enforcing `budgets.max_system_prompt_words`.
- **How To Apply**:
  - *Diff Review*: Reject any code or evaluator bug fix that lacks a corresponding offline regression test.
  - *Violation*: Fixing a turn-boundary parser bug in the evaluator without adding an offline unit test.
  - *Compliant*: Adding a failing unit test for the turn-boundary case, applying the fix, and confirming `__OFFLINE_TEST_CMD__` passes 100%.

### 8. Traceable Atomic Commits and Discoverable Commands
- **Rationale**: Mixed commits obscure which change caused a pass-rate gain or regression. Uniform commands keep local runs and automated runs identical.
- **Rule**:
  - Commit each task section (`Code Fixes`, `Skill and Agent Memory Updates`, and `Scenario Updates`) in a separate atomic commit.
  - Attach the Git trailer `Eval: evaluations/<timestamp>/analysis.md` to every evaluation-driven commit.
  - Store all repeatable build, offline test, and live evaluation commands in `.evoloop/config.yaml`.
  - Run commands without undocumented flags or hidden local scripts.
- **How To Apply**:
  - *Diff Review*: Verify that `evoloop-implement` created one clean commit per section with a valid `Eval:` trailer.
  - *Violation*: Combining code fixes, `SKILL.md` edits, and dataset changes in one commit with no `Eval:` trailer.
  - *Compliant*: Committing Section 1 and Section 2 separately through `evoloop-implement` with `Eval: evaluations/<timestamp>/analysis.md`.

### 9. Documentation and Code Comment Style
- **Rationale**: Ambiguous prose and dense comments slow down human reviewers and confuse coding agents. Uniform technical writing keeps every artifact clear and verifiable.
- **Rule**:
  - Follow `.agents/skills/evoloop-constitution/references/writing-guide.md` for all human-targeted documents, YAML comments, docstrings, Javadocs, and code comments.
  - Use active voice, simple tenses, short sentences (20 words or fewer for procedures and 25 words or fewer for descriptions), and consistent terminology.
  - Avoid Latin abbreviations, slashes for `and` or `or`, semicolons joining clauses, and parenthetical side thoughts.
- **How To Apply**:
  - *Diff Review*: Review added or edited documentation, YAML comments, and code comments against `writing-guide.md`.
  - *Violation*: Writing long passive sentences with `e.g.`, `i.e.`, or `and/or` in guides or `analysis.md`.
  - *Compliant*: Writing short, active, imperative instructions and clear descriptive sentences that follow `writing-guide.md`.

---

## Operational Guardrails

### Anti-Gold-Plating Mandate
Coding agents must never use engineering principles as an excuse to build unrequested abstractions or speculative infrastructure.
- Principles 3 through 9 govern how to implement requested work. They never authorize building unrequested work.
- Minimal in-place logic beats generic infrastructure.

### Escalation Protocol
If a fix requires new dependencies, architectural changes, or edits to `governance.protected_paths` or `governance.evaluator_paths`:
1. Halt implementation immediately.
2. Present objective evidence from `evaluations/<timestamp>/report` and the exact proposed diff.
3. Wait for explicit human approval before you proceed.

---

## Verification, Quality Gates, and Review Standards

### Decision-Ready Diff Audit Gate
Every change must pass these objective checks before acceptance:
1. **Scope Traceability**: Every modified line maps directly to an explicit user request or active task. (Principle 1)
2. **Ambiguity Resolution**: No unconfirmed assumptions or silent fallbacks exist in code or scenarios. (Principle 2)
3. **Testable Boundaries**: External clients and conversation state are injected explicitly with zero live network calls in offline tests. (Principle 3)
4. **Prompt Hygiene**: `SYSTEM_PROMPT` stays within `max_system_prompt_words`, rules are consolidated, and `skill_loaded` was checked. (Principle 4)
5. **Evaluation Integrity**: Protected-path scope guards pass, and any protected or evaluator edit has explicit human approval. (Principle 5)
6. **Evaluator Split**: Deterministic checks contain only objective tokens, with prose quality delegated to LLM judges. (Principle 6)
7. **Offline Gate and Regression Proof**: `__OFFLINE_TEST_CMD__` passes 100% and every bug fix includes an offline regression test. (Principle 7)
8. **Commit Traceability**: Each task section has an atomic commit with an `Eval:` Git trailer. (Principle 8)
9. **Writing Style**: All added or edited documentation and comments follow `writing-guide.md`. (Principle 9)

---

## Governance

### Precedence Hierarchy
Governance in `__PROJECT_NAME__` follows a strict priority order:
1. **Priority 1 (Absolute Precedence)**:
   - **Principle 1 (Minimum Viable Diff)**
   - **Principle 2 (Ambiguity Halts Execution)**
   - **Principle 5 (Evaluation Integrity and Anti-Reward-Hacking)**
2. **Priority 2 (Engineering and Quality Standards)**:
   - Principles 3, 4, 6, 7, 8, and 9, operational guardrails, and quality gates.

*Conflict Rule*: If a Priority 2 principle conflicts with Priority 1 (for example, enforcing a guardrail would require editing unrelated files or protected paths), Priority 1 prevails. Halt and follow the Escalation Protocol.

### Amendment Procedure
Amendments to this constitution must stay deliberate and documented:
1. Provide a clear rationale and impact summary for every added, changed, or removed principle.
2. Obtain explicit review and approval from the project owner.
3. Update `.evoloop/config.yaml` and affected templates if an amendment changes budgets, commands, or protected paths.

### Versioning Policy
This constitution uses semantic versioning (`MAJOR.MINOR.PATCH`):
- **MAJOR**: Backward-incompatible governance changes, removed principles, or relaxed scope or anti-reward-hacking controls.
- **MINOR**: Added principles, new quality gates, or expanded operational guardrails.
- **PATCH**: Non-semantic clarifications, wording refinements, or formatting fixes.

### Compliance Review Expectations
Compliance with this constitution is mandatory across every Evoloop workflow:
- `evoloop-scenarios`, `evoloop-evaluate`, `evoloop-implement`, and `evoloop-evolve` must load and enforce `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`.
- Every task in `evaluations/<timestamp>/tasks.md` must cite applicable principles by number and name and confirm zero violations.
- Reviewers and coding agents must cite specific principles by number and name when they flag violations.

**Version**: 1.0.0 | **Ratified**: __DATE__ | **Last Amended**: __DATE__
