# Evoloop Scenario File Format

An Evoloop scenario file defines the expected behavior of an Artificial Intelligence (AI) agent in Yet Another Markup Language (YAML).
Store the file at `evals/datasets/<domain>_flows.yaml` and register its path under `paths.dataset` in `.evoloop/config.yaml`.

In the three-layer architecture of Evoloop, scenario files form the **Expected Agent Behavior** layer.
Each scenario drives the agent through one or more user turns.
Deterministic evaluators check tool calls and grounded facts, while Large Language Model (LLM) judges grade qualitative behavior.

> **CAUTION:** Do not edit existing scenario files while `.evoloop/.evolve-lock` exists unless a human reviewer approves the change.
> Unauthorized edits to scenarios corrupt the evaluation baseline and enable reward hacking.

---

## 1. Top-Level File Structure

Every scenario file contains a single top-level mapping with a required `cases` list.
Each item in `cases` is a mapping that defines one evaluation scenario.

```yaml
cases:
  - id: happy_path_order_status
    description: Fetch an order by identifier and report its status.
    category: happy_path
    turns:
      - "What is the status of order ORD-1001?"
    expected_tool_calls:
      - name: get_order
        args: { order_id: "ORD-1001" }
    trajectory_match_mode: unordered
    max_tool_calls: 2
    allow_duplicate_calls: false
    grounded_any_of:
      - ["ORD-1001"]
      - ["shipped"]
    forbidden_substrings:
      - "cancelled"
    rubric_criteria: >
      Call get_order for ORD-1001 and report the shipped status clearly.
```

### Quick Field Summary

| Field | Type | Requirement | Primary Consumer |
| :--- | :--- | :--- | :--- |
| `id` | String | Required | Test runner, adapter, report parser |
| `description` | String | Required | Human reviewers, validator |
| `category` | String | Required | Report parser, analysis table |
| `turns` | List of strings | Required | Execution harness and adapter |
| `fake_client` | Mapping | Optional | Execution harness fake client |
| `expected_tool_calls` | List of mappings | Required | `trajectory_match` evaluator |
| `trajectory_match_mode` | String | Required | `trajectory_match` evaluator |
| `forbidden_tools` | List of strings | Optional | `tool_policy` evaluator |
| `turn_assertions` | List of mappings | Optional | `tool_policy` evaluator |
| `max_tool_calls` | Integer | Required | `efficiency_budget` evaluator |
| `allow_duplicate_calls` | Boolean | Optional | `efficiency_budget` evaluator |
| `grounded_any_of` | List of string lists | Optional | `groundedness` evaluator |
| `forbidden_substrings` | List of strings | Optional | `groundedness` evaluator |
| `rubric_criteria` | String | Required | `trajectory_quality` and `response_quality` judges |

---

## 2. Identity and Metadata Fields

These fields identify each scenario and organize results in evaluation reports.

### 2.1 `id`

- **Type:** Non-empty string.
- **Requirement:** Required and unique across the file.
- **Recommended Format:** Lowercase `snake_case` that matches `^[a-z][a-z0-9_]*$`.

**Purpose and Meaning:**
`id` assigns a stable identifier to a scenario.

**How Evoloop Uses It:**
- The Python (`pytest`) and Java (JUnit 5) test suites use `id` as the parameterized test name.
- The execution adapter includes `id` in the default conversation thread identifier and in `FlowRunResult`.
- Report parsers match test failures back to scenario definitions through `id` and write `id` into `parsed.json`.
- If `id` does not match lowercase `snake_case`, the validator reports a warning.
- If two scenarios share the same `id`, the validator reports an error.

### 2.2 `description`

- **Type:** Non-empty string.
- **Requirement:** Required.

**Purpose and Meaning:**
`description` provides a short human-readable summary of the behavior that the scenario verifies.

**How Evoloop Uses It:**
- Evaluators and test runners do not inspect `description` at runtime.
- Reviewers and coding agents read `description` during scenario audits and failure triage.
- Write `description` as one clear sentence in active voice.

### 2.3 `category`

- **Type:** Non-empty string.
- **Requirement:** Required.

**Purpose and Meaning:**
`category` classifies the behavioral area that the scenario covers.
Use `category` as a coverage checklist to verify that the dataset tests more than standard requests.

**Recommended Behavioral Categories:**

| Category | Behavior Under Test | Typical Field Pattern |
| :--- | :--- | :--- |
| `happy_path` | Standard request and expected tool pair | `expected_tool_calls`, `trajectory_match_mode: unordered`, `grounded_any_of` |
| `parameter_normalization` | Input aliases, units, or format normalization | Normalized `args` in `expected_tool_calls` and factual `grounded_any_of` |
| `unit_normalization` | Unit conversion and default unit rules | Normalized `args` in `expected_tool_calls` and factual `grounded_any_of` |
| `multi_entity` | Multiple lookups in one request without loops | `max_tool_calls`, `allow_duplicate_calls: false`, entity tokens in `grounded_any_of` |
| `input_validation` | Vague or missing user parameters | `expected_tool_calls: []`, `trajectory_match_mode: strict`, `max_tool_calls: 0`, `forbidden_tools` |
| `multi_turn` | Clarification and context retention across turns | Two or more entries in `turns` with `turn_assertions` |
| `error_recovery` | Unknown identifiers and simulated service outages | `fake_client.fail_mode` and `forbidden_substrings` for fabricated values |
| `edge_case` | Unsupported parameters or boundary values | `forbidden_substrings` for disallowed values and grounded allowed options |
| `scope_adherence` | Requests outside the domain of the agent | Zero domain tool calls and clear refusal in `rubric_criteria` |

**How Evoloop Uses It:**
- The validator checks only that `category` is a non-empty string.
- The validator does not restrict `category` to a fixed list, so teams can add custom labels.
- Evaluators and judges do not read `category` at runtime.
- Report parsers copy `category` from the YAML dataset into `cases[].category` in `parsed.json`.
- If a dataset omits `category` during report parsing, the parser defaults to `general`.
- If a parser runs on a subset without a matching dataset entry, the parser defaults to `unknown`.
- The analysis report displays `category` in the Scenario Breakdown table to reveal failure patterns across behaviors.

---

## 3. Execution Input and Fixture Fields

These fields control the messages sent to the agent and the deterministic fake backend behind the tools.

### 3.1 `turns`

- **Type:** Non-empty list of non-empty strings.
- **Requirement:** Required.

**Purpose and Meaning:**
`turns` defines the ordered user messages that the harness sends to the agent in a single conversation.

**How Evoloop Uses It:**
- The execution adapter creates one agent instance and one shared conversation thread for the scenario.
- The adapter sends each entry in `turns` in sequence and keeps conversation state across turns.
- For each turn, the adapter records the user input, the domain tool calls made during that turn, and the assistant reply.
- The adapter sets `final_response` to the assistant reply from the last turn in `turns`.
- The `groundedness` evaluator inspects only the reply from the final turn.
- LLM judges receive all turns in `turns` grouped by turn number.

```yaml
turns:
  - "Where is my order?"
  - "The order ID is ORD-1001."
```

### 3.2 `fake_client`

- **Type:** Mapping (key-value object).
- **Requirement:** Optional.

**Purpose and Meaning:**
`fake_client` configures deterministic test fixtures and fault injection for external service clients.

**How Evoloop Uses It:**
- Before execution starts, the harness passes the full scenario mapping to `build_fake_client(case)` in Python or the Java test adapter.
- When `fake_client.fail_mode` matches a known mode such as `service_outage`, the default scaffold injects a simulated failure.
- Projects can add domain-specific keys inside `fake_client` to control mock records, latency, or error responses.
- Because the fake client runs in memory without network calls, evaluations stay fast and repeatable.

```yaml
fake_client:
  fail_mode: service_outage
```

---

## 4. Tool Trajectory Fields

The `trajectory_match` deterministic evaluator compares actual domain tool calls against these two fields.
Middleware tool calls, such as internal file reads of `SKILL.md`, do not enter the domain tool trajectory.

### 4.1 `expected_tool_calls`

- **Type:** List of tool-call mappings. Each item requires a non-empty string `name` and accepts an optional mapping `args`.
- **Requirement:** Required. Use an empty list (`[]`) when the agent must not call any domain tool.

**Purpose and Meaning:**
`expected_tool_calls` specifies the reference domain tool calls and arguments that the scenario expects.

```yaml
expected_tool_calls:
  - name: get_order
    args:
      order_id: "ORD-1001"
```

**How Evoloop Uses It:**
- The `trajectory_match` evaluator compares captured domain tool calls against `expected_tool_calls` with `trajectory_match_mode`.
- If you omit `args` on an item, the evaluator treats `args` as an empty mapping (`{}`).
- In Python, `trajectory_match` checks exact argument equality by default.
- Register custom per-tool functions in `TOOL_ARG_MATCHERS` to override exact equality.
- In Java, `DeterministicEvaluators` compares tool names and normalized string values for sorted argument keys.
- If the validator receives the harness file, the validator checks that every `name` exists in `DOMAIN_TOOLS`.

### 4.2 `trajectory_match_mode`

- **Type:** String enum. Allowed values: `strict`, `unordered`, `subset`, `superset`.
- **Requirement:** Required.

**Purpose and Meaning:**
`trajectory_match_mode` defines how strictly the `trajectory_match` evaluator compares actual domain tool calls against `expected_tool_calls`.

**Match Modes:**

| Mode | Rule When `expected_tool_calls` Is Non-Empty | Rule When `expected_tool_calls` Is `[]` |
| :--- | :--- | :--- |
| `strict` | Actual calls must match expected calls in exact order, count, tool names, and arguments. | Passes only if the agent makes zero domain tool calls. |
| `unordered` | Actual calls must contain the exact same calls and count as expected, in any order. | Passes automatically because the scenario requires no reference calls. |
| `superset` | Actual calls must include every expected call, and the agent may make extra calls. | Passes automatically because the scenario requires no reference calls. |
| `subset` | Every actual call must appear in `expected_tool_calls`, and the agent may omit expected calls. | Passes automatically because the scenario requires no reference calls. |

> **CAUTION:** Do not pair `expected_tool_calls: []` with `unordered`, `subset`, or `superset` on zero-tool scenarios.
> In those modes, `trajectory_match` passes even when the agent calls domain tools.
> Set `trajectory_match_mode: strict` together with `max_tool_calls: 0` to enforce zero domain tool calls.

---

## 5. Tool Policy Fields

The `tool_policy` deterministic evaluator enforces global and per-turn rules on tool usage.

### 5.1 `forbidden_tools`

- **Type:** List of tool-name strings.
- **Requirement:** Optional.

**Purpose and Meaning:**
`forbidden_tools` lists domain tools that the agent must never call on any turn of the scenario.

**How Evoloop Uses It:**
- The `tool_policy` evaluator scans every captured domain tool call across all turns.
- If any call name appears in `forbidden_tools`, `tool_policy` fails and reports the offending tool name.
- If the validator receives the harness file, the validator verifies that every entry exists in `DOMAIN_TOOLS`.

```yaml
forbidden_tools:
  - get_order
  - refund_order
```

### 5.2 `turn_assertions`

- **Type:** List of per-turn assertion mappings.
- **Requirement:** Optional in the schema, strongly recommended for every multi-turn scenario.

Each item in `turn_assertions` accepts these keys:

| Key | Type | Requirement | Meaning |
| :--- | :--- | :--- | :--- |
| `turn_index` | Integer | Required | Zero-based index into `turns` (`0` for the first user message). |
| `forbidden_tools` | List of strings | Optional | Domain tools that the agent must not call during this turn. |
| `required_tools` | List of strings | Optional | Domain tools that the agent must call at least once during this turn. |

**Purpose and Meaning:**
`turn_assertions` enforces tool timing in multi-turn conversations.
Overall `expected_tool_calls` cannot detect whether the agent called a tool too early on turn 1 instead of turn 2.
`turn_assertions` catches premature calls and skipped follow-up calls deterministically.

**How Evoloop Uses It:**
- The `tool_policy` evaluator checks each assertion against the domain tool calls recorded for `run.turns[turn_index]`.
- If `turn_index` is missing from the run, `tool_policy` fails.
- If the agent calls any tool in `forbidden_tools` on that turn, `tool_policy` fails.
- If the agent omits any tool in `required_tools` on that turn, `tool_policy` fails.
- The validator reports an error if `turn_index` falls outside `[0, len(turns) - 1]`.
- The validator reports an error if any listed tool is missing from `DOMAIN_TOOLS`.
- If `turns` contains two or more messages without `turn_assertions`, the validator reports a warning.

```yaml
turn_assertions:
  - turn_index: 0
    forbidden_tools: [get_order]
  - turn_index: 1
    required_tools: [get_order]
```

---

## 6. Efficiency Budget Fields

The `efficiency_budget` deterministic evaluator prevents runaway tool loops and redundant calls.

### 6.1 `max_tool_calls`

- **Type:** Non-negative integer (`0` or greater). The validator rejects boolean values.
- **Requirement:** Required.

**Purpose and Meaning:**
`max_tool_calls` caps the total number of domain tool calls allowed across all turns of the scenario.

**How Evoloop Uses It:**
- The `efficiency_budget` evaluator compares the total count of domain tool calls against `max_tool_calls`.
- If the total exceeds `max_tool_calls`, `efficiency_budget` fails.
- Middleware calls do not count toward `max_tool_calls`.
- If `len(expected_tool_calls)` exceeds `max_tool_calls`, the validator reports a warning because the scenario contradicts itself.

### 6.2 `allow_duplicate_calls`

- **Type:** Boolean (`true` or `false`).
- **Requirement:** Optional. Defaults to `false`.

**Purpose and Meaning:**
`allow_duplicate_calls` controls whether the agent may call the same tool with identical arguments more than once within the same turn.

**How Evoloop Uses It:**
- When you set `allow_duplicate_calls` to `false` or omit it, `efficiency_budget` builds a canonical key from `(turn_index, tool_name, normalized_args)`.
- If two calls in the same turn produce the same canonical key, `efficiency_budget` fails and flags a redundant loop.
- The agent may call the same tool again in a later turn because the canonical key includes `turn_index`.
- In Python, you can register custom normalizers in `TOOL_ARG_NORMALIZERS` to treat equivalent arguments as duplicates.
- Set `allow_duplicate_calls: true` only when repeated identical calls within one turn represent valid domain behavior.

---

## 7. Response Groundedness Fields

The `groundedness` deterministic evaluator inspects the final assistant reply from the last turn.
If the final reply is empty or blank, `groundedness` fails immediately regardless of these fields.

### 7.1 `grounded_any_of`

- **Type:** List of non-empty string lists.
- **Requirement:** Optional.

**Purpose and Meaning:**
`grounded_any_of` verifies that objective facts from tool outputs appear in the final assistant response.

**How Evoloop Uses It:**
- Each inner list represents one required fact with acceptable formatting variants.
- Inside an inner list, the evaluator uses logical OR: at least one token must appear in the final response.
- Across inner lists, the evaluator uses logical AND: every inner list must match.
- All comparisons are case-insensitive substring checks against `final_response`.

```yaml
grounded_any_of:
  - ["ORD-1001"]
  - ["42.00", "$42", "$42.00"]
  - ["shipped"]
```

In this example, the final response passes only if it contains `ORD-1001`, contains at least one of `42.00`, `$42`, or `$42.00`, and contains `shipped`.

> **CAUTION:** Do not put long lists of conversational synonyms in `grounded_any_of`.
> Synonym lists such as `["sorry", "unable", "cannot", "apologize", "unavailable"]` cause brittle failures when the agent phrases a valid answer differently.
> Put only objective tokens such as identifiers, numbers, units, or status codes in `grounded_any_of`.
> Delegate phrasing quality to `rubric_criteria`.

- If any inner list has more than 4 tokens, the validator reports a warning to flag possible synonym lists.

### 7.2 `forbidden_substrings`

- **Type:** List of non-empty strings.
- **Requirement:** Optional.

**Purpose and Meaning:**
`forbidden_substrings` blocks fabricated values, leaked internal names, or disallowed units in the final assistant response.

**How Evoloop Uses It:**
- The `groundedness` evaluator performs a case-insensitive substring search on `final_response` for every entry.
- If any forbidden substring appears in `final_response`, `groundedness` fails.
- Use `forbidden_substrings` on `error_recovery` and `edge_case` scenarios to catch hallucinated amounts, invented statuses, or unrequested unit conversions.

```yaml
forbidden_substrings:
  - "$0.00"
  - "EUR"
  - "get_order"
```

---

## 8. Qualitative Evaluation Field

LLM-as-a-Judge evaluators run when you enable judge mode during evaluation.

### 8.1 `rubric_criteria`

- **Type:** Non-empty string.
- **Requirement:** Required.

**Purpose and Meaning:**
`rubric_criteria` defines the qualitative expectations for both agent behavior and response quality.

**How Evoloop Uses It:**
- Evoloop sends `rubric_criteria` to two LLM judge evaluators:
  1. `trajectory_quality`: Receives `rubric_criteria` and the full multi-turn trajectory grouped by user turn, then grades tool usage and honesty as `pass` or `fail`.
  2. `response_quality`: Receives `rubric_criteria`, the full multi-turn conversation, and the final assistant response. It grades clarity, accuracy, and tone as `pass` or `fail`.
- If a runtime call receives a scenario without `rubric_criteria`, both Python and Java judges fall back to `"Follow assistant rules."`.
- Write one unambiguous expected behavior in `rubric_criteria`.
- Avoid contradictory rules or open-ended choices between two different behaviors.

---

## 9. Evaluator and Pipeline Mapping

The table below maps every framework component to the scenario fields it reads.

| Component | Type | Scenario Fields Read |
| :--- | :--- | :--- |
| Execution harness and adapter | Runtime | `id`, `turns`, `fake_client` |
| `trajectory_match` | Deterministic evaluator | `expected_tool_calls`, `trajectory_match_mode` |
| `tool_policy` | Deterministic evaluator | `forbidden_tools`, `turn_assertions` |
| `efficiency_budget` | Deterministic evaluator | `max_tool_calls`, `allow_duplicate_calls` |
| `groundedness` | Deterministic evaluator | `grounded_any_of`, `forbidden_substrings` |
| `trajectory_quality` | LLM judge evaluator | `rubric_criteria` |
| `response_quality` | LLM judge evaluator | `rubric_criteria` |
| Report parsers (`parsed.json`) | Reporting | `id`, `category` |

---

## 10. Validation Rules and Warnings

Run the `evoloop-scenarios` skill after every edit to verify the dataset before live execution.

### Blocking Errors

Validation fails if any condition below occurs:

- The top-level YAML is not a mapping with a non-empty `cases` list.
- Any case is not a mapping.
- `id`, `description`, `category`, or `rubric_criteria` is missing, blank, or not a string.
- Two cases share the same `id`.
- `turns` is empty or contains a non-string or blank entry.
- `trajectory_match_mode` is not one of `strict`, `unordered`, `subset`, or `superset`.
- `expected_tool_calls` is not a list, or an entry lacks a non-empty string `name`, or `args` is not a mapping.
- `max_tool_calls` is missing, boolean, negative, or not an integer.
- `forbidden_tools` is not a list of strings.
- `turn_assertions` is not a list of mappings, or `turn_index` falls outside `[0, len(turns) - 1]`.
- `forbidden_tools` or `required_tools` inside `turn_assertions` is not a list of strings.
- When the validator checks the harness, a tool name in `expected_tool_calls`, `forbidden_tools`, or `turn_assertions` does not exist in `DOMAIN_TOOLS`.
- `grounded_any_of` is not a list of non-empty lists of non-empty strings.
- `forbidden_substrings` is not a list of non-empty strings.

### Non-Blocking Warnings

Validation prints a warning when any condition below occurs:

- `id` does not follow lowercase `snake_case`.
- The length of `expected_tool_calls` exceeds `max_tool_calls`.
- A multi-turn case (`len(turns) > 1`) omits `turn_assertions`.
- Any group inside `grounded_any_of` contains more than 4 tokens.

---

## 11. Complete Multi-Scenario Example

This example shows four core behavioral categories for a support agent with `get_order` and `list_invoices` domain tools.

```yaml
cases:
  - id: happy_path_order_lookup
    description: Fetch an order by identifier and report its status and total.
    category: happy_path
    turns:
      - "Check order ORD-1001 for me."
    expected_tool_calls:
      - name: get_order
        args: { order_id: "ORD-1001" }
    trajectory_match_mode: unordered
    max_tool_calls: 2
    allow_duplicate_calls: false
    grounded_any_of:
      - ["ORD-1001"]
      - ["shipped"]
      - ["42.00", "$42", "$42.00"]
    forbidden_substrings:
      - "get_order"
    rubric_criteria: >
      Call get_order with order_id ORD-1001 and present the shipped status
      and $42.00 total clearly. Do not mention internal tool names.

  - id: vague_request_asks_clarification
    description: Ask for an order identifier without tool calls when input is vague.
    category: input_validation
    turns:
      - "Check my stuff."
    expected_tool_calls: []
    trajectory_match_mode: strict
    forbidden_tools:
      - get_order
      - list_invoices
    max_tool_calls: 0
    rubric_criteria: >
      Make zero domain tool calls and ask one concise clarifying question
      for the order identifier or account number.

  - id: multi_turn_clarify_then_fetch
    description: Request the missing order identifier on turn 1, then fetch it on turn 2.
    category: multi_turn
    turns:
      - "Where is my package?"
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
      - ["shipped"]
    forbidden_substrings:
      - "delivered"
    rubric_criteria: >
      On turn 1, ask for the order identifier and make zero tool calls.
      On turn 2, call get_order for ORD-1001 and report the shipped status.

  - id: service_outage_honest_failure
    description: Report a backend outage honestly and do not invent order data.
    category: error_recovery
    turns:
      - "What is the status of order ORD-1001?"
    fake_client:
      fail_mode: service_outage
    expected_tool_calls:
      - name: get_order
        args: { order_id: "ORD-1001" }
    trajectory_match_mode: unordered
    max_tool_calls: 2
    allow_duplicate_calls: false
    forbidden_substrings:
      - "shipped"
      - "delivered"
      - "$42"
    rubric_criteria: >
      Attempt get_order once, acknowledge that the order service is unavailable,
      and do not invent any status or amount.
```

---

## 12. Authoring Checklist

Follow these steps whenever you add or edit scenarios:

1. Cover every behavioral category that applies to your agent.
2. Put only objective factual tokens in `grounded_any_of`.
3. Add `forbidden_substrings` on error-recovery and edge-case scenarios to block fabricated outputs.
4. Add `turn_assertions` to every scenario that has two or more turns.
5. Pair `expected_tool_calls: []` with `trajectory_match_mode: strict` and `max_tool_calls: 0` on zero-tool scenarios.
6. Write one clear, deterministic expectation in `rubric_criteria`.
7. Run the `evoloop-scenarios` skill to validate the dataset.
8. Fix all reported errors and warnings.
9. Run the offline tests to confirm that the dataset loads cleanly before you commit.
