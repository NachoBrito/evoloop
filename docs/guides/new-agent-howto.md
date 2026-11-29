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
Read [Multi-Language Support and New Stacks](./adding-language-support.md) to add another language stack.

---

## Prerequisites

Verify that you have these tools before you start:

- **Runtime and build tool:**
  - **Python stack:** Python 3.11 or newer (3.14 recommended) and [uv](https://docs.astral.sh/uv/) (`uv --version`).
  - **Java stack:** Java Development Kit (JDK) 17 or newer (JDK 25 or newer for `micronaut` 5). Also install Maven (`mvn --version`) or Gradle (`./gradlew --version`), plus [uv](https://docs.astral.sh/uv/) for helper scripts.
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

Ask your coding agent to run **`evoloop-new`**:

> *"Use `evoloop-new` to create a new Python (`deepagents`) weather agent in this directory with tools `get_weather` and `get_temperature`."*

`evoloop-new` collects your project name, domain, stack (`python` or `java`), framework, tools, and starter agent behavioral rules.
It writes a **default engineering process constitution** to `.evoloop/memory/constitution.md`, saves project configuration to `.evoloop/config.yaml`, and writes starter behavioral rules to `skills/<domain>/SKILL.md` and `AGENTS.md`.
You can also run `scaffold_agent.py` directly with repeatable `--behavior` flags.

### Python (`uv` with `pytest`: `deepagents` or `custom`)

Run this command to generate a Python agent project:

```bash
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . \
  --project-name my-weather-agent \
  --domain weather \
  --stack python \
  --framework deepagents \
  --tools get_weather,get_temperature \
  --behavior "Always call both get_weather and get_temperature for weather queries. Never invent values." \
  --behavior "Never manually convert between units. Support only Celsius and Fahrenheit." \
  --git-init
```

To generate a framework-agnostic Python agent with an in-memory `ConversationStateStore` and `CustomAgentAdapter`, pass `--framework custom`.

### Java (`maven` or `gradle` with JUnit 5: `custom`, `micronaut`, `spring-ai`, or `langchain4j`)

Run this command to generate a Java agent project:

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

You can choose these Java options:
- Pass `--build-tool gradle` to use Gradle instead of Maven.
- Pass `--framework custom` for a pure JDK 17 CLI application.
- Pass `--framework spring-ai` for a Spring Boot 3 and Spring AI HTTP application.
- Pass `--framework langchain4j` for a LangChain4j `AiServices` CLI application.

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

1. Validate the starter scenario dataset, install dependencies, and run the offline tests:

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
Ask your coding agent to run **`evoloop-scenarios`** to build `evals/datasets/weather_flows.yaml` aligned with `AGENTS.md` and `skills/weather/SKILL.md`:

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

Validate the YAML dataset against the schema (and `DOMAIN_TOOLS` on Python projects):

```bash
uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
  evals/datasets/weather_flows.yaml \
  --config .evoloop/config.yaml \
  --harness evals/harness.py
```

Fix any errors or warnings.
Run the offline test gate and commit your dataset.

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

3. Run **`evoloop-evaluate`**, or execute these four manual steps:
   - Capture raw native test output:
     ```bash
     # Python (pytest):
     TS=$(date +%Y-%m-%d_%H-%M-%S)
     mkdir -p "evaluations/$TS"
     uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge 2>&1 | tee "evaluations/$TS/report"

     # Java (Maven with JUnit 5):
     # mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true 2>&1 | tee "evaluations/$TS/report"
     # cp target/surefire-reports/TEST-*AgenticFlowEvalTest.xml "evaluations/$TS/junit.xml"
     ```
   - Format and validate `parsed.json` against [`schemas/parsed_report.schema.json`](../../.agents/skills/evoloop-evaluate/schemas/parsed_report.schema.json) (v1.0):
     ```bash
     uv run .agents/skills/evoloop-evaluate/scripts/parse_report.py \
       "evaluations/$TS/report" \
       --config .evoloop/config.yaml \
       --dataset evals/datasets/weather_flows.yaml \
       --with-judge \
       --out "evaluations/$TS/parsed.json"
     ```
   - Generate `evaluations/$TS/analysis.md` (four-bucket root-cause triage), `evaluations/$TS/progress.md` (from Run 2 onward), and `evaluations/$TS/tasks.md` (**1. Code Fixes**, **2. Skill and Agent Memory Updates**, and **3. Scenario Updates**). Cite the failing scenario and applicable constitutional principles on every task.
   - Update the chronological evaluation index:
     ```bash
     uv run .agents/skills/evoloop-evaluate/scripts/update_eval_index.py \
       --index evaluations/README.md \
       --timestamp "$TS" \
       --head "$(git rev-parse --short HEAD)" \
       --command "pytest tests/test_agentic_flows.py --run-live-agent --run-judge" \
       --report-json "evaluations/$TS/parsed.json" \
       --baseline
     ```

See [`contrib/evaluations/2026-11-22_14-05-35/`](../../contrib/evaluations/2026-11-22_14-05-35/analysis.md) for an example of all four files.

---

## Step 7: Implement Fixes with Traceable Commits (`evoloop-implement`)

Ask your coding agent to run **`evoloop-implement`** on `evaluations/<ts>/tasks.md`.
For each section in `tasks.md`, do these steps:

1. Apply the planned fixes. Keep `SYSTEM_PROMPT` within `budgets.max_system_prompt_words`, and add offline unit tests for every code or evaluator change.
2. Stage only the files for the current section (`git add ...`).

> **CAUTION:** Do not modify files in `protected_paths` (`.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, `evals/datasets/**`, or live eval tests) or `evaluator_paths` (`evals/evaluators/**`) without human approval. `commit_section.py` blocks the commit unless you pass `--allow-scenario-edits` or `--allow-evaluator-edits` after human approval.

3. Commit with `commit_section.py`. The script runs `check_scope.py`, runs `commands.offline_test`, and attaches the `Eval:` Git trailer:

```bash
uv run .agents/skills/evoloop-implement/scripts/commit_section.py \
  --config .evoloop/config.yaml \
  --eval-ref "evaluations/$TS/analysis.md" \
  --message "fix: enforce tool pairing and anti-hallucination in compact system_prompt"
```

4. Mark completed items `- [x]` in `evaluations/<ts>/tasks.md`.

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
