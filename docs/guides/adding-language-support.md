# Multi-Language Support & Adding New Stacks

Evoloop separates **language-native test execution** from **stack-agnostic evaluation governance**. Any language stack (Python, Java, TypeScript, Go, Rust, etc.) integrates with `evoloop-evaluate`, `evoloop-implement`, and `evoloop-evolve` through a single fixed contract: **`parsed.json` (v1.0)**.

---

## 1. Architecture Overview

```text
Native Test Runner (pytest / JUnit 5 / Vitest / go test)
        │
        ▼  raw report (stdout, JUnit XML, or native JSON)
parse_report.py  ──►  formatters (parse_pytest_report.py | parse_junit_report.py | json)
        │
        ▼  validated against schemas/parsed_report.schema.json (v1.0)
evaluations/<timestamp>/parsed.json
        │
        ├──► evoloop-evaluate (analysis.md, progress.md, tasks.md)
        ├──► update_eval_index.py (evaluations/README.md)
        └──► evoloop-evolve / evolve_state.py (circuit breakers & approval gates)
```

### Built-In Stacks

| Stack | Build Tool(s) | Native Test Runner | `report_format` | Formatter Script | Greenfield (`evoloop-new`) | Brownfield (`evoloop-init`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`python`** | `uv` | `pytest` | `pytest` | [parse_pytest_report.py](../../.agents/skills/evoloop-evaluate/scripts/parse_pytest_report.py) | `deepagents`, `custom` (CLI apps + `README.md`) | Auto-detects `pyproject.toml` |
| **`java`** | `maven`, `gradle` | JUnit 5 (Surefire / Gradle) | `junit-xml` | [parse_junit_report.py](../../.agents/skills/evoloop-evaluate/scripts/parse_junit_report.py) | `custom`, `micronaut`, `spring-ai`, `langchain4j` (runnable apps + `README.md`) | Auto-detects `pom.xml` / `build.gradle*` |
| *(any)* | *(any)* | Native JSON emitter | `json` | Validated directly by [parse_report.py](../../.agents/skills/evoloop-evaluate/scripts/parse_report.py) | Optional | Supported via `report_format: json` |

When you run `evoloop-new` (greenfield) or `evoloop-init` (brownfield), your stack selection is persisted in `.evoloop/config.yaml`:

```yaml
project:
  name: "my-java-agent"
  stack: "java"
  build_tool: "maven"
  framework: "spring-ai"
  domain: "billing"
  report_format: "junit-xml"
  java_package: "com.example.billing"
```

---

## 2. The `parsed.json` v1.0 Contract

The formal JSON Schema lives at [`.agents/skills/evoloop-evaluate/schemas/parsed_report.schema.json`](../../.agents/skills/evoloop-evaluate/schemas/parsed_report.schema.json).

Required top-level fields:
- `schema_version`: `"1.0"`
- `stack`: e.g. `"python"`, `"java"`, `"typescript"`
- `report_format`: e.g. `"pytest"`, `"junit-xml"`, `"json"`
- `scenarios_passed`, `scenarios_total`, `scenario_pass_rate_pct`
- `checks_passed`, `checks_total`, `check_pass_rate_pct`
- `deterministic_checks_passed`, `deterministic_checks_total`
- `judge_active`: boolean
- `duration_seconds` (`number | null`), `duration_human` (`string`)
- `evaluators`: map of evaluator name → `{ type: "deterministic" | "llm_judge", passed, total, pass_rate_pct, failed_cases }`
- `judge_only_failures`: list of case IDs where all deterministic checks passed and only LLM-judge checks failed
- `cases`: list of `{ id, category, status: "PASS" | "FAIL", checks_passed, checks_total, failed_evaluators, failures: [{ evaluator, reason }], final_response, domain_tool_calls, skill_loaded }`

Validate any `parsed.json` file standalone with:

```bash
uv run .agents/skills/evoloop-evaluate/scripts/validate_parsed_report.py evaluations/<ts>/parsed.json
```

### Standardized Failure Message Convention (for Text/XML Formatters)

To make any native test runner work cleanly with `parse_pytest_report.py` or `parse_junit_report.py`, emit assertion failure messages using this convention:

```text
Flow '<case_id>' failed <N> check(s):
  - [<evaluator_name>] <human-readable reason>
Final response: <final_response>
Domain tool calls: <tool_calls_summary>
Skill loaded (SKILL.md): <true|false>
```

---

## 3. How to Add Support for a New Language / Stack

Suppose you want to add first-class support for **TypeScript (`vitest`)** or **Go (`go test`)**. You can add **brownfield support first** (via `evoloop-init`) and optionally add **greenfield agent templates** (via `evoloop-new`) without coupling the two.

### Step 1: Add Brownfield Eval Templates under `evoloop-init/templates/<stack>/`
Create `.agents/skills/evoloop-init/templates/<stack>/` containing:
1. A framework-agnostic `AgentAdapter` interface and `FlowRunResult` / `TurnResult` / `DomainToolCall` types.
2. Deterministic evaluators (`trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`).
3. A parametrized live evaluation test loading `evals/datasets/__DOMAIN___flows.yaml` (gated by an env var or flag so offline tests stay fast).
4. Fast offline unit tests verifying the deterministic evaluators.

*(Common files in `evoloop-init/templates/common/` — `evals/datasets/domain_flows.yaml` and `evaluations/README.md` — are shared automatically across all stacks.)*

### Step 2: Register the Stack & Auto-Detection in `scaffold_evals.py`
In [`.agents/skills/evoloop-init/scripts/scaffold_evals.py`](../../.agents/skills/evoloop-init/scripts/scaffold_evals.py):
1. Add an entry for `<stack>` in `STACK_DEFAULTS` specifying `build_tool`, `framework`, `report_format`, `paths`, `commands`, and `governance`.
2. Add read-only manifest detection in `detect_project(target)` (e.g., `package.json` for TypeScript or `go.mod` for Go) so brownfield adoption auto-detects the stack without modifying runtime code.

### Step 3 (Optional): Add Greenfield Agent Templates under `evoloop-new/templates/<stack>/`
To make `<stack>` available for brand-new projects via `evoloop-new`:
1. Create `.agents/skills/evoloop-new/templates/<stack>/` with:
   - Build manifest (`package.json`, `go.mod`, etc.)
   - External dependency interface/protocol for deterministic fakes
   - Checkpointer/state-store-backed agent factory with compact `SYSTEM_PROMPT` (`<= 120` words)
   - `eval_wiring/` overrides wiring the generated agent & fake client into the `evoloop-init` harness so offline tests pass immediately (including prompt-budget and checkpointer assertions)
2. Register `<stack>` in `AGENT_STACK_DEFAULTS` inside [`.agents/skills/evoloop-new/scripts/scaffold_agent.py`](../../.agents/skills/evoloop-new/scripts/scaffold_agent.py).

*(Common greenfield files in `evoloop-new/templates/common/` — `AGENTS.md`, `skills/__DOMAIN__/SKILL.md`, `.gitignore`, and `.evoloop/constitution.md` — are shared automatically.)*

### Step 4: Add a Report Formatter (or Emit `parsed.json` Directly)
You have two options:
- **Option A (Native JSON — zero parser needed):** Have your test runner write `evaluations/<ts>/parsed.json` directly conforming to `parsed_report.schema.json` and set `report_format: "json"`. `parse_report.py --format json` will validate it automatically.
- **Option B (Formatter script):** Add `.agents/skills/evoloop-evaluate/scripts/parse_<format>_report.py` that transforms your runner's raw output (e.g., `go test -json` or Vitest JSON) into a `parsed.json` v1.0 dict, and register it in `parse_report.py`.

### Step 5: Add Unit Tests
Add offline tests in [`tests/test_evoloop_scripts.py`](../../tests/test_evoloop_scripts.py) covering:
1. `detect_project(...)` and `scaffold_project(..., stack="<stack>")` (brownfield non-destructive behavior + `.evoloop/config.yaml` persistence).
2. `scaffold_agent(..., stack="<stack>")` (if greenfield templates were added).
3. Your formatter output passes `validate_parsed_report(...)` with zero schema errors.
