#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Scaffold the evoloop evaluation framework for a selected stack (python | java) and persist stack config."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

EVAL_DEPS = [
    "agentevals>=0.0.9",
    "arize-phoenix-evals>=3.10.0",
    "pytest>=9.2.0",
    "pytest-asyncio>=1.5.0",
    "pyyaml>=6.0.3",
]

STACK_DEFAULTS: dict[str, dict[str, Any]] = {
    "python": {
        "build_tool": "uv",
        "framework": "deepagents",
        "report_format": "pytest",
        "paths": {
            "harness": "evals/harness.py",
            "fakes": "evals/fakes.py",
            "offline_tests": "tests/test_eval_framework.py",
            "live_tests": "tests/test_agentic_flows.py",
        },
        "commands": {
            "offline_test": "uv run pytest",
            "live_eval": "uv run pytest tests/test_agentic_flows.py --run-live-agent",
            "live_eval_with_judge": "uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge",
        },
        "governance": {
            "mutable_paths": [
                "src/**",
                "skills/**",
                "AGENTS.md",
                "evals/harness.py",
                "evals/fakes.py",
                "tests/test_eval_framework.py",
            ],
            "protected_paths": [
                "evals/datasets/**",
                "tests/test_agentic_flows.py",
            ],
            "evaluator_paths": [
                "evals/evaluators/**",
            ],
        },
    },
    "java": {
        "build_tool": "maven",
        "framework": "custom",
        "report_format": "junit-xml",
        "paths": {
            "harness": "src/test/java/__PACKAGE_PATH__/evals/AgentAdapter.java",
            "offline_tests": "src/test/java/__PACKAGE_PATH__/evals/EvalFrameworkTest.java",
            "live_tests": "src/test/java/__PACKAGE_PATH__/evals/AgenticFlowEvalTest.java",
            "junit_reports_dir": "target/surefire-reports",
        },
        "commands": {
            "offline_test": "mvn test",
            "live_eval": "mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true",
            "live_eval_with_judge": "mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true",
        },
        "governance": {
            "mutable_paths": [
                "src/main/**",
                "skills/**",
                "AGENTS.md",
                "src/test/java/__PACKAGE_PATH__/evals/EvalFrameworkTest.java",
            ],
            "protected_paths": [
                "evals/datasets/**",
                "src/test/java/__PACKAGE_PATH__/evals/AgenticFlowEvalTest.java",
            ],
            "evaluator_paths": [
                "src/test/java/__PACKAGE_PATH__/evals/DeterministicEvaluators.java",
            ],
        },
    },
}


def _render_content(
    text: str,
    *,
    domain: str,
    framework: str,
    java_package: str,
) -> str:
    pkg_path = java_package.replace(".", "/")
    return (
        text.replace("__DOMAIN__", domain)
        .replace("__DOMAIN_TITLE__", domain.replace("_", " ").title())
        .replace("__FRAMEWORK__", framework)
        .replace("__JAVA_PACKAGE__", java_package)
        .replace("__PACKAGE_PATH__", pkg_path)
    )


def _update_pyproject(pyproject_path: Path, *, dry_run: bool) -> list[str]:
    actions: list[str] = []
    if not pyproject_path.is_file():
        actions.append(f"SKIP: {pyproject_path} not found (create with `uv init` first).")
        return actions

    content = pyproject_path.read_text(encoding="utf-8")
    updated = content

    if "[dependency-groups]" not in updated:
        dep_lines = "\n".join(f'    "{dep}",' for dep in EVAL_DEPS)
        updated = updated.rstrip() + f"\n\n[dependency-groups]\neval = [\n{dep_lines}\n]\n"
        actions.append("UPDATE: Added [dependency-groups].eval to pyproject.toml")
    elif "eval =" not in updated:
        dep_lines = "\n".join(f'    "{dep}",' for dep in EVAL_DEPS)
        updated = updated.replace(
            "[dependency-groups]",
            f"[dependency-groups]\neval = [\n{dep_lines}\n]",
            1,
        )
        actions.append("UPDATE: Added eval group under [dependency-groups] in pyproject.toml")

    if "[tool.pytest.ini_options]" not in updated:
        updated = (
            updated.rstrip()
            + '\n\n[tool.pytest.ini_options]\npythonpath = ["."]\ntestpaths = ["tests"]\n'
            + 'asyncio_default_fixture_loop_scope = "function"\n'
        )
        actions.append("UPDATE: Added [tool.pytest.ini_options] to pyproject.toml")

    if updated != content and not dry_run:
        pyproject_path.write_text(updated, encoding="utf-8")

    return actions


def _persist_stack_config(
    target: Path,
    *,
    stack: str,
    domain: str,
    framework: str,
    build_tool: str,
    java_package: str,
    dry_run: bool,
) -> list[str]:
    """Create or update .evoloop/config.yaml with the selected stack, commands, and paths."""
    config_path = target / ".evoloop" / "config.yaml"
    defaults = STACK_DEFAULTS[stack]
    pkg_path = java_package.replace(".", "/")

    def _sub(v: str) -> str:
        return v.replace("__PACKAGE_PATH__", pkg_path).replace("__DOMAIN__", domain)

    if config_path.is_file():
        cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    else:
        cfg = {
            "version": 1,
            "budgets": {"max_system_prompt_words": 120, "default_max_tool_calls": 4},
            "heal": {
                "execution_mode": "subagent",
                "max_iterations": 4,
                "run_judge": True,
                "require_approval_for_scenarios": True,
                "require_approval_for_evaluators": True,
                "stop_on_unrecovered_regression": True,
                "max_file_edits_same_failure": 3,
                "targeted_rerun_before_full": True,
            },
        }

    project = dict(cfg.get("project") or {})
    project.setdefault("name", target.name)
    project["stack"] = stack
    project["build_tool"] = build_tool
    project["framework"] = framework
    project["domain"] = domain
    project["report_format"] = defaults["report_format"]
    if stack == "java":
        project["java_package"] = java_package
    cfg["project"] = project

    paths = dict(cfg.get("paths") or {})
    paths["dataset"] = f"evals/datasets/{domain}_flows.yaml"
    paths.setdefault("evaluations_dir", "evaluations")
    for k, v in defaults["paths"].items():
        paths[k] = _sub(v)
    if stack == "java" and build_tool == "gradle":
        paths["junit_reports_dir"] = "build/test-results/test"
    cfg["paths"] = paths

    commands = dict(defaults["commands"])
    if stack == "java" and build_tool == "gradle":
        commands = {
            "offline_test": "./gradlew test",
            "live_eval": "./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true",
            "live_eval_with_judge": "./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true -DrunJudge=true",
        }
    cfg["commands"] = commands

    gov = dict(cfg.get("governance") or {})
    for k, v_list in defaults["governance"].items():
        gov[k] = [_sub(item) for item in v_list]
    cfg["governance"] = gov

    if not dry_run:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    verb = "WOULD PERSIST" if dry_run else "PERSIST"
    return [f"{verb}: .evoloop/config.yaml (stack={stack}, build_tool={build_tool}, report_format={defaults['report_format']})"]


def scaffold_project(
    target: Path,
    *,
    stack: str = "python",
    domain: str = "domain",
    framework: str | None = None,
    build_tool: str | None = None,
    java_package: str = "com.example.agent",
    force: bool = False,
    dry_run: bool = False,
) -> list[str]:
    """Copy common + stack-specific templates into target directory and persist stack config."""
    if stack not in STACK_DEFAULTS:
        raise ValueError(f"Unsupported stack '{stack}'. Supported stacks: {sorted(STACK_DEFAULTS)}")

    resolved_framework = framework or STACK_DEFAULTS[stack]["framework"]
    resolved_build_tool = build_tool or STACK_DEFAULTS[stack]["build_tool"]
    pkg_path = java_package.replace(".", "/")
    actions: list[str] = []

    for subdir in ("common", stack):
        src_root = TEMPLATES_DIR / subdir
        if not src_root.is_dir():
            continue
        for src in sorted(src_root.rglob("*")):
            if src.is_dir():
                continue
            rel = src.relative_to(src_root)
            if rel.name == "domain_flows.yaml":
                rel = rel.with_name(f"{domain}_flows.yaml")
            if stack == "python" and resolved_framework != "deepagents" and rel.name == "deepagents_adapter.py":
                continue

            rel_str = str(rel).replace("__PACKAGE_PATH__", pkg_path)
            dest = target / rel_str
            if dest.exists() and not force:
                actions.append(f"EXISTS (skipped): {rel_str}")
                continue

            rendered = _render_content(
                src.read_text(encoding="utf-8"),
                domain=domain,
                framework=resolved_framework,
                java_package=java_package,
            )
            if not dry_run:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(rendered, encoding="utf-8")
            actions.append(f"{'WOULD CREATE' if dry_run else 'CREATE'}: {rel_str}")

    if stack == "python":
        actions.extend(_update_pyproject(target / "pyproject.toml", dry_run=dry_run))
    elif stack == "java":
        actions.append(
            "NOTE (Java): Ensure test dependencies `org.junit.jupiter:junit-jupiter` (JUnit 5) and "
            "`org.yaml:snakeyaml` are declared in pom.xml / build.gradle."
        )

    actions.extend(
        _persist_stack_config(
            target,
            stack=stack,
            domain=domain,
            framework=resolved_framework,
            build_tool=resolved_build_tool,
            java_package=java_package,
            dry_run=dry_run,
        )
    )
    return actions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold evoloop evaluation harness into a project.")
    parser.add_argument("--target", type=Path, default=Path("."), help="Target project root directory.")
    parser.add_argument("--stack", default="python", choices=sorted(STACK_DEFAULTS), help="Target language stack.")
    parser.add_argument("--domain", default="domain", help="Short snake_case domain name (e.g., billing, support).")
    parser.add_argument("--framework", default=None, help="Agent framework adapter (e.g., deepagents, custom, spring-ai, langchain4j).")
    parser.add_argument("--build-tool", default=None, help="Build tool (python: uv; java: maven | gradle).")
    parser.add_argument("--java-package", default="com.example.agent", help="Base Java package for --stack java.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing scaffold files.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing files.")
    args = parser.parse_args(argv)

    if not args.target.is_dir():
        print(f"ERROR: Target directory does not exist: {args.target}", file=sys.stderr)
        return 2

    actions = scaffold_project(
        args.target.resolve(),
        stack=args.stack,
        domain=args.domain,
        framework=args.framework,
        build_tool=args.build_tool,
        java_package=args.java_package,
        force=args.force,
        dry_run=args.dry_run,
    )
    for line in actions:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
