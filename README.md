# Evoloop — Agentic Flow Evaluation & Self-Evolving Skill Suite

**Evoloop** is a Spec Kit–inspired, cross-agent `.agents/skills/` bundle that automates evaluation-driven agentic flow development across **two clear user journeys**:

```text
1. New Agent from Scratch (Greenfield):
   evoloop-new ────────────────────────────────► scenarios → evaluate ⇄ implement (or evolve)

2. Existing Agent Repository (Brownfield):
   constitution → init (non-destructive) ──────► scenarios → evaluate ⇄ implement (or evolve)
```

It codifies the repeatable **Evaluate → Analyze → Compare Progress → Propose Tasks → Implement (Traceable Commits) → Re-Evaluate** methodology documented in [contrib/evaluations/HOWTO.md](./contrib/evaluations/HOWTO.md) and [contrib/project-analysis.md](./contrib/project-analysis.md), with native multi-language support for **Python** (`uv` + `pytest`) and **Java** (`Maven`/`Gradle` + JUnit 5).

---

## Skills Included (`.agents/skills/`)

| Skill | Journey | Purpose | Deterministic Scripts |
| :--- | :--- | :--- | :--- |
| **`evoloop-new`** | Greenfield | Creates a minimal runnable, evaluation-ready agent application from an empty folder (`deepagents`/`custom` Python CLI, or `custom`/`micronaut`/`spring-ai`/`langchain4j` Java app, plus testable client interface, default checkpointer, compact `SYSTEM_PROMPT`, generated `README.md`, `AGENTS.md`, `SKILL.md`, `.evoloop/`, wired evals, starter scenarios, offline tests). | `scaffold_agent.py` |
| **`evoloop-constitution`** | Brownfield *(or refine)* | Creates or refines `.evoloop/constitution.md` and `.evoloop/config.yaml` (domain invariants, prompt budgets, protected paths, approval gates). | — |
| **`evoloop-init`** | Brownfield | Inspects an existing repository without touching runtime code, persists the detected/selected stack (`python` or `java`) in `.evoloop/config.yaml`, and scaffolds only the evaluation harness, adapter stubs, starter dataset, and `evaluations/README.md`. | `scaffold_evals.py` |
| **`evoloop-scenarios`** | Both | Authors and validates YAML flow scenarios under `evals/datasets/` (enforcing factual tokens, `turn_assertions`, and anti-hallucination checks). | `validate_scenarios.py` |
| **`evoloop-evaluate`** | Both | Runs native live/judge evals (`pytest`, JUnit 5, or JSON), saves raw output to `evaluations/<ts>/report`, validates `parsed.json` (v1.0), generates `analysis.md`, `progress.md`, `tasks.md`, and updates `evaluations/README.md`. | `parse_report.py`, `parse_pytest_report.py`, `parse_junit_report.py`, `validate_parsed_report.py`, `update_eval_index.py` |
| **`evoloop-implement`** | Both | Executes `tasks.md` section-by-section with offline test gate, protected-path scope guard, and atomic commits carrying `Eval: evaluations/<ts>/analysis.md` trailers. | `check_scope.py`, `commit_section.py` |
| **`evoloop-evolve`** | Both | Bounded self-evolving orchestrator with fresh subagent dispatch per phase, circuit breakers (max iterations, regression, oscillation, judge-only audit), and mandatory human approval for Scenario and Evaluator changes. | `evolve_state.py` |

---

## Getting Started Guides

Choose the guide that matches your starting point:

- [**Creating a New Agent from Scratch (Greenfield)**](./docs/guides/new-agent-howto.md) — Start from an empty folder with `evoloop-new` (Python or Java) and walk through the full evaluation & self-evolving loop.
- [**Adopting Evoloop in an Existing Agent (Brownfield)**](./docs/guides/existing-agent-howto.md) — Inspect an existing Python or Java agent repo with `evoloop-constitution` + `evoloop-init` without overwriting runtime code.
- [**Multi-Language Support & Adding New Stacks**](./docs/guides/adding-language-support.md) — Native Python (`pytest`) & Java (JUnit 5 / JUnit XML) support, the `parsed.json` v1.0 schema, and how to add brownfield & greenfield templates for new languages.

---

## Quick CLI Usage

Evoloop is completely domain-agnostic and has no dependency on any specific example agent. Copy `.agents/skills/evoloop-*` into your target repository's `.agents/skills/` directory (or your global agent skills directory). Every helper script uses PEP 723 inline metadata and runs directly with `uv run`:

**Greenfield (start from an empty folder):**
```bash
# Python (deepagents or custom):
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . --project-name billing-assistant --domain billing \
  --stack python --framework deepagents --tools get_account,list_invoices --git-init

# Java (maven or gradle):
uv run .agents/skills/evoloop-new/scripts/scaffold_agent.py \
  --target . --project-name billing-assistant --domain billing \
  --stack java --build-tool maven --java-package com.example.billing \
  --tools get_account,list_invoices --git-init
```

**Brownfield (add evoloop to an existing repository):**
```bash
# 1. Inspect the existing repository (read-only)
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --detect

# 2. Scaffold evaluation harness only (auto-detects stack/build tool, never touches runtime code)
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --domain billing

# 3. Validate scenarios
uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
  evals/datasets/billing_flows.yaml --config .evoloop/config.yaml --harness evals/harness.py
```

---

## Reference Example (`contrib/`)

The [`contrib/`](./contrib) directory is included solely as historical reference material showing the real-world workflow that inspired `evoloop` — **none of the skills or scripts depend on it**:

- [`contrib/project-analysis.md`](./contrib/project-analysis.md) — Architectural design notes, safeguard rationale, and lessons learned.
- [`contrib/evaluations/`](./contrib/evaluations) — A complete 10-run optimization campaign from a separate Weather Agent project (`5/10` → `10/10` scenarios, `49/60` → `60/60` checks), illustrating the artifact format (`report`, `analysis.md`, `progress.md`, `tasks.md`, and `evaluations/README.md`) and process playbook ([`HOWTO.md`](./contrib/evaluations/HOWTO.md)) that `evoloop` automates for any agent domain.

---

## Running Evoloop's Own Test Suite

```bash
uv run --with pytest --with pyyaml pytest tests/test_evoloop_scripts.py
```
