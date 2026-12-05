# Create a New Agent from Scratch with Evoloop (Greenfield)

Use this guide to create a new, evaluation-ready agent project from an **empty directory** with **`evoloop-new`**:

```text
Empty directory -> evoloop-new (scaffolds default constitution) -> evoloop-constitution (review and adapt) -> Domain logic and fixtures -> Run the Self-Healing Loop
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
- **Framework:** `custom` (pure JDK 17 CLI), `micronaut` (HTTP and Model Context Protocol (MCP) server), `spring-ai` (Spring Boot 3 HTTP server), or `langchain4j` (CLI with `AiServices`).

`evoloop-new` writes a **default engineering process constitution** to `.evoloop/memory/constitution.md`, saves project configuration to `.evoloop/config.yaml`, and writes starter behavioral rules to `skills/<domain>/SKILL.md` and `AGENTS.md`.

### Generated Project Artifacts

Every generated project is a minimal runnable application that satisfies Evoloop testability principles immediately:

| Artifact | Python Layout | Java Layout | Purpose |
| :--- | :--- | :--- | :--- |
| **Project README** | `README.md` | `README.md` | Documents generated artifacts, prerequisites, run commands, and test commands |
| **Build manifest** | `pyproject.toml` with `[project.scripts]`, `[dependency-groups].eval`, and `pytest` config | `pom.xml` or `build.gradle` with `settings.gradle` | Defines dependencies, application runner, and test runners |
| **Application entrypoint** | `src/<pkg>/cli.py` and `__main__.py` (`uv run <project-name>`) | `Application.java` plus framework components (`micronaut` MCP and HTTP, `spring-ai` HTTP, or `langchain4j` CLI) | Provides a minimal runnable CLI or HTTP application |
| **External client interface** | `src/<pkg>/client.py` (`@runtime_checkable` `Protocol` and stub) | `src/main/java/<pkg>/WeatherClient.java` and `DefaultWeatherClient.java` | Isolates real APIs so evaluations inject deterministic fakes |
| **Checkpointer-backed agent** | `src/<pkg>/agent.py` (`MemorySaver()` or `ConversationStateStore` with compact `SYSTEM_PROMPT`) | `src/main/java/<pkg>/WeatherAgent.java`, `ConversationMemory.java`, `TurnOutcome.java` (plus `OpenAiCompatibleRunner.java` for `custom`) | Persists multi-turn `thread_id` state, runs tool calls, and keeps `SYSTEM_PROMPT` to `<= 120` words |
| **Agent memory and skill** | `AGENTS.md` and `skills/weather/SKILL.md` | `AGENTS.md` and `skills/weather/SKILL.md` | Holds eager rules, behavioral rules, and progressive-disclosure workflows |
| **Process governance and config** | `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | Stores the default engineering process constitution (review and adapt), prompt budget, protected paths, and stack configuration |
| **Evaluation harness and tests** | `evals/` (`adapter.py`, `fakes.py`, `harness.py`, `evaluators/`), `tests/test_eval_framework.py`, `tests/test_agentic_flows.py` | `src/test/java/<pkg>/evals/` (`FakeWeatherClient.java`, `AgentAdapter.java`, `DeterministicEvaluators.java`, `LlmJudgeEvaluators.java`, `EvalFrameworkTest.java`, `AgenticFlowEvalTest.java`) | Provides wired fakes, prompt-budget and checkpointer unit tests, deterministic and LLM judge evaluators, live runner, starter Yet Another Markup Language (YAML) scenarios, and `evaluations/README.md` |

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
Read the [Constitution Guide](./constitution.md) for the ten default principles and adaptation checklist.

Ask your coding agent to run **`evoloop-constitution`**:

> *"Use `evoloop-constitution` to review `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`. Adapt the engineering process principles, `SYSTEM_PROMPT` word budget, protected paths, and approval gates to match our project."*

Reviewing and adapting the constitution strengthens three areas:
- **Clear engineering guardrails:** Aligns scope discipline, testable boundaries, static-analysis expectations, and writing style with your team standards.
- **Controlled prompt hygiene:** Confirms `budgets.max_system_prompt_words` and rule-consolidation discipline before optimization loops begin.
- **Protected evaluation integrity:** Ensures `.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, `evals/datasets/**`, and `evals/evaluators/**` remain protected against silent changes.

After you adapt your engineering governance, complete your domain implementation:

1. **Refine `AGENTS.md`, `skills/weather/SKILL.md`, and `SYSTEM_PROMPT`.** Document behavioral rules for tool pairs, `celsius` and `fahrenheit` units, error recovery, and out-of-scope refusals. Keep `SYSTEM_PROMPT` within its word budget.
2. **Implement deterministic fixtures in `evals/fakes.py` (or `FakeWeatherClient.java`).** Return fixed records per input (Madrid `14.0°C` and `Clear sky`, Tokyo `20.0°C` and `Partly cloudy`). Keep `fail_mode="service_outage"` and `ValueError` (Python) or `IllegalArgumentException` (Java) for invalid inputs.
3. **Implement the production client (`DefaultWeatherClient`).** For custom or Java runtimes, verify live Large Language Model (LLM) turn execution in `agent.py` or `AgenticFlowEvalTest.java`.
4. **Configure optional evaluator matchers.** Register `TOOL_ARG_MATCHERS` and `TOOL_ARG_NORMALIZERS` in `evals/evaluators/deterministic.py` (for example, map `"C"` to `"celsius"`). Customize judge prompts in `evals/evaluators/llm_judge.py` (Python) or `LlmJudgeEvaluators.java` (Java).
5. **Run the offline test gate** (`uv run pytest`, `mvn test`, or `./gradlew test`) and commit your changes.

---

## Next Step: Run the Self-Healing Loop

Your project now has reviewed governance files, deterministic fixtures, passing offline tests, and a clean Git history.

Continue with [Run the Self-Healing Loop (`evoloop-evolve`)](./evolve-howto.md).
That guide covers scenario definitions (`evoloop-scenarios`), live evaluations (`evoloop-evaluate`), traceable fixes (`evoloop-implement`), and automated loops (`evoloop-evolve`).
