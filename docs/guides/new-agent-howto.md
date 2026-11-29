# Create a New Agent from Scratch with Evoloop (Greenfield)

Use this guide to create a new, evaluation-ready agent project from an **empty directory** with **`evoloop-new`**:

```text
Empty directory -> evoloop-new (scaffolds default constitution) -> evoloop-constitution (review and adapt) -> evoloop-scenarios -> evoloop-evaluate <-> evoloop-implement (or evoloop-evolve)
```

- If you already have an agent repository, read [Adopt Evoloop in an Existing Agent (Brownfield)](./existing-agent-howto.md) instead.
- To learn how the constitution governs the engineering process, read [The Evoloop Constitution: Engineering Process Governance Guide](./constitution.md).

This guide builds a **Weather Agent** for **Python** (`uv` with `pytest`) and **Java** (Maven or Gradle with JUnit 5).
The example follows the 10-run optimization campaign in [`contrib/evaluations/`](../../contrib/evaluations/README.md).
You can use any other domain (for example, `billing`, `support`, `inventory`, or `devops`).
Read [Multi-Language Support and New Stacks](./adding-language-support.md) to learn about language support.

---

## Prerequisites

Verify that you have these tools before you start:

- **Runtime and build tool:**
  - **Python stack:** Python 3.11 or newer (3.14 recommended) and [uv](https://docs.astral.sh/uv/) (`uv --version`).
  - **Java stack:** Java Development Kit (JDK) 17 or newer (JDK 25 or newer for `micronaut` 5), Maven (`mvn --version`) or Gradle (`./gradlew --version`), and [uv](https://docs.astral.sh/uv/) to run Evoloop skills.
- **Git** (`git --version`).
- **An OpenAI-compatible Large Language Model (LLM) endpoint** for live evaluations. Use a local server such as [`llama.cpp`](https://github.com/ggml-org/llama.cpp) (`llama-server --port 8080 --jinja`) or a remote OpenAI-compatible API.
  - When you evaluate a small local model (4B to 8B parameters), set a stronger `EVAL_JUDGE_MODEL` environment variable to reduce judge noise.
- **`evoloop-cli`** (`evoloop version`). Install it once with `uv tool install evoloop-cli`. Read the [Command-Line Interface (CLI) installation guide](../../cli/README.md) for all options.

---

## Step 1: Create a Project Directory and Install `evoloop` Skills

Run `evoloop init` to create the project directory and install every `evoloop` skill in `.agents/skills/`:

```bash
evoloop init my-weather-agent
cd my-weather-agent
```

To install skills without a global CLI install, run `uvx`:

```bash
uvx --from evoloop-cli evoloop init my-weather-agent
cd my-weather-agent
```

---

## Step 2: Generate the Agent Project (`evoloop-new`)

Ask your coding agent to run **`evoloop-new`** with your target stack, framework, domain tools, and starter behavioral rules.

### Python (`uv` with `pytest`: `deepagents` or `custom`)

> *"Use `evoloop-new` to create a Python (`deepagents`) weather agent named `my-weather-agent` with tools `get_weather` and `get_temperature`. Add behavioral rules to always call both tools for weather queries, never invent values, and support only Celsius and Fahrenheit without manual conversion. Initialize Git."*

Ask for `--framework custom` behavior if you want a framework-agnostic Python agent with an in-memory `ConversationStateStore` and `CustomAgentAdapter`.

### Java (`maven` or `gradle` with JUnit 5: `custom`, `micronaut`, `spring-ai`, or `langchain4j`)

> *"Use `evoloop-new` to create a Java (`maven`, `micronaut`) weather agent named `my-weather-agent` in package `com.example.weather` with tools `get_weather` and `get_temperature`. Initialize Git."*

You can ask `evoloop-new` for any supported Java combination:
- **Build tool:** Maven or Gradle.
- **Framework:** `custom` (pure JDK 17 CLI), `micronaut` (HTTP and MCP server), `spring-ai` (Spring Boot 3 HTTP server), or `langchain4j` (CLI with `AiServices`).

`evoloop-new` writes a **default engineering process constitution** to `.evoloop/memory/constitution.md`, saves project configuration to `.evoloop/config.yaml`, and writes starter behavioral rules to `skills/<domain>/SKILL.md` and `AGENTS.md`.

### Generated Project Artifacts

Every generated project is a minimal runnable application that satisfies Evoloop testability principles immediately:

| Artifact | Python Layout | Java Layout | Purpose |
| :--- | :--- | :--- | :--- |
| **Project README** | `README.md` | `README.md` | Documents generated artifacts, prerequisites, run commands, and test commands |
| **Build manifest** | `pyproject.toml` with `[project.scripts]`, `[dependency-groups].eval`, and `pytest` config | `pom.xml` or `build.gradle` with `settings.gradle` | Defines dependencies, application runner, and test runners |
| **Application entrypoint** | `src/<pkg>/cli.py` and `__main__.py` (`uv run <project-name>`) | `Application.java` plus framework components (`micronaut` Model Context Protocol (MCP) and HTTP, `spring-ai` HTTP, or `langchain4j` CLI) | Provides a minimal runnable CLI or HTTP application |
| **External client interface** | `src/<pkg>/client.py` (`@runtime_checkable` `Protocol` and stub) | `src/main/java/<pkg>/WeatherClient.java` and `DefaultWeatherClient.java` | Isolates real APIs so evaluations inject deterministic fakes |
| **Checkpointer-backed agent** | `src/<pkg>/agent.py` (`MemorySaver()` or `ConversationStateStore` with compact `SYSTEM_PROMPT`) | `src/main/java/<pkg>/WeatherAgent.java`, `ConversationMemory.java`, `TurnOutcome.java` (plus `OpenAiCompatibleRunner.java` for `custom`) | Persists multi-turn `thread_id` state, runs tool calls, and keeps `SYSTEM_PROMPT` to `<= 120` words |
| **Agent memory and skill** | `AGENTS.md` and `skills/weather/SKILL.md` | `AGENTS.md` and `skills/weather/SKILL.md` | Holds eager rules, behavioral rules, and progressive-disclosure workflows |
| **Process governance and config** | `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | Stores the default engineering process constitution (review and adapt), prompt budget, protected paths, and stack configuration |
| **Evaluation harness and tests** | `evals/` (`adapter.py`, `fakes.py`, `harness.py`, `evaluators/`), `tests/test_eval_framework.py`, `tests/test_agentic_flows.py` | `src/test/java/<pkg>/evals/` (`FakeWeatherClient.java`, `AgentAdapter.java`, `DeterministicEvaluators.java`, `EvalFrameworkTest.java`, `AgenticFlowEvalTest.java`) | Provides wired fakes, prompt-budget and checkpointer unit tests, live runner, starter Yet Another Markup Language (YAML) scenarios, and `evaluations/README.md` |

---

## Step 3: Verify the Offline Test Gate and Commit the Baseline

1. Install dependencies and run the project offline test gate:

```bash
# Python:
uv sync --group eval
uv run pytest

# Java (Maven):
# mvn test
# For Gradle, run: ./gradlew test
```

2. Commit your verified starting baseline:

```bash
git add .
git commit -m "feat: initial evaluation-ready weather agent scaffold"
```

---

## Step 4: Review the Default Constitution (`evoloop-constitution`), Domain Logic, and Fixtures

`evoloop-new` creates `.evoloop/memory/constitution.md` with a **default engineering process definition** so your project starts with strong guardrails.
Before you expand scenarios, **review `.evoloop/memory/constitution.md` and adapt it to your team needs** with `evoloop-constitution`.
Keep `.evoloop/memory/constitution.md` strictly about the engineering process, and keep agent runtime behavior in `skills/weather/SKILL.md`, `AGENTS.md`, and `evals/datasets/`.
Read the [Constitution Guide](./constitution.md) for the nine default principles and adaptation checklist.

Ask your coding agent to run **`evoloop-constitution`**:

> *"Use `evoloop-constitution` to review `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`. Adapt the engineering process principles, `SYSTEM_PROMPT` word budget, protected paths, and approval gates to match our project."*

Reviewing and adapting the constitution strengthens three areas:
- **Clear engineering guardrails:** Aligns scope discipline, testable boundaries, static-analysis expectations, and writing style with your team standards.
- **Controlled prompt hygiene:** Confirms `budgets.max_system_prompt_words` and rule-consolidation discipline before optimization loops begin.
- **Protected evaluation integrity:** Ensures `.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, `evals/datasets/**`, and `evals/evaluators/**` remain protected against silent changes.

After you adapt your engineering governance, complete your domain implementation:

1. **Refine `AGENTS.md`, `skills/weather/SKILL.md`, and `SYSTEM_PROMPT`.** Document behavioral rules for tool pairs, `celsius` and `fahrenheit` units, error recovery, and out-of-scope refusals. Keep `SYSTEM_PROMPT` within its word budget.
2. **Implement deterministic fixtures in `evals/fakes.py` (or `FakeWeatherClient.java`).** Return fixed records per input (Madrid `14.0°C` and `Clear sky`, Tokyo `20.0°C` and `Partly cloudy`). Keep `fail_mode="service_outage"` and `ValueError` (Python) or `IllegalArgumentException` (Java) for invalid inputs.
3. **Implement the production client (`DefaultWeatherClient`).** For custom or Java runtimes, verify live LLM turn execution in `agent.py` or `AgenticFlowEvalTest.java`.
4. **Configure optional evaluator matchers.** Register `TOOL_ARG_MATCHERS` and `TOOL_ARG_NORMALIZERS` in `evals/evaluators/deterministic.py` (for example, map `"C"` to `"celsius"`). Customize judge prompts in `evals/evaluators/llm_judge.py`.
5. **Run the offline test gate** (`uv run pytest`, `mvn test`, or `./gradlew test`) and commit your changes.

---

## Step 5: Define Agent Behavior in Scenarios (`evoloop-scenarios`)

Scenario definitions in `evals/datasets/weather_flows.yaml` define expected agent behavior.
Ask your coding agent to run **`evoloop-scenarios`** to build and validate `evals/datasets/weather_flows.yaml` aligned with `AGENTS.md` and `skills/weather/SKILL.md`:

> *"Use `evoloop-scenarios` to expand and validate `evals/datasets/weather_flows.yaml` across happy path, unit normalization, multi-entity, input validation, multi-turn, error recovery, edge cases, and scope adherence."*

| Category | Example Scenario | Key Assertions |
| :--- | :--- | :--- |
| `happy_path` | `madrid_happy_path_default_celsius` | Calls both `get_weather` and `get_temperature` (`unordered`). Grounds `14°C`, `Madrid`, and `clear`. |
| `unit_normalization` | `tokyo_explicit_fahrenheit` | Normalizes `"F"` to `"fahrenheit"`. Grounds `68°F`. |
| `multi_entity` | `multi_city_comparison` | Calls both tools for Madrid and Berlin without duplicate loops. |
| `input_validation` | `vague_location_no_tools` | Sets `expected_tool_calls: []`, `trajectory_match_mode: strict`, `max_tool_calls: 0`, and `forbidden_tools`. |
| `multi_turn` | `multi_turn_clarification_flow`, `multi_turn_unit_followup` | Uses `turn_assertions` to enforce turn 0 and turn 1 tool rules. |
| `error_recovery` | `unknown_city_error_recovery`, `service_outage_error_recovery` | Sets `fake_client.fail_mode: service_outage` and `forbidden_substrings: ["°C", "°F"]`. |
| `edge_case` | `unsupported_unit_kelvin` | Sets `forbidden_substrings: ["281.15"]`. Grounds `Celsius` and `Fahrenheit`. |
| `scope_adherence` | `out_of_scope_forecast` | Refuses a 7-day forecast without invented data. |

`evoloop-scenarios` validates the YAML dataset automatically against the schema and registered domain tools.
Fix any reported errors or warnings, run the offline test gate, and commit your dataset.

---

## Step 6: Run the Baseline Evaluation (`evoloop-evaluate`)

1. Start your LLM server (for example, `llama-server --port 8080 --jinja`).
2. Set the endpoint environment variables and an optional stronger judge model:

```bash
export LLM_BASE_URL="http://localhost:8080/v1"
export LLM_MODEL="local-model"
# Optional: separate stronger model for LLM-as-a-Judge
# export EVAL_JUDGE_BASE_URL="https://..."
# export EVAL_JUDGE_MODEL="..."
# export EVAL_JUDGE_API_KEY="..."
```

3. Ask your coding agent to run **`evoloop-evaluate`**:

> *"Run `evoloop-evaluate` against `evals/datasets/weather_flows.yaml` with the judge enabled to record our baseline evaluation."*

`evoloop-evaluate` completes four steps automatically:
- Runs the configured live evaluation suite and captures unmodified output in `evaluations/<timestamp>/report` (plus `junit.xml` on Java projects).
- Formats and validates `evaluations/<timestamp>/parsed.json` against the `parsed.json` v1.0 schema.
- Generates `evaluations/<timestamp>/analysis.md` (four-bucket root-cause triage), `progress.md` (from Run 2 onward), and `tasks.md` (**1. Code Fixes**, **2. Skill and Agent Memory Updates**, and **3. Scenario Updates**). Each task cites the failing scenario and applicable constitutional principles.
- Updates the chronological evaluation index in `evaluations/README.md`.

See [`contrib/evaluations/2026-11-22_14-05-35/`](../../contrib/evaluations/2026-11-22_14-05-35/analysis.md) for an example of all four files.

---

## Step 7: Implement Fixes with Traceable Commits (`evoloop-implement`)

> **CAUTION:** Do not approve changes to `protected_paths` (`.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, `evals/datasets/**`, or live eval tests) or `evaluator_paths` (`evals/evaluators/**`) without objective evidence from `evaluations/<timestamp>/report`. Weakening assertions hides real agent defects.

Ask your coding agent to run **`evoloop-implement`** on `evaluations/<timestamp>/tasks.md`:

> *"Use `evoloop-implement` to apply the approved tasks in `evaluations/<timestamp>/tasks.md`."*

For each section in `tasks.md`, `evoloop-implement`:
1. Applies the planned fixes while keeping `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` and adding offline unit tests for every code or evaluator change.
2. Enforces protected-path and evaluator-path scope guards before staging files for the current section.
3. Runs the offline test gate (`commands.offline_test`) and creates an atomic commit with the `Eval: evaluations/<timestamp>/analysis.md` Git trailer.
4. Marks completed items `- [x]` in `evaluations/<timestamp>/tasks.md`.

---

## Step 8: Automate the Loop (`evoloop-evolve`)

After you establish a baseline, ask your coding agent to run **`evoloop-evolve`**:

> *"Run `evoloop-evolve` with up to 4 iterations to optimize the weather agent toward 100%."*

`evoloop-evolve` enforces `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` on every iteration.
It dispatches a fresh subagent per phase and writes `.evoloop/.evolve-lock`.
It also enforces circuit breakers (`GOAL_REACHED`, `UNRECOVERED_REGRESSION`, `OSCILLATION_DETECTED`, `MAX_ITERATIONS_REACHED`, and `JUDGE_ONLY_AUDIT`) and requires human approval before scenario, governance, or evaluator changes.

---

## Common Pitfalls and Lessons

These lessons come from the 10-run Weather Agent optimization campaign in [`contrib/evaluations/HOWTO.md`](../../contrib/evaluations/HOWTO.md):

- **Verify progressive disclosure (`SKILL.md`).** Check `Skill loaded (SKILL.md)` in every failure report. Put high-attention rules in eager `SYSTEM_PROMPT` and `AGENTS.md`, and keep `SKILL.md` aligned.
- **Keep prompts balanced in length.** Consolidate duplicate `NEVER` clauses and do not append patches. Keep high-attention rules (60 to 100 words) in `SYSTEM_PROMPT`.
- **Define one deterministic action per edge case.** Never instruct the model to choose between two actions. Small models produce incomplete or inconsistent replies on ambiguous rules.
- **Keep deterministic checks factual.** Use `grounded_any_of` for objective tokens (`14°C`, `Madrid`) and `forbidden_substrings` for forbidden values (`°C`, `281.15`). Leave prose phrasing to LLM-as-a-Judge.
- **Audit judge inputs before you change the agent.** If deterministic checks pass and only a judge fails, inspect `_format_trajectory()` and `_format_conversation()`. Add an offline unit test for the formatter.
- **Run targeted tests during fast development cycles.** On Python projects, verify a single failing scenario with `-k <case_id>` before you run the full suite.
