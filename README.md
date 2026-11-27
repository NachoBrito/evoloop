# Evoloop — Agentic Flow Evaluation & Self-Healing Skill Suite

**Evoloop** is a Spec Kit–inspired, cross-agent `.agents/skills/` bundle that automates evaluation-driven agentic flow development:

```text
constitution → init → scenarios → evaluate ⇄ implement (or automated via heal)
```

It codifies the repeatable **Evaluate → Analyze → Compare Progress → Propose Tasks → Implement (Traceable Commits) → Re-Evaluate** methodology documented in [contrib/evaluations/HOWTO.md](./contrib/evaluations/HOWTO.md) and [contrib/project-analysis.md](./contrib/project-analysis.md).

---

## Skills Included (`.agents/skills/`)

| Skill | Purpose | Deterministic Scripts |
| :--- | :--- | :--- |
| **`evoloop-constitution`** | Creates `.evoloop/constitution.md` and `.evoloop/config.yaml` (invariants, prompt budgets, protected paths, approval gates). | — |
| **`evoloop-init`** | Scaffolds `evals/` (framework-agnostic `AgentAdapter` + built-in `DeepAgentsAdapter`), `tests/`, `evaluations/README.md`, and `pyproject.toml` eval group. | `scaffold_evals.py` |
| **`evoloop-scenarios`** | Authors and validates YAML flow scenarios under `evals/datasets/` (enforcing factual tokens, `turn_assertions`, and anti-hallucination checks). | `validate_scenarios.py` |
| **`evoloop-evaluate`** | Runs live/judge evals, saves raw output to `evaluations/<ts>/report`, generates `analysis.md`, `progress.md`, `tasks.md`, and updates `evaluations/README.md`. | `parse_pytest_report.py`, `update_eval_index.py` |
| **`evoloop-implement`** | Executes `tasks.md` section-by-section with offline pytest gate, scope guard, and atomic commits carrying `Eval: evaluations/<ts>/analysis.md` trailers. | `check_scope.py`, `commit_section.py` |
| **`evoloop-heal`** | Bounded self-healing orchestrator with fresh subagent dispatch per phase, circuit breakers (max iterations, regression, oscillation, judge-only audit), and mandatory human approval for Scenario and Evaluator changes. | `heal_state.py` |

---

## Getting Started

- [**How to Build a New Agent from Scratch with Evoloop**](./docs/guides/new-agent-howto.md) — End-to-end walkthrough from an empty folder using the Weather Agent as a concrete reference.
- [**Multi-Language Support & Adding New Stacks**](./docs/guides/adding-language-support.md) — Native Python (`pytest`) & Java (JUnit 5 / JUnit XML) support, the `parsed.json` v1.0 schema, and how to add new languages.

## Using in Any Target Project

Evoloop is completely domain-agnostic and has no dependency on any specific example agent. Copy `.agents/skills/evoloop-*` into your target repository's `.agents/skills/` directory (or your global agent skills directory). Every helper script uses PEP 723 inline metadata and runs directly with `uv run`:

```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --domain <domain>
uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py evals/datasets/<domain>_flows.yaml --harness evals/harness.py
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
