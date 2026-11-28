# __PROJECT_NAME__

Evaluation-ready **__DOMAIN_TITLE__** agent application scaffolded with `evoloop-new`.

- **Stack:** `__STACK__` (`__BUILD_TOOL__`)
- **Framework:** `__FRAMEWORK__`
- **Domain:** `__DOMAIN__`
- **Domain Tools:** __TOOLS_INLINE__

---

## Generated Artifacts

__PROJECT_LAYOUT_MD__

### Testability Invariants Built In

1. **External dependencies behind an interface (`Protocol` / Java interface):** Production clients and deterministic eval fakes share the same contract so evaluations never depend on flaky live APIs.
2. **Default checkpointer / conversation memory:** Multi-turn `thread_id` state is enabled out of the box.
3. **Compact `SYSTEM_PROMPT` (`<= __MAX_SYSTEM_PROMPT_WORDS__` words):** Verified automatically by the offline unit test suite.
4. **Eager + progressive memory:** `AGENTS.md` (eager rules) paired with `skills/__DOMAIN__/SKILL.md` (progressive workflow).

---

## Prerequisites & Setup

1. Install dependencies:
   ```bash
   __SETUP_CMD__
   ```
2. Configure an OpenAI-compatible LLM endpoint (e.g., local `llama-server --port 8080 --jinja`, Ollama, or remote API):
   ```bash
   export LLM_BASE_URL="http://localhost:8080/v1"
   export LLM_MODEL="local-model"
   export LLM_API_KEY="not-needed"

   # Optional: separate stronger model for LLM-as-a-Judge evaluations
   # export EVAL_JUDGE_BASE_URL="https://..."
   # export EVAL_JUDGE_MODEL="..."
   # export EVAL_JUDGE_API_KEY="..."
   ```

---

## Running the Application

__RUN_APP_SECTION_MD__

---

## Running Tests & Evaluations

### 1. Fast Offline Test Gate (No LLM Required)

```bash
__OFFLINE_TEST_CMD__
```

### 2. Validate Scenario Dataset

```bash
__VALIDATE_SCENARIOS_CMD__
```

### 3. Live Agentic Flow Evaluation

```bash
# Deterministic evaluators only:
__LIVE_EVAL_CMD__

# Deterministic + LLM-as-a-Judge:
__LIVE_EVAL_JUDGE_CMD__
```

---

## Next Steps with Evoloop

1. **Implement production backend calls:** Replace the stub logic in `__CLIENT_FILE__` with real service/API calls and populate realistic deterministic fixtures in `__FAKES_FILE__`.
2. **Expand scenarios (`evoloop-scenarios`):** Grow `evals/datasets/__DOMAIN___flows.yaml` across happy path, input validation, multi-turn, error recovery, edge cases, and scope adherence.
3. **Run baseline evaluation (`evoloop-evaluate`):** Capture raw output to `evaluations/<ts>/report`, generate schema-validated `parsed.json`, `analysis.md`, and `tasks.md`.
4. **Iterate safely (`evoloop-implement` / `evoloop-evolve`):** Fix failures with traceable commits (`Eval:` trailers) and circuit-breaker safeguards.
