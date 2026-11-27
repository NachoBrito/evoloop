# Agentic Flow Evaluation Analysis — <TIMESTAMP>

## 1. Execution Summary & Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `<TIMESTAMP>` |
| **Git HEAD** | `<SHORT_SHA>` (`<COMMIT_SUBJECT>`) |
| **Command** | `<COMMAND>` |
| **Scenarios** | `<TOTAL>` total (**`<PASSED>` passed**, **`<FAILED>` failed** — **`<PASS_PCT>%` pass rate**) |
| **Individual Checks** | **`<CHECKS_PASSED>/<CHECKS_TOTAL>` passed (`<CHECKS_PCT>%`)** |
| **Deterministic Checks** | **`<DET_PASSED>/<DET_TOTAL>`** |
| **Total Duration** | `<DURATION_HUMAN>` (`<DURATION_SECONDS>s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | [progress.md](./progress.md) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `<case_id>` | `<category>` | **PASS / FAIL** | — |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `<X/N>` | None |
| `tool_policy` | Deterministic | `<X/N>` | None |
| `efficiency_budget` | Deterministic | `<X/N>` | None |
| `groundedness` | Deterministic | `<X/N>` | None |
| `trajectory_quality` | LLM Judge | `<X/N>` | None |
| `response_quality` | LLM Judge | `<X/N>` | None |

---

## 2. Root-Cause Analysis (4-Bucket Triage)

> Classify every failing scenario into exactly one primary bucket. Check `skill_loaded` and inspect judge-formatted inputs whenever deterministic checks pass and only a judge fails.

### Bucket 1: Code / Harness / Agent Runtime Bugs
- None (or list specific case IDs, evidence from `report`, and root cause)

### Bucket 2: Evaluator / Judge Bugs
- None (or list specific case IDs, exact formatted input defect, and required offline unit test)

### Bucket 3: Skill / Agent Memory Gaps
- None (or list specific case IDs, `skill_loaded` status, and missing/ambiguous rule)

### Bucket 4: Scenario Definition Issues
- None (or list specific case IDs and objective evidence proving scenario defect vs. agent bug)
