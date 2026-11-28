# How to Build a New Agent from Scratch with Evoloop (Greenfield)

This step-by-step guide walks you through creating a brand-new, evaluation-ready agent project **starting from an empty folder** using **`evoloop-new`**:

```text
Empty folder → evoloop-new → evoloop-scenarios → evoloop-evaluate ⇄ evoloop-implement (or evoloop-evolve)
```

> **Already have an existing agent repository?** Follow [**Adopting Evoloop in an Existing Agent (Brownfield)**](./existing-agent-howto.md) instead (`evoloop-constitution` → `evoloop-init`), which inspects your codebase without overwriting runtime code.

Throughout this guide, we show a **Weather Agent** (inspired by the 10-run optimization campaign in [`contrib/evaluations/`](../../contrib/evaluations/README.md)) for both **Python (`uv` + `pytest`)** and **Java (`Maven`/`Gradle` + JUnit 5)**. You can substitute any domain (`billing`, `support`, `inventory`, `devops`) — see [Multi-Language Support & Adding New Stacks](./adding-language-support.md) to add additional languages.

---

## Prerequisites

- **Stack runtime & build tool:**
  - **Python stack:** Python 3.11+ (3.14 recommended) + [uv](https://docs.astral.sh/uv/) (`uv --version`)
  - **Java stack:** JDK 17+ (JDK 25+ for `micronaut` 5) + Maven (`mvn --version`) or Gradle (`./gradlew --version`), plus [uv](https://docs.astral.sh/uv/) to run the `evoloop` helper scripts
- **Git** (`git --version`)
- **An OpenAI-compatible LLM endpoint** for live evaluations — either a local server such as [`llama.cpp`](https://github.com/ggml-org/llama.cpp) (`llama-server --port 8080 --jinja`) or a remote OpenAI-compatible API.
  - *Tip:* When evaluating a small local model (4B–8B), configure a separate, stronger `EVAL_JUDGE_MODEL` via environment variables to reduce judge noise.
- A local clone of this `evoloop` repository (referred to below as `$EVOLOOP_DIR`).

---

## Step 1: Create an Empty Folder & Install `evoloop` Skills

Start from an empty directory and copy the portable `evoloop-*` skill bundle into `.agents/skills/`:

```bash
mkdir my-weather-agent
cd my-weather-agent

mkdir -p .agents/skills
cp -r "$EVOLOOP_DIR/.agents/skills"/evoloop-* .agents/skills/
```

---

## Step 2: Bootstrap the Agent Project (`evoloop-new`)

Ask your coding agent to run **`evoloop-new`**:

> *"Use `evoloop-new` to create a new Python (`deepagents`) weather agent in this folder with tools `get_weather` and `get_temperature`."*

`evoloop-new` interactively gathers your project name, domain, stack (`python` or `java`), framework, tools, and invariants, then executes `scaffold_agent.py`. You can also run the deterministic scaffolder directly:

### Python (`uv` + `pytest` — `deepagents` or `custom`)

```bash
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . \
  --project-name my-weather-agent \
  --domain weather \
  --stack python \
  --framework deepagents \
  --tools get_weather,get_temperature \
  --git-init
```

*(Pass `--framework custom` if you prefer a minimal, framework-agnostic Python agent with an in-memory `ConversationStateStore` checkpointer and `CustomAgentAdapter` instead of `deepagents`.)*

### Java (`maven` or `gradle` + JUnit 5 — `custom`, `micronaut`, `spring-ai`, or `langchain4j`)

```bash
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . \
  --project-name my-weather-agent \
  --domain weather \
  --stack java \
  --build-tool maven \
  --framework micronaut \
  --java-package com.example.weather \
  --tools get_weather,get_temperature \
  --git-init
```

*(Swap `--build-tool gradle` for Gradle, or choose `--framework custom` for a pure JDK 17 CLI, `--framework spring-ai` for a Spring Boot 3 + Spring AI HTTP app, or `--framework langchain4j` for a LangChain4j `AiServices` CLI.)*

### What `evoloop-new` Generates Out of the Box

Every scaffolded project is a minimal runnable application satisfying evoloop's testability invariants from Day 1:

| Artifact | Python Layout | Java Layout | Purpose |
| :--- | :--- | :--- | :--- |
| **Project README** | `README.md` | `README.md` | Documents all generated artifacts, prerequisites, app run command, and offline/live eval commands |
| **Build manifest** | `pyproject.toml` (with `[project.scripts]` CLI entrypoint, `[dependency-groups].eval`, and `pytest` config) | Framework-specific `pom.xml` or `build.gradle` + `settings.gradle` | Reproducible dependencies, app runner, and offline/live test runners |
| **Runnable app entrypoint** | `src/<pkg>/cli.py` & `__main__.py` (`uv run <project-name>`) | `Application.java` (+ Micronaut MCP `@Tool`/`@Factory`/`@Controller` & LangChain4j `AiServices` for `micronaut`, Spring AI `ChatClient`/`@Tool`/`@RestController` for `spring-ai`, LangChain4j `AiServices`/`@Tool` for `langchain4j`) | Minimal runnable CLI or HTTP application in the chosen framework |
| **External client interface** | `src/<pkg>/client.py` (`@runtime_checkable` `Protocol` + runnable stub) | `src/main/java/<pkg>/WeatherClient.java` & `DefaultWeatherClient.java` | Hides real APIs so evaluations inject deterministic fakes |
| **Checkpointer-backed agent** | `src/<pkg>/agent.py` (`MemorySaver()` / `ConversationStateStore` + compact `SYSTEM_PROMPT`) | `src/main/java/<pkg>/WeatherAgent.java`, `ConversationMemory.java`, `TurnOutcome.java` (+ pure-JDK `OpenAiCompatibleRunner.java` for `custom`) | Multi-turn `thread_id` persistence, structured tool calling, & compact prompt budget (`<= 120` words) |
| **Agent memory & skill** | `AGENTS.md`, `skills/weather/SKILL.md` | `AGENTS.md`, `skills/weather/SKILL.md` | Eager rules + progressive-disclosure workflow |
| **Governance & config** | `.evoloop/constitution.md`, `.evoloop/config.yaml` | `.evoloop/constitution.md`, `.evoloop/config.yaml` | Domain invariants, prompt budget, protected paths, persisted stack config |
| **Wired eval harness & tests** | `evals/` (`adapter.py`, `fakes.py`, `harness.py`, `evaluators/`), `tests/test_eval_framework.py`, `tests/test_agentic_flows.py` | `src/test/java/<pkg>/evals/` (`FakeWeatherClient.java`, `AgentAdapter.java`, `DeterministicEvaluators.java`, `EvalFrameworkTest.java`, `AgenticFlowEvalTest.java`) | Pre-wired fakes, prompt-budget & checkpointer unit tests, live runner, starter YAML scenarios, `evaluations/README.md` |

---

## Step 3: Verify the Day-1 Offline Gate & Commit Baseline

Validate the starter scenario dataset against the wired harness, install dependencies, and verify the offline test gate passes immediately:

```bash
# Python:
uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
  evals/datasets/weather_flows.yaml \
  --config .evoloop/config.yaml \
  --harness evals/harness.py
uv sync --group eval
uv run pytest

# Java (Maven):
# uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
#   evals/datasets/weather_flows.yaml --config .evoloop/config.yaml
# mvn test
# (or ./gradlew test for Gradle)
```

Commit your verified starting baseline:

```bash
git add .
git commit -m "feat: initial evaluation-ready weather agent scaffold"
```

---

## Step 4: Tailor Domain Logic & Fixtures

With the structure and offline gate already green, fill in your concrete domain details:

1. **Refine `.evoloop/constitution.md`, `AGENTS.md`, and `skills/weather/SKILL.md`**: Document concrete domain rules (e.g., always pair `get_weather` + `get_temperature`, supported units `celsius`/`fahrenheit`, refusal rules for out-of-scope forecasts).
2. **Implement realistic deterministic fixtures in `evals/fakes.py`** (or `FakeWeatherClient.java`): Return realistic deterministic records per input (e.g., Madrid `14.0°C / Clear sky`, Tokyo `20.0°C / Partly cloudy`) and keep `fail_mode="service_outage"` + `ValueError` / `IllegalArgumentException` for invalid inputs.
3. **Implement the production client** (`DefaultWeatherClient`) and, for custom/Java runtimes, wire live LLM turn execution in `agent.py` / `AgenticFlowEvalTest.java`.
4. **Optional evaluator matchers**: Register `TOOL_ARG_MATCHERS` / `TOOL_ARG_NORMALIZERS` in `evals/evaluators/deterministic.py` (e.g., normalizing `"C"` → `"celsius"`) and customize judge prompts in `evals/evaluators/llm_judge.py`.

Re-run your offline test gate (`uv run pytest` / `mvn test` / `./gradlew test`) and commit.

---

## Step 5: Author & Validate Scenarios (`evoloop-scenarios`)

Ask your agent to run **`evoloop-scenarios`** to expand `evals/datasets/weather_flows.yaml` from `AGENTS.md` and `skills/weather/SKILL.md`. Aim for balanced coverage across categories:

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

Validate the YAML dataset against the schema (and `DOMAIN_TOOLS` on Python projects):

```bash
uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
  evals/datasets/weather_flows.yaml \
  --config .evoloop/config.yaml \
  --harness evals/harness.py
```

Fix any errors or warnings, re-run the offline test gate, and commit.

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
2. Format and schema-validate `parsed.json` via `parse_report.py` (validates against [`schemas/parsed_report.schema.json`](../../.agents/skills/evoloop-evaluate/schemas/parsed_report.schema.json) v1.0):
   ```bash
   uv run .agents/skills/evoloop-evaluate/scripts/parse_report.py \
     "evaluations/$TS/report" \
     --config .evoloop/config.yaml \
     --dataset evals/datasets/weather_flows.yaml \
     --with-judge \
     --out "evaluations/$TS/parsed.json"
   ```
3. Generate `evaluations/$TS/analysis.md` (4-bucket root-cause triage), `evaluations/$TS/progress.md` (starting from Run 2), and `evaluations/$TS/tasks.md` (**1. Code Fixes**, **2. Skill & Agent Memory Updates**, **3. Scenario Updates**).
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

1. Apply planned fixes (respecting `budgets.max_system_prompt_words` and adding offline unit tests for any code or evaluator change).
2. Stage only that section's files (`git add ...`).
3. Commit through `commit_section.py`, which enforces `check_scope.py`, runs `commands.offline_test`, and attaches the `Eval:` trailer:

```bash
uv run .agents/skills/evoloop-implement/scripts/commit_section.py \
  --config .evoloop/config.yaml \
  --eval-ref "evaluations/$TS/analysis.md" \
  --message "fix: enforce tool pairing and anti-hallucination in compact system_prompt"
```

> **Protected paths:** If a staged file matches `protected_paths` (`evals/datasets/**`) or `evaluator_paths` (`evals/evaluators/**`), `commit_section.py` blocks the commit unless `--allow-scenario-edits` or `--allow-evaluator-edits` is explicitly passed after human approval.

4. Check off completed `- [x]` items in `evaluations/<ts>/tasks.md`.

---

## Step 8: Automate the Loop with Evolve Mode (`evoloop-evolve`)

Once your baseline is established, let **`evoloop-evolve`** iterate automatically:

> *"Run `evoloop-evolve` with up to 4 iterations to optimize the weather agent toward 100%."*

`evoloop-evolve` protects the loop with fresh subagent dispatch per phase, `.evoloop/.evolve-lock`, circuit breakers (`GOAL_REACHED`, `UNRECOVERED_REGRESSION`, `OSCILLATION_DETECTED`, `MAX_ITERATIONS_REACHED`, `JUDGE_ONLY_AUDIT`), and mandatory human approval before modifying scenarios or evaluators.

---

## Common Pitfalls & Lessons Learned

From the 10-run Weather Agent optimization campaign ([`contrib/evaluations/HOWTO.md`](../../contrib/evaluations/HOWTO.md)):

- **Progressive disclosure (`SKILL.md`) may not be loaded:** Always inspect `Skill loaded (SKILL.md)` in failure reports. Put mission-critical invariants in eagerly loaded `SYSTEM_PROMPT` and `AGENTS.md`, while keeping `SKILL.md` in sync.
- **Avoid prompt bloat *and* over-trimming:** Consolidate duplicate `NEVER` clauses instead of appending patches, while keeping high-attention invariants (~60–100 words) in `SYSTEM_PROMPT`.
- **Write one deterministic action per edge case:** Never instruct the model *"either ask the user or do X"* — small models often emit dangling or inconsistent replies.
- **Keep deterministic checks factual:** Use `grounded_any_of` for objective tokens (`14°C`, `Madrid`) and `forbidden_substrings` for anti-hallucination (`°C`, `281.15`); leave prose phrasing to LLM-as-a-Judge.
- **Audit judge inputs before blaming the agent:** If deterministic checks pass and only a judge fails, inspect `_format_trajectory()` and `_format_conversation()` and add an offline unit test.
- **Use targeted runs for fast inner loops:** During local LLM development, verify a single failing scenario with `-k <case_id>` (Python) before running the full suite.
