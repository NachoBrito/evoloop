# Multi-Language Support and New Stacks

Evoloop separates **language-native test execution** from **stack-agnostic evaluation governance**.
Governance stays uniform across every stack (Python, Java, TypeScript, Go, Rust, and others) through `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`.
Read the [Constitution Guide](./constitution.md) for governance details.
Every stack connects to `evoloop-evaluate`, `evoloop-implement`, and `evoloop-evolve` through one fixed contract: **`parsed.json` (v1.0)**.

---

## 1. Architecture Overview

```text
Native Test Runner (pytest, JUnit 5, Vitest, or go test)
        |
        v  raw report (stdout, JUnit XML, or native JSON)
evoloop-evaluate (formats and validates against parsed_report.schema.json v1.0)
        |
        v
evaluations/<timestamp>/parsed.json
        |
        +--> evoloop-evaluate (analysis.md, progress.md, tasks.md, evaluations/README.md)
        +--> evoloop-evolve (circuit breakers and approval gates)
```

### Built-In Stacks

| Stack | Build Tools | Native Test Runner | `report_format` | Greenfield (`evoloop-new`) | Brownfield (`evoloop-init`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`python`** | `uv` | `pytest` | `pytest` | `deepagents` and `custom` (Command-Line Interface (CLI) applications with `README.md`) | Detects `pyproject.toml` |
| **`java`** | `maven`, `gradle` | JUnit 5 (Surefire or Gradle) | `junit-xml` | `custom`, `micronaut`, `spring-ai`, and `langchain4j` (runnable applications with `README.md`) | Detects `pom.xml` or `build.gradle*` |
| Any other | Any | Native JSON emitter | `json` | Optional | Supported with `report_format: json` |

When you run `evoloop-new` (greenfield) or `evoloop-init` (brownfield), the skill saves your stack selection in `.evoloop/config.yaml`:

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

The formal JavaScript Object Notation (JSON) Schema is at [`.agents/skills/evoloop-evaluate/schemas/parsed_report.schema.json`](../../.agents/skills/evoloop-evaluate/schemas/parsed_report.schema.json).

Every `parsed.json` file must include these top-level fields:
- `schema_version`: `"1.0"`
- `stack`: Stack identifier (for example, `"python"`, `"java"`, or `"typescript"`)
- `report_format`: Formatter identifier (for example, `"pytest"`, `"junit-xml"`, or `"json"`)
- `scenarios_passed`, `scenarios_total`, `scenario_pass_rate_pct`
- `checks_passed`, `checks_total`, `check_pass_rate_pct`
- `deterministic_checks_passed`, `deterministic_checks_total`
- `judge_active`: Boolean flag
- `duration_seconds` (`number | null`), `duration_human` (`string`)
- `evaluators`: Map of evaluator name to `{ type: "deterministic" | "llm_judge", passed, total, pass_rate_pct, failed_cases }`
- `judge_only_failures`: List of case IDs where all deterministic checks passed and only Large Language Model (LLM) judge checks failed
- `cases`: List of `{ id, category, status: "PASS" | "FAIL", checks_passed, checks_total, failed_evaluators, failures: [{ evaluator, reason }], final_response, domain_tool_calls, skill_loaded }`

`evoloop-evaluate` validates `evaluations/<ts>/parsed.json` against `parsed_report.schema.json` automatically during every evaluation run.

### Standard Failure Format for Text and XML Reports

When a native test runner emits text or JUnit XML parsed by `evoloop-evaluate`, print assertion failure messages in this exact format:

```text
Flow '<case_id>' failed <N> check(s):
  - [<evaluator_name>] <human-readable reason>
Final response: <final_response>
Domain tool calls: <tool_calls_summary>
Skill loaded (SKILL.md): <true|false>
```

---

## 3. Contributor Guide: Add Support for a New Language Stack

This section is for contributors extending the Evoloop repository itself with first-class support for a new language stack (for example, TypeScript with `vitest`, or Go with `go test`).
You can add **brownfield support** (`evoloop-init`) first and add **greenfield templates** (`evoloop-new`) later.

### Step 1: Add Brownfield Templates under `evoloop-init/templates/<stack>/`

All stacks automatically share the common files in `evoloop-init/templates/common/` (`evals/datasets/domain_flows.yaml` and `evaluations/README.md`).

Create `.agents/skills/evoloop-init/templates/<stack>/` with these four components:
1. Add a framework-agnostic `AgentAdapter` interface with `FlowRunResult`, `TurnResult`, and `DomainToolCall` types.
2. Add the deterministic evaluators (`trajectory_match`, `tool_policy`, `efficiency_budget`, and `groundedness`) and optional Large Language Model (LLM) judge evaluators (`trajectory_quality` and `response_quality`).
3. Add a parametrized live evaluation test that loads `evals/datasets/__DOMAIN___flows.yaml`. Gate live execution behind an environment variable or flag so offline tests stay fast.
4. Add fast offline unit tests that verify the deterministic evaluators.

### Step 2: Register the Stack and Detection in `evoloop-init`

Update the internal `evoloop-init` scaffolder under `.agents/skills/evoloop-init/`:
1. Register `<stack>` in `STACK_DEFAULTS` with `build_tool`, `framework`, `report_format`, `paths`, `commands`, and `governance`.
2. Add read-only manifest detection in `detect_project(target)` (for example, `package.json` for TypeScript or `go.mod` for Go). Ensure detection does not change runtime code.

### Step 3 (Optional): Add Greenfield Templates under `evoloop-new/templates/<stack>/`

All stacks automatically share the common files in `evoloop-new/templates/common/` (`AGENTS.md`, `skills/__DOMAIN__/SKILL.md`, `.gitignore`, `README.md`, and `.evoloop/memory/constitution.md`).

To support brand-new projects with `evoloop-new`, do these steps:
1. Create `.agents/skills/evoloop-new/templates/<stack>/` with these files:
   - A build manifest (for example, `package.json` or `go.mod`).
   - An external client interface for deterministic fakes.
   - A checkpointer-backed agent factory with a compact `SYSTEM_PROMPT` (`<= 120` words).
   - `eval_wiring/` files that connect the generated agent and fake client to the `evoloop-init` harness. Include offline assertions for prompt word budgets and checkpointer presence.
2. Register `<stack>` in `AGENT_STACK_DEFAULTS` inside `.agents/skills/evoloop-new/`.

### Step 4: Emit `parsed.json` Directly or Add an Internal Formatter

Choose one of these two integration options:
- **Option A (Native JSON without a custom parser):** Configure your test runner to write `evaluations/<ts>/parsed.json` directly against `parsed_report.schema.json`. Set `report_format: "json"` in `.evoloop/config.yaml`. `evoloop-evaluate` validates the JSON output automatically.
- **Option B (Internal report formatter):** Add a formatter module under `.agents/skills/evoloop-evaluate/` to convert raw runner output (for example, `go test -json` or Vitest JSON) into a `parsed.json` v1.0 dictionary and register it in the report dispatcher.

### Step 5: Add Repository Unit Tests

In [`tests/test_evoloop_scripts.py`](../../tests/test_evoloop_scripts.py), add offline unit tests for these behaviors:
1. Verify stack detection and brownfield scaffolding for `<stack>`. Confirm that brownfield scaffolding preserves runtime code and saves `.evoloop/config.yaml`.
2. If you added greenfield templates, verify greenfield scaffolding for `<stack>`.
3. Verify that formatted reports pass `parsed.json` v1.0 schema validation with zero errors.
