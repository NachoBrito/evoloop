"""Hatchling build hook to bundle ../.agents/skills into sdist and wheel archives."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

IGNORED_DIR_NAMES = frozenset({"__pycache__", ".git", ".pytest_cache"})
IGNORED_FILE_NAMES = frozenset({".DS_Store"})
IGNORED_SUFFIXES = frozenset({".pyc", ".pyo", ".iml"})


def _find_skills_source(project_root: Path) -> Path:
    repo_skills = (project_root.parent / ".agents" / "skills").resolve()
    if repo_skills.is_dir():
        return repo_skills

    sdist_skills = (project_root / "_bundled_skills").resolve()
    if sdist_skills.is_dir():
        return sdist_skills

    raise RuntimeError(
        f"Could not find Evoloop skills directory at {repo_skills} or {sdist_skills}."
    )


def _iter_skill_files(skills_root: Path) -> Iterator[tuple[Path, str]]:
    for skill_dir in sorted(skills_root.iterdir()):
        if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").is_file():
            continue
        for path in sorted(skill_dir.rglob("*")):
            if not path.is_file():
                continue
            rel_parts = path.relative_to(skills_root).parts
            if any(part in IGNORED_DIR_NAMES for part in rel_parts[:-1]):
                continue
            if path.name in IGNORED_FILE_NAMES or path.suffix in IGNORED_SUFFIXES:
                continue
            yield path, path.relative_to(skills_root).as_posix()


def _find_license_file(project_root: Path) -> Path | None:
    for candidate in (project_root / "LICENSE", project_root.parent / "LICENSE"):
        resolved = candidate.resolve()
        if resolved.is_file():
            return resolved
    return None


class CustomBuildHook(BuildHookInterface):
    """Bundle Evoloop skills from the repository root without duplicating them in Git."""

    def initialize(self, version: str, build_data: dict) -> None:
        if self.target_name == "wheel" and version == "editable":
            return

        project_root = Path(self.root)
        skills_root = _find_skills_source(project_root)
        if self.target_name == "sdist":
            target_prefix = "_bundled_skills"
        elif self.target_name == "wheel":
            target_prefix = "evoloop_cli/_skills"
        else:
            return

        force_include = build_data.setdefault("force_include", {})
        count = 0
        for src_file, rel_posix in _iter_skill_files(skills_root):
            force_include[str(src_file)] = f"{target_prefix}/{rel_posix}"
            count += 1

        if count == 0:
            raise RuntimeError(f"No skills with SKILL.md found under {skills_root}.")

        license_file = _find_license_file(project_root)
        if license_file is not None:
            if self.target_name == "sdist":
                force_include[str(license_file)] = "LICENSE"
            elif self.target_name == "wheel" and not (project_root / "LICENSE").is_file():
                build_data.setdefault("extra_metadata", {})[str(license_file)] = (
                    "licenses/LICENSE"
                )
