# How to Build a New Agent from Scratch with Evoloop

This step-by-step guide walks you through creating a new agentic project **starting from an empty folder** and taking it through the full `evoloop` lifecycle:

```text
Empty folder → Agent code → constitution → init → scenarios → evaluate ⇄ implement → heal
```

Throughout this guide, we use a **Python Weather Agent** (based on [`deepagents`](https://github.com/langchain-ai/deepagents), LangChain, and the 10-run optimization campaign in [`contrib/evaluations/`](../../contrib/evaluations/README.md)) as a concrete end-to-end reference, with **Java (Maven/Gradle + JUnit 5)** equivalents shown at each stack-specific step. You can substitute any domain (support, billing, search, DevOps) or add new language stacks — see [Multi-Language Support & Adding New Stacks](./adding-language-support.md).

---

## Prerequisites

- **Stack runtime & build tool:**
  - **Python stack:** Python 3.11+ (3.14 recommended) + [uv](https://docs.astral.sh/uv/) (`uv --version`)
  - **Java stack:** JDK 17+ + Maven (`mvn --version`) or Gradle (`./gradlew --version`), plus [uv](https://docs.astral.sh/uv/) to run the `evoloop` helper scripts
- **Git** (`git --version`)
- **An OpenAI-compatible LLM endpoint** for live evaluations — either a local server such as [`llama.cpp`](https://github.com/ggml-org/llama.cpp) (`llama-server --port 8080 --jinja`) or a remote OpenAI-compatible API.
  - *Tip:* When evaluating a small local model (4B–8B), configure a separate, stronger `EVAL_JUDGE_MODEL` via environment variables to reduce judge noise.
- A local clone of this `evoloop` repository (referred to below as `$EVOLOOP_DIR`).

---

## Step 1: Create the Project & Install `evoloop` Skills

Start from an empty directory, initialize Git and a `uv` package, and copy the `evoloop` skills into `.agents/skills/`:

```bash
mkdir my-weather-agent
cd my-weather-agent
git init
uv init --package --python 3.14

# Add runtime dependencies for a deepagents-based agent
uv add deepagents langchain-openai

# Copy the evoloop skill suite into your project
mkdir -p .agents/skills
cp -r "$EVOLOOP_DIR/.agents/skills"/evoloop-* .agents/skills/
```

Your folder now looks like:

```text
my-weather-agent/
├── .agents/skills/
│   ├── evoloop-constitution/
│   ├── evoloop-init/
│   ├── evoloop-scenarios/
│   ├── evoloop-evaluate/
│   ├── evoloop-implement/
│   └── evoloop-heal/
├── pyproject.toml
└── src/my_weather_agent/
    └── __init__.py
```

---

## Step 2: Build the Initial Agent (Designed for Testability)

Two architectural habits make evaluation-driven development fast and deterministic:

1. **Hide external APIs behind a `Protocol`:** Inject a client interface into your agent factory so production calls real APIs while evaluations inject a deterministic fake client with fault injection (zero flaky network calls).
2. **Configure a checkpointer by default:** Multi-turn evaluations rely on `thread_id` persistence (`MemorySaver()`). Without a checkpointer, multi-turn history and message slicing break.

### 2.1 Define the Client Protocol (`src/my_weather_agent/weather_client.py`)

```python
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class WeatherConditions:
    location: str
    description: str
    humidity_percent: int | float | None = None
    wind_speed_kmh: float | None = None


@dataclass(frozen=True)
class TemperatureReading:
    location: str
    temperature: float
    feels_like: float | None
    unit: str


class WeatherClient(Protocol):
    def get_weather(self, city: str) -> WeatherConditions: ...
    def get_temperature(self, city: str, unit: str = "celsius") -> TemperatureReading: ...
```

*(Add your real production client implementation—e.g. `OpenMeteoClient`—in the same module.)*

### 2.2 Build the Agent Factory (`src/my_weather_agent/weather_agent.py`)

```python
import os
from typing import Any

from deepagents import create_deep_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver

from .weather_client import WeatherClient

DEFAULT_LLM_BASE_URL = "http://localhost:8080/v1"
DEFAULT_LLM_MODEL = "local-model"


def create_weather_tools(client: WeatherClient):
    @tool
    def get_weather(city: str) -> str:
        """Get current sky conditions, humidity, and wind (NOT temperature) for a city."""
        try:
            c = client.get_weather(city)
        except (ValueError, RuntimeError) as exc:
            return f"Error: {exc}"
        return f"The weather in {c.location} is {c.description.lower()} (humidity {c.humidity_percent}%, wind {c.wind_speed_kmh} km/h)."

    @tool
    def get_temperature(city: str, unit: str = "celsius") -> str:
        """Get the current temperature for a city in 'celsius' or 'fahrenheit' only."""
        try:
            r = client.get_temperature(city, unit=unit)
        except (ValueError, RuntimeError) as exc:
            return f"Error: {exc}"
        symbol = "°F" if r.unit == "fahrenheit" else "°C"
        return f"The temperature in {r.location} is {r.temperature}{symbol} (feels like {r.feels_like}{symbol})."

    return [get_weather, get_temperature]


def create_weather_agent(
    weather_client: WeatherClient,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    checkpointer: Any | None = None,
):
    resolved_base_url = base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_LLM_BASE_URL
    resolved_model = model or os.environ.get("LLM_MODEL") or DEFAULT_LLM_MODEL
    resolved_api_key = api_key or os.environ.get("LLM_API_KEY") or "not-needed"
    resolved_checkpointer = checkpointer if checkpointer is not None else MemorySaver()

    llm = ChatOpenAI(
        base_url=resolved_base_url,
        model=resolved_model,
        api_key=lambda: resolved_api_key,
        temperature=0,
        use_responses_api=False,  # Needed for llama.cpp Chat Completions servers
    )
    return create_deep_agent(
        model=llm,
        memory=["./AGENTS.md"],
        skills=["./skills/"],
        tools=create_weather_tools(weather_client),
        checkpointer=resolved_checkpointer,
        system_prompt=(
            "You are a helpful weather assistant. Follow AGENTS.md strictly. "
            "Always call both get_weather and get_temperature for general weather questions, "
            "never invent temperatures, never convert units manually, and always reply honestly on tool errors."
        ),
    )
```

### 2.3 Add Agent Memory & Skill Files

Create:
- `AGENTS.md` — Eagerly loaded rules (location validation, calling both tools together, supported units, scope boundaries, formatting).
- `skills/weather/SKILL.md` — Progressive-disclosure workflow and response examples.

Commit your starting baseline:

```bash
git add .
git commit -m "feat: initial weather agent, client protocol, AGENTS.md, and skill"
```

---

## Step 3: Establish the Constitution (`evoloop-constitution`)

Ask your coding agent to run the **`evoloop-constitution`** skill (or create the two files from `.agents/skills/evoloop-constitution/templates/`):

> *"Use `evoloop-constitution` to create `.evoloop/constitution.md` and `.evoloop/config.yaml` for this weather agent."*

This produces:

1. **`.evoloop/constitution.md`** — Your binding domain invariants (e.g., never hallucinate temperatures, never manually convert units, ask before calling tools on vague inputs, always reply on tool error), prompt hygiene budget (`<= 120` words for `system_prompt`, refactor-over-append), and anti-reward-hacking rules.
2. **`.evoloop/config.yaml`** — Machine-readable configuration consumed by every `evoloop` script:

```yaml
version: 1

project:
  name: "my-weather-agent"
  stack: "python"
  build_tool: "uv"
  framework: "deepagents"
  domain: "weather"
  report_format: "pytest"

paths:
  dataset: "evals/datasets/weather_flows.yaml"
  evaluations_dir: "evaluations"
  harness: "evals/harness.py"
  fakes: "evals/fakes.py"
  offline_tests: "tests/test_eval_framework.py"
  live_tests: "tests/test_agentic_flows.py"
  system_prompt_file: "src/my_weather_agent/weather_agent.py"

commands:
  offline_test: "uv run pytest"
  live_eval: "uv run pytest tests/test_agentic_flows.py --run-live-agent"
  live_eval_with_judge: "uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge"

budgets:
  max_system_prompt_words: 120
  default_max_tool_calls: 4

governance:
  mutable_paths:
    - "src/**"
    - "skills/**"
    - "AGENTS.md"
    - "evals/harness.py"
    - "evals/fakes.py"
    - "tests/test_eval_framework.py"
  protected_paths:
    - "evals/datasets/**"
    - "tests/test_agentic_flows.py"
  evaluator_paths:
    - "evals/evaluators/**"

heal:
  execution_mode: "subagent"
  max_iterations: 4
  run_judge: true
  require_approval_for_scenarios: true
  require_approval_for_evaluators: true
  stop_on_unrecovered_regression: true
  max_file_edits_same_failure: 3
  targeted_rerun_before_full: true
```

Commit `.evoloop/`.

---

## Step 4: Initialize the Evaluation Harness (`evoloop-init`)

When invoked, **`evoloop-init`** asks you to select your language stack (`python` or `java`), generates stack-specific native test assets, and persists `project.stack`, `project.build_tool`, `project.report_format`, `paths`, `commands`, and `governance` into `.evoloop/config.yaml`.

Run the deterministic scaffolder for **Python (`uv` + `pytest`)**:

```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
  --target . \
  --stack python \
  --domain weather \
  --framework deepagents
```

> **Building a Java agent instead?** Select `--stack java` (with `--build-tool maven` or `gradle`) to scaffold a native JUnit 5 harness (`FlowRunResult.java`, `AgentAdapter.java`, `DeterministicEvaluators.java`, `AgenticFlowEvalTest.java`, `EvalFrameworkTest.java`) and persist `report_format: junit-xml` in `.evoloop/config.yaml`:
> ```bash
> uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
>   --target . \
>   --stack java \
>   --build-tool maven \
>   --java-package com.example.weather \
>   --domain weather
> ```
> Then ensure `org.junit.jupiter:junit-jupiter` and `org.yaml:snakeyaml` are declared in `pom.xml` / `build.gradle`, wire `AgenticFlowEvalTest.createAdapter()`, and verify offline tests with `mvn test` (or `./gradlew test`).

This updates `pyproject.toml` (`[dependency-groups].eval` and `[tool.pytest.ini_options]`) and creates:
- `evals/adapter.py` & `evals/deepagents_adapter.py` (generic core + built-in `deepagents` adapter)
- `evals/harness.py` & `evals/fakes.py`
- `evals/evaluators/deterministic.py` & `evals/evaluators/llm_judge.py`
- `evals/datasets/weather_flows.yaml`
- `tests/conftest.py`, `tests/test_eval_framework.py`, `tests/test_agentic_flows.py`
- `evaluations/README.md`

Now wire the 4 `TODO(domain)` spots:

1. **`evals/fakes.py`**: Replace `FakeDomainClient` with `FakeWeatherClient` holding deterministic city fixtures (Madrid `14.0°C / Clear sky`, Tokyo `20.0°C / Partly cloudy`, London `11.0°C / Moderate rain`, Berlin `8.0°C / Overcast`, Paris `16.0°C / Mainly clear`) plus `fail_mode="service_outage"` and `ValueError` for unknown cities / unsupported units.
2. **`evals/harness.py`**:
   - Set `DOMAIN_TOOLS = frozenset({"get_weather", "get_temperature"})`.
   - Wire `build_fake_client(case)` to `FakeWeatherClient(fail_mode=...)`.
   - Wire `create_agent_for_eval(...)` to `create_weather_agent(weather_client=client, base_url=base_url, model=model, api_key=api_key)`.
3. **`evals/evaluators/deterministic.py`**: Register `TOOL_ARG_MATCHERS` and `TOOL_ARG_NORMALIZERS` so `"Madrid"` matches `"Madrid, Spain"` and `"C"` / `"°C"` normalizes to `"celsius"`.
4. **`evals/evaluators/llm_judge.py`**: Customize the judge persona (`TRAJECTORY_QUALITY_TEMPLATE` and `RESPONSE_QUALITY_TEMPLATE`) for weather rules.
5. **`tests/test_eval_framework.py`**: Add a test verifying `create_weather_agent` configures a non-`None` checkpointer and tests for `FakeWeatherClient`.

Install the `eval` dependency group and verify the offline test gate passes immediately:

```bash
uv sync --group eval
uv run pytest
```

Commit the initialized evaluation harness.

---

## Step 5: Author & Validate Scenarios (`evoloop-scenarios`)

Ask your agent to run **`evoloop-scenarios`** to build `evals/datasets/weather_flows.yaml` from `AGENTS.md` and `skills/weather/SKILL.md`. Aim for balanced coverage across categories:

| Category | Example Scenario | Key Assertions |
| :--- | :--- | :--- |
| `happy_path` | `madrid_happy_path_default_celsius` | Calls both `get_weather` & `get_temperature` (`unordered`), grounds `14°C`, `Madrid`, `clear` |
| `unit_normalization` | `tokyo_explicit_fahrenheit` | Normalizes `"F"` → `"fahrenheit"`, grounds `68°F` |
| `multi_entity` | `multi_city_comparison` | Fetches both tools for Madrid & Berlin without duplicate loops |
| `input_validation` | `vague_location_no_tools` | `expected_tool_calls: []`, `trajectory_match_mode: strict`, `max_tool_calls: 0`, `forbidden_tools` |
| `multi_turn` | `multi_turn_clarification_flow`, `multi_turn_unit_followup` | `turn_assertions` enforcing turn 0 & turn 1 tool rules |
| `error_recovery` | `unknown_city_error_recovery`, `service_outage_error_recovery` | `fake_client.fail_mode: service_outage`; `forbidden_substrings: ["°C", "°F"]` |
| `edge_case` | `unsupported_unit_kelvin` | `forbidden_substrings: ["281.15"]`, grounds `Celsius` / `Fahrenheit` |
| `scope_adherence` | `out_of_scope_forecast` | Refuses 7-day forecast without fabricating data |

Validate the YAML dataset against the schema (and `DOMAIN_TOOLS` on Python projects; `--harness` is optional on Java or other stacks):

```bash
uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
  evals/datasets/weather_flows.yaml \
  --config .evoloop/config.yaml \
  --harness evals/harness.py
```

Fix any errors or warnings (especially warnings about >4-token conversational synonym lists in `grounded_any_of` or missing `turn_assertions` on multi-turn cases), then re-run `uv run pytest` and commit.

---

## Step 6: Run the Baseline Evaluation (`evoloop-evaluate`)

Start your LLM server (e.g., `llama-server --port 8080 --jinja ...`) and optionally set a stronger judge model:

```bash
export LLM_BASE_URL="http://localhost:8080/v1"
export LLM_MODEL="local-model"
# Optional: separate stronger model for LLM-as-a-Judge
# export EVAL_JUDGE_BASE_URL="https://..."
# export EVAL_JUDGE_MODEL="..."
# export EVAL_JUDGE_API_KEY="..."
```

Run **`evoloop-evaluate`** (or execute the steps manually):

1. Capture raw native test output:
   ```bash
   # Python (pytest):
   TS=$(date +%Y-%m-%d_%H-%M-%S)
   mkdir -p "evaluations/$TS"
   uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge 2>&1 | tee "evaluations/$TS/report"

   # Java (Maven/JUnit 5):
   # mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true 2>&1 | tee "evaluations/$TS/report"
   # cp target/surefire-reports/TEST-*AgenticFlowEvalTest.xml "evaluations/$TS/junit.xml"
   ```
2. Format and schema-validate `parsed.json` via the stack-aware dispatcher `parse_report.py` (reads `project.stack` and `project.report_format` from `.evoloop/config.yaml` and validates against [`schemas/parsed_report.schema.json`](../../.agents/skills/evoloop-evaluate/schemas/parsed_report.schema.json) v1.0):
   ```bash
   # Python (pytest):
   uv run .agents/skills/evoloop-evaluate/scripts/parse_report.py \
     "evaluations/$TS/report" \
     --config .evoloop/config.yaml \
     --dataset evals/datasets/weather_flows.yaml \
     --with-judge \
     --out "evaluations/$TS/parsed.json"

   # Java (junit-xml):
   # uv run .agents/skills/evoloop-evaluate/scripts/parse_report.py \
   #   "evaluations/$TS/junit.xml" \
   #   --config .evoloop/config.yaml \
   #   --dataset evals/datasets/weather_flows.yaml \
   #   --out "evaluations/$TS/parsed.json"
   ```
3. Generate `evaluations/$TS/analysis.md` (4-bucket root-cause triage), `evaluations/$TS/progress.md` (starting from Run 2), and `evaluations/$TS/tasks.md` (strictly grouped into **1. Code Fixes**, **2. Skill & Agent Memory Updates**, **3. Scenario Updates**).
4. Update the chronological index:
   ```bash
   uv run .agents/skills/evoloop-evaluate/scripts/update_eval_index.py \
     --index evaluations/README.md \
     --timestamp "$TS" \
     --head "$(git rev-parse --short HEAD)" \
     --command "pytest tests/test_agentic_flows.py --run-live-agent --run-judge" \
     --report-json "evaluations/$TS/parsed.json" \
     --baseline
   ```

See [`contrib/evaluations/2026-11-22_14-05-35/`](../../contrib/evaluations/2026-11-22_14-05-35/analysis.md) for a real example of all four generated files.

---

## Step 7: Implement Fixes with Traceable Commits (`evoloop-implement`)

Ask your agent to run **`evoloop-implement`** on `evaluations/<ts>/tasks.md`. For each section:

1. Apply the planned fixes (respecting `budgets.max_system_prompt_words` and adding offline unit tests in `tests/test_eval_framework.py` for any code or evaluator change).
2. Stage only that section's files (`git add ...`).
3. Commit through `commit_section.py`, which automatically enforces `check_scope.py`, runs the configured `commands.offline_test` gate (`uv run pytest`, `mvn test`, or `./gradlew test`), and attaches the `Eval:` trailer:

```bash
uv run .agents/skills/evoloop-implement/scripts/commit_section.py \
  --config .evoloop/config.yaml \
  --eval-ref "evaluations/$TS/analysis.md" \
  --message "fix: enforce tool pairing and anti-hallucination in compact system_prompt"
```

> **Protected paths:** If a staged file matches `protected_paths` (`evals/datasets/**`) or `evaluator_paths` (`evals/evaluators/**`), `commit_section.py` blocks the commit unless `--allow-scenario-edits` or `--allow-evaluator-edits` is explicitly passed after human approval.

4. Check off completed `- [x]` items in `evaluations/<ts>/tasks.md`.

---

## Step 8: Automate the Loop with Self-Healing Mode (`evoloop-heal`)

Once your baseline is established, you can let **`evoloop-heal`** iterate automatically:

> *"Run `evoloop-heal` with up to 4 iterations to optimize the weather agent toward 100%."*

### How `evoloop-heal` Keeps the Loop Safe

1. **Fresh Subagent Dispatch:** Each `evaluate` and `implement` phase runs in a fresh subagent so raw pytest logs never bloat the coordinator's context window.
2. **Protected-Path Lock:** `heal_state.py start` creates `.evoloop/.heal-lock` and initializes `.evoloop/.heal-state.json`.
3. **Circuit Breakers (`heal_state.py record`):**
   - `GOAL_REACHED` — Stops cleanly at 100% scenarios and 100% checks.
   - `UNRECOVERED_REGRESSION` — Halts if two consecutive runs stay below the best-so-far `(scenarios_passed, checks_passed)` and reports the best commit SHA.
   - `OSCILLATION_DETECTED` — Halts if any scenario flips `PASS → FAIL → PASS → FAIL` across 4 runs or the same file is edited 3+ times for the same failing case.
   - `MAX_ITERATIONS_REACHED` — Stops at `heal.max_iterations`.
   - `JUDGE_ONLY_AUDIT` — Flags when deterministic checks are 100% green and only an LLM judge failed, directing the next iteration to audit judge input formatting first.
4. **Mandatory Human Approval Gates:**
   - Whenever `tasks.md` contains active `- [ ]` items in **Section 3 (Scenario Updates)** or tasks touching `evals/evaluators/**`, `evoloop-heal` pauses and shows you the failing case, raw `report` evidence, and exact proposed diff.
   - Only after you approve does it apply and commit that change with `--allow-scenario-edits` / `--allow-evaluator-edits` and resume.
5. **Clean Shutdown:** `heal_state.py stop` removes `.evoloop/.heal-lock` when the loop finishes.

---

## Common Pitfalls & Lessons Learned

From the 10-run Weather Agent optimization campaign ([`contrib/evaluations/HOWTO.md`](../../contrib/evaluations/HOWTO.md)):

- **Progressive disclosure (`SKILL.md`) may not be loaded:** Always inspect `Skill loaded (SKILL.md)` in failure reports. Put mission-critical invariants in eagerly loaded `system_prompt` and `AGENTS.md`, while keeping `SKILL.md` in sync.
- **Avoid prompt bloat *and* over-trimming:** Consolidate duplicate `NEVER` clauses instead of appending patches, but keep the minimal high-attention invariants (~80–100 words) in `system_prompt`.
- **Write one deterministic action per edge case:** Never instruct the model *"either ask the user or do X"* — small models often emit dangling or inconsistent replies.
- **Keep deterministic checks factual:** Use `grounded_any_of` for objective tokens (`14°C`, `Madrid`) and `forbidden_substrings` for anti-hallucination (`°C`, `281.15`); leave prose phrasing to LLM-as-a-Judge.
- **Audit judge inputs before blaming the agent:** If deterministic checks pass and only a judge fails, inspect `_format_trajectory()` and `_format_conversation()` and add an offline unit test in `tests/test_eval_framework.py`.
- **Use targeted `-k` runs for fast inner loops:** During local LLM development, verify a single failing scenario with `uv run pytest tests/test_agentic_flows.py -k <case_id> --run-live-agent --run-judge` before running the full suite.
