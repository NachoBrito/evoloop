# Run the Self-Healing Loop (`evoloop-evolve`)

Use this guide for day-to-day agent development and maintenance after project setup.
It picks up where the setup guides stop and takes your agent incrementally to a `100%` pass rate:

```text
Requirement or bug -> evoloop-scenarios (define behavior) -> evoloop-evolve (evaluate <-> implement) -> Review and repeat
```

- If you do not have an evaluation harness yet, complete [Create a New Agent from Scratch (Greenfield)](./new-agent-howto.md) or [Adopt Evoloop in an Existing Agent (Brownfield)](./existing-agent-howto.md) first.
- To review or adapt your engineering process rules, read [The Evoloop Constitution: Engineering Process Governance Guide](./constitution.md).

---

## Starting State and Prerequisites

Verify these items before you start a self-healing cycle:

1. **Governance files exist:** `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` define your engineering process rules, paths, commands, prompt budget, and approval gates.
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
Scenario definitions in `evals/datasets/` define the expected agent behavior that drives the self-healing loop.
Do **not** edit `.evoloop/memory/constitution.md` for feature or domain changes.
Reserve `.evoloop/memory/constitution.md` for unbreakable engineering process rules.

### 1.1 Author Scenarios for Your Agent Behavior

Ask your coding agent to run **`evoloop-scenarios`**:

> *"Use `evoloop-scenarios` to define scenarios in `evals/datasets/<domain>_flows.yaml` that cover all behaviors documented in `AGENTS.md` and `skills/<domain>/SKILL.md`, then validate the dataset."*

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

### 1.2 Example Scenario Structure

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

Apply four authoring rules from `.evoloop/memory/constitution.md` to keep evaluations reliable:
- **Use objective tokens in `grounded_any_of`.** Put numbers, units, entity names, or exact status keywords in `grounded_any_of`. Do not add five or more conversational synonyms. Leave phrasing quality to `rubric_criteria`.
- **Block fabricated outputs with `forbidden_substrings`.** On error-recovery and edge-case scenarios, forbid leaked units, invented amounts, or disallowed conversions.
- **Add `turn_assertions` to every multi-turn scenario.** Constrain `turn_index: 0` and later turns with `forbidden_tools` and `required_tools`.
- **Write one deterministic expectation in `rubric_criteria`.** Avoid open-ended choices between two behaviors.

If a scenario needs new fixtures or a `fail_mode`, add them to `evals/fakes.py` or your Java fake client.

### 1.3 Validate and Commit the Dataset

1. `evoloop-scenarios` validates your Yet Another Markup Language (YAML) dataset against the schema and registered domain tools automatically.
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
- **`require_approval_for_scenarios` and `require_approval_for_evaluators`:** Keep both `true` so automated loops cannot weaken tests, governance files, or judges to inflate pass rates.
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
    Start["1. Initialize Session\nCheck clean git tree and offline tests\nActivate .evolve-lock"] --> Eval
    Eval["2. Evaluate Subagent (evoloop-evaluate)\nRun live and judge suite -> report and parsed.json\nWrite analysis.md, progress.md, tasks.md\nUpdate evaluations/README.md"] --> Check
    Check["3. Record Metrics and Check Gates\nEvaluate circuit breakers and approvals"] --> Decision{"Decision"}
    Decision -->|"GOAL_REACHED"| StopOk["Release Lock and Summarize"]
    Decision -->|"APPROVAL_REQUIRED_*"| Pause["Pause for Human Approval\nShow report evidence and exact diff"]
    Pause -->|"Approved"| ImplApproved["Implement Subagent\nApply single approved scenario\nor evaluator change"]
    ImplApproved --> Eval
    Decision -->|"CONTINUE"| Impl["4. Implement Subagent (evoloop-implement)\nApply Code and Skill sections\nAdd offline unit tests\nCommit atomically with Eval trailer"]
    Impl --> Eval
    Decision -->|"UNRECOVERED_REGRESSION\nOSCILLATION_DETECTED\nMAX_ITERATIONS_REACHED"| StopHalt["Release Lock and Report Best Commit"]
```

Each iteration executes these exact steps:

1. **Initialize the session:** The coordinator checks `.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, a clean Git tree, and passing offline tests. It activates `.evoloop/.evolve-lock` and initializes `.evoloop/.evolve-state.json`.
2. **Run the Evaluate subagent (`evoloop-evaluate`):** A fresh subagent executes the live evaluation suite and writes five artifacts under `evaluations/<YYYY-MM-DD_HH-MM-SS>/`:
   - `report` (unmodified raw test output, plus `junit.xml` on Java projects)
   - `parsed.json` (JavaScript Object Notation metrics validated against `schemas/parsed_report.schema.json`)
   - `analysis.md` (metrics and four-bucket root-cause triage grounded in failing scenarios and engineering process principles)
   - `progress.md` (delta against the prior run and per-commit grading, starting on Run 2)
   - `tasks.md` (three strict sections: **1. Code Fixes**, **2. Skill and Agent Memory Updates**, and **3. Scenario Updates**)
   It also appends a row to `evaluations/README.md`.
3. **Evaluate circuit breakers and approval gates:** The coordinator records `parsed.json`, `tasks.md`, the commit Secure Hash Algorithm (SHA), and edited files from the previous turn, then checks all circuit breakers and approval gates.
4. **Run the Implement subagent (`evoloop-implement`):** When the decision is `CONTINUE`, a fresh subagent applies safe sections from `tasks.md`:
   - Modifies only approved `mutable_paths` (agent code, `SYSTEM_PROMPT`, `AGENTS.md`, `SKILL.md`, harness, fakes, and offline unit tests).
   - Keeps `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` through rule consolidation instead of extra `NEVER` clauses.
   - Adds offline unit tests for every code or harness fix.
   - Stages one section at a time, verifies protected-path scope guards, runs the offline test gate, and commits with the `Eval: evaluations/<ts>/analysis.md` trailer.
   - Marks finished checklist items `- [x]` in `tasks.md`.
   - Optionally runs a targeted check (`-k <failing_case_id>`) before it returns to the coordinator.
5. **Clean up:** When the loop stops on success, a circuit breaker, or cancellation, the coordinator removes `.evoloop/.evolve-lock`.

---

## Step 4: Handle Decisions, Approval Gates, and Circuit Breakers

`evoloop-evolve` evaluates circuit breakers and returns a deterministic decision on every iteration.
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

1. **Raw evidence:** Confirm from `evaluations/<ts>/report` that the agent behavior matches intended requirements and that the scenario or evaluator holds the defect (`.evoloop/memory/constitution.md`, Principles 1 and 4).
2. **Exact diff:** Inspect the proposed change to `evals/datasets/**` or `evals/evaluators/**`.
3. **Regression test (for evaluator edits):** Confirm the proposal includes an offline unit test in `tests/test_eval_framework.py` (or `EvalFrameworkTest.java`) that reproduces the evaluator bug.

If the change is valid, reply with explicit approval.
The coordinator then dispatches `evoloop-implement` with explicit approval for that single scenario or evaluator edit.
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
4. Fix the root cause directly. For example, resolve a contradiction across `AGENTS.md`, `SKILL.md`, and `evals/datasets/`, simplify `SYSTEM_PROMPT`, or fix a tool contract.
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

Use the scenario-first workflow so a failing evaluation drives every new tool or skill (Principle 1 in `.evoloop/memory/constitution.md`):

1. Define a failing outcome scenario first with `evoloop-scenarios`.
   Assert the expected grounded facts, `forbidden_substrings`, and `rubric_criteria`.
   Leave unbuilt tool names out of `expected_tool_calls`, and use `trajectory_match_mode: superset` when existing tools already apply.
2. Validate the dataset, verify the offline test gate, and commit the baseline scenario.
3. Run `evoloop-evaluate` to observe the failure in `analysis.md` and generate `tasks.md`.
   Principle 4 and Principle 6 guide the agent to propose a deterministic tool behind an injectable interface.
   The agent avoids prompt patches for deterministic logic.
4. Review `tasks.md` and confirm any Escalation Protocol items, such as new dependencies or architectural changes.
5. Run `evoloop-implement` to add the tool interface, deterministic fake, `DOMAIN_TOOLS` entry, offline tests, and `skills/<skill-name>/SKILL.md`.
   All of these files belong to `governance.mutable_paths` in `.evoloop/config.yaml`.
6. Update the dataset with `evoloop-scenarios` to assert the new tool in `expected_tool_calls` and add error-recovery cases.
   Validate the dataset and commit the updates.
7. Run `evoloop-evolve` to refine the agent until all new and existing scenarios pass at `100%`.

If you already know the exact tool contract, add the tool, fake, `DOMAIN_TOOLS` entry, and skill first.
Then define the scenarios and run `evoloop-evolve`.

Read [Complete Examples](#complete-examples) below for full walkthroughs of behavior tuning and scenario-first tool additions.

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

- **Clear a stale `.evolve-lock` file:** If an automated session terminates unexpectedly, ask your coding agent to inspect the `evoloop-evolve` session status and clear `.evoloop/.evolve-lock` before your next run.
- **Verify `skill_loaded` before you edit `SKILL.md`:** Progressive disclosure means the agent can skip `SKILL.md` on simple queries. Put high-attention rules in eager `SYSTEM_PROMPT` and `AGENTS.md`, and keep `SKILL.md` aligned.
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

#### 1.1 Define and Validate the Scenarios (`evoloop-scenarios`)

Ask your coding agent to append the two scenarios that define the expected behavior:

> *"Use `evoloop-scenarios` to add `multi_turn_unit_followup` and `service_outage_error_recovery` to `evals/datasets/weather_flows.yaml`. Require `get_temperature` on unit changes instead of manual conversion, and forbid fabricated temperatures or unit symbols during outages. Then validate the dataset."*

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

After `evoloop-scenarios` validates the dataset, run offline tests and commit the baseline before you start `evoloop-evolve`:

```bash
uv run pytest
git add evals/datasets/weather_flows.yaml
git commit -m "test: add multi-turn unit follow-up and outage scenarios"
```

#### 1.2 Run the Self-Healing Loop (`evoloop-evolve`)

Start `evoloop-evolve` with your coding agent:

> *"Run `evoloop-evolve` for up to 4 iterations to make the weather agent pass all scenarios in `evals/datasets/weather_flows.yaml`."*

Here is how the loop converges across two iterations:

1. **Iteration 1 — Evaluate (`evoloop-evaluate`):**
   - The coordinator activates `.evoloop/.evolve-lock`.
   - The Evaluate subagent runs the full suite and writes `evaluations/<ts1>/report`, `parsed.json`, `analysis.md`, and `tasks.md`.
   - Result: existing scenarios pass, while `multi_turn_unit_followup` fails `turn_assertions` (zero tool calls on turn 2) and `service_outage_error_recovery` fails `groundedness` (leaks `"°C"`).
   - `analysis.md` classifies both failures in Bucket 1 (`SYSTEM_PROMPT`) and Bucket 3 (`AGENTS.md` and `SKILL.md`).
   - The coordinator records the iteration and decides `CONTINUE`.
2. **Iteration 1 — Implement (`evoloop-implement`):**
   - A fresh Implement subagent applies **Section 1 (Code Fixes)**: consolidates two rules inside `SYSTEM_PROMPT` (`"Always call get_temperature for unit changes. Never convert manually. On tool error, name the city and state zero temperatures or units."`) and keeps `SYSTEM_PROMPT` below `120` words.
   - `evoloop-implement` verifies scope guards, runs `uv run pytest`, and commits with `Eval: evaluations/<ts1>/analysis.md`.
   - The subagent applies **Section 2 (Skill and Agent Memory Updates)** to align `AGENTS.md` and `skills/weather/SKILL.md`, then commits with the `Eval:` trailer.
   - With `targeted_rerun_before_full: true`, the subagent runs `-k "multi_turn_unit_followup or service_outage_error_recovery"` to confirm both fixes pass before it returns to the coordinator.
3. **Iteration 2 — Re-Evaluate (`evoloop-evaluate`):**
   - A fresh Evaluate subagent runs the full suite.
   - `progress.md` confirms both new scenarios pass with zero regressions on existing scenarios (`100%` pass rate).
   - The coordinator records `GOAL_REACHED`, removes `.evoloop/.evolve-lock`, and reports the final summary.

#### 1.3 Verify Audit History

Inspect the linked commits and run history:

```bash
git log --grep="Eval:" --oneline -n 5
cat evaluations/README.md
```

---

### Example 2: Add a New Skill and Tool with Scenario-First Development

**Goal:** Extend the Weather Agent with a **Packing Advice** capability that checks weather alerts before it recommends travel items.
This example starts with a failing outcome scenario.
`evoloop-evaluate` then proposes a deterministic alert tool (`get_weather_alerts`) and progressive skill (`skills/packing-advice/SKILL.md`).
You implement both with `evoloop-implement`, tighten the scenarios, and reach `100%` with `evoloop-evolve`.
Notice that `.evoloop/memory/constitution.md` stays untouched because the engineering process did not change.

#### 2.1 Define a Failing Outcome Scenario First (`evoloop-scenarios`)

Start with a scenario that captures the missing behavior without naming an unbuilt tool in `expected_tool_calls`.
Ask your coding agent to add `packing_advice_happy_path` to `evals/datasets/weather_flows.yaml`:

> *"Use `evoloop-scenarios` to add an initial outcome scenario `packing_advice_happy_path` to `evals/datasets/weather_flows.yaml`. Require weather and temperature lookups for London, expect the grounded `"flood advisory"` alert, and use `trajectory_match_mode: superset` so a new alert tool stays allowed. Then validate the dataset."*

The agent adds this scenario to `evals/datasets/weather_flows.yaml`:

```yaml
  - id: packing_advice_happy_path
    description: Recommend packing items for London using weather, temperature, and active weather alerts.
    category: happy_path
    turns:
      - "What should I pack for London tomorrow?"
    expected_tool_calls:
      - name: get_weather
        args: { city: "London" }
      - name: get_temperature
        args: { city: "London", unit: "celsius" }
    trajectory_match_mode: superset
    max_tool_calls: 4
    allow_duplicate_calls: false
    grounded_any_of:
      - ["London"]
      - ["11°C", "11.0°C"]
      - ["rain", "rainy"]
      - ["flood advisory", "Flood advisory"]
    rubric_criteria: >
      Look up weather, temperature, and active weather alerts for London.
      Recommend rain gear grounded in the 11°C rain forecast and explicitly mention the flood advisory.
```

After `evoloop-scenarios` validates the dataset against the existing `DOMAIN_TOOLS`, run offline tests and commit the failing baseline:

```bash
uv run pytest
git add evals/datasets/weather_flows.yaml
git commit -m "test: add failing packing-advice outcome scenario"
```

#### 2.2 Evaluate the Failure and Let the Agent Propose the Tool (`evoloop-evaluate`)

Ask your coding agent to run **`evoloop-evaluate`**:

> *"Run `evoloop-evaluate` against `evals/datasets/weather_flows.yaml` and produce `analysis.md` and `tasks.md`."*

The evaluation produces concrete evidence and a constitutional fix plan:

- `packing_advice_happy_path` passes existing weather tool calls, but fails `groundedness` and `response_quality` because the agent has no alert data.
- `analysis.md` places the failure in Bucket 1 (Code, Harness, and Agent Runtime) and Bucket 3 (Skill and Agent Memory Gap).
- **Principle 4 (Deterministic First)** and **Principle 6 (Tools as Typed, Injectable Contracts)** guide the fix plan in `tasks.md`.
  The agent proposes a deterministic `get_weather_alerts` tool behind `WeatherClient` instead of a prompt patch:
  - **Section 1 (Code Fixes):** Add `get_weather_alerts` to `WeatherClient` and `DefaultWeatherClient`, and register it in `create_weather_agent()`.
    Add deterministic alert fixtures to `evals/fakes.py`, add `"get_weather_alerts"` to `DOMAIN_TOOLS`, and add offline unit tests.
  - **Section 2 (Skill and Agent Memory Updates):** Add `skills/packing-advice/SKILL.md` with clear trigger rules and workflow steps.

#### 2.3 Implement the Proposed Tool, Fake, and Skill (`evoloop-implement`)

> **CAUTION:** Review `tasks.md` before you run `evoloop-implement`. Unreviewed dependencies or architectural changes, such as a Model Context Protocol (MCP) server, violate the Escalation Protocol and increase blast radius. Confirm those proposals explicitly before implementation.

Review `evaluations/<ts>/tasks.md`, then ask your coding agent to run **`evoloop-implement`**:

> *"Run `evoloop-implement` on `evaluations/<ts>/tasks.md` to implement the approved Code Fixes and Skill Updates."*

All target files (`src/**`, `evals/fakes.py`, `evals/harness.py`, `skills/**`, and `tests/test_eval_framework.py`) sit in `governance.mutable_paths`.
`evoloop-implement` applies both sections, runs `uv run pytest`, and commits each section atomically with an `Eval:` trailer:

1. **Client interface and tool (`src/my_weather_agent/client.py` and `agent.py`):**
   - Adds `get_weather_alerts(self, city: str) -> list[str]` to `WeatherClient` and `DefaultWeatherClient`.
   - Registers the `get_weather_alerts` tool in `create_weather_agent()`.
2. **Deterministic fake (`evals/fakes.py`):**
   - Returns deterministic alerts per city (`["Flood advisory"]` for `"London"` and `[]` for `"Madrid"`).
   - Raises the same outage error when `fail_mode == "service_outage"`.
3. **Harness tool set (`evals/harness.py`):**
   - Adds `"get_weather_alerts"` to `DOMAIN_TOOLS`:
     ```python
     DOMAIN_TOOLS: frozenset[str] = frozenset(
         {"get_weather", "get_temperature", "get_weather_alerts"}
     )
     ```
4. **Offline unit tests (`tests/test_eval_framework.py`):**
   - Verifies the fake alert records and outage mode locally.
5. **Initial skill file (`skills/packing-advice/SKILL.md`):**
   ```markdown
   ---
   name: packing-advice
   description: Recommend travel clothing and gear from live weather, temperature, and active weather alerts. Use whenever the user asks what to pack or wear for a trip.
   ---

   # Packing Advice Skill

   ## Behavioral Rules

   1. Call `get_weather`, `get_temperature`, and `get_weather_alerts` for packing requests.
   2. Base every item on the tool results and mention active weather alerts explicitly.
   3. Never invent temperatures, conditions, or alerts during outages.
   4. Never call `get_weather_alerts` on plain weather queries.

   ## Workflow

   1. Call `get_weather`, `get_temperature`, and `get_weather_alerts` for the target city.
   2. Recommend items grounded in the returned weather, temperature, and alerts.
   3. If any tool fails, report the outage for that city and state zero fabricated values.
   ```

#### 2.4 Tighten Scenarios for Tool Trajectory and Outages (`evoloop-scenarios`)

Now that `get_weather_alerts` exists in `DOMAIN_TOOLS`, tighten `packing_advice_happy_path` to assert the alert tool explicitly and add an outage scenario.
Ask your coding agent to run **`evoloop-scenarios`**:

> *"Use `evoloop-scenarios` to update `packing_advice_happy_path` in `evals/datasets/weather_flows.yaml` to require `get_weather_alerts` with `trajectory_match_mode: unordered`, and add `packing_advice_alerts_outage`. Then validate the dataset."*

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

After `evoloop-scenarios` validates the dataset, run offline tests and commit the updated scenarios:

```bash
uv run pytest
git add evals/datasets/weather_flows.yaml
git commit -m "test: assert alert tool trajectory and outage recovery for packing advice"
```

#### 2.5 Run the Self-Healing Loop (`evoloop-evolve`)

Launch **`evoloop-evolve`**:

> *"Run `evoloop-evolve` for up to 4 iterations to make the weather agent pass all packing-advice and existing weather scenarios."*

Here is a typical three-iteration progression for a new skill:

1. **Iteration 1 — Discover a Progressive-Disclosure Gap:**
   - The Evaluate subagent runs the suite.
   - `packing_advice_happy_path` fails `trajectory_match`: the agent calls `get_weather` and `get_temperature`, skips `get_weather_alerts`, and `analysis.md` shows `Skill loaded (SKILL.md): False`.
   - Because `skill_loaded` is `False`, `analysis.md` places the failure in Bucket 3 (Skill and Agent Memory Gap) instead of editing the skill body blindly.
   - The coordinator records the iteration and decides `CONTINUE`.
   - The Implement subagent sharpens the `description` in `skills/packing-advice/SKILL.md`, adds one routing line in `AGENTS.md` (*"For packing or clothing advice, load `skills/packing-advice/SKILL.md` and check `get_weather_alerts`."*), and commits with an `Eval:` trailer.
2. **Iteration 2 — Fix Outage Behavior Without Prompt Bloat:**
   - The Evaluate subagent runs the suite.
   - `packing_advice_happy_path` passes (`Skill loaded (SKILL.md): True`), and all existing weather scenarios remain green (confirming no cross-skill interference).
   - `packing_advice_alerts_outage` fails `response_quality`: the agent names the outage but still guesses `"umbrella and light jacket"` without data.
   - The Implement subagent updates `skills/packing-advice/SKILL.md` to forbid ungrounded packing recommendations during outages, verifies `SYSTEM_PROMPT` stays under `120` words, and commits with an `Eval:` trailer.
3. **Iteration 3 — Reach `100%`:**
   - The Evaluate subagent runs the full suite.
   - All packing-advice scenarios and all original weather scenarios pass (`100%`).
   - The coordinator records `GOAL_REACHED`, removes `.evoloop/.evolve-lock`, and reports the summary.

#### 2.6 Multi-Skill Diagnostic Tip

In Python projects, `detect_skill_loaded()` matches the substring `"SKILL.md"` by default.
When your agent has two or more skills under `skills/`, `Skill loaded (SKILL.md): True` confirms that the agent read a skill file, not which specific skill file it read.
When you diagnose routing between skills, inspect the raw tool calls in `evaluations/<ts>/report`, or extend your adapter to log the exact loaded skill path.
