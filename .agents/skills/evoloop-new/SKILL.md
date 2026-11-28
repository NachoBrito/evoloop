---
name: evoloop-new
description: Create a brand-new, minimal runnable, evaluation-ready agent application from scratch (greenfield). Interactively gathers domain, language stack (`python` or `java`), framework (`deepagents`, `custom`, `micronaut`, `spring-ai`, `langchain4j`), tools, and invariants, then scaffolds a runnable application entrypoint, testable client interface, default checkpointer/state persistence, compact `SYSTEM_PROMPT`, `README.md`, `AGENTS.md`, `skills/<domain>/SKILL.md`, `.evoloop/` constitution/config, wired evaluation harness, starter scenarios, and offline tests. Use `evoloop-init` instead when adding evoloop to an existing agent repository.
---

# Evoloop New (Create a New Agent Application from Scratch / Greenfield)

Bootstrap a **minimal runnable, evaluation-ready agent application** starting from an empty folder.

> **Already have an existing agent repository?** Use **`evoloop-constitution`** followed by **`evoloop-init`** instead — `evoloop-init` inspects your existing codebase and scaffolds only the evaluation harness without touching your runtime code.

Supported built-in stacks and runnable frameworks:
- **`python`** (`uv` + `pytest`):
  - `deepagents` *(default)* — Runnable CLI (`uv run <project-name>`) + `deepagents` & `langchain-openai` agent with `MemorySaver()` checkpointer and `DeepAgentsAdapter`
  - `custom` — Runnable CLI (`uv run <project-name>`) + zero-extra-dependency OpenAI-compatible Chat Completions tool-calling loop, `ConversationStateStore` checkpointer, and `CustomAgentAdapter`
- **`java`** (`maven` or `gradle` + JUnit 5):
  - `custom` *(default)* — Pure JDK 17 runnable CLI (`Application.java`) with `OpenAiCompatibleRunner` (order-independent recursive-descent JSON parser), `ConversationMemory`, and `exec-maven-plugin` / Gradle `application` plugin
  - `micronaut` — Minimal runnable Micronaut 5 (JDK 25) HTTP + MCP server (`Application.java`, LangChain4j `AiServices` with `Result<String>` tool capture, Micronaut MCP `@Tool` bean at `/mcp`, `@Factory`, `@Controller("/api/<domain>")`, `application.yml`, `mvn mn:run` / `./gradlew run`)
  - `spring-ai` — Minimal runnable Spring Boot 3 + Spring AI HTTP application (`Application.java`, native Spring AI `ChatClient` + `@Tool` adapter, `@Configuration`, `@RestController("/api/<domain>")`, `application.yml`, `mvn spring-boot:run` / `./gradlew bootRun`)
  - `langchain4j` — Minimal runnable LangChain4j `1.0.0` CLI application (`Application.java`, `AiServices` with `Result<String>` tool capture, `@Tool` adapter, `OpenAiChatModel`, and `MessageWindowChatMemory`)

## Testability Invariants Built Into Every Generated Application

1. **External dependencies behind a `Protocol` / interface:** Production clients and deterministic eval fakes share the same contract (zero flaky network calls during evaluation).
2. **Checkpointer / multi-turn state enabled by default:** `MemorySaver()` (Python `deepagents`), `ConversationStateStore` (Python `custom`), or `ConversationMemory.InMemory` / `MessageWindowChatMemory` (Java) so multi-turn `thread_id` flows work out of the box.
3. **Compact `SYSTEM_PROMPT` within budget (`<= 120` words):** Verified automatically by the offline unit test suite.
4. **Eager + progressive agent memory + project documentation:** Generates `README.md` (documenting all generated artifacts, setup, run commands, and eval commands), `AGENTS.md`, and `skills/<domain>/SKILL.md`.
5. **Wired evaluation harness immediately ready:** Composes `evoloop-init/scripts/scaffold_evals.py` and wires the generated agent + deterministic fake client into both offline and live tests so offline tests pass on Day 1.

## Writing Style Requirement

Before generating or customizing any human-targeted document or code comment, read [`../evoloop-constitution/references/writing-guide.md`](../evoloop-constitution/references/writing-guide.md) (`.agents/skills/evoloop-constitution/references/writing-guide.md`). Apply its Simplified Technical English rules to every generated or edited:
- Documentation file (`README.md`, `.evoloop/constitution.md`, `AGENTS.md`, `skills/<domain>/SKILL.md`, `evaluations/README.md`)
- YAML comment (`.evoloop/config.yaml`, `evals/datasets/<domain>_flows.yaml`, `application.yml`)
- Code comment, Python docstring, and Java Javadoc across `src/`, `evals/`, and `tests/`

## Workflow

### Step 1: Gather Agent Specification Interactively
Ask the user concisely for any details not already provided:
1. **Project name** (kebab-case, e.g., `billing-assistant` — defaults to target directory name).
2. **Domain name** (short `snake_case`, e.g., `billing`, `support`, `inventory`).
3. **Language stack & build tool:**
   - `python` (`uv` + `pytest`)
   - `java` (`maven` or `gradle` + JUnit 5)
4. **Framework:**
   - Python: `deepagents` *(recommended)* or `custom`
   - Java: `custom` *(pure JDK 17 CLI)*, `micronaut` *(HTTP server)*, `spring-ai` *(Spring Boot HTTP server)*, or `langchain4j` *(CLI with `AiServices`)*
5. **Java base package** (Java only, e.g., `com.example.billing`).
6. **Initial domain tools** (comma-separated `snake_case` names, e.g., `get_account,list_invoices`; defaults to `lookup_record`).
7. **Core domain invariants** (what the agent must always/never do, e.g., never fabricate tool data, ask before calling tools on vague inputs, always reply honestly on errors, strict scope boundaries).

### Step 2: Run the Greenfield Scaffolder (`scaffold_agent.py`)
Preview first with `--dry-run` if desired, then generate the runnable application:

**Python (`deepagents` or `custom`):**
```bash
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . \
  --project-name <project-name> \
  --domain <domain_name> \
  --stack python \
  --framework deepagents \
  --tools <tool_one,tool_two>
```

**Java (`custom`, `micronaut`, `spring-ai`, or `langchain4j`):**
```bash
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . \
  --project-name <project-name> \
  --domain <domain_name> \
  --stack java \
  --build-tool maven \
  --framework micronaut \
  --java-package com.example.<domain_name> \
  --tools <tool_one,tool_two>
```

*(Note: `scaffold_agent.py` refuses to overwrite a non-empty project directory unless `--allow-non-empty` is passed; existing `.agents/` and `.git/` folders are safely ignored so you can copy `.agents/skills/evoloop-*` into an empty folder first. Optional flags `--git-init` and `--verify` can also initialize Git and run the offline test gate directly.)*

### Step 3: Refine the Constitution, Domain Logic & Generated `README.md`
Review and customize the generated files with the user's concrete domain details (or run **`evoloop-constitution`** to refine `.evoloop/constitution.md` and `.evoloop/config.yaml` interactively before expanding scenarios):
- **`.evoloop/constitution.md` & `.evoloop/config.yaml`**: Replace generic defaults with concrete, falsifiable domain invariants, prompt word budgets, and approval boundaries — every downstream skill (`evoloop-scenarios`, `evoloop-evaluate`, `evoloop-implement`, `evoloop-evolve`) relies on these rules to produce high-signal scenarios, clean prompts, and safe commits.
- **`AGENTS.md` and `skills/<domain>/SKILL.md`**: Align concrete tool-selection rules, input validation, error recovery, and response examples with `.evoloop/constitution.md`.
- **`README.md`**: Verify the generated artifact inventory, prerequisites, environment variables, app run command, and test commands reflect any domain-specific customizations you add, written according to `writing-guide.md`.
- **Runtime client & agent** (`src/<pkg>/client.py` + `agent.py`, or `src/main/java/<pkg>/...`): Refine tool signatures/descriptions, implement real backend calls if requested, keep `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` (`<= 120` words), and ensure all code comments, docstrings, and Javadocs follow `writing-guide.md`.
- **Deterministic fakes** (`evals/fakes.py` or `Fake<Domain>Client.java`): Populate realistic deterministic test fixtures for each tool.

### Step 4: Initialize Git, Validate Scenarios & Verify Offline Gate
Run the standard Day-1 verification steps (or pass `--git-init --verify` to `scaffold_agent.py`):

1. **Initialize Git** (if not already a repo):
   ```bash
   git init
   ```
2. **Validate the starter scenario dataset:**
   ```bash
   # Python:
   uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
     evals/datasets/<domain>_flows.yaml \
     --config .evoloop/config.yaml \
     --harness evals/harness.py

   # Java:
   uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
     evals/datasets/<domain>_flows.yaml \
     --config .evoloop/config.yaml
   ```
3. **Sync dependencies and run the offline test gate:**
   - **Python:** `uv sync --group eval && uv run pytest`
   - **Java (Maven):** `mvn test`
   - **Java (Gradle):** `./gradlew test`
4. **Commit the baseline:**
   ```bash
   git add .
   git commit -m "feat: initial runnable evaluation-ready <domain> agent application"
   ```

### Step 5: Hand Off to the Evaluation Loop
Once the offline gate passes 100%, guide the user to:
1. **`evoloop-constitution`** *(recommended if defaults were used)* — Refine `.evoloop/constitution.md` and `.evoloop/config.yaml` with concrete domain invariants, prompt budgets, and approval boundaries so downstream scenarios and triage are maximally sharp.
2. **`evoloop-scenarios`** — Expand `evals/datasets/<domain>_flows.yaml` from your constitution across happy path, input validation, multi-turn, error recovery, edge cases, and scope adherence.
3. **`evoloop-evaluate`** — Run the baseline live evaluation against an OpenAI-compatible LLM endpoint.
4. **`evoloop-implement`** / **`evoloop-evolve`** — Iterate toward 100% pass rate with traceable commits and circuit-breaker safeguards.
