# Evoloop Project Constitution: <PROJECT_NAME>

> Binding governance for evaluation-driven development and self-evolving loops.
> Every task in `evaluations/<timestamp>/tasks.md` must cite each invariant that it upholds and confirm zero violations.

---

## 1. Domain Invariants

<!-- Replace with concrete, testable rules specific to your agent -->
1. **Tool-Grounded Facts Only:** Never invent, guess, or recall data that must come from a domain tool. If the agent did not call a tool for a value, do not state that value.
2. **Input Validation Before Tool Calls:** Do not call domain tools on missing, vague, or ambiguous inputs. Ask one clear clarifying question instead.
3. **Explicit Error Recovery:** If a tool returns an error or times out, reply with a brief, honest explanation. Never return an empty reply or retry in a loop.
4. **Scope Adherence:** Stay strictly within the documented capabilities of the agent. Decline out-of-scope requests politely without invented results or unsupported follow-ups.
5. **Deterministic Edge-Case Actions:** Define **one concrete behavior** for every edge case. Never write open-ended instructions that ask the model to choose between two actions.

---

## 2. Prompt and Memory Hygiene Rules

1. **Word Budget for the System Prompt:** Keep `system_prompt` compact (`<= <MAX_SYSTEM_PROMPT_WORDS>` words, target 80 to 100 words). Reserve `system_prompt` for high-attention invariants. Put full specifications in `AGENTS.md` and `SKILL.md`.
2. **Consolidate Instead of Append:** When you fix a failure, consolidate existing rules. Do not append duplicate `NEVER` or `DO NOT` patches.
3. **Progressive Disclosure Verification:** Never assume the model read `SKILL.md`. Check the `skill_loaded` diagnostic before you rely on skill-only edits.
4. **Pair Inclusion Rules with Anti-Hallucination:** Pair every *"always include X"* rule with *"never invent X without a tool call"*.
5. **Documentation and Code Comment Style:** Follow `.agents/skills/evoloop-constitution/references/writing-guide.md` for all human-targeted documents, YAML comments, docstrings, Javadocs, and code comments.

---

## 3. Evaluation Integrity and Anti-Reward-Hacking Rules

1. **Scenarios Stay Immutable During Automated Evolution:** Never edit files in `protected_paths` (for example, `evals/datasets/**`) without explicit human approval. Present raw `report` evidence and the exact proposed YAML diff first.
2. **Evaluator Changes Require Proof and Approval:** Modify `evaluator_paths` (for example, `evals/evaluators/**`) only to fix a proven defect. Never weaken assertions. Add a regression unit test in `tests/test_eval_framework.py` and obtain human approval when `require_approval_for_evaluators: true`.
3. **Deterministic and Semantic Evaluation Split:**
   - Deterministic evaluators check objective facts, tool policy, efficiency budgets, and forbidden tokens (`grounded_any_of` and `forbidden_substrings`). Never use fragile synonym lists for open-ended prose.
   - Large Language Model (LLM) judges grade tone, clarity, and open-ended phrasing with full multi-turn context.
4. **Mandatory Offline Test Gate:** Run `uv run pytest` and confirm 100% pass before any commit or live evaluation run.
5. **Traceable Atomic Commits:** Commit each task section (`Code Fixes`, `Skill and Agent Memory Updates`, and `Scenario Updates`) separately with the Git trailer:
   `Eval: evaluations/<timestamp>/analysis.md`
6. **Judge Model Independence (Recommended):** When you evaluate a small or local model, set a stronger `EVAL_JUDGE_MODEL` to reduce judge noise.
