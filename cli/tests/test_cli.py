"""Unit and packaging tests for evoloop-cli."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

CLI_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = CLI_DIR.parent
REPO_SKILLS_DIR = REPO_ROOT / ".agents" / "skills"
CLI_SCRIPT = CLI_DIR / "evoloop_cli" / "cli.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


cli_mod = _load_module("evoloop_cli_module", CLI_SCRIPT)
hatch_build_mod = _load_module("evoloop_hatch_build", CLI_DIR / "hatch_build.py")


def _create_fake_skills_source(root: Path) -> Path:
    skills_dir = root / "source_skills"
    skill_a = skills_dir / "evoloop-alpha"
    (skill_a / "scripts").mkdir(parents=True)
    (skill_a / "SKILL.md").write_text("# Alpha v1\n", encoding="utf-8")
    (skill_a / "scripts" / "helper.py").write_text("print('v1')\n", encoding="utf-8")
    # Ignored artifacts that must never be copied
    (skill_a / "evoloop-alpha.iml").write_text("<module/>", encoding="utf-8")
    (skill_a / ".DS_Store").write_bytes(b"\x00\x01")
    pycache = skill_a / "scripts" / "__pycache__"
    pycache.mkdir()
    (pycache / "helper.cpython-314.pyc").write_bytes(b"pyc")

    skill_b = skills_dir / "evoloop-beta"
    skill_b.mkdir(parents=True)
    (skill_b / "SKILL.md").write_text("# Beta v1\n", encoding="utf-8")

    # Non-skill folder without SKILL.md must be ignored
    (skills_dir / "not-a-skill").mkdir(parents=True)
    (skills_dir / "not-a-skill" / "notes.txt").write_text("ignore me", encoding="utf-8")
    return skills_dir


def test_sync_installs_updates_and_preserves_custom_skills(tmp_path: Path):
    source = _create_fake_skills_source(tmp_path)
    project = tmp_path / "demo-agent"

    # 1. First sync creates .agents/skills and installs all valid skills
    report1 = cli_mod.sync_skills(project, source_dir=source)
    assert report1.created_destination is True
    assert [(r.name, r.status) for r in report1.results] == [
        ("evoloop-alpha", "installed"),
        ("evoloop-beta", "installed"),
    ]
    dest = project / ".agents" / "skills"
    assert (dest / "evoloop-alpha" / "SKILL.md").read_text(encoding="utf-8") == "# Alpha v1\n"
    assert (dest / "evoloop-alpha" / "scripts" / "helper.py").is_file()
    assert not (dest / "evoloop-alpha" / "evoloop-alpha.iml").exists()
    assert not (dest / "evoloop-alpha" / ".DS_Store").exists()
    assert not (dest / "evoloop-alpha" / "scripts" / "__pycache__").exists()
    assert not (dest / "not-a-skill").exists()

    # Add a custom user skill and an obsolete file inside evoloop-alpha
    custom_skill = dest / "my-custom-skill"
    custom_skill.mkdir()
    (custom_skill / "SKILL.md").write_text("# Custom\n", encoding="utf-8")

    # 2. Second sync with no changes reports up-to-date
    report2 = cli_mod.sync_skills(project, source_dir=source)
    assert report2.created_destination is False
    assert [(r.name, r.status) for r in report2.results] == [
        ("evoloop-alpha", "up-to-date"),
        ("evoloop-beta", "up-to-date"),
    ]

    # 3. Modify source skill and plant stale file in destination; sync updates cleanly
    (source / "evoloop-alpha" / "SKILL.md").write_text("# Alpha v2\n", encoding="utf-8")
    stale_file = dest / "evoloop-alpha" / "obsolete.txt"
    stale_file.write_text("stale", encoding="utf-8")

    report3 = cli_mod.sync_skills(project, source_dir=source)
    assert [(r.name, r.status) for r in report3.results] == [
        ("evoloop-alpha", "updated"),
        ("evoloop-beta", "up-to-date"),
    ]
    assert (dest / "evoloop-alpha" / "SKILL.md").read_text(encoding="utf-8") == "# Alpha v2\n"
    assert not stale_file.exists()
    # Unrelated custom skill must stay untouched
    assert (custom_skill / "SKILL.md").read_text(encoding="utf-8") == "# Custom\n"


def test_dry_run_does_not_modify_filesystem(tmp_path: Path):
    source = _create_fake_skills_source(tmp_path)
    project = tmp_path / "dry-run-project"

    report = cli_mod.sync_skills(project, source_dir=source, dry_run=True)
    assert report.dry_run is True
    assert report.created_destination is True
    assert all(r.status == "installed" for r in report.results)
    assert not project.exists()


def test_sync_rejects_same_source_and_destination(tmp_path: Path):
    source = _create_fake_skills_source(tmp_path)
    with pytest.raises(ValueError, match="same"):
        cli_mod.sync_skills(tmp_path, skills_dir=source, source_dir=source)


def test_cli_init_update_list_and_version(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    target = tmp_path / "new-agent"

    # init copies all real repository skills
    rc = cli_mod.main(["init", str(target)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "INSTALLED" in out
    expected_skills = [d.name for d in cli_mod.discover_skills(REPO_SKILLS_DIR)]
    assert len(expected_skills) >= 7
    for name in expected_skills:
        assert (target / ".agents" / "skills" / name / "SKILL.md").is_file()
    # Ensure tracked repo .iml junk was not copied
    assert not list((target / ".agents" / "skills").rglob("*.iml"))

    # update reports all up-to-date
    rc = cli_mod.main(["update", str(target)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "0 installed, 0 updated" in out

    # list prints all skills
    rc = cli_mod.main(["list"])
    assert rc == 0
    listed = capsys.readouterr().out.strip().splitlines()
    assert listed == expected_skills

    # version prints evoloop-cli version
    rc = cli_mod.main(["version"])
    assert rc == 0
    assert capsys.readouterr().out.strip().startswith("evoloop-cli ")


def test_cli_here_and_target_mutually_exclusive(capsys: pytest.CaptureFixture[str]):
    rc = cli_mod.main(["init", "some-dir", "--here"])
    assert rc == 2
    assert "not both" in capsys.readouterr().err


def test_direct_script_execution(tmp_path: Path):
    target = tmp_path / "script-run-agent"
    proc = subprocess.run(
        [sys.executable, str(CLI_SCRIPT), "init", str(target)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert (target / ".agents" / "skills" / "evoloop-init" / "SKILL.md").is_file()


def test_hatch_build_hook_collects_skills_for_sdist_and_wheel(tmp_path: Path):
    # Direct repo checkout mapping
    sdist_files = dict(hatch_build_mod._iter_skill_files(REPO_SKILLS_DIR))
    assert any(rel.endswith("evoloop-init/SKILL.md") for rel in sdist_files.values())
    assert not any(rel.endswith(".iml") for rel in sdist_files.values())
    assert not any("__pycache__" in rel for rel in sdist_files.values())

    # Fallback to _bundled_skills when building wheel from an extracted sdist
    fake_sdist_root = tmp_path / "evoloop_cli-0.1.0"
    bundled = fake_sdist_root / "_bundled_skills" / "evoloop-demo"
    bundled.mkdir(parents=True)
    (bundled / "SKILL.md").write_text("# Demo\n", encoding="utf-8")

    found = hatch_build_mod._find_skills_source(fake_sdist_root)
    assert found == (fake_sdist_root / "_bundled_skills").resolve()
