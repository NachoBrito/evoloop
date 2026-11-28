# Evoloop Project Constitution: __PROJECT_NAME__

> Binding governance for evaluation-driven development and self-evolving loops.
> Every task in `evaluations/<timestamp>/tasks.md` must cite each invariant that it upholds and confirm zero violations.

---

## 1. Domain Invariants (__DOMAIN_TITLE__)

__INVARIANTS_MD__

---

## 2. Prompt and Memory Hygiene Rules

1. **Word Budget for the System Prompt:** Keep `SYSTEM_PROMPT` compact (`<= __MAX_SYSTEM_PROMPT_WORDS__` words, target 60 to 100 words). Reserve `SYSTEM_PROMPT` for high-attention invariants. Put full specifications in `AGENTS.md` and `skills/__DOMAIN__/SKILL.md`.
2. **Consolidate Instead of Append:** When you fix a failure, consolidate existing rules. Do not append duplicate `NEVER` or `DO NOT` patches.
3. **Progressive Disclosure Verification:** Never assume the model read `SKILL.md`. Check the `skill_loaded` diagnostic before you rely on skill-only edits.
4. **Pair Inclusion Rules with Anti-Hallucination:** Pair every *"always include X"* rule with *"never invent X without a tool call"*.
5. **Documentation and Code Comment Style:** Follow `.agents/skills/evoloop-constitution/references/writing-guide.md` for all human-targeted documents, YAML comments, docstrings, Javadocs, and code comments.

---

## 3. Evaluation Integrity and Anti-Reward-Hacking Rules

1. **Scenarios Stay Immutable During Automated Evolution:** Never edit files in `protected_paths` (for example, `evals/datasets/**`) without explicit human approval. Present raw `report` evidence and the exact proposed YAML diff first.
2. **Evaluator Changes Require Proof and Approval:** Modify `evaluator_paths` (for example, `evals/evaluators/**`) only to fix a proven defect. Never weaken assertions. Add a regression offline unit test and obtain human approval when `require_approval_for_evaluators: true`.
3. **Deterministic and Semantic Evaluation Split:**
   - Deterministic evaluators check objective facts, tool policy, efficiency budgets, and forbidden tokens (`grounded_any_of` and `forbidden_substrings`). Never use fragile synonym lists for open-ended prose.
   - Large Language Model (LLM) judges grade tone, clarity, and open-ended phrasing with full multi-turn context.
4. **Mandatory Offline Test Gate:** Run `__OFFLINE_TEST_CMD__` and confirm 100% pass before any commit or live evaluation run.
5. **Traceable Atomic Commits:** Commit each task section (`Code Fixes`, `Skill and Agent Memory Updates`, and `Scenario Updates`) separately with the Git trailer:
   `Eval: evaluations/<timestamp>/analysis.md`
6. **Judge Model Independence (Recommended):** When you evaluate a small or local model, set a stronger `EVAL_JUDGE_MODEL` to reduce judge noise.
