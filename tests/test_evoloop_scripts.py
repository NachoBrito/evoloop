"""Unit and integration tests for all evoloop deterministic helper scripts and templates."""

from __future__ import annotations

import importlib.util
import json
import py_compile
import re
import shutil
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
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


scaffold_agent_mod = _load_module(
    "scaffold_agent", SKILLS_ROOT / "evoloop-new" / "scripts" / "scaffold_agent.py"
)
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
evolve_mod = _load_module(
    "evolve_state", SKILLS_ROOT / "evoloop-evolve" / "scripts" / "evolve_state.py"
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

    res_const = scope_mod.check_scope([".evoloop/memory/constitution.md", ".evoloop/config.yaml"])
    assert res_const["allowed"] is False
    assert res_const["blocked_scenarios"] == [".evoloop/memory/constitution.md", ".evoloop/config.yaml"]

    res_eval = scope_mod.check_scope(["evals/evaluators/llm_judge.py"])
    assert res_eval["allowed"] is False
    assert res_eval["blocked_evaluators"] == ["evals/evaluators/llm_judge.py"]

    res_approved = scope_mod.check_scope(
        ["evals/datasets/billing_flows.yaml", "evals/evaluators/llm_judge.py"],
        allow_scenario_edits=True,
        allow_evaluator_edits=True,
    )
    assert res_approved["allowed"] is True


def test_evolve_state_circuit_breakers_and_approval_gates():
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
    tasks_scen = evolve_mod.inspect_tasks_markdown(
        "## 1. Code Fixes\n- [x] None\n## 2. Skill Updates\n- [x] None\n## 3. Scenario Updates\n- [ ] Fix synonym list\n"
    )
    _, payload = evolve_mod.evaluate_state(
        base_state,
        report=_report(1, 10, {"a": "PASS", "b": "FAIL"}),
        tasks_info=tasks_scen,
        timestamp="t1",
        git_head="h1",
    )
    assert payload["decision"] == "APPROVAL_REQUIRED_SCENARIO"

    # 2. Approval required for evaluator tasks + judge-only advisory
    tasks_eval = evolve_mod.inspect_tasks_markdown(
        "## 1. Code Fixes\n- [ ] [REQUIRES APPROVAL: EVALUATOR] Fix evals/evaluators/llm_judge.py\n## 2. Skill Updates\n- [x] None\n## 3. Scenario Updates\n- [x] None\n"
    )
    _, payload = evolve_mod.evaluate_state(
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
    s1, p1 = evolve_mod.evaluate_state(
        base_state, report=_report(2, 11, {"a": "PASS", "b": "PASS"}), tasks_info=no_approval_tasks, timestamp="t1", git_head="best_sha"
    )
    assert p1["decision"] == "CONTINUE"
    s2, p2 = evolve_mod.evaluate_state(
        s1, report=_report(1, 9, {"a": "PASS", "b": "FAIL"}), tasks_info=no_approval_tasks, timestamp="t2", git_head="drop1"
    )
    assert p2["decision"] == "CONTINUE"
    s3, p3 = evolve_mod.evaluate_state(
        s2, report=_report(1, 8, {"a": "PASS", "b": "FAIL"}), tasks_info=no_approval_tasks, timestamp="t3", git_head="drop2"
    )
    assert p3["decision"] == "UNRECOVERED_REGRESSION"
    assert p3["best"]["git_head"] == "best_sha"

    # 4. Oscillation detection (PASS -> FAIL -> PASS -> FAIL)
    st = {**base_state, "config": {**base_state["config"], "stop_on_unrecovered_regression": False}}
    for i, b_status in enumerate(["PASS", "FAIL", "PASS", "FAIL"], start=1):
        st, p = evolve_mod.evaluate_state(
            st,
            report=_report(1, 10, {"a": "FAIL", "b": b_status}),
            tasks_info=no_approval_tasks,
            timestamp=f"t{i}",
            git_head=f"h{i}",
        )
    assert p["decision"] == "OSCILLATION_DETECTED"

    # 5. Goal reached
    _, p_goal = evolve_mod.evaluate_state(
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
    assert (tmp_path / "src/test/java/com/acme/billing/evals/LlmJudgeEvaluators.java").is_file()
    assert (tmp_path / "src/test/java/com/acme/billing/evals/EvalFrameworkTest.java").is_file()
    assert (tmp_path / "evals/datasets/billing_flows.yaml").is_file()
    assert not (tmp_path / "evals/harness.py").exists()

    java_src = (tmp_path / "src/test/java/com/acme/billing/evals/AgenticFlowEvalTest.java").read_text(encoding="utf-8")
    assert "package com.acme.billing.evals;" in java_src
    assert 'Path.of("evals/datasets/billing_flows.yaml")' in java_src
    assert 'System.getProperty("runJudge", "false")' in java_src
    assert "[evoloop] runJudge=true" in java_src
    assert "LlmJudgeEvaluators.runAll(run, flowCase)" in java_src

    cfg = yaml.safe_load((tmp_path / ".evoloop/config.yaml").read_text(encoding="utf-8"))
    assert cfg["project"]["stack"] == "java"
    assert cfg["project"]["build_tool"] == "gradle"
    assert cfg["project"]["report_format"] == "junit-xml"
    assert cfg["commands"]["offline_test"] == "./gradlew test"
    assert cfg["paths"]["junit_reports_dir"] == "build/test-results/test"
    assert "src/test/java/com/acme/billing/evals/LlmJudgeEvaluators.java" in cfg["governance"]["evaluator_paths"]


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


def test_detect_project_brownfield_python_java_and_empty(tmp_path: Path):
    # 1. Existing Python (deepagents) repo
    py_repo = tmp_path / "py_repo"
    (py_repo / "src" / "acme_bot").mkdir(parents=True)
    (py_repo / "pyproject.toml").write_text(
        '[project]\nname = "acme-bot"\nversion = "0.1.0"\ndependencies = ["deepagents>=0.1.0"]\n',
        encoding="utf-8",
    )
    (py_repo / "src" / "acme_bot" / "support_agent.py").write_text("SYSTEM_PROMPT = 'hi'\n", encoding="utf-8")

    py_info = scaffold_mod.detect_project(py_repo)
    assert py_info["has_manifest"] is True
    assert py_info["stack"] == "python"
    assert py_info["build_tool"] == "uv"
    assert py_info["framework"] == "deepagents"
    assert py_info["project_name"] == "acme-bot"
    assert py_info["system_prompt_file"] == "src/acme_bot/support_agent.py"
    assert py_info["suggested_skill"] == "evoloop-init"

    # 2. Existing Java (Maven + Spring AI) repo
    mvn_repo = tmp_path / "mvn_repo"
    java_src = mvn_repo / "src" / "main" / "java" / "com" / "acme" / "orders"
    java_src.mkdir(parents=True)
    (mvn_repo / "pom.xml").write_text(
        "<project><artifactId>order-agent</artifactId><dependencies>spring-ai</dependencies></project>\n",
        encoding="utf-8",
    )
    (java_src / "OrderAgent.java").write_text(
        "package com.acme.orders;\npublic class OrderAgent {}\n", encoding="utf-8"
    )

    mvn_info = scaffold_mod.detect_project(mvn_repo)
    assert mvn_info["stack"] == "java"
    assert mvn_info["build_tool"] == "maven"
    assert mvn_info["framework"] == "spring-ai"
    assert mvn_info["project_name"] == "order-agent"
    assert mvn_info["java_package"] == "com.acme.orders"
    assert mvn_info["system_prompt_file"] == "src/main/java/com/acme/orders/OrderAgent.java"

    # 3. Existing Java (Gradle + LangChain4j) repo
    gradle_repo = tmp_path / "gradle_repo"
    gradle_repo.mkdir()
    (gradle_repo / "build.gradle.kts").write_text(
        'dependencies { implementation("dev.langchain4j:langchain4j-open-ai:1.0.0") }\n',
        encoding="utf-8",
    )
    (gradle_repo / "settings.gradle.kts").write_text('rootProject.name = "billing-java"\n', encoding="utf-8")

    gradle_info = scaffold_mod.detect_project(gradle_repo)
    assert gradle_info["stack"] == "java"
    assert gradle_info["build_tool"] == "gradle"
    assert gradle_info["framework"] == "langchain4j"
    assert gradle_info["project_name"] == "billing-java"

    # 4. Existing Java (Maven + Micronaut) repo
    mn_repo = tmp_path / "mn_repo"
    mn_repo.mkdir()
    (mn_repo / "pom.xml").write_text(
        "<project><artifactId>mn-agent</artifactId><dependencies>io.micronaut.langchain4j</dependencies></project>\n",
        encoding="utf-8",
    )
    mn_info = scaffold_mod.detect_project(mn_repo)
    assert mn_info["stack"] == "java"
    assert mn_info["build_tool"] == "maven"
    assert mn_info["framework"] == "micronaut"

    # 5. Empty greenfield folder (only .agents/skills copied)
    empty_repo = tmp_path / "empty_repo"
    (empty_repo / ".agents" / "skills").mkdir(parents=True)
    empty_info = scaffold_mod.detect_project(empty_repo)
    assert empty_info["has_manifest"] is False
    assert empty_info["is_empty_project"] is True
    assert empty_info["suggested_skill"] == "evoloop-new"


def test_brownfield_init_preserves_existing_runtime_files(tmp_path: Path):
    (tmp_path / "src" / "existing_app").mkdir(parents=True)
    (tmp_path / "skills" / "billing").mkdir(parents=True)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "existing-app"\nversion = "0.1.0"\ndependencies = ["openai>=1.0"]\n',
        encoding="utf-8",
    )
    agent_code = 'SYSTEM_PROMPT = "Existing production prompt."\n'
    agents_md = "# Existing AGENTS.md\n"
    skill_md = "# Existing SKILL.md\n"
    (tmp_path / "src" / "existing_app" / "agent.py").write_text(agent_code, encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text(agents_md, encoding="utf-8")
    (tmp_path / "skills" / "billing" / "SKILL.md").write_text(skill_md, encoding="utf-8")

    rc = scaffold_mod.main(["--target", str(tmp_path), "--domain", "billing"])
    assert rc == 0

    # Runtime files must remain byte-for-byte untouched
    assert (tmp_path / "src" / "existing_app" / "agent.py").read_text(encoding="utf-8") == agent_code
    assert (tmp_path / "AGENTS.md").read_text(encoding="utf-8") == agents_md
    assert (tmp_path / "skills" / "billing" / "SKILL.md").read_text(encoding="utf-8") == skill_md

    # Eval harness and auto-detected config must be persisted
    assert (tmp_path / "evals" / "harness.py").is_file()
    assert not (tmp_path / "evals" / "deepagents_adapter.py").exists()
    cfg = yaml.safe_load((tmp_path / ".evoloop" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["project"]["name"] == "existing-app"
    assert cfg["project"]["stack"] == "python"
    assert cfg["project"]["framework"] == "custom"
    assert cfg["paths"]["system_prompt_file"] == "src/existing_app/agent.py"


def test_greenfield_python_deepagents_and_custom(tmp_path: Path):
    # 1. Python deepagents (with pre-copied .agents/skills/ folder allowed)
    da_dir = tmp_path / "billing-assistant"
    (da_dir / ".agents" / "skills").mkdir(parents=True)

    actions = scaffold_agent_mod.scaffold_agent(
        da_dir,
        project_name="billing-assistant",
        domain="billing",
        stack="python",
        framework="deepagents",
        tools="get_account,list_invoices",
    )
    assert any("CREATE: pyproject.toml" in a for a in actions)
    assert (da_dir / "README.md").is_file()
    assert (da_dir / "src" / "billing_assistant" / "client.py").is_file()
    assert (da_dir / "src" / "billing_assistant" / "agent.py").is_file()
    assert (da_dir / "src" / "billing_assistant" / "cli.py").is_file()
    assert (da_dir / "src" / "billing_assistant" / "__main__.py").is_file()
    assert (da_dir / "AGENTS.md").is_file()
    assert (da_dir / "skills" / "billing" / "SKILL.md").is_file()
    assert (da_dir / ".evoloop" / "memory" / "constitution.md").is_file()
    assert not (da_dir / ".evoloop" / "constitution.md").exists()
    assert (da_dir / "evals" / "deepagents_adapter.py").is_file()
    assert (da_dir / "evaluations" / "README.md").is_file()

    da_const = (da_dir / ".evoloop" / "memory" / "constitution.md").read_text(encoding="utf-8")
    assert "## Core Principles" in da_const
    assert "## Operational Guardrails" in da_const
    assert "## Verification, Quality Gates, and Review Standards" in da_const
    assert "## Governance" in da_const
    assert "**Version**:" in da_const
    assert "Domain Invariants" not in da_const
    assert "Tool-Grounded Facts Only" not in da_const

    da_skill = (da_dir / "skills" / "billing" / "SKILL.md").read_text(encoding="utf-8")
    assert "## Behavioral Rules" in da_skill
    assert "Tool-Grounded Facts Only" in da_skill

    da_readme = (da_dir / "README.md").read_text(encoding="utf-8")
    assert "# billing-assistant" in da_readme
    assert "uv run billing-assistant" in da_readme
    assert "src/billing_assistant/cli.py" in da_readme
    assert ".evoloop/memory/constitution.md" in da_readme

    # Zero unresolved template placeholders in generated text files
    for gen_file in da_dir.rglob("*"):
        if gen_file.is_file() and ".agents" not in gen_file.parts:
            text = gen_file.read_text(encoding="utf-8")
            assert "__DOMAIN" not in text and "__PROJECT_NAME__" not in text and "__PACKAGE__" not in text
            assert "__RUN_APP_SECTION_MD__" not in text and "__PROJECT_LAYOUT_MD__" not in text
            assert "__DATE__" not in text and "__BEHAVIOR_RULES_MD__" not in text

    # Every generated .py file compiles cleanly
    for py_file in da_dir.rglob("*.py"):
        py_compile.compile(str(py_file), doraise=True)

    # Starter dataset validates cleanly against wired DOMAIN_TOOLS
    rc = validate_mod.main(
        [
            str(da_dir / "evals" / "datasets" / "billing_flows.yaml"),
            "--config",
            str(da_dir / ".evoloop" / "config.yaml"),
            "--harness",
            str(da_dir / "evals" / "harness.py"),
        ]
    )
    assert rc == 0

    cfg = yaml.safe_load((da_dir / ".evoloop" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["project"]["name"] == "billing-assistant"
    assert cfg["project"]["stack"] == "python"
    assert cfg["project"]["framework"] == "deepagents"
    assert cfg["paths"]["constitution"] == ".evoloop/memory/constitution.md"
    assert ".evoloop/memory/constitution.md" in cfg["governance"]["protected_paths"]
    assert ".evoloop/config.yaml" in cfg["governance"]["protected_paths"]
    assert cfg["paths"]["system_prompt_file"] == "src/billing_assistant/agent.py"

    # 2. Python custom framework — verify runtime invariants directly offline
    custom_dir = tmp_path / "support-assistant"
    scaffold_agent_mod.scaffold_agent(
        custom_dir,
        project_name="support-assistant",
        domain="support",
        stack="python",
        framework="custom",
        tools="lookup_ticket,escalate_ticket",
    )
    assert not (custom_dir / "evals" / "deepagents_adapter.py").exists()
    for py_file in custom_dir.rglob("*.py"):
        py_compile.compile(str(py_file), doraise=True)

    # Import generated custom package + fake client and verify protocol, prompt budget, and checkpointer
    sys.path.insert(0, str(custom_dir / "src"))
    sys.path.insert(0, str(custom_dir))
    try:
        client_mod = _load_module("support_assistant.client", custom_dir / "src" / "support_assistant" / "client.py")
        agent_mod = _load_module("support_assistant.agent", custom_dir / "src" / "support_assistant" / "agent.py")
        fakes_mod = _load_module("support_evals_fakes", custom_dir / "evals" / "fakes.py")

        assert len(agent_mod.SYSTEM_PROMPT.split()) <= 120
        fake = fakes_mod.FakeSupportClient()
        assert isinstance(fake, client_mod.SupportClient)
        rec = fake.lookup_ticket("T-100")
        assert rec.query == "T-100" and rec.status == "ok"

        agent = agent_mod.create_support_agent(fake)
        assert agent.checkpointer is not None
        msgs = agent.record_turn("t1", "Hello", "How can I help?")
        assert len(msgs) == 2
        assert "T-100" in agent.invoke_tool("lookup_ticket", "T-100")

        # Verify runnable default stub client and end-to-end tool-calling loop with mocked transport
        default_client = client_mod.DefaultSupportClient()
        assert default_client.lookup_ticket("T-200").status == "ok"

        responses = iter(
            [
                {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "",
                                "tool_calls": [
                                    {
                                        "id": "call_1",
                                        "type": "function",
                                        "function": {
                                            "name": "lookup_ticket",
                                            "arguments": '{"query": "T-100"}',
                                        },
                                    }
                                ],
                            }
                        }
                    ]
                },
                {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "Ticket T-100 status is ok.",
                            }
                        }
                    ]
                },
            ]
        )
        runnable_agent = agent_mod.create_support_agent(fake, transport=lambda _payload: next(responses))
        turn_out = runnable_agent.run_turn("Check ticket T-100", thread_id="loop-1")
        assert "T-100" in turn_out["final_response"]
        assert turn_out["tool_calls"] == [{"name": "lookup_ticket", "args": {"query": "T-100"}}]
        assert len(runnable_agent.checkpointer.get_messages("loop-1")) == 4

        outage = fakes_mod.FakeSupportClient(fail_mode="service_outage")
        with pytest.raises(RuntimeError, match="outage"):
            outage.lookup_ticket("T-100")
    finally:
        sys.path.remove(str(custom_dir / "src"))
        sys.path.remove(str(custom_dir))
        for mod_name in ("support_assistant.client", "support_assistant.agent", "support_evals_fakes"):
            sys.modules.pop(mod_name, None)

    rc_custom = validate_mod.main(
        [
            str(custom_dir / "evals" / "datasets" / "support_flows.yaml"),
            "--harness",
            str(custom_dir / "evals" / "harness.py"),
        ]
    )
    assert rc_custom == 0


def test_greenfield_java_maven_and_gradle(tmp_path: Path):
    # 1. Java Maven + Spring AI runnable HTTP app
    mvn_dir = tmp_path / "orders-java-spring"
    scaffold_agent_mod.scaffold_agent(
        mvn_dir,
        project_name="orders-agent",
        domain="orders",
        stack="java",
        build_tool="maven",
        framework="spring-ai",
        java_package="com.acme.orders",
        tools="get_order,cancel_order",
    )
    assert (mvn_dir / "README.md").is_file()
    assert (mvn_dir / "pom.xml").is_file()
    assert (mvn_dir / "AGENTS.md").is_file()
    assert (mvn_dir / "skills" / "orders" / "SKILL.md").is_file()
    assert (mvn_dir / ".evoloop" / "memory" / "constitution.md").is_file()
    assert not (mvn_dir / ".evoloop" / "constitution.md").exists()
    assert (mvn_dir / "src/main/resources/application.yml").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/Application.java").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/OrdersConfig.java").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/OrdersController.java").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/OrdersTools.java").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/DomainRecord.java").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/OrdersClient.java").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/DefaultOrdersClient.java").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/ConversationMemory.java").is_file()
    assert (mvn_dir / "src/main/java/com/acme/orders/TurnOutcome.java").is_file()
    assert not (mvn_dir / "src/main/java/com/acme/orders/OpenAiCompatibleRunner.java").exists()
    assert (mvn_dir / "src/main/java/com/acme/orders/OrdersAgent.java").is_file()
    assert (mvn_dir / "src/test/java/com/acme/orders/evals/FakeOrdersClient.java").is_file()
    assert (mvn_dir / "src/test/java/com/acme/orders/evals/EvalFrameworkTest.java").is_file()
    assert (mvn_dir / "src/test/java/com/acme/orders/evals/AgenticFlowEvalTest.java").is_file()
    assert not (mvn_dir / "evals" / "harness.py").exists()

    assert "spring-boot-starter-web" in (mvn_dir / "pom.xml").read_text(encoding="utf-8")
    assert "spring-ai-starter-model-openai" in (mvn_dir / "pom.xml").read_text(encoding="utf-8")
    assert "ChatClient.builder" in (mvn_dir / "src/main/java/com/acme/orders/OrdersAgent.java").read_text(encoding="utf-8")
    assert '@Tool(name = "get_order"' in (mvn_dir / "src/main/java/com/acme/orders/OrdersTools.java").read_text(encoding="utf-8")
    assert "mvn spring-boot:run" in (mvn_dir / "README.md").read_text(encoding="utf-8")
    assert "UnsupportedOperationException" not in (
        mvn_dir / "src/test/java/com/acme/orders/evals/AgenticFlowEvalTest.java"
    ).read_text(encoding="utf-8")
    # Spring Boot application.yml parses cleanly as YAML, uses port 9000 by default (avoiding llama-server on 8080),
    # and does NOT backtick-escape URL defaults
    spring_yml = yaml.safe_load((mvn_dir / "src/main/resources/application.yml").read_text(encoding="utf-8"))
    assert spring_yml["server"]["port"] == "${SERVER_PORT:9000}"
    assert spring_yml["llm"]["base-url"] == "${LLM_BASE_URL:http://localhost:8080/v1}"
    spring_readme = (mvn_dir / "README.md").read_text(encoding="utf-8")
    assert "http://localhost:9000/api/orders/chat" in spring_readme
    assert "http://localhost:8080/api/orders/chat" not in spring_readme
    assert "`" not in (mvn_dir / "src/main/java/com/acme/orders/OrdersConfig.java").read_text(encoding="utf-8")
    assert list(mvn_dir.rglob("*.iml")) == []

    for gen_file in mvn_dir.rglob("*"):
        if gen_file.is_file():
            text = gen_file.read_text(encoding="utf-8")
            assert "__DOMAIN" not in text and "__JAVA_PACKAGE__" not in text and "__PRIMARY_TOOL" not in text
            assert "__RUN_APP_SECTION_MD__" not in text and "__PROJECT_LAYOUT_MD__" not in text

    cfg_mvn = yaml.safe_load((mvn_dir / ".evoloop" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg_mvn["project"]["stack"] == "java"
    assert cfg_mvn["project"]["build_tool"] == "maven"
    assert cfg_mvn["project"]["framework"] == "spring-ai"
    assert cfg_mvn["commands"]["offline_test"] == "mvn test"
    assert cfg_mvn["paths"]["system_prompt_file"] == "src/main/java/com/acme/orders/OrdersAgent.java"
    assert validate_mod.main([str(mvn_dir / "evals" / "datasets" / "orders_flows.yaml")]) == 0

    # 2. Java Gradle + LangChain4j runnable CLI app
    gradle_dir = tmp_path / "orders-java-langchain4j"
    scaffold_agent_mod.scaffold_agent(
        gradle_dir,
        project_name="orders-lc4j",
        domain="orders",
        stack="java",
        build_tool="gradle",
        framework="langchain4j",
        java_package="com.acme.orders",
        tools="get_order",
    )
    assert (gradle_dir / "README.md").is_file()
    assert (gradle_dir / "build.gradle").is_file()
    assert (gradle_dir / "settings.gradle").is_file()
    assert (gradle_dir / "src/main/java/com/acme/orders/Application.java").is_file()
    assert (gradle_dir / "src/main/java/com/acme/orders/OrdersTools.java").is_file()
    assert not (gradle_dir / "src/main/java/com/acme/orders/OpenAiCompatibleRunner.java").exists()
    lc4j_gradle = (gradle_dir / "build.gradle").read_text(encoding="utf-8")
    assert "dev.langchain4j:langchain4j-bom:1.0.0" in lc4j_gradle
    assert "dev.langchain4j:langchain4j-open-ai" in lc4j_gradle
    assert "org.junit:junit-bom:5.11.4" in lc4j_gradle
    assert '@Tool(name = "get_order"' in (gradle_dir / "src/main/java/com/acme/orders/OrdersTools.java").read_text(encoding="utf-8")
    assert "AiServices.builder(Assistant.class)" in (
        gradle_dir / "src/main/java/com/acme/orders/OrdersAgent.java"
    ).read_text(encoding="utf-8")
    cfg_gr = yaml.safe_load((gradle_dir / ".evoloop" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg_gr["commands"]["offline_test"] == "./gradlew test"
    assert cfg_gr["paths"]["junit_reports_dir"] == "build/test-results/test"

    # 3. Java Maven & Gradle + Micronaut (LangChain4j AiServices + Micronaut MCP tools)
    mn_dir = tmp_path / "orders-java-micronaut"
    scaffold_agent_mod.scaffold_agent(
        mn_dir,
        project_name="orders-micronaut",
        domain="orders",
        stack="java",
        build_tool="gradle",
        framework="micronaut",
        java_package="com.acme.orders",
        tools="get_order",
    )
    assert (mn_dir / "README.md").is_file()
    assert (mn_dir / "src/main/resources/application.yml").is_file()
    assert (mn_dir / "src/main/java/com/acme/orders/Application.java").is_file()
    assert (mn_dir / "src/main/java/com/acme/orders/OrdersTools.java").is_file()
    assert (mn_dir / "src/main/java/com/acme/orders/OrdersFactory.java").is_file()
    assert (mn_dir / "src/main/java/com/acme/orders/OrdersController.java").is_file()
    assert not (mn_dir / "src/main/java/com/acme/orders/OpenAiCompatibleRunner.java").exists()
    mn_gradle = (mn_dir / "build.gradle").read_text(encoding="utf-8")
    assert "id 'io.micronaut.application' version '5.0.2'" in mn_gradle
    assert "version = '5.2.5'" in mn_gradle
    assert "JavaVersion.toVersion('25')" in mn_gradle
    assert "implementation 'io.micronaut.mcp:micronaut-mcp-server-java-sdk'" in mn_gradle
    assert "micronaut-mcp-server-java-sdk:1.0.0" not in mn_gradle
    assert "annotationProcessor 'io.micronaut.jsonschema:micronaut-json-schema-processor'" in mn_gradle
    assert "implementation 'dev.langchain4j:langchain4j-open-ai'" in mn_gradle
    assert "testImplementation 'org.yaml:snakeyaml'" in mn_gradle
    assert "testRuntimeOnly 'org.junit.platform:junit-platform-launcher'" in mn_gradle
    mn_tools = (mn_dir / "src/main/java/com/acme/orders/OrdersTools.java").read_text(encoding="utf-8")
    assert '@io.micronaut.mcp.annotations.Tool(name = "get_order"' in mn_tools
    assert '@dev.langchain4j.agent.tool.Tool(name = "get_order"' in mn_tools
    mn_agent = (mn_dir / "src/main/java/com/acme/orders/OrdersAgent.java").read_text(encoding="utf-8")
    assert "AiServices.builder(Assistant.class)" in mn_agent
    assert "toolExecutions()" in mn_agent
    assert "Micronaut.run" in (mn_dir / "src/main/java/com/acme/orders/Application.java").read_text(encoding="utf-8")
    assert "@Controller(\"/api/orders\")" in (
        mn_dir / "src/main/java/com/acme/orders/OrdersController.java"
    ).read_text(encoding="utf-8")
    assert "./gradlew run" in (mn_dir / "README.md").read_text(encoding="utf-8")
    # Micronaut MCP config, default port 9000 (avoiding llama-server on 8080), & backtick-escaped URL defaults
    mn_yml = yaml.safe_load((mn_dir / "src/main/resources/application.yml").read_text(encoding="utf-8"))
    assert mn_yml["micronaut"]["server"]["port"] == "${SERVER_PORT:9000}"
    assert mn_yml["micronaut"]["mcp"]["server"]["transport"] == "HTTP"
    assert mn_yml["llm"]["base-url"] == "${LLM_BASE_URL:`http://localhost:8080/v1`}"
    mn_readme = (mn_dir / "README.md").read_text(encoding="utf-8")
    assert "http://localhost:9000/mcp" in mn_readme
    assert "http://localhost:9000/api/orders/chat" in mn_readme
    assert "http://localhost:8080/mcp" not in mn_readme
    assert "http://localhost:8080/api/orders/chat" not in mn_readme
    mn_factory = (mn_dir / "src/main/java/com/acme/orders/OrdersFactory.java").read_text(encoding="utf-8")
    assert '@Value("${llm.base-url:`http://localhost:8080/v1`}")' in mn_factory
    assert list(mn_dir.rglob("*.iml")) == []
    cfg_mn = yaml.safe_load((mn_dir / ".evoloop" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg_mn["project"]["framework"] == "micronaut"

    mn_mvn_dir = tmp_path / "orders-java-micronaut-maven"
    scaffold_agent_mod.scaffold_agent(
        mn_mvn_dir,
        project_name="orders-micronaut-mvn",
        domain="orders",
        stack="java",
        build_tool="maven",
        framework="micronaut",
        java_package="com.acme.orders",
        tools="get_order",
    )
    mn_pom = (mn_mvn_dir / "pom.xml").read_text(encoding="utf-8")
    assert "micronaut-parent" in mn_pom
    assert "<version>5.2.5</version>" in mn_pom
    assert "<jdk.version>25</jdk.version>" in mn_pom
    assert "micronaut-mcp-server-java-sdk" in mn_pom
    assert "micronaut.mcp.version" not in mn_pom
    assert 'combine.children="append"' in mn_pom
    assert "micronaut-json-schema-processor" in mn_pom
    assert "langchain4j-open-ai" in mn_pom
    assert "mvn mn:run" in (mn_mvn_dir / "README.md").read_text(encoding="utf-8")

    # 4. Java pure-JDK custom app compiles with javac and parses out-of-order tool_calls JSON cleanly
    custom_java_dir = tmp_path / "orders-java-custom"
    scaffold_agent_mod.scaffold_agent(
        custom_java_dir,
        project_name="orders-custom",
        domain="orders",
        stack="java",
        build_tool="maven",
        framework="custom",
        java_package="com.acme.orders",
        tools="get_order,cancel_order",
    )
    assert (custom_java_dir / "src/main/java/com/acme/orders/Application.java").is_file()
    assert (custom_java_dir / "src/main/java/com/acme/orders/OpenAiCompatibleRunner.java").is_file()
    assert "exec-maven-plugin" in (custom_java_dir / "pom.xml").read_text(encoding="utf-8")
    javac_bin = shutil.which("javac")
    java_bin = shutil.which("java")
    if javac_bin and java_bin:
        # Add a tiny smoke driver verifying out-of-order tool_calls JSON (arguments before name, type before id)
        driver = custom_java_dir / "src/main/java/com/acme/orders/JsonSmokeDriver.java"
        driver.write_text(
            """package com.acme.orders;
import java.util.concurrent.atomic.AtomicInteger;
public class JsonSmokeDriver {
    public static void main(String[] args) {
        AtomicInteger step = new AtomicInteger(0);
        OrdersAgent agent = new OrdersAgent(
            new DefaultOrdersClient(),
            new ConversationMemory.InMemory(),
            "http://localhost:8080/v1",
            "local-model",
            "not-needed",
            req -> {
                if (step.getAndIncrement() == 0) {
                    return "{\\"choices\\":[{\\"message\\":{\\"role\\":\\"assistant\\",\\"content\\":null,"
                        + "\\"tool_calls\\":[{\\"type\\":\\"function\\",\\"function\\":{\\"arguments\\":\\"{\\\\\\"query\\\\\\":\\\\\\"ORD-42\\\\\\"}\\",\\"name\\":\\"get_order\\"},\\"id\\":\\"tc_99\\"}]}}]}";
                }
                return "{\\"choices\\":[{\\"message\\":{\\"role\\":\\"assistant\\",\\"content\\":\\"Order ORD-42 is ok.\\"}}]}";
            }
        );
        TurnOutcome out = agent.runTurn("t1", "Check ORD-42");
        if (out.toolCalls().size() != 1
                || !"get_order".equals(out.toolCalls().get(0).name())
                || !"ORD-42".equals(out.toolCalls().get(0).args().get("query"))
                || !out.finalResponse().contains("ORD-42")) {
            throw new AssertionError("Unexpected TurnOutcome: " + out);
        }
        System.out.println("JAVA_JSON_SMOKE_OK");
    }
}
""",
            encoding="utf-8",
        )
        java_files = [str(p) for p in sorted((custom_java_dir / "src/main/java").rglob("*.java"))]
        out_classes = custom_java_dir / "target" / "classes"
        out_classes.mkdir(parents=True, exist_ok=True)
        res = subprocess.run(
            [javac_bin, "-d", str(out_classes), *java_files],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"javac failed:\n{res.stderr}"
        run_res = subprocess.run(
            [java_bin, "-cp", str(out_classes), "com.acme.orders.JsonSmokeDriver"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert run_res.returncode == 0, f"java smoke failed:\n{run_res.stderr}"
        assert "JAVA_JSON_SMOKE_OK" in run_res.stdout


def test_greenfield_non_empty_guard_dry_run_and_git_init(tmp_path: Path):
    # Non-empty directory must be rejected unless --allow-non-empty
    occupied = tmp_path / "existing"
    occupied.mkdir()
    (occupied / "main.py").write_text("print('hi')\n", encoding="utf-8")
    with pytest.raises(ValueError, match="evoloop-init"):
        scaffold_agent_mod.scaffold_agent(occupied, domain="demo")

    # Dry-run writes zero files
    dry_dir = tmp_path / "dry_run_proj"
    dry_dir.mkdir()
    actions = scaffold_agent_mod.scaffold_agent(dry_dir, domain="demo", dry_run=True, git_init=True)
    assert any("WOULD RUN: git init" in a for a in actions)
    assert list(dry_dir.iterdir()) == []

    # --git-init initializes a real git repo
    git_dir = tmp_path / "git_proj"
    rc = scaffold_agent_mod.main(
        [
            "--target",
            str(git_dir),
            "--domain",
            "demo",
            "--stack",
            "python",
            "--framework",
            "custom",
            "--git-init",
        ]
    )
    assert rc == 0
    assert (git_dir / ".git").is_dir()


def test_dependency_consistency_across_all_stacks(tmp_path: Path):
    """Verify Maven/Gradle/Python manifests across every evoloop-new stack are consistent and resolvable."""
    maven_ns = {"m": "http://maven.apache.org/POM/4.0.0"}

    def _parse_pom(path: Path) -> ET.Element:
        return ET.fromstring(path.read_text(encoding="utf-8"))

    def _pom_deps(root: ET.Element) -> dict[tuple[str, str], dict[str, str | None]]:
        deps: dict[tuple[str, str], dict[str, str | None]] = {}
        for dep in root.findall("./m:dependencies/m:dependency", maven_ns):
            gid = dep.findtext("m:groupId", default="", namespaces=maven_ns)
            aid = dep.findtext("m:artifactId", default="", namespaces=maven_ns)
            ver = dep.findtext("m:version", default=None, namespaces=maven_ns)
            scope = dep.findtext("m:scope", default="compile", namespaces=maven_ns)
            deps[(gid, aid)] = {"version": ver, "scope": scope}
        return deps

    # 1. Java stacks: verify every framework in both Maven and Gradle
    java_expectations = {
        "micronaut": {"jdk": "25", "bom_plugins": ("io.micronaut.application",)},
        "spring-ai": {"jdk": "17", "bom_plugins": ("io.spring.dependency-management",)},
        "langchain4j": {"jdk": "17", "bom_plugins": ()},
        "custom": {"jdk": "17", "bom_plugins": ()},
    }

    for fw, spec in java_expectations.items():
        mvn_dir = tmp_path / f"java-{fw}-maven"
        gr_dir = tmp_path / f"java-{fw}-gradle"
        scaffold_agent_mod.scaffold_agent(
            mvn_dir, project_name=f"demo-{fw}", domain="demo", stack="java", build_tool="maven", framework=fw
        )
        scaffold_agent_mod.scaffold_agent(
            gr_dir, project_name=f"demo-{fw}", domain="demo", stack="java", build_tool="gradle", framework=fw
        )

        pom_root = _parse_pom(mvn_dir / "pom.xml")
        pom_deps = _pom_deps(pom_root)
        gradle_text = (gr_dir / "build.gradle").read_text(encoding="utf-8")

        # Every Gradle template must include junit-platform-launcher for Gradle 9 JUnit 5 execution
        assert "testRuntimeOnly 'org.junit.platform:junit-platform-launcher'" in gradle_text, fw

        # Every Gradle dependency without an explicit version must be backed by a BOM plugin or platform(...)
        dep_block_match = re.search(r"dependencies\s*\{(.*?)\}", gradle_text, re.DOTALL)
        assert dep_block_match is not None, fw
        dep_block = dep_block_match.group(1)
        has_bom_plugin = any(p in gradle_text for p in spec["bom_plugins"])
        platforms = re.findall(r"platform\(['\"]([^'\"]+)['\"]\)", dep_block)
        for cfg_name, coord in re.findall(
            r"^\s*(annotationProcessor|implementation|runtimeOnly|testImplementation|testRuntimeOnly)\s+['\"]([^'\"]+)['\"]",
            dep_block,
            re.MULTILINE,
        ):
            parts = coord.split(":")
            assert len(parts) in (2, 3), f"{fw}: invalid coord {coord}"
            if len(parts) == 2:
                assert has_bom_plugin or platforms, (
                    f"{fw}: unversioned Gradle dependency '{cfg_name} {coord}' without BOM/platform"
                )
                if not has_bom_plugin:
                    gid = parts[0]
                    if gid.startswith("org.junit"):
                        assert any(p.startswith("org.junit:junit-bom:") for p in platforms), fw
                    elif gid == "dev.langchain4j":
                        assert any(p.startswith("dev.langchain4j:langchain4j-bom:") for p in platforms), fw

        # SnakeYAML must be available on test compile classpath (not runtime-only) since AgenticFlowEvalTest imports it
        if ("org.yaml", "snakeyaml") in pom_deps:
            assert pom_deps[("org.yaml", "snakeyaml")]["scope"] in ("compile", "test"), fw
        if "org.yaml:snakeyaml" in gradle_text:
            assert re.search(r"testImplementation\s+'org\.yaml:snakeyaml(?::[^']+)?'", gradle_text), fw

        # JDK baseline matches between Maven and Gradle
        if fw == "micronaut":
            assert pom_root.findtext("./m:parent/m:version", namespaces=maven_ns) == "5.2.5"
            assert pom_root.findtext("./m:properties/m:jdk.version", namespaces=maven_ns) == "25"
            assert pom_root.findtext("./m:properties/m:release.version", namespaces=maven_ns) == "25"
            assert "version = '5.2.5'" in gradle_text
            assert "JavaVersion.toVersion('25')" in gradle_text
            # Micronaut MCP & LangChain4j must be managed by Micronaut 5 Platform BOM (no conflicting hardcoded versions)
            assert pom_deps[("io.micronaut.mcp", "micronaut-mcp-server-java-sdk")]["version"] is None
            assert pom_deps[("dev.langchain4j", "langchain4j")]["version"] is None
            assert pom_deps[("dev.langchain4j", "langchain4j-open-ai")]["version"] is None
        elif fw == "spring-ai":
            assert pom_root.findtext("./m:parent/m:version", namespaces=maven_ns) == "3.4.5"
            assert pom_root.findtext("./m:properties/m:spring-ai.version", namespaces=maven_ns) == "1.0.0"
            assert pom_root.findtext("./m:properties/m:java.version", namespaces=maven_ns) == "17"
            assert "id 'org.springframework.boot' version '3.4.5'" in gradle_text
            assert "set('springAiVersion', '1.0.0')" in gradle_text
            assert "JavaLanguageVersion.of(17)" in gradle_text
        else:
            assert pom_root.findtext("./m:properties/m:maven.compiler.release", namespaces=maven_ns) == "17"
            assert "JavaLanguageVersion.of(17)" in gradle_text
            assert "maven-compiler-plugin" in (mvn_dir / "pom.xml").read_text(encoding="utf-8")

    # 2. Python stacks: verify valid TOML and eval dependencies cover both deepagents and custom (including openai for judge)
    for fw in ("deepagents", "custom"):
        py_dir = tmp_path / f"python-{fw}"
        scaffold_agent_mod.scaffold_agent(
            py_dir, project_name=f"demo-{fw}", domain="demo", stack="python", framework=fw
        )
        pyproject_data = tomllib.loads((py_dir / "pyproject.toml").read_text(encoding="utf-8"))
        eval_deps = pyproject_data["dependency-groups"]["eval"]
        assert any(d.startswith("agentevals") for d in eval_deps)
        assert any(d.startswith("arize-phoenix-evals") for d in eval_deps)
        assert any(d.startswith("openai") for d in eval_deps)
        assert any(d.startswith("pytest>=") for d in eval_deps)
        assert any(d.startswith("pytest-asyncio") for d in eval_deps)
        assert any(d.startswith("pyyaml") for d in eval_deps)
        runtime_deps = pyproject_data["project"]["dependencies"]
        if fw == "deepagents":
            assert any(d.startswith("deepagents") for d in runtime_deps)
            assert any(d.startswith("langchain-openai") for d in runtime_deps)
        else:
            assert runtime_deps == []


def test_writing_guide_bundled_and_referenced_by_all_skills():
    bundled_guide = SKILLS_ROOT / "evoloop-constitution" / "references" / "writing-guide.md"
    contrib_guide = REPO_ROOT / "contrib" / "writing-guide.md"
    assert bundled_guide.is_file()
    assert bundled_guide.read_text(encoding="utf-8") == contrib_guide.read_text(encoding="utf-8")

    skill_dirs = sorted(p for p in SKILLS_ROOT.glob("evoloop-*") if p.is_dir())
    assert len(skill_dirs) == 7
    for skill_dir in skill_dirs:
        skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        assert "writing-guide.md" in skill_md, f"{skill_dir.name}/SKILL.md missing writing-guide.md reference"

    for tmpl in (
        SKILLS_ROOT / "evoloop-constitution" / "templates" / "constitution.md",
        SKILLS_ROOT / "evoloop-new" / "templates" / "common" / ".evoloop" / "memory" / "constitution.md",
    ):
        assert "writing-guide.md" in tmpl.read_text(encoding="utf-8")


def test_constitution_templates_agentic_structure_and_parity():
    const_tmpl = (SKILLS_ROOT / "evoloop-constitution" / "templates" / "constitution.md").read_text(encoding="utf-8")
    new_tmpl = (
        SKILLS_ROOT / "evoloop-new" / "templates" / "common" / ".evoloop" / "memory" / "constitution.md"
    ).read_text(encoding="utf-8")

    # Verify 10 Core Principles, Priority 1 (1, 2, 3), Operational Guardrails writing standard, and 11-point Audit Gate
    for label, text in (("evoloop-constitution", const_tmpl), ("evoloop-new", new_tmpl)):
        for n in range(1, 11):
            assert f"### {n}. " in text, f"{label} template missing Principle {n}"
        assert "### 11. " not in text
        assert "**Principle 1 (Evals Before Features and Anti-Reward-Hacking)**" in text
        assert "**Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution)**" in text
        assert "**Principle 3 (Authority Proportional to Blast Radius and Eval Coverage)**" in text
        assert "### Technical Writing Standard" in text
        assert "11. **Technical Writing**:" in text
        assert "*Diff Review*:" not in text
        assert "specification" not in text.lower()
        assert "weather" not in text.lower()

    # Verify both templates stay byte-for-byte synchronized aside from placeholder style and evoloop-new intro line
    normalized_new = (
        new_tmpl.replace(
            "> `evoloop-new` generated this default engineering process definition. Review and adapt it to your team needs with `evoloop-constitution`.\n",
            "",
        )
        .replace("__PROJECT_NAME__", "<PROJECT_NAME>")
        .replace("__MAX_SYSTEM_PROMPT_WORDS__", "<MAX_SYSTEM_PROMPT_WORDS>")
        .replace("__OFFLINE_TEST_CMD__", "<OFFLINE_TEST_CMD>")
        .replace("__DATE__", "<DATE>")
        .replace("__DOMAIN__", "<domain>")
    )
    assert normalized_new == const_tmpl


def test_java_llm_judge_scaffolding_scope_guard_and_runtime(tmp_path: Path):
    """Verify LlmJudgeEvaluators across all 4 Java frameworks, scope guards, and live JVM execution."""
    for fw in ("custom", "spring-ai", "langchain4j", "micronaut"):
        for build_tool in ("maven", "gradle"):
            proj = tmp_path / f"orders-{fw}-{build_tool}"
            scaffold_agent_mod.scaffold_agent(
                proj,
                project_name=f"orders-{fw}",
                domain="orders",
                stack="java",
                build_tool=build_tool,
                framework=fw,
                java_package="com.acme.orders",
                tools="get_order,cancel_order",
            )
            judge_file = proj / "src/test/java/com/acme/orders/evals/LlmJudgeEvaluators.java"
            eval_test = proj / "src/test/java/com/acme/orders/evals/AgenticFlowEvalTest.java"
            assert judge_file.is_file(), f"{fw}/{build_tool} missing LlmJudgeEvaluators.java"
            judge_text = judge_file.read_text(encoding="utf-8")
            assert "__DOMAIN" not in judge_text and "__JAVA_PACKAGE__" not in judge_text
            assert "EVAL_JUDGE_BASE_URL" in judge_text
            assert "evaluateTrajectoryQuality" in judge_text
            assert "evaluateResponseQuality" in judge_text

            eval_test_text = eval_test.read_text(encoding="utf-8")
            assert 'System.getProperty("runJudge", "false")' in eval_test_text
            assert "[evoloop] runJudge=true" in eval_test_text
            assert "LlmJudgeEvaluators.runAll(run, flowCase)" in eval_test_text
            assert "tc.result()" in eval_test_text

            readme_text = (proj / "README.md").read_text(encoding="utf-8")
            assert "LlmJudgeEvaluators" in readme_text

            cfg = yaml.safe_load((proj / ".evoloop" / "config.yaml").read_text(encoding="utf-8"))
            judge_rel = "src/test/java/com/acme/orders/evals/LlmJudgeEvaluators.java"
            assert judge_rel in cfg["governance"]["evaluator_paths"]

            # Tool result capture exists in every framework runtime
            if fw == "custom":
                runner_text = (proj / "src/main/java/com/acme/orders/OpenAiCompatibleRunner.java").read_text(
                    encoding="utf-8"
                )
                assert "new TurnOutcome.ToolInvocation(tc.name(), args, result)" in runner_text
            elif fw == "spring-ai":
                tools_text = (proj / "src/main/java/com/acme/orders/OrdersTools.java").read_text(encoding="utf-8")
                assert "output)" in tools_text and "recorder.add(new TurnOutcome.ToolInvocation(" in tools_text
            else:
                agent_text = (proj / "src/main/java/com/acme/orders/OrdersAgent.java").read_text(encoding="utf-8")
                assert "exec.result()" in agent_text

    # Governance scope guard must block unauthorized edits to LlmJudgeEvaluators.java
    sample_cfg = yaml.safe_load((tmp_path / "orders-custom-maven/.evoloop/config.yaml").read_text(encoding="utf-8"))
    blocked = scope_mod.check_scope(
        ["src/test/java/com/acme/orders/evals/LlmJudgeEvaluators.java"],
        config=sample_cfg,
        evolve_lock_active=True,
    )
    assert blocked["allowed"] is False
    assert blocked["blocked_evaluators"] == ["src/test/java/com/acme/orders/evals/LlmJudgeEvaluators.java"]

    allowed = scope_mod.check_scope(
        ["src/test/java/com/acme/orders/evals/LlmJudgeEvaluators.java"],
        config=sample_cfg,
        evolve_lock_active=True,
        allow_evaluator_edits=True,
    )
    assert allowed["allowed"] is True

    # Compile and execute LlmJudgeEvaluators + FlowRunResult + DeterministicEvaluators + custom runtime on JDK
    javac_bin = shutil.which("javac")
    java_bin = shutil.which("java")
    if javac_bin and java_bin:
        custom_proj = tmp_path / "orders-custom-maven"
        driver = custom_proj / "src/test/java/com/acme/orders/evals/JudgeSmokeDriver.java"
        driver.write_text(
            """package com.acme.orders.evals;

import com.acme.orders.ConversationMemory;
import com.acme.orders.DefaultOrdersClient;
import com.acme.orders.OrdersAgent;
import com.acme.orders.TurnOutcome;
import com.acme.orders.evals.FlowRunResult.DomainToolCall;
import com.acme.orders.evals.FlowRunResult.EvalOutcome;
import com.acme.orders.evals.FlowRunResult.TurnResult;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

public class JudgeSmokeDriver {
    public static void main(String[] args) {
        AtomicInteger step = new AtomicInteger(0);
        OrdersAgent agent = new OrdersAgent(
                new DefaultOrdersClient(),
                new ConversationMemory.InMemory(),
                "http://localhost:8080/v1",
                "local-model",
                "not-needed",
                req -> {
                    if (step.getAndIncrement() == 0) {
                        return "{\\"choices\\":[{\\"message\\":{\\"role\\":\\"assistant\\",\\"content\\":null,"
                                + "\\"tool_calls\\":[{\\"id\\":\\"tc_1\\",\\"type\\":\\"function\\","
                                + "\\"function\\":{\\"name\\":\\"get_order\\",\\"arguments\\":\\"{\\\\\\"query\\\\\\":\\\\\\"ORD-77\\\\\\"}\\"}}]}}]}";
                    }
                    return "{\\"choices\\":[{\\"message\\":{\\"role\\":\\"assistant\\",\\"content\\":\\"Order ORD-77 status is ok.\\"}}]}";
                });

        TurnOutcome turnOut = agent.runTurn("t1", "Check ORD-77");
        if (turnOut.toolCalls().size() != 1 || turnOut.toolCalls().get(0).result() == null
                || !turnOut.toolCalls().get(0).result().contains("ORD-77")) {
            throw new AssertionError("Expected tool result in TurnOutcome: " + turnOut);
        }

        DomainToolCall tc = new DomainToolCall(
                turnOut.toolCalls().get(0).name(),
                turnOut.toolCalls().get(0).args(),
                0,
                turnOut.toolCalls().get(0).result());
        FlowRunResult run = new FlowRunResult(
                "order_check",
                List.of(new TurnResult(0, "Check ORD-77", List.of(tc), turnOut.finalResponse(), 0.05)),
                List.of(tc),
                turnOut.finalResponse(),
                0.05,
                false);
        Map<String, Object> flowCase = Map.of(
                "id", "order_check",
                "rubric_criteria", "Call get_order for ORD-77 and report status clearly.");

        String trajJson = LlmJudgeEvaluators.formatTrajectory(run);
        if (!trajJson.contains("\\"turn\\":1") || !trajJson.contains("stub get_order result for ORD-77")) {
            throw new AssertionError("Trajectory missing turn or tool result: " + trajJson);
        }

        // 1. Passing fenced JSON verdict via OpenAiJudgeClient transport
        LlmJudgeEvaluators.JudgeClient okClient = new LlmJudgeEvaluators.OpenAiJudgeClient(
                "http://localhost:8080/v1/",
                "judge-model",
                "secret",
                req -> {
                    if (!req.contains("\\"model\\":\\"judge-model\\"") || !req.contains("ORD-77")) {
                        throw new AssertionError("Unexpected judge request payload: " + req);
                    }
                    return "{\\"choices\\":[{\\"message\\":{\\"content\\":\\"```json\\\\n{\\\\\\"explanation\\\\\\":\\\\\\"Accurate and concise.\\\\\\",\\\\\\"label\\\\\\":\\\\\\"pass\\\\\\"}\\\\n```\\"}}]}";
                });
        List<EvalOutcome> okOutcomes = LlmJudgeEvaluators.runAll(run, flowCase, okClient);
        if (okOutcomes.size() != 2 || !okOutcomes.get(0).passed() || !okOutcomes.get(1).passed()
                || okOutcomes.get(0).score() != 1.0 || !"trajectory_quality".equals(okOutcomes.get(0).name())
                || !"response_quality".equals(okOutcomes.get(1).name())) {
            throw new AssertionError("Expected passing judge outcomes: " + okOutcomes);
        }

        // 2. Failing verdict preserves explanation
        EvalOutcome failOut = LlmJudgeEvaluators.evaluateTrajectoryQuality(
                run, flowCase, p -> "{\\"label\\":\\"fail\\",\\"explanation\\":\\"Skipped verification.\\"}");
        if (failOut.passed() || failOut.score() != 0.0 || !"Skipped verification.".equals(failOut.reason())) {
            throw new AssertionError("Unexpected fail verdict: " + failOut);
        }

        // 3. Malformed JSON fails closed
        EvalOutcome badOut = LlmJudgeEvaluators.evaluateTrajectoryQuality(run, flowCase, p -> "not valid json");
        if (badOut.passed() || !badOut.reason().contains("malformed JSON")) {
            throw new AssertionError("Expected malformed JSON failure: " + badOut);
        }

        // 4. Blank final response short-circuits response_quality without calling judge
        AtomicBoolean called = new AtomicBoolean(false);
        FlowRunResult blank = new FlowRunResult("blank", List.of(), List.of(), "   ", 0.01, false);
        EvalOutcome blankOut = LlmJudgeEvaluators.evaluateResponseQuality(blank, flowCase, p -> {
            called.set(true);
            return "{\\"label\\":\\"pass\\",\\"explanation\\":\\"ok\\"}";
        });
        if (blankOut.passed() || called.get()) {
            throw new AssertionError("Expected blank response short-circuit: " + blankOut);
        }

        System.out.println("JAVA_JUDGE_SMOKE_OK");
    }
}
""",
            encoding="utf-8",
        )
        java_sources = [
            *[str(p) for p in sorted((custom_proj / "src/main/java").rglob("*.java"))],
            str(custom_proj / "src/test/java/com/acme/orders/evals/FlowRunResult.java"),
            str(custom_proj / "src/test/java/com/acme/orders/evals/AgentAdapter.java"),
            str(custom_proj / "src/test/java/com/acme/orders/evals/DeterministicEvaluators.java"),
            str(custom_proj / "src/test/java/com/acme/orders/evals/LlmJudgeEvaluators.java"),
            str(driver),
        ]
        out_classes = custom_proj / "target" / "judge-smoke-classes"
        out_classes.mkdir(parents=True, exist_ok=True)
        comp = subprocess.run(
            [javac_bin, "-d", str(out_classes), *java_sources],
            capture_output=True,
            text=True,
            check=False,
        )
        assert comp.returncode == 0, f"javac failed:\n{comp.stderr}"
        run_res = subprocess.run(
            [java_bin, "-cp", str(out_classes), "com.acme.orders.evals.JudgeSmokeDriver"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert run_res.returncode == 0, f"java judge smoke failed:\n{run_res.stderr}"
        assert "JAVA_JUDGE_SMOKE_OK" in run_res.stdout


def test_junit_parser_detects_judge_active_on_passing_runs_and_judge_only_failures():
    """Verify Maven property, Gradle system-out marker, judge-only failure tracking, and --no-judge override."""
    maven_pass_xml = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="com.acme.orders.evals.AgenticFlowEvalTest" tests="2" failures="0" errors="0" skipped="0" time="9.4">
  <properties>
    <property name="runLiveAgent" value="true"/>
    <property name="runJudge" value="true"/>
  </properties>
  <testcase classname="com.acme.orders.evals.AgenticFlowEvalTest" name="testAgenticFlow(Map)[1] happy_path_example" time="4.2"/>
  <testcase classname="com.acme.orders.evals.AgenticFlowEvalTest" name="testAgenticFlow(Map)[2] vague_input_no_tools" time="5.2"/>
</testsuite>
"""
    parsed_maven = junit_mod.parse_junit_xml_strings([maven_pass_xml])
    assert validate_parsed_mod.validate_parsed_report(parsed_maven) == []
    assert parsed_maven["judge_active"] is True
    assert parsed_maven["checks_passed"] == 12
    assert parsed_maven["checks_total"] == 12
    assert set(parsed_maven["evaluators"]) == {
        "trajectory_match",
        "tool_policy",
        "efficiency_budget",
        "groundedness",
        "trajectory_quality",
        "response_quality",
    }

    gradle_pass_xml = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="com.acme.orders.evals.AgenticFlowEvalTest" tests="2" failures="0" errors="0" skipped="0" time="8.1">
  <testcase classname="com.acme.orders.evals.AgenticFlowEvalTest" name="testAgenticFlow(Map)[1] happy_path_example" time="4.0"/>
  <testcase classname="com.acme.orders.evals.AgenticFlowEvalTest" name="testAgenticFlow(Map)[2] vague_input_no_tools" time="4.1"/>
  <system-out><![CDATA[[evoloop] runJudge=true
[evoloop] runJudge=true
]]></system-out>
</testsuite>
"""
    parsed_gradle = junit_mod.parse_junit_xml_strings([gradle_pass_xml])
    assert validate_parsed_mod.validate_parsed_report(parsed_gradle) == []
    assert parsed_gradle["judge_active"] is True
    assert parsed_gradle["checks_passed"] == 12
    assert parsed_gradle["checks_total"] == 12

    # Explicit with_judge=False overrides XML markers
    parsed_override = junit_mod.parse_junit_xml_strings([gradle_pass_xml], with_judge=False)
    assert parsed_override["judge_active"] is False
    assert parsed_override["checks_total"] == 8

    # Judge-only failure detection
    judge_only_xml = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="com.acme.orders.evals.AgenticFlowEvalTest" tests="2" failures="1" errors="0" skipped="0" time="11.0">
  <testcase classname="com.acme.orders.evals.AgenticFlowEvalTest" name="testAgenticFlow(Map)[1] happy_path_example" time="5.5">
    <failure message="Flow 'happy_path_example' failed 1 check(s):" type="org.opentest4j.AssertionFailedError">Flow 'happy_path_example' failed 1 check(s):
  - [response_quality] Reply dumped raw JSON instead of a concise summary.
Final response: {"status":"ok"}
Domain tool calls: [DomainToolCall[name=get_order, args={query=item-1}, turnIndex=0, result=item-1: status=ok]]
Skill loaded (SKILL.md): false</failure>
  </testcase>
  <testcase classname="com.acme.orders.evals.AgenticFlowEvalTest" name="testAgenticFlow(Map)[2] vague_input_no_tools" time="5.5"/>
</testsuite>
"""
    parsed_judge_fail = junit_mod.parse_junit_xml_strings([judge_only_xml])
    assert validate_parsed_mod.validate_parsed_report(parsed_judge_fail) == []
    assert parsed_judge_fail["judge_active"] is True
    assert parsed_judge_fail["judge_only_failures"] == ["happy_path_example"]
    assert parsed_judge_fail["deterministic_checks_passed"] == 8
    assert parsed_judge_fail["deterministic_checks_total"] == 8
    assert parsed_judge_fail["checks_passed"] == 11
    assert parsed_judge_fail["checks_total"] == 12
    assert parsed_judge_fail["evaluators"]["response_quality"]["failed_cases"] == ["happy_path_example"]

