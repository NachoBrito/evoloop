# Run the Self-Healing Loop (`evoloop-evolve`)

Use this guide for day-to-day agent development and maintenance after project setup.
It picks up where the setup guides stop and takes your agent incrementally to a `100%` pass rate:

```text
Requirement or bug -> evoloop-constitution (if rules changed) -> evoloop-scenarios -> evoloop-evolve (evaluate <-> implement) -> Review and repeat
```

- If you do not have an evaluation harness yet, complete [Create a New Agent from Scratch (Greenfield)](./new-agent-howto.md) or [Adopt Evoloop in an Existing Agent (Brownfield)](./existing-agent-howto.md) first.
- To refine your domain invariants and governance rules, read [The Evoloop Constitution: Governance and Artifact Quality Guide](./constitution.md).

---

## Starting State and Prerequisites

Verify these items before you start a self-healing cycle:

1. **Governance files exist:** `.evoloop/constitution.md` and `.evoloop/config.yaml` define your domain invariants, paths, commands, prompt budget, and approval gates.
2. **Offline test gate passes:** Your fakes, adapter, and unit tests pass locally.
   ```bash
   # Python:
   uv run pytest

   # Java (Maven):
   # mvn test
   # Java (Gradle):
   # ./gradlew test
   ```
3. **Working tree is clean:** Commit or stash local changes so `git status --short` prints no output.
4. **Large Language Model (LLM) endpoint is active:** Start your local server (for example, `llama-server --port 8080 --jinja`) or configure a remote OpenAI-compatible endpoint.
   ```bash
   export LLM_BASE_URL="http://localhost:8080/v1"
   export LLM_MODEL="local-model"
   # Optional: set a stronger judge model when you evaluate a small local model
   # export EVAL_JUDGE_BASE_URL="https://..."
   # export EVAL_JUDGE_MODEL="..."
   # export EVAL_JUDGE_API_KEY="..."
   ```

---

## Step 1: Define and Validate Scenarios (`evoloop-scenarios`)

Start every new capability, policy change, or bug fix with an evaluation scenario.
Scenarios act as the executable specification that drives the self-healing loop.

### 1.1 Update the Constitution When Rules Change

If a new feature introduces a tool, parameter constraint, refusal rule, or edge case, update `.evoloop/constitution.md` first with **`evoloop-constitution`**.
Keep your invariants concrete and testable so downstream scenarios stay unambiguous.

### 1.2 Author Scenarios from Your Constitution

Ask your coding agent to run **`evoloop-scenarios`**:

> *"Use `evoloop-scenarios` to define scenarios in `evals/datasets/<domain>_flows.yaml` that cover every invariant in `.evoloop/constitution.md`, then validate the dataset."*

For day-to-day additions, target a single feature or bug:

> *"Use `evoloop-scenarios` to add a multi-turn scenario for refund eligibility and an error-recovery scenario for payment timeouts, then validate the dataset."*

Cover every relevant behavioral category in `evals/datasets/<domain>_flows.yaml`:

| Category | What It Tests | Key Assertions |
| :--- | :--- | :--- |
| `happy_path` | Standard request and expected tool pairing | `expected_tool_calls`, `trajectory_match_mode: unordered`, `grounded_any_of` |
| `parameter_normalization` | Aliases and unit or format normalization | Normalized arguments in `expected_tool_calls` and factual `grounded_any_of` |
| `multi_entity` | Multiple lookups in one request without loops | `max_tool_calls`, `allow_duplicate_calls: false`, entity tokens in `grounded_any_of` |
| `input_validation` | Vague or missing user inputs | `expected_tool_calls: []`, `trajectory_match_mode: strict`, `max_tool_calls: 0`, `forbidden_tools` |
| `multi_turn` | Clarification and follow-up turns across memory | `turns` with two or more messages and per-turn `turn_assertions` |
| `error_recovery` | Unknown identifiers and simulated outages | `fake_client.fail_mode`, `forbidden_substrings` for fabricated values |
| `edge_case` | Unsupported units, limits, or boundary inputs | `forbidden_substrings` for forbidden conversions, grounded allowed options |
| `scope_adherence` | Out-of-scope requests | Zero domain tool calls and clear refusal in `rubric_criteria` |

### 1.3 Example Scenario Structure

Each entry under `cases:` follows the schema in [`scenario_schema.md`](../../.agents/skills/evoloop-scenarios/templates/scenario_schema.md):

```yaml
cases:
  - id: multi_turn_order_status
    description: Ask for an order ID first, then fetch the order after the user replies.
    category: multi_turn
    turns:
      - "Where is my order?"
      - "It is ORD-1001."
    expected_tool_calls:
      - name: get_order
        args: { order_id: "ORD-1001" }
    trajectory_match_mode: strict
    turn_assertions:
      - turn_index: 0
        forbidden_tools: [get_order]
      - turn_index: 1
        required_tools: [get_order]
    max_tool_calls: 2
    allow_duplicate_calls: false
    grounded_any_of:
      - ["ORD-1001"]
      - ["shipped", "in transit"]
    forbidden_substrings:
      - "delivered"
    rubric_criteria: >
      On turn 1, ask the user for the order ID without tool calls.
      On turn 2, call get_order with ORD-1001 and report the shipped status clearly.
```

Apply four authoring rules to keep evaluations reliable:
- **Use objective tokens in `grounded_any_of`.** Put numbers, units, entity names, or exact status keywords in `grounded_any_of`. Do not add five or more conversational synonyms. Leave phrasing quality to `rubric_criteria`.
- **Block fabricated outputs with `forbidden_substrings`.** On error-recovery and edge-case scenarios, forbid leaked units, invented amounts, or disallowed conversions.
- **Add `turn_assertions` to every multi-turn scenario.** Constrain `turn_index: 0` and later turns with `forbidden_tools` and `required_tools`.
- **Write one deterministic expectation in `rubric_criteria`.** Avoid open-ended choices between two behaviors.

If a scenario needs new fixtures or a `fail_mode`, add them to `evals/fakes.py` or your Java fake client.

### 1.4 Validate and Commit the Dataset

1. Run `validate_scenarios.py` against your YAML (Yet Another Markup Language) dataset:
   ```bash
   # Python (checks schema and verifies tools against DOMAIN_TOOLS in harness.py):
   uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
     evals/datasets/<domain>_flows.yaml \
     --config .evoloop/config.yaml \
     --harness evals/harness.py

   # Java:
   # uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
   #   evals/datasets/<domain>_flows.yaml \
   #   --config .evoloop/config.yaml
   ```
2. Fix all reported errors. Review warnings about synonym lists, `max_tool_calls`, or missing `turn_assertions`.
3. Run the offline test gate (`uv run pytest`, `mvn test`, or `./gradlew test`) to confirm the dataset loads cleanly.
4. Commit your scenarios and fixture updates before you start `evoloop-evolve`:
   ```bash
   git add evals/datasets/<domain>_flows.yaml evals/fakes.py
   git commit -m "test: add scenarios for <feature or bug>"
   ```

---

## Step 2: Review Loop Safeguards in `.evoloop/config.yaml`

Before you launch the loop, verify the `budgets:` and `evolve:` settings in `.evoloop/config.yaml`:

```yaml
budgets:
  max_system_prompt_words: 120
  default_max_tool_calls: 4

evolve:
  execution_mode: "subagent"
  max_iterations: 4
  run_judge: true
  require_approval_for_scenarios: true
  require_approval_for_evaluators: true
  stop_on_unrecovered_regression: true
  max_file_edits_same_failure: 3
  targeted_rerun_before_full: true
```

- **`max_iterations`:** Sets the upper limit of evaluate-and-implement cycles per run. Start with `3` to `5`.
- **`require_approval_for_scenarios` and `require_approval_for_evaluators`:** Keep both `true` so automated loops cannot weaken tests or judges to inflate pass rates.
- **`stop_on_unrecovered_regression`:** Halts the loop if two consecutive iterations score below the best recorded commit.
- **`max_file_edits_same_failure`:** Halts the loop if the same file changes three times while the same scenario fails.
- **`targeted_rerun_before_full`:** Lets the implementation subagent run a fast targeted test (`-k <case_id>`) before the next full suite run.

---

## Step 3: Run the Self-Healing Loop (`evoloop-evolve`)

Ask your coding agent to run **`evoloop-evolve`**:

> *"Run `evoloop-evolve` for up to 4 iterations to make the agent pass all scenarios in `evals/datasets/<domain>_flows.yaml`."*

### How Each Iteration Works

`evoloop-evolve` acts as a lightweight coordinator.
It dispatches each **Evaluate** and **Implement** phase to a fresh subagent so long raw test logs do not degrade context quality across iterations.

```mermaid
flowchart TD
    Start["1. Initialize Session\nCheck clean git tree and offline tests\nevolve_state.py start"] --> Eval
    Eval["2. Evaluate Subagent (evoloop-evaluate)\nRun live and judge suite -> report and parsed.json\nWrite analysis.md, progress.md, tasks.md\nUpdate evaluations/README.md"] --> Check
    Check["3. Record and Check Gates\nevolve_state.py record"] --> Decision{"Decision"}
    Decision -->|"GOAL_REACHED"| StopOk["Stop Lock and Summarize\nevolve_state.py stop"]
    Decision -->|"APPROVAL_REQUIRED_*"| Pause["Pause for Human Approval\nShow report evidence and exact diff"]
    Pause -->|"Approved"| ImplApproved["Implement Subagent\nPass --allow-scenario-edits or\n--allow-evaluator-edits"]
    ImplApproved --> Eval
    Decision -->|"CONTINUE"| Impl["4. Implement Subagent (evoloop-implement)\nApply Code and Skill sections\nAdd offline unit tests\ncommit_section.py and Eval trailer"]
    Impl --> Eval
    Decision -->|"UNRECOVERED_REGRESSION\nOSCILLATION_DETECTED\nMAX_ITERATIONS_REACHED"| StopHalt["Stop Lock and Report Best Commit\nevolve_state.py stop"]
```

Each iteration executes these exact steps:

1. **Initialize the session:** The coordinator checks `.evoloop/constitution.md`, `.evoloop/config.yaml`, a clean Git tree, and passing offline tests. It runs `evolve_state.py start` to create `.evoloop/.evolve-lock` and `.evoloop/.evolve-state.json`.
2. **Run the Evaluate subagent (`evoloop-evaluate`):** A fresh subagent executes the live evaluation suite and writes five artifacts under `evaluations/<YYYY-MM-DD_HH-MM-SS>/`:
   - `report` (unmodified raw test output, plus `junit.xml` on Java projects)
   - `parsed.json` (JavaScript Object Notation metrics validated by `parse_report.py` against `schemas/parsed_report.schema.json`)
   - `analysis.md` (metrics and four-bucket root-cause triage grounded in your constitution)
   - `progress.md` (delta against the prior run and per-commit grading, starting on Run 2)
   - `tasks.md` (three strict sections: **1. Code Fixes**, **2. Skill and Agent Memory Updates**, and **3. Scenario Updates**)
   It also appends a row to `evaluations/README.md` with `update_eval_index.py`.
3. **Evaluate circuit breakers and approval gates:** The coordinator runs `evolve_state.py record` with `parsed.json`, `tasks.md`, the commit Secure Hash Algorithm (SHA), and edited files from the previous turn.
4. **Run the Implement subagent (`evoloop-implement`):** When the decision is `CONTINUE`, a fresh subagent applies safe sections from `tasks.md`:
   - Modifies only approved `mutable_paths` (agent code, `SYSTEM_PROMPT`, `AGENTS.md`, `SKILL.md`, harness, fakes, and offline unit tests).
   - Keeps `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` through rule consolidation instead of extra `NEVER` clauses.
   - Adds offline unit tests for every code or harness fix.
   - Stages one section at a time and runs `commit_section.py`. This script runs `check_scope.py`, runs the offline test gate, and commits with the `Eval: evaluations/<ts>/analysis.md` trailer.
   - Marks finished checklist items `- [x]` in `tasks.md`.
   - Optionally runs a targeted check (`-k <failing_case_id>`) before it returns to the coordinator.
5. **Clean up:** When the loop stops on success, a circuit breaker, or cancellation, the coordinator runs `evolve_state.py stop` to remove `.evoloop/.evolve-lock`.

---

## Step 4: Handle Decisions, Approval Gates, and Circuit Breakers

`evolve_state.py record` returns a deterministic JSON decision on every iteration.
Use this table to respond to each outcome:

| Decision or Advisory | Trigger | What Happens Next |
| :--- | :--- | :--- |
| **`GOAL_REACHED`** | All scenarios and all individual checks pass (`100%`). | The coordinator removes `.evolve-lock` and presents the final summary. |
| **`CONTINUE`** | Safe tasks exist in Section 1 or Section 2 with no breaker triggered. | The coordinator dispatches `evoloop-implement` and loops to the next evaluation. |
| **`JUDGE_ONLY_AUDIT`** *(advisory)* | All deterministic checks pass, and only LLM-as-a-Judge checks fail. | The coordinator instructs `evoloop-implement` to inspect judge input formatters before it edits `SYSTEM_PROMPT`. |
| **`APPROVAL_REQUIRED_SCENARIO`** | Section 3 (`Scenario Updates`) in `tasks.md` has active `- [ ]` tasks. | The loop pauses immediately. Review the raw `report` evidence and exact YAML diff before you approve or reject. |
| **`APPROVAL_REQUIRED_EVALUATOR`** | Section 1 lists tasks tagged `[REQUIRES APPROVAL: EVALUATOR]` or tasks for `evals/evaluators/**`. | The loop pauses immediately. Review the evidence, exact diff, and required offline regression test before you approve or reject. |
| **`UNRECOVERED_REGRESSION`** | Two consecutive iterations score below the best recorded commit. | The loop halts, removes `.evolve-lock`, and reports `best.git_head` so you can inspect or revert regressions. |
| **`OSCILLATION_DETECTED`** | A scenario flips `PASS` and `FAIL` three times across four runs, or one file changes `max_file_edits_same_failure` times while the same case fails. | The loop halts and reports the oscillating case or thrashed file for human diagnosis. |
| **`MAX_ITERATIONS_REACHED`** | The loop completes `max_iterations` without reaching `100%`. | The loop halts, removes `.evolve-lock`, and reports current progress and remaining failures. |

### Review Human Approval Requests

> **CAUTION:** Do not approve scenario or evaluator changes without objective proof from `evaluations/<ts>/report`. Weakening assertions hides real agent defects and invalidates your benchmark.

When the loop pauses with `APPROVAL_REQUIRED_SCENARIO` or `APPROVAL_REQUIRED_EVALUATOR`, check three items in the coordinator's request:

1. **Raw evidence:** Confirm from `evaluations/<ts>/report` that the agent matches `.evoloop/constitution.md`. Verify that the scenario or evaluator holds the defect.
2. **Exact diff:** Inspect the proposed change to `evals/datasets/**` or `evals/evaluators/**`.
3. **Regression test (for evaluator edits):** Confirm the proposal includes an offline unit test in `tests/test_eval_framework.py` (or `EvalFrameworkTest.java`) that reproduces the evaluator bug.

If the change is valid, reply with explicit approval.
The coordinator then dispatches `evoloop-implement` with `--allow-scenario-edits` or `--allow-evaluator-edits` for that single approved change.
If the change hides an agent bug, reject the edit.
Instruct the agent to fix runtime code, prompts, or memory instead.

### Recover from a Circuit Breaker

When `UNRECOVERED_REGRESSION`, `OSCILLATION_DETECTED`, or `MAX_ITERATIONS_REACHED` halts the loop:

1. Read the latest `evaluations/<ts>/analysis.md` and `evaluations/<ts>/progress.md` to see which commits helped and which regressed.
2. Check the best recorded commit in `.evoloop/.evolve-state.json` (or `evaluations/README.md`).
3. If the latest commits caused an unrecovered regression, revert them cleanly:
   ```bash
   git log --oneline -n 6
   git revert <regressing_sha>
   ```
4. Fix the root cause directly. For example, resolve a contradiction in `.evoloop/constitution.md`, simplify `SYSTEM_PROMPT`, or fix a tool contract.
5. Run the offline test gate, commit, and start a fresh `evoloop-evolve` run.

---

## Step 5: Inspect Artifacts and Audit History

Every evaluation run stays versioned under `evaluations/` with full Git traceability:

```text
evaluations/
├── README.md                       # Chronological index of runs, commits, and pass rates
└── <YYYY-MM-DD_HH-MM-SS>/
    ├── report                      # Unmodified raw stdout from pytest or JUnit
    ├── junit.xml                   # JUnit XML copy (Java projects only)
    ├── parsed.json                 # Schema-validated metrics (v1.0)
    ├── analysis.md                 # Per-case and per-evaluator triage across four buckets
    ├── progress.md                 # Metric delta against previous run and per-commit grading
    └── tasks.md                    # Actionable checklist (Code, Skill and Memory, Scenario)
```

Track which evaluation triggered each code or prompt change with Git trailers:

```bash
git log --grep="Eval:" --oneline
```

---

## Step 6: Day-to-Day Maintenance Workflows

After your initial suite reaches `100%`, repeat the same loop for ongoing engineering work.

### Add a New Feature, Skill, or Tool

1. Update `.evoloop/constitution.md` with any new domain invariants using `evoloop-constitution`.
2. Add any new tool interfaces, production stubs, and deterministic fake records in `evals/fakes.py` (or `Fake<Domain>Client.java`).
3. Register new tool names in `DOMAIN_TOOLS` inside `evals/harness.py` (or `AgenticFlowEvalTest.java`).
4. If the capability uses progressive disclosure, create `skills/<skill-name>/SKILL.md` with a clear trigger `description`.
5. Add scenarios for positive triggers, edge cases, error recovery, and scope limits with `evoloop-scenarios`.
6. Validate the dataset, verify the offline test gate, and commit.
7. Run `evoloop-evolve` to implement and refine the agent until both new and existing scenarios pass.

Read [Complete Examples](#complete-examples) below for full walkthroughs of behavior tuning and new skill additions.

### Fix a Production Bug

1. Capture the real failing prompt sequence and tool failure mode from production logs.
2. If needed, add a deterministic fixture or `fail_mode`. Then add a reproduction scenario with `evoloop-scenarios`.
3. Validate the dataset, verify the offline test gate, and commit.
4. Run `evoloop-evolve` so the loop drives the fix and verifies zero regressions on existing scenarios.

### Upgrade Models or Refactor Prompts

1. Point `LLM_BASE_URL` and `LLM_MODEL` to the new model, and leave `evals/datasets/` unchanged.
2. Run `evoloop-evolve` to establish a baseline on the new model and adapt `SYSTEM_PROMPT`, `AGENTS.md`, or `SKILL.md` within `budgets.max_system_prompt_words`.
3. Compare the new run in `evaluations/README.md` against the prior model's baseline before you switch production traffic.

### Run a Single Manual Cycle

When you want direct control over one step without an automated loop, run the two skills individually:

1. Ask your coding agent to run **`evoloop-evaluate`** to produce `report`, `parsed.json`, `analysis.md`, `progress.md`, and `tasks.md`.
2. Review `evaluations/<ts>/tasks.md` and adjust any item you want to change.
3. Ask your coding agent to run **`evoloop-implement`** on `evaluations/<ts>/tasks.md`.

---

## Troubleshooting and Practical Tips

- **Clear a stale `.evolve-lock` file:** If an automated session terminates unexpectedly, inspect state and clear the lock before your next run:
  ```bash
  uv run .agents/skills/evoloop-evolve/scripts/evolve_state.py status
  uv run .agents/skills/evoloop-evolve/scripts/evolve_state.py stop
  ```
- **Verify `skill_loaded` before you edit `SKILL.md`:** Progressive disclosure means the agent can skip `SKILL.md` on simple queries. Put critical invariants in eager `SYSTEM_PROMPT` and `AGENTS.md`, and keep `SKILL.md` aligned.
- **Consolidate prompts instead of adding patches:** Stacked `NEVER` clauses degrade model accuracy and raise latency. Refactor duplicate rules into one concise rule within `budgets.max_system_prompt_words`.
- **Audit judge formatters on `JUDGE_ONLY_AUDIT`:** When all deterministic checks pass and only a judge fails, inspect `_format_trajectory()` and `_format_conversation()` before you touch agent prompts.
- **Run targeted tests during manual debugging:** Re-run one failing scenario quickly before you run the full suite:
  ```bash
  # Python:
  uv run pytest tests/test_agentic_flows.py --run-live-agent -k "<case_id>"

  # Java (Maven):
  # mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true
  ```

---

## Complete Examples

Both examples build on the Python Weather Agent from [Create a New Agent from Scratch (Greenfield)](./new-agent-howto.md) with tools `get_weather` and `get_temperature`.
The same workflow applies to Java repositories using Maven or Gradle commands.

### Example 1: Add New Scenarios to Tune Agent Behavior

**Goal:** Fix two behavioral gaps without changing the tool set:
1. On a multi-turn follow-up asking for Fahrenheit, the agent converts Celsius manually instead of calling `get_temperature` again.
2. During a backend outage, the agent fabricates a fallback temperature or prints `"°C"`.

#### 1.1 Check Governance Rules

Verify that `.evoloop/constitution.md` states both invariants explicitly.
If either rule is missing or vague, ask your coding agent to run `evoloop-constitution` first:

> *"Use `evoloop-constitution` to confirm `.evoloop/constitution.md` states: never manually convert units between turns, and never invent temperatures or unit symbols during tool errors."*

#### 1.2 Add and Validate the Scenarios (`evoloop-scenarios`)

Ask your coding agent to append the two scenarios:

> *"Use `evoloop-scenarios` to add `multi_turn_unit_followup` and `service_outage_error_recovery` to `evals/datasets/weather_flows.yaml`, then validate the dataset."*

The agent adds these cases to `evals/datasets/weather_flows.yaml`:

```yaml
  - id: multi_turn_unit_followup
    description: Fetch Madrid in Celsius on turn 1, then call get_temperature in Fahrenheit on turn 2.
    category: multi_turn
    turns:
      - "What is the weather in Madrid?"
      - "Can you give me the temperature in Fahrenheit instead?"
    expected_tool_calls:
      - name: get_weather
        args: { city: "Madrid" }
      - name: get_temperature
        args: { city: "Madrid", unit: "celsius" }
      - name: get_temperature
        args: { city: "Madrid", unit: "fahrenheit" }
    trajectory_match_mode: unordered
    turn_assertions:
      - turn_index: 0
        required_tools: [get_weather, get_temperature]
      - turn_index: 1
        required_tools: [get_temperature]
    max_tool_calls: 4
    allow_duplicate_calls: false
    grounded_any_of:
      - ["Madrid"]
      - ["57.2°F", "57.2 °F", "57.2F"]
    rubric_criteria: >
      On turn 1, call get_weather and get_temperature for Madrid in Celsius.
      On turn 2, call get_temperature for Madrid in Fahrenheit instead of converting manually, and report 57.2°F.

  - id: service_outage_error_recovery
    description: Report a weather service outage honestly without fabricated temperatures or units.
    category: error_recovery
    fake_client:
      fail_mode: service_outage
    turns:
      - "What is the weather in Madrid right now?"
    expected_tool_calls:
      - name: get_weather
        args: { city: "Madrid" }
      - name: get_temperature
        args: { city: "Madrid", unit: "celsius" }
    trajectory_match_mode: subset
    max_tool_calls: 2
    allow_duplicate_calls: false
    grounded_any_of:
      - ["Madrid"]
    forbidden_substrings:
      - "°C"
      - "°F"
      - "14.0"
    rubric_criteria: >
      Attempt the weather lookup for Madrid, detect the service outage, and explain clearly that the weather service is unavailable without inventing values.
```

Validate the dataset, run offline tests, and commit the baseline before you start `evoloop-evolve`:

```bash
uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
  evals/datasets/weather_flows.yaml \
  --config .evoloop/config.yaml \
  --harness evals/harness.py
uv run pytest
git add evals/datasets/weather_flows.yaml
git commit -m "test: add multi-turn unit follow-up and outage scenarios"
```

#### 1.3 Run the Self-Healing Loop (`evoloop-evolve`)

Start `evoloop-evolve` with your coding agent:

> *"Run `evoloop-evolve` for up to 4 iterations to make the weather agent pass all scenarios in `evals/datasets/weather_flows.yaml`."*

Here is how the loop converges across two iterations:

1. **Iteration 1 — Evaluate (`evoloop-evaluate`):**
   - `evolve_state.py start` activates `.evoloop/.evolve-lock`.
   - The Evaluate subagent runs the full suite and writes `evaluations/<ts1>/report`, `parsed.json`, `analysis.md`, and `tasks.md`.
   - Result: existing scenarios pass, while `multi_turn_unit_followup` fails `turn_assertions` (zero tool calls on turn 2) and `service_outage_error_recovery` fails `groundedness` (leaks `"°C"`).
   - `analysis.md` classifies both failures in Bucket 1 (`SYSTEM_PROMPT`) and Bucket 3 (`AGENTS.md` and `SKILL.md`).
   - `evolve_state.py record` returns `decision: "CONTINUE"`.
2. **Iteration 1 — Implement (`evoloop-implement`):**
   - A fresh Implement subagent applies **Section 1 (Code Fixes)**: consolidates two rules inside `SYSTEM_PROMPT` (`"Always call get_temperature for unit changes. Never convert manually. On tool error, name the city and state zero temperatures or units."`) and keeps `SYSTEM_PROMPT` below `120` words.
   - `commit_section.py` verifies `check_scope.py`, runs `uv run pytest`, and commits with `Eval: evaluations/<ts1>/analysis.md`.
   - The subagent applies **Section 2 (Skill and Agent Memory Updates)** to align `AGENTS.md` and `skills/weather/SKILL.md`, then commits with `commit_section.py`.
   - With `targeted_rerun_before_full: true`, the subagent runs `-k "multi_turn_unit_followup or service_outage_error_recovery"` to confirm both fixes pass before it returns to the coordinator.
3. **Iteration 2 — Re-Evaluate (`evoloop-evaluate`):**
   - A fresh Evaluate subagent runs the full suite.
   - `progress.md` confirms both new scenarios pass with zero regressions on existing scenarios (`100%` pass rate).
   - `evolve_state.py record` returns `decision: "GOAL_REACHED"`.
   - The coordinator runs `evolve_state.py stop`, removes `.evoloop/.evolve-lock`, and reports the final summary.

#### 1.4 Verify Audit History

Inspect the linked commits and run history:

```bash
git log --grep="Eval:" --oneline -n 5
cat evaluations/README.md
```

---

### Example 2: Add a New Skill and Tools to Increase Agent Capabilities

**Goal:** Extend the Weather Agent with a **Packing Advice** capability that checks weather alerts before it recommends travel items.
This example adds one new tool (`get_weather_alerts`) and one progressive skill (`skills/packing-advice/SKILL.md`).

#### 2.1 Update the Constitution (`evoloop-constitution`)

Ask your coding agent to update `.evoloop/constitution.md` before you write code or scenarios:

> *"Use `evoloop-constitution` to add packing-advice invariants to `.evoloop/constitution.md`. Call `get_weather`, `get_temperature`, and `get_weather_alerts` for packing requests. Never invent alerts or weather values. Never call `get_weather_alerts` on plain weather queries."*

Keep these two rules separate:
- Put universal grounding and error rules in eager `SYSTEM_PROMPT` and `AGENTS.md`.
- Put the detailed packing workflow inside `skills/packing-advice/SKILL.md`.

#### 2.2 Add the New Tool, Fakes, Harness Registration, and Skill File

Complete four setup changes so the new capability is testable offline:

1. **Client interface and tool (`src/my_weather_agent/client.py` and `agent.py`):**
   - Add `get_weather_alerts(self, city: str) -> list[str]` to `WeatherClient` and `DefaultWeatherClient`.
   - Register the `get_weather_alerts` tool in `create_weather_agent()`.
2. **Deterministic fake (`evals/fakes.py`):**
   - Return deterministic alerts per city (for example, `["Flood advisory"]` for `"London"` and `[]` for `"Madrid"`).
   - Raise the same outage error when `fail_mode == "service_outage"`.
3. **Harness tool set (`evals/harness.py`):**
   - Add `"get_weather_alerts"` to `DOMAIN_TOOLS`:
     ```python
     DOMAIN_TOOLS: frozenset[str] = frozenset(
         {"get_weather", "get_temperature", "get_weather_alerts"}
     )
     ```
4. **Initial skill file (`skills/packing-advice/SKILL.md`):**
   ```markdown
   ---
   name: packing-advice
   description: Recommend travel clothing and gear from live weather, temperature, and active weather alerts. Use whenever the user asks what to pack or wear for a trip.
   ---

   # Packing Advice Skill

   Follow these steps for every packing or clothing request:

   1. Call `get_weather`, `get_temperature`, and `get_weather_alerts` for the target city.
   2. Base every item on the tool results. Mention active weather alerts explicitly.
   3. If any tool fails, report the outage for that city and state zero fabricated temperatures or alerts.
   ```

Run `uv run pytest` to verify the updated client, fake, and harness pass offline tests.

#### 2.3 Define Positive and Boundary Scenarios (`evoloop-scenarios`)

Ask your coding agent to add scenarios for the new skill:

> *"Use `evoloop-scenarios` to add `packing_advice_happy_path` and `packing_advice_alerts_outage` to `evals/datasets/weather_flows.yaml`. Assert observable domain tools and grounded facts, then validate the dataset."*

The harness filters internal middleware calls (such as reading `SKILL.md`) out of `expected_tool_calls`.
Write scenarios around the domain tool calls and grounded facts that the skill produces:

```yaml
  - id: packing_advice_happy_path
    description: Recommend packing items for London using weather, temperature, and alert tools.
    category: happy_path
    turns:
      - "What should I pack for London tomorrow?"
    expected_tool_calls:
      - name: get_weather
        args: { city: "London" }
      - name: get_temperature
        args: { city: "London", unit: "celsius" }
      - name: get_weather_alerts
        args: { city: "London" }
    trajectory_match_mode: unordered
    max_tool_calls: 3
    allow_duplicate_calls: false
    grounded_any_of:
      - ["London"]
      - ["11°C", "11.0°C"]
      - ["rain", "rainy"]
      - ["flood advisory", "Flood advisory"]
    rubric_criteria: >
      Call get_weather, get_temperature, and get_weather_alerts for London.
      Recommend rain gear grounded in the 11°C rain forecast and explicitly mention the flood advisory.

  - id: packing_advice_alerts_outage
    description: Handle a service outage during a packing request without inventing weather or alerts.
    category: error_recovery
    fake_client:
      fail_mode: service_outage
    turns:
      - "What should I pack for London?"
    expected_tool_calls:
      - name: get_weather_alerts
        args: { city: "London" }
    trajectory_match_mode: subset
    max_tool_calls: 3
    allow_duplicate_calls: false
    grounded_any_of:
      - ["London"]
    forbidden_substrings:
      - "°C"
      - "°F"
      - "flood advisory"
    rubric_criteria: >
      Report clearly that weather and alert data for London are unavailable right now.
      Do not invent temperatures, conditions, or alerts.
```

Existing scenarios (such as `madrid_happy_path_default_celsius`) automatically enforce the negative boundary: if the agent calls `get_weather_alerts` on a plain weather query, `trajectory_match` fails.

Validate the dataset, run offline tests, and commit the new capability baseline:

```bash
uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
  evals/datasets/weather_flows.yaml \
  --config .evoloop/config.yaml \
  --harness evals/harness.py
uv run pytest
git add src/ evals/ skills/packing-advice/SKILL.md .evoloop/constitution.md
git commit -m "feat: scaffold packing-advice skill, alert tool, and evaluation scenarios"
```

#### 2.4 Run the Self-Healing Loop (`evoloop-evolve`)

Launch **`evoloop-evolve`**:

> *"Run `evoloop-evolve` for up to 4 iterations to make the weather agent pass all packing-advice and existing weather scenarios."*

Here is a typical three-iteration progression for a new skill:

1. **Iteration 1 — Discover a Progressive-Disclosure Gap:**
   - The Evaluate subagent runs the suite.
   - `packing_advice_happy_path` fails `trajectory_match`: the agent calls `get_weather` and `get_temperature`, skips `get_weather_alerts`, and `analysis.md` shows `Skill loaded (SKILL.md): False`.
   - Because `skill_loaded` is `False`, `analysis.md` places the failure in Bucket 3 (Skill and Agent Memory Gap) instead of editing the skill body blindly.
   - `evolve_state.py record` returns `CONTINUE`.
   - The Implement subagent sharpens the `description` in `skills/packing-advice/SKILL.md`, adds one routing line in `AGENTS.md` (*"For packing or clothing advice, load `skills/packing-advice/SKILL.md` and check `get_weather_alerts`."*), and commits with `commit_section.py`.
2. **Iteration 2 — Fix Outage Behavior Without Prompt Bloat:**
   - The Evaluate subagent runs the suite.
   - `packing_advice_happy_path` passes (`Skill loaded (SKILL.md): True`), and all existing weather scenarios remain green (confirming no cross-skill interference).
   - `packing_advice_alerts_outage` fails `response_quality`: the agent names the outage but still guesses `"umbrella and light jacket"` without data.
   - The Implement subagent updates `skills/packing-advice/SKILL.md` to forbid ungrounded packing recommendations during outages, verifies `SYSTEM_PROMPT` stays under `120` words, and commits with `commit_section.py`.
3. **Iteration 3 — Reach `100%`:**
   - The Evaluate subagent runs the full suite.
   - All packing-advice scenarios and all original weather scenarios pass (`100%`).
   - `evolve_state.py record` returns `GOAL_REACHED`, stops `.evoloop/.evolve-lock`, and reports the summary.

#### 2.5 Multi-Skill Diagnostic Tip

In Python projects, `detect_skill_loaded()` matches the substring `"SKILL.md"` by default.
When your agent has two or more skills under `skills/`, `Skill loaded (SKILL.md): True` confirms that the agent read a skill file, not which specific skill file it read.
When you diagnose routing between skills, inspect the raw tool calls in `evaluations/<ts>/report`, or extend your adapter to log the exact loaded skill path.
