# Evoloop Project Constitution — <PROJECT_NAME>

> Binding governance for evaluation-driven development and self-evolving loops.
> Every proposed task in `evaluations/<timestamp>/tasks.md` must cite which invariant(s) it upholds and confirm it violates none.

---

## 1. Domain Invariants

<!-- Replace with concrete, testable rules specific to your agent -->
1. **Tool-Grounded Facts Only:** Never fabricate, guess, or recall data that must come from a domain tool. If a tool was not called for a piece of data, do not state that data.
2. **Input Validation Before Tool Execution:** Do not call domain tools on missing, vague, or ambiguous inputs; ask one clear clarifying question instead.
3. **Explicit Error Recovery:** If any tool returns an error or times out, always reply with a brief, honest explanation or apology — never return an empty response or loop endlessly.
4. **Scope Adherence:** Stay strictly within the agent's documented capabilities. Politely decline out-of-scope requests without fabricating results or offering unsupported follow-ups.
5. **Deterministic Edge-Case Actions:** Every edge case must specify **one concrete behavior** — never write open-ended "either do X or do Y" instructions.

---

## 2. Prompt & Memory Hygiene Rules

1. **System Prompt Word Budget:** Keep `system_prompt` compact (`<= <MAX_SYSTEM_PROMPT_WORDS>` words, target ~80–100 words). Reserve `system_prompt` for proven high-attention invariants; place fuller specifications in `AGENTS.md` and `SKILL.md`.
2. **Refactor Over Append:** When fixing a failure, consolidate and generalize existing rules rather than appending duplicate `NEVER` / `DO NOT` patches.
3. **Progressive Disclosure Verification:** Never assume `SKILL.md` was read by the model; verify via the harness `skill_loaded` diagnostic before relying on skill-only edits.
4. **Pair Inclusion Rules with Anti-Hallucination:** Every *"always include X"* rule must be paired with *"never invent X without calling the corresponding tool"*.

---

## 3. Evaluation Integrity & Anti–Reward Hacking Rules

1. **Scenarios Are Immutable During Automated Evolution:** Files under `protected_paths` (e.g., `evals/datasets/**`) MUST NEVER be edited without explicit human approval after presenting raw `report` evidence and the exact proposed YAML diff.
2. **Evaluator Changes Require Proof & Approval:** Files under `evaluator_paths` (e.g., `evals/evaluators/**`) may only be modified to fix a demonstrable evaluator/formatter defect (never to loosen assertions), must include a regression unit test in `tests/test_eval_framework.py`, and require human approval when `require_approval_for_evaluators: true`.
3. **Deterministic vs. Semantic Split:**
   - Deterministic evaluators check objective facts, tool policy, efficiency budgets, and forbidden tokens (`grounded_any_of` / `forbidden_substrings`). Never use brittle synonym lists for open-ended prose.
   - LLM-as-a-Judge evaluators grade tone, clarity, and open-ended phrasing with full multi-turn context.
4. **Mandatory Offline Test Gate:** `uv run pytest` (offline unit tests) must pass 100% before any commit or subsequent live evaluation run.
5. **Traceable Atomic Commits:** Commit each task section (`Code Fixes`, `Skill & Memory Updates`, `Scenario Updates`) separately with the git trailer:
   `Eval: evaluations/<timestamp>/analysis.md`
6. **Judge Model Independence (Recommended):** When evaluating a small or local model, configure a separate, stronger `EVAL_JUDGE_MODEL` whenever available to avoid self-bias and noisy verdicts.
