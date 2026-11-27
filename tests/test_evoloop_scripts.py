"""Unit and integration tests for all evoloop deterministic helper scripts and templates."""

from __future__ import annotations

import importlib.util
import json
import py_compile
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


scaffold_mod = _load_module(
    "scaffold_evals", SKILLS_ROOT / "evoloop-init" / "scripts" / "scaffold_evals.py"
)
validate_mod = _load_module(
    "validate_scenarios", SKILLS_ROOT / "evoloop-scenarios" / "scripts" / "validate_scenarios.py"
)
parse_mod = _load_module(
    "parse_pytest_report", SKILLS_ROOT / "evoloop-evaluate" / "scripts" / "parse_pytest_report.py"
)
junit_mod = _load_module(
    "parse_junit_report", SKILLS_ROOT / "evoloop-evaluate" / "scripts" / "parse_junit_report.py"
)
validate_parsed_mod = _load_module(
    "validate_parsed_report", SKILLS_ROOT / "evoloop-evaluate" / "scripts" / "validate_parsed_report.py"
)
dispatch_mod = _load_module(
    "parse_report", SKILLS_ROOT / "evoloop-evaluate" / "scripts" / "parse_report.py"
)
index_mod = _load_module(
    "update_eval_index", SKILLS_ROOT / "evoloop-evaluate" / "scripts" / "update_eval_index.py"
)
scope_mod = _load_module(
    "check_scope", SKILLS_ROOT / "evoloop-implement" / "scripts" / "check_scope.py"
)
heal_mod = _load_module(
    "heal_state", SKILLS_ROOT / "evoloop-heal" / "scripts" / "heal_state.py"
)


def test_scaffold_project_deepagents_and_syntax_check(tmp_path: Path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "demo"\nversion = "0.1.0"\n', encoding="utf-8")

    actions = scaffold_mod.scaffold_project(tmp_path, domain="billing", framework="deepagents")
    assert any("CREATE: evals/adapter.py" in a for a in actions)
    assert any("CREATE: evals/deepagents_adapter.py" in a for a in actions)
    assert any("CREATE: evals/datasets/billing_flows.yaml" in a for a in actions)
    assert any("Added [dependency-groups].eval" in a for a in actions)

    # Every generated .py file must compile cleanly
    for py_file in tmp_path.rglob("*.py"):
        py_compile.compile(str(py_file), doraise=True)

    # Running a second time without --force must skip all scaffolded files and persist config
    actions2 = scaffold_mod.scaffold_project(tmp_path, domain="billing", framework="deepagents")
    assert all(
        a.startswith("EXISTS (skipped)") or a.startswith("PERSIST:") for a in actions2
    )
    cfg = yaml.safe_load((tmp_path / ".evoloop" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["project"]["stack"] == "python"
    assert cfg["project"]["report_format"] == "pytest"

    # Starter dataset must pass scenario validator against scaffolded harness
    rc = validate_mod.main(
        [
            str(tmp_path / "evals" / "datasets" / "billing_flows.yaml"),
            "--harness",
            str(tmp_path / "evals" / "harness.py"),
        ]
    )
    assert rc == 0


def test_scaffold_custom_framework_omits_deepagents_adapter(tmp_path: Path):
    scaffold_mod.scaffold_project(tmp_path, domain="support", framework="custom")
    assert (tmp_path / "evals" / "adapter.py").is_file()
    assert not (tmp_path / "evals" / "deepagents_adapter.py").exists()


def test_validate_scenarios_catches_errors_and_warnings(tmp_path: Path):
    harness = tmp_path / "harness.py"
    harness.write_text('DOMAIN_TOOLS = frozenset({"lookup_order"})\n', encoding="utf-8")
    tools = validate_mod.extract_domain_tools_from_harness(harness)
    assert tools == {"lookup_order"}

    bad_data = {
        "cases": [
            {
                "id": "dup_case",
                "description": "First",
                "category": "multi_turn",
                "turns": ["Hi", "Follow up"],
                "expected_tool_calls": [{"name": "unknown_tool", "args": {}}],
                "trajectory_match_mode": "invalid_mode",
                "max_tool_calls": 1,
                "grounded_any_of": [["sorry", "unable", "cannot", "couldn't", "apologize"]],
                "rubric_criteria": "Be helpful.",
            },
            {
                "id": "dup_case",
                "description": "Second",
                "category": "happy_path",
                "turns": ["Check"],
                "turn_assertions": [{"turn_index": 3, "required_tools": ["lookup_order"]}],
                "expected_tool_calls": [],
                "trajectory_match_mode": "strict",
                "max_tool_calls": 0,
                "rubric_criteria": "Ok.",
            },
        ]
    }
    errors, warnings = validate_mod.validate_dataset(bad_data, domain_tools=tools)
    assert any("unknown_tool" in e for e in errors)
    assert any("invalid_mode" in e for e in errors)
    assert any("duplicate case id" in e for e in errors)
    assert any("turn_index=3" in e for e in errors)
    assert any("no 'turn_assertions'" in w for w in warnings)
    assert any("brittle conversational synonym lists" in w for w in warnings)


def test_parse_real_contrib_reports():
    report_fail = REPO_ROOT / "contrib" / "evaluations" / "2026-11-22_14-05-35" / "report"
    parsed_fail = parse_mod.parse_report(report_fail.read_text(encoding="utf-8"), with_judge=True)
    assert parsed_fail["scenarios_total"] == 10
    assert parsed_fail["scenarios_passed"] == 7
    assert parsed_fail["checks_total"] == 60
    assert parsed_fail["checks_passed"] == 51
    assert parsed_fail["evaluators"]["efficiency_budget"]["passed"] == 10
    assert parsed_fail["evaluators"]["tool_policy"]["passed"] == 9
    assert parsed_fail["evaluators"]["trajectory_match"]["passed"] == 8

    report_pass = REPO_ROOT / "contrib" / "evaluations" / "2026-11-22_14-47-29" / "report"
    parsed_pass = parse_mod.parse_report(report_pass.read_text(encoding="utf-8"), with_judge=True)
    assert parsed_pass["scenarios_total"] == 10
    assert parsed_pass["scenarios_passed"] == 10
    assert parsed_pass["checks_total"] == 60
    assert parsed_pass["checks_passed"] == 60
    assert parsed_pass["judge_only_failures"] == []


def test_parse_report_detects_judge_only_failures():
    synthetic = """
collected 2 items
_________ test_agentic_flow[case_a] _________
E       AssertionError: Flow 'case_a' failed 1 check(s):
E           - [trajectory_quality] Judge misread turn boundary.
E         Final response: 'All good.'
E         Domain tool calls: [(0, 'tool_x', {})]
E         Skill loaded (SKILL.md): False
=== short test summary info ===
FAILED tests/test_agentic_flows.py::test_agentic_flow[case_a]
1 failed, 1 passed in 12.4s
"""
    parsed = parse_mod.parse_report(synthetic, with_judge=True)
    assert parsed["deterministic_checks_passed"] == parsed["deterministic_checks_total"]
    assert parsed["judge_only_failures"] == ["case_a"]


def test_update_eval_index_idempotent(tmp_path: Path):
    index_path = tmp_path / "evaluations" / "README.md"
    row1 = index_mod.build_row(
        timestamp="2026-11-23_10-00-00",
        git_head="abc1234",
        command="pytest --run-live-agent --run-judge",
        scenarios_passed=8,
        scenarios_total=10,
        checks_passed=56,
        checks_total=60,
        duration="7m 10s",
        has_progress=False,
    )
    index_mod.update_index(index_path, "2026-11-23_10-00-00", row1)
    assert "— (baseline)" in index_path.read_text(encoding="utf-8")

    # Update same timestamp in place
    row2 = index_mod.build_row(
        timestamp="2026-11-23_10-00-00",
        git_head="def5678",
        command="pytest --run-live-agent --run-judge",
        scenarios_passed=10,
        scenarios_total=10,
        checks_passed=60,
        checks_total=60,
        duration="6m 50s",
        has_progress=True,
    )
    index_mod.update_index(index_path, "2026-11-23_10-00-00", row2)
    text = index_path.read_text(encoding="utf-8")
    assert text.count("2026-11-23_10-00-00") == 5  # timestamp + 4 links on single row
    assert sum(1 for line in text.splitlines() if line.startswith("| `2026-11-23_10-00-00` |")) == 1
    assert "**10/10 (100%)**" in text
    assert "abc1234" not in text


def test_check_scope_blocks_scenarios_and_evaluators_by_default():
    res_ok = scope_mod.check_scope(["src/app/agent.py", "AGENTS.md", "tests/test_eval_framework.py"])
    assert res_ok["allowed"] is True

    res_scen = scope_mod.check_scope(["evals/datasets/billing_flows.yaml"])
    assert res_scen["allowed"] is False
    assert res_scen["blocked_scenarios"] == ["evals/datasets/billing_flows.yaml"]

    res_eval = scope_mod.check_scope(["evals/evaluators/llm_judge.py"])
    assert res_eval["allowed"] is False
    assert res_eval["blocked_evaluators"] == ["evals/evaluators/llm_judge.py"]

    res_approved = scope_mod.check_scope(
        ["evals/datasets/billing_flows.yaml", "evals/evaluators/llm_judge.py"],
        allow_scenario_edits=True,
        allow_evaluator_edits=True,
    )
    assert res_approved["allowed"] is True


def test_heal_state_circuit_breakers_and_approval_gates():
    base_state = {
        "config": {
            "max_iterations": 5,
            "require_approval_for_scenarios": True,
            "require_approval_for_evaluators": True,
            "stop_on_unrecovered_regression": True,
            "max_file_edits_same_failure": 3,
        },
        "best": None,
        "last_iteration_regressed": False,
        "history": [],
        "last_decision": None,
    }

    def _report(sc_p: int, ch_p: int, statuses: dict[str, str], judge_only: list[str] | None = None):
        return {
            "scenarios_passed": sc_p,
            "scenarios_total": 2,
            "checks_passed": ch_p,
            "checks_total": 12,
            "deterministic_checks_passed": 8 if judge_only else 6,
            "deterministic_checks_total": 8,
            "judge_only_failures": judge_only or [],
            "cases": [{"id": k, "status": v} for k, v in statuses.items()],
        }

    # 1. Approval required for scenario tasks
    tasks_scen = heal_mod.inspect_tasks_markdown(
        "## 1. Code Fixes\n- [x] None\n## 2. Skill Updates\n- [x] None\n## 3. Scenario Updates\n- [ ] Fix synonym list\n"
    )
    _, payload = heal_mod.evaluate_state(
        base_state,
        report=_report(1, 10, {"a": "PASS", "b": "FAIL"}),
        tasks_info=tasks_scen,
        timestamp="t1",
        git_head="h1",
    )
    assert payload["decision"] == "APPROVAL_REQUIRED_SCENARIO"

    # 2. Approval required for evaluator tasks + judge-only advisory
    tasks_eval = heal_mod.inspect_tasks_markdown(
        "## 1. Code Fixes\n- [ ] [REQUIRES APPROVAL: EVALUATOR] Fix evals/evaluators/llm_judge.py\n## 2. Skill Updates\n- [x] None\n## 3. Scenario Updates\n- [x] None\n"
    )
    _, payload = heal_mod.evaluate_state(
        base_state,
        report=_report(1, 11, {"a": "PASS", "b": "FAIL"}, judge_only=["b"]),
        tasks_info=tasks_eval,
        timestamp="t1",
        git_head="h1",
    )
    assert payload["decision"] == "APPROVAL_REQUIRED_EVALUATOR"
    assert "JUDGE_ONLY_AUDIT" in payload["advisories"]

    # 3. Unrecovered regression over 2 consecutive drops
    no_approval_tasks = {"code": ["Fix prompt"], "skill": [], "scenario": [], "evaluator_approval": []}
    s1, p1 = heal_mod.evaluate_state(
        base_state, report=_report(2, 11, {"a": "PASS", "b": "PASS"}), tasks_info=no_approval_tasks, timestamp="t1", git_head="best_sha"
    )
    assert p1["decision"] == "CONTINUE"
    s2, p2 = heal_mod.evaluate_state(
        s1, report=_report(1, 9, {"a": "PASS", "b": "FAIL"}), tasks_info=no_approval_tasks, timestamp="t2", git_head="drop1"
    )
    assert p2["decision"] == "CONTINUE"
    s3, p3 = heal_mod.evaluate_state(
        s2, report=_report(1, 8, {"a": "PASS", "b": "FAIL"}), tasks_info=no_approval_tasks, timestamp="t3", git_head="drop2"
    )
    assert p3["decision"] == "UNRECOVERED_REGRESSION"
    assert p3["best"]["git_head"] == "best_sha"

    # 4. Oscillation detection (PASS -> FAIL -> PASS -> FAIL)
    st = {**base_state, "config": {**base_state["config"], "stop_on_unrecovered_regression": False}}
    for i, b_status in enumerate(["PASS", "FAIL", "PASS", "FAIL"], start=1):
        st, p = heal_mod.evaluate_state(
            st,
            report=_report(1, 10, {"a": "FAIL", "b": b_status}),
            tasks_info=no_approval_tasks,
            timestamp=f"t{i}",
            git_head=f"h{i}",
        )
    assert p["decision"] == "OSCILLATION_DETECTED"

    # 5. Goal reached
    _, p_goal = heal_mod.evaluate_state(
        base_state,
        report=_report(2, 12, {"a": "PASS", "b": "PASS"}),
        tasks_info=no_approval_tasks,
        timestamp="t_win",
        git_head="win_sha",
    )
    assert p_goal["decision"] == "GOAL_REACHED"


def test_scaffold_java_stack_persists_gradle_config(tmp_path: Path):
    actions = scaffold_mod.scaffold_project(
        tmp_path,
        stack="java",
        domain="billing",
        build_tool="gradle",
        java_package="com.acme.billing",
    )
    assert any("FlowRunResult.java" in a for a in actions)
    assert any("AgenticFlowEvalTest.java" in a for a in actions)
    assert (tmp_path / "src/test/java/com/acme/billing/evals/AgentAdapter.java").is_file()
    assert (tmp_path / "src/test/java/com/acme/billing/evals/DeterministicEvaluators.java").is_file()
    assert (tmp_path / "src/test/java/com/acme/billing/evals/EvalFrameworkTest.java").is_file()
    assert (tmp_path / "evals/datasets/billing_flows.yaml").is_file()
    assert not (tmp_path / "evals/harness.py").exists()

    java_src = (tmp_path / "src/test/java/com/acme/billing/evals/AgenticFlowEvalTest.java").read_text(encoding="utf-8")
    assert "package com.acme.billing.evals;" in java_src
    assert 'Path.of("evals/datasets/billing_flows.yaml")' in java_src

    cfg = yaml.safe_load((tmp_path / ".evoloop/config.yaml").read_text(encoding="utf-8"))
    assert cfg["project"]["stack"] == "java"
    assert cfg["project"]["build_tool"] == "gradle"
    assert cfg["project"]["report_format"] == "junit-xml"
    assert cfg["commands"]["offline_test"] == "./gradlew test"
    assert cfg["paths"]["junit_reports_dir"] == "build/test-results/test"


def test_parsed_report_schema_and_junit_formatter(tmp_path: Path):
    # Ensure JSON schema file is valid JSON
    schema = json.loads(validate_parsed_mod.SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["properties"]["schema_version"]["const"] == "1.0"

    # Pytest parser output conforms to schema v1.0
    report_fail = REPO_ROOT / "contrib" / "evaluations" / "2026-11-22_14-05-35" / "report"
    pytest_parsed = parse_mod.parse_report(report_fail.read_text(encoding="utf-8"), with_judge=True)
    assert validate_parsed_mod.validate_parsed_report(pytest_parsed) == []
    assert pytest_parsed["schema_version"] == "1.0"
    assert pytest_parsed["stack"] == "python"
    assert pytest_parsed["report_format"] == "pytest"

    # JUnit XML parser output conforms to schema v1.0
    junit_xml = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="com.acme.billing.evals.AgenticFlowEvalTest" tests="2" failures="1" errors="0" skipped="0" time="14.5">
  <testcase classname="com.acme.billing.evals.AgenticFlowEvalTest" name="testAgenticFlow(Map)[1] happy_path_example" time="6.2"/>
  <testcase classname="com.acme.billing.evals.AgenticFlowEvalTest" name="testAgenticFlow(Map)[2] vague_input_no_tools" time="8.3">
    <failure message="Flow 'vague_input_no_tools' failed 1 check(s):" type="org.opentest4j.AssertionFailedError">Flow 'vague_input_no_tools' failed 1 check(s):
  - [tool_policy] Forbidden tool called: example_tool
Final response: Please specify an order ID.
Domain tool calls: [DomainToolCall[name=example_tool, args={}, turnIndex=0]]
Skill loaded (SKILL.md): false</failure>
  </testcase>
</testsuite>
"""
    junit_path = tmp_path / "TEST-AgenticFlowEvalTest.xml"
    junit_path.write_text(junit_xml, encoding="utf-8")

    cfg_path = tmp_path / ".evoloop" / "config.yaml"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(
        yaml.safe_dump({"project": {"stack": "java", "report_format": "junit-xml"}}),
        encoding="utf-8",
    )

    out_path = tmp_path / "parsed.json"
    rc = dispatch_mod.main(
        [str(junit_path), "--config", str(cfg_path), "--out", str(out_path)]
    )
    assert rc == 0
    parsed = json.loads(out_path.read_text(encoding="utf-8"))
    assert validate_parsed_mod.validate_parsed_report(parsed) == []
    assert parsed["stack"] == "java"
    assert parsed["report_format"] == "junit-xml"
    assert parsed["scenarios_passed"] == 1
    assert parsed["scenarios_total"] == 2
    assert parsed["checks_passed"] == 7
    assert parsed["checks_total"] == 8
    assert parsed["evaluators"]["tool_policy"]["failed_cases"] == ["vague_input_no_tools"]

    # Invalid payload must fail schema validation
    bad_errors = validate_parsed_mod.validate_parsed_report({"schema_version": "0.9"})
    assert len(bad_errors) > 0
